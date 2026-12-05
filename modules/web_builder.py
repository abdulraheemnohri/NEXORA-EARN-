"""Generate self-contained static product websites; never publish them."""
from pathlib import Path
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_DEFLATED
from html import escape
import json, re

ROOT = Path(__file__).resolve().parents[1]
SITES = ROOT / "websites"
RELEASES = ROOT / "releases"

def _slug(value):
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    if not slug or len(slug) > 56:
        raise ValueError("Website name must contain 1–56 letters or numbers.")
    return slug

def _clean(value, field, limit, required=False):
    value = str(value or "").strip()
    if required and not value:
        raise ValueError(field + " is required.")
    if len(value) > limit:
        raise ValueError(field + " must be " + str(limit) + " characters or fewer.")
    return value

def _page(title, description, body, canonical=""):
    title, description = escape(title), escape(description)
    canonical_tag = '<link rel="canonical" href="' + escape(canonical, quote=True) + '">' if canonical else ""
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>""" + title + """</title><meta name="description" content=\"""" + description + """\">
<meta name="robots" content="index,follow">""" + canonical_tag + """
<meta property="og:type" content="website"><meta property="og:title" content=\"""" + title + """\">
<meta property="og:description" content=\"""" + description + """\">
<link rel="stylesheet" href="assets/style.css"></head><body><main>""" + body + """</main>
<footer><a href="privacy.html">Privacy</a> · <a href="terms.html">Terms</a></footer></body></html>"""

def create_website(name, tagline, description, features="", call_to_action="Get started", cta_url="", contact="", keywords="", canonical_url=""):
    name = _clean(name, "Website name", 100, True)
    tagline = _clean(tagline, "Tagline", 180, True)
    description = _clean(description, "Description", 3000, True)
    features = _clean(features, "Features", 3000)
    call_to_action = _clean(call_to_action, "Call to action", 80, True)
    cta_url = _clean(cta_url, "CTA URL", 500)
    contact = _clean(contact, "Contact reference", 180)
    keywords = _clean(keywords, "SEO keywords", 500)
    canonical_url = _clean(canonical_url, "Canonical URL", 500)
    if cta_url and not re.match(r"^https://", cta_url, re.I):
        raise ValueError("Call-to-action URL must use HTTPS.")
    if canonical_url and not re.match(r"^https://", canonical_url, re.I):
        raise ValueError("Canonical URL must use HTTPS.")
    slug = _slug(name)
    SITES.mkdir(parents=True, exist_ok=True)
    target = SITES / slug
    if target.exists():
        raise FileExistsError("A website with this name already exists.")
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    feature_items = [x.strip() for x in features.splitlines() if x.strip()]
    feature_html = "".join("<li>" + escape(x) + "</li>" for x in feature_items[:20])
    safe_cta = '<a class="cta" href="' + escape(cta_url, quote=True) + '">' + escape(call_to_action) + '</a>' if cta_url else '<span class="cta">' + escape(call_to_action) + '</span>'
    body = '<header><p class="eyebrow">PRODUCT</p><h1>' + escape(name) + '</h1><p class="tagline">' + escape(tagline) + '</p></header><section><h2>What it does</h2><p>' + escape(description) + '</p></section>'
    if feature_html:
        body += '<section><h2>Features</h2><ul>' + feature_html + '</ul></section>'
    body += '<section class="action">' + safe_cta + (('<p>Contact: ' + escape(contact) + '</p>') if contact else '') + '</section>'
    target.mkdir()
    try:
        (target / "assets").mkdir()
        (target / "index.html").write_text(_page(name + " — " + tagline, description[:300], body, canonical_url), encoding="utf-8")
        (target / "assets" / "style.css").write_text(
            ":root{color-scheme:light dark;font-family:system-ui,sans-serif}*{box-sizing:border-box}body{margin:0;background:#0b1020;color:#edf2ff;line-height:1.65}main{max-width:900px;margin:auto;padding:clamp(24px,7vw,72px)}header{padding:48px 0 32px}h1{font-size:clamp(2.4rem,8vw,5rem);line-height:1.05;margin:.2em 0}.eyebrow{letter-spacing:.2em;color:#8ca8ff}.tagline{font-size:1.35rem;color:#bdc9e7}section{margin:28px 0;padding:24px;border:1px solid #293858;border-radius:18px;background:#121b30}li{margin:.6em 0}.cta{display:inline-block;background:#7897ff;color:#071024;padding:12px 20px;border-radius:12px;text-decoration:none;font-weight:700}footer{text-align:center;padding:28px;color:#aab8d6}footer a{color:inherit;margin:0 8px}.action{text-align:center}a{color:#a9c0ff}",
            encoding="utf-8")
        privacy = "<h1>Privacy policy</h1><p>This is a starter template. Replace it with an accurate policy describing the data your product collects, why it is collected, retention, sharing, security and user rights before publishing.</p>"
        terms = "<h1>Terms of use</h1><p>This is a starter template. Add accurate terms, pricing, refund, warranty, acceptable-use and jurisdiction details before publishing.</p>"
        (target / "privacy.html").write_text(_page("Privacy policy — " + name, "Privacy information for " + name, privacy), encoding="utf-8")
        (target / "terms.html").write_text(_page("Terms — " + name, "Terms of use for " + name, terms), encoding="utf-8")
        (target / "404.html").write_text(_page("Page not found — " + name, "Page not found", "<h1>Page not found</h1><p><a href='index.html'>Return home</a></p>"), encoding="utf-8")
        host = canonical_url.rstrip("/")
        sitemap = (host + "/\n" + host + "/privacy.html\n" + host + "/terms.html\n") if host else ""
        (target / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join("<url><loc>" + escape(u) + "</loc></url>" for u in sitemap.splitlines()) + "</urlset>\n", encoding="utf-8")
        (target / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (("Sitemap: " + host + "/sitemap.xml\n") if host else ""), encoding="utf-8")
        manifest = {"name": name, "slug": slug, "tagline": tagline, "description": description, "keywords": keywords, "canonical_url": canonical_url, "status": "draft", "created_at": created, "files": ["index.html", "privacy.html", "terms.html", "404.html", "sitemap.xml", "robots.txt", "assets/style.css"]}
        (target / "site.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        (target / "README.md").write_text("# " + name + "\n\nStatic website draft. Review privacy/terms placeholders, links, claims and SEO metadata before publishing.\n\n## Preview\nOpen index.html in a browser.\n\n## Deploy\nUpload the contents of this folder to a static hosting provider after human review. No hosting or domain is included.\n", encoding="utf-8")
        return manifest
    except Exception:
        import shutil
        shutil.rmtree(target, ignore_errors=True)
        raise

def list_websites():
    if not SITES.exists():
        return []
    items = []
    for p in SITES.glob("*/site.json"):
        try:
            items.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)

def package_website(slug):
    slug = _slug(slug)
    folder = (SITES / slug).resolve()
    if folder.parent != SITES.resolve() or not folder.is_dir():
        raise FileNotFoundError("Website workspace not found.")
    RELEASES.mkdir(parents=True, exist_ok=True)
    archive = RELEASES / (slug + "-website.zip")
    with ZipFile(archive, "w", ZIP_DEFLATED) as zf:
        for file in folder.rglob("*"):
            if file.is_file():
                zf.write(file, file.relative_to(folder.parent))
    return str(archive.relative_to(ROOT))
