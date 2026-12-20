# Power, memory and cooling review

**Decision · 20 December 2026.** Keep 15 W as a test point. At a 35 °C intake the proposed 75 °C junction target needs ≤ 2.6667 K/W in the all-through-junction model. A 3 K/W assembly misses by 5 K. If the assembled cooler measures 4 K/W, the corresponding limit is 10 W, before margins. Prioritize an intake-to-junction step-response experiment and a matched fixed-share comparison before adding an accelerator.

## Independent arithmetic

I used the packet, planned thermal constants supplied by Engineering and the external references below. I derived these checks before inspecting any simulator output. No simulator module is imported. No device, acoustic, FPGA or silicon measurements were made.

From the repository root I ran the following commands. The first writes the five evidence tables. The second checks them against fresh calculations.

```text
python -B reviews/physics/check.py --write
python -B reviews/physics/check.py
```

| Claim | Independent evidence | Verdict |
|---|---|---|
| Six profiles add up | Exact rational sums match all [six target rows](../data/power-targets.csv) in [the checker](physics/check.py). Each covers logic and DRAM device rails once. | Supported, arithmetic only |
| All 36 thermal rows are internally consistent | [Recomputed grid](physics/screen.csv) covers every distinct combination exactly once. Steady values and flags match exactly. R limits match within 0.000005 K/W. | Supported, derived |
| A fixed 15 W meets 75 °C everywhere | 19 of 36 points over all powers pass, including equality. At 15 W only 3 of 9 pass. No 15 W case passes at 40 °C. | Contradicted by the ideal grid |
| A thin laptop can meet the thermal and noise targets together | No measured thermal path, fan curve, ambient or skin map. | Inconclusive |
| D15 has a specific leakage slope or power advantage | [Feedback sensitivity](physics/leakage.csv) assumes a law to stress the hypothesis. | Inconclusive |

### What a short run misses

At steady load P, T∞ = Tin + PR, so the 75 °C target permits the following values. Rounded limits are descriptive. Use exact (75 − Tin)/P at the boundary.

| Intake | Maximum R at 15 W | Maximum P at 3 K/W | Maximum P at 4 K/W |
|---|---:|---:|---:|
| 25 °C | 3.3333 K/W | 16.667 W | 12.50 W |
| 35 °C | 2.6667 K/W | 13.333 W | 10.00 W |
| 40 °C | 2.3333 K/W | 11.667 W | 8.75 W |

For constant power, the temperature excess over equilibrium decays as exp(−t/RC). With 12 J/K and 3 K/W the time constant is 36 s. A one-second run traverses only 2.74% of the initial gap. At 35 °C intake, starting at 70 °C, 20 W gives 76.0633717901 °C after 10 s. For an exact solver use ±0.000001 K with these inputs. See [derived checks](physics/bounds.csv).

Starting hot at 82 °C under 12 W and the same conditions, the ideal node crosses 75 °C after 36 ln(11/4) = 36.418 s. At 15 W it approaches 80 °C from above and never reaches 75 °C. Even a 1.5 W reduction leaves 75.5 °C equilibrium, so denying only that AI allocation cannot guarantee release. A strict crossing from above requires a residual load below 13⅓ W for this continuous model. Quantization, sensor lag and eight accepted recovery ticks affect the digital release time. A shorter drain may expose a real failure within the chosen horizon without demonstrating permanent lockout.

### Independent two-node solution

Assume 14 W to the junction, 1 W to the spreader, Rjs = 0.45 and Rsa = 2.55 K/W, Cj = 1.5 and Cs = 10.5 J/K. These assumed heat paths test the numerical solver independently of the controller. They are separate from the profile allocations. Fit them to step responses before any enclosure inference.

* At equilibrium Ts = Tin + (Pj + Ps)Rsa and Tj = Ts + Pj Rjs. At 35 °C this gives Ts = 73.25 and Tj = 79.55 °C. Assigning that last watt to the junction instead gives 80.00 °C. Misplacing heat can change the HOLD decision. Concentrated hotspots, chassis loads and recirculation can reverse a favorable result.
* With a = 1/(Rjs Cj), b = 1/(Rjs Cs), c = 1/(Rsa Cs), the roots of λ² + (a+b+c)λ + ac = 0 give decay times 0.58897 and 30.68603 s. Fit both exponential amplitudes from each initial temperature and derivative. The 1 ms forward Euler step is below the 2 × 0.58897 s linear stability bound. This bound excludes nonlinear feedback and controller switching.
* Starting at 60/55 °C, [analytical samples](physics/modes.csv) give 61.234264/55.496419 °C after 1 s. Check a 1 ms Euler implementation to ±0.001 K there and require smaller error on halving the step. The checker integrates the two exponentials for rejected heat. It verifies that stored energy plus rejection equals input energy within 10⁻⁸ J at every listed time. This tests analytical consistency. A numerical solver should also account for its own discrete heat fluxes.

