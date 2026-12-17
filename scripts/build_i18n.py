"""Generate static English pages from the maintained French source and reviewed copy."""
from html.parser import HTMLParser
from html import escape
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://michelpalmer256-afk.github.io/beaver4x4ai/'
PAGES = ['index.html', 'assistance.html', 'confidentialite.html', 'mentions-legales.html']
COPY = json.loads((ROOT / 'locales/en.json').read_text())
UNCHANGED = {'BEAVER','4X4','Beaver 4x4','PRÉPARE · EXPLORE · PARTAGE','‹','›','☰','IMAC','iMac','APPLE WATCH','Apple Watch','IPHONE DUO','iPhone Duo','·','▲','FR','EN','|','Français','English'}
DESCRIPTIONS = {
 'index.html': ('Beaver 4x4 : Garage, Copilote, Trails, CB et Club réunis dans une app iPhone pour préparer, explorer et partager tes sorties tout-terrain.', 'Beaver 4x4: Garage, Copilot, Trails, CB and Club in one iPhone app to prepare, explore and share your off-road trips.'),
 'mentions-legales.html': ('Mentions légales du site et de l’app Beaver 4x4 : éditeur, hébergeur et contact.', 'Legal notice for the Beaver 4x4 website and app: publisher, host and contact.'),
 'assistance.html': ('Assistance Beaver 4x4 : contact et réponses aux questions fréquentes sur l’app.', 'Beaver 4x4 support: contact details and answers to common questions about the app.'),
 'confidentialite.html': ('Politique de confidentialité de Beaver 4x4 : données utilisées, stockage, durée et suppression.', 'Beaver 4x4 privacy policy: data used, storage, retention and deletion.')
}

def seo(page, lang):
    suffix = '' if page == 'index.html' else page
    fr, en = BASE + suffix, BASE + 'en/' + suffix
    description = DESCRIPTIONS[page][lang == 'en']
    url = en if lang == 'en' else fr
    title = {'index.html':'Beaver 4x4 — Prépare · Explore · Partage', 'assistance.html':'Assistance — Beaver 4x4', 'mentions-legales.html':'Mentions légales — Beaver 4x4', 'confidentialite.html':'Confidentialité — Beaver 4x4'}[page]
    if lang == 'en': title = COPY[title]
    return f'''<!-- seo:start -->
<meta name="description" content="{escape(description, quote=True)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="fr" href="{fr}">
<link rel="alternate" hreflang="en" href="{en}">
<link rel="alternate" hreflang="x-default" href="{fr}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(description, quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/partage-1200x630.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'fr_FR'}">
<meta property="og:locale:alternate" content="{'fr_FR' if lang == 'en' else 'en_US'}">
<!-- seo:end -->'''

def add_seo(source, page, lang):
    source = re.sub(r'<!-- seo:start -->.*?<!-- seo:end -->', '', source, flags=re.S)
    return source.replace('</head>', seo(page, lang) + '</head>', 1)

LEGAL = re.compile(r'<!-- legal:start -->.*?<!-- legal:end -->', re.S)

def inline(text):
    text = escape(text, quote=False)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    text = re.sub(r'(?<!["\w])(https://[^\s<)]+[^\s<).])', r'<a href="\1">\1</a>', text)
    return re.sub(r'(?<![\w:])([\w.]+@gmail\.com)', r'<a href="mailto:\1">\1</a>', text)

def markdown(text):
    """Small subset used by content/*.md: headings, lists, tables, paragraphs."""
    out = []
    for block in re.split(r'\n\s*\n', text.strip()):
        paragraph, items, rows = [], [], []
        def flush():
            if paragraph: out.append('<p>' + '<br>'.join(paragraph) + '</p>')
            if items: out.append('<ul>' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>')
            if rows:
                head, *body = rows
                out.append('<div class="legal-table"><table><thead><tr>' + ''.join(f'<th scope="col">{c}</th>' for c in head) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in body) + '</tbody></table></div>')
            paragraph.clear(); items.clear(); rows.clear()
        for line in block.splitlines():
            heading = re.match(r'(#{2,3}) (.+)', line)
            if heading:
                flush(); level = len(heading[1]); out.append(f'<h{level}>{inline(heading[2])}</h{level}>')
            elif line.startswith('- '):
                if paragraph or rows: flush()
                items.append(inline(line[2:]))
            elif line.startswith('|'):
                if paragraph or items: flush()
                if not re.fullmatch(r'[|\-\s:]+', line): rows.append([inline(c.strip()) for c in line.strip('|').split('|')])
            else:
                if items or rows: flush()
                paragraph.append(inline(line.strip()))
        flush()
    return '\n'.join(out)

