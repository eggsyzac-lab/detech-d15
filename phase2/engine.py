"""D15-02. Dispatch on available subslot credits, with a shared rail ledger."""
from collections import defaultdict, deque
from math import exp

from d15.controller import Inputs, State
from d15.sim import _forecast, _metrics, _power, admit
from d15.thermal import two
from d15.trace import nominal, validate

POLICIES = ('fg', 'fixed', 'floor', 'reclaim', 'priority', 'd15', 'fifo', 'd15_02')
TRANCHE = 64
RESCUE3 = 96
ALERT3 = 300


def spend(available, room_uJ, fg_request, ai_request, *, cost_uJ=8):
    """Return FG, AI and unused room. Requests already include policy limits."""
    if (any(type(x) is not int or x < 0 for x in
            (available, room_uJ, fg_request, ai_request, cost_uJ)) or not cost_uJ):
        raise ValueError('expected unsigned integer inputs and positive AI cost')
    fg = min(available, fg_request, room_uJ // 5)
    room_uJ -= 5*fg
    ai = min(available-fg, ai_request, room_uJ // cost_uJ)
    return fg, ai, room_uJ - cost_uJ*ai


def _take(job, count, end3, window, allocation):
    if not count:
        return
    allocation.append([job['id'], count])
    job['left'] -= count
    if window:
        job['window_served'] += count
    if job['first3'] is None:
        job['first3'] = end3
    if not job['left']:
        job['done3'] = end3


def _foreground(queue, count, end3, window, history):
    allocation = []
    while count:
        job = queue[0]
        paid = min(count, job['left'])
        _take(job, paid, end3, window, allocation)
        count -= paid
        if not job['left']:
            history.append(job['credits'])
            queue.pop(0)
    return allocation


class _Monitor:
    """Two independent waiting clocks and a rolling service history per AI job."""

    def __init__(self):
        self.gap = self.weak = self.remainder = self.total = 0
        self.recent = deque()

    def sample(self, job, delivered, stalls, weak_stalls):
        self.gap = 0 if delivered else self.gap+1
        self.remainder += delivered
        if self.remainder >= TRANCHE or not job['left']:
            self.weak = 0
            self.remainder %= TRANCHE
        else:
            self.weak += 1
        job['max_gap3'] = max(job['max_gap3'], self.gap)
        job['max_weak3'] = max(job['max_weak3'], self.weak)
        if self.gap == ALERT3:
            job['job_stalls'] += 1
            stalls.append(job['id'])
        if self.weak == ALERT3:
            job['weak_stalls'] += 1
            weak_stalls.append(job['id'])
        self.recent.append(delivered)
        self.total += delivered
        if len(self.recent) > ALERT3:
            self.total -= self.recent.popleft()
        if len(self.recent) == ALERT3 and job['left']:
            if job['min_100ms'] is None or job['min_100ms'] > self.total:
                job['min_100ms'] = self.total
            if self.total < TRANCHE:
                job['underserved_windows'] += 1


def _optional(queue, monitors, count, end3, window, fifo):
    allocation, stalls, weak_stalls = [], [], []
    if count and not fifo:
        # Stable ties inherit FIFO order. Oldest uncompleted tranche first.
        rescue = [j for j in queue if monitors[j['id']].weak >= RESCUE3]
        rescue.sort(key=lambda j: -monitors[j['id']].weak)
        for job in rescue:
            paid = min(count, TRANCHE, job['left'])
            _take(job, paid, end3, window, allocation)
            count -= paid
            if not count:
                break
    for job in queue:
        if not count:
            break
        paid = min(count, job['left'])
        _take(job, paid, end3, window, allocation)
        count -= paid
    delivered = defaultdict(int)
    for name, amount in allocation:
        delivered[name] += amount
    for job in queue:
        key = job['id']
        monitors[key].sample(job, delivered[key], stalls, weak_stalls)
        if not job['left']:
            del monitors[key]
    queue[:] = [j for j in queue if j['left']]
    return allocation, stalls, weak_stalls


def _share(total, k):
    return (k+1)*total//3 - k*total//3


def _requests(policy, k, available, room, S, N, F, Q, blocked, epoch_grant, cost):
    """Form offers from the current subslot and information already observed."""
    if blocked or not Q:
        return min(available, F), 0
    forecast = _share(S, k)
    baseline = policy in ('fixed', 'floor', 'd15', 'reclaim')
    share = _share(epoch_grant, k)
    reserve = 0
    if available >= forecast:
        if baseline:
            reserve = min(share, available, Q)
        elif policy in ('d15_02', 'fifo') and F:
            # Protect a full predicted epoch and remove the elapsed fraction.
            slack = max(0, (N-1)*S - k*S//3 - F)
            reserve = min(available//8, Q, slack)
    fg = min(F, available-reserve)
    if policy in ('fixed', 'floor', 'd15'):
        ai = min(share, Q)
    else:
        ai = min(available-fg, Q)
    if policy in ('d15_02', 'fifo'):
        # Do not spend the predicted cost of later foreground work already ready.
        later = min(F-fg, S - (k+1)*S//3)
        ai = min(ai, max(0, room - 5*(fg+later))//cost)
    return fg, ai


def run(trace, policy, *, horizon_ms=None):
    """Use the clock and trace schema of D15-01. Optional idle extension in ms."""
    validate(trace)
    if policy not in POLICIES:
        raise ValueError('unknown policy')
    c = trace['config']
    end = c['window_ms']
    if horizon_ms is None:
        horizon_ms = end
    if type(horizon_ms) is not int or not end <= horizon_ms <= len(trace['supply']):
        raise ValueError('horizon must lie between the window and cutoff')
    cost, H, cap = c['cost_uJ'], c['H'], c['cap_W']*1000
    jobs = [dict(j, left=j['credits'], done3=None, first3=None, window_served=0,
                 max_gap3=0, max_weak3=0, job_stalls=0, weak_stalls=0,
                 min_100ms=None, underserved_windows=0)
            for j in trace['jobs'] if policy != 'fg' or j['kind'] == 'fg']
    arrivals = defaultdict(list)
    for j in jobs:
        arrivals[j['release3']].append(j)
    fg, ai, events, slices = [], [], [], []
    monitors = {}
    history = deque(maxlen=8)
    Tj, Ts = c['initial_j_C'], c['initial_s_C']
    temperatures = deque([Tj], maxlen=c['sensor_delay_ms']+1)
    state, previous, denied = State(), nominal(c)-H, 0
    work_ms = None

    def arrive(t3, new):
        here = arrivals.get(t3)
        if not here:
            return False
        fractional = False
        for job in sorted(here, key=lambda j: j['id']):
            new[job['kind']] += job['credits']
            if job['kind'] == 'fg':
                fg.append(job)
                fractional = True
            else:
                ai.append(job)
                monitors[job['id']] = _Monitor()
        fg.sort(key=lambda j: (j['deadline3'], j['release3'], j['id']))
        return fractional

    for ms, sample in enumerate(trace['supply']):
        if ms >= horizon_ms and not (fg or ai):
            break
        now3, window = ms*3, int(ms < end)
        new = dict(ai=0, fg=0)
        arrive(now3, new)
        F = sum(j['left'] for j in fg)
        ready_ai = sum(j['left'] for j in ai)
        Q = min(65535, ready_ai)
        D, N, remain3 = _forecast(fg, history, F, now3, c)
        S = min(65535-H, previous*(100+c['supply_pct'])//100)
        temp = round(10*temperatures[0])
        pred_leak, aux, base = _power(temperatures[0], D, S, cap)
        x = Inputs(sample['valid'], sample['age_ms'], temp, S+H, H, D, N, Q, cap, base)
        decision = policy if policy in ('fixed', 'd15', 'floor', 'fg') else 'fixed'
        state = admit(decision, state, x, cost)
        leak = round(500*exp((Tj-60)/40))
        aux = min(aux, max(0, cap-3500-leak))
        energy = 3500 + aux + leak
        impossible = int(energy > cap)
        blocked = int(state.reduce or impossible or policy == 'fg')
        fs = ais = partial = granted = job_stalls = weak_stalls = 0
        fractional_fg = False

        for k in range(3):
            t3 = now3+k
            if k:
                fractional_fg |= arrive(t3, new)
            # The synthetic supply adapter emits one slice at a time. Only this
            # amount is supplied to the arbiter. No later slice is inspected.
            available = _share(sample['A'], k)
            ready_f = sum(j['left'] for j in fg)
            ready_a = sum(j['left'] for j in ai)
            room = max(0, cap-energy)
            f_req, a_req = _requests(policy, k, available, room, S, N, ready_f,
                                      min(65535, ready_a), blocked, state.grant, cost)
            f, g, remaining = spend(available, room, f_req, a_req, cost_uJ=cost)
            fg_alloc = _foreground(fg, f, t3+1, window, history)
            ai_alloc, alerts, weak = _optional(ai, monitors, g, t3+1, window, policy == 'fifo')
            a = sum(amount for _, amount in ai_alloc)
            after = energy + 5*f + cost*a
            if a != g or after != energy+room-remaining:
                raise RuntimeError('issued work did not match the spend ledger')
            slices.append(dict(ms=ms, k=k, t3=t3, available=available, ready_fg=ready_f,
                               ready_ai=ready_a, energy_before_uJ=energy,
                               energy_after_uJ=after, room_uJ=room, fg_request=f_req,
                               ai_request=a_req, grant=g, fg_served=f, ai_served=a,
                               fg_alloc=fg_alloc, ai_alloc=ai_alloc, job_alerts=alerts,
                               weak_alerts=weak, blocked=blocked))
            energy = after
            fs += f
            ais += a
            granted += g
            job_stalls += len(alerts)
            weak_stalls += len(weak)
            if (0 < remain3 < 3 and k < remain3) or fractional_fg:
                partial += f
        denied = denied+1 if Q and ais == 0 else 0
        Tj, Ts = two(Tj, Ts, energy/1000-1, 1, c['inlet_C'], .45,
                     c['R_mK_W']/1000-.45, 1.5, 10.5, .001)
        temperatures.append(Tj)
        previous = sample['A']
        events.append(dict(
            ms=ms, window=window, fg_requested=new['fg'], ai_requested=new['ai'],
            F=F, Q=Q, ready_ai=ready_ai, B=x.B, H=H, S=S, A=previous, D=D, N=N,
            remain3=remain3, valid=x.valid, age_ms=x.age_ms, temp_dC=temp,
            cap_uJ=cap, base_uJ=base, grant=granted, hold=state.hold, cool=state.cool,
            reduce=state.reduce, fault=state.fault, infeasible=state.infeasible,
            over=state.over, fg_served=fs, ai_served=ais, partial_fg=partial,
            wasted=previous-fs-ais, energy_uJ=energy, aux_uJ=aux, leak_uJ=leak,
            predicted_leak_uJ=pred_leak, over_actual=int(energy > cap), denied=denied,
            stall=int(denied == 100), Tj_C=round(Tj, 8), Ts_C=round(Ts, 8),
            shutdown=int(Tj >= 90), impossible_base=impossible, job_stalls=job_stalls,
            weak_stalls=weak_stalls))
        if ms+1 >= end and work_ms is None and not (fg or ai):
            work_ms = ms+1
    metrics = _metrics(jobs, events, c)
    if work_ms is None:
        work_ms = len(events)
    metrics.update(
        work_ms=work_ms, work_uJ=sum(e['energy_uJ'] for e in events[:work_ms]),
        impossible_base=sum(e['impossible_base'] for e in events),
        job_stalls=sum(j['job_stalls'] for j in jobs),
        weak_stalls=sum(j['weak_stalls'] for j in jobs),
        max_gap3=max((j['max_gap3'] for j in jobs), default=0),
        max_weak3=max((j['max_weak3'] for j in jobs), default=0),
        underserved_windows=sum(j['underserved_windows'] for j in jobs),
        ai_done_window=sum(j['kind']=='ai' and j['window_served']==j['credits'] for j in jobs),
        excess_uJ=sum(max(0,e['energy_uJ']-cap) for e in events),
        max_excess_uJ=max(0, max(e['energy_uJ']-cap for e in events)))
    return dict(events=events, slices=slices, jobs=jobs, metrics=metrics)
