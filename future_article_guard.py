"""Offline, fail-closed checks for FUTURE automatic KrishnaVibez articles only.
No provider calls or writes at import. Existing articles are read for duplicate checks.
"""
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
import hashlib, html, os, re, tempfile, unicodedata, xml.etree.ElementTree as ET
from datetime import date, datetime, timezone, timedelta
from article_editorial_quality import check_content, check_risky_assertions, same_intent

ORIGIN='https://krishnavibez.in'
# Primary reference pages checked by review on 2027-01-02. Link only, no copied
# translations or invented quotations; any added reference needs source review.
REFERENCES={
 'gita-2.47':('https://heritage.iitk.ac.in/SBG/2.47','care about action rather than control of results'),
 'gita-2.48':('https://heritage.iitk.ac.in/SBG/2.48','equanimity in action'),
 'gita-6.5':('https://heritage.iitk.ac.in/SBG/6.5','self-discipline and self-support'),
 'gita-6.26':('https://heritage.iitk.ac.in/SBG/6.26','gently returning attention to its focus'),
}
REQUIRED={'slug','title','category','meta_desc','keywords','hook','theme_outline','source_id'}
CATEGORIES={'गीता ज्ञान','जीवन प्रबंधन','कर्म योग','भक्ति एवं ध्यान'}
# Editors may add exact reviewed evidence through a separate reviewed PR. No
# unverified calendar source is assumed today; tests inject synthetic records.
EDITORIAL_REGION='India/IST'
VERIFIED_CALENDAR={}
APPROVED_CALENDAR_URLS=set()

def eligible_calendar(registry=None,approved_urls=None,today=None,region=EDITORIAL_REGION):
 registry=VERIFIED_CALENDAR if registry is None else registry
 approved_urls=APPROVED_CALENDAR_URLS if approved_urls is None else approved_urls
 today=today or datetime.now(timezone(timedelta(hours=5,minutes=30))).date()
 if isinstance(today,str):today=date.fromisoformat(today)
 result={}
 for key,item in registry.items():
  if not key.startswith('calendar-') or not isinstance(item,dict):continue
  if set(item)!= {'date','region','source_url','verified_on','topic_terms','claim'}:continue
  try:
   v=date.fromisoformat(item['verified_on']); d=date.fromisoformat(item['date']);u=urlsplit(item['source_url'])
  except (ValueError,TypeError):continue
  if d!=today or item['region']!=region or not 0<=(today-v).days<=30 or item['source_url'] not in approved_urls or u.scheme!='https' or not u.netloc or u.username or u.password:continue
  terms=item['topic_terms'];claim=item['claim']
  if not isinstance(terms,list) or not terms or any(not isinstance(t,str) or not t.strip() for t in terms):continue
  if not isinstance(claim,str) or not claim.strip() or len(claim)>500 or any(ch in claim for ch in '<>') or DATE.search(claim):continue
  result[key]=item
 return result

def unsupported_calendar(text,evidence=None):
 terms={t.casefold() for t in evidence['topic_terms']} if evidence else set()
 return any(m.group(0).casefold() not in terms for m in CALENDAR.finditer(text))
SLUG=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
# No verified 2027 regional calendar dataset in repository: calendar/festival date
# assertions require separate reviewed source record. Use evergreen topics instead.
CALENDAR=re.compile(r'(?:तिथि|पंचांग|मुहूर्त|पञ्चाङ्ग|एकादशी|एकादशि|पूर्णिमा|अमावस्या|प्रदोष|महाशिवरात्रि|शिवरात्रि|जन्माष्टमी|दीपावली|दिवाली|होली|नवरात्रि|खरमास|संक्रांति|ekadashi|panchang|muhurat|tithi|festival|holi|diwali|shivratri|janmashtami|navratri|purnima|amavasya|pradosh|kharmas|sankranti)',re.I)
DATE=re.compile(r'(?<!\d)(?:20[0-9]{2}|२०[०-९]{2}|[0-9०-९]{1,2}[/\-][0-9०-९]{1,2}[/\-][0-9०-९]{2,4}|[0-9०-९]{1,2}\s*(?:जनवरी|फ़रवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|सितम्बर|अक्टूबर|नवंबर|नवम्बर|दिसंबर|दिसम्बर))(?!\d)',re.I)
REF_CLAIM=re.compile(r'(?:\b(?:chapter|verse|shloka|shlok)\s*[0-9०-९]|(?:श्लोक|अध्याय)\s*[0-9०-९]+\s*[:.]\s*[0-9०-९]+|[0-9०-९]+\.[0-9०-९]+|https?://|(?:श्रीकृष्ण|भगवान श्री कृष्ण|श्री कृष्ण)\s+ने\s+(?:कहा|बताया|वचन दिया)\s*[:：])',re.I)
STOP=set('bhagavad bhagwat gita geeta krishna shri bhagwan ke ka ki me mein ne ko se aur hai hain hota nahi kyu kyun kaise niyam upadesh spiritual guide secret secrets karma yoga'.split())
ALIAS={'acche':'ache','achhe':'ache','acchhe':'ache','logon':'logo','sath':'saath','kyun':'kyu','mein':'me','geeta':'gita','bhagwat':'bhagavad'}

