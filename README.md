# greenjon-web

The source for greenjon.com, and the shared kit for its project subdomains (folkbox.greenjon.com,
liquid-lsd.greenjon.com, …). Those sites share one layout, after the Folkbox site, and a web ring strip at the top of
every page. Each site keeps its own colors, content and nav.

Not covered here: web apps such as SPAZ TV and the Spanish review, which have their own setups.

## What's here

| Path | What it is |
|---|---|
| `sites.json` | Every project on greenjon.com, in ring order. A project with a `host` has a subdomain site and is in the ring. |
| `kit/base.css` | The shared layout. Sites set its color variables in their own `assets/css/site.css`. |
| `kit/sitekit.py` | Imported by each site's build script: ring strip, header and footer, placeholder filling, CNAME/sitemap/robots/404. |
| `kit/publish_site.sh` | Pushes a built site to its `-site` repo. |
| `kit/site-workflow.yml` | The Pages workflow `publish_site.sh` puts in each `-site` repo; it calls `.github/workflows/pages.yml` here. |
| `home/`, `scripts/build_home.py` | greenjon.com itself, including the ring hub at `/ring/`. |
| `.github/workflows/home.yml` | Builds and deploys greenjon.com on every push to main. |

## How the web ring works

Each site's ring strip links to `https://greenjon.com/ring/?from=<id>&go=prev|next|random`. That page has the ring
(the `sites.json` entries with a `host`) built in, and redirects. Adding or removing a site only means editing
`sites.json` and pushing this repo: no other site needs rebuilding.

## Using the kit from a project

Project build scripts find this repo as a sibling checkout (`~/projects/greenjon-web`), or at `$GREENJON_WEB`:

```python
sys.path.insert(0, str(Path(os.environ.get("GREENJON_WEB", ROOT.parent / "greenjon-web")) / "kit"))
import sitekit

SITE = sitekit.Site(id="folkbox", name="Folkbox", host="folkbox.greenjon.com",
                    nav=[("Features", "#features"), ("Manual", "manual/"), ("Source", GITHUB_URL)],
                    cta=("Download", "#download"),
                    footer="<p>Folkbox is free software under the GPL …</p>")
subs = sitekit.chrome(SITE) | {"{{TAG}}": release}
sitekit.write_page(WEB / "templates/index.html", out / "index.html", subs)
...
sitekit.finalize(out, SITE, ["", "manual/"])
```

A page template links `assets/kit/base.css` and then `assets/css/site.css`, and puts `{{RING}}`, `{{HEADER}}` and
`{{FOOTER}}` where they go. `site.css` sets `--bg --panel --line --text --muted --accent --accent-hi --on-accent`
and `color-scheme`, and may add rules for the site's own sections. `home/` is a working example.

The project's `scripts/publish_site.sh` builds into a temporary directory and then runs
`kit/publish_site.sh BUILT_DIR ../<project>-site https://github.com/greenjon/<project>-site.git`.

Every build uses whatever version of this repo is checked out. After changing the kit, rebuild and republish each site.

## Adding a project subdomain

1. Add the project to `sites.json`, with its `host`, and push this repo.
2. In the project, add `website/templates/index.html`, `website/assets/css/site.css`, `scripts/build_website.py`
   and `scripts/publish_site.sh`, starting from Folkbox's (in `folkbox/`).
3. Create the public repo `greenjon/<project>-site` and run the project's `publish_site.sh`.
4. In that repo's Settings › Pages, set Source to GitHub Actions and the custom domain to `<project>.greenjon.com`.
5. DNS at NearlyFreeSpeech: `CNAME <project> greenjon.github.io`.

## greenjon.com on GitHub Pages

This repo must be public (the `-site` repos call its workflow). In Settings › Pages, set Source to GitHub Actions
and the custom domain to `greenjon.com`, then turn on Enforce HTTPS once the certificate is issued.
DNS at NearlyFreeSpeech: `A` records for `greenjon.com` to `185.199.108.153`, `185.199.109.153`,
`185.199.110.153` and `185.199.111.153`, and `CNAME www greenjon.github.io`. GitHub then redirects `www` to the
bare domain.

Build locally with `python3 scripts/build_home.py` (output in `build/home`).
