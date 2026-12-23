#!/usr/bin/env python3
"""
Pasa el sitio de Calendi de www.espressodevs.com/calendi a calendi.uy (correr el día del cambio).

Qué hace, en un checkout completo de espressodevs-landing:
  1. En calendi/**/*.html y calendi/llms.txt: canonical, og:url, JSON-LD y links absolutos
     https://www.espressodevs.com/calendi/... -> https://calendi.uy/...
     y los links internos href="/calendi/x" -> href="/x" (los assets /calendi/assets/... no se tocan:
     calendi.uy los sirve por el proxy /calendi/:path*).
  2. En el resto del sitio (home de Espresso Devs, llms.txt raíz): los links a /calendi pasan a https://calendi.uy.
  3. sitemap.xml: saca las URLs de /calendi (calendi.uy tiene su propio sitemap, el de la app).
  4. vercel.json: 301 de www.espressodevs.com/calendi/* a calendi.uy/* (solo con ese host, así el proxy
     desde calendi.uy, que pide a espressodevs-landing.vercel.app, no entra en un bucle).

Uso:  python3 tools/calendi-uy-switch.py [--dry-run]
"""
import glob, json, re, sys

DOMAIN = 'https://calendi.uy'
OLD = 'https://www.espressodevs.com/calendi'
dry = '--dry-run' in sys.argv
changed = []

def write(path, new, old):
    if new != old:
        changed.append(path)
        if not dry:
            open(path, 'w').write(new)

# 1. páginas de Calendi
for path in glob.glob('calendi/**/*.html', recursive=True) + ['calendi/llms.txt', 'calendi/llms-full.txt']:
    s = open(path).read()
    n = s.replace(OLD + '/', DOMAIN + '/').replace(OLD + '"', DOMAIN + '"').replace(OLD + '\n', DOMAIN + '\n').replace(OLD + ' ', DOMAIN + ' ')
    n = re.sub(r'href="/calendi/(?!assets/|[^"]*\.(?:css|js|png|jpe?g|webp|svg|mp4|ico|json|txt)")([^"]*)"', r'href="/\1"', n)
    n = n.replace('href="/calendi/"', 'href="/"').replace('href="/calendi"', 'href="/"')
    # Directorio, guía de precios y turnos hoy: del host viejo de la app al dominio nuevo
    n = n.replace('https://calendi.espressodevs.com/salones', DOMAIN + '/salones')
    write(path, n, s)

# 2. resto del sitio: links a Calendi -> calendi.uy
for path in [p for p in glob.glob('**/*.html', recursive=True) if not p.startswith('calendi/')] + ['llms.txt']:
    s = open(path).read()
    n = s.replace(OLD + '/', DOMAIN + '/').replace(OLD, DOMAIN)
    n = re.sub(r'href="/calendi/?"', f'href="{DOMAIN}/"', n)
    n = re.sub(r'href="/calendi/(?!assets/)([^"]*)"', rf'href="{DOMAIN}/\1"', n)
    write(path, n, s)

# 3. sitemap: las URLs de Calendi salen del sitemap de espressodevs.com y pasan a calendi/sitemap.xml
#    (con el host calendi.uy). La app las lee de ahí para el sitemap de calendi.uy (app/sitemap.ts).
s = open('sitemap.xml').read()
pat = r'\s*<url>\s*<loc>https://www\.espressodevs\.com/calendi[^<]*</loc>.*?</url>'
urls = [u.replace(OLD, DOMAIN) for u in re.findall(pat, s, flags=re.S)]
write('sitemap.xml', re.sub(pat, '', s, flags=re.S), s)
if urls:
    cs = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(urls) + '\n</urlset>\n'
    changed.append('calendi/sitemap.xml')
    if not dry:
        open('calendi/sitemap.xml', 'w').write(cs)

# 4. redirects
s = open('vercel.json').read()
v = json.loads(s)
reds = v.setdefault('redirects', [])
host = [{'type': 'host', 'value': 'www.espressodevs.com'}]
want = [
    {'source': '/calendi', 'has': host, 'destination': DOMAIN + '/', 'permanent': True},
    {'source': '/calendi/', 'has': host, 'destination': DOMAIN + '/', 'permanent': True},
    {'source': '/calendi/:path((?!assets/).*)', 'has': host, 'destination': DOMAIN + '/:path', 'permanent': True},
    {'source': '/turnix', 'destination': DOMAIN + '/', 'permanent': True},
]
for r in want:
    reds[:] = [x for x in reds if x['source'] != r['source']]
    reds.append(r)
n = json.dumps(v, ensure_ascii=False, indent=2) + '\n'
write('vercel.json', n, s)

print(('[dry-run] ' if dry else '') + f'{len(changed)} archivos')
for c in changed[:200]:
    print(' -', c)
