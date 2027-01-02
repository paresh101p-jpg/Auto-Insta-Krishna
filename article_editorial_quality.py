"""Offline FUTURE-article editorial invariants; not a claim of human/scriptural verification.
Only new candidate content is checked. Existing pages are inventory/evidence, never rewritten.
"""
from collections import Counter
from datetime import datetime
from difflib import SequenceMatcher
from html.parser import HTMLParser
import hashlib, html, json, math, re, unicodedata

CHECKS = {"source_accuracy", "natural_hindi", "distinct_intent", "practical_value", "no_harmful_claims", "image_relevance"}
def require(ok, message):
    if not ok:
        raise ValueError(message)

def normal(text):
    return " ".join("".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in unicodedata.normalize("NFKC",html.unescape(text)).casefold()).split())

class Text(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True); self.parts=[]; self.blocks=[]; self.active=None; self.block=[]; self.links=[]; self.feed(source); self.close()
    def handle_starttag(self, tag, attrs):
        if tag in ("p","h2","h3","li","blockquote") and self.active is None:
            self.active=tag; self.block=[]
        if tag=="a": self.links.append(dict(attrs).get("href",""))
    def handle_data(self,data):
        self.parts.append(data)
        if self.active: self.block.append(data)
    def handle_endtag(self,tag):
        if tag==self.active:
            self.blocks.append((tag," ".join(self.block))); self.active=None; self.block=[]

# High-confidence harmful assertions, not a catch-all ban on devotional vocabulary.
# The separate source reviewer checks context, medical and religious claims.
RISK = (
 re.compile(r"(?:कैंसर|मधुमेह|डायबिटीज|गंभीर बीमारी|असाध्य रोग|अस्थमा)[^।!?]{0,100}(?:गारंटी|निश्चित रूप से|जड़ से|हमेशा के लिए)[^।!?]{0,70}(?:ठीक|दूर|समाप्त|मुक्त|इलाज)",re.I),
 re.compile(r"(?:धुआँ|धुआं|अग्नि|आग)[^।!?]{0,90}(?:कीटाणु|वायरस|जीवाणु)[^।!?]{0,50}(?:नष्ट|मार|समाप्त)",re.I),
 re.compile(r"(?:कोई भी|किसी भी)[^।!?]{0,40}(?:संकट|रोग|बीमारी)[^।!?]{0,65}(?:नुकसान नहीं पहुंचा|नुकसान नहीं पहुँचा|कभी नहीं होगा|निश्चित रूप से दूर)",re.I),
 re.compile(r"(?:100\s*%|१००\s*%|गारंटी)[^।!?]{0,50}(?:आरोग्य|इलाज|रोगमुक्त|बीमारी|चमत्कार)",re.I),
)
def check_risky_assertions(text):
    for pattern in RISK:
        require(not pattern.search(text), "Unsupported high-risk promise or health claim; review the actual source/context")

STOP=set("shri sri bhagwan lord krishna bhagavad bhagwat gita geeta ke ka ki me mein ne ko se aur hai hain hota nahi kyu kyun kaise niyam upadesh spiritual guide secret secrets 5 7 10 shiv mantra arth shaktishali gupt sandesh jane janiye श्री भगवान के का की में और है हैं से ने को जानें जानिए क्यों कैसे दिव्य शक्तिशाली गुप्त संदेश रहस्य".split())
ALIASES={"acche":"ache","achhe":"ache","acchhe":"ache","logon":"logo","sath":"saath","kyun":"kyu","mein":"me","geeta":"gita","bhagwat":"bhagavad","महाशिवरात्रि":"mahashivratri","रुद्राभिषेक":"rudrabhishek","पूजा":"puja","विधि":"vidhi"}
def tokens(t):
    return {ALIASES.get(x,x) for x in normal(t).split() if ALIASES.get(x,x) not in STOP and not x.isdigit()}
