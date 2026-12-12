"""Shared kit for greenjon.com and its project subdomains.

A project's build script imports this module (see README.md) and gets:
  - the web ring strip, the site header and the footer, as {{RING}}, {{HEADER}} and {{FOOTER}} placeholders;
  - fill()/write_page(), which fail the build if any {{PLACEHOLDER}} is left unfilled;
  - finalize(), which adds the shared stylesheet and the files every GitHub Pages site needs.

The ring order and membership come from ../sites.json: a site is in the ring when it has a "host".
"""
from __future__ import annotations

import html
import json
import re
import shutil
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

KIT = Path(__file__).resolve().parent
SITES_JSON = KIT.parent / "sites.json"
HOME_URL = "https://greenjon.com"
RING_URL = f"{HOME_URL}/ring/"
PLACEHOLDER = re.compile(r"\{\{[A-Z_]+\}\}")


def load_sites() -> list[dict]:
    return json.loads(SITES_JSON.read_text())


def ring_members() -> list[dict]:
    return [s for s in load_sites() if s.get("host")]


@dataclass
class Site:
    """One site's chrome. id is its sites.json id; the hub (greenjon.com itself) has id None."""
    id: str | None
    name: str
    host: str
    nav: list[tuple[str, str]] = field(default_factory=list)  # (label, href), the site's own nav; root-relative (/#features) on sites with subpages
    cta: tuple[str, str] | None = None  # (label, href), drawn as a button at the end of the nav
    icon: str | None = "assets/images/icon.png"  # 32px brand icon, relative to the page (root-relative on sites with subpages); None for text only
    footer: str = ""  # HTML paragraphs shown above the shared last footer line

    def __post_init__(self) -> None:
        if self.id is None:
            return
        entry = next((s for s in ring_members() if s["id"] == self.id), None)
        if entry is None:
            raise SystemExit(f"{self.id!r} is not in the ring: add it, with a host, to {SITES_JSON}")
        if entry["host"] != self.host:
            raise SystemExit(f"{self.id!r}: host {self.host!r} differs from {SITES_JSON}'s {entry['host']!r}")

    @property
    def url(self) -> str:
        return f"https://{self.host}"


def ring_html(site: Site) -> str:
    q = f"from={site.id}&amp;" if site.id else ""
    return f"""<div class="ring">
    <div class="container ring-inner">
      <a class="ring-home" href="{HOME_URL}/">greenjon.com</a>
      <nav class="ring-nav" aria-label="greenjon.com web ring">
        <a href="{RING_URL}?{q}go=prev">&lsaquo; prev</a>
        <a href="{RING_URL}?{q}go=random">random</a>
        <a href="{RING_URL}?{q}go=next">next &rsaquo;</a>
        <a href="{HOME_URL}/#projects">all projects</a>
      </nav>
    </div>
  </div>"""


def header_html(site: Site) -> str:
    icon = f'<img src="{site.icon}" alt="" width="32" height="32">' if site.icon else ""
    links = [f'<a href="{href}">{html.escape(label)}</a>' for label, href in site.nav]
    if site.cta:
        links.append(f'<a class="nav-cta" href="{site.cta[1]}">{html.escape(site.cta[0])}</a>')
    nav = "\n        ".join(links)
    return f"""<header class="site-header">
    <div class="container header-inner">
      <a href="/" class="brand">{icon}<span>{html.escape(site.name)}</span></a>
      <nav class="site-nav" aria-label="{html.escape(site.name)}">
        {nav}
      </nav>
    </div>
  </header>"""


def footer_html(site: Site) -> str:
    return f"""<footer class="site-footer">
    <div class="container footer-inner">
      {site.footer}
      <p class="footer-home">&copy; {date.today().year} <a href="{HOME_URL}/">greenjon.com</a></p>
    </div>
  </footer>"""


def chrome(site: Site) -> dict[str, str]:
    """The shared placeholders. Merge your own into this dict before fill()."""
    return {"{{RING}}": ring_html(site), "{{HEADER}}": header_html(site), "{{FOOTER}}": footer_html(site),
            "{{SITE_URL}}": site.url, "{{YEAR}}": str(date.today().year)}


def fill(text: str, subs: dict[str, str], name: str = "page") -> str:
    for k, v in subs.items():
        text = text.replace(k, v)
    left = sorted(set(PLACEHOLDER.findall(text)))
    if left:
        raise SystemExit(f"unfilled placeholders in {name}: {left}")
    return text


def write_page(src: Path, dst: Path, subs: dict[str, str]) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(fill(src.read_text(), subs, str(src)))


NOT_FOUND = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Page not found — {{NAME}}</title>
  <link rel="stylesheet" href="/assets/kit/base.css">
  <link rel="stylesheet" href="/assets/css/site.css">
</head>
<body>
  {{RING}}
  <main id="main" class="container narrow notfound">
    <h1>Page not found</h1>
    <p>That page doesn't exist. Head back to the <a href="/">{{NAME}} home page</a>.</p>
  </main>
</body>
</html>
"""


def finalize(out: Path, site: Site, pages: list[str]) -> None:
    """Add the shared stylesheet, CNAME, .nojekyll, robots.txt, sitemap.xml and (unless the site wrote its own)
    404.html to the built site in out. pages are the sitemap's paths, relative to the site root ("" is the home page)."""
    (out / "assets/kit").mkdir(parents=True, exist_ok=True)
    shutil.copy(KIT / "base.css", out / "assets/kit/base.css")
    (out / "CNAME").write_text(site.host + "\n")
    (out / ".nojekyll").write_text("")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.url}/sitemap.xml\n")
    urls = "\n".join(f"  <url><loc>{site.url}/{p}</loc><lastmod>{date.today()}</lastmod></url>" for p in pages)
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
    if not (out / "404.html").exists():
        (out / "404.html").write_text(fill(NOT_FOUND, chrome(site) | {"{{NAME}}": html.escape(site.name)}, "404.html"))
