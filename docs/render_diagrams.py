"""Render the Mermaid diagrams in diagrams/ to PNG images in assets/.

Uses headless Microsoft Edge to draw each diagram with Mermaid, then trims the white
border with Pillow (installed with Streamlit). Run from the repo root:
    python docs/render_diagrams.py
"""

import html
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
DIAGRAMS = {"architecture": (1400, 2200), "class_diagram": (1600, 2200), "sequence_diagram": (1600, 1500)}

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<style>body {{ margin: 0; padding: 24px; background: white; }}</style></head><body>
<pre class="mermaid">{source}</pre>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<script>mermaid.initialize({{ startOnLoad: true, theme: "neutral" }});</script>
</body></html>"""


def trim(path: Path) -> None:
    """Crop the white space around the diagram, leaving a small margin."""
    image = Image.open(path).convert("RGB")
    background = Image.new("RGB", image.size, "white")
    box = ImageChops.difference(image, background).getbbox()
    if box:
        left, top, right, bottom = box
        image.crop((max(left - 20, 0), max(top - 20, 0), right + 20, bottom + 20)).save(path)


def main() -> None:
    (ROOT / "assets").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, (width, height) in DIAGRAMS.items():
            source = (ROOT / "diagrams" / f"{name}.mmd").read_text(encoding="utf-8")
            page = Path(tmp) / f"{name}.html"
            page.write_text(PAGE.format(source=html.escape(source)), encoding="utf-8")
            out = ROOT / "assets" / f"{name}.png"
            subprocess.run(
                [str(EDGE), "--headless", "--disable-gpu", "--hide-scrollbars",
                 f"--window-size={width},{height}", "--virtual-time-budget=10000",
                 f"--screenshot={out}", page.as_uri()],
                check=True, capture_output=True,
            )
            trim(out)
            print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
