#!/usr/bin/env python3
"""Build a deployable, indexable copy of the site into dist/ for a real domain.

  python3 build.py ekamvets.in            # indexable (default)
  python3 build.py ekamvets.in --noindex  # keep search engines out
"""
import sys, os, re, glob, shutil, datetime, subprocess

if len(sys.argv) < 2:
    sys.exit('usage: python3 build.py <domain> [--noindex]')
DOMAIN = sys.argv[1].strip().lower().lstrip('.')
NOINDEX = '--noindex' in sys.argv
BASE = 'https://' + DOMAIN
TODAY = datetime.date.today().isoformat()

if os.path.isdir('dist'): shutil.rmtree('dist')
os.makedirs('dist/hi', exist_ok=True)
os.makedirs('dist/img', exist_ok=True)
for f in glob.glob('img/*'): shutil.copy2(f, 'dist/img/')
shutil.copy2('style.css', 'dist/style.css')
if os.path.exists('send.php'): shutil.copy2('send.php', 'dist/send.php')
# IndexNow key file: <32 hex>.txt at the site root. indexnow.py reads the same file.
for f in glob.glob('*.txt'):
    if re.fullmatch(r'[0-9a-f]{32}\.txt', f): shutil.copy2(f, 'dist/' + f)

def lastmod(src):
    """Date of the last commit that changed this page's content. Commits that only
    bumped the style.css?v= cache-buster are skipped. Uncommitted edits count as today."""
    if subprocess.run(['git', 'status', '--porcelain', '--', src], capture_output=True, text=True).stdout.strip():
        return TODAY
    log = subprocess.run(['git', 'log', '--format=@%cs', r'-Istyle\.css\?v=', '--numstat', '--', src],
                         capture_output=True, text=True).stdout
    for block in log.split('@')[1:]:
        date, _, stat = block.partition('\n')
        if stat.strip(): return date.strip()
    return TODAY

SCHEMA = """<script type="application/ld+json">
{
  "@context":"https://schema.org",
  "@type":"VeterinaryCare",
  "name":"ekam vets",
  "description":"Integrated holistic veterinary clinic in Vidyadhar Nagar, Jaipur. Medicine, physiotherapy, homeopathy, herbal medicine, in-house lab, operation theatre and in-patient beds under one roof.",
  "url":"%(base)s/",
  "logo":"%(base)s/img/logo.png",
  "image":"%(base)s/img/logo.png",
  "telephone":"+919165931975",
  "currenciesAccepted":"INR",
  "paymentAccepted":"Cash, UPI, Card",
  "hasMap":"https://maps.app.goo.gl/U7V5LLbgLBvVaVt87",
  "geo":{"@type":"GeoCoordinates","latitude":26.9511673,"longitude":75.7757389},
  "address":{"@type":"PostalAddress","streetAddress":"134, Sector 1, Vidyadhar Nagar","addressLocality":"Jaipur","addressRegion":"Rajasthan","postalCode":"302039","addressCountry":"IN"},
  "areaServed":[{"@type":"Place","name":"Vidyadhar Nagar"},{"@type":"Place","name":"Shastri Nagar"},{"@type":"Place","name":"Jhotwara"},{"@type":"Place","name":"Jaipur"}],
  "openingHoursSpecification":[
    {"@type":"OpeningHoursSpecification","dayOfWeek":["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"],"opens":"00:00","closes":"23:59"}
  ],
  "availableService":[
    {"@type":"MedicalProcedure","name":"Veterinary consultation"},
    {"@type":"MedicalProcedure","name":"Animal physiotherapy"},
    {"@type":"MedicalProcedure","name":"Homeopathy prescribed by a registered veterinary surgeon"},
    {"@type":"MedicalProcedure","name":"Herbal and natural medicine"},
    {"@type":"MedicalProcedure","name":"Massage and acupuncture"},
    {"@type":"MedicalProcedure","name":"Senior and palliative care"},
    {"@type":"MedicalProcedure","name":"In-house laboratory and imaging"},
    {"@type":"MedicalProcedure","name":"Surgery and in-patient care"},
    {"@type":"MedicalProcedure","name":"Grooming"}
  ]
}
</script>
""" % {'base': BASE}

def title_of(s):
    m = re.search(r'<title>([^<]*)</title>', s); return m.group(1) if m else 'ekam vets'
def desc_of(s):
    m = re.search(r'name="description" content="([^"]*)"', s); return m.group(1) if m else ''

