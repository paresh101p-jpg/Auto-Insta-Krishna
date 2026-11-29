import os
import glob
from datetime import datetime

# Resolve paths relative to this repository so regeneration cannot write to an old machine.
website_dir = os.path.dirname(os.path.abspath(__file__))
public_dir = os.path.join(website_dir, "public")
base_dir = os.path.join(public_dir, "articles")
article_slugs = [os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(base_dir, "*.html"))]
print(f"Total articles found: {len(article_slugs)}")

today = datetime.now().strftime("%Y-%m-%d")
xml_entries = []
# Clean URLs only (firebase.json cleanUrls: true).
xml_entries.append(f"""  <url>
    <loc>https://krishnavibez.in/articles</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>""")

for slug in sorted(article_slugs):
    xml_entries.append(f"""  <url>
    <loc>https://krishnavibez.in/articles/{slug}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.9</priority>
  </url>""")

sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
sitemap_xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
sitemap_xml += '\n'.join(xml_entries) + '\n'
sitemap_xml += '</urlset>\n'

out_path = os.path.join(public_dir, "articles-sitemap.xml")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(sitemap_xml)
print(f"Written: {out_path}")
