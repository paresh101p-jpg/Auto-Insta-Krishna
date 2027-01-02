#!/usr/bin/env python3
"""Offline mobile editorial package -> isolated, validated PR candidate (never publish)."""
import argparse, hashlib, html, json, re, shutil, tempfile, unicodedata, sys
sys.dont_write_bytecode = True
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from html.parser import HTMLParser
from future_article_guard import verify_banner_contract, DATE
from article_editorial_quality import (check_content, check_risky_assertions, review_record, visible_sources,
    same_intent, read_minutes, verify_page_metadata)
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

ORIGIN = "https://krishnavibez.in"
TEMPLATE = "man-bar-bar-bhatke-to-gita-ka-ek-shlok"
IST = timezone(timedelta(hours=5, minutes=30))
SUFFIXES = ("hero", "1", "2", "3")
PUBLIC = "website/public"
LISTS = ("index.html", "articles.html", "articles-sitemap.xml", "rss.xml")
ALLOWED = {"section", "h2", "h3", "p", "ul", "ol", "li", "strong", "em", "b", "i", "blockquote", "br", "a"}
APPROVED_SOURCE_HOSTS = {"heritage.iitk.ac.in", "vedabase.io", "www.gitasupersite.iitk.ac.in", "www.drikpanchang.com"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ID = re.compile(r"[a-z][a-z0-9-]{0,80}\Z")

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def normalized(value):
    return " ".join(re.findall(r"[\w\u0900-\u097f]+", unicodedata.normalize("NFKC", html.unescape(value)).casefold(), re.UNICODE))

def duplicate_topic(a,b):
    a,b=normalized(a.replace("-"," ")),normalized(b.replace("-"," "))
    if a==b: return True
    aa,bb=set(a.split()),set(b.split())
    if min(len(aa),len(bb))>=5 and len(aa&bb)/max(len(aa),len(bb))>=.85: return True
    return min(len(a),len(b))>=24 and SequenceMatcher(None,a,b,autojunk=False).ratio()>=.93

def approved_url(value):
    u = urlparse(value)
    try:
        trusted = u.hostname in APPROVED_SOURCE_HOSTS or (u.hostname == 'www.wisdomlib.org' and u.path.startswith('/hinduism/book/padma-purana-sanskrit/'))
        return u.scheme == 'https' and trusted and not u.username and not u.password and not u.port
    except ValueError:
        return False

class Body(HTMLParser):
    def __init__(self, sources):
        super().__init__(convert_charrefs=True)
        self.stack, self.out, self.ids, self.anchors = [], [], set(), set()
        self.sources = sources

    def handle_starttag(self, tag, attrs):
        require(tag in ALLOWED, "unsafe body tag: " + tag)
        a = dict(attrs)
        require(len(a) == len(attrs), "duplicate attribute")
        require(set(a) <= ({"id"} if tag in {"section", "h2", "h3"} else {"href"} if tag == "a" else set()), "unsafe attribute")
        if "id" in a:
            require(ID.fullmatch(a["id"] or "") and a["id"] not in self.ids, "invalid or duplicate section ID")
            self.ids.add(a["id"])
        if tag == "a":
            url = a.get("href", "")
            if url.startswith("#"):
                require(ID.fullmatch(url[1:]), "unsafe anchor")
                self.anchors.add(url[1:])
            else:
                require(url in self.sources and approved_url(url), "unapproved source URL")
        self.out.append("<" + tag + "".join(f' {k}="{html.escape(v, quote=True)}"' for k,v in attrs) + ">")
        if tag != "br":
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        require(tag == "br", "unsupported self-closing element")
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        require(self.stack and self.stack.pop() == tag, "unbalanced body")
        self.out.append("</" + tag + ">")

    def handle_data(self, data):
        self.out.append(html.escape(data, quote=False))

    def handle_comment(self, data):
        raise ValueError("body comments not allowed")

    def handle_decl(self, data):
        raise ValueError("declaration not allowed")

    def handle_pi(self, data):
        raise ValueError("processing instruction not allowed")

    def unknown_decl(self, data):
        raise ValueError("unknown declaration not allowed")

    def clean(self, value):
        self.feed(value)
        self.close()
        require(not self.stack and self.anchors <= self.ids, "unbalanced body or broken anchor")
        return "".join(self.out)

def replace_once(source, pattern, callback, label, flags=0):
    matches = list(re.finditer(pattern, source, flags))
    require(len(matches) == 1, f"{label}: expected one template match, got {len(matches)}")
    return re.sub(pattern, callback, source, count=1, flags=flags)

def local_images(paths, output, slug):
    from PIL import Image, ImageOps
    require(len(paths) == 4 and len(set(Path(p).resolve() for p in paths)) == 4, "exactly four distinct source files required")
    source_hashes, result_hashes = set(), set()
    for path, suffix in zip(paths, SUFFIXES):
        raw = Path(path).read_bytes()
        require(len(raw) > 50000, "source image too small")
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im.load()
            im = ImageOps.exif_transpose(im).convert("RGB")
            require(im.width >= 1000 and im.height >= 560 and 1.6 < im.width/im.height < 1.95, "expected landscape source")
            exact = hashlib.sha256(im.tobytes()).hexdigest()
            require(exact not in source_hashes, "duplicate source pixels")
            source_hashes.add(exact)
            dst = output / f"{slug}-{suffix}.jpg"
            require(not dst.exists(), "image overwrite")
            result = ImageOps.fit(im, (1200,675), Image.Resampling.LANCZOS)
            require(hashlib.sha256(result.tobytes()).hexdigest() not in result_hashes, "duplicate normalized image")
            result_hashes.add(hashlib.sha256(result.tobytes()).hexdigest())
            result.save(dst, "JPEG", quality=88, progressive=True, optimize=True)
            dst.chmod(0o644)
        with Image.open(dst) as result:
            result.verify()
        with Image.open(dst) as result:
            result.load()
            require(result.format == "JPEG" and result.size == (1200,675) and result.info.get("progressive"), "invalid output JPEG")

def render(template, spec, date):
    slug, title, desc = spec["slug"], spec["title"], spec["meta_description"]
    href = ORIGIN + "/articles/" + slug
    hero = "/images/articles/" + slug + "-hero.jpg"
    uri = ORIGIN + hero
    # Strip only the unapproved Ezoic provider load and callbacks on this NEW page.
    # Keep existing consent scripts, shared CSS, and active Adsterra markup untouched.
    template = re.sub(r'<script[^>]*src="(?:https?:)?//(?:www\.ezojs\.com/ezoic/sa\.min\.js|ezoicanalytics\.com/analytics\.js)"[^>]*>\s*</script>', "", template)
    template = re.sub(r'<script>window\.ezstandalone=.*?</script>', "", template, flags=re.S)
    template = re.sub(r'<div class="ezoic-ad-wrap"[^>]*><div id="ezoic-pub-ad-placeholder-\d+"></div></div>', "", template)
    require(not re.search(r'ezoic/sa\.min\.js|ezoicanalytics\.com/analytics\.js|ezstandalone|ezoic-pub-ad-placeholder-', template), "unknown Ezoic integration requires review")
    template = template.replace('src="assets/logo.png"', 'src="/assets/logo.png"')
    # Remove unrelated legacy template keywords on this future page only.
    template = re.sub(r'<meta name="keywords"[^>]*>\s*', '', template)
    template = template.replace(ORIGIN + "/articles/" + TEMPLATE, href)
    esc = lambda x: html.escape(x, quote=True)
    template = replace_once(template, r"<title>.*?</title>", lambda _: "<title>"+esc(title)+" | KrishnaVibez</title>", "title", re.S)
    template = replace_once(template, r'(<link rel="canonical" href=")[^"]*(")',lambda m:m[1]+href+m[2],"canonical")
    for name, value, attribute in (("description",desc,"name"),("og:title",title,"property"),("og:description",desc,"property"),("og:url",href,"property"),("og:image",uri,"property"),("og:image:width","1200","property"),("og:image:height","675","property"),("twitter:title",title,"name"),("twitter:description",desc,"name"),("twitter:image",uri,"name")):
        template=replace_once(template,rf'(<meta {attribute}="{re.escape(name)}" content=")[^"]*(")',lambda m,v=value:m[1]+esc(v)+m[2],name)
    def schema(m):
        obj=json.loads(m[1])
        graph=obj.get("@graph", [obj])
        articles=[x for x in graph if x.get("@type") in ("Article","BlogPosting","NewsArticle")]
        require(len(articles)==1, "unexpected schema article count")
        item=articles[0]
        item.update(headline=title, description=desc, datePublished=date.isoformat(), dateModified=date.isoformat(), mainEntityOfPage=href, image=uri)
        for k in ("keywords","articleSection","about","wordCount","citation"):
            item.pop(k,None)
        for x in graph:
            if x.get("@type")=="BreadcrumbList":
                crumb=x["itemListElement"][-1]
                crumb.update(name=title,item=href)
        return '<script type="application/ld+json">'+json.dumps(obj,ensure_ascii=False,indent=2).replace("<","\\u003c")+'</script>'
    template=replace_once(template,r'<script type="application/ld\+json">(.*?)</script>',schema,"article schema",re.S)
    template=replace_once(template,r'(<header class="articles-hero">\s*)<h1>.*?</h1>(\s*<p>).*?(</p>\s*</header>)',lambda m:m[1]+'<p><strong>'+esc(spec.get('badge','आध्यात्मिक ज्ञान'))+'</strong></p>'+m[2]+esc(spec.get('hero_subtitle',desc))+m[3], 'header',re.S)
    for klass,value in (("article-badge",spec.get("badge","🙏 आध्यात्मिक ज्ञान")),("article-title",title)):
        tag="h1" if klass=="article-title" else "div"
        template=replace_once(template,rf'(<{tag} class="{klass}">).*?(</{tag}>)',lambda m,v=value:m[1]+esc(v)+m[2],klass,re.S)
    template=replace_once(template,r'(<div class="meta-bar">).*?(</div>)',lambda m:m[1]+f'<span>✍️ KrishnaVibez</span><span>📅 {date:%d/%m/%Y}</span><span>⏱️ {esc(spec.get("read_time","6 मिनट पढ़ें"))}</span><span id="kv-views-count-top" class="views-badge">👁️ —</span>'+m[2],"meta",re.S)
    template=replace_once(template,r'(<div class="hero-img-box">\s*<img\s)[^>]*>',lambda m:m[1]+f'src="{hero}" alt="{esc(spec["hero_alt"])}" loading="eager" width="1200" height="675" fetchpriority="high">',"hero",re.S)
    template=template.replace('<div class="toc-card">', '<p>चित्र: AI-निर्मित भक्तिमय चित्रण</p>\n    <div class="toc-card">', 1)
    sources=set(item["url"] for item in spec.get("sources", []))
    require(all(approved_url(x) for x in sources), "invalid source")
    sections=spec["sections"]
    require(isinstance(sections,list) and len(sections)==3,"three sections required")
    ids=set()
    rendered=[]
    toc=[]
    for i,sec in enumerate(sections,1):
        ident=sec["id"]; heading=sec["heading"]
        require(ID.fullmatch(ident) and ident not in ids,"duplicate/invalid section")
        ids.add(ident)
        body=Body(sources)
        clean=body.clean(sec["html"])
        require(not body.ids and not body.anchors,"section markup must not introduce IDs/anchors")
        require(len(normalized(clean))>=80,"section too short")
        alt=esc(sec["image_alt"])
        require(bool(alt.strip()),"missing inline image alt")
        rendered.append(f'<section class="article-content" id="{ident}"><h2>{esc(heading)}</h2>{clean}<p><img src="/images/articles/{slug}-{i}.jpg" alt="{alt}" style="width: 100%; height: auto; border-radius: 12px; display: block;" width="1200" height="675" loading="lazy"></p></section>')
        toc.append(f'<li><a href="#{ident}">{esc(heading)}</a></li>')
    template=replace_once(template,r'(<div class="toc-card">.*?<ul>).*?(</ul>.*?</div>)',lambda m:m[1]+"".join(toc)+m[2],"TOC",re.S)
    body_html='\n'.join(rendered)
    check_content(body_html,[sec['html'] for sec in sections])
    visible_sources(body_html,spec['sources'])
    template=replace_once(template,r'(<article class="article-content">).*?(</article>)',lambda m:m[1]+"\n"+body_html+"\n"+m[2],"body",re.S)
    for token in ('class="navbar"','class="articles-hero"','class="article-title"','class="meta-bar"','class="hero-img-box"','class="toc-card"','class="share-bar"','id="kv-views-count-top"'):
        require(template.count(token)==1,"layout count: "+token)
    for suf in SUFFIXES:
        require(len(re.findall(r'<img[^>]+src="/images/articles/'+slug+'-'+suf+r'\.jpg"',template))==1, "image count mismatch")
    require(f'/articles/{TEMPLATE}' not in template, "stale article URL remains")
    verify_banner_contract(template)
    verify_page_metadata(template,title,desc,href,uri,date,[f'/images/articles/{slug}-{s}.jpg' for s in SUFFIXES])
    return template

def prepare(repo, spec, images, out):
    repo=Path(repo).resolve(); out=Path(out).absolute()
    require(not out.exists(),"output already exists")
    require(repo != out and repo not in out.parents,"candidate output must be outside source repo")
    pub=repo/PUBLIC
    slug=spec["slug"]
    require(SLUG.fullmatch(slug) and len(slug)<=100 and not re.search(r"(?:19|20)\d{2}",slug),"invalid evergreen slug")
    require(isinstance(spec["title"],str) and 8<=len(spec["title"])<=180,"invalid title")
    require(isinstance(spec["meta_description"],str) and 20<=len(spec["meta_description"])<=280,"invalid meta description")
    # Source verification is human-provided evidence, not a claim this offline gate proves it.
    require(spec.get("editor_verified_sources") is True,"editor source review missing")
    review_record(spec.get('editorial_review'),{'human','separate_editor_pass'})
    check_risky_assertions(spec['title']+' '+spec['meta_description'])
    require(isinstance(spec.get('sections'),list) and len(spec['sections'])==3,'three image-bearing sections required')
    require(isinstance(spec.get('hero_alt'),str) and spec['hero_alt'].strip(),'descriptive hero image alt required')
    spec=dict(spec, read_time=f"{read_minutes(' '.join(sec['html'] for sec in spec['sections']))} मिनट पढ़ें")
    require(all(item.get('checked_date') and item.get('claim') and item.get('reference') for item in spec.get('sources',[])), 'source evidence incomplete')
    articles=pub/"articles"
    require(articles.is_dir() and (articles/(TEMPLATE+".html")).is_file(),"canonical template unavailable")
    require(spec.get("sources"),"at least one reviewed source required")
    require(all(approved_url(item.get("url","")) for item in spec["sources"]),"source URL not approved")
    for item in spec["sources"]:
        when=datetime.fromisoformat(item["checked_date"]).date()
        require(0 <= (datetime.now(IST).date()-when).days <= 30,"source review stale")
    explicit_date = DATE.search(' '.join([spec['title'],spec['meta_description']]+[' '.join(check_content(sec['html']).parts) for sec in spec['sections']]))
    if explicit_date or spec.get('festival_date'):
        event=spec.get('festival_date',{})
        require(event.get('region') and event.get('date') and event.get('source_url') in {x['url'] for x in spec['sources']},'specific calendar/date claim requires current region/date and reviewed source')
        datetime.fromisoformat(event['date'])
    for path in articles.glob("*.html"):
        require(not duplicate_topic(path.stem,slug) and not same_intent(path.stem,slug),"duplicate/near-duplicate slug or intent")
        s=path.read_text(encoding="utf-8")
        title=re.search(r'<h1 class="article-title">(.*?)</h1>',s,re.S)
        if title:
            require(not duplicate_topic(re.sub("<[^>]*>","",title[1]),spec["title"]) and not same_intent(re.sub("<[^>]*>","",title[1]),spec["title"]),"duplicate/near-duplicate title or intent")
    for suf in SUFFIXES:
        require(not (pub/"images"/"articles"/f"{slug}-{suf}.jpg").exists(),"existing image collision")
    url=ORIGIN+"/articles/"+slug
    for name in LISTS:
        require((pub/name).is_file(),"missing existing listing/feed")
        require(not re.search(r'(?:https://krishnavibez\.in)?/articles/'+re.escape(slug)+r'(?=["<\s])',(pub/name).read_text(encoding="utf-8")),"existing listing/feed collision")
    date=datetime.now(IST)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="kv-mobile-",dir=out.parent) as tmp:
        staged=Path(tmp)/"candidate"
        dst=staged/PUBLIC
        (dst/"articles").mkdir(parents=True)
        (dst/"images"/"articles").mkdir(parents=True)
        local_images(images,dst/"images"/"articles",slug)
        template=(articles/(TEMPLATE+".html")).read_bytes()
        require(hashlib.sha256(template).hexdigest()=="8eab59dd4e92c8af62b427c29d682c03fa87960c2c3dd3949aecaea3443d332a","canonical template changed; review required")
        text=render(template.decode("utf-8"),spec,date)
        (dst/"articles"/(slug+".html")).write_text(text,encoding="utf-8")
        for name in LISTS:
            shutil.copy2(pub/name,dst/name)
        # Use the existing site-specific card builder in an isolated tree only.
        helper=repo/"website"/"add_article_card.py"
        require(helper.is_file(),"listing card helper unavailable")
        require(hashlib.sha256(helper.read_bytes()).hexdigest()=="a76cfcc578a0f16fac7a96739e542fa42ee36112c0f32d837b7d9bb95cc7a9ac","card helper changed; review required")
        import importlib.util
        module_spec=importlib.util.spec_from_file_location("kv_staged_card",helper)
        module=importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
        module.REPO_ROOT=str(staged); module.PUBLIC_DIR=str(dst)
        module.PAGE_FILES=[str(dst/x) for x in LISTS[:2]]
        module.SITEMAP_FILE=str(dst/LISTS[2]); module.RSS_FILE=str(dst/LISTS[3])
        img=f"/images/articles/{slug}-hero.jpg"
        summary=spec["meta_description"]
        require("]]>" not in summary,"unsafe CDATA terminator")
        card=module.build_card(slug,spec["title"],summary,spec.get("badge","गीता ज्ञान"),img,spec.get("read_time","6 मिनट पठन"))
        for path in module.PAGE_FILES:
            require(module.add_card_to_page(path,slug,card).startswith("ADDED:"),"card insertion failed")
        require(module.add_to_sitemap(slug,date.strftime("%Y-%m-%d")).startswith("ADDED:"),"sitemap insertion failed")
        require(module.add_to_rss(slug,spec["title"],summary,spec.get("badge","गीता ज्ञान"),img,date).startswith("ADDED:"),"RSS insertion failed")
        for name in LISTS[:2]:
            old=(pub/name).read_text(encoding="utf-8"); new=(dst/name).read_text(encoding="utf-8")
            # The sole transformation is one insert; no existing listing text can disappear.
            marker="\n"+card
            require(new.count(marker)==1 and new.replace(marker,"",1)==old,"listing altered outside new card")
        for name,element in ((LISTS[2],"loc"),(LISTS[3],"link")):
            def vals(path):
                tree=ET.parse(path)
                return [x.text for x in tree.iter() if x.tag.rsplit("}",1)[-1]==element and x.text is not None]
            old=vals(pub/name); new=vals(dst/name)
            require(new.count(url)==1 and sorted(x for x in new if x!=url)==sorted(old),"feed changed old URLs")
        files={str(x.relative_to(staged)):hashlib.sha256(x.read_bytes()).hexdigest() for x in staged.rglob("*") if x.is_file()}
        require(len(files)==9,"unexpected candidate file count")
        (staged/"candidate-manifest.json").write_text(json.dumps({"slug":slug,"files":files,"source_review":spec.get("sources",[]),"editorial_review":spec["editorial_review"]},ensure_ascii=False,indent=2),encoding="utf-8")
        staged.rename(out)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",required=True); p.add_argument("--spec",required=True); p.add_argument("--files",nargs=4,required=True); p.add_argument("--output",required=True)
    a=p.parse_args()
    print("Candidate only:",prepare(a.repo,json.loads(Path(a.spec).read_text(encoding="utf-8")),a.files,a.output))

if __name__=="__main__":
    main()
