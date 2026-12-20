"""Deterministic exogenous arrivals and post-overhead physical supply."""
import json
from random import Random

STOCHASTIC = ('mixed', 'render', 'noisy')
STRESS = ('constant', 'cold', 'hot', 'collapse', 'late', 'recovery', 'intermittent',
          'dropout', 'blocked', 'alternating', 'lockout', 'long_render', 'pressure')
DEFAULT = dict(window_ms=1000, drain_ms=2000, cap_W=15, inlet_C=35, R_mK_W=3000,
               bus_bits=128, efficiency=65, cost_uJ=8, demand_pct=0, supply_pct=0,
               H=64, initial_j_C=60, initial_s_C=55, sensor_delay_ms=1)
VARIANTS = {
    'cold': dict(initial_j_C=35, initial_s_C=35),
    'hot': dict(initial_j_C=82, initial_s_C=76),
    'lockout': dict(initial_j_C=85, initial_s_C=84, inlet_C=40, R_mK_W=4000),
    'recovery': dict(initial_j_C=81, initial_s_C=55),
    'long_render': dict(window_ms=10000),
}


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)
            + '\n').encode('utf-8')


def _int(n, low, high):
    if type(n) is not int or not low <= n <= high:
        raise ValueError(f"expected integer in [{low}, {high}], got {n!r}")


def nominal(c):
    """Integer gross credits per ms at effective transfer efficiency."""
    return 8533 * 1000 * c['bus_bits'] * c['efficiency'] // (8 * 100 * 65536)


def resolve(config):
    if not isinstance(config, dict) or 'scenario' not in config:
        raise ValueError('configuration needs scenario')
    s = config['scenario']
    if s not in STOCHASTIC + STRESS or set(config) - DEFAULT.keys() - {'scenario'}:
        raise ValueError('unknown scenario or parameter')
    c = {**DEFAULT, **VARIANTS.get(s, {}), **config}
    for k, minimum, maximum in (
        ('window_ms', 1, 120000), ('drain_ms', 0, 2000), ('cap_W', 1, 20),
        ('inlet_C', 0, 50), ('R_mK_W', 1000, 5000), ('efficiency', 1, 100),
        ('bus_bits', 64, 128), ('cost_uJ', 1, 32), ('demand_pct', -100, 100),
        ('supply_pct', -100, 100), ('initial_j_C', 0, 125),
        ('initial_s_C', 0, 125), ('sensor_delay_ms', 0, 255), ('H', 0, 65535)
    ):
        _int(c[k], minimum, maximum)
    if c['bus_bits'] not in (64, 128) or c['H'] > nominal(c):
        raise ValueError('unsupported bus or protected traffic above nominal bandwidth')
    return c


def period(c):
    return 100 if c['scenario'] in ('render', 'long_render') else 50


def generate(config, seed):
    c = resolve(config)
    _int(seed, 0, 2**63 - 1)
    rng = Random(seed)
    s, end, p = c['scenario'], c['window_ms'], period(c)
    jobs = []
    for j, t in enumerate(range(0, end * 3, p)):
        credits, delay = 11500, 0
        if s == 'mixed':
            credits = rng.randint(7000, 17000)
        elif s == 'render':
            credits = rng.randint(21000, 38500)
        elif s == 'noisy':
            credits, delay = rng.randint(4500, 20000), rng.randint(0, 10)
        elif s == 'long_render':
            credits = 28000
        elif s == 'pressure':
            credits = 20200
        elif s == 'alternating':
            credits = 6500 if j % 2 == 0 else 18500
        elif s == 'late' and j % 4 == 3:
            delay, credits = 35, 9500
        if t + delay < end * 3:
            jobs.append(dict(id=f'f{j:05d}', kind='fg', release3=t+delay,
                             deadline3=t+p, credits=credits))
    for j, t in enumerate(range(0, end, 50)):
        if s == 'intermittent' and j % 5:
            continue
        credits = rng.randint(20000, 27000) if s in STOCHASTIC else 23000
        jobs.append(dict(id=f'a{j:05d}', kind='ai', release3=t*3,
                         deadline3=None, credits=credits))
    jobs.sort(key=lambda x: (x['release3'], x['id']))
    usable = nominal(c) - c['H']
    supply = []
    for ms in range(end + c['drain_ms']):
        rate = 100
        if ms < end:
            if s in STOCHASTIC:
                rate = rng.randint(50 if s == 'noisy' else 88, 105)
            elif s in ('collapse', 'blocked') and 200 <= ms < 370:
                rate = 0 if s == 'blocked' else 25
        valid = int(s != 'dropout' or not 100 <= ms < 220)
        age = 3 if s == 'dropout' and 350 <= ms < 380 else c['sensor_delay_ms']
        supply.append(dict(A=usable * rate // 100, valid=valid, age_ms=age))
    return dict(config=c, seed=seed, jobs=jobs, supply=supply)


def validate(tr):
    """Reject malformed traces separately from representable sensor faults."""
    if not isinstance(tr, dict) or set(tr) != {'config', 'seed', 'jobs', 'supply'}:
        raise ValueError('invalid trace header')
    _int(tr['seed'], 0, 2**63 - 1)
    c = resolve(tr['config'])
    if c != tr['config'] or not isinstance(tr['jobs'], list):
        raise ValueError('trace requires full configuration and job list')
    if (not isinstance(tr['supply'], list)
            or len(tr['supply']) != c['window_ms'] + c['drain_ms']):
        raise ValueError('supply must span the measurement and drain intervals')
    for e in tr['supply']:
        if not isinstance(e, dict) or set(e) != {'A', 'valid', 'age_ms'}:
            raise ValueError('invalid supply row')
        _int(e['A'], 0, 4096)
        _int(e['valid'], 0, 1)
        _int(e['age_ms'], 0, 255)
    names = set()
    for j in tr['jobs']:
        if not isinstance(j, dict) or set(j) != {'id','kind','release3','deadline3','credits'}:
            raise ValueError('invalid job row')
        if not isinstance(j['id'], str) or not j['id'].isalnum() or j['id'] in names:
            raise ValueError('job IDs must be unique alphanumeric strings')
        names.add(j['id'])
        _int(j['release3'], 0, c['window_ms'] * 3 - 1)
        _int(j['credits'], 1, 2**32 - 1)
        if j['kind'] == 'fg':
            _int(j['deadline3'], j['release3']+1, 3 * c['window_ms'] + 765)
        elif j['kind'] != 'ai' or j['deadline3'] is not None:
            raise ValueError('invalid job class or AI deadline')
