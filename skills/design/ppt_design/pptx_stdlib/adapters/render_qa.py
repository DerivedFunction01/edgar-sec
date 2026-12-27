"""Rendered visual-QA adapter. Dependencies: soffice + pdftocairo.

Provides render(pptx, out_dir): per-slide PNG renders via PDF.
Degrades: raises AdapterUnavailable; the visual gate is then reported
unverified. The core never imports this.
"""

import shutil
import subprocess
from pathlib import Path

DEPENDENCY = {
    "name": "soffice (LibreOffice) and pdftocairo (poppler)",
    "provides": "PPTX -> PDF -> per-slide PNG renders for the visual gate",
    "degrades": "visual gate unverified; file-gate validation still runs",
}


class AdapterUnavailable(RuntimeError):
    pass


def available():
    return shutil.which("soffice") is not None and shutil.which("pdftocairo") is not None


def render(pptx, out_dir, dpi=100):
    missing = [b for b in ("soffice", "pdftocairo") if shutil.which(b) is None]
    if missing:
        raise AdapterUnavailable(
            "render_qa: missing binaries: %s; visual gate unverified."
            % ", ".join(missing))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out_dir),
         str(pptx)], capture_output=True, text=True, timeout=600)
    pdf = out_dir / (Path(pptx).stem + ".pdf")
    if proc.returncode != 0 or not pdf.exists():
        raise AdapterUnavailable("render_qa: soffice failed: %s" % proc.stderr.strip()[:200])
    proc = subprocess.run(
        ["pdftocairo", "-png", "-r", str(dpi), str(pdf), str(out_dir / "slide")],
        capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise AdapterUnavailable("render_qa: pdftocairo failed: %s" % proc.stderr.strip()[:200])
    return sorted(out_dir.glob("slide-*.png"))
