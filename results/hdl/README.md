# Admission block evidence

**Icarus Verilog and VVP 13.0 stable · Yosys 0.72, fef57373c via YoWASP · Windows 11**. Executed locally. [Full log](check.log) and [replay excerpt](replay.log). The machine-specific Python executable path was replaced with `python`, and line endings and trailing whitespace were normalized. Tool build paths from the tool banner are upstream metadata.

```text
python -B rtl/check.py
```

The [script](../../rtl/check.py) prints the commands and skips missing tools. For this run the local [MSYS2 Icarus package](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-iverilog) and dependencies were checksum-checked against the UCRT64 index. The [YoWASP Yosys](https://pypi.org/project/yowasp-yosys/) wheel was 0.72.0.0.post1310 with yowasp-runtime 1.96 and wasmtime 47.0.1. Neither tool distribution is included. The installed CLI names must be on PATH. For the relocated Windows tools the invocation used the following settings from the repository root.

```powershell
$env:IVL_ROOT = '..\..\work\hdl\ucrt64\lib\ivl'
$env:YOWASP_MOUNT = '/=.'
python rtl/check.py
```

Adjust IVL_ROOT to the local helper path only if using a relocated Icarus build. Standard installations need no IVL_ROOT. See [Testing](../../reviews/TESTS.md) for direct commands and vector digest.

| Phase | Observed result | Interpretation |
|---|---|---|
| Icarus `-g2012 -Wall` | No compile warnings. 10,325/10,325 sampled edges matched. | Includes 66 resets and 714 idle edges. No separate Verilator run. |
| Generic synthesis | 1,651 cells including 18 reset-to-zero and two reset-to-one enabled flip-flops. 1,803 wire bits. Three check reports with zero problems. | Library-independent logic count for this tool and script only. ABC warned its mapped network was combinational during `scorr`. The final design retains sequential cells. No timing or power extraction. |
| Bounded SAT | Two steps, one sampled transition. 16,726 variables, 47,036 clauses, no counterexample to the assertions. | Arbitrary two-state synchronous inputs and prior DUT state. Wrapper initializes its sample marker. Covers reset, fault and denial, queue and capacity limits and conditional energy. No induction or multicycle liveness claim. |

The earlier SAT formulation stalled with 20,750 variables and 59,092 clauses. The [revised harness](../../verification/formal.sv) registers the same full-width product and checks remaining slack. Only the verification expression changed. The [RTL](../../rtl/d15_admit.sv) still requires external sensor synchronization, timeout detection and independent emergency protection.