def legal(source, page, lang):
    path = ROOT / 'content' / f'{Path(page).stem}.{lang}.md'
    if not path.exists(): return source
    return LEGAL.sub(lambda _: '<!-- legal:start -->\n' + markdown(path.read_text()) + '\n<!-- legal:end -->', source)

class English(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.missing, self.raw = [], set(), 0
    def translate(self, value):
        key = value.strip()
        if not key or key in UNCHANGED: return value
        if key not in COPY:
            self.missing.add(key)
            return value
        start = len(value) - len(value.lstrip())
        end = len(value.rstrip())
        return value[:start] + COPY[key] + value[end:]
    def handle_starttag(self, tag, attrs):
        raw = self.get_starttag_text()
        values = dict(attrs)
        for key, value in attrs:
            if value is None: continue
            translated = value
            if key in ('alt','aria-label','aria-roledescription','title','placeholder'):
                translated = self.translate(value)
            elif tag == 'html' and key == 'lang': translated = 'en'
            elif key in ('src','href') and not value.startswith(('#','http:','https:','mailto:','tel:','data:','/')):
                if value.startswith('assets/') or value.split('?')[0] in ('style.css','quality.css','quality.js','language.css','language.js','script.js','sitemap.xml'):
                    translated = '../' + value
                elif value == 'index.html': translated = './'
            elif key == 'srcset':
                translated = ', '.join('../' + item.strip() if item.strip().startswith('assets/') else item.strip() for item in value.split(','))
            if translated != value:
                raw = re.sub(r'('+re.escape(key)+r'\s*=\s*)([\"\']).*?\2', lambda m: m[1]+m[2]+escape(translated, quote=True)+m[2], raw, count=1)
        if 'data-language' in values:
            raw = re.sub(r'\saria-current="[^"]*"', '', raw)
            if values['data-language'] == 'en': raw = raw[:-1] + ' aria-current="page">'
        self.out.append(raw)
        if tag in ('script','style'): self.raw += 1
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs)
    def handle_endtag(self, tag):
        self.out.append('</'+tag+'>')
        if tag in ('script','style'): self.raw -= 1
    def handle_data(self, data):
        self.out.append(data if self.raw else escape(self.translate(data), quote=False))
    def handle_decl(self, decl): self.out.append('<!'+decl+'>')
    def handle_comment(self, data): self.out.append('<!--'+data+'-->')

def build(check=False):
    outputs = []
    for page in PAGES:
        original = (ROOT / page).read_text()
        french = legal(add_seo(original, page, 'fr'), page, 'fr')
        # Legal copy has its own reviewed English file and bypasses the string table.
        parser = English(); parser.feed(LEGAL.sub('<!-- legal:start --><!-- legal:end -->', french))
        if parser.missing: raise ValueError(f'Missing translations in {page}: {sorted(parser.missing)}')
        english = legal(add_seo(''.join(parser.out), page, 'en'), page, 'en')
        english = re.sub(r'<(div|p|small)([^>]*)>PRÉPARE · EXPLORE · PARTAGE</\1>', r'<\1\2 lang="fr">PRÉPARE · EXPLORE · PARTAGE</\1>', english)
        outputs += [(ROOT/page, french),(ROOT/'en'/page, english)]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for page in PAGES:
        suffix = '' if page == 'index.html' else page
        fr, en = BASE + suffix, BASE + 'en/' + suffix
        for url in [fr, en]:
            sitemap.append(f'<url><loc>{url}</loc><xhtml:link rel="alternate" hreflang="fr" href="{fr}"/><xhtml:link rel="alternate" hreflang="en" href="{en}"/><xhtml:link rel="alternate" hreflang="x-default" href="{fr}"/></url>')
    sitemap.append('</urlset>')
    outputs.append((ROOT/'sitemap.xml', '\n'.join(sitemap)+'\n'))
    if check:
        stale = [str(path.relative_to(ROOT)) for path, content in outputs if not path.exists() or path.read_text() != content]
        if stale: raise ValueError('Regenerate static pages: ' + ', '.join(stale))
        print('Static translations and SEO are up to date.')
        return
    for path, content in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    print('Built French SEO and three static English pages; all source text covered.')

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    build(check=parser.parse_args().check)
