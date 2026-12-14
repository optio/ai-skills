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

## Important — chunked file writing

Slide files are often long. When creating or editing them, **never write more than 50
lines in a single `fs_write` call**. Instead:

1. Use `fs_write` for the first ≤ 50 lines of the file.
2. Use `fs_append` for each subsequent chunk of ≤ 50 lines until the file is complete.

For edits to an existing file, prefer multiple small `str_replace` calls over one large
replacement. This prevents output-truncation errors that break the tool call entirely.

## Step 1 — Write the slide content

Create an HTML fragment file (e.g. `slides.html`) containing only the slides. Each
top-level `<section>` is one slide. Start from `templates/slides-starter.html` — copy
it and replace the content. For a menu of ready-made slide *types* (agenda, section
divider, comparison, cards, flow, stats, quote, chart, code, image, closing…), copy
from `examples/reference.html` — it demonstrates every layout helper below. Open the
built `examples/reference-deck.html` to see them rendered.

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

**Fragment animation styles** — the default `fragment` simply fades in, but you can
pick a style by adding a second class:

| Class | Effect |
|---|---|
| `fragment` | Fade in (default) |
| `fragment fade-in` | Explicit fade in |
| `fragment fade-up` | Slide up while fading in |
| `fragment fade-down` | Slide down while fading in |
| `fragment fade-left` | Slide in from the right |
| `fragment fade-right` | Slide in from the left |
| `fragment fade-in-then-out` | Fade in, then fade out on the next step |
| `fragment fade-in-then-semi-out` | Fade in, then dim to 50% on the next step |
| `fragment highlight-red` | Turn text red |
| `fragment highlight-current-red` | Red only while current |
| `fragment grow` | Scale up |
| `fragment shrink` | Scale down |
| `fragment strike` | Strikethrough |

**Use reveals sparingly.** Fragments are the exception, not the default. Most slides
should render all at once — a card grid, a stats row, or a flow reads fine fully
visible, and staged reveals on every slide quickly feel gimmicky and slow the talk
down. Reserve fragments for the **end of the deck**, where progressively revealing
*conclusions* and *recommendations* one at a time genuinely helps the audience focus
on each point as the presenter lands it. Elsewhere, leave content static unless there's
a specific reason to withhold something (e.g. a punchline, a before/after reveal). When
you do use them, keep the effect subtle — a plain `fragment` or `fade-in` — and group
elements so they reveal in logical clusters rather than one tiny piece at a time.

**Per-slide transitions** — the deck's default transition is set at build time
(`--transition slide`), but any slide can override it with `data-transition`:
```html
<section data-transition="fade">
  <h2>This slide fades in and out</h2>
</section>
```
Available values: `none`, `fade`, `slide`, `convex`, `concave`, `zoom`. You can also
set different enter/exit transitions: `data-transition="slide-in fade-out"`.

Use `fade` for section dividers, dark-background slides, quotes, and anywhere a hard
horizontal slide feels jarring. Keep `slide` (the default) for normal content flow.

