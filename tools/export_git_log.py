"""Export the commit history for the report appendix.

Writes docs/git_log.txt (plain text) and docs/git_log.png (terminal-style screenshot).
Run from the repository root:  python tools/export_git_log.py
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CMD = ["git", "log", "--reverse", "--date=format:%Y-%m-%d %H:%M",
       "--pretty=format:%h  %ad  %an  %s"]
FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "DejaVuSansMono.ttf", "consola.ttf", "Menlo.ttc"]


def _font(size: int):
    for p in FONT_PATHS:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    log = subprocess.run(CMD, cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip().splitlines()
    remote = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    header = [f"$ git log --reverse   ({len(log)} commits, oldest first)", f"# repository: {remote or 'local'}", ""]
    (DOCS / "git_log.txt").write_text("\n".join(header + log) + "\n")

    lines = header + log
    font = _font(15)
    pad, lh = 24, 22
    width = int(max(font.getlength(l) for l in lines)) + 2 * pad
    height = len(lines) * lh + 2 * pad + 28
    img = Image.new("RGB", (width, height), "#1E1E1E")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 28], fill="#323233")
    for i, c in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        d.ellipse([12 + i * 20, 8, 24 + i * 20, 20], fill=c)
    y = 28 + pad
    for i, line in enumerate(lines):
        if i < 2:
            d.text((pad, y), line, font=font, fill="#9CDCFE" if i == 0 else "#6A9955")
        elif line:
            sha, rest = line[:7], line[7:]
            d.text((pad, y), sha, font=font, fill="#DCDCAA")
            d.text((pad + font.getlength(sha), y), rest, font=font, fill="#D4D4D4")
        y += lh
    img.save(DOCS / "git_log.png")
    print(f"wrote {len(log)} commits to docs/git_log.txt and docs/git_log.png")


if __name__ == "__main__":
    main()
