#!/usr/bin/env python3
"""Trusted mobile package promotion guard; no network, no git push or deploy."""
import argparse, hashlib, json, re, shutil, zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from PIL import Image
from future_article_guard import verify_banner_contract
from article_editorial_quality import verify_page_metadata, review_record, visible_sources, check_content

ORIGIN="https://krishnavibez.in"
SLUG=re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
SUFFIXES=("hero","1","2","3")
LISTS=("index.html","articles.html","articles-sitemap.xml","rss.xml")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def expected(slug):
    require(SLUG.fullmatch(slug) and len(slug)<=100,"invalid slug")
    return {f"website/public/articles/{slug}.html",*[f"website/public/images/articles/{slug}-{x}.jpg" for x in SUFFIXES],*[f"website/public/{x}" for x in LISTS]}
def digest(data): return hashlib.sha256(data).hexdigest()
def safe_destination(repo,path):
    p=repo/path
    require(not any(x.is_symlink() for x in [p,*p.parents] if x==repo or repo in x.parents),"symlink in promotion target")
    require(p.resolve().is_relative_to(repo),"target escapes repo")
    return p
def approve_artifact(archive, package, repo, base, out):
    """Validate exact immutable trusted CI output, load all bytes, then stage outside source."""
    repo=Path(repo).resolve(); out=Path(out).absolute(); package=Path(package)
    require(not out.exists() and repo not in out.parents,"output must be new and outside repo")
    require(re.fullmatch(r"[a-f0-9]{40}",base),"invalid base SHA")
    raw=(package/"manifest.json").read_bytes(); mi=json.loads(raw)
    require(mi.get("base_sha")==base,"input base mismatch")
    from mobile_article_package import NAMES,digest as pdigest
    require(mi.get("files")=={name:pdigest(package/name) for name in NAMES},"input package hash mismatch")
    spec=json.loads((package/"spec.json").read_text(encoding="utf-8")); slug=spec["slug"]
    paths=expected(slug)
    with zipfile.ZipFile(archive) as z:
        entries=z.infolist(); names=[x.filename for x in entries if not x.is_dir()]
        require(len(names)==10 and len(set(names))==10 and set(names)==paths|{"candidate-manifest.json"},"unexpected artifact path/count")
        directories={str(parent)+"/" for name in names for parent in PurePosixPath(name).parents if str(parent)!="."}
        require(len(entries)<=30 and len({x.filename for x in entries})==len(entries),"unexpected artifact directory count")
        for ent in entries:
            mode=(ent.external_attr>>16)&0o170000
            if ent.is_dir():
                require(ent.filename in directories and mode in (0,0o040000),"unsafe archive directory")
            else:
                require(mode in (0,0o100000) and not ent.filename.startswith("/") and ".." not in PurePosixPath(ent.filename).parts and 0<ent.file_size<=12_000_000,"unsafe or oversized artifact")
        manifest=json.loads(z.read("candidate-manifest.json"))
        require(manifest.get("slug")==slug and manifest.get("base_sha")==base and manifest.get("input_manifest_sha256")==digest(raw),"artifact not tied to exact input")
        require(set(manifest.get("files",{}))==paths,"artifact manifest paths mismatch")
        require(manifest.get("source_review")==spec.get("sources") and manifest.get("editorial_review")==spec.get("editorial_review"),"artifact editorial evidence mismatch")
        data={name:z.read(name) for name in paths}
        require(all(digest(data[p])==manifest["files"][p] for p in paths),"artifact checksum mismatch")
    for path in paths:
        dest=safe_destination(repo,path)
        if path.rsplit("/",1)[-1] in LISTS:
            require(dest.is_file(),"missing current listing/feed")
        else:
            require(not dest.exists(),"existing article/image overwrite")
    from io import BytesIO
    for suffix in SUFFIXES:
        f=f"website/public/images/articles/{slug}-{suffix}.jpg"
        with Image.open(BytesIO(data[f])) as im:
            im.verify()
        with Image.open(BytesIO(data[f])) as im:
            im.load();require(im.format=="JPEG" and im.size==(1200,675),"invalid promoted JPEG")
    page=data[f"website/public/articles/{slug}.html"].decode()
    require(f'<link rel="canonical" href="{ORIGIN}/articles/{slug}">' in page,"canonical mismatch")
    require(all(f'src="/images/articles/{slug}-{s}.jpg"' in page for s in SUFFIXES),"image reference missing")
    require("ezstandalone" not in page,"unapproved Ezoic activation")
    verify_banner_contract(page)
    review_record(spec.get("editorial_review"),{"human","separate_editor_pass"})
    verify_page_metadata(page,spec["title"],spec["meta_description"],ORIGIN+"/articles/"+slug,
                         ORIGIN+"/images/articles/"+slug+"-hero.jpg",image_paths=[f"/images/articles/{slug}-{s}.jpg" for s in SUFFIXES])
    body=re.search(r'<article class="article-content">(.*?)</article>',page,re.S)
    require(body is not None,"missing candidate article body")
    check_content(body[1])
    visible_sources(body[1],spec["sources"])
    for name,tag in (("articles-sitemap.xml","loc"),("rss.xml","link")):
        key="website/public/"+name
        get=lambda root:[e.text for e in root.iter() if e.tag.rsplit("}",1)[-1]==tag and e.text is not None]
        old=get(ET.fromstring((repo/key).read_bytes()));new=get(ET.fromstring(data[key]))
        url=ORIGIN+"/articles/"+slug
        require(new.count(url)==1 and sorted(x for x in new if x!=url)==sorted(old),"feed lost old URLs")
    for name in LISTS[:2]:
        old=(repo/"website/public"/name).read_text(encoding="utf-8")
        new=data["website/public/"+name].decode()
        # Existing bytes must remain as an ordered prefix/suffix around a single card insertion.
        i=0
        while i<min(len(old),len(new)) and old[i]==new[i]: i+=1
        extra=len(new)-len(old)
        require(extra>0 and new[i+extra:]==old[i:] and f"/articles/{slug}" in new[i:i+extra],"listing bytes outside insertion changed")
    out.mkdir(parents=True)
    for path,blob in data.items():
        target=out/path; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(blob)
    (out/"candidate-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    return slug
def apply_staged(staged, repo):
    # Only called after approve_artifact, exact Git source checks outside this helper.
    staged=Path(staged);repo=Path(repo).resolve()
    manifest=json.loads((staged/"candidate-manifest.json").read_text());paths=expected(manifest["slug"])
    require(set(manifest["files"])==paths,"staged manifest mismatch")
    data={x:(staged/x).read_bytes() for x in paths}
    require(all(digest(data[x])==manifest["files"][x] for x in paths),"staged hash mismatch")
    for path in paths:
        target=safe_destination(repo,path)
        require((target.is_file() if target.name in LISTS else not target.exists()),"target existence changed")
    for path,blob in data.items():
        target=safe_destination(repo,path);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(blob)
    return sorted(paths)
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("verify");a.add_argument("--archive",required=True);a.add_argument("--package",required=True);a.add_argument("--repo",required=True);a.add_argument("--base",required=True);a.add_argument("--out",required=True)
    b=sub.add_parser("apply");b.add_argument("--staged",required=True);b.add_argument("--repo",required=True)
    ns=p.parse_args()
    if ns.cmd=="verify": print(approve_artifact(ns.archive,ns.package,ns.repo,ns.base,ns.out))
    else: print("\n".join(apply_staged(ns.staged,ns.repo)))
if __name__=="__main__": main()
