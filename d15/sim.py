"""Causal service replay with finite queues and a delayed thermal sensor."""
from collections import defaultdict, deque
from dataclasses import replace
from math import exp
from .controller import Inputs, State, fixed
from .thermal import two
from .trace import nominal, period, validate

POLICIES = ('fg', 'fixed', 'greedy', 'floor', 'd15')


def quantile(values, percent):
    return sorted(values)[(len(values)*percent + 99)//100 - 1] if values else None


def admit(policy, state, x, cost):
    """Shared guards, varying only the reservation and optional cost."""
    d = fixed(state, x)
    if d.reduce or policy == 'fg':
        return replace(d, grant=0)
    s = x.B - x.H
    if policy == 'fixed':
        free = s // 4
    elif policy == 'greedy':
        free = s
    else:
        if cost == 8 and policy == 'd15':
            return d
        reserve = min(x.D, (3*s + 3) // 4)
        if policy == 'd15':
            reserve = max(reserve, x.D - (x.N-1)*s)
        free = s - reserve
    return replace(d, grant=min(x.Q, free, (x.cap_uJ-x.base_uJ)//cost))


def _serve(queue, budget, end3, history=None):
    used = 0
    while queue and used < budget:
        job = queue[0]
        part = min(job['left'], budget-used)
        job['left'] -= part
        used += part
        if not job['left']:
            job['done3'] = end3
            queue.pop(0)
            if history is not None:
                history.append(job['credits'])
    return used


def _forecast(queue, history, F, now3, c):
    p = period(c)
    if queue:
        head = queue[0]
        deadline = head['deadline3']
        served = head['credits'] - head['left']
        demand = quantile(history, 90) if history else (23000 if p == 100 else 11500)
        demand = max(F, demand*(100+c['demand_pct'])//100 - served)
    else:
        deadline = (now3//p+1)*p
        demand = 0
    # Carry all overdue work. At fractional expiry, plan against the next
    # service window, leaving each actual job's deadline unmodified.
    remain3 = deadline - now3
    if remain3 < 3:
        deadline += ((3-remain3+p-1)//p)*p
    return min(2**32-1, demand), min(255, (deadline-now3)//3), remain3


def _power(Tj, D, S, cap):
    leak = round(500*exp((Tj-60)/40))
    nondeferrable = 3500 + leak + 5*min(D, S)
    aux = min(1500, max(0, cap-nondeferrable))
    return leak, aux, min(65535, nondeferrable+aux)


def run(trace, policy):
    validate(trace)
    if policy not in POLICIES:
        raise ValueError('unknown policy')
    c = trace['config']
    ms_end, H, cap = c['window_ms'], c['H'], c['cap_W']*1000
    jobs = [dict(j, left=j['credits'], done3=None) for j in trace['jobs']
            if policy != 'fg' or j['kind'] == 'fg']
    arrivals = defaultdict(list)
    for job in jobs:
        arrivals[job['release3']].append(job)
    fg, ai, events = [], [], []
    history = deque(maxlen=8)
    Tj, Ts = c['initial_j_C'], c['initial_s_C']
    temperatures = deque([Tj], maxlen=c['sensor_delay_ms']+1)
    state, previous, denied = State(), nominal(c)-H, 0

    for ms, sample in enumerate(trace['supply']):
        if ms >= ms_end and not (fg or ai):
            break
        now3 = ms*3
        new = {'fg': 0, 'ai': 0}

        def arrive(t):
            if t not in arrivals:
                return
            for j in arrivals[t]:
                new[j['kind']] += j['credits']
                (fg if j['kind'] == 'fg' else ai).append(j)
            fg.sort(key=lambda j: (j['deadline3'], j['release3'], j['id']))
            ai.sort(key=lambda j: (j['release3'], j['id']))

        arrive(now3)
        F = sum(j['left'] for j in fg)
        ready_ai = sum(j['left'] for j in ai)
        Q = min(65535, ready_ai)
        D, N, remain3 = _forecast(fg, history, F, now3, c)
        S = min(65535-H, previous*(100+c['supply_pct'])//100)
        temp = round(10*temperatures[0])
        pred_leak, aux, base = _power(temperatures[0], D, S, cap)
        x = Inputs(sample['valid'], sample['age_ms'], temp, S+H, H, D, N, Q, cap, base)
        state = admit(policy, state, x, c['cost_uJ'])
        # Reveal actual supply only after admission. At shortfall the whole
        # epoch is FG-eligible. Per-slice capacities telescope exactly to A.
        A = sample['A']
        f_limit = A if A < S else A-state.grant
        fs = ais = partial = 0
        fractional_fg = False
        for k in range(3):
            if k:
                arrive(now3+k)
                fractional_fg |= any(j['kind'] == 'fg' for j in arrivals.get(now3+k, ()))
            available = ((k+1)*A)//3 - (k*A)//3
            f = _serve(fg, min(available, f_limit-fs), now3+k+1, history)
            a = _serve(ai, min(available-f, state.grant-ais), now3+k+1)
            fs += f
            ais += a
            if (0 < remain3 < 3 and k < remain3) or fractional_fg:
                partial += f
        denied = denied+1 if Q and ais == 0 else 0
        leak = round(500*exp((Tj-60)/40))
        energy = 3500 + leak + aux + 5*fs + c['cost_uJ']*ais
        Tj, Ts = two(Tj, Ts, energy/1000-1, 1, c['inlet_C'], .45,
                     c['R_mK_W']/1000-.45, 1.5, 10.5, .001)
        temperatures.append(Tj)
        previous = A
        events.append(dict(
            ms=ms, window=int(ms < ms_end), fg_requested=new['fg'], ai_requested=new['ai'],
            F=F, Q=Q, ready_ai=ready_ai, B=x.B, H=H, S=S, A=A, D=D, N=N, remain3=remain3,
            valid=x.valid, age_ms=x.age_ms, temp_dC=temp, cap_uJ=cap, base_uJ=base,
            **vars(state), fg_served=fs, ai_served=ais, partial_fg=partial, wasted=A-fs-ais,
            energy_uJ=energy, aux_uJ=aux, leak_uJ=leak, predicted_leak_uJ=pred_leak,
            over_actual=int(energy > cap), denied=denied, stall=int(denied == 100),
            Tj_C=round(Tj, 8), Ts_C=round(Ts, 8), shutdown=int(Tj >= 90)))
    return dict(events=events, jobs=jobs, metrics=_metrics(jobs, events, c))


def _metrics(jobs, events, c):
    foreground = [j for j in jobs if j['kind'] == 'fg']
    ai = [j for j in jobs if j['kind'] == 'ai']
    latencies = [j['done3']-j['release3'] for j in foreground if j['done3'] is not None]
    misses = sum(j['done3'] is None or j['done3'] > j['deadline3'] for j in foreground)
    p99 = quantile(latencies, 99)
    left = sum(j['left'] for j in foreground)
    optional = sum(j['left'] for j in ai)

    def total(key, window=False):
        return sum(e[key] for e in events if not window or e['window'])

    return dict(fg_jobs=len(foreground), fg_done=len(latencies), fg_misses=misses,
                miss_fraction=misses/len(foreground) if foreground else None,
                p99_ms=p99/3 if p99 is not None else None,
                fg_requested=total('fg_requested'), fg_served=total('fg_served'),
                ai_jobs=len(ai), ai_done=sum(not j['left'] for j in ai),
                ai_requested=total('ai_requested'), ai_granted=total('grant'),
                ai_window=total('ai_served', True), ai_served=total('ai_served'),
                fg_left=left, ai_left=optional, complete=not (left or optional),
                window_ms=c['window_ms'], drain_ms=len(events)-c['window_ms'],
                energy_uJ=total('energy_uJ'), window_uJ=total('energy_uJ', True),
                peak_C=max(c['initial_j_C'], max(e['Tj_C'] for e in events)),
                stalls=total('stall'), max_denied=max(e['denied'] for e in events),
                over_epochs=total('over_actual'), forecast_over_epochs=total('over'),
                shutdown_epochs=total('shutdown'), hold_epochs=total('hold'),
                fault_epochs=total('fault'), infeasible_epochs=total('infeasible'),
                wasted=total('wasted'))
