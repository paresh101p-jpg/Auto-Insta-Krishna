#!/usr/bin/env python3
"""Common exact root Firebase Hosting config and verification helpers (no deploy)."""
import argparse, hashlib, json, urllib.request
from pathlib import Path
PROJECT=SITE="krishna-vibez"
ORIGIN="https://krishnavibez.in"
def require(ok,msg):
    if not ok: raise ValueError(msg)
def config(repo):
    root=Path(repo)/"website"; source=root/"firebase.json"
    cfg=json.loads(source.read_text(encoding="utf-8"))
    require(set(cfg)=={"hosting"} and isinstance(cfg["hosting"],dict),"unexpected Firebase configuration")
    h=cfg["hosting"]
    require(h.get("public")=="public" and h.get("site") in (None,SITE) and not h.get("target"),"unexpected hosting site")
    h["site"]=SITE
    out=root/".kv-root-hosting.json"
    require(not out.exists(),"temporary config collision")
    out.write_text(json.dumps(cfg),encoding="utf-8")
    return out
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def proof(repo,manifest,fetch=None):
    repo=Path(repo)
    m=json.loads(Path(manifest).read_text());slug=m["slug"]
    from mobile_article_release import expected,SUFFIXES
    require(set(m["files"])==expected(slug),"invalid proof manifest")
    def actual(url,kind):
        req=urllib.request.Request(url,headers={"Cache-Control":"no-cache","Accept-Encoding":"identity","User-Agent":"KrishnaVibez release verification"})
        with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as res:
            require(res.status==200 and res.headers.get_content_type()==kind,"unexpected live status/content type")
            return res.read(12_000_001)
    fetch=fetch or actual
    pairs=[(f"website/public/articles/{slug}.html",f"/articles/{slug}","text/html"),*[(f"website/public/images/articles/{slug}-{s}.jpg",f"/images/articles/{slug}-{s}.jpg","image/jpeg") for s in SUFFIXES]]
    for path,url,kind in pairs:
        expect=m["files"][path]
        require(hashlib.sha256((repo/path).read_bytes()).hexdigest()==expect,"local release mismatch")
        require(hashlib.sha256(fetch(ORIGIN+url,kind)).hexdigest()==expect,"live bytes differ from approved candidate")
    return slug
def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",default=".");p.add_argument("--manifest")
    a=p.parse_args()
    print(proof(a.repo,a.manifest) if a.manifest else config(a.repo))
if __name__=="__main__":main()
