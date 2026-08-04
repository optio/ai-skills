---
name: html-presentation
description: >-
  Create polished, fully self-contained HTML slide presentations (decks) powered by
  a vendored, offline copy of reveal.js. Use this whenever the user wants to build,
  generate, or design a presentation, slide deck, slideshow, talk, pitch, lecture,
  webinar slides, or "slides" as an .html file — especially when they want a single
  file they can email, open offline, present from a browser, or export to PDF, with
  NO build tools, NO internet, and NO external dependencies. Trigger this even if the
  user just says "make me some slides about X" or "turn this into a presentation"
  without naming HTML or reveal.js. Do NOT use this for .pptx/PowerPoint files (use
  the pptx skill) or for Google Slides.
---

# HTML Presentation

Build **one self-contained `.html` file** that is a complete reveal.js slide deck:
the presentation engine, theme, fonts, images, and code highlighting are all inlined,
so the file opens with a double-click and works forever with no network connection.

The workflow is always the same:

1. **Write the slide content** as a fragment of `<section>` elements (one per slide).
2. **Build** the final deck with `scripts/build_deck.py`, which inlines everything and
   base64-embeds local images.
3. **Verify** the build reported it is fully self-contained, and fix any warnings.

You do not hand-write the `<html>`/`<head>` boilerplate or manage assets — the build
script does that. Your job is authoring good slides and choosing sensible options.

## Step 1 — Write the slide content

Create an HTML fragment file (e.g. `slides.html`) containing only the slides. Each
top-level `<section>` is one slide. Start from `templates/slides-starter.html` — copy
it and replace the content. `examples/example-slides.html` is a complete worked example.

Author with these building blocks. They all render offline; nothing here fetches anything.

**A slide, bullets, and click-to-reveal fragments**
```html
<section>
  <h2>Heading</h2>
  <ul>
    <li>Always visible</li>
    <li class="fragment">Appears on the next click</li>
  </ul>
</section>
```

**Two columns** — reveal centers content; use a flex row for side-by-side layout:
```html
<section>
  <div style="display:flex; gap:1.2em; align-items:flex-start; text-align:left;">
    <div style="flex:1;">…left…</div>
    <div style="flex:1;">…right…</div>
  </div>
</section>
```

**Images** — reference a **local path**. The build script base64-embeds it into the
file. Never link a remote `https://` image: it would break offline use, and the build
will warn you.
```html
<img src="images/chart.png" alt="Meaningful description">
```

**Full-bleed backgrounds** — put these attributes on the `<section>`:
- `data-background-color="#0f1020"`
- `data-background-gradient="linear-gradient(135deg, #14151a, #1e2749)"`
- `data-background-image="images/photo.jpg"` (embedded like any local image)

**Code with automatic syntax highlighting** — a `language-*` class turns highlighting on:
```html
<pre><code class="language-python" data-trim data-line-numbers="1|3-4">
def f(x):
    return x * 2
</code></pre>
```
`data-trim` removes leading/trailing whitespace; `data-line-numbers="1|3-4"` steps
through highlighted line ranges on each click.

**Vertical (sub-slide) stacks** — nest sections. The audience presses Down to go deeper,
then continues Right. Great for optional/appendix detail that shouldn't interrupt flow:
```html
<section>
  <section><h2>Main point</h2></section>
  <section><h3>Detail</h3></section>
</section>
```

**Speaker notes** — visible only in the speaker view, hidden from the audience:
```html
<section>
  <p>What the audience sees</p>
  <aside class="notes">Private reminder for the presenter.</aside>
</section>
```

### Make the deck look professional

Slides are a visual medium, not a document — the reason a deck fails is almost always
too much text, not too little. Keep these in mind while authoring:

- **One idea per slide.** If a slide has two headings' worth of content, split it.
- **Phrases, not paragraphs.** Bullets should be short lines the presenter expands on
  aloud. If you're writing full sentences stacked five deep, you're writing a document.
- **~6 bullets max**, ~6 words each is a good ceiling. Prefer a diagram or one bold
  number over a wall of text.
- **Let whitespace breathe.** A title slide with three lines beats one with ten.
- **Use fragments** to pace reveals so the audience listens instead of reading ahead.
- **Contrast matters.** On a dark `data-background-color`, set light text colors.

If the user gives you dense source material (a doc, notes, a transcript), your job is to
*distill* it into slides — extract the headline points, not paste the prose.

