// lightbox.js — click or tap any picture or drawing in a page's content to
// open it full-screen: wheel or pinch zooms, drag pans. A drawing is a vector
// drawing there as on the page, so it stays sharp at any size; a drawing
// therefore fits its column on the page and is enlarged here. Wired by the
// `lightbox` component entry; the build adds it to every page with a picture
// or a drawing. `data-zoom="off"` on a drawing or around it leaves it alone.
// From the keyboard: Tab reaches a picture or drawing, Enter or Space opens it.
(() => {
  const style = document.createElement("style");
  style.textContent = `
    .lb-overlay { position: fixed; inset: 0; z-index: 1000;
      background: rgba(var(--overlay-rgb, 8, 10, 14), 0.92); cursor: zoom-out;
      overflow: hidden; touch-action: none; }
    .lb-close { position: fixed; top: 10px; right: 12px; z-index: 1002; width: 40px; height: 40px;
      border-radius: 999px; border: 1px solid rgba(255,255,255,.22); cursor: pointer;
      background: rgba(var(--overlay-rgb, 8, 10, 14), 0.8); color: var(--text, #e6edf3);
      font: inherit; font-size: 20px; line-height: 1; }
    .lb-close:focus-visible { outline: 2px solid var(--accent, #39d2c0); outline-offset: 2px; }
    /* the transform is the ONLY positioner: absolute top-left origin,
       no flex centering underneath it (that double-offset put the
       image in the bottom-right corner) */
    .lb-overlay img, .lb-overlay svg { position: absolute; left: 0;
      top: 0; max-width: none; max-height: none;
      transform-origin: 0 0; cursor: grab; user-select: none;
      box-shadow: 0 8px 40px rgba(0,0,0,.6); border-radius: 4px;
      background: var(--lightbox-bg, #101319); margin: 0; }
    .lb-overlay img.lb-drag, .lb-overlay svg.lb-drag { cursor: grabbing; }
    /* The bar spans the window less a 4vw margin on each side and wraps
       whole chips; centred with left: 50% it shrank to half the window and
       broke long labels inside their chips. Only the chips take clicks, so
       a click beside them still closes the lightbox. */
    .lb-overlay .fig-chips { position: fixed; top: 12px; left: 60px;
      right: 60px; z-index: 1001; margin: 0; pointer-events: none; }
    .lb-overlay .fig-chip { pointer-events: auto; cursor: pointer; }
    /* The line spans the window and wraps in the middle; centred with
       left: 50% it shrank to half a phone's width and broke into two lines. */
    .lb-hint { position: fixed; bottom: 14px; left: 4vw; right: 4vw; text-align: center;
      color: var(--caption, #9aa4b2); font-size: 12px; font-family: inherit; pointer-events: none; }
    main img, .card img, .ptab-panel img, svg[data-zoomable] { cursor: zoom-in; }
    [data-zoom-key]:focus-visible { outline: 2px solid var(--accent, #39d2c0); outline-offset: 2px; }
  `;
  document.head.appendChild(style);

  let overlay = null, before = null, refit = null;

  function close() {
    if (overlay) { overlay.remove(); overlay = null; }
    document.removeEventListener("keydown", onKey);
    if (refit) window.removeEventListener("resize", refit);
    refit = null;
    // Focus goes back to where it was when the view opened; if that is no
    // longer shown, to the nearest part around it that takes focus.
    for (let node = before; node && node.isConnected && node !== document.body; node = node.parentElement) {
      node.focus?.({ preventScroll: true });
      if (document.activeElement === node) break;
    }
    before = null;
  }
  function onKey(e) {
    if (e.key === "Escape") return close();
    if (e.key !== "Tab" || !overlay) return;
    // Tab stays in the view: the page behind it is covered.
    const stops = [...overlay.querySelectorAll("button, [tabindex]")].filter(stop => stop.tabIndex >= 0);
    if (!stops.length) return;
    const at = stops.indexOf(document.activeElement);
    e.preventDefault();
    stops[(at + (e.shiftKey ? -1 : 1) + stops.length) % stops.length].focus();
  }

  // `from` is where focus was before a click that opened the view: the click
  // itself moves focus to the figure, which is a stop for the keyboard.
  function open(target, from = null) {
    close();
    before = from || document.activeElement;
    overlay = document.createElement("div");
    overlay.className = "lb-overlay";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "Enlarged figure");
    let img, natW, natH, chips = null;
    if (typeof target === "string") {
      img = document.createElement("img");
      img.src = target;
    } else {
      // inline SVG: clone it — vector, so the zoom stays crisp forever;
      // drop the page-layout class (max-width/margin would fight the
      // transform positioning)
      img = target.cloneNode(true);
      // A drawing's look can come from rules that name what is around it on
      // the page. The copy stands outside that, so it carries each part's
      // computed look itself. It is set as important: a page rule marked
      // important still matches the copy, and would win with a value that
      // reads something the copy's new surroundings do not have.
      const parts = [target, ...target.querySelectorAll("*")], copies = [img, ...img.querySelectorAll("*")];
      parts.forEach((part, i) => {
        const look = getComputedStyle(part), copy = copies[i];
        if (!copy || !copy.style) return;
        LOOK.forEach(name => copy.style.setProperty(name, look.getPropertyValue(name), "important"));
      });
      // A figure that brings a background of its own, such as white under dark lines, keeps it.
      const ground = getComputedStyle(target).backgroundColor;
      if (ground && !/^(transparent|rgba\(0, 0, 0, 0\))$/.test(ground)) img.style.setProperty("background-color", ground, "important");
      img.classList.remove("inline-fig");
      img.removeAttribute("data-zoomable");
      // The copy is not a stop of its own: the view's button is.
      ["tabindex", "data-zoom-key", "aria-describedby"].forEach(name => img.removeAttribute(name));
      const vb = (img.getAttribute("viewBox") || "0 0 1200 600").split(/[\s,]+/);
      natW = parseFloat(vb[2]);
      natH = parseFloat(vb[3]);
      // A drawing stretched to its box on the page has the box's shape, not its viewBox's.
      const box = target.getBoundingClientRect();
      if (img.getAttribute("preserveAspectRatio") === "none" && box.width > 0) natH = natW * box.height / box.width;
      // The copy's place and size are this view's alone, whatever the page says about the drawing.
      const own = { width: natW + "px", height: natH + "px", display: "block", position: "absolute", left: "0", top: "0",
        right: "auto", bottom: "auto", margin: "0", "min-width": "0", "min-height": "0", "max-width": "none",
        "max-height": "none", "transform-origin": "0 0", "aspect-ratio": "auto" };
      Object.entries(own).forEach(([name, value]) => img.style.setProperty(name, value, "important"));
      // same line-toggle chips as on the page, mirrored back to the
      // original figure so a toggle done while zoomed persists
      chips = window.figToggles?.buildChips(img, target) || null;
    }
    const hint = document.createElement("div");
    hint.className = "lb-hint";
    // A finger has no wheel and a phone no Esc key.
    hint.textContent = window.matchMedia?.("(pointer: coarse)").matches
      ? "pinch to zoom · drag to pan"
      : "scroll or pinch to zoom · drag to pan · double-click to reset · Esc to close";
    const shut = document.createElement("button");
    shut.type = "button";
    shut.className = "lb-close";
    shut.setAttribute("aria-label", "Close");
    shut.textContent = "×";
    shut.addEventListener("click", close);
    overlay.append(img, hint, shut);
    if (chips) overlay.appendChild(chips);
    document.body.appendChild(overlay);
    document.addEventListener("keydown", onKey);
    shut.focus({ preventScroll: true });

    // `first` is the size the view opened at; the zoom limits are counted from it.
    // `moved` says that the reader has zoomed or panned since the figure was fitted.
    let scale = 1, tx = 0, ty = 0, first = 1, moved = false, fitted = window.innerWidth;
    const within = (wanted) => Math.min(Math.max(wanted, first * NEAR), first * FAR);
    const apply = () => {
      if (!natW) { img.style.setProperty("transform", `translate(${tx}px, ${ty}px) scale(${scale})`, "important"); return; }
      // A drawing is enlarged by its own size, not stretched as a picture: a
      // line that keeps its width however large the drawing is
      // (vector-effect) then keeps it here, as it does on the page.
      img.style.setProperty("width", natW * scale + "px", "important");
      img.style.setProperty("height", natH * scale + "px", "important");
      img.style.setProperty("transform", `translate(${tx}px, ${ty}px)`, "important");
    };
    const fitInit = () => {
      const w = natW || img.naturalWidth, h = natH || img.naturalHeight;
      if (!w || !h) return;
      // The close button, the chips and the hint line keep their strips: the
      // figure opens between them, so neither lies over its edge. A window
      // too low for that gives the figure its whole height.
      let top = Math.max(shut.getBoundingClientRect().bottom, chips ? chips.getBoundingClientRect().bottom : 0) + 8;
      let bottom = window.innerHeight - hint.getBoundingClientRect().top + 8;
      if (window.innerHeight - top - bottom < window.innerHeight * 0.4) top = bottom = window.innerHeight * 0.03;
      const room = window.innerHeight - top - bottom;
      // A picture is not enlarged past its own pixels to start with; a drawing has none and fills the window.
      const fit = Math.min((window.innerWidth * 0.94) / w, room / h, natW ? Infinity : 1);
      scale = first = fit;
      moved = false;
      fitted = window.innerWidth;
      tx = (window.innerWidth - w * scale) / 2;
      ty = top + (room - h * scale) / 2;
      apply();
    };
    if (natW) fitInit();
    img.addEventListener("load", fitInit);
    // A turned phone or a resized window fits the figure again. A phone's
    // address bar that slides in or out changes the height alone: that keeps
    // what the reader has zoomed to.
    refit = () => { if (!moved || window.innerWidth !== fitted) fitInit(); };
    window.addEventListener("resize", refit);
    overlay.addEventListener("wheel", (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
      const ns = within(scale * factor);
      // zoom around the cursor
      tx = e.clientX - (e.clientX - tx) * (ns / scale);
      ty = e.clientY - (e.clientY - ty) * (ns / scale);
      scale = ns;
      moved = true;
      apply();
    }, { passive: false });
    // One pointer drags; two pinch, around the point between them.
    let drag = null, pinch = null;
    const down = new Map();
    const between = () => {
      const [a, b] = [...down.values()];
      return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, far: Math.hypot(a.x - b.x, a.y - b.y) || 1 };
    };
    img.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      down.set(e.pointerId, { x: e.clientX, y: e.clientY });
      // A pointer the browser no longer has, as in a test, cannot be captured; the gesture goes on without.
      try { img.setPointerCapture(e.pointerId); } catch (error) { /* not captured */ }
      if (down.size === 2) { drag = null; pinch = { ...between(), scale, tx, ty }; return; }
      drag = { x: e.clientX - tx, y: e.clientY - ty };
      img.classList.add("lb-drag");
    });
    img.addEventListener("pointermove", (e) => {
      if (!down.has(e.pointerId)) return;
      down.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pinch && down.size === 2) {
        const now = between();
        const ns = within(pinch.scale * now.far / pinch.far);
        tx = now.x - (pinch.x - pinch.tx) * (ns / pinch.scale);
        ty = now.y - (pinch.y - pinch.ty) * (ns / pinch.scale);
        scale = ns;
        moved = true;
        apply();
        return;
      }
      if (!drag) return;
      tx = e.clientX - drag.x;
      ty = e.clientY - drag.y;
      moved = true;
      apply();
    });
    const up = (e) => {
      down.delete(e.pointerId);
      pinch = null;
      // The finger that stays goes on dragging from where it is.
      const rest = [...down.values()][0];
      drag = rest ? { x: rest.x - tx, y: rest.y - ty } : null;
      if (!rest) img.classList.remove("lb-drag");
    };
    img.addEventListener("pointerup", up);
    img.addEventListener("pointercancel", up);
    img.addEventListener("dblclick", fitInit);
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) close();
    });
  }

  // What of a drawing's look its copy carries along.
  const LOOK = ["fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-opacity", "stroke-dasharray",
    "stroke-dashoffset", "stroke-linecap", "stroke-linejoin", "opacity", "color", "font-family", "font-size",
    "font-weight", "font-style", "font-variant-numeric", "letter-spacing", "text-anchor", "dominant-baseline",
    "paint-order", "display", "visibility", "mix-blend-mode", "vector-effect", "stroke-miterlimit", "shape-rendering"];
  const CONTROLS = "a, button, summary, input, select, textarea, label, [role=button], [role=tab], [tabindex]";
  // A picture or drawing inside one of these belongs to it: the click is its own.
  const HOLDERS = "a, button, summary, label, [role=button], [role=tab]";
  const OUTSIDE = ".lb-overlay, .diagram-wrap, .fig-chips, .reader-bar, .reader-rail, .reader-island, nav, .katex, [data-zoom=off]";
  // What is kept from a screen reader, or is there for the look alone, is no stop for the keyboard.
  const UNREAD = '[aria-hidden="true"], [role=presentation], [role=none], img[alt=""]';
  // How far out and in a figure goes, as multiples of the size it opened at.
  // Counted from there, a drawing with a small coordinate system enlarges as
  // far as one with a large one.
  const NEAR = 0.25, FAR = 25;
  // A figure smaller than this on the page is an icon or a meter, not one to enlarge.
  const WIDE = 120, HIGH = 48, PICTURE = 48;

  // The drawing a click or a pointer is on, if it is one a reader would enlarge:
  // in the page's content, large enough to be a figure and not an icon, and
  // not itself a control or inside one.
  function drawingAt(target) {
    if (!(target instanceof Element)) return null;
    let svg = target.closest("svg");
    if (!svg) return null;
    while (svg.parentElement && svg.parentElement.closest("svg")) svg = svg.parentElement.closest("svg");
    // A figure the build inlined from a file is a drawing wherever it stands and whatever its size.
    const inlined = svg.classList.contains("inline-fig");
    if (!inlined && (!svg.hasAttribute("viewBox") || !svg.closest("main, .card, .ptab-panel"))) return null;
    if (svg.closest(OUTSIDE)) return null;
    // The stop this script gave the drawing for the keyboard is not a control of the drawing's own.
    const control = target.closest(CONTROLS);
    const own = control && svg.contains(control) && !(control === svg && svg.hasAttribute("data-zoom-key"));
    if (own || svg.closest(HOLDERS)) return null;
    if (inlined) return svg;
    // A drawing fitted into a phone column is small; an icon or a meter is smaller still.
    const box = svg.getBoundingClientRect();
    return box.width >= WIDE && box.height >= HIGH ? svg : null;
  }

  // The picture a click is on, if it is one a reader would enlarge.
  function pictureAt(target) {
    const img = target instanceof Element ? target.closest("main img, .card img, .ptab-panel img") : null;
    if (!img || img.closest(".lb-overlay, [data-zoom=off]") || img.closest(HOLDERS)) return null;
    // An icon in a line of text is not a picture to enlarge.
    const shown = img.getBoundingClientRect();
    return shown.width >= PICTURE && shown.height >= PICTURE ? img : null;
  }

  // The keyboard reaches a figure through a stop of its own: Tab, then Enter
  // or Space. A figure the page gave a stop keeps it, and its keys. Whether a
  // figure is one to enlarge depends on the size it is shown at, and a chapter
  // not shown yet has none: each figure is watched, and gets its stop when it
  // is large enough and loses it when it is not.
  let how = null;
  const watched = new WeakSet();
  function keyStop(figure, large) {
    if (large === figure.hasAttribute("data-zoom-key")) return;
    if (!large) {
      // What the stop brought goes with it.
      const brought = figure.getAttribute("data-zoom-key");
      if (brought.includes("role")) figure.removeAttribute("role");
      if (brought.includes("name")) figure.removeAttribute("aria-label");
      if (brought.includes("how")) figure.removeAttribute("aria-describedby");
      figure.removeAttribute("tabindex");
      figure.removeAttribute("data-zoom-key");
      return;
    }
    if (!how) {
      how = document.createElement("span");
      how.id = "lb-how";
      // Not shown and not read in its place; a figure that names it as its description still reads it.
      how.hidden = true;
      how.textContent = "Enter or Space opens this figure enlarged.";
      document.body.appendChild(how);
    }
    const brought = [];
    if (figure.matches("svg")) {
      // A drawing without a role is read as nothing. The role of a picture hides
      // what is inside it, so a drawing with labels, links or controls gets none.
      if (!figure.hasAttribute("role") && !figure.querySelector("text, " + CONTROLS)) { figure.setAttribute("role", "img"); brought.push("role"); }
      // One without a name is named by its caption, or plainly.
      const named = figure.hasAttribute("aria-label") || figure.hasAttribute("aria-labelledby") || figure.querySelector(":scope > title");
      if (!named) {
        const caption = figure.closest("figure")?.querySelector("figcaption")?.textContent.replace(/\s+/g, " ").trim();
        figure.setAttribute("aria-label", caption ? caption.slice(0, 160) : "Figure");
        brought.push("name");
      }
    }
    if (!figure.hasAttribute("aria-describedby")) { figure.setAttribute("aria-describedby", how.id); brought.push("how"); }
    figure.setAttribute("tabindex", "0");
    figure.setAttribute("data-zoom-key", brought.join(" "));
  }
  const sizes = window.ResizeObserver ? new ResizeObserver(entries => entries.forEach(({ target, contentRect: { width, height } }) => {
    if (!target.matches("svg")) return keyStop(target, width >= PICTURE && height >= PICTURE);
    keyStop(target, target.classList.contains("inline-fig") ? width > 0 && height > 0 : width >= WIDE && height >= HIGH);
  })) : null;
  function keyStops() {
    if (!sizes) return;
    document.querySelectorAll("main svg, .card svg, .ptab-panel svg, svg.inline-fig, main img, .card img, .ptab-panel img").forEach(figure => {
      if (watched.has(figure) || figure.hasAttribute("tabindex") || figure.closest(OUTSIDE) || figure.closest(HOLDERS) || figure.closest(UNREAD)) return;
      const drawing = figure.matches("svg");
      if (drawing && (figure.parentElement.closest("svg") || !(figure.hasAttribute("viewBox") || figure.classList.contains("inline-fig")))) return;
      watched.add(figure);
      sizes.observe(figure);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", keyStops);
  else keyStops();
  // Scripts have drawn their figures by then.
  window.addEventListener("load", keyStops);

  document.addEventListener("keydown", (e) => {
    if (overlay || e.defaultPrevented || (e.key !== "Enter" && e.key !== " ")) return;
    // A held key would open the view and close it again on its button; a key with a modifier is another command.
    if (e.repeat || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey) return;
    const figure = e.target;
    if (!(figure instanceof Element) || !figure.hasAttribute("data-zoom-key")) return;
    const found = figure.matches("svg") ? drawingAt(figure) : pictureAt(figure);
    if (!found) return;
    e.preventDefault();
    open(found === figure && figure.matches("img") ? figure.currentSrc || figure.src : found);
  });

  // The pointer shows that a drawing opens, once it is over one.
  document.addEventListener("pointerover", (e) => {
    const svg = drawingAt(e.target);
    if (svg && !svg.hasAttribute("data-zoomable")) svg.setAttribute("data-zoomable", "");
  }, { passive: true });

  // Where focus was when the pointer went down, before the press moved it to a figure.
  let pressed = null;
  document.addEventListener("pointerdown", () => { pressed = document.activeElement; }, true);

  document.addEventListener("click", (e) => {
    const from = pressed;
    pressed = null;
    if (e.target.closest(".fig-chips")) return;  // chip clicks are toggles
    // A click the page already used, or the end of a text selection, opens nothing.
    if (e.defaultPrevented || String(window.getSelection?.() || "")) return;
    const svg = drawingAt(e.target);
    if (svg) return open(svg, from);
    const img = pictureAt(e.target);
    if (img) open(img.currentSrc || img.src, from);
  });
})();
