#!/usr/bin/env python3
"""Split pdftohtml output into TOC-based sections and build index.html."""

from __future__ import annotations

import html
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "implementation-guide.html"
SECTIONS_DIR = BASE / "sections"
IMAGES_IN_SECTIONS = "../assets/images"
IMAGES_AT_ROOT = "assets/images"

# Top-level sections: (slug, title, first page anchor, first page of next section)
SECTIONS = [
    ("01-overview", "Overview", 4, 5),
    (
        "02-prerequisites",
        "Pre-requisites, Limitations, and Notes",
        5,
        7,
    ),
    ("03-available-packages", "Available Packages", 7, 8),
    (
        "04-supported-deployment-models",
        "Supported Deployment Models",
        8,
        10,
    ),
    (
        "05-installation-core",
        "Installation: Core Package",
        10,
        18,
    ),
    (
        "06-installation-voice",
        "Installation: Voice Package",
        18,
        45,
    ),
    (
        "07-digital-ai-messaging",
        "Configuring Genesys Cloud Messaging as an Experience Object in Salesforce",
        45,
        65,
    ),
    (
        "08-voice-transcription",
        "Configuring Voice Transcription",
        65,
        68,
    ),
    ("09-appendix", "Appendix", 68, 73),
]

PAGE_RE = re.compile(
    r"(<!-- Page (\d+) -->\s*<a name=\"(\d+)\"></a>)(.*?)(?=<!-- Page \d+ -->|<hr/>)",
    re.DOTALL,
)
def slug_for_anchor(anchor: int) -> str:
    for slug, _title, start, end in SECTIONS:
        if start <= anchor < end:
            return slug
    if anchor >= SECTIONS[-1][2]:
        return SECTIONS[-1][0]
    return SECTIONS[0][0]


def rewrite_links(text: str, current_slug: str | None = None) -> str:
    def sub_href(m: re.Match[str]) -> str:
        anchor = int(m.group(1))
        slug = slug_for_anchor(anchor)
        if current_slug and slug == current_slug:
            return f'href="#{anchor}"'
        if current_slug:
            return f'href="{slug}.html#{anchor}"'
        return f'href="sections/{slug}.html#{anchor}"'

    text = re.sub(
        r'href="implementation-guide\.html#(\d+)"',
        sub_href,
        text,
    )
    image_dir = IMAGES_IN_SECTIONS if current_slug else IMAGES_AT_ROOT
    text = re.sub(
        r'src="(?:\.\./)?(?:assets/)?(?:images/)?implementation-guide(\d{3})\.png"',
        rf'src="{image_dir}/implementation-guide\1.png"',
        text,
    )
    return text


def parse_pages(content: str) -> dict[int, str]:
    # Trim document outline and trailing junk
    main = content.split("<hr/>")[0]
    pages: dict[int, str] = {}
    for m in PAGE_RE.finditer(main):
        page_n = int(m.group(2))
        block = m.group(1) + m.group(4)
        pages[page_n] = block.rstrip()
    return pages


def collect_styles(pages_html: str) -> str:
    styles = re.findall(r"<style type=\"text/css\">.*?</style>", pages_html, re.DOTALL)
    seen: set[str] = set()
    unique: list[str] = []
    for s in styles:
        if s not in seen:
            seen.add(s)
            unique.append(s)
    return "\n".join(unique)


