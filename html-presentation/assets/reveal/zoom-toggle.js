/*
  Zoom-toggle for the html-presentation skill.

  On large monitors the slide content fills the viewport and can feel "too
  close". Press  Z  to cycle through three zoom modes that shrink the slide
  content while keeping the HUD, nav arrows, progress bar, and slide number
  at their normal size (they live outside .slides).

  Modes:
    1. "default" — no extra scaling (reveal's native fit-to-viewport)
    2. "out-1"   — slide content scaled to 75% (the level used on page load)
    3. "out-2"   — slide content scaled to 50% (significant zoom-out)

  Implementation: reveal.js positions .slides with an inline style like
    transform: translate(-50%, -50%) scale(X)
  We intercept this after layout and multiply the scale by our zoom factor,
  keeping the translate intact so centering is preserved.

  The active mode is persisted in sessionStorage so it survives reloads.
  Self-contained; no network use.
*/
(function () {
  "use strict";

  var MODES = [
    { name: "default", scale: 1.0 },
    { name: "out-1",   scale: 0.75 },
    { name: "out-2",   scale: 0.5 }
  ];
  var STORAGE_KEY = "deckZoomMode";

  var deck = window.revealDeck || (typeof Reveal !== "undefined" ? Reveal : null);
  if (!deck) return;

  function boot() {
    var revealEl = document.querySelector(".reveal");
    var slidesEl = revealEl ? revealEl.querySelector(".slides") : null;
    if (!revealEl || !slidesEl) return;

    // Restore persisted mode or start at default.
    var stored = sessionStorage.getItem(STORAGE_KEY);
    var idx = -1;
    for (var i = 0; i < MODES.length; i++) {
      if (MODES[i].name === stored) { idx = i; break; }
    }
    if (idx < 0) idx = 1; // first load: start at the middle zoom level (out-1)

    function applyZoom() {
      var mode = MODES[idx];
      revealEl.setAttribute("data-zoom-mode", mode.name);
      sessionStorage.setItem(STORAGE_KEY, mode.name);

      if (mode.scale === 1.0) {
        // Remove our override — let reveal's native transform stand.
        slidesEl.style.removeProperty("zoom");
        return;
      }

      // Use CSS zoom which scales the element from its top-left but since
      // reveal already centers .slides via translate(-50%,-50%), the visual
      // center is preserved. CSS zoom doesn't alter the transform property.
      slidesEl.style.zoom = mode.scale;
    }

    function cycle() {
      idx = (idx + 1) % MODES.length;
      applyZoom();
    }

    // Initial application.
    applyZoom();

    // Re-apply after reveal recalculates layout (slide changes, resizes).
    deck.on("slidechanged", applyZoom);
    deck.on("resize", applyZoom);
    deck.on("ready", applyZoom);

    // Keyboard: capture phase so we preempt reveal's own handler.
    function typing(t) {
      return t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable);
    }

    document.addEventListener("keydown", function (ev) {
      if (ev.key !== "z" && ev.key !== "Z") return;
      if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
      if (typing(ev.target)) return;

      // Don't cycle if an overlay (slide list) is open.
      var overlay = document.querySelector(".sl-overlay.sl-open");
      if (overlay) return;

      ev.preventDefault();
      ev.stopImmediatePropagation();
      cycle();
    }, true);
  }

  if (deck.isReady && deck.isReady()) boot();
  else deck.on("ready", boot);
})();
