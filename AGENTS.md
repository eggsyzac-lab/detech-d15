# DETECH D15 research workflow

When asked to run the D15 prototype project, use the [master prompt](D15-Codex-Prompt.md) as the experiment brief. For narrower requests, work only on the requested part.

## Working agreements

- The lead coordinates six specialist roles covering research, physics and materials, engineering, testing, validation and critique. The master prompt assigns files and defines the order of work. Record which roles actually ran. If separate workers are unavailable, disclose sequential review.
- Preserve the original [circuit contract](docs/CONTROLLER.md), [directed cases](data/controller-vectors.csv) and [evaluation plan](docs/TEST-PLAN.md). Document any proposed changes separately. Keep development cases apart from the held-out comparison.
- Engineering owns the implementation. Testing derives independent expected outputs. Validation reproduces the run and recomputes metrics from raw events. Critique challenges conclusions. Preserve any unresolved disagreement in the final report.
- Label assumptions, calculations, simulations and measurements separately. Report unexpected results, missing tools and skipped checks. Record the exact commands and evidence needed to reproduce each claim.
- This research brief covers local work. Leave public release, repository changes on GitHub and licensing decisions to the owner unless explicitly instructed otherwise.

For future sessions, resume from the latest plan and review records if present. Verify the recorded revision and test state before relying on past results.
