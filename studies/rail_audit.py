"""Independent energy reconciliation for the seed-42 development example."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results' / 'mixed'
OUT = ROOT / 'results' / 'checks'


def emit(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with (SOURCE / 'events.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    with (SOURCE / 'metrics.csv').open(encoding='utf-8') as f:
        summary = list(csv.DictReader(f))
    detail, totals = [], []
    for m in summary:
        policy = m['policy']
        active = [row for row in rows if row['policy'] == policy]
        base = leak = fg = ai = aux = over = delta = 0
        for t, row in enumerate(active):
            n = lambda k: int(row[k])
            assert t == n('ms')
            base += 3500
            leak += n('leak_uJ')
            fg += 5*n('fg_served')
            ai += 8*n('ai_served')
            aux += n('aux_uJ')
            expected = n('base_uJ') + 8*n('grant')
            if not n('over') and not n('fault'):
                assert expected <= n('cap_uJ')
            f_err = 5*(n('fg_served')-min(n('S'), n('D')))
            a_err = 8*(n('ai_served')-n('grant'))
            l_err = n('leak_uJ')-n('predicted_leak_uJ')
            actual = expected + f_err + a_err + l_err
            assert actual == n('energy_uJ')
            excess = actual - n('cap_uJ')
            if excess > 0:
                over += 1
                delta += excess
                detail.append(dict(policy=policy, ms=t, cap_uJ=n('cap_uJ'), forecast_uJ=expected,
                    actual_uJ=actual, excess_uJ=excess, fg_error_uJ=f_err,
                    ai_error_uJ=a_err, leak_error_uJ=l_err, partial_fg=n('partial_fg'),
                    ready_F=n('F'), predicted_D=n('D'), actual_A=n('A'), forecast_S=n('S'),
                    grant=n('grant'), fg_served=n('fg_served'), ai_served=n('ai_served')))
        assert over == int(m['over_epochs'])
        assert base+leak+fg+ai+aux == int(m['energy_uJ'])
        totals.append(dict(policy=policy, epochs=len(active), base_uJ=base, leakage_uJ=leak,
            fg_uJ=fg, ai_uJ=ai, auxiliary_uJ=aux, total_uJ=base+leak+fg+ai+aux,
            high_epochs=over, excess_uJ=delta))
    emit('rail_components.csv', totals)
    emit('overruns.csv', detail)
    violations = [d for d in detail if d['policy'] == 'd15']
    print('PASS reconciled', len(rows), 'epochs and', len(summary), 'totals')
    print('D15 over cap', len(violations), 'of which initially idle foreground',
          sum(d['ready_F']==0 for d in violations))
    print('Largest D15 overrun', max(violations, key=lambda d:d['excess_uJ']))


if __name__ == '__main__':
    main()
