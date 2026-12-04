#!/usr/bin/env python3
"""Export checklist.html to checklist.docx and checklist-md.html."""

from __future__ import annotations

import html as html_module
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
HTML = BASE / "checklist.html"
OUT_DOCX = BASE / "checklist.docx"
OUT_HTML = BASE / "checklist-md.html"
LOGO = BASE / "assets" / "brand" / "logos-bar.png"

DOWNLOAD_LINK = (
    '<a href="checklist.docx" class="download-docx" '
    'title="Download checklist (.docx)" aria-label="Download checklist (.docx)">'
    '<img src="assets/download.svg" width="24" height="24" alt=""/></a>'
)


def format_duration(total_minutes: int) -> str:
    hours, mins = divmod(total_minutes, 60)
    if hours and mins:
        return f"{hours} hr {mins} min"
    if hours:
        return f"{hours} hr"
    return f"{mins} min"


def strip_tags(fragment: str) -> str:
    text = re.sub(
        r"<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>",
        r"\2",
        fragment,
        flags=re.DOTALL,
    )
    text = re.sub(r"<[^>]+>", "", text)
    return html_module.unescape(re.sub(r"\s+", " ", text)).strip()


def parse_checklist_v2(content: str) -> list[dict]:
    main = re.search(r"<main class=\"checklist\">(.*)</main>", content, re.DOTALL)
    if not main:
        raise SystemExit("checklist main not found")
    result: list[dict] = []
    for sec in re.finditer(r"<section[^>]*>(.*?)</section>", main.group(1), re.DOTALL):
        block = sec.group(1)
        h2 = re.search(r"<h2>(.*?)</h2>", block, re.DOTALL)
        if not h2:
            continue
        title = strip_tags(h2.group(1).split("<span")[0])
        section_link = re.search(
            r'class="section-link"><a href="([^"]+)">', block
        )
        entry: dict = {
            "title": title,
            "link": section_link.group(1) if section_link else None,
            "items": [],
            "subsections": [],
        }

        def parse_items(ul_inner: str) -> list[dict]:
            items = []
            for li in re.finditer(r"<li><label>.*?</label></li>", ul_inner, re.DOTALL):
                row = li.group(0)
                est_m = re.search(r'data-estimate-min="(\d+)"', row)
                est_label = re.search(r'<span class="item-estimate">([^<]+)</span>', row)
                text_m = re.search(r'<span class="item-text">(.*?)</span>', row, re.DOTALL)
                if not est_m or not text_m:
                    continue
                items.append(
                    {
                        "text": strip_tags(text_m.group(1)),
                        "estimate_label": est_label.group(1) if est_label else "",
                        "estimate_min": int(est_m.group(1)),
                    }
                )
            return items

        chunks = re.split(r"(<h3>.*?</h3>)", block)
        first = chunks[0]
        for ul in re.finditer(r"<ul>(.*?)</ul>", first, re.DOTALL):
            entry["items"].extend(parse_items(ul.group(1)))

        i = 1
        while i < len(chunks):
            if chunks[i].startswith("<h3>"):
                sub_title = strip_tags(chunks[i])
                sub_block = chunks[i + 1] if i + 1 < len(chunks) else ""
                sub_items: list[dict] = []
                for ul in re.finditer(r"<ul>(.*?)</ul>", sub_block, re.DOTALL):
                    sub_items.extend(parse_items(ul.group(1)))
                entry["subsections"].append({"title": sub_title, "items": sub_items})
                i += 2
            else:
                i += 1

        result.append(entry)
    return result


def section_minutes(sec: dict) -> int:
    total = sum(i["estimate_min"] for i in sec["items"])
    for sub in sec["subsections"]:
        total += sum(i["estimate_min"] for i in sub["items"])
    return total


def render_docx(sections: list[dict]) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt

    total_min = sum(section_minutes(sec) for sec in sections)
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Aptos"
    style.font.size = Pt(11)

    if LOGO.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(str(LOGO), width=Inches(4.5))

    title = doc.add_heading("CX Cloud Implementation Checklist", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("CX Cloud from Genesys and Salesforce")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].bold = True

    doc.add_paragraph(
        f"Time estimates assume an experienced admin in a typical sandbox. "
        f"Full rollout: ~{format_duration(total_min)} ({total_min:,} min)."
    )

    doc.add_heading("At a glance", level=1)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Phase"
    hdr[1].text = "Tasks"
    hdr[2].text = "Est. time"
    for sec in sections:
        count = len(sec["items"]) + sum(len(s["items"]) for s in sec["subsections"])
        row = table.add_row().cells
        row[0].text = sec["title"]
        row[1].text = str(count)
        row[2].text = format_duration(section_minutes(sec))

    doc.add_page_break()

    def add_items(items: list[dict]) -> None:
        for item in items:
            para = doc.add_paragraph(style="List Bullet")
            para.text = f"☐ {item['text']} ({item['estimate_label']})"

    for sec in sections:
        doc.add_heading(
            f"{sec['title']} (~{format_duration(section_minutes(sec))})",
            level=1,
        )
        if sec["link"]:
            doc.add_paragraph(f"Guide: {sec['link']}")
        add_items(sec["items"])
        for sub in sec["subsections"]:
            sub_min = sum(i["estimate_min"] for i in sub["items"])
            doc.add_heading(f"{sub['title']} (~{format_duration(sub_min)})", level=2)
            add_items(sub["items"])

    doc.add_paragraph(
        "Generated from checklist.html — run python3 export_checklist.py to refresh."
    )
    doc.save(OUT_DOCX)


