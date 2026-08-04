#!/usr/bin/env python3
"""
build_deck.py — assemble a single, fully self-contained reveal.js HTML deck.

Given a fragment of slide content (one or more <section> elements), this inlines
the vendored reveal.js engine, a theme, and any needed plugins, and base64-embeds
every local image / media / font it references. The result is ONE .html file that
opens with a double-click and works with no network connection, ever.

Typical use:
    python scripts/build_deck.py --content slides.html --out deck.html \
        --title "My Talk" --theme dark

Design notes for anyone extending this:
  * stdlib only — no pip installs, so it runs anywhere Python 3.8+ does.
  * The reveal engine and plugins ship as UMD builds that expose globals
    (Reveal, RevealHighlight, RevealNotes), so inlining them as <script> works.
  * Code highlighting is heavy (~900KB). We inline it ONLY when the deck actually
    contains code blocks, so a plain deck stays ~180KB.
  * We never emit an http(s) reference. If the content points at a remote asset we
    can't embed, we warn loudly rather than silently shipping a deck that needs
    the network.
"""

import argparse
import base64
import json
import mimetypes
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths / asset resolution
# ---------------------------------------------------------------------------
SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
REVEAL = ASSETS / "reveal"
THEMES = ASSETS / "themes"

EXTRA_MIME = {
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".webm": "video/webm",
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".avif": "image/avif",
}


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


def die(msg: str) -> None:
    log(f"error: {msg}")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Theme resolution
# ---------------------------------------------------------------------------
def resolve_theme(name: str) -> Path:
    """Map a theme name (or path) to a css file. 'light'/'dark' are our custom
    offline themes; 'reveal-<x>' are the vendored reveal themes; anything ending
    in .css is treated as a direct path."""
    if name.endswith(".css"):
        p = Path(name)
        if not p.exists():
            die(f"theme file not found: {name}")
        return p
    candidate = THEMES / f"{name}.css"
    if candidate.exists():
        return candidate
    available = sorted(p.stem for p in THEMES.glob("*.css"))
    die(f"unknown theme '{name}'. Available: {', '.join(available)} "
        f"(or pass a path to a .css file)")


def strip_external_imports(css: str) -> str:
    """Neutralise any @import of a remote stylesheet/font so the deck stays offline.
    Themes are pre-cleaned, but this is a guarantee for user-supplied themes too."""
    pattern = re.compile(r'@import\s+(?:url\()?["\']?https?://[^;]*;', re.I)
    stripped, n = pattern.subn("", css)
    if n:
        log(f"  note: stripped {n} external @import(s) from a stylesheet to keep the deck offline")
    return stripped


# ---------------------------------------------------------------------------
# Media embedding
# ---------------------------------------------------------------------------
# Attributes whose value is a single asset URL we should embed.
URL_ATTRS = ("src", "href", "poster",
             "data-background-image", "data-background-video")


def data_uri(path: Path) -> str:
    mime = EXTRA_MIME.get(path.suffix.lower())
    if mime is None:
        mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "application/octet-stream"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def is_embeddable(url: str) -> bool:
    url = url.strip()
    if not url:
        return False
    if url.startswith(("data:", "#", "mailto:", "tel:")):
        return False
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):  # has a scheme (http, https, ftp…)
        return False
    return True


def embed_media(html: str, base_dir: Path, stats: dict) -> str:
    """Replace local asset references (attributes + inline url(...)) with data URIs."""

    def resolve(url: str) -> Path | None:
        url = url.split("?", 1)[0].split("#", 1)[0]  # drop query/fragment
        p = (base_dir / url).resolve()
        return p if p.is_file() else None

    def note_remote(url: str) -> None:
        if re.match(r"^https?://", url.strip()):
            stats.setdefault("remote", []).append(url.strip())

    # 1) URL-bearing attributes: src="...", data-background-image='...'
    attr_re = re.compile(
        r'(?P<attr>' + "|".join(URL_ATTRS) + r')\s*=\s*'
        r'(?P<q>["\'])(?P<url>.*?)(?P=q)', re.I)

    def attr_sub(m: re.Match) -> str:
        url = m.group("url")
        if not is_embeddable(url):
            note_remote(url)
            return m.group(0)
        target = resolve(url)
        if target is None:
            stats.setdefault("missing", []).append(url)
            return m.group(0)
        stats["embedded"] = stats.get("embedded", 0) + 1
        return f'{m.group("attr")}={m.group("q")}{data_uri(target)}{m.group("q")}'

    html = attr_re.sub(attr_sub, html)

    # 2) CSS url(...) inside style="" attributes or <style> blocks
    url_re = re.compile(r'url\(\s*(?P<q>["\']?)(?P<url>.*?)(?P=q)\s*\)', re.I)

    def url_sub(m: re.Match) -> str:
        url = m.group("url")
        if not is_embeddable(url):
            note_remote(url)
            return m.group(0)
        target = resolve(url)
        if target is None:
            stats.setdefault("missing", []).append(url)
            return m.group(0)
        stats["embedded"] = stats.get("embedded", 0) + 1
        return f'url("{data_uri(target)}")'

    return url_re.sub(url_sub, html)


