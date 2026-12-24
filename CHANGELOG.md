# Changelog

## 1.0.0 - 2026-12-17

Initial release.

- Batch process `.CATProduct` / `.3DXML` files in a folder (optional recursion).
- Drive CATIA V5 through COM: open, show all components/bodies (best-effort),
  use the seven built-in cameras, set parallel projection, white background,
  reframe, capture, convert BMP to PNG.
- Outputs `01_left.png` … `07_axis.png`, `_contact_sheet.png`, `_report.json`,
  and a batch `_summary.json`.
- Tkinter GUI plus console CLI; `--dry-run`, `--selftest`, resolution/window
  options, skip/overwrite, stop-on-error.
- Tests use fake COM objects and synthetic images; no Windows/CATIA host is
  required for the test suite.
