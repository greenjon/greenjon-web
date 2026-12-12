#!/usr/bin/env python3
"""Build greenjon.com (home/ plus the project list in sites.json) into build/home.
.github/workflows/home.yml runs this and deploys the result to GitHub Pages. Needs only Python 3.10+.
Usage: python3 scripts/build_home.py [--out DIR]
"""
import argparse
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit"))
import sitekit  # noqa: E402

HOME = ROOT / "home"
SITE = sitekit.Site(id=None, name="greenjon", host="greenjon.com", icon=None,
                    nav=[("Projects", "#projects"), ("GitHub", "https://github.com/greenjon")],
                    footer='<p>Everything here is free and open source. All code lives on '
                           '<a href="https://github.com/greenjon">GitHub</a>.</p>')


def project_card(s: dict) -> str:
    links = []
    if s.get("host"):
        links.append(f'<a href="https://{s["host"]}/">{s["host"]}</a>')
    if s.get("github"):
        links.append(f'<a href="{s["github"]}">GitHub</a>')
    return f"""<article class="card" id="{s['id']}">
            <h3>{html.escape(s['name'])}</h3>
            <p>{html.escape(s['blurb'])}</p>
            <p class="card-links">{' &hearts; '.join(links)}</p>
          </article>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "build/home"))
    out = Path(ap.parse_args().out).resolve()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(HOME / "assets", out / "assets")

    sites = sitekit.load_sites()
    ring = [{"id": s["id"], "host": s["host"]} for s in sitekit.ring_members()]
    subs = sitekit.chrome(SITE) | {
        "{{PROJECTS}}": "\n          ".join(project_card(s) for s in sites),
        "{{PROJECT_NAMES}}": html.escape(", ".join(s["name"] for s in sites)),
        "{{RING_JSON}}": json.dumps(ring).replace("</", "<\\/"),
    }
    sitekit.write_page(HOME / "index.html", out / "index.html", subs)
    sitekit.write_page(HOME / "ring/index.html", out / "ring/index.html", subs)
    sitekit.finalize(out, SITE, [""])
    print(f"greenjon.com built in {out}: {len(sites)} projects, {len(ring)} in the ring.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
