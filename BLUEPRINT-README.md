# DETECH D15

**Can a laptop processor share a 15 W budget among games, 3D rendering and local AI while keeping foreground work responsive?**

D15 is a proposed Windows laptop system-on-chip and a small digital circuit experiment. The central question is whether background AI should wait when a frame is near its deadline, the laptop is hot or the remaining energy budget is small.

![Proposed integrated laptop processor](figures/architecture.svg)

**Status · v0.1 research blueprint · 18 December 2026.** All D15 performance, power, noise and temperature goals are unverified. This edition contains architecture drawings, engineering calculations, design choices, a digital interface contract and directed examples. Implementation, simulation, FPGA validation and silicon fabrication are future work. The name is provisional.

## Read in this order

1. [Illustrated blueprint](D15-Blueprint.pdf) and [architecture decisions](docs/ARCHITECTURE.md)
2. [Materials, device physics and benchmark evidence](docs/RESEARCH.md) and [37 sources](docs/SOURCES.md)
3. [First digital circuit](docs/CONTROLLER.md) and [20 directed test cases](data/controller-vectors.csv)
4. [Workload and falsification plan](docs/TEST-PLAN.md), [power targets](data/power-targets.csv) and [empty run log](data/run-template.csv)
5. [Codex implementation brief](D15-Codex-Prompt.md) and [release checklist](docs/RELEASE.md)

The [CPU, GPU and AI paths](docs/COMPUTE.md) include a closer look at how work moves through each engine. The [thermal calculations](data/thermal-screen.csv) cover 36 idealized steady-state cases.

The [controller](figures/controller.svg) and [thermal path](figures/thermal.svg) are editable vector diagrams. The power boundary includes logic and memory devices. A whole laptop also powers its display, storage, cooling, converters and other hardware.

## First experiment

Open this folder in Codex. The [team instructions](AGENTS.md) and [master prompt](D15-Codex-Prompt.md) separate research, engineering, testing, validation and independent critique. Start the project with this request.

> Read AGENTS.md and execute D15-Codex-Prompt.md. Delegate the six specialist roles where available, keep the work local and report which checks actually ran.

Start with an offline model and a small synthesizable controller. A supported Windows machine can host the work using existing drivers. Full CPU, graphics and production Windows integration are separate engineering programs. No hardware purchase is needed to start this experiment.

## Public use

The package contains original study material and external references. It includes no vendor IP cores, model weights, game content, closed process kits or third-party benchmark binaries. No project license has been selected yet. Public visibility alone does not grant a general reuse license [E4].
