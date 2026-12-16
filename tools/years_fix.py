import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from years import orig_year, save, report, ERR
def main():
    meta = json.load(open('meta.json'))
    years = json.load(open('years.json'))
    done = set(json.load(open('fixed.json'))) if os.path.exists('fixed.json') else set()
    todo = [m for m in meta if m[0] in years and years[m[0]][0] and m[4] and years[m[0]][0] != m[4] and m[0] not in done]
    print('a repasar:', len(todo), '· ya repasadas:', len(done), flush=True)
    t0, better = time.time(), 0
    for n, (i, title, a0, arts, sy) in enumerate(todo, 1):
        my = orig_year(title, a0, 0) if title and a0 else None
        if my and my < years[i][0]:
            years[i][0] = my; better += 1
        done.add(i)
        if n % 50 == 0:
            print(n, 'de', len(todo), '· mejoradas', better, '· errores MB', ERR[0], '· %.0f s' % (time.time() - t0), flush=True)
        if n % 100 == 0:
            json.dump(sorted(done), open('fixed.json', 'w'))
            os.system('git add fixed.json')
            save(years, 'Repaso de años: %d de %d' % (n, len(todo)))
    json.dump(sorted(done), open('fixed.json', 'w'))
    json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    report(meta, years)
    print('mejoradas en total:', better, flush=True)
main()