def norm(s):
 s=unicodedata.normalize('NFKC',s).casefold()
 return ' '.join(''.join(c if unicodedata.category(c)[0] in 'LMN' else ' ' for c in s).split())
def words(s): return set(norm(s).split())
def slug_tokens(s):return {ALIAS.get(x,x) for x in norm(s).split() if ALIAS.get(x,x) not in STOP}
def near(a,b,min_shared=3):
 return bool(a and b and len(a&b)>=min_shared and len(a&b)/len(a|b)>=0.72)
class ExistingTitle(HTMLParser):
 def __init__(self,s):super().__init__();self.tags=[];self.capture=None;self.parts=[];self.feed(s)
 def handle_starttag(self,tag,attrs):
  if tag in ('title','h1') and self.capture is None:self.capture=tag;self.parts=[]
 def handle_data(self,s):
  if self.capture:self.parts.append(s)
 def handle_endtag(self,tag):
  if self.capture==tag:self.tags.append(''.join(self.parts));self.capture=None

def inventory(articles_dir):
 result=[]
 for p in sorted(Path(articles_dir).glob('*.html')):
  # Read old content for collision checks only. A parse/read error stops safely.
  if p.is_symlink(): raise ValueError('Article path symlink requires review')
  reader=ExistingTitle(p.read_text(encoding='utf-8'));result.append((p.stem,reader.tags))
 return result

def validate_topic(topic,existing,calendar=None):
 calendar=eligible_calendar() if calendar is None else calendar
 if not isinstance(topic,dict) or set(topic)!=REQUIRED:raise ValueError('Topic schema or verified source missing')
 for key in REQUIRED:
  v=topic[key]
  if not isinstance(v,str) or not v.strip() or len(v)>1200 or any(ord(c)<32 for c in v) or any(c in v for c in '<>&"\''):
   raise ValueError('Invalid or unsafe topic metadata')
 slug=topic['slug'];title=topic['title']
 if len(slug)>120 or len(slug)<8 or not SLUG.fullmatch(slug):raise ValueError('Invalid normalized slug')
 evidence=calendar.get(topic['source_id'])
 if topic['category'] not in CATEGORIES | ({'महापर्व विशेषांक'} if evidence else set()) or topic['source_id'] not in REFERENCES and not evidence:raise ValueError('Unverified topic/source/category')
 if not 10<=len(title)<=140 or not 50<=len(topic['meta_desc'])<=200:raise ValueError('Title or summary length')
 fields=' '.join(topic[k] for k in REQUIRED if k!='source_id')
 check_risky_assertions(fields)
 if unsupported_calendar(fields,evidence) or DATE.search(fields) or REF_CLAIM.search(fields):raise ValueError('Calendar/date or scripture claim requires exact reviewed editorial evidence')
 a=slug_tokens(slug);t=norm(title)
 for old_slug,old_titles in existing:
  if slug.casefold()==old_slug.casefold() or norm(slug)==norm(old_slug) or near(a,slug_tokens(old_slug)) or same_intent(slug,old_slug):
   raise ValueError('Existing article slug or near-duplicate topic')
  for ot in old_titles:
   if t==norm(ot) or near(words(title),words(ot),4) or same_intent(title,ot):raise ValueError('Existing article title or near-duplicate topic')
 return topic

