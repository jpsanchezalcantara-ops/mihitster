import json, re, time, os, unicodedata, urllib.request, urllib.parse, urllib.error
UA = 'MiHitster/1.0 (https://github.com/jpsanchezalcantara-ops/mihitster)'
BUA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
last = [0.0]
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
    h = get('https://musicbrainz.org/ws/2/' + kind + '/?fmt=json&limit=100&query=' + urllib.parse.quote(q), UA, gap=1.05)
    try: return json.loads(h) if h else {}
    except Exception: return {}
def orig_year(title, artist):
    t = clean(title).replace('"', ''); a = artist.replace('"', ''); nt = norm(t); na = norm(a)
    def art_ok(ac): return any((n := norm(c.get('name', ''))) and (na in n or n in na) for c in (ac or []))
    ys = []
    for x in mbq('recording', 'recording:"%s" AND artist:"%s"' % (t, a)).get('recordings', []):
        d = x.get('first-release-date')
        if d and same(x.get('title', ''), nt) and art_ok(x.get('artist-credit')) and not re.search('karaoke|instrumental|cover|tribute', x.get('disambiguation') or '', re.I):
            ys.append(int(d[:4]))
    for x in mbq('release-group', 'releasegroup:"%s" AND artist:"%s"' % (t, a)).get('release-groups', []):
        d = x.get('first-release-date')
        if d and same(x.get('title', ''), nt) and art_ok(x.get('artist-credit')):
            ys.append(int(d[:4]))
    ys = [y for y in ys if y > 1900]
    return min(ys) if ys else None
def main():
    db = json.load(open('gameset_database.json'))
    ids = []
    for g in db['gamesets']:
        if 'spain' in (g['gameset_data'].get('gameset_language') or '').lower():
            for c in g['gameset_data']['cards']:
                if c['Spotify'] not in ids: ids.append(c['Spotify'])
    print('canciones:', len(ids), flush=True)
    years, changes, miss = {}, [], 0
    for n, i in enumerate(ids, 1):
        h = get('https://open.spotify.com/embed/track/' + i, BUA, tries=3, gap=0.2)
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h or '', re.S)
        try:
            e = json.loads(m.group(1))['props']['pageProps']['state']['data']['entity']
        except Exception:
            miss += 1; continue
        title = e.get('name') or e.get('title') or ''
        artists = [a.get('name', '') for a in e.get('artists') or []]
        sy = int(((e.get('releaseDate') or {}).get('isoString') or '0000')[:4] or 0)
        my = orig_year(title, artists[0]) if artists and title else None
        y = min(my, sy) if (my and sy) else (my or sy)
        years[i] = [y, clean(title) or title, ', '.join(artists)]
        if sy and y and y != sy: changes.append((sy - y, clean(title) or title, ', '.join(artists), sy, y))
        if n % 100 == 0:
            print(n, 'hechas', flush=True)
            json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    changes.sort(reverse=True)
    with open('years_report.md', 'w') as f:
        f.write('# Revisión de años\n\nCanciones: %d · revisadas: %d · sin datos de Spotify: %d · año cambiado: %d\n\n' % (len(ids), len(years), miss, len(changes)))
        f.write('## Cambian más de 10 años (revisar)\n\n')
        for d, t, a, sy, y in changes:
            if d > 10: f.write('- %s — %s: Spotify %d → %d\n' % (t, a, sy, y))
        f.write('\n## Resto de cambios\n\n')
        for d, t, a, sy, y in changes:
            if d <= 10: f.write('- %s — %s: Spotify %d → %d\n' % (t, a, sy, y))
if __name__ == '__main__': main()
