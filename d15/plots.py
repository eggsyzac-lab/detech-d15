"""Plain SVG charts. No network references or graphics dependencies."""
from collections import defaultdict
from math import ceil, floor
from xml.sax.saxutils import escape
from . import MODEL

COLORS = dict(fg='#62728a', fixed='#2458ab', greedy='#a13821', floor='#824597', d15='#006f57')
LABEL = dict(fg='FG only', fixed='Fixed 25%', greedy='Greedy', floor='Floor', d15='D15')


def draw(out, raw, seed, name):
    data = {p:r['metrics'] for p,r in raw.items()}
    n = data['d15']['fg_jobs']
    window = data['d15']['window_ms']
    svg = []

    def text(x, y, value, size=16, anchor='start', weight=400, color='#152f34'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def start(title, subtitle):
        svg[:] = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="520" '
                  'viewBox="0 0 960 520" role="img" font-family="Arial, sans-serif">',
                  f'<title>{title}</title><desc>{subtitle}</desc>',
                  '<rect width="960" height="520" fill="#f8faf7"/>']
        text(32, 44, title, 26, weight=700)
        text(32, 74, subtitle)
        text(32, 500, f'SIMULATION   /   {MODEL}   /   {name}   /   seed {seed}   /   '
             f'{n} FG jobs per policy   /   metrics.csv + events.csv', 14)

    def save(filename):
        (out/filename).write_bytes(('\n'.join(svg + ['</svg>', ''])).encode())

    def grid(xmax, ymin, ymax, xlabel, ylabel, decimals):
        text(90, 140, ylabel, 15, weight=700)
        text(504, 458, xlabel, 16, 'middle')
        for i in range(6):
            x, y = 90+i*164, 394-i*46
            svg.append(f'<path d="M90 {y}h820" stroke="#c5d4ce"/>')
            text(78, y+5, f'{ymin+(ymax-ymin)*i/5:.{decimals}f}', 14, 'end')
            text(x, 422, f'{xmax*i/5:,.0f}', 14, 'middle')
        return lambda x,y: (90+820*x/xmax, 394-230*(y-ymin)/(ymax-ymin))

    start('Foreground misses and optional service',
          f'AI service during {window:,} ms. Misses count late and unfinished jobs once. '
          'Concentric rings denote ties.')
    points = defaultdict(list)
    for i, (p,m) in enumerate(data.items()):
        points[m['ai_window'], m['fg_misses']].append(p)
        text(90+165*i, 107, LABEL[p], weight=700, color=COLORS[p])
    end_credit = max(k[0] for k in points)
    step = 5*10**max(0, len(str(end_credit))-2)
    xmax = max(step, step*ceil(end_credit*1.03/step))
    ymax = max(5, 5*ceil(max(k[1] for k in points)/5))
    xy = grid(xmax, 0, ymax, 'AI credits served in the window', 'Foreground jobs missing deadline', 0)
    for (credits, misses), group in points.items():
        x,y = xy(credits, misses)
        for i,p in enumerate(group):
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{5+i*4}" fill="none" '
                       f'stroke="{COLORS[p]}" stroke-width="3"><title>'
                       f'{LABEL[p]} · {credits:,} credits · {misses} misses</title></circle>')
    save('misses.svg')

    start('Modeled junction temperature',
          'End-of-epoch samples through drain. Lines stop when a run ends. Nearly equal paths overlap.')
    end = max(len(r['events']) for r in raw.values())
    low = min(e['Tj_C'] for r in raw.values() for e in r['events'])
    high = max(e['Tj_C'] for r in raw.values() for e in r['events'])
    low = floor(low*10)/10
    high = max(low+.5, ceil(high*10)/10)
    xy = grid(ceil(end/5)*5, low, high, 'Elapsed time (ms)', 'Junction (°C)', 2)
    for i, (p, r) in enumerate(raw.items()):
        text(90+i*165, 107, LABEL[p], weight=700, color=COLORS[p])
        pts = []
        for e in r['events']:
            x,y = xy(e['ms']+1, e['Tj_C'])
            pts.append(f'{x:.2f},{y:.2f}')
        coords = ' '.join(pts)
        dash = ['0', '0', '8 3', '3 4', '10 5'][i]
        svg.append(f'<polyline points="{coords}" fill="none" stroke="{COLORS[p]}" '
                   f'stroke-width="2.5" stroke-dasharray="{dash}"><title>{LABEL[p]}</title></polyline>')
    save('temperature.svg')

    start('Rail energy to finish equal work',
          'Solid bars show the measurement window. Light extensions show drain. Totals are in joules.')
    text(32, 116, f"{data['d15']['fg_requested']:,} foreground + "
         f"{data['d15']['ai_requested']:,} optional credits per active policy", 16, weight=700)
    peak = max((m['energy_uJ'] for p,m in data.items() if p!='fg' and m['complete']), default=1)
    for i,p in enumerate(('fixed','greedy','floor','d15')):
        y = 160+i*72
        m = data[p]
        text(32, y+24, LABEL[p], 18, weight=700, color=COLORS[p])
        if not m['complete']:
            text(151, y+24, 'Unfinished · excluded')
            continue
        length, base = 618*m['energy_uJ']/peak, 618*m['window_uJ']/peak
        for width, alpha in ((length,.28),(base,1)):
            svg.append(f'<rect x="151" y="{y}" width="{width:.2f}" height="34" '
                       f'fill="{COLORS[p]}" opacity="{alpha}"/>')
        text(925, y+24, f"{m['energy_uJ']/1e6:.6f} J", 18, 'end', 700)
    text(32, 456, 'All bars start at zero. FG-only excludes AI by design and cannot serve as an energy comparator.', 16)
    save('energy.svg')
