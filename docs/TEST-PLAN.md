# How to find out whether D15 helps

## Evidence labels

Use **target** for a desired outcome, **assumption** for an uncalibrated input, **derived** for arithmetic, **simulation** for a run against a specified model, **host measurement** for an existing PC, **FPGA measurement** for a test board, and **silicon measurement** only for the actual fabricated device under test. Maintain separate tables. Do not turn a simulator average into hardware FPS or label a host workload a D15 benchmark.

## Proposed evaluation gates

Freeze workload versions, hashes, target quality and pass criteria before running. Reasonable first targets follow. Each is negotiable before a campaign. Keep null values for unavailable counters. No result is claimed here.

| Track | Fixed workload | Desired result and minimum report |
|---|---|---|
| Gaming | Two legal offline repeatable replays, one lighter and one demanding. Native 1920×1080 Low. No frame generation, dynamic resolution or upscaling. | Aspirations of 60 FPS light and 30 FPS demanding over the measured interval at 15 W combined rails. Report average displayed FPS, p50/p95/p99 frame intervals, proportion over 16.67 or 33.33 ms, drops, and J/displayed frame. Track native and upscaled runs separately. |
| 3D animation | Blender Cycles Classroom still plus a 24-frame sequence from a versioned, freely redistributable animated scene. Fix build, device, resolution, seed, samples, bounces and denoising. CPU and supported GPU runs separately. | Compare 12 W and 15 W at equal output quality. Seek at least 10% lower J/frame with no more than 10% longer total time against an available matched baseline. Report first-frame setup, steady frame times, peak RAM, errors, and per-frame image comparison in linear RGB. |
| Local AI | Qwen2.5-1.5B-Instruct Q4_K_M, pinned runtime and model hash. Batch one, 512 prompt tokens then 128 generated tokens, deterministic decoding, fixed CPU thread count. Separate 4,096-token input stress run. | At 12 W, seek ≥10 generated tokens/s in the short run. Record time to first token, prompt tokens/s, decode tokens/s, peak RAM, joules/generated token and exact placement. Compare a fixed held-out task suite with the higher-precision reference. |
| Mixed | Replay the same game workload plus a fixed queue of AI requests. Repeat with the animation trace. | Primary test below. Assess gaming responsiveness and rendering, AI backlog, energy and heat together. |
| Acoustics | Optional actual hardware in an appropriate measurement setup, 25 °C and rated warm ambient. Simulate 35 °C and 40 °C separately even if the host cannot safely be tested there. | Provisional aim ≤32 dBA at 0.5 m under sustained load with background at least 10 dB below. Report LAeq, position, noise floor, fan speed, temperatures, intake and humidity. No quiet claim from a calculated temperature. |

Use the [Blender benchmark](https://opendata.blender.org/) as another standardized score, separately from a timed scene. PresentMon [D9] can capture Windows game frame events. Record tool definitions and the exact displayed-frame metric. Never infer a physical presentation from a submitted frame alone. A Python replay simulator measures service deadlines, not actual scanout.

## Controlled replay

1. Generate documented synthetic traces for smooth frames, heavy late frames, alternating CPU/GPU pressure, intermittent AI, long render tiles, memory contention, sensor dropout and blocked service. Mark each synthetic. Include a constant-service sanity case. Pin seeds. The controller sees past and current observations only. Save any oracle using future data as a separately labelled upper-bound comparison.
2. Keep independent fields for foreground arrivals, ready queue, prediction, actual supply, frame deadlines, AI backlog, assumed energy and temperature. A simple initial estimator uses completed frames of the same class, a trailing 90th percentile of their service demands minus work already served, floored at the ready queue. Specify window and cold start. Perturb the estimate by ±10%, ±25% and ±50%. Perturb service independently. Compare 4, 8 and 16 µJ per credit for the cost assumption in the model. The v0.1 RTL remains fixed at 8.
3. Compare foreground-only, a fixed AI share, greedy AI, the proposed controller and a deadline-disabled variant. Fixed share gives AI up to floor(S/4) even when foreground is idle. Greedy permits up to S. For fair active baselines retain the same thermal, energy, invalid-input and impossible-window guards. The deadline-disabled variant uses the foreground floor without required. Log wasted service. Replay identical traces and include deferred-work drain to a finite deadline with unfinished jobs reported as failures.
4. **First decision rule, chosen before running.** Against fixed share on held-out mixed traces, seek ≥10% more AI credits completed in the fixed window, foreground p99 completion latency no worse than 105% of baseline, miss fraction no more than 0.5 percentage points higher and estimated energy for equal completed work including drain no higher. Require all safety properties and no unreported starvation. Do not calculate relative improvement if the baseline is zero or either run fails to finish. A higher credit count is not necessarily higher token throughput. Publish per-trace failures and sensitivity ranges. No aggregate pass when a required trace fails.
5. Repeat in hardware only after proving the instrumentation measures the requested quantities. If no access to per-client DRAM counters exists, use traces explicitly labelled synthetic. A commodity host does not expose the proposed hardware hooks by default.

## Measurement discipline

- On a permitted host, use supported operating profiles only. Fix OS build, driver, display brightness, power source, battery charge state, refresh rate, app versions, cooling setup, starting temperature and background load. A profile name is not proof of a rail limit.
- Warm up, then record at least 20 minutes of sustained workload or loop short jobs. Use at least five independent paired repeats with randomized order, raw individual results, medians and spread. Flag inadequate thermal settling. Include a separate cold-start run. Do not pool millions of correlated frames as independent trials.
- Integrate synchronized power samples in time. Use trapezoidal integration for irregular samples. Divide total joules by delivered frames or generated tokens over matching windows. Log full-job and decode-only energy separately. For decode timing after the first generated token, use 127 remaining intervals for 128 tokens. Report missing samples, timer resolution and uncertainty. If energy is unavailable leave it unmeasured.
- Separate DC rail outputs, external FPGA, battery-side system and AC-wall energy. Never add overlapping domains. Report idle-inclusive totals and explicitly label any idle subtraction. A wall meter includes adapter losses. Record sensor coverage and calibration. Do not modify platform thermal protection. End real tests at any manufacturer-defined limit or fault.
- Store immutable input hashes, command lines without secrets, revisions and data licenses. Use [run template](../data/run-template.csv). Strip user names, paths, device IDs and private prompts before sharing.

## What should end or change the project?

If the controller only wins with future information, adjust the predictor or drop it. If static partitioning wins, publish that result. If the accelerator spends more joules per quality-matched job than GPU-only inference, remove it. If hot ambient fails, lower the sustained limit or enlarge the heat exchanger and remeasure. If no supported application stack exists, describe the result as a component study.
