"""Recount validation summaries only. No policy simulation or parameter changes."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'results' / 'validation'


def rows(name):
    with (ROOT / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def check():
    hashes = rows('hashes.csv')
    assert len(hashes) == 75 and all(r['clean_a'] == r['clean_b'] for r in hashes)
    runs = rows('runs.csv')
    data = {(r['scenario'], r['seed'], r['policy']): r for r in runs}
    assert len(data) == len(runs) == 75
    print('scenario policy misses window_overruns total_overruns stalls')
    for scenario in ('mixed', 'render', 'noisy'):
        for policy in ('fg', 'fixed', 'floor', 'd15'):
            subset = [r for r in runs if r['scenario'] == scenario and r['policy'] == policy]
            assert len(subset) == 5
            print(scenario, policy, *(sum(int(r[k]) for r in subset) for k in
                                     ('fg_misses', 'window_over_epochs', 'over_epochs', 'stalls')))
    print('scenario seed comparator four_pass idle_break_even_W')
    pairs = rows('pairs.csv')
    assert len(pairs) == 30
    for pair in pairs:
        s, seed, p = (pair[k] for k in ('scenario', 'seed', 'baseline'))
        b, d = (data[s, seed, who] for who in (p, 'd15'))
        for k in ('fg_requested', 'ai_requested', 'fg_jobs', 'ai_jobs'):
            assert d[k] == b[k]
        assert b['complete'] == d['complete'] == 'True' and int(b['ai_window']) > 0
        assert all(int(r[k]) == 0 for k in ('fg_left', 'ai_left') for r in (d, b))
        saved = int(b['energy_uJ']) - int(d['energy_uJ'])
        earlier = int(b['drain_ms']) - int(d['drain_ms'])
        passes = (10*int(d['ai_window']) >= 11*int(b['ai_window'])
                  and 20*int(d['p99_thirds']) <= 21*int(b['p99_thirds'])
                  and 200*(int(d['fg_misses'])-int(b['fg_misses'])) <= int(b['fg_jobs'])
                  and saved >= 0)
        assert int(pair['four_pass']) == passes
        if s == 'mixed' and p == 'floor':
            for k in ('ai_window', 'p99_thirds', 'fg_misses', 'energy_uJ'):
                assert d[k] == b[k]
        print(s, seed, p, int(passes), round(saved/(1000*earlier), 6) if earlier > 0 else '-')


if __name__ == '__main__':
    check()
