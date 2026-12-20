# D15-02 dispatch guard

**Simulated and formally checked combinational arithmetic.** The [module](d15_spend.sv) implements the 5 µJ foreground and 8 µJ AI specialization of [spend](../engine.py). The caller provides 13-bit available slots and eligible requests, and a 16-bit remaining budget in µJ. Outputs are foreground and AI grants and the residual energy. The foreground request presented here already includes the scheduler's reservations.

Take the smaller of offered capacity, foreground demand and floor(room / 5). Subtract the cost and clip AI against the residual slots, its own request and floor(left / 8). For unsigned room ≤ 65,535, multiplication by 52,429 followed by an 18-bit shift exactly implements the first floor. The scaled product equals room/5 + room/(5 × 262,144). The extra term is below 0.05 and the largest fractional part of room/5 is 0.8. The unshifted product fits 32 bits. The second division is a three-bit shift. Background energy is already reserved at the input.

## Reproduce at the project root

```text
python -B -m phase2.rtl.vectors
iverilog -g2012 -Wall -s tb -o build/spend.vvp phase2/rtl/d15_spend.sv phase2/rtl/tb.sv
vvp build/spend.vvp
yosys -Q -T -s phase2/rtl/prove.ys
yosys -Q -T -s phase2/rtl/synth.ys
```

Windows 11 local run with [the same relocated Icarus 13 and YoWASP Yosys 0.72 tools](../../results/hdl/README.md) as D15-01. Use the local IVL library directory with `iverilog -B` and `vvp -M -` when reproducing with relocated tools. The log excerpts normalize whitespace and omit local paths.

| Check | Result |
|---|---|
| [Differential transactions](vectors.py) and [testbench](tb.sv) | 65,536 budget cases, 10,000 random slot and demand cases, 25,020 actual replay slices from six development cases. All 100,556 matched |
| [Combinational proof](prove.sv) | Yosys SAT verified request bounds, slot bound, cost bound, residual identity and priority-maximal service for arbitrary two-state inputs. No clock or reachability assumptions |
| Generic synthesis without ABC | 1,430 generic cells, zero structural check errors. The constant multiply is a cost worth comparing against a sequential divider |

[Captured output](../../results/phase2/hdl.log) covers this block only. The queue, age histories, rolling allocator, guard state, energy estimator, epoch handoff and thermal recurrence remain in the software system. Correct physical deployment requires charging transfers once, preserving outstanding work across boundaries and refusing stale or duplicated budgets. Neither the SAT proof nor generic cell counts establish timing, silicon area, power, clock speed or thermal compliance.
