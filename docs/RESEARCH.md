# Engineering research | 18 December 2026

All references resolve in the [evidence register](SOURCES.md). Product numbers below belong to the cited systems. D15 has no measured performance. The equations are screening models and the numerical inputs are hypotheses unless attributed.

## 1. Evidence from shipping hardware

| Reference | Evidence | Consequence for D15 |
|---|---|---|
| Intel Core Ultra 7 258V [A1,A2] | 4 performance and 4 low-power efficient cores, integrated graphics, 17 W processor base power, 37 W maximum turbo. The family has eight 16-bit LPDDR5X channels and up to 32 GB on package. | Compact shared-memory Windows systems exist. Published limits and our combined rail budget are different quantities. |
| AMD Ryzen AI 9 HX 370 [A3] | 28 W default TDP, configurable 15–54 W. | Use several limits on the same platform. Do not equate one vendor’s TDP to another vendor’s rail measurement. |
| ASUS Zenbook S 14 UX5406 with 258V [A4] | Standard mode short/long limits of 37/17 W, two fans and a vapor chamber. Reported 39.6 FPS in Cyberpunk 2077 at 1080p Low, FSR off. Blender 3.3 Classroom CPU took 700 seconds. | A short game benchmark is not steady-state evidence. The same review’s 33.1 W system average at 1080p Ultra is a different test. Do not divide that wattage by the Low FPS. |
| Notebookcheck fixed-limit tests [A5,A6] | 258V Cinebench 2024 multi-core 445 → 512 points and Arc 140V Time Spy Graphics 2,847 → 3,462 points at 15 → 20 W. | A 33.3% limit increase accompanied roughly 15.1% and 21.6% more score. These ratios cannot determine actual energy. Look for the lowest energy per completed task at adequate quality. |
| Tang et al., CVPRW 2025 [A7] | On the 258V GPU, Llama 3.2 3B decode was 27.7 tokens/s in q8 and 40.8 in the authors’ 8/4/4 configuration. | Runtime and precision matter. This is a separate model and setup with no matched D15 power measurement. Verify output quality, prefill and decode individually. |

## 2. Electrical power and physical limits

Average switching power is approximately `Psw = α Ceff V² f`, with α counting charging events per cycle [C1]. State the transition-count convention. Total logic power also includes short-circuit current, clock networks, leakage `V × Ileak(T,V)` and any analog contributions not already modeled. Temperature-dependent leakage couples heat back into the power calculation. Represent it with measured lookup tables before fitting an exponential. Clock gating cuts switching. Power gating may reduce leakage but costs retention, isolation, wake-up energy and time. A break-even idle interval is `(Eenter + Eexit)/(Pidle − Psleep)` for a positive power difference. Add a latency constraint.

Example only. Suppose timing still closes as voltage changes from 0.80 to 0.70 V and frequency drops from 1.00 to 0.85 of baseline. Switching power becomes `(0.70/0.80)² × 0.85 = 0.6508` of its old value. For fixed cycles at unchanged activity the switching energy ratio is 0.7656. A slower job keeps other circuits alive longer. Whole-task joules can increase. These are mathematical inputs, never instructions to adjust hardware. A real voltage/frequency table requires characterized cells, SRAM limits and process corners.

Useful performance is bounded by `min(compute ceiling, sustained bandwidth × useful operations per DRAM byte)` [C2]. For the hypothetical 1.024 TFLOP/s GPU at an assumed 80 GB/s available to it, the crossover is 12.8 FLOP/byte. A 4 FLOP/byte kernel is bounded by 320 GFLOP/s even before other stalls. Reducing transfers may help more than adding arithmetic lanes. For routing, dynamic energy rises with switched wire capacitance and first-order distributed RC delay grows roughly with length squared absent repeaters. Compare shorter shared routes against separated hotspots in floorplan studies.

## 3. Memory and local inference

The pin ceiling equals transfers per second times aggregate data width divided by eight. For 8,533 MT/s × 128 bits it is **136.528 GB/s** in decimal units [A2]. There is no extra double-data-rate multiplier. A 64-bit variant gives 68.264 GB/s. At assumed 50%, 65% and 80% effective utilization the full interface would serve 68.264, 88.7432 and 109.2224 GB/s, shared across all clients. These factors are a sensitivity sweep, not measurements. Account separately for usable capacity, refresh, writes, conflicting access, caches and display scanout. Sweep forecast errors and model the latency of work already in flight.

Use Qwen2.5-1.5B-Instruct as a reproducible workload example [C8,C9]. The published Q4_K_M file is about 1.12 GB. The file includes mixed precision and metadata. Nominal 4-bit weights for 1.5 billion parameters alone would take 0.75 GB. These values are not interchangeable. Batch one, 28 layers, 2 KV heads, head width 1,536/12 = 128 and two bytes per FP16 element give

`KV bytes = 2 × layers × KV heads × head width × context × bytes per element`

The initial 2 counts keys and values. At 4,096 positions this is 117,440,512 bytes = 112 MiB. At 8,192 it is 224 MiB. Add activations, allocator slack, runtime state, OS and graphics memory. The 4,096-token case is a capacity example. Measure separate contexts for performance.

