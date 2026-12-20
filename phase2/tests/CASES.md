# Prospective D15-02 check cases

Testing agent. Recorded before opening the engine and before running any replay. Inputs are hand-built traces or development seed 42. No held-out seeds.

1. Enumerate spend for service 0…6, energy 0…32 µJ, foreground and optional requests 0…4, optional cost 4, 8 and 16 µJ. Choose the lexicographically largest affordable (foreground, AI) and return unspent µJ. Check exact 13 µJ for one of each at cost 8, one unit less, oversized inputs and malformed negative or fractional values.
2. Force an impossible 1 W static budget. Keep real violations in the log and observe no grants or transfers. Check every subslot against fresh headroom including a late foreground release and guard equality. A grant must never be charged for unconsumed credits.
3. Simultaneous AI releases under zero supply lasting 299, 300 and 301 thirds. One alert per streak at the end of the 300th denied third. Count everyone waiting, including followers, even during HOLD. Reconstruct both positive service and cumulative 64-credit progress from slices. Verify a trickle of 63 credits, a 64th credit, a subsequent drought, a completion smaller than 64, 300-third moving windows and priority rescue versus no service under block.
4. Verify age 2/3/255, invalid sample, seven-tick cool recovery followed by interruption, release on the eighth valid tick, sustained hot restart, missing supply and denied jobs with positive authorization. Check that only service clears a denial.
5. Change unreleased staged job sizes and future supply and verify identical prefix decisions, transfers and alerts. Confirm late arrivals stay unserved until release. Check whole-frame deadlines and one miss per frame, drain and common horizon, idle draw, cumulative energy and per-job conservation.
