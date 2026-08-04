/*
  Slide-list overlay ("jump to slide") for the html-presentation skill.

  Press  L  to open a command-palette-style list of every slide, with the slide
  you're on highlighted. Use  Up/Down  (or j/k) to move the selection, Enter to
  jump to it, and Esc / L / click-outside to close. Clicking a row jumps too.

  Built directly against the reveal.js API (deck.getSlides / getIndices /
  slide / getCurrentSlide), so it stays in sync with vertical stacks and needs
  no configuration. Self-contained; no network use.
*/
(function () {
  "use strict";

  // reveal.js 6 exposes its API on the deck instance, not the global. The
  // template stores the instance on window.revealDeck; fall back to the global
  // for older setups.
  var deck = window.revealDeck || (typeof Reveal !== "undefined" ? Reveal : null);
  if (!deck || typeof deck.getSlides !== "function") return;

  function boot() {
    var entries = [];   // {el, h, v, isSub}
    var rows = [];       // <li> elements, parallel to entries
    var selected = 0;    // keyboard cursor index into entries

    // --- Build the overlay DOM once ---------------------------------------
    var overlay = document.createElement("div");
    overlay.className = "sl-overlay";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-label", "Slide list");
    overlay.innerHTML =
      '<div class="sl-panel">' +
      '  <div class="sl-header"><span class="sl-title">Jump to slide</span>' +
      '    <span class="sl-count"></span></div>' +
      '  <ul class="sl-list" role="listbox"></ul>' +
      '  <div class="sl-footer">' +
      '    <span><kbd>↑</kbd><kbd>↓</kbd> navigate</span>' +
      '    <span><kbd>Enter</kbd> go</span>' +
      '    <span><kbd>Esc</kbd> close</span>' +
      '  </div>' +
      '</div>';
    document.body.appendChild(overlay);
    var listEl = overlay.querySelector(".sl-list");
    var countEl = overlay.querySelector(".sl-count");

    function titleFor(el, order) {
      var explicit = el.getAttribute("data-menu-title") || el.getAttribute("data-title");
      if (explicit) return explicit.trim();
      var h = el.querySelector("h1, h2, h3, h4, h5, h6");
      if (h && h.textContent.trim()) return h.textContent.trim().replace(/\s+/g, " ");
      // Fall back to the first bit of readable text on the slide.
      var text = (el.textContent || "").trim().replace(/\s+/g, " ");
      if (text) return text.length > 60 ? text.slice(0, 57) + "…" : text;
      return "Slide " + order;
    }

    function build() {
      entries = [];
      rows = [];
      listEl.innerHTML = "";
      var slides = deck.getSlides(); // presentation order, verticals flattened
      slides.forEach(function (el, i) {
        var idx = deck.getIndices(el);
        var v = idx.v || 0;
        var isSub = v > 0;
        entries.push({ el: el, h: idx.h, v: v, isSub: isSub });

        var num = isSub ? (idx.h + 1) + "." + (v + 1) : String(idx.h + 1);
        var li = document.createElement("li");
        li.className = "sl-row" + (isSub ? " sl-sub" : "");
        li.setAttribute("role", "option");
        li.innerHTML =
          '<span class="sl-num">' + num + "</span>" +
          '<span class="sl-label"></span>';
        li.querySelector(".sl-label").textContent = titleFor(el, i + 1);
        li.addEventListener("click", function () { go(i); });
        li.addEventListener("mousemove", function () { setSelected(i, false); });
        listEl.appendChild(li);
        rows.push(li);
      });
      countEl.textContent = entries.length + " slides";
    }

    function currentIndex() {
      var cur = deck.getCurrentSlide();
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].el === cur) return i;
      }
      return 0;
    }

    function markCurrent() {
      var ci = currentIndex();
      rows.forEach(function (li, i) {
        li.classList.toggle("sl-current", i === ci);
      });
      return ci;
    }

    function setSelected(i, scroll) {
      if (i < 0) i = 0;
      if (i > entries.length - 1) i = entries.length - 1;
      selected = i;
      rows.forEach(function (li, j) {
        li.classList.toggle("sl-selected", j === i);
      });
      if (scroll !== false && rows[i]) {
        rows[i].scrollIntoView({ block: "nearest" });
      }
    }

    function isOpen() { return overlay.classList.contains("sl-open"); }

    function open() {
      // Rebuild lazily in case slide count changed, then sync highlights.
      if (rows.length !== deck.getSlides().length) build();
      var ci = markCurrent();
      overlay.classList.add("sl-open");
      setSelected(ci, true);
    }

    function close() { overlay.classList.remove("sl-open"); }

    function go(i) {
      var e = entries[i];
      if (!e) return;
      close();
      deck.slide(e.h, e.v);
    }

    // Close when clicking the backdrop (but not the panel).
    overlay.addEventListener("click", function (ev) {
      if (ev.target === overlay) close();
    });

    // --- Keyboard: capture phase so we preempt reveal's own handler -------
    function typing(t) {
      return t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable);
    }

    document.addEventListener("keydown", function (ev) {
      var k = ev.key;
      if (!isOpen()) {
        if ((k === "l" || k === "L") && !ev.metaKey && !ev.ctrlKey && !ev.altKey && !typing(ev.target)) {
          ev.preventDefault();
          ev.stopImmediatePropagation();
          open();
        }
        return;
      }
      // Overlay is open: own every relevant key so reveal doesn't also react.
      if (k === "ArrowDown" || k === "j") {
        setSelected(selected + 1);
      } else if (k === "ArrowUp" || k === "k") {
        setSelected(selected - 1);
      } else if (k === "Home") {
        setSelected(0);
      } else if (k === "End") {
        setSelected(entries.length - 1);
      } else if (k === "PageDown") {
        setSelected(selected + 8);
      } else if (k === "PageUp") {
        setSelected(selected - 8);
      } else if (k === "Enter") {
        go(selected);
      } else if (k === "Escape" || k === "l" || k === "L") {
        close();
      } else {
        return; // let anything else pass through
      }
      ev.preventDefault();
      ev.stopImmediatePropagation();
    }, true);

    build();
  }

  if (deck.isReady && deck.isReady()) boot();
  else deck.on("ready", boot);
})();
