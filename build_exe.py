"""Package the game as one Windows executable: dist/마녀의 작은 공방.exe.

Usage:  python build_exe.py   (needs: pip install pyinstaller)

The .exe holds Python, Pico2D with its SDL libraries and font, and the
resource folder, so it runs on a PC without Python installed. Settings are
saved in settings.json beside the .exe.
"""

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).parent
NAME = "마녀의 작은 공방"

subprocess.run(
    [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",  # No console window behind the game.
        "--name", NAME,
        "--paths", str(ROOT / "code"),
        # Pico2D's font and SDL2's DLLs are data files PyInstaller cannot
        # find on its own.
        "--collect-all", "pico2d",
        "--collect-all", "sdl2dll",
        "--add-data", f"{ROOT / 'resource'}{os.pathsep}resource",
        str(ROOT / "code" / "main.py"),
    ],
    cwd=ROOT,
    check=True,
)
print(f"\nDone: {ROOT / 'dist' / (NAME + '.exe')}")
