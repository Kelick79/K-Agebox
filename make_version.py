"""Writes the Windows file properties for PyInstaller (version_info.txt) from version.py. Called by the build."""
from pathlib import Path

from version import AUTHOR, __version__

parts = [int(x) for x in __version__.split(".")] + [0] * 4
t = tuple(parts[:4])
v = __version__

TEMPLATE = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', '{AUTHOR}'),
      StringStruct('LegalCopyright', 'Copyright (c) 2026 {AUTHOR}. MIT License'),
      StringStruct('FileDescription', 'agebox password time capsule'),
      StringStruct('FileVersion', '{v}'),
      StringStruct('InternalName', 'agebox'),
      StringStruct('OriginalFilename', 'agebox.exe'),
      StringStruct('ProductName', 'agebox'),
      StringStruct('ProductVersion', '{v}')])]),
    VarFileInfo([VarStruct('Translation', [0x0409, 1200])])
  ]
)
"""

Path(__file__).resolve().with_name("version_info.txt").write_text(TEMPLATE, encoding="utf-8")
print("version_info.txt", v)
