"""CATIA 7-view batch renderer.

Open every CATProduct / 3DXML in a folder with CATIA V5, render the seven
standard CATIA cameras (left/right/front/back/top/bottom/axis-iso) with a white
background, and write PNGs plus a contact sheet.

Requires Windows and a licensed, running CATIA V5 (COM automation).  CATIA
itself does the opening and rendering; this tool only drives it and post-processes
the captured BMP into PNG.
"""

__version__ = "1.0.0"