def section_shell(title: str, body: str, nav_prev: str | None, nav_next: str | None) -> str:
    nav_parts = ['<nav class="section-nav">', '<a href="../index.html">Index</a>']
    if nav_prev:
        nav_parts.append(f' <span class="sep">|</span> <a href="{nav_prev}">Previous</a>')
    if nav_next:
        nav_parts.append(f' <span class="sep">|</span> <a href="{nav_next}">Next</a>')
    nav_parts.append(
        ' <span class="sep">|</span> <a href="../implementation-guide.html">Full document</a>'
    )
    nav_parts.append("</nav>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{html.escape(title)} — CX Cloud Implementation Guide</title>
<link rel="stylesheet" href="../assets/brand.css"/>
<link rel="stylesheet" href="sections-bg.css"/>
</head>
<body class="section-page">
<div class="site-brand-bar">
  <img class="partner-logos" src="../assets/brand/logos-bar.png" width="364" height="134" alt="Salesforce and Genesys"/>
  <div class="brand-meta">CX Cloud · Implementation Guide</div>
</div>
<header class="page-header">
  <h1>{html.escape(title)}</h1>
  {''.join(nav_parts)}
</header>
<main class="pdf-pages">
{body}
</main>
<footer class="page-footer">
  {''.join(nav_parts)}
</footer>
<footer class="site-footer">Confidential <span class="genesys-mark" aria-hidden="true"></span> CX Cloud from Genesys and Salesforce</footer>
</body>
</html>
"""


def build_index() -> str:
    section_links = "\n".join(
        f'    <li><a href="sections/{slug}.html"><strong>{html.escape(title)}</strong></a></li>'
        for slug, title, _s, _e in SECTIONS
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>CX Cloud from Genesys and Salesforce — Implementation Guide</title>
<link rel="stylesheet" href="assets/brand.css"/>
</head>
<body class="index-page">
<div class="site-brand-bar">
  <img class="partner-logos" src="assets/brand/logos-bar.png" width="364" height="134" alt="Salesforce and Genesys"/>
  <div class="brand-meta">CX Cloud · Implementation Guide</div>
</div>

<header class="index-hero deck-hero">
  <div class="deck-hero-copy">
    <p class="eyebrow">Implementation Guide</p>
    <h1>CX Cloud from Genesys and Salesforce</h1>
    <p class="deck-tagline">Orchestrate every experience with Genesys.</p>
    <p class="deck-tagline">Surface every moment in Salesforce.</p>
    <p class="subtitle">Choose a section below to open the implementation guide.</p>
  </div>
  <figure class="deck-hero-photo">
    <img src="assets/brand/hero-photo.jpg" width="760" height="740" alt="Team collaborating with CX Cloud"/>
  </figure>
</header>

<section class="quick-links">
  <p class="checklist-promo"><a href="checklist.html"><strong>Implementation checklist</strong></a> — track progress in your browser. <a href="checklist-md.html">Printable view</a> · <a href="checklist.docx" class="download-docx" title="Download checklist (.docx)" aria-label="Download checklist (.docx)"><img src="assets/download.svg" width="24" height="24" alt=""/></a></p>
  <h2>Sections</h2>
  <ol class="section-list">
{section_links}
  </ol>
</section>

<p class="full-doc"><a href="implementation-guide.html">Open complete single-file version</a></p>
<footer class="site-footer">Confidential <span class="genesys-mark" aria-hidden="true"></span> CX Cloud from Genesys and Salesforce</footer>
</body>
</html>
"""


def main() -> None:
    content = SOURCE.read_text(encoding="utf-8")
    pages = parse_pages(content)

    SECTIONS_DIR.mkdir(exist_ok=True)
    (BASE / "assets").mkdir(exist_ok=True)

    slugs = [s[0] for s in SECTIONS]
    for i, (slug, title, start, end) in enumerate(SECTIONS):
        chunk_parts = []
        for p in range(start, end):
            if p in pages:
                chunk_parts.append(rewrite_links(pages[p], slug))
        if not chunk_parts:
            continue
        pages_html = "\n".join(chunk_parts)
        styles = collect_styles(pages_html)
        body = styles + "\n" + pages_html
        prev_slug = f"{slugs[i - 1]}.html" if i > 0 else None
        next_slug = f"{slugs[i + 1]}.html" if i + 1 < len(slugs) else None
        out = section_shell(title, body, prev_slug, next_slug)
        (SECTIONS_DIR / f"{slug}.html").write_text(out, encoding="utf-8")

    index_html = build_index()
    (BASE / "index.html").write_text(index_html, encoding="utf-8")
    print(f"Wrote index.html and {len(SECTIONS)} section files under {SECTIONS_DIR}")


if __name__ == "__main__":
    main()