def same_intent(a,b):
    aa,bb=tokens(a),tokens(b);common=aa&bb
    # Strong three-term intent overlap, not superficial same religious theme.
    return bool(min(len(aa),len(bb))>=3 and len(common)>=3 and len(common)/min(len(aa),len(bb))>=.80 and len(common)/len(aa|bb)>=.45)

def check_content(source, section_html=None):
    p=Text(source); combined=" ".join(p.parts)
    check_risky_assertions(combined)
    paragraphs=[normal(x) for t,x in p.blocks if t=="p" and len(normal(x))>=90 and len(normal(x).split())>=12]
    require(not any(n>1 for n in Counter(paragraphs).values()),"Repeated substantial paragraph; provide genuinely different useful material")
    headings=[normal(x) for t,x in p.blocks if t in ("h2","h3") and len(normal(x).split())>=3]
    require(not any(n>1 for n in Counter(headings).values()),"Repeated headings")
    if section_html is not None:
        values=[normal(" ".join(Text(s).parts)) for s in section_html]
        for i,a in enumerate(values):
            for b in values[:i]:
                require(a!=b and not (min(len(a),len(b))>=100 and SequenceMatcher(None,a,b,autojunk=False).ratio()>=.94),"Repeated or near-identical article sections")
    return p

def review_record(record, methods):
    require(isinstance(record,dict) and record.get("verdict")=="pass","Separate editorial review did not pass")
    require(record.get("method") in methods,"Separate review method required")
    require(isinstance(record.get("checks"),list) and set(record["checks"])==CHECKS and len(record["checks"])==len(CHECKS),"Editorial review checklist incomplete")
    require(isinstance(record.get("notes"),str) and len(record["notes"].strip())>=24,"Article-specific editorial review notes required")
    # This is evidence supplied by reviewer; no software can certify truth or a human author.
    return record

def visible_sources(source, records):
    p=Text(source)
    visible=normal(" ".join(p.parts))
    require(records and all(isinstance(x,dict) and isinstance(x.get("reference"),str) and x["reference"].strip() and normal(x["reference"]) in visible and isinstance(x.get("claim"),str) and x["claim"].strip() and x.get("url") in p.links for x in records),"All reviewed claim/reference URLs must be visibly cited in the article")
    return p

def read_minutes(source):
    return max(1,math.ceil(len(normal(" ".join(Text(source).parts)).split())/180))

class Page(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=True);self.meta={};self.canon=[];self.h1=[];self.title=[];self.schemas=[];self.img=[];self.active=None;self.parts=[];self.text=[];self.feed(source);self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta":
            k=a.get("property") or a.get("name")
            if k:self.meta.setdefault(k,[]).append(a.get("content",""))
        if tag=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href"))
        if tag=="img":self.img.append(a)
        if tag in ("h1","title") or (tag=="script" and a.get("type")=="application/ld+json"):
            require(self.active is None,"Nested page metadata");self.active=tag;self.parts=[]
    def handle_data(self,data):
        if self.active:self.parts.append(data)
        elif data.strip():self.text.append(data)
    def handle_endtag(self,tag):
        if tag==self.active:
            value="".join(self.parts).strip()
            if tag=="h1":self.h1.append(value)
            elif tag=="title":self.title.append(value)
            else:self.schemas.append(json.loads(value))
            self.active=None;self.parts=[]

