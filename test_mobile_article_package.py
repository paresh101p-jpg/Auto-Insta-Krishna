import json, tempfile, unittest
from pathlib import Path
import mobile_article_package as p

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.spec=self.root/"source.json"; self.spec.write_text('{"slug":"fixture"}')
        self.images=[]
        for i in range(4):
            q=self.root/f"source-{i}.jpg"; q.write_bytes(bytes([i+1])*100); self.images.append(q)
        self.sha="a"*40; self.pkg=self.root/"package"
        p.seal(self.spec,self.images,self.sha,self.pkg)
    def tearDown(self): self.tmp.cleanup()
    def test_manifest(self):
        data=json.loads((self.pkg/"manifest.json").read_text()); self.assertEqual(data["base_sha"],self.sha); self.assertEqual(len(data["files"]),5)
    def test_tamper(self):
        (self.pkg/"1.jpg").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError,"checksum"): p.verify_and_build(self.pkg,self.root,"a"*40,self.root/"out")
    def test_stale(self):
        with self.assertRaisesRegex(ValueError,"stale"): p.verify_and_build(self.pkg,self.root,"b"*40,self.root/"out")
    def test_extra_file(self):
        (self.pkg/"extra.jpg").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError,"unexpected"): p.verify_and_build(self.pkg,self.root,self.sha,self.root/"out")
    def test_duplicate_seal(self):
        with self.assertRaisesRegex(ValueError,"duplicate"): p.seal(self.spec,[self.images[0]]*4,self.sha,self.root/"bad")

if __name__=="__main__": unittest.main()
