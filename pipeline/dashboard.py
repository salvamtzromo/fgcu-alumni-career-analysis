"""Step 8: write the two dashboards as standalone pages in docs/ (served by GitHub Pages).

Each page is a template from pipeline/templates with the numbers embedded as JSON,
so it opens in any browser with no server and no sign-in.
"""
import json
import os

TEMPLATES = os.path.join(os.path.dirname(__file__), "templates")


def render(template, title, data, generated):
    with open(os.path.join(TEMPLATES, template), encoding="utf-8") as f:
        page = f.read()
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return page.replace("{{TITLE}}", title).replace("{{DATA}}", payload).replace("{{GENERATED}}", generated)


def write_dashboards(docs_dir, reach, careers, generated):
    os.makedirs(docs_dir, exist_ok=True)
    pages = {
        "reach.html": render("reach.html", "Alumni Reach Dashboard (demo)", reach, generated),
        "careers.html": render("careers.html", "Where Eagles Go After FGCU (demo)", careers, generated),
    }
    for name, html in pages.items():
        with open(os.path.join(docs_dir, name), "w", encoding="utf-8") as f:
            f.write(html)
    return list(pages)
