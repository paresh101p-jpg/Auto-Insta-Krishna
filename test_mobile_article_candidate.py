import hashlib, json, os, random, shutil, subprocess, sys, tempfile, unittest
from xml.etree import ElementTree as ET
from datetime import datetime
from pathlib import Path
from PIL import Image
import mobile_article_candidate as m
from test_article_editorial_quality import fixture_spec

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
        cls.spec=fixture_spec()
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

    def test_sealed_cli_end_to_end_and_real_git_scope(self):
        root=self.root/"e2e"
        root.mkdir()
        base=root/"base"; incoming=root/"incoming"; output=root/"artifact"
        shutil.copytree(self.repo,base)
        def git(repo,*args):
            return subprocess.check_output(["git","-C",str(repo),"-c","user.name=Offline Fixture","-c","user.email=fixture@example.invalid",*args],stderr=subprocess.STDOUT).decode().strip()
        git(base,"init","-q")
        git(base,"add",".")
        git(base,"commit","-qm","Synthetic baseline")
        sha=git(base,"rev-parse","HEAD")
        shutil.copytree(base,incoming)
        spec=root/"spec.json"; spec.write_text(json.dumps(self.spec,ensure_ascii=False),encoding="utf-8")
        package=incoming/".kv-mobile-input"
        script=HERE/"mobile_article_package.py"
        def cli(*args, ok=True):
            result=subprocess.run([sys.executable,str(script),*map(str,args)],capture_output=True,text=True)
            if ok:
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            else:
                self.assertNotEqual(result.returncode,0,result.stdout)
            return result
        cli("seal","--spec",spec,"--files",*self.images,"--base-sha",sha,"--output",package)
        git(incoming,"add",".kv-mobile-input")
        git(incoming,"commit","-qm","Synthetic sealed input")
        self.assertIn("Package-only scope: 6",cli("check-scope","--base",base,"--incoming",incoming).stdout)
        before_base=git(base,"status","--porcelain")
        before_head=git(incoming,"status","--porcelain")
        cli("build","--package",package,"--repo",base,"--base-sha",sha,"--output",output)
        self.assertEqual(git(base,"status","--porcelain"),before_base)
        self.assertEqual(git(incoming,"status","--porcelain"),before_head)
        slug=self.spec["slug"]
        exact={f"website/public/articles/{slug}.html",*[f"website/public/images/articles/{slug}-{x}.jpg" for x in m.SUFFIXES],*[f"website/public/{x}" for x in m.LISTS]}
        manifest=json.loads((output/"candidate-manifest.json").read_text())
        self.assertEqual(set(manifest["files"]),exact)
        self.assertEqual({str(p.relative_to(output)) for p in output.rglob("*") if p.is_file()},exact|{"candidate-manifest.json"})
        for path, digest in manifest["files"].items():
            self.assertEqual(hashlib.sha256((output/path).read_bytes()).hexdigest(),digest)
        for suffix in m.SUFFIXES:
            with Image.open(output/m.PUBLIC/"images"/"articles"/f"{slug}-{suffix}.jpg") as img:
                self.assertEqual((img.format,img.size),("JPEG",(1200,675)))
        page=(output/m.PUBLIC/"articles"/f"{slug}.html").read_text()
        self.assertIn(m.ORIGIN+"/articles/"+slug,page)
        self.assertNotIn("ezstandalone",page)
        for file,tag in (("articles-sitemap.xml","loc"),("rss.xml","link")):
            e=ET.parse(output/m.PUBLIC/file)
            vals=[x.text for x in e.iter() if x.tag.rsplit("}",1)[-1]==tag]
            self.assertEqual(vals.count(m.ORIGIN+"/articles/"+slug),1)
        for filename in m.LISTS[:2]:
            self.assertIn('/articles/'+slug,(output/m.PUBLIC/filename).read_text())
        cli("build","--package",package,"--repo",base,"--base-sha","b"*40,"--output",root/"stale",ok=False)
        self.assertFalse((root/"stale").exists())
        # A seventh file invalidates exactly the same Git tree scope guard CI uses.
        (incoming/"unexpected.txt").write_text("not allowed")
        git(incoming,"add","unexpected.txt")
        git(incoming,"commit","-qm","Unexpected extra file")
        self.assertIn("exactly six",cli("check-scope","--base",base,"--incoming",incoming,ok=False).stderr)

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
    def test_missing_review_or_citations_and_duplicate_sections(self):
        for mode in ("review","citation","duplicate","festival"):
            spec=json.loads(json.dumps(self.spec))
            if mode=="review": spec.pop("editorial_review")
            elif mode=="citation": spec["sections"][0]["html"]='<p>सुबह शांत बैठकर अपने अगले काम पर ध्यान देने से व्यवहारिक चिंतन का अवसर मिलता है। अपने जीवन के अनुसार एक छोटा प्रयास चुनें।</p>'
            elif mode=="duplicate": spec["sections"][2]["html"]=spec["sections"][1]["html"]
            else: spec["title"]="2027 एकादशी का सही समय और व्रत"
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                m.prepare(self.repo,spec,self.images,self.root/("reject-"+mode))
            self.assertFalse((self.root/("reject-"+mode)).exists())

    def test_output_exists(self):
        out=self.root/"reserved"; out.mkdir()
        with self.assertRaises(ValueError): m.prepare(self.repo,self.spec,self.images,out)

if __name__=="__main__": unittest.main()
