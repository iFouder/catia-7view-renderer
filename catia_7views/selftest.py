"""Offline self-test for the output pipeline (no CATIA required)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from .image import make_contact_sheet
from .views import VIEWS


def _synthetic_view(index: int, view) -> Image.Image:
    image = Image.new("RGB", (720, 480), "white")
    draw = ImageDraw.Draw(image)
    colors = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b", "#17becf"]
    color = colors[index % len(colors)]
    # Different simple silhouettes per view, enough to verify framing/crops.
    if index % 3 == 0:
        draw.rectangle([(120, 120), (600, 360)], fill=color)
    elif index % 3 == 1:
        draw.polygon([(120, 360), (360, 100), (600, 360)], fill=color)
    else:
        draw.ellipse([(150, 120), (570, 380)], fill=color)
    draw.rectangle([0, 0, 719, 35], fill=(20, 20, 20))
    draw.text((20, 8), f"{index + 1}: {view.label}", fill="white")
    return image


def run_selftest(output_dir: str | Path) -> list[Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for index, view in enumerate(VIEWS):
        image = _synthetic_view(index, view)
        path = output_dir / view.filename
        image.save(path, format="PNG")
        items.append(
            {
                "path": str(path),
                "label": view.label,
                "filename": view.filename,
                "key": view.key,
            }
        )
    contact = make_contact_sheet(items, output_dir / "_contact_sheet.png", "self-test")
    return [output_dir / view.filename for view in VIEWS] + [contact]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="catia-7views-selftest")
    parser.add_argument("output", nargs="?", default="catia-7views-selftest-output")
    args = parser.parse_args(argv)
    paths = run_selftest(args.output)
    print(f"Wrote {len(paths)} files to {Path(args.output).resolve()}")
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
