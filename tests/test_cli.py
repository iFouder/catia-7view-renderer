from pathlib import Path

from catia_7views.cli import main


def _touch(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_selftest_cli(tmp_path: Path):
    out = tmp_path / "selftest"
    assert main(["--selftest", str(out)]) == 0
    pngs = sorted(out.glob("*.png"))
    assert len(pngs) == 8  # seven views + contact sheet
    assert (out / "_contact_sheet.png").is_file()


def test_dry_run_cli(tmp_path: Path, capsys):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    _touch(input_dir / "a.CATProduct")
    _touch(input_dir / "b.3DXML")

    assert main([str(input_dir), str(output_dir), "--dry-run"]) == 0
    text = capsys.readouterr().out
    assert "a.CATProduct" in text
    assert "b.3DXML" in text
    assert not output_dir.exists()
