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
    meta = json.load(open('meta.json'))
    print('canciones:', len(meta), flush=True)
    years, changes, nomb = {}, [], 0
    t0 = time.time()
    for n, (i, title, a0, arts, sy) in enumerate(meta, 1):
        my = orig_year(title, a0) if title and a0 else None
        if not my: nomb += 1
        y = min(my, sy) if (my and sy) else (my or sy)
        years[i] = [y, clean(title) or title, arts]
        if sy and y and y != sy: changes.append((sy - y, clean(title) or title, arts, sy, y))
        if n % 50 == 0:
            print(n, 'hechas · cambios', len(changes), '· sin MB', nomb, '· errores MB', ERR[0], '· %.0f s' % (time.time() - t0), flush=True)
            json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(years, open('years.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    changes.sort(reverse=True)
    with open('years_report.md', 'w') as f:
        f.write('# Revisi\u00f3n de a\u00f1os\n\nCanciones: %d \u00b7 sin datos en MusicBrainz: %d \u00b7 a\u00f1o cambiado: %d\n\n' % (len(meta), nomb, len(changes)))
        f.write('## Cambian m\u00e1s de 10 a\u00f1os (revisar)\n\n')
        for d, t, a, sy, y in changes:
            if d > 10: f.write('- %s \u2014 %s: Spotify %d \u2192 %d\n' % (t, a, sy, y))
        f.write('\n## Resto de cambios\n\n')
        for d, t, a, sy, y in changes:
            if d <= 10: f.write('- %s \u2014 %s: Spotify %d \u2192 %d\n' % (t, a, sy, y))
if __name__ == '__main__': main()