# Strictly model-authored semantic fragment. No model URLs/quotes/source IDs,
# inline presentation, scripts, objects, comments, entities that hide active tags.
TAGS={'section','div','h2','h3','p','strong','b','em','i','ul','ol','li','br','hr','span'}
CLASSES={'article-content','faq-item','article-callout'}
VOID={'br','hr'}
class SafeArticle(HTMLParser):
 def __init__(self,final=False,evidence=None):super().__init__(convert_charrefs=True);self.final=final;self.evidence=evidence;self.stack=[];self.ids=set();self.text=[];self.count=Counter()
 def handle_starttag(self,tag,attrs):
  tag=tag.lower();allowed=TAGS|({'a'} if self.final else set())
  if tag not in allowed or len(dict(attrs))!=len(attrs):raise ValueError('Unknown/unsafe HTML tag or duplicate attribute')
  a=dict(attrs);permitted={'class'}|({'id'} if self.final else set())|({'href','target','rel'} if self.final and tag=='a' else set())
  if set(a)-permitted:raise ValueError('Forbidden HTML attribute')
  if 'class' in a and (not a['class'] or not set(a['class'].split())<=CLASSES):raise ValueError('Unapproved class')
  if 'id' in a:
   if (a['id'] not in {'intro','context','psychology','practical','sutras','faq','conclusion'} and not re.fullmatch(r'article-part-[1-9][0-9]?',a['id'])) or a['id'] in self.ids:raise ValueError('Unsafe or duplicate ID')
   self.ids.add(a['id'])
  if tag=='a':
   u=urlsplit(a.get('href',''));q=parse_qs(u.query)
   if a.get('target') not in (None,'_blank') or (a.get('target')=='_blank' and 'noopener' not in a.get('rel','').split()):raise ValueError('Unsafe link target')
   valid = a.get('href') in ({v[0] for v in REFERENCES.values()}|({self.evidence['source_url']} if self.evidence else set())) or (u.scheme=='https' and u.netloc=='www.amazon.in' and u.path=='/s' and q.get('tag')==['krishnavibezweb-21'])
   if not valid:raise ValueError('Unknown article link')
  self.count[tag]+=1
  if tag not in VOID:self.stack.append(tag)
 def handle_startendtag(self,tag,attrs):
  if tag not in VOID:raise ValueError('Self-closing nonvoid tag')
  self.handle_starttag(tag,attrs)
 def handle_endtag(self,tag):
  if tag in VOID or not self.stack or self.stack.pop()!=tag:raise ValueError('Unbalanced article markup')
 def handle_data(self,data):self.text.append(data)
 def handle_comment(self,data):raise ValueError('Model HTML comments not allowed')
 def handle_decl(self,decl):raise ValueError('Model document declaration not allowed')
 def unknown_decl(self,data):raise ValueError('Model unknown declaration not allowed')
 def handle_pi(self,data):raise ValueError('Model processing instruction not allowed')

def validate_fragment(source,final=False,min_words=650,evidence=None):
 if not isinstance(source,str) or len(source)>150000 or '\x00' in source:raise ValueError('Invalid article size')
 p=SafeArticle(final,evidence);p.feed(source);p.close();text=' '.join(p.text)
 # A vetted date/source note is added by code only; remove exact controlled note
 # from claim checks, never remove arbitrary machine-generated assertions.
 if final and evidence:
  note=calendar_reference(evidence)
  if source.count(note)!=1 or not source.endswith(note):raise ValueError('Missing exact approved calendar note')
  check=SafeArticle(final,evidence);check.feed(source[:-len(note)]);check.close();text=' '.join(check.text)
 if p.stack:raise ValueError('Unclosed article tags')
 if unsupported_calendar(text,evidence) or DATE.search(text) or '॥' in text or (not final and REF_CLAIM.search(text)):raise ValueError('Unverified calendar or reference claim')
 if p.count['h2']<3 or p.count['p']<8 or len(text.split())<min_words:raise ValueError('Article structure or word count incomplete')
 check_content(source)
 return source

def calendar_reference(evidence):
 return f'<p><strong>सत्यापित तिथि संदर्भ:</strong> {html.escape(evidence["claim"])} — {html.escape(evidence["date"])} ({html.escape(evidence["region"])}). <a href="{html.escape(evidence["source_url"],quote=True)}" target="_blank" rel="noopener noreferrer">सत्यापित मूल स्रोत</a>।</p>'

def reviewed_reference(source_id):
 url,theme=REFERENCES[source_id]
 reference = source_id.removeprefix("gita-")
 return f'<p><strong>मूल संदर्भ:</strong> <a href="{html.escape(url,quote=True)}" target="_blank" rel="noopener noreferrer">श्रीमद्भगवद्गीता {reference} — IIT Kanpur Heritage</a>। यह लेख व्यावहारिक चिंतन है, शब्दशः अनुवाद नहीं।</p>'

class Proof(HTMLParser):
 def __init__(self,s):super().__init__();self.canon=[];self.proofs=[];self.links=[];self.feed(s)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='link' and a.get('rel')=='canonical':self.canon.append(a.get('href'))
  if tag=='meta' and a.get('name')=='kv-publish-proof':self.proofs.append(a.get('content'))
  if tag=='a' and 'href' in a:self.links.append(a['href'])


