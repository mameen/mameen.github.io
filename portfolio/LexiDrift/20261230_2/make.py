"""Makes ml_round2.pdf from ml_round2.html, with the script of the first slides.

    python make.py             make the PDF
    python make.py --preview   also draw all slides in _preview.png, for a quick look (needs pymupdf and pillow)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261229"))
sys.dont_write_bytecode = True

import make as slides  # noqa: E402

slides.SOURCE, slides.PDF, slides.PREVIEW = HERE / "ml_round2.html", HERE / "ml_round2.pdf", HERE / "_preview.png"

if __name__ == "__main__":
    slides.main()