### Leakage can reverse a pass

Use one illustrative open-loop law P(T) = 13 + 2 × 2^((T−60)/25) W. The 2 W leakage at 60 °C is **inside** the 15 W reference total. This independent stress model does not impose a power governor. Find roots of P(T) − (T−Tin)/R = 0. Linearization around equilibrium gives local stability only when R dP/dT < 1. The checker bisects the decreasing branch to less than 10⁻¹⁰ W residual and reports the dimensionless loop gain.

At 35 °C and 2.5 K/W the fixed-power estimate is 72.5 °C. With this feedback the stable lower root is 75.10 °C at 16.04 W. Holding total power to 15 W would require reducing dynamic demand as leakage rises. At 4 K/W and either 35 or 40 °C the assumed law has no stable root. These are model failures under extrapolation, without physical protection or a fitted leakage curve. Characterize leakage versus junction temperature, process and supported voltage state separately from activity. Validate on warm restarts excluded from the fit.

## Bandwidth and useful energy

* **Derived.** 8,533 million transfers/s × 16 bytes/transfer gives 136.528 decimal GB/s. [Bandwidth table](physics/bandwidth.csv) gives 88.7432 GB/s at 65%, or 1,354 whole 65,536-byte credits plus 7,456 residual bytes/ms. Half width at 65% yields 677 whole credits. Subtract H only for traffic that the efficiency factor still includes. With H = 64 the full-width nominal usable count is 1,290. Rounding every small transfer up to a full credit would inflate demand.
* **Assumed cost.** 8 µJ/credit corresponds to 122.07 pJ/byte inclusive of compute and traffic. An entire incremental allowance of 1.5 W supplies 1,500 µJ/ms or 187 whole credits/ms. The target AI rail by itself does not determine this allowance. Reconcile memory traffic energy and the rail split before combining them.
* **Conditional pressure test.** The packet's batch-one FP16 cache calculation is 2 × 28 × 2 × 128 × 4,096 × 2 = 117,440,512 bytes (112 MiB). Reading it once plus 1.12 decimal GB per generated token at 10 tokens/s implies 188.82 credits/ms, about 1.511 W at the nominal incremental cost. This slightly exceeds the hypothetical 1.5 W allowance. Real reuse, attention traffic and kernel changes can push this either way. No token rate follows from this arithmetic.
* **Whole-task trade.** For equal cycles and charging events, switching energy scales with V². The packet's hypothetical 0.80 to 0.70 V at 0.85× frequency gives 0.765625× switching energy and 0.65078125× switching power. Let X be original switching power and Y constant background power. Slowing saves energy only if 0.765625X + Y/0.85 < X + Y, or Y/X < 1.328125. Timing closure, stalls, nonconstant leakage and memory dependencies can invalidate the example. A gated tile also needs idle time exceeding (entry + exit energy)/(idle − sleep power), positive saved power and enough wake-up slack.

## Device physics and material decisions

All choices below are hypotheses. Sources were checked on 20 December 2026. These references document mechanisms and test conditions. No proprietary device library, wire extraction, package qualification or comparable matched samples were available.

