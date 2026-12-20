"""Report by frame and job. Validation checks the raw service independently."""
from collections import defaultdict
from math import ceil


def percentile(values):
    """Nearest rank 99th percentile, in thirds of a millisecond."""
    return sorted(values)[ceil(99 * len(values) / 100) - 1] if values else None


def score(trace, result):
    """Both stage arrivals share a frame deadline. Keep censored work explicit."""
    config = trace['config']
    end = config['window_ms']
    horizon = len(trace['supply'])
    events, jobs = result['events'], result['jobs']
    frames = defaultdict(list)
    ai = []
    for j in jobs:
        if j['kind'] == 'ai':
            ai.append(j)
        else:
            frames[j['deadline3']].append(j)

    latency, misses = [], 0
    for deadline, group in frames.items():
        if any(j['done3'] is None for j in group):
            misses += 1
            continue
        finish = max(j['done3'] for j in group)
        latency.append(finish - min(j['release3'] for j in group))
        misses += int(finish > deadline)
    p99 = percentile(latency)
    ai_latencies = [j['done3'] - j['release3'] for j in ai if j['done3'] is not None]
    observed = 'slices' in result
    first = [j['first3'] - j['release3'] for j in ai if j.get('first3') is not None]
    excess = [max(0, e['energy_uJ'] - config['cap_W'] * 1000) for e in events]
    energy = sum(e['energy_uJ'] for e in events)
    window = sum(e['energy_uJ'] for e in events[:end])
    served = sum(e['ai_served'] for e in events[:end])
    left = sum(j['left'] for j in ai)
    fg_left = sum(j['left'] for g in frames.values() for j in g)
    return dict(fg_frames=len(frames), fg_done=len(latency), fg_misses=misses,
                p99_3=p99, p99_ms=p99 / 3 if p99 is not None else None,
                fg_left=fg_left, ai_left=left, complete=int(not left and not fg_left),
                ai_window=served, ai_done_window=sum(j['done3'] is not None and
                    j['done3'] <= end * 3 for j in ai),
                ai_p99_3=percentile(ai_latencies), ai_done=len(ai_latencies),
                ai_max_first3=max(first, default=None),
                min_ai_fraction=min((j['window_served'] / j['credits'] for j in ai),
                                    default=None) if observed else None,
                max_gap3=max((j['max_gap3'] for j in ai), default=None) if observed else None,
                job_stalls=sum(j['job_stalls'] for j in ai) if observed else None,
                weak_stalls=sum(j['weak_stalls'] for j in ai) if observed else None,
                underserved_windows=sum(j['underserved_windows'] for j in ai)
                if observed else None,
                over_epochs=sum(x > 0 for x in excess), peak_uJ=max(e['energy_uJ'] for e in events),
                excess_uJ=sum(excess), max_excess_uJ=max(excess),
                base_excess=sum(e.get('impossible_base', 0) for e in events),
                energy_uJ=energy, window_uJ=window, drain_ms=len(events)-end,
                ai_credits_per_window_J=served * 1e6 / window if window else None,
                common_uJ=energy + (horizon-len(events)) * 5500,
                peak_C=max(config['initial_j_C'], max(e['Tj_C'] for e in events)),
                hold_epochs=sum(e['hold'] for e in events),
                fault_epochs=sum(e['fault'] for e in events))
