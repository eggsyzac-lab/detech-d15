"""Verify the archived D15-02 validation logs and generate the primary comparison."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'results/phase2/validation'
CHART = ROOT / 'figures/d15-02.svg'


def table(name):
    with (DATA / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def verify():
    inputs = json.loads((ROOT / 'phase2/validation/traces.json').read_bytes())
    expected = {k + '.json': v for k, v in inputs.items()}
    runs = {f"{r['scenario']}-{r['seed']}-{r['policy']}.json": r for r in table('runs.csv')}
    for row in table('hashes.csv'):
        name = row['log']
        if (name in expected or row['clean_a'] != row['clean_b'] or
                row['input_sha256'] != inputs[name.rsplit('-', 1)[0]]):
            raise ValueError(name)
        expected[name] = row['clean_a']
    if len(inputs) != 20 or len(expected) != 200 or len(runs) != 180:
        raise ValueError('unexpected manifest size')
    with ZipFile(DATA / 'D15-02-raw.zip') as raw:
        if sorted(raw.namelist()) != sorted(expected):
            raise ValueError('archive inventory mismatch')
        for name, target in expected.items():
            content = raw.read(name)
            if sha256(content).hexdigest() != target:
                raise ValueError(f'hash changed for {name}')
            if name not in runs:
                continue
            row = runs[name]
            result = json.loads(content)
            es = result['events']
            energy = [3500 + e['leak_uJ'] + e['aux_uJ'] + 5 * e['fg_served'] +
                      8 * e['ai_served'] for e in es]
            if energy != [e['energy_uJ'] for e in es]:
                raise ValueError(f'energy cost mismatch for {name}')
            metrics = dict(energy_uJ=sum(energy), peak_uJ=max(energy),
                           over_epochs=sum(x > 15000 for x in energy),
                           common_uJ=sum(energy)+5500*(3000-len(es)),
                           ai_window=sum(e['ai_served'] for e in es[:1000]),
                           ai_done_window=sum(j['kind'] == 'ai' and j['done3'] is not None
                                              and j['done3'] <= 3000 for j in result['jobs']))
            if any(int(row[k]) != v for k, v in metrics.items()):
                raise ValueError(f'score mismatch for {name}')
    print('Verified 20 inputs and 180 raw logs against two source-only passes')


def chart():
    data = [r for r in table('runs.csv') if r['scenario'] in ('mixed', 'render')
            and r['policy'] in ('legacy', 'd15_02')]
    by_policy = {p: {(r['scenario'], int(r['seed'])): r for r in data if r['policy'] == p}
                 for p in ('legacy', 'd15_02')}
    old, new = by_policy.values()
    if old.keys() != new.keys() or len(new) != 10:
        raise ValueError('missing pair')
    ink, grey, teal, red = '#102d41', '#456175', '#006c61', '#ad4127'
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="520" viewBox="0 0 1080 520">',
             '<title>Primary D15-02 comparison across ten synthetic traces</title>',
             '<desc>The old and new maximum consecutive waits by trace, actual AI credits '
             'and energy to finish the same work. All new waits are below 100 ms.</desc>',
             '<rect width="1080" height="520" fill="#f7fafb"/>',
             '<g font-family="Segoe UI,Arial,sans-serif" font-size="16">']

    def text(x, y, value, size=16, color=ink, align='start', weight=400):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                     f'fill="{color}" text-anchor="{align}">{value}</text>')

    def line(x, y, x2, y2, color, w=1):
        parts.append(f'<path d="M{x} {y} L{x2} {y2}" stroke="{color}" stroke-width="{w}"/>')

    text(34, 40, 'Longest wait for AI service', 27, ink, weight=700)
    text(34, 70, 'Each row pairs identical requests and service capacity. A dot marks the longest unserved stretch for any job.', 16, grey)
    text(34, 115, 'Workload', 15, grey, weight=600)
    text(202, 115, 'D15-01', 15, red, weight=700)
    text(277, 115, 'D15-02', 15, teal, weight=700)
    text(845, 115, 'AI credits¹', 15, grey, 'end', 600)
    text(1040, 115, 'Energy to finish²', 15, grey, 'end', 600)
    for ms in (0, 100, 200, 300, 400):
        x = 200 + ms*1.25
        line(x, 137, x, 453, '#e19360' if ms == 100 else '#d6e2e7', 2 if ms == 100 else 1)
        text(x, 475, f'{ms} ms', 13, red if ms == 100 else grey, 'middle')
    text(655, 115, 'Wait in ms', 15, grey, 'end')
    for i, key in enumerate(sorted(old)):
        scenario, seed = key
        y = 157 + 30*i + (12 if i >= 5 else 0)
        if i in (0, 5):
            line(34, y-20, 1040, y-20, '#bdcdd7')
        text(34, y+5, scenario.capitalize() if i in (0, 5) else '', 15, ink, weight=600)
        text(168, y+5, seed, 15, grey, 'end')
        a, b = old[key], new[key]
        t0, t1 = (int(r['max_gap3'])/3 for r in (a, b))
        x0, x1 = (round(200 + 1.25*t, 2) for t in (t0, t1))
        line(x0, y, x1, y, '#adc2cb', 3)
        for x, c in [(x0, red), (x1, teal)]:
            parts.append(f'<circle cx="{x}" cy="{y}" r="5.5" stroke="white" fill="{c}"/>')
        text(x0+11, y+5, f'{t0:.1f}', 13, red)
        text(x1-10, y+5, f'{t1:.1f}', 13, teal, 'end')
        gain = int(b['ai_window']) - int(a['ai_window'])
        energy = int(b['energy_uJ']) - int(a['energy_uJ'])
        text(845, y+5, f'{gain:+,}' if gain else '0', 16, ink, 'end')
        text(1040, y+5, f'{energy/1000:+.3f} mJ', 16, red if energy > 0 else teal, 'end')
    text(34, 504, '¹ Change in 64 KiB credits in one second.   ² D15-02 minus D15-01, including drain.   Orange line marks the 100 ms threshold.', 14, grey)
    parts.append('</g></svg>')
    return ('\n'.join(parts)+'\n').encode()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write', action='store_true', help='regenerate the chart after archive checks')
    args = ap.parse_args()
    verify()
    if args.write:
        CHART.write_bytes(chart())
    elif CHART.read_bytes() != chart():
        raise ValueError('chart differs')
