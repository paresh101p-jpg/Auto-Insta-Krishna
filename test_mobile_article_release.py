import hashlib,json,os,random,shutil,tempfile,unittest,zipfile
from datetime import datetime
from pathlib import Path
from PIL import Image
import mobile_article_candidate as c
import mobile_article_package as package
import mobile_article_release as release
import root_hosting_guard as hosting
HERE=Path(__file__).resolve().parent
class ReleaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.repo=cls.root/"repo"
        src=Path(os.environ.get("KV_FIXTURE_ROOT",HERE/"fixtures"))
        for path in ("website/add_article_card.py","website/public/articles/"+c.TEMPLATE+".html",*("website/public/"+x for x in c.LISTS)):
            dst=cls.repo/path;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/path,dst)
        (cls.repo/"website/public/images/articles").mkdir(parents=True)
        cls.base="a"*40; cls.slug="fixture-safe-release-test"
        spec={"slug":cls.slug,"title":"जीवन के सरल चिंतन का अभ्यास","meta_description":"नियमित चिंतन के लिए सरल और उपयोगी आध्यात्मिक अभ्यास।","editor_verified_sources":True,"sources":[{"url":"https://heritage.iitk.ac.in/SBG/2.47","checked_date":datetime.now(c.IST).date().isoformat(),"claim":"कर्म पर चिंतन"}],"sections":[{"id":f"part-{i}","heading":f"अभ्यास {i}","html":"<p>ध्यान के समय मन और सांस पर ध्यान देना एक शांत और सरल अभ्यास है। इस अभ्यास को नियमित समय पर करें और आत्मचिंतन के लिए थोड़ा समय रखें।</p>","image_alt":f"अभ्यास {i}"} for i in range(3)]}
        sf=cls.root/"spec.json";sf.write_text(json.dumps(spec,ensure_ascii=False))
        files=[]
        for i in range(4):
            p=cls.root/f"image-{i}.jpg";Image.frombytes("RGB",(1280,720),random.Random(i).randbytes(1280*720*3)).save(p,"JPEG",quality=90);files.append(p)
        cls.pkg=cls.root/"package";package.seal(sf,files,cls.base,cls.pkg)
        cls.art=cls.root/"artifact";package.verify_and_build(cls.pkg,cls.repo,cls.base,cls.art)
        cls.archive=cls.root/"artifact.zip"
        with zipfile.ZipFile(cls.archive,"w") as z:
            for p in cls.art.rglob("*"):
                if p.is_file():z.write(p,p.relative_to(cls.art))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_artifact_promotion_and_mock_live_proof(self):
        repo=self.root/"target";shutil.copytree(self.repo,repo)
        staged=self.root/"approved"
        self.assertEqual(release.approve_artifact(self.archive,self.pkg,repo,self.base,staged),self.slug)
        paths=release.apply_staged(staged,repo)
        self.assertEqual(set(paths),release.expected(self.slug))
        manifest=staged/"candidate-manifest.json"
        calls=[]
        def fake(url,kind):
            calls.append((url,kind))
            path=("website/public/articles/"+self.slug+".html" if kind=="text/html" else "website/public"+url.removeprefix(hosting.ORIGIN))
            return (repo/path).read_bytes()
        self.assertEqual(hosting.proof(repo,manifest,fetch=fake),self.slug)
        self.assertEqual(len(calls),5)
        with self.assertRaises(ValueError):hosting.proof(repo,manifest,fetch=lambda *_:b"wrong release")
        with self.assertRaises(ValueError):release.apply_staged(staged,repo)
    def test_artifact_tamper_and_wrong_base(self):
        bad=self.root/"bad.zip"
        with zipfile.ZipFile(bad,"w") as z:
            for p in self.art.rglob("*"):
                if p.is_file():z.writestr(str(p.relative_to(self.art)),b"tampered" if p.name.endswith("-hero.jpg") else p.read_bytes())
        for arc,base in ((bad,self.base),(self.archive,"b"*40)):
            with self.assertRaises(ValueError):release.approve_artifact(arc,self.pkg,self.repo,base,self.root/"none")
            self.assertFalse((self.root/"none").exists())
    def test_unexpected_zip_file(self):
        bad=self.root/"extra.zip";shutil.copyfile(self.archive,bad)
        with zipfile.ZipFile(bad,"a") as z:z.writestr("../outside","no")
        with self.assertRaises(ValueError):release.approve_artifact(bad,self.pkg,self.repo,self.base,self.root/"no-extra")
    def test_host_config_exact_root_and_wrong_target_rejected(self):
        r=self.root/"config";w=r/"website";w.mkdir(parents=True)
        src=w/"firebase.json";src.write_text('{"hosting":{"public":"public","cleanUrls":true}}')
        conf=hosting.config(r)
        self.assertEqual(json.loads(conf.read_text())["hosting"]["site"],"krishna-vibez")
        self.assertNotIn("site",json.loads(src.read_text())["hosting"])
        conf.unlink();src.write_text('{"hosting":{"public":"public","target":"krishnavibez-in"}}')
        with self.assertRaises(ValueError):hosting.config(r)
    def test_shared_workflow_boundaries(self):
        flows=HERE/".github/workflows"
        names=("deploy-website","daily_trending_article","refresh_old_articles","schedule","publish_custom_article","promote-mobile-article")
        for name in names:
            s=(flows/(name+".yml")).read_text()
            self.assertIn("group: kv-root-hosting-release",s)
            self.assertNotIn("pull_request:",s)
            if name!="publish_custom_article":
                self.assertEqual(s.count(" deploy --project krishna-vibez --only hosting "),1)
                self.assertIn('firebase" --version)" = 16.0.1',s)
                self.assertRegex(s,r"git (?:-C trusted )?ls-remote origin")
            else:
                self.assertNotIn("firebase deploy",s)
                self.assertNotIn("cloud_article_image_engine.py",s)
        d=(flows/"daily_trending_article.yml").read_text();r=(flows/"refresh_old_articles.yml").read_text();s=(flows/"schedule.yml").read_text()
        self.assertIn("cron: '30 1 * * *'",d);self.assertIn("cron: '30 4 * * *'",r);self.assertIn("cron: '30 13 * * *'",s)
        self.assertIn("types: [post_thought_image, evening_image_post, daily_image_post]",s)
        self.assertEqual(s.count("run: python -u main.py"),1)
        for name in ("daily_trending_article","refresh_old_articles","schedule","promote-mobile-article"):
            text=(flows/(name+".yml")).read_text()
            self.assertIn("[skip ci]",text);self.assertRegex(text,r"git (?:-C trusted )?push origin HEAD:master")
        m=(flows/"promote-mobile-article.yml").read_text()
        self.assertIn("PUBLISH REVIEWED ARTICLE",m);self.assertIn("github.actor == 'paresh101p-jpg'",m)
        self.assertIn("github.run_attempt == 1",m);self.assertIn("github.triggering_actor",m)
        self.assertIn("Verify package-only scope and current master",m);self.assertIn("Preserve candidate artifact for independent review (no deployment)",m)
if __name__=="__main__":unittest.main()