## Step 2 — Build the deck

```bash
python scripts/build_deck.py --content slides.html --out deck.html --theme dark --title "My Talk"
```

The script prints what it did and ends with a self-check line. Options:

| Option | Default | Purpose |
|---|---|---|
| `--content` | *(required)* | The slide fragment file from Step 1. |
| `--out` | *(required)* | Output `.html` path. |
| `--title` | first heading | Document `<title>` / browser tab text. |
| `--theme` | `light` | `light`, `dark`, or a vendored reveal theme (see below), or a `.css` path. |
| `--transition` | `slide` | `none`, `fade`, `slide`, `convex`, `concave`, `zoom`. |
| `--highlight` | `auto` | Code highlighting. `auto` inlines it only when the deck has code (it adds ~900 KB, so leave it off otherwise). |
| `--code-theme` | `monokai` | `monokai` or `zenburn`, when highlighting is on. |
| `--notes` | `auto` | Speaker-notes plugin. `auto` = on when `<aside class="notes">` is present. |
| `--slide-number` | `c/t` | reveal `slideNumber` (`c/t`, `c`, or `false`). |
| `--base-dir` | content's dir | Where relative image paths are resolved from. |
| `--reveal-config` | `{}` | JSON merged into `Reveal.initialize()` for advanced options. |

**Themes.** Two custom offline themes ship as the primary choices:
- `light` — minimal, Apple-keynote-inspired: off-white `#fafafa` canvas, near-black
  **bold, tightly-tracked** headings, a single restrained blue accent. "The design
  disappears so the message stands out." The best default for business/technical talks
  and anything projected in a bright room.
- `dark` — near-black background, light text, soft blue accent. Good for dim rooms,
  screenshares, and code-heavy talks.

Also available (vendored from reveal.js, fonts made offline-safe): `reveal-serif`,
`reveal-simple`, `reveal-sky`, `reveal-night`, `reveal-dracula`, `reveal-blood`.

## Step 3 — Verify

Trust the script's final line:
- `self-check: no live external references — deck is fully self-contained ✓` → done.
- Any `WARNING: ... remote http(s) reference(s)` → a slide links a remote asset.
  Download it locally, reference the local path, and rebuild.
- Any `WARNING: ... not found` → a local image path is wrong. Fix the path and rebuild.

To confirm it renders, open `deck.html` in a browser. If you have a headless browser
available, a screenshot of `file://…/deck.html` is a good automated check.

## Presenting & exporting (worth telling the user)

- **Navigate:** arrow keys or swipe · `Esc` slide overview · `F` fullscreen · `B` blackout.
- **Jump to a slide:** press `L` for a searchable-style slide list — every slide with the
  current one highlighted; `↑`/`↓` move the selection, `Enter` jumps, `Esc` closes. This
  is built into every deck automatically (no setup).
- **Deep links:** the URL hash tracks the current slide (e.g. `deck.html#/3`, or `#/3/1`
  for a vertical sub-slide), so you can bookmark or share a link that opens on an exact
  slide. This is on by default (`hash: true`).
- **Speaker view:** press `S` for a presenter window with notes, timer, and next-slide
  preview. Caveat: the pop-out speaker window needs the file served over `http://`
  (`python -m http.server` in the deck's folder), because a `file://` page can't open it.
  Plain presenting and PDF export work fine from `file://`.
- **PDF export:** open the deck with `?print-pdf` appended to the URL, then Print → Save
  as PDF (Chrome/Chromium gives the cleanest result).

## Notes & limitations

- **stdlib only.** `build_deck.py` needs just Python 3.8+ — no `pip install`.
- **File size.** A plain deck is ~180 KB. Highlighting adds ~900 KB (one time, not per
  slide). Large embedded images dominate size — downscale photos before embedding.
- **reveal.js version** is pinned in `assets/reveal/VERSION`. To upgrade, re-vendor
  `reveal.css`, `reveal.js`, and the plugins from a new release and strip any font
  `@import`s from theme CSS (the build script also strips them as a safety net).
- Full reveal.js authoring reference: https://revealjs.com — anything valid inside
  `.slides` works here, since the build just inlines the engine.
- **License.** reveal.js is vendored under its MIT license (`assets/reveal/LICENSE`).
  Generated decks contain a copy of the engine and so carry that notice with them.
