#!/usr/bin/env python3
"""Rebuild the demo pages and every picture under docs/ from the made-up sample export.

  python3 tools/build_docs.py

Writes, per language: docs/demo-<lang>.html, one picture per card under
docs/img/cards/<lang>/, docs/img/board-<lang>.png (all cards on one sheet) and
docs/img/share-<lang>.png (the share image). Needs Google Chrome or Chromium; set CHROME to
its path if it is not found. Only the sample data is used, so nothing personal can end up
in docs/.
"""
import html as html_lib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECAP = ROOT / "skills" / "claude-recap" / "scripts" / "recap.py"
DOCS = ROOT / "docs"
IMG = DOCS / "img"
YEAR = 2026
LANGS = ("ko", "en")
CARD_W, CARD_H, CARD_SCALE = 390, 844, 2
SHARE_W, SHARE_H = 540, 960
BOARD_COLS, BOARD_CARD_W, BOARD_GAP, BOARD_CAPTION = 5, 300, 24, 44
# Pictures are taken with motion turned off, so every card is already in its final state.
SETTLE_MS = 5000
CHROME_PATHS = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium")
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")

# File name and caption of each card, in the order the page shows them.
CARDS = [
    ("opening", {"ko": "오프닝", "en": "Opening"}), ("rhythm", {"ko": "활동 리듬", "en": "Rhythm"}),
    ("time", {"ko": "시간대", "en": "Time of day"}), ("topics", {"ko": "주제 레이스", "en": "Topic race"}),
    ("flow", {"ko": "주제의 흐름", "en": "Topic flow"}), ("chats", {"ko": "올해의 대화", "en": "Chats of the year"}),
    ("depth", {"ko": "대화 깊이", "en": "Depth"}), ("habits", {"ko": "프롬프트 습관", "en": "Prompt habits"}),
    ("pickiness", {"ko": "깐깐함 지수", "en": "Pickiness"}), ("tools", {"ko": "도구 활용", "en": "Tools"}),
    ("coding", {"ko": "코딩 세션", "en": "Coding sessions"}), ("sentence", {"ko": "올해의 한 문장", "en": "Year in a sentence"}),
    ("summary", {"ko": "요약", "en": "Summary"}),
]

# A browser window cannot be as narrow as a phone, so the card is laid out in a phone-sized
# frame and enlarged to fill the picture.
CARD_PAGE = """<!doctype html><meta charset="utf-8">
<style>body{margin:0;overflow:hidden}
iframe{width:%(w)dpx;height:%(h)dpx;border:0;transform:scale(%(scale)d);transform-origin:0 0}</style>
<body><script>
const frame = document.createElement('iframe');
frame.srcdoc = %(html)s.replace('</body>', '<script>show(%(card)d)<\\/script></body>');
document.body.appendChild(frame);
</script>"""
SHARE = ("<script>shareCanvas().then(c => { document.body.innerHTML = ''; "
         "c.style.cssText = 'display:block;width:100vw'; document.body.appendChild(c); })"
         ".catch(err => { document.body.textContent = 'share image failed: ' + err; })</script></body>")
BOARD = """<!doctype html><meta charset="utf-8">
<style>
body{margin:0;padding:%(gap)dpx;background:#ECE8DF;color:#15141B;display:grid;gap:%(gap)dpx;
  grid-template-columns:repeat(%(cols)d,%(w)dpx);font:700 17px -apple-system,"Apple SD Gothic Neo",sans-serif}
figure{margin:0}
img{display:block;width:%(w)dpx;border-radius:22px}
figcaption{height:%(caption)dpx;display:flex;align-items:center;gap:8px}
figcaption b{opacity:.5}
</style>
<body>%(figures)s"""


def card_file(lang, index):
    return IMG / "cards" / lang / ("%02d-%s.png" % (index + 1, CARDS[index][0]))


def find_chrome():
    named = os.environ.get("CHROME")
    found = [p for p in ([named] if named else list(CHROME_PATHS)) if p and os.path.exists(p)]
    found += [p for p in (shutil.which(name) for name in CHROME_NAMES) if p]
    if not found:
        sys.exit("Chrome not found. Set CHROME to the browser's path.")
    return found[0]


def shoot(chrome, page, out, width, height, profile):
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([chrome, "--headless=new", "--hide-scrollbars", "--force-prefers-reduced-motion",
                    "--user-data-dir=%s" % profile, "--window-size=%d,%d" % (width, height),
                    "--virtual-time-budget=%d" % SETTLE_MS,
                    "--screenshot=%s" % out, page.as_uri()], check=True, capture_output=True, timeout=120)


def board_page(lang):
    figures = "".join('<figure><img src="%s" alt=""><figcaption><b>%d</b>%s</figcaption></figure>' % (
        card_file(lang, i).as_uri(), i + 1, html_lib.escape(names[lang])) for i, (_slug, names) in enumerate(CARDS))
    return BOARD % {"gap": BOARD_GAP, "cols": BOARD_COLS, "w": BOARD_CARD_W, "caption": BOARD_CAPTION, "figures": figures}


def board_size():
    rows = math.ceil(len(CARDS) / BOARD_COLS)
    card_h = math.ceil(BOARD_CARD_W * CARD_H / CARD_W)
    width = BOARD_COLS * BOARD_CARD_W + (BOARD_COLS + 1) * BOARD_GAP
    height = rows * (card_h + BOARD_CAPTION) + (rows + 1) * BOARD_GAP
    return width, height


def build(lang, chrome, work):
    demo = DOCS / ("demo-%s.html" % lang)
    subprocess.run([sys.executable, str(RECAP), "demo", "--lang", lang,
                    "--year", str(YEAR), "--out", str(demo)], check=True, capture_output=True)
    page_html = demo.read_text(encoding="utf-8")
    profile, page = work / "profile", work / ("page-%s.html" % lang)
    embedded = json.dumps(page_html).replace("</", "<\\/")
    for index in range(len(CARDS)):
        page.write_text(CARD_PAGE % {"w": CARD_W, "h": CARD_H, "scale": CARD_SCALE, "card": index,
                                     "html": embedded}, encoding="utf-8")
        shoot(chrome, page, card_file(lang, index), CARD_W * CARD_SCALE, CARD_H * CARD_SCALE, profile)
    page.write_text(page_html.replace("</body>", SHARE), encoding="utf-8")
    shoot(chrome, page, IMG / ("share-%s.png" % lang), SHARE_W, SHARE_H, profile)
    page.write_text(board_page(lang), encoding="utf-8")
    shoot(chrome, page, IMG / ("board-%s.png" % lang), *board_size(), profile)
    print("built", lang, "-", len(CARDS), "cards, board, share image")


def main():
    chrome = find_chrome()
    with tempfile.TemporaryDirectory() as tmp:
        for lang in LANGS:
            build(lang, chrome, Path(tmp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
