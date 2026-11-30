"""Add the optional tutor and the offline self-checks to the rendered book."""
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from practice import browser_script
from course_index import build

HERE = Path(__file__).resolve().parent


def asset(name):
    if name == "practice.js":
        return browser_script()
    return (HERE / name).read_text()


def inline_exercises(site):
    """Use the exact passage IDs exported to Lambda for examples sharing a heading."""
    index = site / "assets/course-search-index.js"
    if not index.is_file():
        return {}
    raw = index.read_text().strip().removeprefix("window.courseSearchIndex=").removesuffix(";")
    result = {}
    for key, record in build(json.loads(raw)).items():
        if key == record["href"]:
            continue
        page, _, anchor = record["href"].partition("#")
        label = record["title"].split(" · ", 1)[0]
        headings = result.setdefault(page, {}).setdefault(anchor, {})
        # A repeated label inside one heading has no unique DOM-to-index match.
        headings[label] = None if label in headings else key.split("::")[-1]
    return result


def add_widget(document, prefix, endpoint, with_practice=False, page=None, exercises=None):
    document = re.sub(r'<(?:script|link) data-course-ask [^>]*>(?:</script>)?\n?', '', document)
    if 'data-course-search' not in document or not (with_practice or page):
        return document
    if endpoint and (urlsplit(endpoint).scheme != "https" or not urlsplit(endpoint).netloc):
        raise ValueError("COURSE_ASK_ENDPOINT must be the HTTPS /ask endpoint from the deployed stack.")
    files = ["widget.css"]
    if endpoint:
        files.append("widget.js")
    files.append("practice.js")
    tags = []
    for file in files:
        version = hashlib.sha256(asset(file).encode()).hexdigest()[:12]
        url = prefix + "assets/ask-notes/" + file + "?v=" + version
        if file.endswith(".js"):
            markers = ""
            if file == "practice.js" and exercises:
                encoded = html.escape(json.dumps(exercises, separators=(",", ":")), quote=True)
                markers = f' data-exercises="{encoded}"'
            tags.append(f'<script data-course-ask defer src="{url}" data-endpoint="{html.escape(endpoint, quote=True)}" '
                        f'data-page="{html.escape(page or "lectures/related-rates.html", quote=True)}" data-root="{prefix}" '
                        f'data-mode="aws"{markers}></script>')
        else:
            tags.append(f'<link data-course-ask rel="stylesheet" href="{url}">')
    return document.replace("</head>", "\n".join(tags) + "\n</head>", 1)


def install(site, endpoint):
    exercises = inline_exercises(site) if endpoint else {}
    lecture = site / "lectures/related-rates.html"
    target = site / "assets/ask-notes"
    if endpoint or lecture.exists():
        target.mkdir(parents=True, exist_ok=True)
        files = ["widget.css"]
        if endpoint:
            files.append("widget.js")
        files.append("practice.js")
        for name in files:
            (target / name).write_text(asset(name))
    for folder in (site, site / "lectures", site / "supplements"):
        for page in folder.glob("*.html"):
            document = page.read_text()
            path = page.relative_to(site).as_posix()
            updated = add_widget(document, "./" if folder == site else "../", endpoint,
                                 page == lecture, path, exercises.get(path))
            if updated != document:
                page.write_text(updated)


if __name__ == "__main__":
    import os
    import sys
    config = HERE / "pilot-endpoint.txt"
    published = config.read_text().strip() if config.exists() else ""
    endpoint = os.environ.get("COURSE_ASK_ENDPOINT") or published
    if os.environ.get("COURSE_ASK_BILLING_MODE", "metered") != "metered":
        endpoint = ""
    install(Path(sys.argv[1]), endpoint)
