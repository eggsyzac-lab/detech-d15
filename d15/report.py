"""Reproducible replay bundles with deterministic regeneration of raw rows."""
import csv
from hashlib import sha256
from . import MODEL
from .trace import STRESS, STOCHASTIC, generate, canonical
from .sim import POLICIES, run


def table(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def workloads(mode, cfg, seed):
    if mode == 'simulate':
        trace = generate(cfg, seed)
        yield trace['config']['scenario'], trace
    elif mode == 'dev':
        for name in STOCHASTIC + STRESS:
            yield name, generate(dict(scenario=name), seed)
        # Exploratory counterexample. Tiny late arrival plus pessimistic cold prior.
        trace = generate(dict(scenario='constant', window_ms=8), seed)
        trace['jobs'] = [
            dict(id='a', kind='ai', release3=21, deadline3=None, credits=322),
            dict(id='f', kind='fg', release3=21, deadline3=50, credits=850)]
        yield 'cold_prior', trace
    else:
        base = dict(scenario='mixed')
        yield 'nominal', generate(base, seed)
        for key, levels in (
            ('cap_W', [8,12,20]), ('inlet_C', [25,40]), ('R_mK_W', [2500,4000]),
            ('efficiency', [50,80]), ('bus_bits', [64]), ('cost_uJ', [4,16]),
            ('demand_pct', [-50,-25,-10,10,25,50]),
            ('supply_pct', [-50,-25,-10,10,25,50])
        ):
            for value in levels:
                yield f'{key}_{value}', generate({**base, key:value}, seed)
        for name, overrides in (
            ('hot_thin', dict(inlet_C=40, R_mK_W=4000, initial_j_C=82, initial_s_C=75)),
            ('narrow_bus', dict(efficiency=50, bus_bits=64, cap_W=12)),
            ('optimistic', dict(demand_pct=-25, supply_pct=25)),
            ('expensive_ai', dict(cost_uJ=16, cap_W=8, inlet_C=40)),
        ):
            yield name, generate({**base, **overrides}, seed)


def campaign(mode, config, seed, out):
    out.mkdir(parents=True, exist_ok=True)
    rows, manifest = [], {}
    for name, trace in workloads(mode, config, seed):
        c = trace['config']
        manifest[name] = dict(config=c, sha256=sha256(canonical(trace)).hexdigest())
        if name == 'cold_prior':
            manifest[name]['jobs'] = trace['jobs']
        raw = {}
        for policy in POLICIES:
            r = run(trace, policy)
            rows.append(dict(case=name, policy=policy, **r['metrics']))
            if mode == 'simulate':
                raw[policy] = r
        if raw:
            from .plots import draw
            for key in ('jobs','events'):
                table(out/f'{key}.csv', [dict(policy=p, **e)
                                        for p in POLICIES for e in raw[p][key]])
            (out/'trace.json').write_bytes(canonical(trace))
            draw(out, raw, seed, name)
    table(out/'metrics.csv', rows)
    summary = dict(model=MODEL, seed=seed, mode=mode, evidence='simulation',
                   inputs=manifest, metrics=rows)
    (out/'summary.json').write_bytes(canonical(summary))
    if mode == 'sweep':
        screen = [dict(inlet_C=t, rail_W=p, R_K_W=r, steady_C=t+p*r,
                       evidence='derived constant power, no feedback')
                  for t in (25,35,40) for p in (8,12,15,20) for r in (2.5,3,4)]
        table(out/'ungated.csv', screen)
    title = dict(simulate='Single trace', dev='Development cases', sweep='Sensitivity sweep')[mode]
    noun = 'input' if len(manifest) == 1 else 'inputs'
    lines = [f'# {title} · synthetic replay', '',
             f'{MODEL} · simulation · seed {seed} · {len(manifest)} {noun} × five policies', '',
             'AI counts actual credits in the fixed window. Total rail energy includes drain. '
             'Compare joules only between complete active policies on the same input. '
             'FG-only excludes AI. An incomplete tail covers completed jobs only.', '',
             'Each credit is 65,536 bytes. An overrun is a modeled epoch above its target. '
             'Stalls count distinct denial streaks reaching 100 ms.', '',
             'See [full metrics](metrics.csv) and [inputs and hashes](summary.json).', '']
    if mode == 'sweep':
        lines += ['The [ungated screen](ungated.csv) uses constant rail power. '
                  'The table below uses transient thermal feedback. '
                  'The nominal case supplies all reference levels. Four interactions follow the one-factor tests.', '']
    if mode == 'simulate':
        lines += ['[Events](events.csv) · [Jobs](jobs.csv) · [Exact input](trace.json) · '
                  '[Misses](misses.svg) · [Junction temperature](temperature.svg) · [Energy](energy.svg)', '']
    lines += ['| Input | Policy | AI credits | FG misses / jobs | p99 ms | J | Drain ms | Left FG / AI | Stalls | Overruns |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m in rows:
        tail = '—' if m['p99_ms'] is None else f"{m['p99_ms']:.3f}"
        lines.append(f"| {m['case']} | {m['policy']} | {m['ai_window']:,} | "
                     f"{m['fg_misses']} / {m['fg_jobs']} | {tail} | {m['energy_uJ']/1e6:.6f} | "
                     f"{m['drain_ms']} | {m['fg_left']:,} / {m['ai_left']:,} | "
                     f"{m['stalls']} | {m['over_epochs']} |")
    (out/'README.md').write_bytes(('\n'.join(lines)+'\n').encode('utf-8'))
    print(f'{mode} seed {seed}: {len(manifest)} synthetic inputs, {len(rows)} runs')
