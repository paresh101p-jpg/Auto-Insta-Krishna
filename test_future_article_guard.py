"""Local synthetic regression; no live website or model/provider traffic."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json, unittest, sys, types, os
from article_editorial_quality import CHECKS
from future_article_guard import *

def topic(**updates):
 d={'slug':'calm-reflection-daily-habits','title':'दैनिक चिंतन में धैर्य और संतुलन का अभ्यास','category':'जीवन प्रबंधन','meta_desc':'अपने दैनिक जीवन में संतुलित निर्णय लेने के लिए सरल चिंतन और अभ्यास समझें।','keywords':'धैर्य, संतुलन, चिंतन','hook':'छोटे प्रयास जीवन में स्थिरता लाते हैं।','theme_outline':'दैनिक जीवन में धैर्य का अभ्यास और संतुलित चिंतन','source_id':'gita-2.48'};d.update(updates);return d

def body():
 # Synthetic fixture only, deliberately different everyday contexts rather
 # than repeating one paragraph to satisfy the length threshold.
 scenarios=[
 "सुबह जागने के बाद कई काम एक साथ याद आते हैं। इस समय अपने सामने कागज रखकर जरूरी काम लिख लें और पहला काम चुनें।",
 "परिवार के साथ बातचीत में कभी अलग राय सामने आ जाती है। अपना उत्तर सोचने से पहले सामने वाले की पूरी बात सुनना उपयोगी रहता है।",
 "कार्यालय में काम की समय सीमा पास हो तो एक कठिन काम को छोटे चरणों में बाँटना मददगार है। हर चरण का क्रम स्पष्ट करके शुरुआत करना सरल होता है।",
 "किसी जरूरी निर्णय के पहले थोड़ी देर रुककर उसके पक्ष और विपक्ष लिखे जा सकते हैं। निर्णय के संभावित परिणाम समझें लेकिन हर परिणाम अपने नियंत्रण में नहीं है।",
 "यात्रा के दौरान अचानक योजना बदल जाए तो उपलब्ध रास्ते और सहायता पर विचार करें। दूसरों की परिस्थिति समझने से व्यवहार में सहजता बनी रह सकती है।",
 "शाम को परिवार के सदस्यों के लिए समय निकालें। दिन भर का तनाव बातचीत पर हावी हो तो अपने मन की बात विनम्रता से सामने रखना अच्छा विकल्प है।",
 "किसी मित्र से मतभेद हो तो अपनी अपेक्षा स्पष्ट करें और उसके विचार को समझें। हर मतभेद का उसी क्षण समाधान निकालना जरूरी नहीं होता।",
 "किसी काम का परिणाम मन के अनुरूप न आए तो उससे मिली जानकारी पर विचार करें। अगली बार तैयारी में क्या बदला जा सकता है यह लिख लें।",
 "रात्रि में दिन का अनुभव लिखते समय एक अच्छा निर्णय और एक सुधार योग्य बात चुनें। अगले दिन के लिए ऐसी छोटी योजना रखें जो वास्तव में पूरी हो सके।"]
 tail="इस उदाहरण में लक्ष्य केवल अपने प्रयास और व्यवहार को समझना है। स्थिति बदलने पर योजना बदलना भी संभव है। कोई एक अभ्यास सभी लोगों पर समान रूप से लागू नहीं होता। आवश्यकता के अनुसार अपने विश्वस्त व्यक्ति से सलाह लें और अपने लिए उचित सीमाएँ निर्धारित करें। अपने अनुभव पर ध्यान दें और छोटी उपलब्धियों को महत्व दें।"
 paragraphs=[f'<p>{x} {tail} यह उदाहरण क्रम {i+1} के लिए एक अलग परिस्थिति दिखाता है।</p>' for i,x in enumerate(scenarios)]
 return '<section class="article-content">'+''.join('<h2>व्यावहारिक विचार '+str(i+1)+'</h2>'+''.join(paragraphs[3*i:3*i+3]) for i in range(3))+'</section>'

def page(slug):return f'<html><head><link rel="canonical" href="{ORIGIN}/articles/{slug}"></head><body>fixture<script src="/js/mobile-nav.js?v=20261021" defer></script><script src="/js/adblock-notice.js" defer></script></body></html>'

class TestFutureGuard(unittest.TestCase):
 def test_slug_title_duplicates(self):
  x=topic();self.assertEqual(validate_topic(x,[]),x)
  for existing in [[(x['slug'],[])],[('other-slug',[x['title']])],[('ache-logo-ke-sath-bura-kyu-hota-hai-bhagavad-gita-karma-niyam',[])]]:
   if existing[0][0].startswith('ache-'):y=topic(slug='acche-logo-ke-sath-bura-kyun-hota-hai-bhagavad-gita-upadesh')
   else:y=x
   with self.assertRaises(ValueError):validate_topic(y,existing)
  for slug in ('../escape','bad.html','UPPER','bad--separator'):
   with self.assertRaises(ValueError):validate_topic(topic(slug=slug),[])
 def test_unknown_unverified_claim(self):
  for x in [topic(source_id='made-up'),topic(title='आज की एकादशी का सही मुहूर्त'),topic(title='10 जनवरी का विशेष ज्ञान'),topic(title='अनुचित <script> टेक्स्ट'),topic(hook='श्लोक 2.47')]:
   with self.assertRaises(ValueError):validate_topic(x,[])
 def test_reviewed_current_region_calendar_only(self):
  # Entirely synthetic evidence; not a claim about any real date or source.
  key='calendar-synthetic-fixture';url='https://example.invalid/synthetic-reviewed-calendar';today='2030-01-02'
  rec={'date':today,'region':EDITORIAL_REGION,'source_url':url,'verified_on':'2030-01-01','topic_terms':['एकादशी','ekadashi'],'claim':'सिंथेटिक सत्यापन उदाहरण'}
  reg={key:rec};available=eligible_calendar(reg,{url},today);self.assertEqual(available,reg)
  for mod in [{'date':'2030-01-03'},{'region':'different-region'},{'verified_on':'2029-10-02'},{'source_url':'https://invented.invalid'},{'claim':'2031 का असत्य उदाहरण'}]:
   self.assertEqual(eligible_calendar({key:{**rec,**mod}},{url},today),{})
  self.assertEqual(eligible_calendar(reg,set(),today),{})
  fest=topic(slug='ekadashi-practical-reflection',title='एकादशी के अवसर पर शांत और संतुलित चिंतन',category='महापर्व विशेषांक',source_id=key)
  validate_topic(fest,[],available)
  with self.assertRaises(ValueError):validate_topic(fest,[],{})
  with self.assertRaises(ValueError):validate_topic({**fest,'title':'एकादशी 2030 की गलत तिथि'},[],available)
  with self.assertRaises(ValueError):validate_topic({**fest,'title':'एकादशी और होली का मिलाजुला त्योहार'},[],available)
  model=body()+'<p>एकादशी पर चिंतन।</p>';validate_fragment(model,evidence=rec)
  with self.assertRaises(ValueError):validate_fragment(model+'<p>2030 को गलत दिन</p>',evidence=rec)
  final=model+calendar_reference(rec);validate_fragment(final,final=True,evidence=rec)
  with self.assertRaises(ValueError):validate_fragment(model,final=True,evidence=rec)
 def test_existing_high_traffic_logo_only(self):
  root=Path(__file__).resolve().parent
  article=root/'website/public/articles/kharmas-me-na-kare-ye-5-kaam-shri-krishna-niyam.html'
  text=article.read_text(encoding='utf-8'); self.assertIn('src="/assets/logo.png"',text);self.assertNotIn('src="assets/logo.png"',text)
  self.assertEqual(Proof(text).canon,[ORIGIN+'/articles/kharmas-me-na-kare-ye-5-kaam-shri-krishna-niyam'])
  self.assertIn('खरमास में भूलकर भी न करें ये 5 काम, वरना रुक जाती है तरक्की',text)
 def test_model_html_fail_closed(self):
  g=body();self.assertEqual(validate_fragment(g),g)
  for bad in ['<script>alert(1)</script>','<img src=x onerror=alert(1)>','<p onclick="alert(1)">x</p>','<a href="javascript:alert(1)">x</a>','<svg><a href="javascript:x">z</a></svg>','<div id="mobile-nav">x</div>','<div style="color:red">x</div>','<!-- hidden -->','<blockquote>unverified quotation</blockquote>','<p>आज की एकादशी</p>','<p>http://fabricated.example</p>','<div>']:
   with self.subTest(bad=bad),self.assertRaises(ValueError):validate_fragment(g+bad)
  self.assertEqual(validate_fragment(g+reviewed_reference('gita-2.48'),final=True),g+reviewed_reference('gita-2.48'))
  with self.assertRaises(ValueError):validate_fragment(g+'<a href="https://fake.example">fake</a>',final=True)
  with self.assertRaises(ValueError):validate_fragment('<p>Too short</p>')
 def test_banner_contract(self):
  good=page(topic()['slug'])+'<iframe data-kv-ad-src="/ads/ad-728x90.html"></iframe>'
  verify_banner_contract(good)
  for bad in [good.replace('/js/mobile-nav.js','/other/mobile-nav.js'),good.replace('data-kv-ad-src','src'),good+'<iframe data-kv-ad-src="/ads/ad-728x90.html"></iframe>',good+'<script src="/js/mobile-nav.js"></script>',good.replace('/js/adblock-notice.js','/js/unknown.js')]:
   with self.assertRaises(ValueError):verify_banner_contract(bad)
 def test_exact_live_proof_and_feeds(self):
  slug=topic()['slug'];s,proof=stamp_page(page(slug),slug);verify_page(s,slug,proof)
  for wrong in [s.replace(proof,'a'*64),s.replace('/articles/'+slug,'/wrong')]:
   with self.assertRaises(ValueError):verify_page(wrong,slug,proof)
  old={'index.html':'<a href="/old">old</a>','articles.html':'<a href="/old">old</a>','articles-sitemap.xml':'<urlset><url><loc>https://krishnavibez.in/old</loc></url></urlset>','rss.xml':'<rss><channel><item><link>https://krishnavibez.in/old</link></item></channel></rss>'};new=dict(old);u=ORIGIN+'/articles/'+slug
  for n in ['index.html','articles.html']:new[n]+='<a href="/articles/'+slug+'">new</a>'
  new['articles-sitemap.xml']=old['articles-sitemap.xml'].replace('</urlset>',f'<url><loc>{u}</loc></url></urlset>');new['rss.xml']=old['rss.xml'].replace('</channel>',f'<item><link>{u}</link></item></channel>')
  validate_feeds(slug,old,new)
  for n in new:
   invalid=dict(new);invalid[n]=old[n]
   with self.assertRaises(ValueError):validate_feeds(slug,old,invalid)
 def test_no_overwrite_and_atomic_rollback(self):
  with TemporaryDirectory() as d:
   a=Path(d)/'article.html';b=Path(d)/'index.html';c=Path(d)/'rss.xml';b.write_bytes(b'old-b');c.write_bytes(b'old-c')
   a.write_bytes(b'old-article')
   with self.assertRaises(ValueError):publish_files({a:b'new'},{b:(b'old-b',b'new-b')})
   self.assertEqual(a.read_bytes(),b'old-article');self.assertEqual(b.read_bytes(),b'old-b');a.unlink()
   with self.assertRaises(ValueError):publish_files({a:b'new'},{b:(b'wrong',b'new-b')})
   self.assertFalse(a.exists());self.assertEqual(b.read_bytes(),b'old-b')
   real=os.replace
   def fail_second(src,dst):
    if Path(dst)==c:raise OSError('synthetic failure')
    return real(src,dst)
   with patch('future_article_guard.os.replace',side_effect=fail_second),self.assertRaises(OSError):publish_files({a:b'new'},{b:(b'old-b',b'new-b'),c:(b'old-c',b'new-c')})
   self.assertFalse(a.exists());self.assertEqual(b.read_bytes(),b'old-b');self.assertEqual(c.read_bytes(),b'old-c')
   publish_files({a:b'new'},{b:(b'old-b',b'new-b')});self.assertEqual(a.read_bytes(),b'new');self.assertEqual(b.read_bytes(),b'new-b')
 def test_synthetic_generator_full_stage(self):
  # Import explicitly with fake provider, fail if any real HTTP or Gemini use.
  fake=types.ModuleType('google');fake.genai=types.SimpleNamespace(Client=lambda **kw: (_ for _ in ()).throw(AssertionError('No provider calls')))
  fake_requests=types.ModuleType('requests');fake_requests.get=fake_requests.post=lambda *a,**kw: (_ for _ in ()).throw(AssertionError('No real network'))
  with patch.dict(sys.modules,{'google':fake,'requests':fake_requests}):
   import daily_trending_article_engine as eng
  with TemporaryDirectory() as d:
   root=Path(d);articles=root/'articles';articles.mkdir();index=root/'index.html';listing=root/'articles.html';sitemap=root/'articles-sitemap.xml';rss=root/'rss.xml';pending=root/'pending_fb_post.json'
   for p in [index,listing]:p.write_text('<main class="articles-grid"><a href="/old">Old</a></main>')
   sitemap.write_text('<urlset><url><loc>https://krishnavibez.in/old</loc></url></urlset>');rss.write_text('<rss xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:media="http://search.yahoo.com/mrss/"><channel><item><link>https://krishnavibez.in/old</link></item></channel></rss>')
   attrs=dict(REPO_ROOT=str(root),ARTICLES_DIR=str(articles),HOMEPAGE_FILE=str(index),ARTICLES_INDEX_FILE=str(listing),SITEMAP_FILE=str(sitemap),RSS_FILE=str(rss))
   with patch.multiple(eng,**attrs),patch.object(eng,'call_gemini',side_effect=[json.dumps(topic(),ensure_ascii=False),body(),json.dumps({'verdict':'pass','checks':sorted(CHECKS),'notes':'Synthetic independent review: distinct examples and no false scriptural or medical claims.'})]),patch.object(eng.requests,'post',side_effect=AssertionError('No real request')),patch.object(eng.requests,'get',side_effect=AssertionError('No real request')):
    self.assertTrue(eng.run_pipeline())
    self.assertTrue((articles/(topic()['slug']+'.html')).exists());data=json.loads(pending.read_text());self.assertIn('publish_proof',data);self.assertEqual(data['editorial_review']['verdict'],'pass');self.assertTrue(data['hero_img'].startswith(ORIGIN+'/images/articles/'));self.assertIn('article-part-1',(articles/(topic()['slug']+'.html')).read_text())
    with self.assertRaises(RuntimeError):eng.run_pipeline()
   # New run without a valid independent review or topical hero must not write a candidate.
   pending.unlink();(articles/(topic()['slug']+'.html')).unlink()
   for p in [index,listing]:p.write_text('<main class="articles-grid"><a href="/old">Old</a></main>')
   # Verify notifier below needs the successful output restored from a clean rerun.
   with patch.multiple(eng,**attrs),patch.object(eng,'call_gemini',side_effect=[json.dumps(topic(),ensure_ascii=False),body(),json.dumps({'verdict':'revise','checks':sorted(CHECKS),'notes':'Synthetic rejection of unsupported factual claim.'})]),self.assertRaises(ValueError):
    eng.run_pipeline()
   self.assertFalse(pending.exists());self.assertFalse((articles/(topic()['slug']+'.html')).exists())
   # Reuse the verified fixture by preparing from exact fresh test feeds.
   sitemap.write_text('<urlset><url><loc>https://krishnavibez.in/old</loc></url></urlset>');rss.write_text('<rss xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:media="http://search.yahoo.com/mrss/"><channel><item><link>https://krishnavibez.in/old</link></item></channel></rss>')
   with patch.multiple(eng,**attrs),patch.object(eng,'call_gemini',side_effect=[json.dumps(topic(),ensure_ascii=False),body(),json.dumps({'verdict':'pass','checks':sorted(CHECKS),'notes':'Synthetic independent review passes the isolated fixture.'})]): self.assertTrue(eng.run_pipeline())
   # Verify notifier refuses wrong live proof before IndexNow/Facebook.
   bad=types.SimpleNamespace(status_code=200,url=ORIGIN+'/articles/'+topic()['slug'],text=page(topic()['slug']))
   with patch.multiple(eng,**attrs),patch.object(eng.requests,'get',return_value=bad),patch.object(eng.requests,'post',side_effect=AssertionError('No wrong-proof ping')):
    with self.assertRaises(ValueError):eng.verify_and_notify_pending()
    good=types.SimpleNamespace(status_code=200,url=ORIGIN+'/articles/'+topic()['slug'],text=(articles/(topic()['slug']+'.html')).read_text())
    calls=[]
    def fake_post(url,**kw):calls.append(url);return types.SimpleNamespace(status_code=200)
    with patch.multiple(eng,**attrs),patch.object(eng.requests,'get',return_value=good),patch.object(eng.requests,'post',side_effect=fake_post):
      eng.verify_and_notify_pending()
      self.assertEqual(calls,['https://api.indexnow.org/indexnow','https://pubsubhubbub.appspot.com/publish'])

if __name__=='__main__':unittest.main()