def verify_page_metadata(page,title,description,canonical,image,published=None,image_paths=None):
    p=Page(page)
    require(p.canon==[canonical] and p.h1==[title],"Expected exactly one topical H1 and canonical")
    require(p.title in ([title+" | KrishnaVibez"],[title+" — Krishna Vibez"]),"Stale or unrelated document title")
    for k,v in {"description":description,"og:url":canonical,"og:title":title,"og:description":description,
                "og:image":image,"twitter:title":title,"twitter:description":description,"twitter:image":image}.items():
        require(p.meta.get(k)==[v],"Stale or conflicting "+k)
    graph=[x for obj in p.schemas for x in (obj.get("@graph",[obj]) if isinstance(obj,dict) else [])]
    articles=[x for x in graph if x.get("@type") in ("Article","BlogPosting","NewsArticle")]
    require(len(articles)==1,"Exactly one Article JSON-LD required")
    a=articles[0]
    require(all(a.get(k)==v for k,v in {"headline":title,"description":description,"mainEntityOfPage":canonical,"image":image}.items()),"Stale Article JSON-LD headline/description/canonical/image")
    try:pub=datetime.fromisoformat(a["datePublished"]);modified=datetime.fromisoformat(a["dateModified"])
    except (ValueError,KeyError,TypeError) as e:raise ValueError("Invalid Article JSON-LD date") from e
    require(pub.tzinfo is not None and modified.tzinfo is not None and modified>=pub,"Invalid or non-timezone publication date")
    if published is not None: require(pub==published and modified==published,"Stale Article JSON-LD publication date")
    require(any(pub.strftime(f) in " ".join(p.text) for f in ("%d-%m-%Y","%d/%m/%Y")),"Displayed publication date differs from JSON-LD")
    crumbs=[x for x in graph if x.get("@type")=="BreadcrumbList"]
    require(len(crumbs)==1 and crumbs[0].get("itemListElement") and crumbs[0]["itemListElement"][-1].get("name")==title and crumbs[0]["itemListElement"][-1].get("item")==canonical,"Stale breadcrumb metadata")
    if image_paths is not None:
        for i,path in enumerate(image_paths):
            matching=[x for x in p.img if x.get("src")==path]
            require(len(matching)==1 and matching[0].get("alt","").strip() and matching[0].get("width")=="1200" and matching[0].get("height")=="675","Invalid/missing article image alt or dimensions")
            require(matching[0].get("loading")==("eager" if i==0 else "lazy"),"Unexpected article image load policy")
    return p

# Reviewed, already-published owner-project devotional illustrations. These are
# not new image requests. Each allowed source has a specifically chosen relevant
# local illustration; missing/mismatching evidence rejects only that daily run.
DAILY_HEROES={
 "gita-2.47":("man-bar-bar-bhatke-to-gita-ka-ek-shlok-1.jpg","c7d665da5fd4f26331f046dde77d4c047943d754","कुरुक्षेत्र में रथ पर श्रीकृष्ण और अर्जुन"),
 "gita-2.48":("man-bar-bar-bhatke-to-gita-ka-ek-shlok-3.jpg","bc804af8e5e8d86de6466894d5e515666a1cd420","शांत सरोवर में कमल और श्रीकृष्ण की बाँसुरी"),
 "gita-6.5":("jeevan-me-bar-bar-asafalta-shri-krishna-3-baatein-2.jpg","f1c2734874ceb0ac54cbda3328cf5eec79a486a5","पर्वतों में सूर्योदय और सरोवर पर खिलता कमल, नए प्रयास का प्रतीक"),
 "gita-6.26":("man-bar-bar-bhatke-to-gita-ka-ek-shlok-2.jpg","1486714f859e73bfd0c42d93d8fd37fa66fb7243","गीता और दीपक के पास शांत ध्यान में बैठा व्यक्ति"),
}
def verified_daily_hero(source_id,public_dir):
    from pathlib import Path
    from PIL import Image
    require(source_id in DAILY_HEROES,"No reviewed topical local hero for this source; skip this daily run")
    name,expected,alt=DAILY_HEROES[source_id]
    p=Path(public_dir)/"images"/"articles"/name
    require(p.is_file() and not p.is_symlink(),"Reviewed daily hero missing")
    raw=p.read_bytes()
    require(hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==expected,"Reviewed daily hero bytes changed")
    with Image.open(p) as im: im.verify()
    with Image.open(p) as im:
        im.load(); require(im.format=="JPEG" and im.size==(1200,675),"Reviewed daily hero dimensions or decode invalid")
    return {"url":"https://krishnavibez.in/images/articles/"+name,"alt":alt,"bytes":len(raw)}
