"""Makes intro.pdf from intro.html, with Edge or Chrome.

    python make.py             make the PDF
    python make.py --preview   also draw all slides in _preview.png, for a quick look (needs pymupdf and pillow)

Stops when a slide holds more than fits on it.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "intro.html"
PDF = HERE / "intro.pdf"
PREVIEW = HERE / "_preview.png"


def find_browser() -> str:
    folders = [os.environ.get(name, "") for name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    programs = ["Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"]
    for program in programs:
        for folder in filter(None, folders):
            if (path := Path(folder, program)).is_file():
                return str(path)
    for name in ("microsoft-edge", "google-chrome", "chromium"):
        if path := shutil.which(name):
            return path
    sys.exit("No Edge or Chrome found.")


def run(browser: str, *options: str) -> str:
    # A profile of its own, so an open browser does not get in the way.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        command = [browser, "--headless", "--window-size=1080,1350", f"--user-data-dir={profile}", *options, SOURCE.as_uri()]
        done = subprocess.run(command, capture_output=True, timeout=60)
    return done.stdout.decode("utf-8", "replace")


def preview() -> None:
    import pymupdf
    from PIL import Image

    with pymupdf.open(PDF) as pdf:
        pages = [page.get_pixmap(dpi=48) for page in pdf]
    width, height = pages[0].width + 10, pages[0].height + 10
    sheet = Image.new("RGB", (4 * width, -(-len(pages) // 4) * height), "grey")
    for i, page in enumerate(pages):
        picture = Image.frombytes("RGB", (page.width, page.height), page.samples)
        sheet.paste(picture, (i % 4 * width, i // 4 * height))
    sheet.save(PREVIEW)
    print(f"Wrote {PREVIEW}")


def main() -> None:
    options = argparse.ArgumentParser(description="Makes intro.pdf from intro.html.")
    options.add_argument("--preview", action="store_true", help="also draw all slides in one picture")
    options = options.parse_args()

    browser = find_browser()
    found = re.search(r'data-too-full="([\d ]*)"', run(browser, "--dump-dom"))
    if not found:
        sys.exit("The browser could not read intro.html.")
    if found[1]:
        sys.exit(f"Too much on slide {found[1]}. Shorten it, then try again.")

    # A failed run must not leave the old PDF looking like a new one.
    new = PDF.with_name("_new.pdf")
    run(browser, "--no-pdf-header-footer", f"--print-to-pdf={new}")
    if not new.is_file():
        sys.exit("The browser made no PDF.")
    new.replace(PDF)
    print(f"Wrote {PDF}")
    if options.preview:
        preview()


if __name__ == "__main__":
    main()
