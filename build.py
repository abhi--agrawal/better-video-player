"""Packs extension/ into dist/better-video-player-<version>.zip, the file to upload to addons.mozilla.org."""
import json
import zipfile
from pathlib import Path

root = Path(__file__).parent
src = root / "extension"
version = json.loads((src / "manifest.json").read_text())["version"]
out = root / "dist" / f"better-video-player-{version}.zip"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(src.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(src).as_posix())
print(out)
