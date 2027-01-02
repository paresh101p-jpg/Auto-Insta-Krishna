#!/usr/bin/env python3
"""Seal and verify a bounded mobile input package; no network, no publish."""
import argparse, hashlib, json, re, shutil, tempfile
from pathlib import Path
import mobile_article_candidate as candidate

NAMES=("spec.json","hero.jpg","1.jpg","2.jpg","3.jpg")
MAX={"spec.json":100_000,**{x:8_000_000 for x in NAMES[1:]}}

def digest(path):
    path=Path(path)
    candidate.require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=MAX[path.name],"invalid package file")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def seal(spec, images, sha, output):
    candidate.require(re.fullmatch(r"[0-9a-f]{40}",sha),"exact base SHA required")
    output=Path(output).absolute()
    candidate.require(not output.exists() and len(images)==4,"package exists or wrong image count")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix="kv-seal-") as tmp:
        stage=Path(tmp)/"input"; stage.mkdir()
        for src,name in zip([spec,*images],NAMES):
            src=Path(src)
            candidate.require(src.is_file() and not src.is_symlink() and 0<src.stat().st_size<=MAX[name],"invalid source file")
            shutil.copyfile(src,stage/name)
        manifest={"schema":1,"base_sha":sha,"files":{name:digest(stage/name) for name in NAMES}}
        candidate.require(len(set(manifest["files"][x] for x in NAMES[1:]))==4,"duplicate image bytes")
        (stage/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n",encoding="utf-8")
        stage.rename(output)

def verify_and_build(package, repo, sha, output):
    package=Path(package)
    candidate.require(package.is_dir() and not package.is_symlink(),"invalid package directory")
    candidate.require({x.name for x in package.iterdir()}==set(NAMES)|{"manifest.json"},"unexpected/missing package files")
    mf=package/"manifest.json"
    candidate.require(mf.is_file() and not mf.is_symlink() and mf.stat().st_size<2000,"invalid manifest")
    m=json.loads(mf.read_text(encoding="utf-8"))
    candidate.require(set(m)=={"schema","base_sha","files"} and m["schema"]==1 and re.fullmatch(r"[0-9a-f]{40}",sha) and m["base_sha"]==sha,"stale or invalid package base")
    candidate.require(m["files"]=={name:digest(package/name) for name in NAMES},"package checksum mismatch")
    spec=json.loads((package/"spec.json").read_text(encoding="utf-8"))
    return candidate.prepare(repo,spec,[package/x for x in NAMES[1:]],output)

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="command",required=True)
    seal_p=sub.add_parser("seal"); seal_p.add_argument("--spec",required=True); seal_p.add_argument("--files",nargs=4,required=True); seal_p.add_argument("--base-sha",required=True); seal_p.add_argument("--output",required=True)
    build=sub.add_parser("build"); build.add_argument("--package",required=True); build.add_argument("--repo",required=True); build.add_argument("--base-sha",required=True); build.add_argument("--output",required=True)
    a=p.parse_args()
    if a.command=="seal": seal(a.spec,a.files,a.base_sha,a.output)
    else: print("Candidate only:",verify_and_build(a.package,a.repo,a.base_sha,a.output))

if __name__=="__main__": main()
