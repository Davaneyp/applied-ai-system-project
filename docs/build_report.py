"""Build docs/Solution_Design_Report.pdf from report_template.html.

Inserts the Mermaid sources from diagrams/ and the demo video link into the template,
then prints the page to PDF with headless Microsoft Edge (which renders the diagrams).

Run from the repo root: python docs/build_report.py
"""

import html
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

# Link to the recorded demo. Leave empty until the video is uploaded.
VIDEO_URL = "https://youtu.be/vCymnEVQlwQ"

DIAGRAMS = {
    "{{ARCH}}": "architecture.mmd",
    "{{CLASS}}": "class_diagram.mmd",
    "{{SEQ}}": "sequence_diagram.mmd",
}


def video_cell() -> str:
    if not VIDEO_URL:
        return "Not yet recorded; see the README Demo section"
    url = html.escape(VIDEO_URL)
    return f'<a href="{url}">{url}</a>'


def main() -> None:
    page = (DOCS / "report_template.html").read_text(encoding="utf-8")
    for placeholder, name in DIAGRAMS.items():
        source = (ROOT / "diagrams" / name).read_text(encoding="utf-8")
        page = page.replace(placeholder, html.escape(source))
    page = page.replace("{{VIDEO}}", video_cell())

    built = DOCS / "_report_built.html"
    built.write_text(page, encoding="utf-8")
    pdf = DOCS / "Solution_Design_Report.pdf"
    try:
        subprocess.run(
            [
                str(EDGE),
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--virtual-time-budget=15000",
                f"--print-to-pdf={pdf}",
                built.as_uri(),
            ],
            check=True,
        )
    finally:
        built.unlink(missing_ok=True)
    print(f"Wrote {pdf}")


if __name__ == "__main__":
    main()
