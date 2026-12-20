# Proposed D15 architecture

**Design question.** Can a modest integrated processor sustain useful work in a warm room while limiting the heat, noise and energy a laptop user experiences? The main test is 15 W for the logic and DRAM combined. Quiet operation at 8 W, local inference at 12 W and a 20 W sensitivity case are additional study points. The thresholds are chosen for investigation. No D15 silicon performance or power has been measured.

![System concept](../figures/architecture.svg)

## How to read the architecture

The separate CPU, graphics and AI boxes describe clients on one proposed silicon die. A shared memory controller connects to nearby LPDDR5X. There is no pin assignment, transistor layout or foundry selection. The research circuit can be modeled with traffic sources instead of proprietary cores. This is a new computer platform concept, not an adapter for an installed Windows laptop.

| Subsystem | Starting model, all values proposed | Alternative to test and reason |
|---|---|---|
| CPU | 2 high-performance plus 4 smaller cores. Simulate a latency-sensitive game thread, worker queues and background work. | 4+4 for build and CPU rendering. Compare foreground tail latency and leakage at fixed system power. Do not equate core count to speed. |
| GPU | Eight abstract groups of 64 FP32 lanes. Model rasterization, texturing, depth, compute queues and tiled color/depth buffers. | Compare 4, 8 and 12 groups holding memory constant. Log utilization, texture traffic and tile spills. Defer dedicated ray hardware until profiling supports it. |
| AI | One 16×16 signed INT8 multiply-accumulate array with INT32 accumulation, two 128 KiB SRAM buffers and bounded DMA. | Compare GPU-only inference with the extra tile. Include idle leakage, copies and graph fallback. Gate or remove the tile if energy does not improve. |
| Cache | Sweep 4/8/16 MiB shared last-level cache. Independent CPU cache hierarchy. | Compare streaming-weight bypass with ordinary replacement. Count extra misses displaced into the game and leakage. |
| DRAM | 32 GB LPDDR5X, 128 aggregate data bits at 8,533 MT/s. The controller and PHY count under logic. | 64-bit interface or 6,400 MT/s to test pin, power and bandwidth trade-offs. Compare 16 GB capacity under pressure. |
| Interconnect | CPU coherent, accelerator buffers explicitly owned and fenced, separate priority for display and critical work. | A full coherent accelerator path may reduce copies but add probes and traffic. Include translation and synchronization costs. |
| Power and I/O | Separate activity controls for CPU, GPU and accelerator. Account for display, media, memory PHY, security, management and platform I/O. | No direct generation of supply commands. Firmware and independent protection select only qualified operating points. |

An example of usage is `CPU prepares scene → GPU renders → display scans out`. Background inference reads a private queue. Buffer ownership changes on explicit completion fences. A real implementation needs a memory map, page permissions, IOMMU, coherency protocol and error recovery. The proposed controller receives aggregates and never sees application data.

Read the [CPU and GPU pipeline study](COMPUTE.md) for example queue sizes, latency risks and graphics tile constraints.

## Compute checks before adding hardware

- Eight groups × 64 lanes × two operations per fused multiply-add × 1 GHz gives 1.024 TFLOP/s FP32 if every lane issues one FMA each cycle. This ideal rate excludes stalls, register limits, draw setup, memory and power derating. It cannot predict seconds per frame or FPS.
- At 500 MHz the 16×16 array has a ceiling of 128 GMAC/s or 0.256 TOPS counting two operations per MAC. A single 16-element INT8 row and column per cycle require 16 GB/s of internal input bandwidth before reuse and excluding outputs. Design bank ports before assuming the array stays busy.
- A dense 16×16 **weight** tile at batch one can waste columns on a matrix engine mapped across the batch dimension. Measure useful operations issued and bytes per output separately for prompt ingestion and sequential generation. Compare a vector dot-product path. Keep the GPU path if the array underperforms.
- Suggested second circuit after the scheduler is a signed 16-element INT8 dot product with valid/ready, widened products, accumulation and deterministic backpressure. For K=4,096 the maximum positive magnitude bound is 4,096 × 128² = 67,108,864, within INT32 with zero initial bias. Bound bias and partial sums separately. A packed Q4_K_M file includes block scales and mixed formats. This tile alone cannot execute it.
- Tile-based graphics can avoid off-chip traffic when intermediate data stay local. A 32×32 tile at four bytes each for color and depth uses 8 KiB at one sample per pixel or 32 KiB at four samples, excluding metadata and extra targets. At 1080p/60 a single uncompressed 4-byte surface read costs about 0.498 GB/s. Textures, overdraw, multiple passes, writes and cache misses can dominate that small figure.

## Shared power budget

See [per-domain allocations](../data/power-targets.csv). Each row is an illustrative complete allocation, not independent peak capabilities. Include static, dynamic and clock losses inside each domain. Fabric includes cache, I/O, display controller, PHY, energy accounting, controller and all remaining SoC logic. DRAM covers the memory devices. Sample at the outputs of the corresponding regulators. If a shared rail cannot be separated, label it explicitly and do not sum overlapping counters.

An illustrative battery-side calculation at a constant combined rail power of 15 W, 90% weighted conversion efficiency and 6 W of other battery-side loads gives 15/0.90 + 6 = 22.67 W. A hypothetical 60 Wh of usable charge would then last 2.65 h. The panel, other devices, fan, conversion losses, charge state and workload all matter. This is an accounting example, not a battery-life promise.

## Windows route

1. **Host experiment.** Any supported Windows 11 x64 machine can be considered for the Python model subject to tool requirements. Existing CPU/GPU and their drivers run the real workloads. Trace replay is passive. Do not write power registers, modify firmware, replace drivers or defeat OEM thermal policies.
2. **Optional external prototype.** Use a suitable FPGA board with a documented data endpoint. WinUSB may suit a configured USB device [D6]. A programming-only port does not automatically carry application data. Send small replay traces or dot products, check against the reference and include transfer time and board energy. Such a board is not installed as a native game GPU.
3. **Integrated platform.** For broad PC games, study a partner-supported x64 platform first. An Arm64 Windows platform needs a supported CPU, native drivers and per-title tests, including anti-cheat dependencies. User-mode emulation cannot stand in for kernel drivers [D1–D3]. Do not presume rights to any vendor CPU/GPU core. A RISC-V core can serve as a lab surrogate only.
4. **Production requirements.** A compatible processor, firmware, UEFI/Secure Boot capability, TPM 2.0, ACPI power management, DirectX 12-class graphics with WDDM 2.0 or later, signed user/kernel graphics stack and platform qualification are separate workstreams [D1–D5]. A compute-only device can investigate MCDM and ONNX Runtime provider integration [D4,D8]. Display support does not add a Cycles backend [D7]. Verify build-specific CUDA/OptiX, HIP or oneAPI support on the host. A future custom GPU requires its own supported path.

## Before physical design

A real implementation requires licensed or appropriately open IP, validated memory and peripheral PHYs, chip-level resets and clocks, design for test, isolation, retention, voltage-domain crossings, timing closure across process/voltage/temperature, package and PCB power integrity, test hardware, firmware and compliance work. The small controller could first use a public research flow [E1–E3]. Compare cell area, timing and switching only within one library and constraint set. ASAP7 is predictive. Open SKY130 is a separate experimental flow. Neither predicts the power or clocks of an advanced laptop SoC.
