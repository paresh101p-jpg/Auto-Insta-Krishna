#!/usr/bin/env python3
"""Regular devotional articles are ineligible for the Google Indexing API.
Validate local sitemap XML only; no credentials, provider calls, Git writes or notifications.
Official scope: https://developers.google.com/search/apis/indexing-api/v3/quickstart
Historical submitted-urls.json is retained unchanged. Use Search Console sitemaps
for ordinary articles; eligible JobPosting/live BroadcastEvent need a separate reviewed path.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

def main():
    public=Path(__file__).resolve().parent.parent/'public'
    for name in ('sitemap.xml','articles-sitemap.xml'):
        urls=[loc.text for loc in ET.parse(public/name).getroot().findall('.//{*}loc')]
        if not urls or any(not u or urlsplit(u).scheme!='https' or urlsplit(u).netloc!='krishnavibez.in' for u in urls):raise ValueError('Unexpected sitemap URL')
        print(f'{name}: {len(urls)} root-domain URLs validated; nothing sent to Google Indexing API.')
    return 0

if __name__=='__main__': raise SystemExit(main())
