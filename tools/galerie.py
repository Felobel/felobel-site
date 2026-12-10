"""Synchronise la page « Nos photos » avec le dossier Drive « 02_Memories/Classiques ».

Usage : python3 -I tools/galerie.py <dossier_photos_source>
- convertit chaque photo en WebP (1600 px max, sans métadonnées ni GPS) dans netlify-project/images/galerie/
- retire du site les photos qui ne sont plus dans le dossier source
- ignore les doublons exacts
- régénère la mosaïque de photos.html entre les marqueurs GALERIE
"""
import sys, os, hashlib, json, html
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'netlify-project', 'images', 'galerie')
PAGE = os.path.join(ROOT, 'netlify-project', 'photos.html')
MANIFEST = os.path.join(ROOT, 'tools', 'galerie-manifest.json')
EXT = ('.jpg', '.jpeg', '.png', '.webp', '.cr2', '.heic')
CREDITS = [('EP-', '© Parlement européen'), ('PFWB', '© PFWB')]
START, END = '<!-- GALERIE:DEBUT (généré par tools/galerie.py, ne pas modifier à la main) -->', '<!-- GALERIE:FIN -->'

def main(src):
    os.makedirs(OUT, exist_ok=True)
    seen, items = set(), []
    for n in sorted(os.listdir(src)):
        if not n.lower().endswith(EXT): continue
        p = os.path.join(src, n)
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:12]
        if h in seen: continue
        seen.add(h)
        dst = os.path.join(OUT, h + '.webp')
        if not os.path.exists(dst):
            im = ImageOps.exif_transpose(Image.open(p)).convert('RGB')
            im.thumbnail((1600, 1600), Image.LANCZOS)
            im.save(dst, 'WEBP', quality=80, method=6)
        w, hgt = Image.open(dst).size
        credit = next((c for k, c in CREDITS if k in n), '')
        items.append({'source': n, 'file': h + '.webp', 'w': w, 'h': hgt, 'credit': credit})
    removed = [f for f in os.listdir(OUT) if f.endswith('.webp') and f[:-5] not in seen]
    for f in removed: os.remove(os.path.join(OUT, f))
    items.sort(key=lambda i: i['file'])          # ordre « en vrac », stable d'une synchro à l'autre
    json.dump(items, open(MANIFEST, 'w'), ensure_ascii=False, indent=1)
    figs = []
    for i in items:
        cap = f'<span class="credit">{html.escape(i["credit"])}</span>' if i['credit'] else ''
        figs.append(f'      <figure class="masonry-item"><a href="/images/galerie/{i["file"]}" class="lb">'
                    f'<img src="/images/galerie/{i["file"]}" width="{i["w"]}" height="{i["h"]}" loading="lazy" decoding="async" '
                    f'alt="Photo d\'une activité Felobel"></a>{cap}</figure>')
    page = open(PAGE, encoding='utf-8').read()
    a, b = page.index(START) + len(START), page.index(END)
    page = page[:a] + '\n' + '\n'.join(figs) + '\n      ' + page[b:]
    open(PAGE, 'w', encoding='utf-8').write(page)
    print(f'{len(items)} photos en ligne, {len(removed)} retirée(s)')

if __name__ == '__main__':
    main(sys.argv[1])