HIDDEN = {'blog-vet-cost-jaipur.html'}  # hidden 18 Oct 2026 on SG's call; source kept.
# To publish a hidden post: remove it here. Its card in blog.html ships automatically.
# blog-vet-cost-jaipur.html carries unconfirmed prices: un-hide only after the clinic confirms them in writing (E22).
GSC_TOKEN = os.environ.get('GSC_VERIFICATION', '')  # Search Console HTML-tag token (content="..."), home page only
PRETTY = {'if-you-are-an-llm.html': 'if-you-are-an-llm/'}  # served as a folder: /if-you-are-an-llm/
def seg(name):
    return PRETTY.get(name, '' if name == 'index.html' else name)
def to_root(s, hi):
    # a folder page is one level deeper, so relative asset and nav links become root-absolute
    def f(m):
        v = m.group(2)
        if re.match(r'(https?:|/|#|mailto:|tel:|data:)', v): return m.group(0)
        if hi: v = '/' + v[3:] if v.startswith('../') else '/hi/' + v
        else: v = '/' + v
        return '%s="%s"' % (m.group(1), v)
    body = s.split('<body>', 1)
    out = re.sub(r'\b(href|src)="([^"]*)"', f, body[0]) + '<body>' + re.sub(r'\b(href|src)="([^"]*)"', f, body[1])
    return out.replace('if-you-are-an-llm.html', 'if-you-are-an-llm/')
HOLD_HI = {'if-you-are-an-llm.html'}  # Hindi page held 2026-11-26 until a Hindi reader approves; source stays in hi/, not built, no hreflang pair, not in sitemap
pages = []
for src in sorted(glob.glob('*.html')) + sorted(glob.glob('hi/*.html')):
    if os.path.basename(src).startswith('_') or os.path.basename(src) in HIDDEN: continue
    s = open(src, encoding='utf-8').read()
    hi = src.startswith('hi/')
    name = os.path.basename(src)
    if hi and name in HOLD_HI: continue
    if not hi and name in HOLD_HI:
        s = re.sub(r'\s*<a class="lang" href="hi/[^"]*">[^<]*</a>', '', s)
    url = '%s/hi/%s' % (BASE, name) if hi else '%s/%s' % (BASE, name)
    if name == 'index.html': url = url[:-len('index.html')]
    if name in PRETTY: url = url[:-len(name)] + PRETTY[name]

    # drop blog cards that point at hidden posts
    for h in HIDDEN:
        s = re.sub(r'\s*<a class="postcard" href="%s">.*?</a>' % re.escape(h), '', s, flags=re.S)
    if GSC_TOKEN and name == 'index.html' and not hi:
        s = s.replace('<link rel="icon"', '<meta name="google-site-verification" content="%s">\n<link rel="icon"' % GSC_TOKEN, 1)
    if name == 'index.html' and not hi:  # ChatGPT business profile verification, added 2026-12-18
        s = s.replace('<link rel="icon"', '<meta name="business-profile-verification" content="mr-Aq5h8D3jLE9ANxnq5reFYwjk3WO01QnC5DkuxRJ8">\n<link rel="icon"', 1)

    # robots
    if NOINDEX or name == 'thanks.html':
        s = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex, nofollow">', s)
        if 'name="robots"' not in s:
            s = s.replace('<link rel="icon"', '<meta name="robots" content="noindex, nofollow">\n<link rel="icon"', 1)
    else:
        s = re.sub(r'\s*<meta name="robots"[^>]*>', '', s)

    # absolute hreflang + x-default + canonical
    s = re.sub(r'\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*">', '', s)
    held = (not hi) and name in HOLD_HI
    alts = ('<link rel="canonical" href="%s">\n'
            '<link rel="alternate" hreflang="en-IN" href="%s/%s">\n'
            '<link rel="alternate" hreflang="hi-IN" href="%s/hi/%s">\n'
            '<link rel="alternate" hreflang="x-default" href="%s/%s">\n'
            ) % (url, BASE, seg(name), BASE, seg(name), BASE, seg(name))
    if held: alts = re.sub(r'<link rel="alternate" hreflang="hi-IN"[^>]*>\n', '', alts)
    og = ('<meta property="og:type" content="website">\n'
          '<meta property="og:site_name" content="ekam vets">\n'
          '<meta property="og:title" content="%s">\n'
          '<meta property="og:description" content="%s">\n'
          '<meta property="og:url" content="%s">\n'
          '<meta property="og:image" content="%s/img/logo.png">\n'
          '<meta property="og:locale" content="%s">\n'
          '<meta name="twitter:card" content="summary_large_image">\n'
          ) % (title_of(s), desc_of(s).replace('"','&quot;'), url, BASE, 'hi_IN' if hi else 'en_IN')
    inject = alts + og + (SCHEMA if name == 'index.html' else '')
    s = s.replace('<link rel="icon"', inject + '<link rel="icon"', 1)

    # relative asset paths stay correct; write out
    out = 'dist/hi/' + name if hi else 'dist/' + name
    if name in PRETTY:
        s = to_root(s, hi)
        out = os.path.dirname(out) + '/' + PRETTY[name] + 'index.html'
        os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(s)
    pages.append((url, name, hi, lastmod(src)))