class BannerContract(HTMLParser):
 def __init__(self,page):
  super().__init__();self.scripts=[];self.units=Counter();self.eager=[];self.feed(page)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='script' and a.get('src'):
   u=urlsplit(a['src'])
   if u.path.rsplit('/',1)[-1] in ('mobile-nav.js','adblock-notice.js'):
    if u.scheme or u.netloc or u.path not in ('/js/mobile-nav.js','/js/adblock-notice.js'):
     raise ValueError('Banner scripts must be root-relative local files')
    self.scripts.append(u.path)
  if tag=='iframe':
   known={'/ads/ad-728x90.html','/ads/ad-320x50.html','/ads/ad-160x600.html'}
   for attr in ('src','data-kv-ad-src'):
    if a.get(attr) and urlsplit(a[attr]).path in known:
     u=urlsplit(a[attr])
     if attr=='src' or u.scheme or u.netloc or a.get('src'):self.eager.append(u.path)
     else:self.units[u.path]+=1

def verify_banner_contract(page):
 p=BannerContract(page)
 if p.scripts!=['/js/mobile-nav.js','/js/adblock-notice.js']:
  raise ValueError('Expected exactly one ordered mobile-nav and adblock-notice script')
 if p.eager or any(n>1 for n in p.units.values()):
  raise ValueError('Eager or duplicate fixed banner unit')

def stamp_page(page,slug):
 proof=hashlib.sha256((slug+'\0'+page).encode()).hexdigest()
 if re.search(r'kv-publish-proof',page,re.I) or page.count('<head>')!=1:raise ValueError('Missing unique page head')
 page=page.replace('<head>',f'<head>\n<meta name="kv-publish-proof" content="{proof}">',1)
 verify_page(page,slug,proof);return page,proof

def verify_page(page,slug,proof):
 if not SLUG.fullmatch(slug) or not re.fullmatch('[0-9a-f]{64}',proof):raise ValueError('Invalid article proof')
 p=Proof(page)
 if p.canon!=[f'{ORIGIN}/articles/{slug}'] or p.proofs!=[proof]:raise ValueError('Canonical or exact publish proof mismatch')
 verify_banner_contract(page)

def validate_feeds(slug,old,new):
 url=f'{ORIGIN}/articles/{slug}';rel=f'/articles/{slug}'
 for name in ('index.html','articles.html'):
  a=Proof(old[name]);b=Proof(new[name]);before=Counter(a.links);after=Counter(b.links)
  if rel in before or after[rel]<1 or before-after:raise ValueError('Listing missing new article or removed existing links')
 for name,tag in [('articles-sitemap.xml','loc'),('rss.xml','link')]:
  def parse(s):return Counter((e.text or '').strip() for e in ET.fromstring(s).findall('.//{*}'+tag))
  a=parse(old[name]);b=parse(new[name]);
  if a[url] or b[url]!=1 or a-b:raise ValueError('Sitemap/RSS missing new article or removed existing links')

# Staged bundle is fully prepared and checked before touching originals. Per-file
# atomic replace and best-effort exact rollback; GitHub job commits only on success.
def publish_files(new_files,replacements):
 temps={};changed=[];created=[]
 def temp_for(p,data):
  fd,name=tempfile.mkstemp(dir=p.parent,prefix='.kv-stage-');
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  return Path(name)
 try:
  for p,data in new_files.items():
   if p.exists():raise ValueError('Article/pending file already exists; no overwrite')
   temps[p]=temp_for(p,data)
  for p,(old,data) in replacements.items():
   if p.is_symlink() or p.read_bytes()!=old:raise ValueError('Source changed while staging; stop')
   temps[p]=temp_for(p,data)
  for p,data in new_files.items():
   os.link(temps[p],p) # exclusive, never replaces existing article
   created.append((p,data))
  for p,(old,data) in replacements.items():
   if p.read_bytes()!=old:raise ValueError('Concurrent source edit; stop')
   os.replace(temps[p],p);changed.append((p,old,data))
 except BaseException:
  for p,old,data in reversed(changed):
   if p.exists() and p.read_bytes()==data:
    restore=temp_for(p,old);os.replace(restore,p)
  for p,data in reversed(created):
   if p.exists() and p.read_bytes()==data:p.unlink()
  raise
 finally:
  for t in temps.values():
   if t.exists():t.unlink()
