r"""Build a general public CV, bilingual PDFs and eight specialist application PDFs.

Edit assets/data/cv.json, then run: .venv\Scripts\python scripts/build_cv.py
The source contains verified CV information only. Unknown metrics and project
URLs must be supplied by the CV owner before being added.
"""

from __future__ import annotations

import json
import shutil
from copy import deepcopy
from html import escape
from pathlib import Path

import pymupdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "assets/data/cv.json").read_text(encoding="utf-8"))
INK = colors.HexColor("#22343e")
ACCENT = colors.HexColor("#315b68")
MUTED = colors.HexColor("#52626d")


def pdf_filename(role: str, language: str) -> str:
    return f"Franco_Spadoni_{role.replace('-', '_')}_{language.upper()}.pdf"


def html_bullets(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def html_section(title: str, content: str, compact: bool = False) -> str:
    css = ' class="compact-section"' if compact else ""
    return f"<section{css}><h2>{escape(title)}</h2>{content}</section>"


def resume_html(language: str, role: str) -> str:
    person = DATA["person"]
    copy = DATA["languages"][language]
    labels = copy["labels"]
    profile = copy["profiles"][role]
    linkedin = person["linkedin"].replace("https://www.", "").rstrip("/")
    result = f'''<header class="resume-header">
      <h1>{escape(person['name'])}</h1>
      <p class="target-title">{escape(profile['title'])}</p>
      <p class="contact">{escape(person['location'])}<br>
      <a href="mailto:{escape(person['email'])}">{escape(person['email'])}</a> |
      <a href="tel:{escape(person['phoneHref'])}">{escape(person['phone'])}</a><br>
      <a href="{escape(person['linkedin'])}" target="_blank" rel="noopener noreferrer">{escape(linkedin)}</a></p>
    </header>'''
    result += html_section(labels["summary"], f"<p>{escape(profile['summary'])}</p>")
    result += html_section(labels["skills"], "".join(
        f'<p class="skill"><strong>{escape(skill["label"])}:</strong> {escape(skill["text"])}</p>'
        for skill in profile["skills"]
    ))
    job = f'<h3>{escape(copy["jobTitle"])}</h3><p class="job-line">Deloitte | 2022 - {escape(labels["present"])}</p>'
    job += html_bullets([copy["experience"][key] for key in profile["experienceOrder"]])
    result += html_section(labels["experience"], job)
    projects = []
    for selection in profile["projects"]:
        project = copy["projects"][selection["id"]]
        links = " | ".join(
            f'<a href="{escape(link["url"])}" target="_blank" rel="noopener noreferrer">{escape(link["label"])}</a>'
            for link in project.get("links", [])
        )
        project_html = f'<article class="project"><h3>{escape(project["title"])}</h3><p class="stack">{escape(project["stack"])}</p>'
        if links:
            project_html += f'<p class="stack">{links}</p>'
        project_html += html_bullets([project["bullets"][key] for key in selection["bullets"]]) + "</article>"
        projects.append(project_html)
    result += html_section(labels["projects"], "".join(projects))
    result += html_section(labels["education"], "".join(
        f'<p class="education-item"><strong>{escape(item["title"])}</strong><span>{escape(item["institution"])} | {item["year"]} | {escape(labels["completed"])}</span></p>'
        for item in sorted(copy["education"], key=lambda item: int(item["year"]), reverse=True)
    ))
    for label, key in [("certifications", "certifications"), ("languages", "spokenLanguages"), ("additional", "additional")]:
        result += html_section(labels[label], f"<p>{escape(copy[key])}</p>", compact=True)
    return result


def build_html(language: str, path: Path, prefix: str) -> None:
    copy = DATA["languages"][language]
    labels = copy["labels"]
    role = DATA["publicRole"]
    profile = copy["profiles"][role]
    # Publish only the general profile. Specialist CVs remain local application files.
    public_data = {"person": DATA["person"], "publicRole": role, "languages": {}}
    for key, localized in DATA["languages"].items():
        public_copy = deepcopy(localized)
        public_copy["profiles"] = {role: public_copy["profiles"][role]}
        public_copy["labels"].pop("roleSelector", None)
        public_data["languages"][key] = public_copy
    embedded = json.dumps(public_data, ensure_ascii=False).replace("<", "\\u003c")
    language_buttons = "".join(
        f'<button class="language-button" type="button" data-language="{key}" aria-pressed="{str(key == language).lower()}" lang="{key}" aria-label="{label}">{key.upper()}</button>'
        for key, label in [("en", "English"), ("es", "Español")]
    )
    other_language = "es" if language == "en" else "en"
    other_label = "Ver en español" if language == "en" else "View in English"
    other_path = "es/" if language == "en" else "../"
    markup = f'''<!DOCTYPE html>
<html lang="{'es-AR' if language == 'es' else 'en'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Franco Spadoni - {escape(profile['title'])}</title>
  <meta name="description" content="{escape(profile['summary'])}">
  <link rel="stylesheet" href="{prefix}assets/css/cv.css">
  <script src="{prefix}assets/js/cv.js" defer></script>
</head>
<body>
  <a id="skip-link" class="skip-link" href="#cv">{escape(labels['skip'])}</a>
  <nav class="toolbar" aria-label="CV">
    <div class="language-control">
      <span id="language-label" class="control-label">{escape(labels['languageSelector'])}</span>
      <div class="languages" role="group" aria-labelledby="language-label">{language_buttons}</div>
    </div>
    <a id="pdf-download" class="download" data-prefix="{prefix}" href="{prefix}PDFs/{pdf_filename(role, language)}" download="{pdf_filename(role, language)}" title="{escape(labels['pdfNote'])}">{escape(labels['download'])}</a>
  </nav>
  <noscript><p><a href="{other_path}" lang="{other_language}">{other_label}</a></p></noscript>
  <main id="cv" class="resume" tabindex="-1">{resume_html(language, role)}</main>
  <footer id="page-footer" class="page-footer">{escape(labels['footer'])}</footer>
  <script id="cv-data" type="application/json">{embedded}</script>
</body>
</html>
'''
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markup, encoding="utf-8")