# ---------------------------------------------------------------------------
# Content extraction
# ---------------------------------------------------------------------------
def extract_slides(raw: str) -> str:
    """Return the inner markup for <div class="slides">. Accepts either a bare
    fragment of <section> elements, or a full/partial document we pull the slides
    out of, so authors can hand us whichever is convenient."""
    m = re.search(r'<div[^>]*class=["\'][^"\']*\bslides\b[^"\']*["\'][^>]*>(.*)</div>',
                  raw, re.S | re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r'<body[^>]*>(.*)</body>', raw, re.S | re.I)
    if m:
        return m.group(1).strip()
    return raw.strip()


def guess_title(slides: str, fallback: str) -> str:
    m = re.search(r'<h[1-3][^>]*>(.*?)</h[1-3]>', slides, re.S | re.I)
    if m:
        text = re.sub(r'<[^>]+>', '', m.group(1))
        text = re.sub(r'\s+', ' ', text).strip()
        if text:
            return text
    return fallback


def needs_highlight(slides: str) -> bool:
    # A <code class="language-..."> or a <pre><code> block is worth highlighting.
    if re.search(r'<code[^>]*class=["\'][^"\']*language-', slides, re.I):
        return True
    return bool(re.search(r'<pre>\s*<code', slides, re.I))


def needs_notes(slides: str) -> bool:
    return bool(re.search(r'<aside[^>]*class=["\'][^"\']*\bnotes\b', slides, re.I))


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------
PAGE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>{title}</title>
<style>
{reset_css}
</style>
<style>
{reveal_css}
</style>
<style>
{theme_css}
</style>
{code_css_block}
<style>
{slide_list_css}
</style>
<style>
{layouts_css}
</style>
<style>
{hud_css}
</style>
</head>
<body>
<div class="reveal">
<div class="slides">
{slides}
</div>
</div>
<div class="deck-hud" aria-hidden="true">
  <span class="h"><span class="k">Space</span>next</span>
  <span class="h"><span class="k">← →</span>nav</span>
  <span class="h"><span class="k">L</span>slides</span>
  <span class="h"><span class="k">F</span>full</span>
  <span class="h"><span class="k">S</span>notes</span>
