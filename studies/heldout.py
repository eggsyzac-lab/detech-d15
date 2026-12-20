"""Check retained validation logs and draw a paired figure without running policies."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results' / 'validation'


def read_table(name):
    with (SOURCE / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def check(raw):
    hashes = read_table('hashes.csv')
    rows = read_table('runs.csv')
    assert len(hashes) == len(rows) == 75
    seen = set()
    epochs = 0
    for h, m in zip(hashes, rows):
        case, seed, p = m['scenario'], m['seed'], m['policy']
        tag = f'{case}-{seed}'
        assert h['log'] == f'{tag}-{p}.json'
        payload = raw(h['log'])
        assert sha256(payload).hexdigest() == h['clean_a'] == h['clean_b']
        assert sha256(raw(f'{tag}.json')).hexdigest() == h['input_sha256']
        trial = json.loads(payload)
        events, jobs = trial['events'], trial['jobs']
        fg = [j for j in jobs if j['kind']=='fg']
        assert all(j['done3'] and not j['left'] for j in jobs)
        assert len(fg) in (30,60)  # nearest-rank p99 is max at these sample sizes
        assert max(j['done3']-j['release3'] for j in fg) == int(m['p99_thirds'])
        assert sum(j['done3']>j['deadline3'] for j in fg)==int(m['fg_misses'])
        assert sum(e['ai_served'] for e in events[:1000])==int(m['ai_window'])
        assert sum(e['energy_uJ'] for e in events)==int(m['energy_uJ'])
        assert sum(e['energy_uJ']>15000 for e in events)==int(m['over_epochs'])
        assert all(e['grant']*8+e['base_uJ']<=15000 for e in events)
        seen.add((case,seed,p))
        epochs += len(events)
    assert len(seen)==75 and epochs==95425
    print('PASS 15 input digests, 75 logs and', epochs, 'epochs')


def plot():
    pairs = read_table('pairs.csv')
    ordered = [(s, str(k)) for s, seeds in
               json.loads((ROOT/'validation/seeds.json').read_text()).items() for k in seeds]
    d = {(p['scenario'],p['seed'],p['baseline']): p for p in pairs}
    ink, teal, blue, warm = '#122d31','#00735e','#315c9b','#ac4128'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="810" viewBox="0 0 1080 810" role="img" font-family="Arial, sans-serif">',
           '<title>AI service and deadline misses across fifteen held-out synthetic traces</title>',
           '<desc>D15 and floor-only have identical mixed AI service. Relative to fixed, D15 has one extra miss on noisy seed 279523. All ten primary runs have rail overruns.</desc>',
           '<rect width="1080" height="810" fill="#f7faf7"/>']
    a = svg.append

    def text(x,y,t,size=16,weight=400,color=ink,anchor='start'):
        a(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')

    text(36,40,'DETECH    /    D15-01     +     HELD-OUT SIMULATION',15,700,teal)
    text(36,85,'AI service rose sharply against fixed share',33,700)
    text(36,117,'Against the simpler floor-only policy, the change was under 1% on every trace.',20)
    text(36,161,'Workload',16,700)
    text(212,161,'Seed',16,700,ink,'end')
    text(254,161,'AI credits in one second',16,700)
    for x,title,sub in [(751,'D15 AI change','vs floor-only'),(884,'Missed jobs','fixed / D15'),(1010,'Over cap','D15 epochs')]:
        text(x,161,title,16,700,ink,'middle')
        text(x,184,sub,15,400,ink,'middle')
    for i in range(6):
        x = 254 + 80*i
        a(f'<path d="M{x} 199v498" stroke="#dce6e1"/>')
        text(x,185,str(i*100)+'k' if i else '0',14,400,ink,'middle')
    for i,(case,k) in enumerate(ordered):
        y = 218+i*32+(i//5)*12
        if i%5==0:
            a(f'<path d="M36 {y-19}H1040" stroke="#aabfb6"/>')
            text(36,y+5,case.title(),18,700)
            text(36,y+28,'Stress' if case=='noisy' else 'Primary',15,400,teal)
        f,fl = d[case,k,'fixed'],d[case,k,'floor']
        good = f['four_pass']=='1'
        text(212,y+5,k,16,400,ink,'end')
        l,r = [254+int(f[col])*0.0008 for col in ('base_ai_window','d15_ai_window')]
        a(f'<path d="M{l:.2f} {y}H{r:.2f}" stroke="#87b2b4" stroke-width="3"/>')
        a(f'<rect x="{l-5:.2f}" y="{y-5}" width="10" height="10" fill="{blue}"/>')
        a(f'<circle cx="{r:.2f}" cy="{y}" r="6" fill="{teal}"/>')
        gain = float(fl['ai_gain_pct'])
        text(751,y+5,f'{gain:+.2f}%' if gain else '0.00%',16,400,ink,'middle')
        missed = f["base_fg_misses"]+'  /  '+f["d15_fg_misses"]
        text(884,y+5,missed,16,400 if good else 700,ink if good else warm,'middle')
        text(1010,y+5,f['d15_over_epochs'],16,400,ink,'middle')
    a('<path d="M36 701H1040" stroke="#aabfb6"/>')
    a(f'<rect x="36" y="723" width="11" height="11" fill="{blue}"/>')
    text(58,735,'Fixed 25%',16,700,blue)
    a(f'<circle cx="180" cy="729" r="6" fill="{teal}"/>')
    text(196,735,'D15',16,700,teal)
    text(254,735,'One extra miss on seed 279523 exceeded the 0.5 percentage point limit.',16,700,warm)
    text(36,767,'60 foreground jobs per mixed or noisy trace, 30 per render trace. Overruns include drain at 15,000 µJ/ms.',16)
    text(36,792,'D15-01/replay-1    /    Each credit is 64 KiB    /    Source files in results/validation — pairs.csv and runs.csv',14)
    (ROOT/'figures/heldout.svg').write_bytes(('\n'.join(svg+['</svg>',''])).encode())


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, help='Optional companion ZIP or directory of JSON files')
    args = p.parse_args()
    if args.raw and args.raw.is_dir():
        check(lambda f:(args.raw/f).read_bytes())
    elif args.raw:
        with ZipFile(args.raw) as z:
            check(z.read)
    plot()