def styles() -> dict[str, ParagraphStyle]:
    base = ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=12.5,
                          textColor=INK, alignment=TA_LEFT, spaceAfter=3)
    return {
        "body": base,
        "name": ParagraphStyle("name", parent=base, fontName="Helvetica-Bold", fontSize=23, leading=26, spaceAfter=4),
        "title": ParagraphStyle("title", parent=base, fontName="Helvetica-Bold", fontSize=11.3, leading=14, textColor=ACCENT, spaceAfter=5),
        "contact": ParagraphStyle("contact", parent=base, fontSize=9, leading=11, spaceAfter=1),
        "section": ParagraphStyle("section", parent=base, fontName="Helvetica-Bold", fontSize=10.2, leading=12.7, textColor=ACCENT, spaceBefore=7, spaceAfter=4, keepWithNext=True),
        "heading": ParagraphStyle("heading", parent=base, fontName="Helvetica-Bold", fontSize=10, leading=12.5, spaceAfter=2, keepWithNext=True),
        "muted": ParagraphStyle("muted", parent=base, fontSize=9, leading=11, textColor=MUTED, spaceAfter=3, keepWithNext=True),
        "bullet": ParagraphStyle("bullet", parent=base, leftIndent=9, firstLineIndent=-9, spaceAfter=3),
        "education": ParagraphStyle("education", parent=base, fontSize=9.4, leading=11.5, spaceAfter=4),
    }


def build_pdf(language: str, role: str, destination: Path) -> None:
    copy = DATA["languages"][language]
    labels = copy["labels"]
    person = DATA["person"]
    profile = copy["profiles"][role]
    style = styles()
    story = []

    def para(text: str, kind: str = "body", raw: bool = False) -> Paragraph:
        return Paragraph(text if raw else escape(text), style[kind])

    def add(text: str, kind: str = "body", raw: bool = False) -> None:
        story.append(para(text, kind, raw))

    def section(key: str) -> None:
        add(labels[key].upper(), "section")

    add(person["name"], "name")
    add(profile["title"], "title")
    add(person["location"], "contact")
    add(f'<link href="mailto:{escape(person["email"])}">{escape(person["email"])}</link> | '
        f'<link href="tel:{person["phoneHref"]}">{escape(person["phone"])}</link>', "contact", raw=True)
    linkedin = person["linkedin"].replace("https://www.", "").rstrip("/")
    add(f'<link href="{escape(person["linkedin"])}">{escape(linkedin)}</link>', "contact", raw=True)
    section("summary")
    add(profile["summary"])
    section("skills")
    for skill in profile["skills"]:
        add(f'<b>{escape(skill["label"])}:</b> {escape(skill["text"])}', raw=True)
    section("experience")
    add(copy["jobTitle"], "heading")
    add(f'Deloitte | 2022 - {labels["present"]}', "muted")
    for key in profile["experienceOrder"]:
        add("- " + copy["experience"][key], "bullet")
    section("projects")
    for selection in profile["projects"]:
        project = copy["projects"][selection["id"]]
        group = [para(project["title"], "heading"), para(project["stack"], "muted")]
        for link in project.get("links", []):
            group.append(para(f'<link href="{escape(link["url"])}">{escape(link["label"])}: {escape(link["url"])}</link>', "muted", raw=True))
        group.extend(para("- " + project["bullets"][key], "bullet") for key in selection["bullets"])
        story.append(KeepTogether(group))
    section("education")
    for item in sorted(copy["education"], key=lambda item: int(item["year"]), reverse=True):
        add(f'<b>{escape(item["title"])}</b> | {escape(item["institution"])} | {item["year"]}', "education", raw=True)
    section("certifications")
    add(copy["certifications"])
    section("languages")
    add(copy["spokenLanguages"])
    add(copy["additional"])

    document = SimpleDocTemplate(str(destination), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                                 topMargin=12 * mm, bottomMargin=12 * mm, title=f'{person["name"]} - {profile["title"]}',
                                 author=person["name"], subject=f'{role} CV ({language.upper()})',
                                 pageCompression=1, invariant=1)
    document.build(story)


