"""Render docs/summary.html to docs/Water4Life_one_page_summary.pdf.

    python docs/build_summary.py --repo https://github.com/<you>/water4life
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

here = Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("--repo", required=True)
a = ap.parse_args()
html = (here / "summary.html").read_text().replace("{{REPO_URL}}", a.repo)
tmp = here / "_summary_render.html"
tmp.write_text(html)
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto(tmp.resolve().as_uri())
    page.wait_for_load_state("networkidle")
    page.pdf(path=str(here / "Water4Life_one_page_summary.pdf"), format="Letter", print_background=True,
             margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
    b.close()
tmp.unlink()
print("wrote", here / "Water4Life_one_page_summary.pdf")