def render_html_preview(sections: list[dict]) -> str:
    total_min = sum(section_minutes(sec) for sec in sections)
    summary_rows = []
    for sec in sections:
        count = len(sec["items"]) + sum(len(s["items"]) for s in sec["subsections"])
        summary_rows.append(
            f"<tr><td>{html_module.escape(sec['title'])}</td>"
            f'<td class="num">{count}</td>'
            f'<td class="num">{html_module.escape(format_duration(section_minutes(sec)))}</td></tr>'
        )

    def text_to_html(text: str) -> str:
        def link_repl(m: re.Match[str]) -> str:
            return (
                f'<a href="{html_module.escape(m.group(2))}">'
                f"{html_module.escape(m.group(1))}</a>"
            )

        if re.search(r"\[[^\]]+\]\([^)]+\)", text):
            return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_repl, text)
        return html_module.escape(text)

    def items_table(items: list[dict]) -> str:
        body = []
        for item in items:
            body.append(
                "<tr>"
                '<td class="check">☐</td>'
                f"<td>{text_to_html(item['text'])}</td>"
                f'<td class="num"><span class="estimate-pill">'
                f"{html_module.escape(item['estimate_label'])}</span></td>"
                "</tr>"
            )
        return (
            "<table><thead><tr><th></th><th>Task</th><th class=\"num\">Est.</th></tr></thead>"
            f"<tbody>{''.join(body)}</tbody></table>"
        )

    phase_blocks = []
    for sec in sections:
        sec_min = section_minutes(sec)
        guide = ""
        if sec["link"]:
            guide = (
                f'<p class="guide-link">Guide: <a href="{html_module.escape(sec["link"])}">'
                f"{html_module.escape(sec['link'])}</a></p>"
            )
        block = (
            f'<section class="phase">'
            f"<h2>{html_module.escape(sec['title'])} "
            f'<span class="phase-badge">{html_module.escape(format_duration(sec_min))}</span></h2>'
            f"{guide}{items_table(sec['items'])}"
        )
        for sub in sec["subsections"]:
            sub_min = sum(i["estimate_min"] for i in sub["items"])
            block += (
                f'<h3 class="sub">{html_module.escape(sub["title"])} '
                f'<span class="phase-badge">{html_module.escape(format_duration(sub_min))}</span></h3>'
                f"{items_table(sub['items'])}"
            )
        block += "</section>"
        phase_blocks.append(block)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>CX Cloud Implementation Checklist</title>
<link rel="stylesheet" href="assets/markdown-doc.css"/>
</head>
<body class="md-doc">
<div class="site-brand-bar">
  <img class="partner-logos" src="assets/brand/logos-bar.png" width="364" height="134" alt="Salesforce and Genesys"/>
  <div class="brand-meta">CX Cloud · Implementation Checklist</div>
</div>
<p class="doc-nav"><a href="index.html">← Guide index</a> · <a href="checklist.html">Interactive checklist</a> · {DOWNLOAD_LINK}</p>
<header class="doc-hero">
  <h1>CX Cloud Implementation Checklist</h1>
  <p class="tagline">Orchestrate every experience with Genesys · Surface every moment in Salesforce</p>
  <p class="doc-links">
    <a href="checklist.html">Track progress</a>
    {DOWNLOAD_LINK}
  </p>
</header>
<div class="callout">
  <strong>Time estimates:</strong> Experienced admin in a typical sandbox.
  Full rollout <strong>~{html_module.escape(format_duration(total_min))}</strong> ({total_min:,} min).
</div>
<div class="summary-card">
  <h2>At a glance</h2>
  <table>
    <thead><tr><th>Phase</th><th class="num">Tasks</th><th class="num">Est. time</th></tr></thead>
    <tbody>{''.join(summary_rows)}</tbody>
  </table>
</div>
{''.join(phase_blocks)}
<footer class="site-footer">Confidential <span class="genesys-mark" aria-hidden="true"></span> CX Cloud from Genesys and Salesforce</footer>
<footer>
  <p>Printable view · {DOWNLOAD_LINK} · Regenerate with <code>python3 export_checklist.py</code></p>
</footer>
</body>
</html>
"""


def main() -> None:
    sections = parse_checklist_v2(HTML.read_text(encoding="utf-8"))
    render_docx(sections)
    OUT_HTML.write_text(render_html_preview(sections), encoding="utf-8")
    print(f"Wrote {OUT_DOCX}")
    print(f"Wrote {OUT_HTML}")


if __name__ == "__main__":
    main()