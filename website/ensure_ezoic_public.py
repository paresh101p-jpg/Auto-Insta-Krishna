import io, os, re

PUBLIC = os.path.join(os.path.dirname(__file__), "public")
EZOIC_HEAD = '''
  <!-- EzoicAds: Privacy Scripts -->
  <script data-cfasync="false" src="https://cmp.gatekeeperconsent.com/min.js"></script>
  <script data-cfasync="false" src="https://the.gatekeeperconsent.com/cmp.min.js"></script>
  <!-- EzoicAds: Header Script -->
  <script async src="//www.ezojs.com/ezoic/sa.min.js"></script>
  <script>window.ezstandalone=window.ezstandalone||{};ezstandalone.cmd=ezstandalone.cmd||[];</script>
  <script src="//ezoicanalytics.com/analytics.js"></script>'''
PLACEHOLDER = '\n  <div class="ezoic-ad-wrap" style="margin:16px auto;max-width:1200px;text-align:center;"><div id="ezoic-pub-ad-placeholder-118"></div></div>\n'
SHOWADS = '  <script>window.ezstandalone=window.ezstandalone||{};ezstandalone.cmd=ezstandalone.cmd||[];ezstandalone.cmd.push(function(){var ids=[118,111,112,113,114,115,116,117];var present=ids.filter(function(id){return document.getElementById(\'ezoic-pub-ad-placeholder-\'+id);});if(present.length) ezstandalone.showAds.apply(ezstandalone,present);});</script>\n'

changed = 0
for root, dirs, files in os.walk(PUBLIC):
    # Skip ad wrapper iframes (Adsterra/Monetag) - Ezoic injection breaks them
    rel_root = os.path.relpath(root, PUBLIC).replace('\\','/')
    if rel_root == 'ads' or rel_root.startswith('ads/'):
        continue
    for f in files:
        if not f.lower().endswith('.html'):
            continue
        p = os.path.join(root, f)
        try:
            c = io.open(p, encoding='utf-8').read()
        except Exception:
            continue
        orig = c
        if '<html' not in c.lower():
            continue
        if 'EzoicAds' not in c and '<head>' in c:
            c = c.replace('<head>', '<head>' + EZOIC_HEAD, 1)
        if 'ezoic-pub-ad-placeholder-118' not in c:
            m = re.search(r'</header>', c, re.I)
            if m:
                c = c[:m.end()] + '\n' + PLACEHOLDER + c[m.end():]
            else:
                m2 = re.search(r'<body[^>]*>', c, re.I)
                if m2:
                    c = c[:m2.end()] + '\n' + PLACEHOLDER + c[m2.end():]
        if 'ezstandalone.showAds' not in c and '</body>' in c:
            c = c.replace('</body>', SHOWADS + '</body>', 1)
        if c != orig:
            io.open(p, 'w', encoding='utf-8').write(c)
            changed += 1
print(f'Ezoic ensured in {changed} files')
