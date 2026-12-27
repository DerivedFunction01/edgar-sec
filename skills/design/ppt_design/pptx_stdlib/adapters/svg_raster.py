"""SVG rasterization adapter. Dependency: ffmpeg binary (librsvg).
Provides rasterize(svg_path, png_path, width): PNG fallback generation.
Degrades: raises AdapterUnavailable; callers fall back to a pre-rasterized
PNG beside the SVG or mark the diagram picture-less. The core never imports this.
"""

import shutil
import subprocess
from pathlib import Path

DEPENDENCY = {
    "name": "ffmpeg (with librsvg decoder)",
    "provides": "SVG -> PNG rasterization for picture fallbacks",
    "degrades": "pre-rasterized PNGs beside the SVGs are used; diagrams "
                "with neither render without a picture",
}


class AdapterUnavailable(RuntimeError):
    pass


def available():
    return shutil.which("ffmpeg") is not None


def rasterize(svg_path, png_path, width=1024):
    if not available():
        raise AdapterUnavailable(
            "svg_raster: ffmpeg not on PATH; cannot rasterize %s. "
            "Install ffmpeg or supply a pre-rasterized PNG beside the SVG."
            % svg_path)
    png_path = Path(png_path)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(svg_path),
         "-vf", "scale=%d:-2" % width, "-frames:v", "1", str(png_path)],
        capture_output=True, text=True)
    if proc.returncode != 0 or not png_path.exists():
        raise AdapterUnavailable(
            "svg_raster: ffmpeg failed on %s: %s" % (svg_path, proc.stderr.strip()[:200]))
    return png_path
