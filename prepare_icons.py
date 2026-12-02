"""Build-time checks.
  icon.ico - program icon (exe, installer, shortcuts, window icons). Used AS IS, never regenerated.
  logo.png - logo shown inside the program (header, PDF/PNG reports).
With --icns (macOS builds) creates icon.icns from the largest frame of icon.ico."""
import os
import sys
from PIL import Image

ICO, PNG, ICNS = "icon.ico", "logo.png", "icon.icns"

for f in (ICO, PNG):
    if not os.path.exists(f):
        print(f"ERROR: {f} not found. Put it next to by_king_tournament.py.")
        sys.exit(1)

im = Image.open(ICO)
sizes = sorted(im.info.get("sizes") or {im.size})
print("Frames in", ICO, ":", ", ".join(f"{w}x{h}" for w, h in sizes))
if sizes[-1][0] < 256:
    print("WARNING: no 256x256 frame in the .ico - Windows will upscale it and it may look blurry.")
    print("         Re-export the icon with sizes 16, 24, 32, 48, 64, 128 and 256.")

if "--icns" in sys.argv:
    im.size = sizes[-1]
    big = im.convert("RGBA")
    box = max(big.size)
    sq = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    sq.paste(big, ((box - big.width) // 2, (box - big.height) // 2))
    sq.resize((1024, 1024), Image.LANCZOS).save(ICNS)
    print("Created", ICNS)
