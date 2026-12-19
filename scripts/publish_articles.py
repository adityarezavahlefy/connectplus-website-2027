#!/usr/bin/env python3
"""Publish approved ConnectPlus Insights articles.

Every Markdown file in content/approved/ counts as approved. When its
publish_date is today or earlier (WIB), this script builds
insights/<slug>.html, adds a card to insights.html, adds the URL to
sitemap.xml, and moves the source file to content/published/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APPROVED_DIR = ROOT / "content" / "approved"
PUBLISHED_DIR = ROOT / "content" / "published"
INSIGHTS_DIR = ROOT / "insights"
INSIGHTS_INDEX = ROOT / "insights.html"
SITEMAP = ROOT / "sitemap.xml"

SITE_URL = "https://connectplus-website-2027.vercel.app"
OG_IMAGE = f"{SITE_URL}/assets/img/og-image.png"
WIB = dt.timezone(dt.timedelta(hours=7))
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

CATEGORIES = {
    "branding": {"name": "LinkedIn Personal Branding", "label": "Personal Branding", "thumb": "thumb-c"},
    "content": {"name": "B2B Content Strategy", "label": "Content Strategy", "thumb": "thumb-b"},
    "social": {"name": "Social Selling", "label": "Social Selling", "thumb": "thumb-a"},
    "icp": {"name": "ICP Research", "label": "ICP Research", "thumb": "thumb-d"},
    "engagement": {"name": "Organic Engagement", "label": "Organic Engagement", "thumb": "thumb-a"},
    "marketing": {"name": "B2B Marketing Strategy", "label": "Marketing Strategy", "thumb": "thumb-b"},
}

REQUIRED_FIELDS = ["title", "slug", "description", "lede", "excerpt", "category", "publish_date"]
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
SAFE_URL_RE = re.compile(r"^(https?://|mailto:|/|\./|\.\./|#)")
MAX_DESCRIPTION = 160


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def slugify(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    plain = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")
    return plain or "section"


def render_inline(text: str) -> str:
    text = html.escape(text, quote=True)

    def link_replace(match: re.Match) -> str:
        label, url = match.group(1), match.group(2)
        if not SAFE_URL_RE.match(url):
            raise ValueError(f"link '{url}' tidak didukung. Pakai alamat https://, alamat relatif (../contact.html), atau #bagian.")
        return f'<a href="{url}">{label}</a>'

    text = LINK_RE.sub(link_replace, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)
    return text


def render_example(lines: list[str]) -> str:
    before = after = None
    for line in lines:
        match = re.match(r"^(Before|After)\s*:\s*(.+)$", line, re.IGNORECASE)
        if not match:
            raise ValueError("setiap baris di dalam :::example harus diawali 'Before:' atau 'After:'.")
        value = match.group(2).strip()
        if match.group(1).lower() == "before":
            if before is not None:
                raise ValueError("blok :::example hanya boleh punya satu baris Before:.")
            before = value
        else:
            if after is not None:
                raise ValueError("blok :::example hanya boleh punya satu baris After:.")
            after = value
    if before is None or after is None:
        raise ValueError("blok :::example butuh satu baris 'Before:' dan satu baris 'After:'.")
    return "\n".join([
        '        <div class="post-example">',
        '          <div class="post-example-row">',
        '            <span class="post-example-tag">Before</span>',
        f'            <p class="post-example-text">{render_inline(before)}</p>',
        '          </div>',
        '          <div class="post-example-row is-after">',
        '            <span class="post-example-tag">After</span>',
        f'            <p class="post-example-text">{render_inline(after)}</p>',
        '          </div>',
        '        </div>',
    ])


def render_body(body: str) -> tuple[str, list[tuple[str, str]]]:
    lines = body.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    toc: list[tuple[str, str]] = []
    used_ids: set[str] = set()
    para: list[str] = []
    i = 0

    def new_id(text: str) -> str:
        base = slugify(text)
        candidate, n = base, 2
        while candidate in used_ids:
            candidate = f"{base}-{n}"
            n += 1
        used_ids.add(candidate)
        return candidate

    def flush_para() -> None:
        if para:
            out.append("        <p>" + render_inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            flush_para()
            i += 1
            continue

        if stripped.startswith(":::"):
            flush_para()
            if stripped[3:].strip().lower() != "example":
                raise ValueError("blok khusus yang didukung hanya :::example.")
            i += 1
            block: list[str] = []
            while i < len(lines) and lines[i].strip() != ":::":
                if lines[i].strip():
                    block.append(lines[i].strip())
                i += 1
            if i >= len(lines):
                raise ValueError("blok :::example harus ditutup dengan baris berisi ::: saja.")
            i += 1
            out.append(render_example(block))
            continue

        if stripped.startswith("### "):
            flush_para()
            out.append(f"        <h3>{render_inline(stripped[4:].strip())}</h3>")
            i += 1
            continue

        if stripped.startswith("## "):
            flush_para()
            heading = stripped[3:].strip()
            heading_id = new_id(heading)
            toc.append((heading_id, heading))
            out.append(f'        <h2 id="{heading_id}">{render_inline(heading)}</h2>')
            i += 1
            continue

        if stripped.startswith("# "):
            raise ValueError("pakai ## untuk judul bagian di isi artikel. Judul utama ditulis di kolom title.")

        if stripped.startswith("> "):
            flush_para()
            out.append(f'        <p class="post-pull">{render_inline(stripped[2:].strip())}</p>')
            i += 1
            continue

        if re.match(r"^[-*] ", stripped):
            flush_para()
            items = []
            while i < len(lines) and re.match(r"^[-*] ", lines[i].strip()):
                items.append(render_inline(lines[i].strip()[2:].strip()))
                i += 1
            out.append("        <ul>\n" + "\n".join(f"          <li>{item}</li>" for item in items) + "\n        </ul>")
            continue

        if re.match(r"^\d+[.)] ", stripped):
            flush_para()
            items = []
            while i < len(lines) and re.match(r"^\d+[.)] ", lines[i].strip()):
                items.append(render_inline(re.sub(r"^\d+[.)] ", "", lines[i].strip()).strip()))
                i += 1
            out.append("        <ol>\n" + "\n".join(f"          <li>{item}</li>" for item in items) + "\n        </ol>")
            continue

        para.append(stripped)
        i += 1

    flush_para()
    if not toc:
        raise ValueError("tambahkan minimal satu judul bagian (## ...) supaya artikel punya daftar isi.")
    return "\n\n".join(out), toc


def load_article(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n").lstrip("\ufeff")
    if not raw.startswith("---\n"):
        raise ValueError("file harus diawali blok front matter (baris pertama ---).")
    end = raw.find("\n---\n", 4)
    if end == -1:
        raise ValueError("blok front matter harus ditutup dengan baris berisi --- saja.")
    meta: dict[str, str] = {}
    for number, line in enumerate(raw[4:end].split("\n"), start=2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            raise ValueError(f"baris front matter ke-{number} harus berbentuk 'kunci: nilai'.")
        key, value = stripped.split(":", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key.strip()] = value
    body = raw[end + 5:].strip()

    for field in REQUIRED_FIELDS:
        if not meta.get(field):
            raise ValueError(f"kolom wajib '{field}' belum diisi.")
    for key, value in meta.items():
        if "[[" in value or "]]" in value:
            raise ValueError(f"kolom '{key}' masih berisi penanda template ([...]).")
    if not body:
        raise ValueError("isi artikel kosong.")
    if "[[" in body or "]]" in body:
        raise ValueError("isi artikel masih berisi penanda template ([...]).")

    slug = meta["slug"]
    if not SLUG_RE.match(slug):
        raise ValueError("slug hanya boleh huruf kecil, angka, dan tanda hubung (-), tanpa spasi. Contoh: four-content-pillars-are-enough.")
    if meta["category"] not in CATEGORIES:
        raise ValueError("category harus salah satu dari: " + ", ".join(CATEGORIES) + ".")
    if not DATE_RE.match(meta["publish_date"]):
        raise ValueError("publish_date harus berformat TAHUN-BULAN-TANGGAL, contoh 2026-12-23.")
    try:
        publish_date = dt.date.fromisoformat(meta["publish_date"])
    except ValueError:
        raise ValueError("publish_date tidak valid. Periksa bulan dan tanggalnya.") from None

    description = meta["description"]
    if len(description) > MAX_DESCRIPTION:
        raise ValueError(f"description {len(description)} karakter, melebihi {MAX_DESCRIPTION}. Ringkas supaya tidak terpotong di Google.")

    warnings: list[str] = []
    body_html, toc = render_body(body)
    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
    words = len(re.findall(r"[A-Za-z0-9']+", plain))

    if meta.get("read_time"):
        if not meta["read_time"].isdigit() or int(meta["read_time"]) < 1:
            raise ValueError("read_time harus angka bulat lebih dari 0, misalnya 7.")
        read_time = int(meta["read_time"])
    else:
        read_time = max(1, round(words / 200))

    if words < 600:
        warnings.append(f"isi artikel {words} kata. Artikel yang terlalu pendek sulit bersaing di Google.")
    if len(description) < 70:
        warnings.append(f"description {len(description)} karakter. Sekitar 120 sampai 160 karakter lebih baik.")

    title = meta["title"].strip()
    clean_title = title.rstrip(".").strip()
    seo_title = meta.get("seo_title") or clean_title
    if len(seo_title) + len(" | ConnectPlus") > 65:
        warnings.append(f"judul untuk Google {len(seo_title) + len(' | ConnectPlus')} karakter. Lebih dari 65 bisa terpotong.")

    return {
        "path": path,
        "meta": meta,
        "slug": slug,
        "title": title,
        "clean_title": clean_title,
        "seo_title": seo_title,
        "og_title": meta.get("og_title") or clean_title,
        "og_description": meta.get("og_description") or description,
        "card_title": meta.get("card_title") or clean_title,
        "description": description,
        "lede": meta["lede"],
        "excerpt": meta["excerpt"],
        "category": meta["category"],
        "publish_date": publish_date,
        "publish_date_text": f"{MONTHS[publish_date.month - 1]} {publish_date.day}, {publish_date.year}",
        "read_time": read_time,
        "words": words,
        "body_html": body_html,
        "toc": toc,
        "url": f"{SITE_URL}/insights/{slug}.html",
        "warnings": warnings,
    }


def build_article_html(a: dict) -> str:
    cat = CATEGORIES[a["category"]]
    toc_html = "\n".join(f'            <li><a href="#{hid}">{esc(text)}</a></li>' for hid, text in a["toc"])
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": a["clean_title"],
        "description": a["description"],
        "datePublished": a["publish_date"].isoformat(),
        "dateModified": a["publish_date"].isoformat(),
        "mainEntityOfPage": a["url"],
        "image": OG_IMAGE,
        "author": {"@type": "Organization", "name": "ConnectPlus", "url": f"{SITE_URL}/"},
        "publisher": {
            "@type": "Organization",
            "name": "ConnectPlus",
            "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/img/logo-light.png"},
        },
    }
    ld_json = json.dumps(ld, indent=2, ensure_ascii=False).replace("<", "\\u003c")
    page_title = f"{a['seo_title']} | ConnectPlus"
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>var d=document.documentElement;d.classList.add("js","motion");if(window.matchMedia("(prefers-reduced-motion: reduce)").matches&&!/[?&]motion=on\\b/.test(location.search))d.classList.add("reduce");setTimeout(function(){{if(!window.__cpMotion)d.classList.remove("js","motion","reduce")}},3000);</script>
<title>{esc(page_title)}</title>
<meta name="description" content="{esc(a['description'])}">
<meta property="og:type" content="article">
<link rel="canonical" href="{a['url']}">
<meta property="og:site_name" content="ConnectPlus">
<meta property="og:url" content="{a['url']}">
<meta property="og:title" content="{esc(a['og_title'])}">
<meta property="og:description" content="{esc(a['og_description'])}">
<meta property="og:image" content="{OG_IMAGE}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="ConnectPlus: Build trust. Before outreach.">
<meta name="twitter:card" content="summary_large_image">
<meta property="article:published_time" content="{a['publish_date'].isoformat()}">
<meta name="theme-color" content="#121820">
<link rel="icon" type="image/png" href="../assets/img/favicon.png?v=3">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/css/styles.css">
<script type="application/ld+json">
{ld_json}
</script>
</head>
<body class="editorial-page">
<a class="skip-link" href="#main">Skip to content</a>

<header class="site-header">
  <div class="wrap nav">
    <a class="brand" href="../index.html" aria-label="ConnectPlus home"><img src="../assets/img/logo-light.png" alt="ConnectPlus" width="141" height="30"></a>
    <nav aria-label="Primary">
      <ul class="nav-links" id="nav-links">
        <li><a href="../index.html">Home</a></li>
        <li><a href="../services.html">Services</a></li>
        <li><a href="../how-it-works.html">How It Works</a></li>
        <li><a href="../about.html">About</a></li>
        <li><a href="../insights.html" aria-current="page">Insights</a></li>
        <li><a href="../contact.html">Contact</a></li>
      </ul>
    </nav>
    <div class="nav-cta">
      <a class="btn btn--primary" href="../contact.html">Let's Talk</a>
      <button class="nav-toggle" id="nav-toggle" aria-expanded="false" aria-controls="nav-links" aria-label="Open menu">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      </button>
    </div>
  </div>
</header>

<main id="main">

  <section class="page-head">
    <div class="wrap">
      <span class="eyebrow">Insights &middot; {esc(cat['name'])}</span>
      <div class="page-head-grid">
        <h1>{esc(a['title'])}</h1>
        <div>
          <p class="lede">{esc(a['lede'])}</p>
          <div class="hero-meta">
            <span>By ConnectPlus</span>
            <span>{a['publish_date_text']}</span>
            <span>{a['read_time']} min read</span>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section class="section bg-white">
    <div class="wrap post-layout">

      <aside class="post-aside" aria-label="Article information">
        <a class="post-back" href="../insights.html">&larr; All insights</a>
        <div class="post-aside-meta">
          <span class="post-aside-label">Category</span>
          <span>{esc(cat['name'])}</span>
        </div>
        <div class="post-aside-meta">
          <span class="post-aside-label">In this article</span>
          <ul class="post-toc">
{toc_html}
          </ul>
        </div>
      </aside>

      <article class="post-body">

{a['body_html']}

        <div class="post-end">
          <span>ConnectPlus Insights &middot; {esc(cat['name'])}</span>
          <a class="post-back" href="../insights.html">&larr; All insights</a>
        </div>

      </article>
    </div>
  </section>

  <section class="section cta-band">
    <div class="wrap cta-inner">
      <div class="reveal">
        <span class="eyebrow">Go Deeper</span>
        <h2>Want This Applied to Your Business?</h2>
        <p class="lede">Principles are useful. A plan built around your market, your ICP and your team is better.</p>
      </div>
      <div class="cta-actions reveal">
        <a class="btn btn--primary" href="../contact.html">
          Let's Talk
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
        </a>
        <span class="muted">See <a href="../services.html" style="color:var(--cyan);">what we build</a>.</span>
      </div>
    </div>
  </section>

</main>

<footer class="site-footer">
  <div class="wrap">
    <div class="footer-top">
      <div class="footer-brand">
        <a class="brand" href="../index.html" aria-label="ConnectPlus home"><img src="../assets/img/logo-light.png" alt="ConnectPlus" width="141" height="30"></a>
        <p>B2B LinkedIn infrastructure. We build your presence, authority and relevant network, so your sales team starts conversations with trust already in place.</p>
        <div class="footer-tag">Build Trust. Before Outreach.</div>
      </div>
      <div class="footer-col">
        <h3>Navigate</h3>
        <ul>
          <li><a href="../index.html">Home</a></li>
          <li><a href="../services.html">Services</a></li>
          <li><a href="../how-it-works.html">How It Works</a></li>
          <li><a href="../about.html">About</a></li>
          <li><a href="../insights.html">Insights</a></li>
          <li><a href="../contact.html">Contact</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h3>Services</h3>
        <ul>
          <li><a href="../services.html#presence">Presence &amp; Branding</a></li>
          <li><a href="../services.html#content">Content System</a></li>
          <li><a href="../services.html#icp">ICP &amp; Connections</a></li>
          <li><a href="../services.html#engagement">Organic Engagement</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>&copy; <span id="year">2026</span> ConnectPlus. All rights reserved.</span>
      <span>Trust infrastructure, not sales outsourcing.</span>
    </div>
  </div>
</footer>

<script src="../assets/js/site.js" defer></script>
</body>
</html>
'''


def build_card(a: dict) -> str:
    cat = CATEGORIES[a["category"]]
    return "\n".join([
        f'        <a class="article-card reveal" href="insights/{a["slug"]}.html" data-category="{a["category"]}">',
        f'          <div class="article-thumb {cat["thumb"]}">',
        '            <div class="thumb-inner">',
        f'              <span class="t-label">{esc(cat["label"])}</span>',
        f'              <span class="t-title">{esc(a["card_title"])}</span>',
        '              <div class="thumb-bars"><i></i><i></i><i></i><i></i><i></i><i></i></div>',
        '            </div>',
        '          </div>',
        '          <div class="article-body">',
        f'            <span class="article-tag">{esc(cat["name"])}</span>',
        f'            <h3>{esc(a["clean_title"])}</h3>',
        f'            <p>{esc(a["excerpt"])}</p>',
        f'            <div class="article-meta"><span>Read article</span><span>{a["read_time"]} min read</span></div>',
        '          </div>',
        '        </a>',
    ])


def normalize_title(text: str) -> str:
    plain = html.unescape(re.sub(r"<[^>]+>", "", text))
    return re.sub(r"\s+", " ", plain).strip().rstrip(".").lower()


def add_card(index_text: str, a: dict) -> str:
    if f'href="insights/{a["slug"]}.html"' in index_text:
        return index_text
    card = build_card(a)

    target_title = normalize_title(a["title"])
    article_re = re.compile(r'[ \t]*<article class="article-card reveal" data-category="[a-z]+">.*?</article>', re.DOTALL)
    for match in article_re.finditer(index_text):
        heading = re.search(r"<h3>(.*?)</h3>", match.group(0), re.DOTALL)
        if heading and normalize_title(heading.group(1)) == target_title:
            old_thumb = re.search(r'article-thumb (thumb-[a-z])', match.group(0))
            if old_thumb:
                card = card.replace(f'<div class="article-thumb {CATEGORIES[a["category"]]["thumb"]}">', f'<div class="article-thumb {old_thumb.group(1)}">', 1)
            return index_text[:match.start()] + card + index_text[match.end():]

    lead_re = re.compile(r'<a class="article-card article-card--lead.*?</a>', re.DOTALL)
    lead = lead_re.search(index_text)
    if lead:
        return index_text[:lead.end()] + "\n\n" + card + index_text[lead.end():]

    grid_marker = '<div class="article-grid article-grid--editorial">'
    grid_at = index_text.find(grid_marker)
    if grid_at != -1:
        cut = grid_at + len(grid_marker)
        return index_text[:cut] + "\n\n" + card + index_text[cut:]

    raise ValueError("daftar artikel di insights.html tidak ditemukan.")


def add_sitemap_entry(sitemap_text: str, a: dict) -> str:
    if f"<loc>{a['url']}</loc>" in sitemap_text:
        return sitemap_text
    entry = "\n".join([
        "  <url>",
        f"    <loc>{a['url']}</loc>",
        "    <changefreq>monthly</changefreq>",
        "    <priority>0.7</priority>",
        "  </url>",
    ]) + "\n"
    contact_marker = f"  <url>\n    <loc>{SITE_URL}/contact.html</loc>"
    at = sitemap_text.find(contact_marker)
    if at == -1:
        at = sitemap_text.rfind("</urlset>")
    return sitemap_text[:at] + entry + sitemap_text[at:]


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish approved ConnectPlus Insights articles that are due.")
    parser.add_argument("--dry-run", action="store_true", help="Check and report only. Do not write files.")
    parser.add_argument("--date", help="Use this date instead of today (YYYY-MM-DD). For testing.")
    args = parser.parse_args()

    if args.date:
        if not DATE_RE.match(args.date):
            print("--date harus berformat YYYY-MM-DD.", file=sys.stderr)
            return 2
        today = dt.date.fromisoformat(args.date)
    else:
        today = dt.datetime.now(WIB).date()

    files = sorted(APPROVED_DIR.glob("*.md"))
    print(f"Tanggal acuan: {today.isoformat()} (WIB)")
    print(f"File di content/approved/: {len(files)}")
    if not files:
        print("Tidak ada artikel yang perlu diproses.")
        return 0

    errors: list[str] = []
    parsed: list[dict] = []
    for path in files:
        try:
            parsed.append(load_article(path))
        except ValueError as exc:
            errors.append(f"{path.name}: {exc}")

    slug_counts: dict[str, int] = {}
    for a in parsed:
        slug_counts[a["slug"]] = slug_counts.get(a["slug"], 0) + 1

    due: list[dict] = []
    for a in parsed:
        if slug_counts[a["slug"]] > 1:
            errors.append(f"{a['path'].name}: slug '{a['slug']}' dipakai lebih dari satu file. Beri slug yang berbeda.")
        elif a["publish_date"] > today:
            print(f"Menunggu jadwal {a['publish_date'].isoformat()}: {a['path'].name}")
        else:
            due.append(a)

    due.sort(key=lambda a: (a["publish_date"], a["slug"]))
    index_text = INSIGHTS_INDEX.read_text(encoding="utf-8")
    sitemap_text = SITEMAP.read_text(encoding="utf-8")
    published_now: list[str] = []

    for a in due:
        target = INSIGHTS_DIR / f"{a['slug']}.html"
        if target.exists():
            print(f"Sudah pernah terbit, file dipindah ke content/published/: {a['path'].name}")
            if not args.dry_run:
                PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
                a["path"].replace(PUBLISHED_DIR / a["path"].name)
            continue

        for warning in a["warnings"]:
            print(f"Peringatan ({a['path'].name}): {warning}")

        page = build_article_html(a)
        try:
            index_text = add_card(index_text, a)
        except ValueError as exc:
            errors.append(f"{a['path'].name}: {exc}")
            continue
        sitemap_text = add_sitemap_entry(sitemap_text, a)
        published_now.append(a["slug"])

        if args.dry_run:
            print(f"[uji coba] Akan diterbitkan: insights/{a['slug']}.html")
            continue

        INSIGHTS_DIR.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
        PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
        a["path"].replace(PUBLISHED_DIR / a["path"].name)
        print(f"Diterbitkan: {a['url']}")

    if published_now and not args.dry_run:
        INSIGHTS_INDEX.write_text(index_text, encoding="utf-8")
        SITEMAP.write_text(sitemap_text, encoding="utf-8")
        print(f"Selesai. {len(published_now)} artikel diterbitkan: " + ", ".join(published_now))
    elif published_now and args.dry_run:
        print("Uji coba selesai. Tidak ada file yang diubah.")
    else:
        print("Tidak ada artikel yang terbit hari ini.")

    if errors:
        print("\nAda kesalahan. File di bawah ini TIDAK diterbitkan:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
