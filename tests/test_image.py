from pathlib import Path

from PIL import Image

from catia_7views.image import convert_bmp_to_png, make_contact_sheet, nonwhite_bbox
from catia_7views.views import VIEWS


def test_convert_bmp_to_png(tmp_path: Path):
    bmp = tmp_path / "in.bmp"
    png = tmp_path / "out.png"
    image = Image.new("RGB", (20, 10), (0, 0, 0))
    image.save(bmp, format="BMP")
    convert_bmp_to_png(bmp, png)
    with Image.open(png) as result:
        assert result.mode == "RGB"
        assert result.getpixel((0, 0)) == (0, 0, 0)


def test_nonwhite_bbox(tmp_path: Path):
    white = tmp_path / "white.png"
    Image.new("RGB", (40, 30), "white").save(white)
    assert nonwhite_bbox(white) is None

    marked = tmp_path / "marked.png"
    image = Image.new("RGB", (40, 30), "white")
    image.paste("red", (5, 4, 15, 14))
    image.save(marked)
    assert nonwhite_bbox(marked) == (5, 4, 15, 14)


def test_contact_sheet_contains_all_views(tmp_path: Path):
    items = []
    for index, view in enumerate(VIEWS):
        path = tmp_path / view.filename
        image = Image.new("RGB", (300, 200), "white")
        image.paste("red" if index == 0 else "gray", (0, 0, 100, 100))
        image.save(path)
        items.append(
            {
                "path": str(path),
                "label": view.label,
                "filename": view.filename,
                "key": view.key,
            }
        )
    out = tmp_path / "_contact_sheet.png"
    make_contact_sheet(items, out, "test")
    with Image.open(out) as sheet:
        assert sheet.width > 1000
        assert sheet.height > 1000
        assert sheet.getpixel((0, 0)) == (255, 255, 255)
