# Compute paths and workload experiments

This design note expands the CPU and GPU portion of the proposal. The diagrams describe work and data dependencies. They are not schematics for fabrication. Start with trace-driven queues before considering implementation of any core.

![Compute path study](../figures/compute-paths.svg)

## 1. CPU launch path

Model a large core with a fetch and branch-prediction stage, decode, a scheduling window, integer/vector and load/store units, and in-order retirement. Represent the smaller core class with a narrower issue budget and smaller window. The model is instruction-set neutral. No vendor instruction decoder is included.

| Model knob | Larger core | Smaller core | Why vary it |
|---|---|---|---|
| Maximum operations issued per cycle | 4 | 2 | More issue width helps only when ready independent work exists. |
| In-flight operation limit | 128 | 48 | Larger windows can hide memory stalls but cost wake-up and selection energy. |
| Private data L1 per core | 48 KiB | 32 KiB | Track misses and access latency as well as hit rate. |
| L2 organization | 1 MiB private | 2 MiB shared by four | Compare cache contention, capacity and idle leakage. |

The numbers are trial configurations. Do not use peak issue width as average instructions per cycle. Model each frame as a dependency graph of input processing, game logic, worker jobs and command submission. Keep the main thread responsive. Compare scheduling workers on large versus small cores and measure how often the graphics queue runs empty. Attribute a delay separately to compute, missed cache access, synchronization or memory queuing. Only attribute the critical path once when stalls overlap.

The CPU publishes a command buffer after finishing writes. A completion fence transfers ownership. The GPU front end must not read a partially written buffer. Test a delayed producer, a full submission queue, wraparound of queue indices and a GPU waiting on a CPU fence. A real noncoherent path needs cache maintenance as specified by the platform.

## 2. GPU work distribution

Propose two 32-lane execution partitions per group with a shared scheduler and local storage. Use eight groups as the initial design point. Compare a 32-lane wave with divergent execution simulated by a live mask. Count only useful active lanes. For example, 20 active lanes in each 32-lane partition mean only 62.5% useful occupancy of those issued lane slots. Track resident waves separately from active lanes and distinguish both from achieved arithmetic throughput.

**Game path.** Read command stream, transform vertices, assemble primitives, bin into screen tiles, test depth, shade visible fragments, blend and store. A conservative early depth test is possible only when shader and blending semantics allow it. Compare binning against immediate rendering with the same image. Count bin-list writes, texture misses, spills, load/store traffic and synchronization. Disable any optimization that changes the required output.

**Offline animation path.** Issue compute work for ray generation, traversal, intersection, material evaluation, lighting and accumulation. Start with software traversal and record divergence, irregular memory access and ray queue lengths. Compare sorting rays by material or direction with the extra sorting traffic included. A hardware ray unit is a future trade study. Raster benchmarks cannot establish path-tracing performance. Blender compatibility requires the integration described in [the architecture note](ARCHITECTURE.md).

**Example tile budget.** At 1,920 × 1,080, square 32-pixel tiles produce 60 × 34 = 2,040 tiles per frame. The last row contains just 24 active pixel rows. With an assumed 64 KiB local tile store per group, one 32 KiB color/depth tile at four samples consumes half the store. Two such tiles leave zero room for metadata, so simultaneous double buffering would need a smaller tile, more storage, compression or fewer samples. Compare 16- and 32-pixel tiles. Check edge masking and actual off-chip bytes. A local tile store cannot eliminate texture traffic.

## 3. Local AI path

Separate a matrix-heavy prompt stage from one-token decoding. Stage operands into alternating SRAM banks, mark each bank valid on completion, consume the active bank, and tag output buffers until the write queue drains. A stopped AI stream must not keep display traffic waiting. Model backpressure, bounded outstanding requests and worst time to quiesce.

A 16×16 multiply-accumulate array operating on a single right-hand-side column uses only 16 of 256 slots under a naive column mapping. That is 6.25% useful spatial utilization before other stalls. Try packing independent output groups or a dedicated vector reduction path. Measure total task joules, including unpacking, scaling, attention, host-device transfers and synchronization. Keep the same model and precision for each comparator.

## 4. Proposed shared events

A future trace record can carry a timestamp, workload and frame ID, source, priority, ready time, deadline, byte count, operation count, reads versus writes, dependency IDs and completion status. The controller sees only aggregated service and demand. It cannot infer why a shader is stalled. When converting event bytes into 64 KiB credits, carry residual bytes across events per stream and explicitly account for the final partial credit. Rounding every tiny access to one credit would corrupt the model.

For each workload, compare total energy with and without the extra hardware at equal quality. Reject optimizations that lower energy only by failing to complete the requested work. Keep synthetic traces separate from host captures.
