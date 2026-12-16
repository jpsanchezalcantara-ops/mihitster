import json, re, time, os, unicodedata, urllib.request, urllib.parse, urllib.error
UA = 'MiHitster/1.0 (https://github.com/jpsanchezalcantara-ops/mihitster)'
BUA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
last = [0.0]
ERR = [0]
def get(url, ua, tries=6, gap=0.0):
    for i in range(tries):
        w = last[0] + gap - time.time()
        if w > 0: time.sleep(w)
        last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': ua, 'Accept': 'application/json, text/html'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            ERR[0] += 1
            time.sleep(2 + 2 * i)
        except Exception:
            time.sleep(2 + 2 * i)
    return None
def norm(x):
    x = unicodedata.normalize('NFD', x)
    x = ''.join(c for c in x if not unicodedata.combining(c)).lower().replace('&', 'and')
    return re.sub(r'[^a-z0-9]+', ' ', x).strip()
C1 = re.compile(r'\s*[-–]\s*.*\b(remaster(ed)?|remasterizad[oa]|single|radio|edit|version|versión|mono|stereo|live|en directo|bonus|mix|remix|from|feat|with)\b.*$', re.I)
C2 = re.compile(r'\s*[\(\[][^)\]]*(remaster|version|versión|edit|mix|feat|with|live|directo|mono|stereo|single|from)[^)\]]*[\)\]]', re.I)
def clean(t): return C2.sub('', C1.sub('', t)).strip()
def same(title, nt): return any(norm(p) == nt for p in re.split(r'\s+/\s+', title))
def mbq(kind, q):
    h = get('https://musicbrainz.org/ws/2/' + kind + '/?fmt=json&limit=100&query=' + urllib.parse.quote(q), UA, gap=2.0)
    try: return json.loads(h) if h else {}
    except Exception: return {}
def orig_year(title, artist, sy=0):
    t = clean(title).replace('"', ''); a = artist.replace('"', ''); nt = norm(t); na = norm(a)
    def art_ok(ac): return any((n := norm(c.get('name', ''))) and (na in n or n in na) for c in (ac or []))
    ys = []
    for x in mbq('recording', 'recording:"%s" AND artist:"%s"' % (t, a)).get('recordings', []):
        d = x.get('first-release-date')
        if d and same(x.get('title', ''), nt) and art_ok(x.get('artist-credit')) and not re.search('karaoke|instrumental|cover|tribute', x.get('disambiguation') or '', re.I):
            ys.append(int(d[:4]))
    if ys and sy and min(ys) < sy: return min(y for y in ys if y > 1900) if any(y > 1900 for y in ys) else None
    for x in mbq('release-group', 'releasegroup:"%s" AND artist:"%s"' % (t, a)).get('release-groups', []):
        d = x.get('first-release-date')
        if d and same(x.get('title', ''), nt) and art_ok(x.get('artist-credit')):
            ys.append(int(d[:4]))
    ys = [y for y in ys if y > 1900]
    return min(ys) if ys else None
def save(years, msg):
    json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    os.system('git add years.json && git commit -q -m "%s" && (git pull -q --rebase || true) && git push -q' % msg)
def report(meta, years):
    changes, nomb = [], 0
    for i, title, a0, arts, sy in meta:
        e = years.get(i)
        if not e: continue
        y = e[0]
        if sy and y and y != sy: changes.append((sy - y, e[1], arts, sy, y))
    changes.sort(reverse=True)
    with open('years_report.md', 'w') as f:
        f.write('# Revisi\u00f3n de a\u00f1os\n\nCanciones: %d \u00b7 revisadas: %d \u00b7 a\u00f1o cambiado: %d\n\n' % (len(meta), len(years), len(changes)))
        f.write('## Cambian m\u00e1s de 10 a\u00f1os (revisar)\n\n')
        for d, t, a, sy, y in changes:
            if d > 10: f.write('- %s \u2014 %s: Spotify %d \u2192 %d\n' % (t, a, sy, y))
        f.write('\n## Resto de cambios\n\n')
        for d, t, a, sy, y in changes:
            if d <= 10: f.write('- %s \u2014 %s: Spotify %d \u2192 %d\n' % (t, a, sy, y))
def main():
    meta = json.load(open('meta.json'))
    years = json.load(open('years.json')) if os.path.exists('years.json') else {}
    todo = [m for m in meta if m[0] not in years]
    print('canciones:', len(meta), '\u00b7 ya hechas:', len(years), '\u00b7 pendientes:', len(todo), flush=True)
    t0 = time.time()
    for n, (i, title, a0, arts, sy) in enumerate(todo, 1):
        my = orig_year(title, a0, sy) if title and a0 else None
        y = min(my, sy) if (my and sy) else (my or sy)
        years[i] = [y, clean(title) or title, arts]
        if n % 50 == 0:
            print(n, 'de', len(todo), '\u00b7 errores MB', ERR[0], '\u00b7 %.0f s' % (time.time() - t0), flush=True)
        if n % 100 == 0:
            save(years, 'Años revisados: %d de %d' % (len(years), len(meta)))
    json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    report(meta, years)
if __name__ == '__main__': main()
