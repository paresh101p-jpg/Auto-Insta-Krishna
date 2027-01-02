"""Offline editorial regression, including real stale legacy pages as read-only fixtures."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import copy,json,os,unittest
from article_editorial_quality import (CHECKS,check_content,same_intent,review_record,visible_sources,
                                       verify_page_metadata,verified_daily_hero,DAILY_HEROES)
HERE=Path(__file__).resolve().parent
IST=timezone(timedelta(hours=5,minutes=30))

def fixture_spec(slug="fixture-hindi-dhyan-guide",title="ध्यान और मन की शांति का अभ्यास",
                 description="मन की शांति के लिए उपयोगी अभ्यास और चिंतन के सरल उपाय।"):
    url="https://heritage.iitk.ac.in/SBG/2.47"
    return {"slug":slug,"title":title,"meta_description":description,
        "hero_alt":"दीपक और गीता के सामने शांत चिंतन करता व्यक्ति",
        "editor_verified_sources":True,
        "editorial_review":{"method":"separate_editor_pass","verdict":"pass","checks":sorted(CHECKS),
            "notes":"Synthetic review: the distinct practical examples are tied to the provided reference; no claim of literal scripture translation or health guarantee."},
        "sources":[{"url":url,"reference":"गीता 2.47","checked_date":datetime.now(IST).date().isoformat(),"claim":"कर्म और परिणाम के बीच अंतर पर व्यावहारिक चिंतन"}],
        "sections":[
          {"id":"morning","heading":"सुबह की छोटी तैयारी","html":'<p>जागने के बाद मोबाइल देखने से पहले अपने कामों की सूची बना लें। उस सूची से ऐसा एक काम चुनें जिस पर आप आज ध्यान दे सकते हैं। परिणाम की चिंता को लिखकर किनारे रखें और शुरुआत करें। <a href="'+url+'">गीता 2.47</a> का यह व्यावहारिक चिंतन है।</p>',"image_alt":"खुली डायरी और सुबह की धूप"},
          {"id":"work","heading":"काम के बीच एक विराम","html":"<p>काम करते हुए जब कोई बात बार बार बाधा बने, उसे पहचानना उपयोगी है। कुर्सी से उठकर थोड़ी देर शांत बैठें। लौटने पर काम का सबसे छोटा अगला चरण तय करें। सहकर्मी से आवश्यक सहायता लेना भी उचित है।</p>","image_alt":"कार्यस्थल की खिड़की पास शांत बैठा व्यक्ति"},
          {"id":"evening","heading":"शाम का सहज आत्मचिंतन","html":"<p>दिन के अंत में स्वयं को दोष देने के बजाय देखें कि किन निर्णयों से मदद मिली। अगले दिन के लिए एक छोटा सुधार चुनें। किसी कठिन परिस्थिति में अपने विश्वस्त मित्र या परिवार से बातचीत करें। नियमित चिंतन को अपने जीवन की गति के अनुसार रखें।</p>","image_alt":"संध्या में पुस्तक के पास जलता दीपक"}]}

class EditorialQualityTests(unittest.TestCase):
    def test_real_older_stale_schema_fixtures_read_only(self):
        base=Path(os.environ.get("KV_FIXTURE_ROOT",HERE))/"website/public"
        for slug in ("mahashivratri-puja-vidhi-rudrabhishek-5-shaktishali-mantra",
                     "mohini-ekadashi-vrat-katha-puja-vidhi-vishnu-kripa",
                     "holika-dahan-katha-puja-vidhi-adhyatmik-mahatva"):
            import re
            p=base/"articles"/(slug+".html")
            before=p.read_bytes()
            s=before.decode()
            title=re.search(r'<h1 class="article-title">(.*?)</h1>',s,re.S)[1]
            desc=re.search(r'<meta name="description" content="([^"]+)"',s)[1]
            image=re.search(r'<meta property="og:image" content="([^"]+)"',s)[1]
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                verify_page_metadata(s,title,desc,"https://krishnavibez.in/articles/"+slug,image)
            # Isolate the observed stale schema failure independently of old two-H1 chrome.
            s=re.sub(r'<h1>(.*?)</h1>',r'<p>\1</p>',s,count=1,flags=re.S)
            with self.subTest(slug=slug), self.assertRaisesRegex(ValueError,"Stale Article JSON-LD"):
                verify_page_metadata(s,title,desc,"https://krishnavibez.in/articles/"+slug,image)
            self.assertEqual(before,p.read_bytes())
    def test_actual_near_duplicate_intent(self):
        self.assertTrue(same_intent("mahashivratri-rudrabhishek-vidhi-bhagwan-shiv-5-gupt-sandesh","mahashivratri-puja-vidhi-rudrabhishek-5-shaktishali-mantra"))
        self.assertFalse(same_intent("mahashivratri-puja-vidhi-rudrabhishek","gita-anger-management"))
    def test_review_and_sources_not_blank_flags(self):
        spec=fixture_spec();review_record(spec["editorial_review"],{"human","separate_editor_pass"})
        text="".join(s["html"] for s in spec["sections"]);visible_sources(text,spec["sources"])
        for bad in (None,{"verdict":"pass"},dict(spec["editorial_review"],verdict="revise")):
            with self.assertRaises(ValueError):review_record(bad,{"human","separate_editor_pass"})
        with self.assertRaises(ValueError):visible_sources("<p>संदर्भ का सिर्फ दावा</p>",spec["sources"])
        with self.assertRaises(ValueError):visible_sources(text,[dict(spec["sources"][0],reference="पुराण 123")])
    def test_repeated_content_and_unfounded_guarantees(self):
        spec=fixture_spec();a=spec["sections"][1]["html"]
        with self.assertRaisesRegex(ValueError,"Repeated"):check_content(a+a)
        with self.assertRaisesRegex(ValueError,"Repeated"):check_content(a,[a,a])
        for phrase in ("कैंसर निश्चित रूप से जड़ से ठीक हो जाता है।","होलिका की अग्नि से सभी कीटाणु नष्ट होते हैं।","कोई भी संकट हमें नुकसान नहीं पहुंचा सकता।"):
            with self.assertRaisesRegex(ValueError,"high-risk"):check_content("<p>"+phrase+"</p>")
        check_content("<p>यह प्रार्थना हमें कठिन समय में धैर्य रखने की याद दिला सकती है।</p>")
    def test_daily_hero_is_local_verified_and_source_specific(self):
        base=Path(os.environ.get("KV_FIXTURE_ROOT",HERE))/"website/public"
        for k in DAILY_HEROES:
            with self.subTest(k=k):
                hero=verified_daily_hero(k,base);self.assertTrue(hero["url"].startswith("https://krishnavibez.in/images/articles/"));self.assertGreater(hero["bytes"],50000)
        with self.assertRaisesRegex(ValueError,"No reviewed topical local hero"):verified_daily_hero("unreviewed",base)
        with self.assertRaises(ValueError):verified_daily_hero("gita-2.47",base/"missing")
if __name__=="__main__":unittest.main()