def verify_pdf(path: Path, language: str, role: str) -> dict:
    copy = DATA["languages"][language]
    profile = copy["profiles"][role]
    with pymupdf.open(path) as document:
        assert len(document) == 1, f"Expected a readable single page: {path.name} ({len(document)} pages)"
        page = document[0]
        text = page.get_text(sort=False)
        assert abs(page.rect.width - A4[0]) < 1 and abs(page.rect.height - A4[1]) < 1
        assert text.startswith(DATA["person"]["name"]), f"Name must be first: {path.name}"
        assert DATA["person"]["email"] in text
        assert profile["title"] in text
        assert "\ufffd" not in text, f"Invalid glyphs: {path.name}"
        assert "Download PDF" not in text and "Descargar PDF" not in text
        cursor = 0
        for key in ["summary", "skills", "experience", "projects", "education", "certifications", "languages"]:
            cursor = text.index(copy["labels"][key].upper(), cursor) + 1
        normalized = " ".join(text.split())
        for key in profile["experienceOrder"]:
            assert copy["experience"][key] in normalized, f"Missing experience: {key}"
        for selection in profile["projects"]:
            for key in selection["bullets"]:
                assert copy["projects"][selection["id"]]["bullets"][key] in normalized, f"Missing project bullet: {key}"
        for word in page.get_text("words"):
            assert word[0] >= 30 and word[1] >= 25 and word[2] <= A4[0] - 25 and word[3] <= A4[1] - 25, f"Text outside safe margins: {path.name}"
        assert any(link.get("uri") == DATA["person"]["linkedin"] for link in page.get_links())
        preview = ROOT / "tmp" / "pdfs" / "previews" / (path.stem + ".png")
        preview.parent.mkdir(parents=True, exist_ok=True)
        page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(preview)
        return {"file": path.name, "language": language, "role": role, "pages": len(document), "words": len(text.split()), "bytes": path.stat().st_size}


def main() -> None:
    stage = ROOT / "tmp" / "pdfs" / "build"
    stage.mkdir(parents=True, exist_ok=True)
    reports = []
    for language in DATA["languages"]:
        for role in [DATA["publicRole"], *DATA["roleOrder"]]:
            path = stage / pdf_filename(role, language)
            build_pdf(language, role, path)
            reports.append(verify_pdf(path, language, role))
    # Only replace downloadable files after every variant has passed validation.
    destination = ROOT / "PDFs"
    destination.mkdir(exist_ok=True)
    for report in reports:
        shutil.copyfile(stage / report["file"], destination / report["file"])
    for language, name in [("en", "pdfCV.pdf"), ("es", "pdfCV-ES.pdf")]:
        shutil.copyfile(stage / pdf_filename(DATA["publicRole"], language), destination / name)
    build_html("en", ROOT / "index.html", "")
    build_html("es", ROOT / "es" / "index.html", "../")
    # GitHub Pages publishes /docs only, with a deliberately limited file list.
    public = ROOT / "docs"
    public.mkdir(exist_ok=True)
    build_html("en", public / "index.html", "")
    build_html("es", public / "es" / "index.html", "../")
    for relative in ["assets/css/cv.css", "assets/js/cv.js", "cv-es.html"]:
        output = public / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, output)
    (public / "PDFs").mkdir(exist_ok=True)
    for language in DATA["languages"]:
        filename = pdf_filename(DATA["publicRole"], language)
        shutil.copyfile(destination / filename, public / "PDFs" / filename)
    for name in ["pdfCV.pdf", "pdfCV-ES.pdf"]:
        shutil.copyfile(destination / name, public / "PDFs" / name)
    (public / ".nojekyll").write_text("", encoding="utf-8")
    (ROOT / "tmp" / "pdfs" / "verification.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
