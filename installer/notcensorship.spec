# PyInstaller recipe for the desktop app; run it through build.ps1.
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

from notcensorship import __version__

HERE = Path(SPECPATH)
numbers = (*(int(part) for part in __version__.split(".")), 0)
strings = {
    "CompanyName": "AdityaK05",
    "FileDescription": "!Censorship",
    "FileVersion": __version__,
    "InternalName": "NotCensorship",
    "OriginalFilename": "NotCensorship.exe",
    "ProductName": "!Censorship",
    "ProductVersion": __version__,
}
version = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in strings.items()])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)

analysis = Analysis(
    [str(HERE / "entry.py")],
    # The built web app, plus the metadata and license files of every bundled dependency.
    datas=collect_data_files("notcensorship")
    + copy_metadata("notcensorship", recursive=True)
    + copy_metadata("pywebview", recursive=True)
    + [
        (str(Path(sys.base_prefix) / "LICENSE.txt"), "licenses/python"),
        (str(HERE / "WebView2-LICENSE.txt"), "licenses/webview2"),
    ],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    exclude_binaries=True,
    name="NotCensorship",
    console=False,
    icon=str(HERE / "icon.ico"),
    version=version,
    upx=False,
)
COLLECT(exe, analysis.binaries, analysis.datas, name="NotCensorship", upx=False)
