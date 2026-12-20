"""Independent analytical checks. No production modules or replay logs required."""
from argparse import ArgumentParser
import csv
from fractions import Fraction as F
from io import StringIO
from itertools import product
from math import exp, log, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'data'


def require(condition, note):
    if not condition:
        raise ValueError(note)


def read(name):
    with (DATA / name).open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def check_inputs():
    expected = dict(quiet=8, game=15, render_gpu=15, render_cpu=15, decode=12, mixed=15)
    for row in read('power-targets.csv'):
        total = sum(F(row[k + '_W']) for k in ('cpu', 'gpu', 'ai', 'fabric_cache_io', 'dram'))
        require(total == F(row['total_W']) == expected.pop(row['profile']), row)
    require(not expected, expected)
    cases = set(product((25, 35, 40), (8, 12, 15, 20), (F('2.5'), F(3), F(4))))
    grid = [['inlet_C', 'rail_W', 'R_K_W', 'steady_C', 'margin_K', 'Rmax_exact', 'meets_goal']]
    for row in read('thermal-screen.csv'):
        a, p, r = (F(row[k]) for k in ('inlet_C', 'rail_W', 'R_K_per_W'))
        cases.remove((a, p, r))
        steady, limit = a + p*r, (75-a)/p
        require(F(row['steady_C']) == steady, row)
        require(abs(F(row['R_for_75C_K_per_W'])-limit) <= F(5, 10**6), row)
        require(int(row['within_75C_objective']) == (steady <= 75), row)
        grid.append([a, p, float(r), float(steady), float(75-steady), limit, int(steady <= 75)])
    require(not cases, cases)
    return grid


def leakage_equilibrium(air, resistance):
    # Illustrative 13 W non-leakage + 2 W leakage at 60 C, doubling per 25 K.
    beta = log(2) / 25
    def residual(temp):
        return 13 + 2 * exp(beta*(temp-60)) - (temp-air)/resistance
    # Minimum of convex net heating. Only the lower root is locally stable.
    lo, hi = air, 60 + log(1 / (2*resistance*beta)) / beta
    if hi <= air or residual(hi) >= 0:
        return ['no_stable_root', 'NA', 'NA']
    for _ in range(80):
        mid = (lo + hi)/2
        if residual(mid) > 0:
            lo = mid
        else:
            hi = mid
    gain = resistance * 2 * beta * exp(beta*(hi-60))
    require(abs(residual(hi)) < 1e-10 and gain < 1, 'unstable lower root')
    return [f'{hi:.6f}', f'{(hi-air)/resistance:.6f}', f'{gain:.6f}']


def two_node(t, tj=60, ts=55, air=35, pj=14, ps=1,
             rjs=0.45, rsa=2.55, cj=1.5, cs=10.5):
    """Step response from both real eigenmodes and initial time derivatives."""
    ss = air + (pj + ps)*rsa
    sj = ss + pj*rjs
    a, b, c = 1/(cj*rjs), 1/(cs*rjs), 1/(cs*rsa)
    tr = -(a+b+c)
    disc = sqrt(tr*tr - 4*a*c)
    slow, fast = (tr+disc)/2, (tr-disc)/2
    def evolve(x, eq, dx):
        amp_slow = (dx - fast*(x-eq))/disc
        amp_fast = x - eq - amp_slow
        integral = (eq*t + amp_slow*(exp(slow*t)-1)/slow
                    + amp_fast*(exp(fast*t)-1)/fast)
        return eq+amp_slow*exp(slow*t)+amp_fast*exp(fast*t), integral
    j, _ = evolve(tj, sj, pj/cj-a*(tj-ts))
    s, area = evolve(ts, ss, ps/cs+b*(tj-ts)-c*(ts-air))
    rejected = (area-air*t)/rsa
    require(abs(cj*(j-tj) + cs*(s-ts) + rejected - (pj+ps)*t) < 1e-8, 'energy')
    return j, s, rejected


def tables():
    grid = check_inputs()
    yield 'screen.csv', grid
    print('Power targets 6/6 and screen 36/36 verified. At or below 75 C:',
          sum(x[-1] for x in grid[1:]))
    leak = [['inlet_C', 'R_K_W', 'fixed_15W_C', 'feedback_C', 'feedback_W', 'loop_gain']]
    for air, r in product((25, 35, 40), (2.5, 3, 4)):
        leak.append([air, r, air+15*r, *leakage_equilibrium(air, r)])
    yield 'leakage.csv', leak
    modes = [['time_s', 'Tj_C', 'Ts_C', 'rejected_J']]
    for t in (0, 0.001, 0.1, 1, 10, 36, 180, 1000):
        modes.append([t, *[f'{x:.9f}' for x in two_node(t)]])
    yield 'modes.csv', modes
    width = [['bus_bits', 'eff_pct', 'pin_GB_s', 'shared_GB_s', 'gross_credits_ms', 'residual_B_ms']]
    for bits, pct in product((64, 128), (50, 65, 80)):
        pins = 8533 * 10**6 * bits // 8
        shared = pins*pct//100
        width.append([bits, pct, pins/1e9, shared/1e9, *divmod(shared//1000, 65536)])
    yield 'bandwidth.csv', width
    kv = 2*28*2*(1536//12)*4096*2
    require(kv == 112*2**20, 'KV units')
    traffic = 1120000000 + kv
    sw = (0.7/0.8)**2
    checks = {
        'one_node_20W_10s_C': 95 - 25*exp(-10/36),
        'cool_82_to_75_at_12W_s': 36*log((82-71)/(75-71)),
        '15W_1s_rise_fraction': 1-exp(-1/36),
        'mixed_AI_allocation_credits_ms': 1500//8,
        'AI_pJ_per_byte': 8e6/65536,
        'KV_bytes': kv,
        'decode_assumption_bytes_per_token': traffic,
        'decode_assumption_credits_ms_at_10_tokens_s': traffic*10/65536/1000,
        'decode_assumption_W_at_8uJ_10_tokens_s': traffic*10/65536*8e-6,
        'switching_energy_ratio': sw,
        'switching_power_ratio': sw*0.85,
        'break_even_background_to_switching_ratio': (1-sw)/(1/0.85-1),
        'graphite_10um_K_W_square': 1/(1950*10e-6),
        'graphite_50um_K_W_square': 1/(1300*50e-6),
        'TIM_35psi_K': 15*0.04,
        'TIM_below10psi_K': 15*0.06,
    }
    for t in (25, 75, 85):
        checks[f'ideal_SS_at_{t}C_mV_dec'] = 1e3*log(10)*1.380649e-23*(t+273.15)/1.602176634e-19
    yield 'bounds.csv', [['quantity', 'derived_value']] + [[k, f'{v:.12g}'] for k,v in checks.items()]


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--write', action='store_true', help='regenerate tables after input checks')
    for_write = parser.parse_args().write
    for name, rows in tables():
        out = StringIO()
        csv.writer(out, lineterminator='\n').writerows(rows)
        path = HERE / name
        if for_write:
            path.write_bytes(out.getvalue().encode())
        else:
            require(path.read_text(encoding='utf-8') == out.getvalue(), 'table mismatch '+name)
        print(name, len(rows)-1, 'derived rows')
