import hashlib, json, os, random, shutil, tempfile, unittest
from datetime import datetime
from pathlib import Path
from PIL import Image
import mobile_article_candidate as m

HERE=Path(__file__).resolve().parent

class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name)
        cls.repo=cls.root/"source"
        source=Path(os.environ.get("KV_FIXTURE_ROOT", HERE/"fixtures"))
        for path in ("website/add_article_card.py", "website/public/articles/"+m.TEMPLATE+".html", *("website/public/"+name for name in m.LISTS)):
            dest=cls.repo/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source/path,dest)
        (cls.repo/"website/public/images/articles").mkdir(parents=True)
        cls.images=[]
        for i in range(4):
            path=cls.root/f"source-{i}.jpg"
            rng=random.Random(i)
            im=Image.frombytes("RGB",(1280,720),rng.randbytes(1280*720*3))
            im.save(path,"JPEG",quality=90)
            cls.images.append(path)
        cls.spec={"slug":"fixture-hindi-dhyan-guide","title":"ध्यान और मन की शांति का अभ्यास","meta_description":"मन की शांति के लिए उपयोगी अभ्यास और चिंतन के सरल उपाय।","editor_verified_sources":True,"sources":[{"url":"https://heritage.iitk.ac.in/SBG/2.47","checked_date":datetime.now(m.IST).date().isoformat(),"claim":"कर्म पर चिंतन"}],"sections":[{"id":f"part-{i}","heading":"अभ्यास और चिंतन "+str(i),"html":"<p>ध्यान के समय मन और सांस पर ध्यान देना एक शांत और सरल अभ्यास है। इस अभ्यास को नियमित समय पर करें और आत्मचिंतन के लिए थोड़ा समय रखें।</p>","image_alt":"ध्यान का उदाहरण "+str(i)} for i in range(3)]}
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def test_valid_candidate(self):
        before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in self.repo.rglob("*") if p.is_file()}
        out=self.root/"valid"
        m.prepare(self.repo,self.spec,self.images,out)
        manifest=json.loads((out/"candidate-manifest.json").read_text())
        self.assertEqual(len(manifest["files"]),9)
        self.assertEqual(before,{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in self.repo.rglob("*") if p.is_file()})
        page=(out/m.PUBLIC/"articles"/(self.spec["slug"]+".html")).read_text()
        self.assertNotIn("ezstandalone",page)
        self.assertIn('src="/assets/logo.png"',page)
        self.assertIn(self.spec["title"],page)
    def test_duplicate_file(self):
        with self.assertRaises(ValueError): m.prepare(self.repo,self.spec,[self.images[0]]*4,self.root/"dupe")
        self.assertFalse((self.root/"dupe").exists())
    def test_unsafe_markup(self):
        spec=json.loads(json.dumps(self.spec)); spec["sections"][0]["html"]='<p onclick="hi()">Bad</p>'
        with self.assertRaises(ValueError): m.prepare(self.repo,spec,self.images,self.root/"unsafe")
        self.assertFalse((self.root/"unsafe").exists())
    def test_slug_traversal(self):
        spec=dict(self.spec,slug="../outside")
        with self.assertRaises(ValueError): m.prepare(self.repo,spec,self.images,self.root/"path")
    def test_existing_slug(self):
        spec=dict(self.spec,slug=m.TEMPLATE)
        with self.assertRaises(ValueError): m.prepare(self.repo,spec,self.images,self.root/"exists")
    def test_no_editor_approval(self):
        spec=dict(self.spec,editor_verified_sources=False)
        with self.assertRaises(ValueError): m.prepare(self.repo,spec,self.images,self.root/"unverified")
    def test_untrusted_source(self):
        spec=json.loads(json.dumps(self.spec)); spec["sources"][0]["url"]="https://heritage.iitk.ac.in.example.org"
        with self.assertRaises(ValueError): m.prepare(self.repo,spec,self.images,self.root/"untrusted")
    def test_output_exists(self):
        out=self.root/"reserved"; out.mkdir()
        with self.assertRaises(ValueError): m.prepare(self.repo,self.spec,self.images,out)

if __name__=="__main__": unittest.main()
