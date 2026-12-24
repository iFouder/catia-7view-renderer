"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TextIO

from . import __version__
from .batch import run_batch
from .models import RenderOptions


class Logger:
    def __init__(self, path: Path | None = None) -> None:
        self._console: TextIO = sys.stdout
        self._file = path.open("w", encoding="utf-8") if path else None

    def __call__(self, message: str) -> None:
        print(message, flush=True)
        if self._file is not None:
            self._file.write(message + "\n")
            self._file.flush()

    def close(self) -> None:
        if self._file is not None:
            self._file.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="catia-7views",
        description=(
            "Render every .CATProduct / .3DXML in a folder with CATIA V5: "
            "left/right/front/back/top/bottom/axis views, white background, PNG."
        ),
    )
    parser.add_argument("input", nargs="?", help="Folder (or one CATProduct/3DXML) to process")
    parser.add_argument("output", nargs="?", help="Folder for PNGs, contact sheet and reports")
    parser.add_argument("-r", "--recursive", action="store_true", help="Recurse into subfolders")
    parser.add_argument("--no-fullscreen", action="store_true", help="Use the CATIA window size instead of full screen")
    parser.add_argument("--width", type=int, help="CATIA window width in pixels (needs --height)")
    parser.add_argument("--height", type=int, help="CATIA window height in pixels (needs --height)")
    parser.add_argument("--keep-hidden", action="store_true", help="Do not try to show all components/bodies")
    parser.add_argument("--no-contact-sheet", action="store_true", help="Do not write _contact_sheet.png")
    parser.add_argument("--no-overwrite", action="store_true", help="Skip files whose outputs already exist")
    parser.add_argument("--stop-on-error", action="store_true", help="Stop after the first failed file")
    parser.add_argument("--dry-run", action="store_true", help="List inputs/outputs without starting CATIA")
    parser.add_argument("--log-file", type=Path, help="Also write a log file")
    parser.add_argument("--gui", action="store_true", help="Open the graphical window")
    parser.add_argument("--selftest", type=Path, metavar="OUTPUT_DIR", help="Run the offline output self-test")
    parser.add_argument("--version", action="version", version=f"catia-7view-renderer {__version__}")
    return parser


def _validate(args: argparse.Namespace) -> None:
    if (args.width is None) != (args.height is None):
        raise SystemExit("--width and --height must be used together")
    if args.width is not None and (args.width <= 0 or args.height <= 0):
        raise SystemExit("--width/--height must be positive")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _validate(args)

    if args.gui:
        from .gui import run_gui

        return run_gui(initial_input=args.input, initial_output=args.output)

    if args.selftest is not None:
        from .selftest import run_selftest

        paths = run_selftest(args.selftest)
        print(f"Wrote {len(paths)} files to {args.selftest.resolve()}")
        return 0

    if not args.input or not args.output:
        parser.error("input and output folders are required (or use --gui / --selftest)")

    logger = Logger(args.log_file)
    try:
        options = RenderOptions(
            fullscreen=not args.no_fullscreen,
            width=args.width,
            height=args.height,
            show_all=not args.keep_hidden,
            contact_sheet=not args.no_contact_sheet,
        )
        summary = run_batch(
            args.input,
            args.output,
            options,
            recursive=args.recursive,
            dry_run=args.dry_run,
            overwrite=not args.no_overwrite,
            stop_on_error=args.stop_on_error,
            log=logger,
        )
        print("")
        print(f"Status: {summary.status}  ({summary.succeeded}/{summary.total} ok, "
              f"{summary.failed} failed, {summary.skipped} skipped)")
        if summary.status == "dry_run":
            for result in summary.results:
                print(f"  planned: {result.source} -> {result.output_dir}")
        elif summary.status == "fatal":
            print(f"FATAL: {summary.error}")
        else:
            print(f"Summary: {Path(summary.output_dir) / '_summary.json'}")
            for result in summary.results:
                if result.status == "ok":
                    print(f"  OK   {Path(result.source).name} -> {result.output_dir}")
                elif result.status == "skipped":
                    print(f"  SKIP {Path(result.source).name}")
                else:
                    print(f"  FAIL {Path(result.source).name}: {result.error}")
        return summary.exit_code()
    finally:
        logger.close()


if __name__ == "__main__":
    raise SystemExit(main())