</div>
<script>
{reveal_js}
</script>
{plugin_js_block}
<script>
// reveal.js 6 keeps its runtime API on the instance, not the global, so we create
// an explicit deck and hand it to our slide-list overlay. hash:true keeps the URL in
// sync with the current slide (e.g. #/3) so any slide is directly linkable.
var deck = new Reveal(document.querySelector(".reveal"), Object.assign({{
  hash: true,
  controls: true,
  progress: true,
  slideNumber: {slide_number},
  transition: "{transition}",
  plugins: [{plugins}]
}}, {extra_config}));
window.revealDeck = deck;
deck.initialize();
</script>
<script>
{slide_list_js}
</script>
</body>
</html>
"""


def wrap_style(css: str) -> str:
    return f"<style>\n{css}\n</style>"


def wrap_script(js: str) -> str:
    return f"<script>\n{js}\n</script>"


def build(args) -> None:
    content_path = Path(args.content)
    if not content_path.is_file():
        die(f"content file not found: {args.content}")
    base_dir = Path(args.base_dir).resolve() if args.base_dir else content_path.resolve().parent

    raw = content_path.read_text(encoding="utf-8")
    slides = extract_slides(raw)
    if not slides:
        die("no slide content found — the content file appears to be empty")

    # Decide plugins.
    want_highlight = {"on": True, "off": False,
                      "auto": needs_highlight(slides)}[args.highlight]
    want_notes = {"on": True, "off": False,
                  "auto": needs_notes(slides)}[args.notes]

    # Embed media into the slide markup.
    stats: dict = {}
    slides = embed_media(slides, base_dir, stats)

    # Load core assets.
    reset_css = (REVEAL / "reset.css").read_text(encoding="utf-8")
    reveal_css = (REVEAL / "reveal.css").read_text(encoding="utf-8")
    theme_css = strip_external_imports(
        resolve_theme(args.theme).read_text(encoding="utf-8"))
    reveal_js = (REVEAL / "reveal.js").read_text(encoding="utf-8")
    slide_list_css = (REVEAL / "slide-list.css").read_text(encoding="utf-8")
    slide_list_js = (REVEAL / "slide-list.js").read_text(encoding="utf-8")
    layouts_css = (REVEAL / "layouts.css").read_text(encoding="utf-8")
    hud_css = (REVEAL / "hud.css").read_text(encoding="utf-8")

    plugins = []
    plugin_scripts = []

    code_css_block = ""
    if want_highlight:
        hl_js = (REVEAL / "plugin" / "highlight.js").read_text(encoding="utf-8")
        code_theme = REVEAL / "plugin" / f"highlight-{args.code_theme}.css"
        if not code_theme.exists():
            avail = sorted(p.stem.replace("highlight-", "")
                           for p in (REVEAL / "plugin").glob("highlight-*.css"))
            die(f"unknown code theme '{args.code_theme}'. Available: {', '.join(avail)}")
        code_css_block = wrap_style(code_theme.read_text(encoding="utf-8"))
        plugin_scripts.append(wrap_script(hl_js))
        plugins.append("RevealHighlight")

    if want_notes:
        notes_js = (REVEAL / "plugin" / "notes.js").read_text(encoding="utf-8")
        plugin_scripts.append(wrap_script(notes_js))
        plugins.append("RevealNotes")
        log("  note: speaker-notes plugin included. The pop-out speaker view ('S' key) "
            "needs the file to be served over http (a file:// deck can't open it); "
            "presenting and PDF export are unaffected.")

    title = args.title or guess_title(slides, "Presentation")

    try:
        extra_config = json.dumps(json.loads(args.reveal_config)) if args.reveal_config else "{}"
    except json.JSONDecodeError as e:
        die(f"--reveal-config is not valid JSON: {e}")

    page = PAGE.format(
        lang=args.lang,
        title=_escape(title),
        reset_css=reset_css,
        reveal_css=reveal_css,
        theme_css=theme_css,
        code_css_block=code_css_block,
        slide_list_css=slide_list_css,
        layouts_css=layouts_css,
        hud_css=hud_css,
        slides=slides,
        reveal_js=reveal_js,
        slide_list_js=slide_list_js,
        plugin_js_block="\n".join(plugin_scripts),
        slide_number=json.dumps(args.slide_number),
        transition=args.transition,
        plugins=", ".join(plugins),
        extra_config=extra_config,
    )

    out_path = Path(args.out)
    out_path.write_text(page, encoding="utf-8")

    # Report.
    size_kb = out_path.stat().st_size / 1024
    log(f"built {out_path}  ({size_kb:.0f} KB)")
    log(f"  theme: {args.theme}   transition: {args.transition}   "
        f"highlight: {'on' if want_highlight else 'off'}   "
        f"notes: {'on' if want_notes else 'off'}")
    if stats.get("embedded"):
        log(f"  embedded {stats['embedded']} local asset(s) as data URIs")
    if stats.get("missing"):
        uniq = sorted(set(stats["missing"]))
        log(f"  WARNING: {len(uniq)} referenced asset(s) not found and left as-is:")
        for u in uniq[:10]:
            log(f"    - {u}")
        log(f"    (looked relative to {base_dir})")
    if stats.get("remote"):
        uniq = sorted(set(stats["remote"]))
        log(f"  WARNING: {len(uniq)} remote http(s) reference(s) left in — these break "
            f"offline use. Download them locally and rebuild:")
        for u in uniq[:10]:
            log(f"    - {u}")

    # Offline self-check on the emitted file.
    remote_refs = re.findall(r'(?:src|href)\s*=\s*["\']https?://[^"\']+', page)
    remote_refs += re.findall(r'url\(\s*["\']?https?://[^)]+', page)
    if remote_refs:
        log(f"  self-check: {len(remote_refs)} live http(s) reference(s) remain "
            f"(deck is NOT fully offline)")
    else:
        log("  self-check: no live external references — deck is fully self-contained ✓")


def _escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Assemble a self-contained reveal.js HTML deck from slide content.")
    ap.add_argument("--content", required=True,
                    help="HTML file with the slide <section> elements (a fragment or full doc).")
    ap.add_argument("--out", required=True, help="Output .html path.")
    ap.add_argument("--title", default=None,
                    help="Document <title>. Defaults to the first heading in the deck.")
    ap.add_argument("--theme", default="light",
                    help="Theme name (light, dark, reveal-serif, reveal-dracula, …) or a .css path.")
    ap.add_argument("--transition", default="slide",
                    choices=["none", "fade", "slide", "convex", "concave", "zoom"],
                    help="Slide transition (default: slide).")
    ap.add_argument("--highlight", default="auto", choices=["auto", "on", "off"],
                    help="Inline the code-highlighting plugin (~900KB). "
                         "auto = only when the deck has code blocks.")
    ap.add_argument("--code-theme", default="monokai",
                    help="Highlight.js theme when highlighting is on (monokai, zenburn).")
    ap.add_argument("--notes", default="auto", choices=["auto", "on", "off"],
                    help="Inline the speaker-notes plugin. auto = when <aside class='notes'> is present.")
    ap.add_argument("--slide-number", default="c/t",
                    help="reveal slideNumber option (e.g. 'c/t', 'c', or 'false').")
    ap.add_argument("--base-dir", default=None,
                    help="Directory to resolve relative asset paths from (default: the content file's dir).")
    ap.add_argument("--reveal-config", default=None,
                    help="JSON object merged into Reveal.initialize() for advanced options.")
    ap.add_argument("--lang", default="en", help="Document language attribute (default: en).")
    args = ap.parse_args()

    # slide-number: allow the literal false
    if args.slide_number.lower() == "false":
        args.slide_number = False

    build(args)


if __name__ == "__main__":
    main()
