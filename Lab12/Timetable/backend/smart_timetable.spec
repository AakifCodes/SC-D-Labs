# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for Smart University Timetable Generator (Windows)."""
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files

SPEC_DIR = Path(SPECPATH)
ROOT_DIR = SPEC_DIR.parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
SAMPLE_DATA = ROOT_DIR / "data" / "sample_data.json"

datas = []
if FRONTEND_DIST.exists():
    datas.append((str(FRONTEND_DIST), "frontend_dist"))
if SAMPLE_DATA.exists():
    datas.append((str(SAMPLE_DATA), "data"))

binaries = []
hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "sqlalchemy.dialects.sqlite",
    "reportlab.graphics.barcode",
    "app.main",
    "app.models",
]

# Collect OR-Tools native libraries and data files
ot_datas, ot_bins, ot_hidden = collect_all("ortools")
datas.extend(ot_datas)
binaries.extend(ot_bins)
hiddenimports.extend(ot_hidden)

a = Analysis(
    [str(SPEC_DIR / "run_server.py")],
    pathex=[str(SPEC_DIR)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "ruff", "tkinter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SmartTimetable",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="SmartTimetable",
)