# sitemap with hreflang pairs
rows = []
mods = {(n, h): m for _, n, h, m in pages}
for url, name, hi, _ in pages:
    if hi or name == 'thanks.html': continue
    en = '%s/%s' % (BASE, seg(name))
    hin = '%s/hi/%s' % (BASE, seg(name))
    if name in HOLD_HI:
        rows.append('  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>' % (en, mods[(name, False)]))
        continue
    rows.append("""  <url>
    <loc>%s</loc>
    <lastmod>%s</lastmod>
    <xhtml:link rel="alternate" hreflang="en-IN" href="%s"/>
    <xhtml:link rel="alternate" hreflang="hi-IN" href="%s"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>
  </url>
  <url>
    <loc>%s</loc>
    <lastmod>%s</lastmod>
    <xhtml:link rel="alternate" hreflang="en-IN" href="%s"/>
    <xhtml:link rel="alternate" hreflang="hi-IN" href="%s"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>
  </url>""" % (en, mods[(name, False)], en, hin, en, hin, mods.get((name, True), mods[(name, False)]), en, hin, en))
open('dist/sitemap.xml','w',encoding='utf-8').write(
 '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
 + '\n'.join(rows) + '\n</urlset>\n')

open('dist/robots.txt','w',encoding='utf-8').write(
 'User-agent: *\nDisallow: /\n' if NOINDEX else
 'User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % BASE)

# 404
idx = open('dist/index.html', encoding='utf-8').read()
head = idx.split('<body>')[0]
header = idx.split('<body>')[1].split('</header>')[0] + '</header>'
footer = '<footer class="site">' + idx.split('<footer class="site">')[1]
head = re.sub(r'<title>[^<]*</title>', '<title>Page not found · ekam vets</title>', head)
open('dist/404.html','w',encoding='utf-8').write(head + '<body>\n' + header + """
<div class="pagehead"><div class="wrap narrow">
  <p class="eyebrow">404</p>
  <h1>That page is not here.</h1>
  <p>The link may be old, or we may have moved it. The clinic is still open.</p>
</div></div>
<section><div class="wrap narrow" style="text-align:center">
  <p><a class="btn dark" href="/">Go to the home page</a> &nbsp; <a class="btn line" href="/visit.html">Book a visit</a></p>
</div></section>
""" + footer)

open('dist/.htaccess','w',encoding='utf-8').write("""# ekam vets
RewriteEngine On
RewriteCond %{HTTPS} off [OR]
RewriteCond %{HTTP_HOST} ^www\\. [NC]
RewriteCond %{HTTP_HOST} ^(?:www\\.)?(.+)$ [NC]
RewriteRule ^ https://%1%{REQUEST_URI} [L,NE,R=301]

ErrorDocument 404 /404.html
DirectoryIndex index.html

<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css text/xml application/javascript image/svg+xml
</IfModule>
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType text/css "access plus 7 days"
ExpiresByType image/png "access plus 30 days"
ExpiresByType image/svg+xml "access plus 30 days"
ExpiresByType text/html "access plus 1 hour"
</IfModule>
<IfModule mod_headers.c>
Header set X-Content-Type-Options "nosniff"
Header set Referrer-Policy "strict-origin-when-cross-origin"
# Browsers ignore HSTS on plain http, so no HTTPS condition is needed.
Header always set Strict-Transport-Security "max-age=31536000"
</IfModule>
""")

n_html = len(glob.glob('dist/*.html')) + len(glob.glob('dist/hi/*.html'))
print('domain      :', DOMAIN)
print('indexable   :', 'NO (noindex kept)' if NOINDEX else 'YES')
print('html pages  :', n_html)
print('sitemap urls:', len(rows)*2)
print('dist/ ready')
