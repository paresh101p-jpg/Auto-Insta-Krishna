import io, os, re

EZOIC_HEAD = '''
  <!-- EzoicAds: Privacy Scripts -->
  <script data-cfasync="false" src="https://cmp.gatekeeperconsent.com/min.js"></script>
  <script data-cfasync="false" src="https://the.gatekeeperconsent.com/cmp.min.js"></script>
  <!-- EzoicAds: Header Script -->
  <script async src="//www.ezojs.com/ezoic/sa.min.js"></script>
  <script>window.ezstandalone=window.ezstandalone||{};ezstandalone.cmd=ezstandalone.cmd||[];</script>
  <script src="//ezoicanalytics.com/analytics.js"></script>'''

EZOIC_PLACEHOLDER = '''
  <div class="ezoic-ad-wrap" style="margin:16px auto;max-width:1200px;text-align:center;"><div id="ezoic-pub-ad-placeholder-118"></div></div>
'''

EZOIC_SHOWADS = '''  <script>window.ezstandalone=window.ezstandalone||{};ezstandalone.cmd=ezstandalone.cmd||[];ezstandalone.cmd.push(function(){var ids=[118,111,112,113,114,115,116,117];var present=ids.filter(function(id){return document.getElementById('ezoic-pub-ad-placeholder-'+id);});if(present.length) ezstandalone.showAds.apply(ezstandalone,present);});</script>
'''

def inject_ezoic_html(html: str) -> str:
    if not html or '<html' not in html.lower():
        return html
    # Skip ad wrapper iframes (Adsterra/Monetag) - Ezoic injection breaks them
    if 'data-ad-wrapper="true"' in html:
        return html
    if 'EzoicAds' not in html and '<head>' in html:
        html = html.replace('<head>', '<head>' + EZOIC_HEAD, 1)
    if 'ezoic-pub-ad-placeholder-118' not in html:
        # prefer after </header>, else after <body...>
        m = re.search(r'</header>', html, re.I)
        if m:
            html = html[:m.end()] + '\n' + EZOIC_PLACEHOLDER + html[m.end():]
        else:
            m2 = re.search(r'<body[^>]*>', html, re.I)
            if m2:
                html = html[:m2.end()] + '\n' + EZOIC_PLACEHOLDER + html[m2.end():]
    if 'ezstandalone.showAds' not in html and '</body>' in html:
        html = html.replace('</body>', EZOIC_SHOWADS + '</body>', 1)
    return html

def inject_ezoic_file(path: str) -> bool:
    try:
        c = io.open(path, encoding='utf-8').read()
    except Exception:
        return False
    new = inject_ezoic_html(c)
    if new != c:
        io.open(path, 'w', encoding='utf-8').write(new)
        return True
    return False