**Two columns** — reveal centers content; use the `.cols` helper for side-by-side layout:
```html
<section>
  <div class="cols">
    <div>…left…</div>
    <div>…right…</div>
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
When source material contains a deep-dive on a topic (lengthy explanation, extra data,
worked examples), use vertical slides to house that depth beneath the main point. This
keeps the top-level narrative tight while making the detail accessible on demand.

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
- **Use fragments sparingly, mostly at the end.** Let most slides render all at once;
  save staged reveals for the closing conclusions/recommendations, where revealing each
  point as you land it helps the audience focus. Keep the effect subtle (`fragment` or
  `fade-in`) — reveals on every slide feel gimmicky and slow the talk down.
- **Mix transitions.** Use the default `slide` for normal flow, but switch to `fade`
  for section dividers, quote slides, and dark-background full-bleeds.
- **Contrast matters.** On a dark `data-background-color`, set light text colors.

If the user gives you dense source material (a doc, notes, a transcript), your job is to
*distill* it into slides — extract the headline points, not paste the prose.

### Layout helper classes

Every deck automatically includes a small set of utility classes for richer slide
types. They derive their colors from the theme, so the accent stays consistent
everywhere. You don't have to use them — plain HTML works — but they save hand-styling.
`examples/reference.html` shows each one in context; copy from there.

| Class | What it makes |
|---|---|
| `.overline` | Small uppercase accent label above a heading (an "eyebrow"). |
| `.hi` / `.muted` / `.lead` | Accent-colored inline emphasis / dimmed text / larger intro line. |
| `.cols` > `div` | Equal columns side by side (add `.center` to vertically center). |
| `.cards` > `.card` | A row of bordered cards (`.icon`, `<h3>`, `<p>`). |
| `.stats` > `.stat` | KPI row of big numbers (`.num`) with small labels (`.lbl`). |
| `.cmp` > `.bad` / `.good` | Two-panel red/green comparison. |
| `.flow` > `.step` + `.arrow` | Horizontal process with connectors. |
| `.toc` | Two-column numbered agenda (`.n` number, `.d` description). |
| `.quote` + `.attr` | Large pull-quote with attribution. |
| `.qcard` (+ `.who`) | Small quote card for a list of example quotes (pair with `.cols` for quotes-left / explanation-right). |
| `.chart` > `.bar` | CSS-only bar chart; set each bar's `style="height:70%"` (add `.dim` to de-emphasize, `.cap` for a label). |
| `.figure` > `<svg>` + `.legend` | Inline-SVG charts (e.g. a multi-line timeline). Color series with `.series .s1/.s2/.s3` (accent + two neutrals); `.grid`/`.axis`/`.tick` style the frame. |
| `.quadrant` | Gartner-style X/Y magic quadrant: `.q-label.tl/.tr/.bl/.br` corner labels and `.dot` points placed with `style="left:%; bottom:%"` (add `.lft` to flip a dot's label left, `.muted-dot` for non-highlighted points); wrap in `.quadrant-wrap` with `.axis-y` / `.axis-x`. |
| `.timeline` > `.milestone` | Horizontal milestone timeline (`.pt` dot, `.date`, `.txt`). |

For charts the pattern is: **author the data as an inline `<svg>`** (or positioned
`.dot`s) and let these classes color it from the theme — no chart library, fully
offline. `examples/reference.html` has a worked multi-line chart, quadrant, and timeline
to copy.

## Step 2 — Build the deck

```bash
python scripts/build_deck.py --content slides.html --out deck.html --title "My Talk"
```

The script prints what it did and ends with a self-check line. Options:

| Option | Default | Purpose |
|---|---|---|
| `--content` | *(required)* | The slide fragment file from Step 1. |
| `--out` | *(required)* | Output `.html` path. |
| `--title` | first heading | Document `<title>` / browser tab text. |
| `--transition` | `slide` | `none`, `fade`, `slide`, `convex`, `concave`, `zoom`. |
| `--highlight` | `auto` | Code highlighting. `auto` inlines it only when the deck has code (it adds ~900 KB, so leave it off otherwise). |
| `--code-theme` | `monokai` | Highlight.js code-block theme (`monokai` or `zenburn`), when highlighting is on. |
| `--notes` | `auto` | Speaker-notes plugin. `auto` = on when `<aside class="notes">` is present. |
| `--slide-number` | `c/t` | reveal `slideNumber` (`c/t`, `c`, or `false`). |
| `--base-dir` | content's dir | Where relative image paths are resolved from. |
| `--reveal-config` | `{}` | JSON merged into `Reveal.initialize()` for advanced options. |

**Theme.** The skill ships a single, deliberate theme (`assets/themes/theme.css`): a
minimal, Apple-keynote-inspired **light** look — off-white `#fafafa` canvas, near-black
**bold, tightly-tracked** headings, and one restrained **orange** accent (`#e8590c`).
"The design disappears so the message stands out." Everything (the accent on links,
overlines, KPI numbers, the progress bar, and nav arrows) is driven from this one theme,
so decks look consistent with no theme choice to make. To adjust the look, edit
`theme.css` — the layout helpers and HUD pick up its variables automatically.

## Step 3 — Verify

Trust the script's final line:
- `self-check: no live external references — deck is fully self-contained ✓` → done.
- Any `WARNING: ... remote http(s) reference(s)` → a slide links a remote asset.
  Download it locally, reference the local path, and rebuild.
- Any `WARNING: ... not found` → a local image path is wrong. Fix the path and rebuild.

To confirm it renders, open `deck.html` in a browser. If you have a headless browser
available, a screenshot of `file://…/deck.html` is a good automated check.

## Presenting & exporting (worth telling the user)

- **On-screen guide:** a subtle keyboard-hint bar sits in the bottom-left of every deck,
  with a progress bar and quiet nav arrows (bottom-right). All of it is hidden when
  exporting to PDF.
- **Navigate:** arrow keys or swipe · `Esc` slide overview · `F` fullscreen · `B` blackout.
- **Zoom:** press `Z` to cycle through three zoom modes — *default* (reveal's
  native fit-to-viewport), *out-1* (75% scale, more breathing room; the level a deck opens at), and *out-2*
  (50% scale, significant zoom-out). Only the slide content shrinks; the HUD,
  nav arrows, progress bar, and slide number stay full-size. The mode persists
  for the session.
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
