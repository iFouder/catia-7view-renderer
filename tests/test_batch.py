from pathlib import Path

from PIL import Image, ImageDraw

from catia_7views.batch import run_batch
from catia_7views.models import FileResult, RenderOptions, ViewResult
from catia_7views.image import make_contact_sheet
from catia_7views.views import VIEWS


class FakeClient:
    def __init__(self, fail_names: set[str] | None = None) -> None:
        self.fail_names = fail_names or set()
        self.calls: list[str] = []

    def render_file(self, source: Path, out_dir: Path, options: RenderOptions) -> FileResult:
        self.calls.append(source.name)
        if source.name in self.fail_names:
            raise RuntimeError("simulated CATIA failure")
        out_dir.mkdir(parents=True, exist_ok=True)
        views = []
        for index, view in enumerate(VIEWS):
            image = Image.new("RGB", (160, 100), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle([(20, 20), (140, 80)], fill=(index * 30 % 255, 40, 80))
            draw.text((10, 10), view.label, fill="black")
            path = out_dir / view.filename
            image.save(path)
            views.append(
                ViewResult(
                    key=view.key,
                    label=view.label,
                    filename=view.filename,
                    path=str(path),
                    width=160,
                    height=100,
                    camera=view.camera_name,
                    camera_label=view.camera_name,
                    bytes=path.stat().st_size,
                    content_bbox=(20, 20, 140, 80),
                )
            )
        contact = None
        if options.contact_sheet:
            contact = make_contact_sheet(
                [view.to_dict() for view in views],
                out_dir / "_contact_sheet.png",
                title=source.stem,
            )
        return FileResult(
            source=str(source),
            output_dir=str(out_dir),
            status="ok",
            views=views,
            contact_sheet=str(contact) if contact else None,
        )

    def close(self) -> None:
        return None


def _touch(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_batch_ok_and_reports(tmp_path: Path):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    _touch(input_dir / "a.CATProduct")
    _touch(input_dir / "b.3DXML")

    summary = run_batch(
        input_dir,
        output_dir,
        RenderOptions(),
        client_factory=lambda: FakeClient(),
    )

    assert summary.status == "ok"
    assert summary.total == 2
    assert summary.succeeded == 2
    assert summary.failed == 0
    assert summary.exit_code() == 0
    assert (output_dir / "_summary.json").is_file()
    for result in summary.results:
        for view in VIEWS:
            assert (Path(result.output_dir) / view.filename).is_file()
        assert (Path(result.output_dir) / "_contact_sheet.png").is_file()
        assert (Path(result.output_dir) / "_report.json").is_file()


def test_recursive_preserves_relative_output_paths(tmp_path: Path):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    _touch(input_dir / "top.3DXML")
    _touch(input_dir / "sub" / "nested.CATProduct")

    summary = run_batch(
        input_dir,
        output_dir,
        RenderOptions(),
        recursive=True,
        client_factory=lambda: FakeClient(),
    )

    assert summary.status == "ok"
    assert summary.total == 2
    outputs = {Path(result.output_dir) for result in summary.results}
    assert output_dir / "top" in outputs
    assert output_dir / "sub" / "nested" in outputs


def test_error_continues_and_is_reported(tmp_path: Path):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    _touch(input_dir / "ok.CATProduct")
    _touch(input_dir / "bad.3DXML")
    _touch(input_dir / "after.3DXML")

    summary = run_batch(
        input_dir,
        output_dir,
        RenderOptions(),
        client_factory=lambda: FakeClient({"bad.3DXML"}),
    )

    assert summary.status == "partial"
    assert summary.failed == 1
    assert summary.succeeded == 2
    assert summary.exit_code() == 1
    by_name = {Path(result.source).name: result for result in summary.results}
    assert by_name["ok.CATProduct"].status == "ok"
    assert by_name["bad.3DXML"].status == "error"
    assert "simulated CATIA failure" in (by_name["bad.3DXML"].error or "")
    assert by_name["after.3DXML"].status == "ok"


def test_dry_run_does_not_start_client_or_write_outputs(tmp_path: Path):
    input_dir = tmp_path / "in"
    _touch(input_dir / "a.CATProduct")

    def boom():
        raise AssertionError("client should not be constructed")

    summary = run_batch(
        input_dir,
        tmp_path / "out",
        RenderOptions(),
        dry_run=True,
        client_factory=boom,
    )

    assert summary.status == "dry_run"
    assert summary.total == 1
    assert summary.results[0].status == "planned"
    assert not (tmp_path / "out").exists()


def test_no_inputs(tmp_path: Path):
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    summary = run_batch(
        input_dir,
        tmp_path / "out",
        RenderOptions(),
        client_factory=lambda: (_ for _ in ()).throw(AssertionError("no client")),
    )
    assert summary.status == "no_inputs"
    assert summary.exit_code() == 2
    assert (tmp_path / "out" / "_summary.json").is_file()


def test_skip_existing_with_no_overwrite(tmp_path: Path):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    _touch(input_dir / "a.CATProduct")

    first = run_batch(
        input_dir,
        output_dir,
        RenderOptions(),
        client_factory=lambda: FakeClient(),
    )
    assert first.status == "ok"

    second = run_batch(
        input_dir,
        output_dir,
        RenderOptions(),
        overwrite=False,
        client_factory=lambda: FakeClient(),
    )
    assert second.status == "ok"
    assert all(result.status == "skipped" for result in second.results)
