#!/usr/bin/env python3
"""
Submit only NEW sitemap URLs to Google Indexing API.
Tracks previously submitted URLs in scripts/submitted-urls.json so
only actually-new URLs are submitted (saves daily quota).
Free tier: ~200 URLs/day per project (no cost).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime

SITEMAP_PATH = "public/sitemap.xml"
ARTICLES_SITEMAP_PATH = "public/articles-sitemap.xml"
SUBMITTED_FILE = "scripts/submitted-urls.json"

def _resolve_repo_root():
    """Find the git repository root (script lives in <repo>/website/scripts)."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=script_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception as exc:  # noqa: BLE001
        print(f"git rev-parse failed: {exc}")
    return os.path.dirname(os.path.dirname(script_dir))


REPO_ROOT = _resolve_repo_root()

# Paths that the article engine / this script may leave modified and that the
# GitHub workflow must persist back to the repository.
SYNC_DIRS = ["website"]
SYNC_FILES = ["shared_articles_history.json", "pending_fb_post.json"]

COMMIT_MESSAGE = "chore: update submitted Google Indexing URLs [skip ci]"


def _git(args, timeout=180):
    """Run a git command from the repository root, never raising."""
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = (result.stdout or "").strip()
        err = (result.stderr or "").strip()
        print(f"git {' '.join(args)} -> rc={result.returncode}")
        if out:
            print(f"  {out[-800:]}")
        if err:
            print(f"  {err[-800:]}")
        return result.returncode
    except Exception as exc:  # noqa: BLE001 - never fail the job on git issues
        print(f"git {' '.join(args)} -> error: {exc}")
        return 1


def sync_to_repository():
    """Commit leftover working-tree changes and push, so later steps stay clean.

    The 7:00 AM workflow leaves files such as website/public/index.html and
    pending_fb_post.json modified but unstaged. A plain `git pull --rebase`
    then aborts with "You have unstaged changes", failing the whole job.
    Committing everything here keeps the tree clean for the remaining steps.
    """
    _git(["config", "user.email", "action@github.com"])
    _git(["config", "user.name", "Krishna Vibez Article Publisher"])
    for directory in SYNC_DIRS:
        _git(["add", "-A", "--", directory])
    for filename in SYNC_FILES:
        if os.path.exists(os.path.join(REPO_ROOT, filename)):
            _git(["add", "-A", "--", filename])
    if _git(["diff", "--cached", "--quiet"]) == 0:
        print("git: nothing to commit, working tree already clean.")
        return
    _git(["commit", "-m", COMMIT_MESSAGE])
    _git(["pull", "--rebase", "--autostash", "origin", "master"])
    _git(["push", "origin", "master"])


def load_submitted_urls():
    if os.path.exists(SUBMITTED_FILE):
        try:
            with open(SUBMITTED_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data.get("urls", []))
        except Exception:
            return set()
    return set()


def save_submitted_urls(urls):
    os.makedirs(os.path.dirname(SUBMITTED_FILE), exist_ok=True)
    with open(SUBMITTED_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {
                "urls": sorted(urls),
                "last_updated": datetime.now().isoformat(),
            },
            f,
            indent=2,
        )


def get_sitemap_urls():
    urls = []
    for sitemap_path in [SITEMAP_PATH, ARTICLES_SITEMAP_PATH]:
        if not os.path.exists(sitemap_path):
            print(f"Sitemap not found: {sitemap_path}")
            continue
        with open(sitemap_path, "r", encoding="utf-8") as f:
            content = f.read()
        found = re.findall(r"<loc>(https?://[^<]+)</loc>", content)
        urls.extend(found)
        print(f"  {sitemap_path}: {len(found)} URLs")
    return urls


def submit_to_google_indexing(urls, sa_json):
    """Submit URLs to Google Indexing API using service account."""
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        print("google-api-python-client not installed - skipping Google Indexing API")
        return [], len(urls)

    # Write service account key to temp file
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as tmp:
        tmp.write(sa_json)
        tmp_path = tmp.name

    try:
        credentials = service_account.Credentials.from_service_account_file(
            tmp_path,
            scopes=["https://www.googleapis.com/auth/indexing"],
        )
        service = build("indexing", "v3", credentials=credentials)

        submitted_list = []
        failed = 0
        for url in urls:
            try:
                request = (
                    service.urlNotifications()
                    .publish(body={"url": url, "type": "URL_UPDATED"})
                )
                request.execute()
                print(f"Google: submitted {url}")
                submitted_list.append(url)
            except Exception as e:
                print(f"Google: failed for {url}: {e}")
                failed += 1
        return submitted_list, failed
    finally:
        os.unlink(tmp_path)


def main():
    sa_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not sa_json:
        print("GOOGLE_SERVICE_ACCOUNT_JSON not set - skipping Google Indexing API submission.")
        sync_to_repository()
        sys.exit(0)

    current_urls = get_sitemap_urls()
    submitted_urls = load_submitted_urls()

    new_urls = [u for u in current_urls if u not in submitted_urls]

    print(f"Sitemap has {len(current_urls)} total URLs, {len(new_urls)} are new.")

    if not new_urls:
        print("No new URLs to submit.")
        sync_to_repository()
        sys.exit(0)

    submitted_list, failed = submit_to_google_indexing(new_urls, sa_json)

    # Update tracking file only with URLs that actually succeeded
    all_submitted = submitted_urls | set(submitted_list)
    save_submitted_urls(all_submitted)

    print(f"Done: {len(submitted_list)} submitted, {failed} failed. Total tracked: {len(all_submitted)}.")

    sync_to_repository()


if __name__ == "__main__":
    main()