1. **Keep silicon as the baseline.** TSMC describes [N3 FinFET and N2 nanosheet families in its 2024 report, §5.1](https://investor.tsmc.com/static/annualReports/2024/english/pdf/2024_tsmc_ar_e_ch5.pdf#page=2). Surrounding a channel can improve gate control. For an ideal thermionic FET the inverse subthreshold slope is ln(10)kT/q at unit coupling, with T in kelvin. It rises from 59.16 mV/decade at 25 °C to 69.08 at 75 °C. Real gate coupling and traps matter. See [MIT 6.701, 2010, equations 5.25–5.27](https://ocw.mit.edu/courses/6-701-introduction-to-nanoelectronics-spring-2010/MIT6_701S10_part5.pdf#page=10). This slope cannot predict whole-chip leakage. Compare equal-throughput libraries with the same SRAM functionality, worst-corner minimum voltage, leakage distributions, interconnect loads, self-heating and yield.
2. **Challenge copper on local layers only.** Ru without a thick barrier can recover conducting cross-section. Taller lines can increase coupling capacitance, partly addressed by air gaps. [Imec, 23 June 2022, Fig. 4](https://www.imec-int.com/en/articles/imec-demonstrates-semi-damascene-interconnects-fully-self-aligned-vias-18nm-metal-pitch) compared Ru and Cu by area. [Imec's 3 June 2025 IITC report](https://www.imec-int.com/en/press/imec-demonstrates-16nm-pitch-ru-lines-record-low-resistance-obtained-using-semi-damascene) says only 40% of its 16 nm pitch line structures met the resistance target. That is a test-structure statistic. Require extracted via and line delay, energy, voltage drop, dielectric reliability and yield on actual routes before switching. Compare separated hot blocks against added wire capacitance and latency.
3. **Keep MoS₂ and WSe₂ exploratory.** Thin channels may improve electrostatics, but Rtotal ≈ 2Rcontact + Raccess + Rsheet L/W. As L shrinks, contacts can dominate. [Imec, 16 January 2025, gate-stack, contact and doping sections](https://www.imec-int.com/en/articles/introducing-2d-material-based-devices-logic-scaling-roadmap) identifies deposition and injection challenges. Screen transfer-length structures and matched n/p ring oscillators across wafers for contact spread, threshold variation, temperature drift and energy at fixed delay. A channel mobility figure cannot qualify a logic process.
4. **Measure the entire interface after cycling.** [Henkel's THF 5000UT characteristics](https://next.henkel-adhesives.com/us/en/products/thermal-management-materials/central-pdp.html/bergquist-hi-flow-thf-5000ut/SAP_IB-124935.html) give 0.04 and 0.06 K·cm²/W at 35 psi and below 10 psi respectively. For uniform 1 cm² contact at 15 W these imply 0.60 and 0.90 K. Use vendor test conditions only as examples. Compare paste and phase-change material within approved mechanical constraints and measure bond-line variation and pump-out. Adding t/(kA) to a measured impedance already covering the layer double counts it.
5. **Use graphite to spread locally only if electrically isolated.** [Panasonic, 27 December 2022, pp. 3–4](https://industrial.panasonic.com/cdbs/www-data/pdf/AYA0000/AYA0000C59.pdf#page=3) gives in-plane reference values and marks the sheet literature discontinued. For ideal opposite-edge square contacts, R = 1/(kt) gives 51.28 K/W at 10 µm and 15.38 at 50 µm. The thicker sheet has 3.33× the conductance despite lower k. Verify current materials, adhesive, through-plane resistance, electrical isolation and skin/battery temperatures. This comparison establishes no procurement recommendation.

## Matched cooling experiment

**No winner yet.** A copper plate and flattened heat pipe can move heat to remote fins. A vapor chamber could spread a concentrated load over a wider contact. Both rely on vapor transport and liquid return. [Yadavalli et al., 2015, abstract](https://docs.lib.purdue.edu/coolingpubs/286/) model a low-power crossover even against solid spreading. [Ranjan et al., abstract](https://docs.lib.purdue.edu/nanopub/1136/) found appreciable vapor resistance with 0.2–0.4 mm cores in their water chamber study. At fixed external height an improved wick can cost vapor space. Neither paper compares these D15 assemblies.

Hold package footprint, stack height, fins, enclosure, inlet and sensor positions constant. Adjust the blower to the same measured LAeq at 0.5 m, targeting 32 dBA with background ≤22 dBA. Record RPM, fan watts outside the rail budget, orientation, humidity and recirculation. Compare repeated stabilized steps and hot restarts across the proposed intake and power grid within qualified conditions. Separate junction-to-fin and fin-to-intake drops, then check maximum junction, memory, skin and battery temperatures. Include dry-out, tilt, fouling, warm starts and interface cycling. [TI SPRA953D, §1](https://www.ti.com/lit/an/spra953d/spra953d.pdf) explains why a package rating cannot substitute for the assembly.

At 35 °C and 15 W, if the common fin-to-air path alone takes 2.5 K/W, only 0.1667 K/W remains for every upstream drop in the one-path screen. If that common path exceeds 8/3 K/W, even an ideal spreader cannot meet the objective. Test heat rejection first. Accept a chamber upgrade only if the measured total resistance improvement survives repeatability uncertainty at matched noise and thickness without worsening other temperature limits. Otherwise improve air rejection or lower sustained power.
