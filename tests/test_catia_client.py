from pathlib import Path

from catia_7views.catia_client import CATIAClient
from catia_7views.models import RenderOptions
from catia_7views.views import VIEWS, resolve_camera


class FakeViewpoint:
    def __init__(self, name: str = "current") -> None:
        self.name = name
        self.ProjectionMode = None


class FakeCamera:
    def __init__(self, name: str) -> None:
        self.name = name
        self.Viewpoint3D = FakeViewpoint(name)


class FakeCameras:
    def __init__(self) -> None:
        self.by_name = {
            "* iso": FakeCamera("* iso"),
            "* front": FakeCamera("* front"),
            "* back": FakeCamera("* back"),
            "* left": FakeCamera("* left"),
            "* right": FakeCamera("* right"),
            "* top": FakeCamera("* top"),
            "* bottom": FakeCamera("* bottom"),
        }
        self.list = list(self.by_name.values())

    def Item(self, key):
        if isinstance(key, int):
            return self.list[key - 1]
        if key in self.by_name:
            return self.by_name[key]
        raise KeyError(key)


class FakeSelection:
    def __init__(self) -> None:
        self.cleared = False

    def Clear(self) -> None:
        self.cleared = True


class FakeDoc:
    def __init__(self) -> None:
        self.Cameras = FakeCameras()
        self.Selection = FakeSelection()
        self.Product = None
        self.Part = None
        self.Saved = True
        self.closed = False

    def Close(self) -> None:
        self.closed = True


class FakeViewer:
    def __init__(self, blank: bool = False) -> None:
        self._viewpoint = FakeViewpoint("current")
        self.background = (0.2, 0.2, 0.2)
        self.FullScreen = False
        self.blank = blank
        self.captured: list[tuple[int, str]] = []
        self.backgrounds: list[tuple[float, float, float]] = []
        self.viewpoints: list[str] = []

    def GetBackgroundColor(self, target: list) -> None:
        target.extend(self.background)

    def PutBackgroundColor(self, color) -> None:
        self.background = tuple(float(value) for value in color)

    @property
    def Viewpoint3D(self) -> FakeViewpoint:
        return self._viewpoint

    @Viewpoint3D.setter
    def Viewpoint3D(self, value) -> None:
        self._viewpoint = value
        self.viewpoints.append(value.name)

    def Reframe(self) -> None:
        pass

    def Update(self) -> None:
        pass

    def CaptureToFile(self, format: int, path: str) -> None:
        from PIL import Image, ImageDraw

        self.captured.append((format, path))
        self.backgrounds.append(self.background)
        image = Image.new("RGB", (320, 200), "white")
        if not self.blank:
            draw = ImageDraw.Draw(image)
            draw.rectangle([(60, 40), (260, 160)], fill=(30, 30, 30))
        image.save(path, format="BMP")


class FakeWindow:
    def __init__(self, viewer: FakeViewer) -> None:
        self.ActiveViewer = viewer
        self.Width = 800
        self.Height = 600


class FakeDocuments:
    def __init__(self, doc: FakeDoc) -> None:
        self.doc = doc
        self.opened: list[str] = []

    def Open(self, path: str):
        self.opened.append(path)
        return self.doc


class FakeApp:
    def __init__(self, doc: FakeDoc, viewer: FakeViewer) -> None:
        self.Documents = FakeDocuments(doc)
        self.ActiveWindow = FakeWindow(viewer)
        self.Version = "Fake CATIA"
        self.Visible = True
        self.DisplayAlerts = True
        self.DisplayFileAlerts = True
        self.RefreshDisplay = False


def test_view_order_and_camera_fallback():
    assert [view.key for view in VIEWS] == [
        "left",
        "right",
        "front",
        "back",
        "top",
        "bottom",
        "axis",
    ]
    doc = FakeDoc()
    # Remove names to force the documented fixed-index fallback.
    doc.Cameras.by_name.clear()
    for view in VIEWS:
        camera, label = resolve_camera(doc, view)
        assert label == f"index:{view.camera_index}"
        assert camera is doc.Cameras.list[view.camera_index - 1]


def test_render_file_seven_views_white_background_and_contact_sheet(tmp_path: Path):
    doc = FakeDoc()
    viewer = FakeViewer()
    app = FakeApp(doc, viewer)
    client = CATIAClient(app=app)
    out = tmp_path / "out"

    result = client.render_file(Path("assembly.CATProduct"), out, RenderOptions())

    assert result.status == "ok"
    assert [view.key for view in result.views] == [view.key for view in VIEWS]
    assert [view.camera_label for view in result.views] == [
        "* left",
        "* right",
        "* front",
        "* back",
        "* top",
        "* bottom",
        "* iso",
    ]
    assert viewer.viewpoints[-7:] == [view.camera_name for view in VIEWS]
    assert all(background == (1.0, 1.0, 1.0) for background in viewer.backgrounds)
    assert all(path.is_file() and path.stat().st_size > 0 for path in out.glob("*.png"))
    assert (out / "_contact_sheet.png").is_file()
    assert doc.closed
    assert result.show_all_count == 0
    assert any("show_all" in warning for warning in result.warnings)
    # Restored after the run.
    assert tuple(viewer.background) == (0.2, 0.2, 0.2)
    assert viewer.FullScreen is False


def test_blank_capture_is_an_error(tmp_path: Path):
    doc = FakeDoc()
    viewer = FakeViewer(blank=True)
    app = FakeApp(doc, viewer)
    client = CATIAClient(app=app)
    result = client.render_file(Path("blank.CATProduct"), tmp_path / "out", RenderOptions())
    assert result.status == "error"
    assert "blank" in (result.error or "")
    assert doc.closed


def test_dirty_document_is_left_open(tmp_path: Path):
    doc = FakeDoc()
    doc.Saved = False
    viewer = FakeViewer()
    app = FakeApp(doc, viewer)
    client = CATIAClient(app=app)
    result = client.render_file(Path("dirty.CATProduct"), tmp_path / "out", RenderOptions())
    assert result.status == "ok"
    assert doc.closed is False
    assert any("already dirty" in warning for warning in result.warnings)