In one simplified decode scenario, each generated token streams the equivalent of the entire rounded file and reads 112 MiB of KV once, with no other transfers. That is about 1.23744 GB/token, so 10 tokens/s would require about 12.37 GB/s of useful traffic. At 20 GB/s dedicated to those reads the quotient is about 16.2 tokens/s. A file is not a measured DRAM trace. Caching, attention implementation, dequantization, CPU fallbacks, parallelism and bandwidth contention change both numbers. This quotient is conditional, never a product speed claim. Compare a GPU path versus a specialized engine with on-chip reuse [C7]. Do not confuse a multiply-accumulate peak with text generation.

## 4. Materials and integration choices

| Region | First candidate and why | Challenger, failure mode and evidence needed |
|---|---|---|
| Transistors | Mature silicon CMOS, FinFET-class reference [B1]. Public research flow for the controller only. | Silicon gate-all-around nanosheet families give gate control around stacked channels [B2]. Compare equal-throughput leakage, SRAM minimum voltage, self-heating and yield with actual libraries. Node names are not physical gate lengths. |
| Wires | Foundry-provided metal/via stack, conventional copper and low-permittivity dielectric as the conceptual reference. | With narrow wires, liners occupy cross-section and size effects raise resistance. Study local ruthenium and different dielectrics [B3]. Extract RC, via resistance, current density and IR drop. Never assume a bulk conductivity ranking decides the best stack. |
| Exploratory channels | Keep 2D semiconductors outside the baseline. | MoS₂ and WSe₂ are candidates for very thin channels [B4]. Contact resistance, interface quality, uniformity and manufacturing integration need evidence before comparison at chip scale. |
| Thermal contact | Pressure-qualified thin phase-change material between package and spreader [B5]. | Test paste as a control. Measure contact resistance after cycling, thickness variation and pump-out. Use certified mechanical constraints for the chosen package. |
| Heat transport | Copper spreader or cold plate and flattened heat pipe to fins with one speed-controlled blower [B7]. | Test a vapor chamber with equal height, ambient and noise. Check orientation, startup, wick limits, dust and recycling of exhaust air. |
| Lateral spreading | Electrically insulated graphite as a supplemental path [B6]. | High in-plane conductivity alone cannot specify through-plane transport. Avoid moving heat toward battery and user contact areas. Model adhesive and isolation layers. |

**Contact example.** In uniform one-dimensional conduction `R = t/(k A)` for thickness t, conductivity k and area A. Add contact and spreading resistances unless a measured interface value already includes them. Henkel cites area-normalized impedance of 0.04 K·cm²/W at 35 psi for THF 5000UT [B5]. Across 1 cm² at 15 W the example drop is 0.60 K for that interface only. A real contact is nonuniform. The test pressure is not a mounting recommendation.

**Graphite example.** Panasonic lists approximately 1,950 W/(m·K) in plane at 10 µm versus 1,300 at 50 µm [B6]. A strip of length L and width w has `R = L/(k w t)` along its plane. At equal L and w the thicker sheet has 3.33 times the lateral conductance. A square strip with ideal opposite-edge contacts gives 51.3 versus 15.4 K/W. Contact geometry and spreading into the chassis matter. That is why graphite supplements the main cooler.

## 5. Heat rejection and warm-weather operation

![Thermal network](../figures/thermal.svg)

A conservative screening case lumps all 15 W from the defined rails into one node and ignores heat from nearby components. This is a simplification, not a guaranteed upper bound for a hotspot. Use intake temperature, not a distant room sensor. `Tsteady = Tin + P × Reff`. At 35 °C inlet, 85 °C provisional junction objective and 15 W, the maximum effective resistance for that objective is 3.33 K/W. For 80 °C the ceiling is 3.00 K/W. For 75 °C it is 2.67 K/W. A controller entering HOLD at 80 °C can remain inhibited near 3.00 K/W, hence the lower design aim. A published package θJA from a different board is not this path [B8].

At an illustrative 4 K/W with 35 °C inlet, 8 W gives 67 °C, 12 W gives 83 °C, 15 W gives 95 °C and 20 W gives 115 °C under constant power. The last cases represent rejected operating points with no throttling in the equation. At 4 K/W the 75 °C target allows only 10 W. Real tests must follow all OEM safeguards. A system meeting the junction objective may still have unacceptable skin or battery temperatures. Neither a fanless claim nor a universal safe temperature follows from these calculations.

For thermal capacitance C in J/K and fixed power over Δt seconds, `Tnext = Tsteady + (Tnow − Tsteady) exp(−Δt/(R C))` [C3,C4]. R=3 K/W and C=12 J/K give 36 s time constant. A step to 20 W from 70 °C at 35 °C inlet would reach 76.06 °C after 10 s and approach 95 °C if held. This is why short tests mislead. It is not an approved boost setting.

Progress to at least two nodes. Let Tj represent logic and Ts the spreader. Then `Cj dTj/dt = Pj − (Tj−Ts)/Rjs` and `Cs dTs/dt = (Tj−Ts)/Rjs + Ps − (Ts−Tin)/Rsa`. Put memory heat in Ps only if physically coupled there. Add distinct DRAM, skin and battery nodes as measurements permit. Identify parameters from step responses, fit on one set of traces, validate against held-out warm starts and report worst absolute error and residuals. Compare equal-power floorplans with adjacent and separated GPU/CPU hotspots. Report extra routing costs. A one-node fit cannot qualify the enclosure.
