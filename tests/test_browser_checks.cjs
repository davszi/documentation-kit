/* Optional real-browser regression for the shared review helpers, and for the plot toggle
 * chips in the lightbox, which need a real browser to compute colours and line breaks.
 * Run as one owned, serialized job; requires the same Playwright/Chromium
 * environment as visual_review.cjs. No site build or application runtime.
 * DOCS_BROWSER=firefox or webkit runs the reviews of the zoom view and of the
 * reader's work in that engine, by hand; the helpers are checked in Chromium. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const engine = process.env.DOCS_BROWSER || 'chromium';
if (!['chromium', 'firefox', 'webkit'].includes(engine)) throw new Error('DOCS_BROWSER must be chromium, firefox or webkit');
const chromium = require('../node_modules/playwright')[engine];
const {visibleMedia, measureOverflow, assertHorizontalContainment, checkLayout, readerChecks, captureElement,
  settle, slideFaces, assertSlideFaces, smallText, assertTextSize, goHash} = require('../tooling/browser_checks.cjs');

const image = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="blue"/></svg>');
const broken = 'data:image/png;base64,broken';

// Use the real reader source and controls, with one, two and three authored
// chapters. These fixtures check helper scope and boundary behavior without a
// site build or a mocked navigation implementation.
async function reviewSmallReaders(browser) {
  const components = path.join(__dirname, '../theme/components');
  const [controls, css, script] = await Promise.all(['chapter-reader.html',
    'chapter-reader.css', 'chapter-reader.js'].map(file => fs.readFile(path.join(components, file), 'utf8')));
  for (const count of [1, 2, 3]) {
    const context = await browser.newContext({viewport:{width:1600,height:1000}, reducedMotion:'reduce'});
    try {
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      const url = `http://reader-fixture.test/reader-${count}.html`;
      const ids = Array.from({length:count}, (_, index) => `chapter-${index + 1}`);
      await page.route(url, route => route.fulfill({contentType:'text/html', body:`<!doctype html>
        <style>:root{--bg:#101720;--bg2:#19222d;--border:#334051;--text:#dce5ef;--muted:#bac5d5;--bright:#fff;--mono:monospace}
        *{box-sizing:border-box}body{margin:0}.layout{display:grid}.content{min-width:0}.card{padding:20px}
        ${css}</style><div id="backdrop" class="backdrop"></div><div class="layout">
        <aside id="sidebar" class="sidebar"><nav id="toc" class="toc">${ids.map(id => `<a href="#${id}">${id}</a>`).join('')}</nav></aside>
        <main class="content"><span data-reader-title="Small reader" data-reader-adapted hidden></span>${controls}
        ${ids.map(id => `<section class="card" id="${id}" data-reader-chapter><h2>${id}</h2><p>Readable chapter content.</p></section>`).join('')}
        </main></div><script>${script}</script>`}));
      await page.goto(url, {waitUntil:'load'});
      const scope = await readerChecks(page, {url, expectedChapters:count});
      assert.deepEqual(scope.chapterIds, ids);
      if (count === 1) {
        assert.equal(scope.skipped.length, 3, 'Impossible single-chapter interactions must be reported as skipped');
        assert.ok(scope.checked.includes('hash navigation reveals the only chapter'));
        assert.equal(scope.checked.includes('click next and previous chapter controls'), false);
      } else {
        assert.ok(scope.checked.includes('click next and previous chapter controls'));
        assert.ok(scope.checked.includes('hash navigation and browser back/forward restore chapters'));
        assert.ok(scope.checked.includes('two chapter arrangement and pinning preserve the held chapter'));
        if (count === 2) {
          assert.ok(scope.checked.includes('two chapter pinned navigation boundaries'));
          assert.equal(scope.skipped[0]?.label, 'pinned chapter navigation');
        } else {
          assert.ok(scope.checked.includes('pinned chapter navigation'));
          assert.deepEqual(scope.skipped, []);
        }
      }
      assert.deepEqual(errors, []);
    } finally {await context.close();}
  }
}

// The documented loop, goHash then assertSlideFaces per chapter, with the reader's chapter slide
// running: the helpers wait for it to end, so no face is measured while the strip still moves.
async function reviewFacesAfterChapterChange(browser) {
  const components = path.join(__dirname, '../theme/components');
  const [controls, css, script, faceCss] = await Promise.all(['chapter-reader.html', 'chapter-reader.css',
    'chapter-reader.js', 'slide-face.css'].map(file => fs.readFile(path.join(components, file), 'utf8')));
  const ids = ['one', 'two', 'three'];
  const url = 'http://reader-fixture.test/faces.html';
  for (const width of [390, 1600]) {
    const page = await browser.newPage({viewport:{width, height:width === 390 ? 844 : 1000}});
    try {
      await page.route(url, route => route.fulfill({contentType:'text/html', body:`<!doctype html>
        <style>:root{--bg:#101720;--bg2:#19222d;--border:#334051;--text:#dce5ef;--muted:#bac5d5;--bright:#fff;--mono:monospace}
        *{box-sizing:border-box}body{margin:0}.layout{display:grid}.content{min-width:0}.card{padding:20px}${css}${faceCss}</style>
        <div class="layout"><aside id="sidebar" class="sidebar"><nav id="toc" class="toc">${ids.map(id => `<a href="#${id}">${id}</a>`).join('')}</nav></aside>
        <main class="content"><span data-reader-title="Faces" data-reader-adapted hidden></span>${controls}
        ${ids.map(id => `<section class="card" id="${id}" data-reader-chapter><h2>${id}</h2><div class="slide-face" data-slide-face>
          <div class="slide-canvas"><p class="slide-title">A finding</p><div class="slide-main"><p>Short text.</p></div></div></div>
          <p>Chapter text.</p></section>`).join('')}</main></div><script>${script}</script>`}));
      await page.goto(url, {waitUntil:'load'});
      for (const id of ids) {
        await goHash(page, url, id);
        await assertSlideFaces(page, {within:'#' + id});
      }
    } finally {await page.close();}
  }
}

// Review findings on the reader with the real components: a page with slide faces and
// no folds shows, in All chapters, Slides without a dead All switch; a chapter written
// as a card without a heading of its own keeps its strip in One chapter, and a heading
// inside a nested card keeps its size; hidden click zones show nothing.
async function reviewReaderEdges(browser) {
  const components = path.join(__dirname, '../theme/components');
  const [controls, css, script, faceCss, faceScript] = await Promise.all(['chapter-reader.html', 'chapter-reader.css',
    'chapter-reader.js', 'slide-face.css', 'slide-face.js'].map(file => fs.readFile(path.join(components, file), 'utf8')));
  const url = 'http://reader-fixture.test/edges.html';
  const page = await browser.newPage({viewport:{width:1600, height:900}, reducedMotion:'reduce'});
  try {
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route(url, route => route.fulfill({contentType:'text/html', body:`<!doctype html>
      <style>:root{--bg:#101720;--bg2:#19222d;--panel:#141b24;--border:#334051;--text:#dce5ef;--muted:#bac5d5;--bright:#fff;--accent:#39d2c0;--mono:monospace}
      *{box-sizing:border-box}body{margin:0}.layout{display:grid}.content{min-width:0}.card{padding:20px;background:var(--panel)}${css}${faceCss}</style>
      <div id="backdrop" class="backdrop"></div><div class="layout"><aside id="sidebar" class="sidebar"><nav id="toc" class="toc">
      <a href="#one">One</a><a href="#two">Two</a><a href="#bare">Bare</a></nav></aside>
      <main class="content"><span data-reader-title="Edges" data-reader-adapted hidden></span>${controls}
      <section class="card" id="one" data-reader-chapter><h2>One</h2><div class="slide-face" data-slide-face><div class="slide-canvas">
        <p class="slide-title">A finding</p><div class="slide-main"><p>Short text.</p></div></div></div><h3>After the slide</h3><p>Text.</p></section>
      <section class="card" id="two" data-reader-chapter><h2>Two</h2><p>Chapter text.</p></section>
      <section class="card" id="bare" data-reader-chapter><p>A chapter without a heading.</p><div class="card"><h3>Nested heading</h3><p>Text.</p></div></section>
      </main></div><script>${script}</script><script>${faceScript}</script>`}));
    await page.goto(url, {waitUntil:'load'});
    await settle(page);
    const shown = selector => page.evaluate(selector => [...document.querySelectorAll(selector)].map(node => getComputedStyle(node).display !== 'none'), selector);
    assert.deepEqual(await page.evaluate(() => ['one', 'two'].map(id => getComputedStyle(document.querySelector(`#${id} .chapter-body`)).scrollbarColor)),
      ['auto', 'rgba(0, 0, 0, 0) rgba(0, 0, 0, 0)'], 'Only the open chapter draws a scroll bar');
    assert.deepEqual(await shown('.topic-peek'), [false, true], 'The first chapter shows no previous click zone');
    await page.click('[data-reader-view="full"]');
    await settle(page);
    assert.deepEqual(await shown('.reader-layer-all, [data-reader-slides]'), [false, true], 'All chapters without folds offers Slides and no All switch');
    assert.deepEqual(await shown('.topic-peek'), [false, false], 'All chapters shows no click zones');
    await page.click('[data-reader-view="single"]');
    await page.goto(url + '#bare', {waitUntil:'load'});
    await settle(page);
    const bare = await page.evaluate(() => ({strip: getComputedStyle(document.querySelector('#bare .chapter-header')).display,
      nested: parseFloat(getComputedStyle(document.querySelector('#bare h3')).fontSize),
      other: getComputedStyle(document.querySelector('#two .chapter-header')).display}));
    assert.ok(bare.strip !== 'none' && bare.other === 'none' && bare.nested < 32,
      'A chapter without its own headline keeps its strip; a nested heading keeps its size: ' + JSON.stringify(bare));
    assert.deepEqual(errors, []);
  } finally {await page.close();}
}

// The work the reader's scripts do, counted on the real components. Each of these was once
// done once per chapter or once per event, which made the browser lay the page out again
// each time: faces are all measured before any is given its room; every bridge is in the
// page before the first is measured; a scrolled chapter looks only at its own face; All
// chapters looks for the chapter at the top once per frame, and a view chosen before that
// frame still starts from it. A carousel the window does not show does not turn.
async function reviewReaderWork(browser) {
  const components = path.join(__dirname, '../theme/components');
  const [controls, css, script, faceCss, faceScript, carousel] = await Promise.all(['chapter-reader.html', 'chapter-reader.css',
    'chapter-reader.js', 'slide-face.css', 'slide-face.js', 'carousel.js'].map(file => fs.readFile(path.join(components, file), 'utf8')));
  const url = 'http://reader-fixture.test/work.html';
  const page = await browser.newPage({viewport:{width:1600, height:900}, reducedMotion:'reduce'});
  try {
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    // What the scripts measure and change, in the order they do it.
    await page.addInitScript(() => {
      const log = window.__work = [];
      const part = node => node.closest?.('section[id]')?.id || '';
      const rect = Element.prototype.getBoundingClientRect;
      Element.prototype.getBoundingClientRect = function () {
        const bridge = this.classList.contains('slide-bridge') || this.previousElementSibling?.classList.contains('slide-bridge');
        const what = this.matches('[data-slide-face]') ? 'face' : bridge ? 'bridge' : this.matches('section[data-reader-chapter], section.topic-card') ? 'chapter' : 'other';
        log.push(['measure', what, part(this)]);
        return rect.call(this);
      };
      const set = CSSStyleDeclaration.prototype.setProperty;
      CSSStyleDeclaration.prototype.setProperty = function (name, ...rest) {
        if (name === '--reader-face-lift') log.push(['room']);
        return set.call(this, name, ...rest);
      };
      const insert = Element.prototype.insertAdjacentElement;
      Element.prototype.insertAdjacentElement = function (where, node) {
        if (node.classList?.contains('slide-bridge')) log.push(['bridge in', '', part(this)]);
        return insert.call(this, where, node);
      };
    });
    const chapter = (id) => `<section class="card" id="${id}" data-reader-chapter><div class="slide-face" data-slide-face><div class="slide-canvas">
      <p class="slide-title">A finding</p><div class="slide-main"><p>Short text.</p></div></div></div><h2>${id}</h2>${'<p>Text of the chapter.</p>'.repeat(60)}</section>`;
    await page.route(url, route => route.fulfill({contentType:'text/html', body:`<!doctype html>
      <style>:root{--bg:#101720;--bg2:#19222d;--panel:#141b24;--border:#334051;--text:#dce5ef;--muted:#bac5d5;--bright:#fff;--accent:#39d2c0;--mono:monospace}
      *{box-sizing:border-box}body{margin:0}.layout{display:grid}.content{min-width:0}.card{padding:20px;background:var(--panel)}${css}${faceCss}
      .slide-face{max-width:700px}</style>
      <div id="backdrop" class="backdrop"></div><div class="layout"><aside id="sidebar" class="sidebar"><nav id="toc" class="toc">
      <a href="#one">One</a><a href="#two">Two</a><a href="#three">Three</a></nav></aside>
      <main class="content"><span data-reader-title="Work" data-reader-adapted hidden></span>${controls}
      ${chapter('one')}${chapter('two')}${chapter('three')}</main></div><script>${script}</script><script>${faceScript}</script>`}));
    await page.goto(url + '#two', {waitUntil:'load'});
    await settle(page);

    // 1. Every bridge is in the page before the first is measured.
    const start = await page.evaluate(() => window.__work.map(entry => entry.join(' ')));
    const firstIn = start.findIndex(entry => entry.startsWith('bridge in')), lastIn = start.findLastIndex(entry => entry.startsWith('bridge in'));
    assert.equal(start.filter(entry => entry.startsWith('bridge in')).length, 3, 'Each face gets its bridge');
    assert.deepEqual(start.slice(firstIn, lastIn).filter(entry => entry.startsWith('measure')), [],
      'Nothing is measured between the first bridge and the last');
    assert.ok(start.slice(lastIn).some(entry => entry.startsWith('measure bridge')), 'The bridges are measured once all are in');

    // 2. Faces are all measured before any is given its room.
    const fitted = await page.evaluate(() => {
      document.querySelectorAll('.chapter-body').forEach(body => body.style.setProperty('--reader-dock', '20px'));
      window.__work.length = 0;
      window.dispatchEvent(new Event('resize'));
      return window.__work.filter(entry => entry[0] === 'room' || entry[1] === 'face').map(entry => entry[0]);
    });
    const rooms = fitted.filter(entry => entry === 'room').length;
    assert.ok(rooms >= 2 && fitted.includes('measure'), 'Several faces are measured and get new room: ' + fitted.join(' '));
    assert.equal(fitted.lastIndexOf('measure') < fitted.indexOf('room'), true,
      'Every face is measured before the first gets its room, or the page is laid out once per chapter: ' + fitted.join(' '));

    // 3. A chapter that scrolls looks only at its own face.
    await settle(page);
    await page.evaluate(() => { window.__work.length = 0; document.querySelector('#two .chapter-body').scrollTop = 40; });
    await page.waitForFunction(() => window.__work.some(entry => entry[1] === 'bridge'));
    await settle(page);
    assert.deepEqual(await page.evaluate(() => [...new Set(window.__work.filter(entry => entry[1] === 'bridge').map(entry => entry[2]))]), ['two'],
      'Only the bridge of the chapter that scrolled is measured');

    // 4. All chapters: many scroll events in one frame are one look for the chapter at the top.
    await page.click('[data-reader-view="full"]');
    await settle(page);
    const looks = await page.evaluate(async () => {
      window.__work.length = 0;
      for (let i = 0; i < 20; i += 1) window.dispatchEvent(new Event('scroll'));
      const before = window.__work.filter(entry => entry[1] === 'chapter').length;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return [before, window.__work.filter(entry => entry[1] === 'chapter').length];
    });
    assert.deepEqual(looks, [0, 3], 'Twenty scroll events measure the three chapters once, in the next frame');
    // A view chosen before that frame still starts from the chapter the reader scrolled to.
    const chosen = await page.evaluate(() => {
      window.scrollTo(0, document.getElementById('three').getBoundingClientRect().top + window.scrollY);
      window.dispatchEvent(new Event('scroll'));
      document.querySelector('[data-reader-view="single"]').click();
      return document.querySelector('.topic-card.topic-active').id;
    });
    assert.equal(chosen, 'three', 'One chapter opens the chapter that was at the top of All chapters');
    assert.deepEqual(errors, []);
  } finally {await page.close();}

  // A carousel below the window rests; scrolled into it, it turns.
  const picture = (colour) => 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100"><rect width="200" height="100" fill="${colour}"/></svg>`);
  const show = await browser.newPage({viewport:{width:800, height:600}});
  try {
    await show.setContent(`<!doctype html><style>body{margin:0}</style><main><div style="height:3000px"></div>
      <div class="fig-carousel" data-interval="120"><img id="a" alt="" src="${picture('#234')}"><img id="b" alt="" src="${picture('#432')}"></div>
      </main><script>${carousel}</script>`);
    // Turns are counted: with two slides, every second turn shows the first again.
    await show.evaluate(() => { window.__turns = 0;
      new MutationObserver(() => { window.__turns += 1; }).observe(document.querySelector('.fc-label'), {childList:true, characterData:true, subtree:true}); });
    await show.waitForTimeout(500);
    assert.equal(await show.evaluate(() => window.__turns), 0, 'A carousel the window does not show does not turn');
    await show.evaluate(() => document.querySelector('.fig-carousel').scrollIntoView());
    await show.waitForFunction(() => window.__turns >= 2, null, {timeout: 5000});
    // A slide that takes the focus, as a stop of the zoom view does, ends the turning.
    const turns = await show.evaluate(() => { document.querySelector('.fig-carousel > .fc-active').dispatchEvent(new FocusEvent('focusin', {bubbles:true})); return window.__turns; });
    await show.waitForTimeout(500);
    assert.equal(await show.evaluate(() => window.__turns), turns, 'A carousel with the focus on a slide does not turn');
  } finally {await show.close();}
}

// Slide faces with the real slide-face stylesheet: a stacked face at 390 px that overflows
// sideways, clips text or lets a part stick out is reported; a sound face reports nothing; the
// empty band is information only; a face the page does not show is not measured. A drawing whose
// labels shrink below 11 px with the phone column has them counted and is no problem there: it
// fits its column and the reader enlarges it. The same labels below 11 px in a wide window are one.
// The zoom view with the real lightbox.js: a drawing a project wrote into its page opens with the
// look its surroundings give it, fills the window, zooms with two fingers and closes with its
// button; an icon, a drawing in a link and one marked data-zoom="off" do not open.
async function reviewZoom(browser) {
  const lightbox = await fs.readFile(path.join(__dirname, '../theme/components/lightbox.js'), 'utf8');
  const drawing = (id, extra = '') => `<svg id="${id}" viewBox="0 0 800 300" style="display:block;width:400px"${extra}>`
    + '<rect width="800" height="300" fill="#234"/><text class="muted" x="20" y="150">a label</text></svg>';
  const page = await browser.newPage({viewport:{width:1600, height:1000}});
  try {
    await page.setContent(`<!doctype html><style>body{margin:0;background:#101720}
      .plate svg .muted{fill:rgb(1, 2, 3);font-size:19px}</style><main>
      <div class="plate">${drawing('mine')}</div>
      <svg id="icon" viewBox="0 0 24 24" width="24" height="24"><rect width="24" height="24" fill="#fff"/></svg>
      <a href="#x">${drawing('linked')}</a>
      <div data-zoom="off">${drawing('off')}</div></main><script>${lightbox}</script>`);
    for (const id of ['icon', 'linked', 'off']) {
      await page.evaluate(which => document.getElementById(which).dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true})), id);
      assert.equal(await page.locator('.lb-overlay').count(), 0, `${id} does not open the zoom view`);
    }
    await page.hover('#mine');
    assert.equal(await page.locator('#mine').evaluate(svg => getComputedStyle(svg).cursor), 'zoom-in', 'The pointer shows that a drawing opens');
    // A click on a part of the drawing. Not on the label: the middle of its box can lie between two
    // letters, and WebKit then gives the click to what is under it.
    await page.click('#mine rect');
    await page.locator('.lb-overlay svg').waitFor();
    const opened = await page.evaluate(() => {
      const copy = document.querySelector('.lb-overlay svg'), label = copy.querySelector('text');
      return {fill: getComputedStyle(label).fill, size: getComputedStyle(label).fontSize, id: copy.id,
        width: copy.getBoundingClientRect().width, transform: copy.style.transform};
    });
    assert.equal(opened.fill, 'rgb(1, 2, 3)', 'The copy keeps the colour its surroundings gave the label');
    assert.equal(opened.size, '19px', 'The copy keeps the size its surroundings gave the label');
    assert.ok(opened.width > 1400, 'A drawing fills the window when it opens: ' + JSON.stringify(opened));
    // Two fingers that move apart enlarge the drawing.
    const grown = await page.evaluate(() => {
      const copy = document.querySelector('.lb-overlay svg'), before = copy.getBoundingClientRect().width;
      const fire = (type, id, x, y) => copy.dispatchEvent(new PointerEvent(type, {pointerId:id, clientX:x, clientY:y, bubbles:true, cancelable:true}));
      fire('pointerdown', 1, 700, 500); fire('pointerdown', 2, 900, 500);
      fire('pointermove', 2, 1100, 500); fire('pointerup', 2, 1100, 500); fire('pointerup', 1, 700, 500);
      return copy.getBoundingClientRect().width / before;
    });
    assert.ok(Math.abs(grown - 2) < 0.01, 'Fingers twice as far apart double the drawing: ' + grown);
    assert.deepEqual(await page.evaluate(() => { const box = document.querySelector('.lb-overlay');
      return [box.getAttribute('role'), box.getAttribute('aria-modal'), document.activeElement.className]; }),
      ['dialog', 'true', 'lb-close'], 'The zoom view is a dialog and its button has the focus');
    await page.click('.lb-close');
    assert.equal(await page.locator('.lb-overlay').count(), 0, 'The button closes the zoom view');

    // Page rules marked important, a look that reads its surroundings, a stretched drawing, a
    // figure with a ground of its own; figures and pictures inside controls or marked off.
    const picture = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100"><rect width="200" height="100" fill="#456"/></svg>');
    await page.setContent(`<!doctype html><style>body{margin:0;background:#101720}
      .face{--line:rgb(9, 8, 7)} .face svg{width:400px!important;height:100px!important}
      .face svg .line{stroke:var(--line)!important;stroke-width:2px;vector-effect:non-scaling-stroke}</style><main>
      <div class="face"><svg id="stretched" viewBox="0 0 100 100" preserveAspectRatio="none" style="display:block">
        <rect width="100" height="100" fill="#234"/><path class="line" d="M0 0L100 100" fill="none"/></svg></div>
      <svg id="ground" class="inline-fig" viewBox="0 0 400 200" style="display:block;width:300px;background-color:rgb(255, 255, 255)"><rect width="10" height="10"/></svg>
      <div data-zoom="off"><svg id="fig-off" class="inline-fig" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/></svg></div>
      <a href="#x"><svg id="fig-linked" class="inline-fig" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/></svg></a>
      <button type="button" id="holder"><img id="in-button" alt="" src="${picture}" width="200" height="100"></button>
      <p>text <img id="small" alt="" src="${picture}" width="16" height="16"></p>
      <div data-zoom="off"><img id="img-off" alt="" src="${picture}" width="200" height="100"></div>
      <figure><svg id="labelled" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/><text x="20" y="100">a label</text></svg>
        <figcaption>Figure 2.  Loss   by step.</figcaption></figure>
      <svg id="with-link" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/><a href="#x"><rect width="50" height="50"/></a></svg>
      <svg id="unread" aria-hidden="true" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/></svg>
      <svg id="for-look" role="presentation" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/></svg>
      <span class="katex"><svg id="root-sign" viewBox="0 0 400 200" style="display:block;width:300px"><rect width="400" height="200" fill="#234"/></svg></span>
      <img id="no-alt" alt="" src="${picture}" width="200" height="100">
      <img id="large" alt="A picture" src="${picture}" width="200" height="100"></main><script>${lightbox}</script>`);
    for (const id of ['fig-off', 'fig-linked', 'in-button', 'small', 'img-off', 'root-sign']) {
      await page.evaluate(which => document.getElementById(which).dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true})), id);
      assert.equal(await page.locator('.lb-overlay').count(), 0, `${id} does not open the zoom view`);
    }
    await page.focus('#holder');
    await page.evaluate(() => document.querySelector('#stretched .line').dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true})));
    await page.locator('.lb-overlay svg').waitFor();
    const stretched = await page.evaluate(() => {
      const copy = document.querySelector('.lb-overlay svg'), box = copy.getBoundingClientRect();
      return {stroke: getComputedStyle(copy.querySelector('.line')).stroke, effect: getComputedStyle(copy.querySelector('.line')).vectorEffect,
        stretch: new DOMMatrix(getComputedStyle(copy).transform).a, layout: copy.clientWidth,
        shape: Math.round(box.width / box.height * 100) / 100, width: Math.round(box.width)};
    });
    assert.equal(stretched.stroke, 'rgb(9, 8, 7)', 'An important page rule that reads the drawing\'s surroundings does not empty the copy');
    assert.equal(stretched.effect, 'non-scaling-stroke', 'A line that keeps its width on the page keeps it when enlarged');
    assert.ok(stretched.stretch === 1 && stretched.layout > 1400,
      'A drawing is enlarged by its own size and not stretched as a picture, or such a line would thicken with it: ' + JSON.stringify(stretched));
    assert.ok(stretched.shape === 4 && stretched.width > 1400 && stretched.width < 1600,
      'A stretched drawing keeps its shape on the page and fills the window, whatever size the page forces on it: ' + JSON.stringify(stretched));
    await page.keyboard.press('Escape');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'holder', 'Focus returns to where it was');
    // A real click moves focus to the figure, which is a stop; the view still returns it to where it was before.
    await page.click('#ground');
    await page.locator('.lb-overlay svg').waitFor();
    await page.keyboard.press('Escape');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'holder', 'After a click, focus returns to where it was before the click');
    await page.click('#ground');
    await page.locator('.lb-overlay svg').waitFor();
    assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('.lb-overlay svg')).backgroundColor), 'rgb(255, 255, 255)',
      'A figure keeps the ground it brings');
    await page.keyboard.press('Escape');
    await page.click('#large');
    await page.locator('.lb-overlay img').waitFor();
    await page.keyboard.press('Escape');

    // The keyboard: a figure a reader would enlarge has a stop, Enter and Space open it, Tab stays in the view.
    const stops = await page.evaluate(() => [...document.querySelectorAll('[data-zoom-key]')].map(node => node.id));
    assert.deepEqual(stops, ['stretched', 'ground', 'labelled', 'with-link', 'large'],
      'Figures to enlarge have a stop; icons, switched-off figures, figures inside controls, parts of a formula and figures kept from a screen reader have none');
    assert.deepEqual(await page.evaluate(() => { const svg = document.getElementById('stretched'), how = document.getElementById(svg.getAttribute('aria-describedby'));
      return [svg.getAttribute('role'), svg.getAttribute('aria-label'), how.textContent, how.hidden, document.documentElement.scrollHeight <= innerHeight || how.getClientRects().length === 0]; }),
      ['img', 'Figure', 'Enter or Space opens this figure enlarged.', true, true], 'A drawing with a stop has a role, a name and says what the keys do, in a line that takes no room');
    assert.deepEqual(await page.evaluate(() => ['labelled', 'with-link'].map(id => { const svg = document.getElementById(id); return [svg.getAttribute('role'), svg.getAttribute('aria-label')]; })),
      [[null, 'Figure 2. Loss by step.'], [null, 'Figure']], 'A drawing with labels or links inside gets no role that would hide them, and a caption names a drawing');
    await page.focus('#stretched');
    await page.keyboard.press('Shift+Enter');
    assert.equal(await page.locator('.lb-overlay').count(), 0, 'A key with a modifier does not open the zoom view');
    for (const [id, key, copy] of [['stretched', 'Enter', 'svg'], ['ground', ' ', 'svg'], ['large', 'Enter', 'img']]) {
      await page.focus('#' + id);
      await page.keyboard.press(key);
      await page.locator('.lb-overlay ' + copy).waitFor();
      await page.keyboard.press('Tab');
      assert.equal(await page.evaluate(() => document.activeElement.className), 'lb-close', 'Tab stays in the zoom view');
      await page.keyboard.press('Escape');
      assert.equal(await page.evaluate(() => document.activeElement.id), id, 'Focus returns to the figure the keyboard opened');
    }
    await page.click('#stretched');
    await page.locator('.lb-overlay svg').waitFor();
    await page.keyboard.press('Escape');
    // A figure that shrinks to an icon loses its stop and what the stop brought.
    await page.evaluate(() => document.querySelector('.face svg').style.setProperty('width', '20px', 'important'));
    await page.waitForFunction(() => !document.getElementById('stretched').hasAttribute('data-zoom-key'));
    assert.deepEqual(await page.evaluate(() => ['tabindex', 'role', 'aria-label', 'aria-describedby'].filter(name => document.getElementById('stretched').hasAttribute(name))),
      [], 'A drawing too small to enlarge keeps no stop, role or name of the zoom view');

    // How far a figure enlarges is counted from the size it opened at, so a
    // drawing with a small coordinate system goes as far as one with a large one.
    const reach = async (viewBox) => {
      await page.setContent(`<!doctype html><style>body{margin:0}</style><main>
        <svg id="d" viewBox="${viewBox}" style="display:block;width:400px"><rect width="100%" height="100%" fill="#234"/></svg></main><script>${lightbox}</script>`);
      await page.click('#d');
      await page.locator('.lb-overlay svg').waitFor();
      return page.evaluate(() => {
        const copy = document.querySelector('.lb-overlay svg'), first = copy.getBoundingClientRect().width;
        const turn = (deltaY) => { for (let i = 0; i < 60; i += 1) copy.dispatchEvent(new WheelEvent('wheel', {deltaY, clientX:800, clientY:500, bubbles:true, cancelable:true})); };
        turn(-100); const far = copy.getBoundingClientRect().width / first;
        turn(100); const near = copy.getBoundingClientRect().width / first;
        return [Math.round(far * 100) / 100, Math.round(near * 100) / 100];
      });
    };
    assert.deepEqual(await reach('0 0 40 20'), [25, 0.25], 'A drawing with a small coordinate system enlarges 25 times from its first size');
    assert.deepEqual(await reach('0 0 4000 2000'), [25, 0.25], 'A drawing with a large coordinate system enlarges as far');
  } finally { await page.close(); }

  // A phone on its side: the close button and the hint line keep their strips, the figure opens between them.
  for (const [width, height] of [[844, 390], [390, 844], [1600, 1000]]) {
    const phone = await browser.newPage({viewport:{width, height}, hasTouch: width < 1000});
    try {
      await phone.setContent(`<!doctype html><style>body{margin:0}</style><main>
        <svg id="tall" viewBox="0 0 800 800" style="display:block;width:300px"><rect width="800" height="800" fill="#234"/></svg>
        <svg id="wide" viewBox="0 0 2000 500" style="display:block;width:300px"><rect width="2000" height="500" fill="#234"/></svg></main><script>${lightbox}</script>`);
      for (const id of ['tall', 'wide']) {
        await phone.evaluate(which => document.getElementById(which).dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true})), id);
        await phone.locator('.lb-overlay svg').waitFor();
        const at = await phone.evaluate(() => {
          const box = (selector) => { const r = document.querySelector(selector).getBoundingClientRect(); return {left:r.left, right:r.right, top:r.top, bottom:r.bottom}; };
          const hint = document.querySelector('.lb-hint'), range = document.createRange();
          range.selectNodeContents(hint);
          return {figure: box('.lb-overlay svg'), shut: box('.lb-close'), hint: box('.lb-hint'), words: hint.textContent, coarse: matchMedia('(pointer: coarse)').matches,
            lines: new Set([...range.getClientRects()].map(rect => Math.round(rect.top))).size};
        });
        const where = `${id} at ${width}x${height}: ${JSON.stringify(at)}`;
        assert.ok(at.figure.top >= at.shut.bottom, 'The figure opens under the close button: ' + where);
        assert.ok(at.figure.bottom <= at.hint.top, 'The figure opens above the hint line: ' + where);
        assert.ok(at.figure.left >= 0 && at.figure.right <= width && at.hint.left >= 0 && at.hint.right <= width, 'Figure and hint stay in the window: ' + where);
        assert.equal(at.lines, at.coarse || width >= 1000 ? 1 : at.lines, 'The hint is one line where it fits: ' + where);
        assert.equal(/Esc|scroll/.test(at.words), !at.coarse, 'A touch screen is told what a finger can do, a desk what wheel and keys do: ' + where);
        await phone.keyboard.press('Escape');
      }
      // A turned phone fits the figure again.
      await phone.evaluate(() => document.getElementById('tall').dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true})));
      await phone.locator('.lb-overlay svg').waitFor();
      await phone.setViewportSize({width: height, height: width});
      await phone.waitForFunction(() => { const r = document.querySelector('.lb-overlay svg').getBoundingClientRect();
        return r.right <= innerWidth && r.bottom <= document.querySelector('.lb-hint').getBoundingClientRect().top && r.top >= document.querySelector('.lb-close').getBoundingClientRect().bottom; },
        null, {timeout: 5000}).catch(() => assert.fail(`A turned window fits the figure again (${width}x${height})`));
      // A height that changes alone, as when a phone's address bar slides away, keeps what the reader zoomed to.
      const kept = await phone.evaluate(async (lower) => {
        const copy = document.querySelector('.lb-overlay svg');
        copy.dispatchEvent(new WheelEvent('wheel', {deltaY:-100, clientX:100, clientY:100, bubbles:true, cancelable:true}));
        const zoomed = copy.getBoundingClientRect().width;
        return [zoomed, lower];
      }, width - 60);
      await phone.setViewportSize({width: height, height: width - 60});
      await phone.waitForTimeout(150);
      assert.equal(await phone.evaluate(() => document.querySelector('.lb-overlay svg').getBoundingClientRect().width), kept[0],
        `A change of height alone keeps the reader's zoom (${width}x${height})`);
    } finally { await phone.close(); }
  }
}

async function reviewSlideFaces(browser) {
  const css = await fs.readFile(path.join(__dirname, '../theme/components/slide-face.css'), 'utf8');
  const face = (id, main, extra = '') => `<section id="${id}"${extra}><div class="slide-face" data-slide-face><div class="slide-canvas">
    <p class="slide-eyebrow">Subject</p><p class="slide-title">A finding stated as a sentence</p>
    <div class="slide-main">${main}</div><p class="slide-scope">What the numbers cover</p></div></div></section>`;
  const sound = '<div class="slide-split"><div class="slide-tile"><b>One</b><p>Short text.</p></div>'
    + '<div class="slide-tile"><b>Two</b><p>Short text.</p></div></div>';
  const page = await browser.newPage({viewport:{width:390, height:844}});
  try {
    await page.setContent(`<!doctype html><style>body{margin:0;background:#101720;color:#dce5ef}main{padding:0 16px}${css}
      /* A page style the deck does not have: it pushes images on faces sideways. */
      #page-style img{margin-left:120px}</style><main>
      ${face('sound', sound)}
      ${face('wide', sound + '<div style="width:600px;height:20px;background:#335"></div>')}
      ${face('clipped', '<p style="height:14px;overflow:hidden;font-size:14px;line-height:20px">' + 'A long line of text that wraps. '.repeat(6) + '</p>')}
      ${face('outside', sound + '<div style="position:relative;left:-30px;width:40px;height:20px;background:#a33"></div>')}
      ${face('page-style', '<img alt="" style="display:block;width:300px;height:80px;background:#345" src="data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="80"/>') + '">', ' class="in-page"')}
      ${face('hidden', sound, ' style="display:none"')}
      ${face('labels', '<svg viewBox="0 0 1200 240" style="display:block;width:100%" role="img" aria-label="Drawing">'
        + '<rect width="1200" height="240" fill="#234"/><text x="20" y="120" font-size="16" fill="#fff">wide label</text>'
        + '<text x="600" y="120" font-size="28" fill="#fff">large <tspan font-size="14">small part</tspan></text></svg>')}
    </main>`);
    await settle(page);
    const rows = Object.fromEntries((await slideFaces(page)).map(row => [row.chapter, row]));
    assert.deepEqual(Object.keys(rows), ['sound', 'wide', 'clipped', 'outside', 'page-style', 'hidden', 'labels']);
    assert.equal(rows.sound.shown, true);
    assert.equal(rows.sound.compact, true, 'A face narrower than 720 px stacks');
    assert.deepEqual(rows.sound.problems, [], 'A sound stacked face reports nothing: ' + JSON.stringify(rows.sound));
    assert.ok(rows.wide.sideways > 200 && rows.wide.problems.some(item => /overflows sideways/.test(item)),
      'Sideways overflow is reported: ' + JSON.stringify(rows.wide));
    assert.ok(rows.clipped.clipped.length === 1 && rows.clipped.problems.some(item => /^clips text "A long line/.test(item)),
      'Clipped text is reported: ' + JSON.stringify(rows.clipped));
    assert.ok(rows.outside.outside.some(item => item.part === 'div' && item.by >= 10),
      'A part outside the face is reported: ' + JSON.stringify(rows.outside));
    assert.ok(rows['page-style'].problems.length > 0, 'A page style that pushes a part out of the face is reported in the page: '
      + JSON.stringify(rows['page-style']));
    assert.deepEqual(rows.hidden, {chapter:'hidden', shown:false, problems:[]}, 'A face the page does not show is not measured');
    assert.equal(rows.sound.drawingText, null, 'A face without an SVG drawing has no drawing text');
    const labels = rows.labels.drawingText;
    assert.ok(labels && labels.text === 'small part' && labels.px < 11 && labels.below === 3
        && !rows.labels.problems.some(item => /drawing label/.test(item)),
      'Drawing labels below 11 px at phone width are counted and are no problem: ' + JSON.stringify(rows.labels));
    // `within` limits the rows; the assertion fails with every problem and passes on a sound face.
    assert.deepEqual((await slideFaces(page, {within:'#sound'})).map(row => row.chapter), ['sound']);
    await assertSlideFaces(page, {within:'#sound'});
    await assert.rejects(() => assertSlideFaces(page, {within:'#wide'}), /wide at \d+ px: overflows sideways/);
    await assert.rejects(() => assertSlideFaces(page, {within:'#hidden'}), /Expected at least 1 shown slide face/);

    // At a wide window the face keeps 16:9; the largest empty band is reported and fails nothing.
    await page.setViewportSize({width:1600, height:1000});
    await settle(page);
    const wide = Object.fromEntries((await slideFaces(page)).map(row => [row.chapter, row]));
    assert.equal(wide.sound.compact, false);
    assert.equal(wide.sound.fits, true);
    assert.ok(wide.sound.emptyBand > 150 && wide.sound.problems.length === 0,
      'A face with little on it reports a large empty band and no problem: ' + JSON.stringify(wide.sound));
    assert.ok(wide.labels.drawingText.px >= 11 && wide.labels.drawingText.below === 0 && wide.labels.problems.length === 0,
      'The same drawing at a wide window keeps its labels at 11 px or more: ' + JSON.stringify(wide.labels));
    // A label that is too small at the full width of a chapter is a problem.
    await page.evaluate(() => { document.querySelector('#labels svg tspan').setAttribute('font-size', '6'); });
    const small = (await slideFaces(page, {within:'#labels'}))[0];
    assert.ok(small.drawingText.px < 11
        && small.problems.some(item => /^1 drawing label\(s\) render below 11 px, the smallest at [\d.]+ px: "small part"$/.test(item)),
      'A drawing label below 11 px in a wide window is reported with the smallest: ' + JSON.stringify(small));
    await page.evaluate(() => { document.querySelector('#labels svg tspan').setAttribute('font-size', '14'); });
    await page.evaluate(() => {
      document.querySelector('#sound .slide-main').insertAdjacentHTML('beforeend',
        '<div style="height:360px;background:#234"></div>');
    });
    const filled = (await slideFaces(page, {within:'#sound'}))[0];
    assert.ok(filled.emptyBand < wide.sound.emptyBand, 'Filling the canvas shrinks the empty band: ' + JSON.stringify(filled));
    return {stacked:Object.keys(rows).length, emptyBand:[wide.sound.emptyBand, filled.emptyBand]};
  } finally {await page.close();}
}

// Plot toggle chips with the real plot-toggles.js and lightbox.js: in the zoomed figure every
// dot has its series colour, as on the page, and at 390 px a long label stays on one line while
// the chip bar wraps whole chips onto new rows. PLOT_CHIP_CAPTURES=<folder> saves the zoomed
// figure at both widths for a look by eye.
async function reviewPlotToggleChips(browser) {
  const read = file => fs.readFile(path.join(__dirname, '../theme/components', file), 'utf8');
  const [toggles, lightbox] = await Promise.all(['plot-toggles.js', 'lightbox.js'].map(read));
  const labels = {joints:'Menger joints (default)', corridor:'road corridor', fit:'least-squares fit (smoothed, 5-point window)',
    samples:'measured samples', limit:'stability limit'};
  // Colours given four ways: a stroke attribute, a class styled inside the SVG, a fill on a
  // path with no stroke, and a stroke on a path inside a group.
  const svg = `<svg class="inline-fig" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300">
    <style>.corr{stroke:#76b041;fill:none}</style><rect width="600" height="300" fill="#101319"/>
    <path id="tg-joints--0" d="M20 250 L580 40" stroke="#e4572e" stroke-width="3" fill="none"/>
    <path id="tg-corridor--0" class="corr" d="M20 200 L580 200" stroke-width="3"/>
    <path id="tg-fit--0" d="M20 150 Q300 20 580 150" stroke="#29b6f6" stroke-width="3" fill="none"/>
    <path id="tg-samples--0" d="M100 100 h12 v12 h-12 z M300 80 h12 v12 h-12 z" fill="#ffc914" stroke="none"/>
    <g id="tg-limit--0"><path d="M20 60 L580 60" stroke="#b07aa1" stroke-width="2" fill="none"/></g></svg>`;
  const expected = ['rgb(228, 87, 46)', 'rgb(118, 176, 65)', 'rgb(41, 182, 246)', 'rgb(255, 201, 20)',
    'rgb(176, 122, 161)'];
  const html = `<!doctype html><style>body{margin:0;background:#0b0e13;color:#dce5ef;font:15px system-ui}
    main{padding:16px}svg.inline-fig{width:100%;height:auto}</style><main>${svg}</main>
    <script type="application/json" id="plot-toggle-labels">${JSON.stringify(labels)}</script>
    <script>${toggles}</script><script>${lightbox}</script>`;
  const chipState = (scope) => [...document.querySelectorAll(`${scope} .fig-chip`)].map(chip => {
    const range = document.createRange();
    range.selectNodeContents([...chip.childNodes].find(node => node.nodeType === Node.TEXT_NODE));
    const box = chip.getBoundingClientRect();
    return {label:chip.textContent, dot:getComputedStyle(chip.querySelector('.fig-dot')).backgroundColor,
      lines:new Set([...range.getClientRects()].map(rect => Math.round(rect.top))).size,
      top:Math.round(box.top), left:box.left, right:box.right, width:innerWidth};
  });
  const captures = process.env.PLOT_CHIP_CAPTURES;
  const results = {};
  for (const [width, height] of [[1600, 1000], [390, 844]]) {
    const page = await browser.newPage({viewport:{width, height}});
    try {
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.setContent(html);
      const onPage = await page.evaluate(chipState, 'main');
      assert.deepEqual(onPage.map(chip => chip.dot), expected, 'page chips show the series colours');
      await page.locator('main svg.inline-fig').click({position:{x:40, y:20}});
      await page.locator('.lb-overlay .fig-chip').first().waitFor();
      const zoomed = await page.evaluate(chipState, '.lb-overlay');
      assert.deepEqual(zoomed.map(chip => chip.label), Object.values(labels));
      assert.deepEqual(zoomed.map(chip => chip.dot), expected,
        `${width} px: the zoomed figure's chips show the series colours, not the grey fallback`);
      for (const chip of [...onPage, ...zoomed]) {
        assert.equal(chip.lines, 1, `${width} px: "${chip.label}" stays on one line`);
        assert.ok(chip.left >= 0 && chip.right <= chip.width + 0.5, `${width} px: "${chip.label}" stays inside the window`);
      }
      const shut = await page.evaluate(() => document.querySelector('.lb-close').getBoundingClientRect().left);
      assert.ok(zoomed.every(chip => chip.right <= shut), `${width} px: the chips stay clear of the close button`);
      const rows = new Set(zoomed.map(chip => chip.top)).size;
      if (width === 390) assert.ok(rows > 1, '390 px: the zoomed chip bar wraps whole chips onto new rows');
      // A toggle in the zoomed figure still reaches the page figure.
      await page.locator('.lb-overlay .fig-chip').first().click();
      assert.equal(await page.locator('main #tg-joints--0').evaluate(node => node.style.display), 'none');
      if (captures) {
        await fs.mkdir(captures, {recursive:true});
        await page.locator('.lb-overlay .fig-chip').first().click();
        await page.screenshot({path:path.join(captures, `plot-chips-zoomed-${width}.png`)});
      }
      assert.deepEqual(errors, []);
      results[width] = rows;
    } finally {await page.close();}
  }
  return results;
}

// smallText reads HTML text shown or hidden, generated text and SVG labels at their size on screen,
// and leaves out formulas, slide faces and what the caller names.
async function reviewSmallText(browser) {
  const page = await browser.newPage({viewport:{width:800,height:600}});
  await page.setContent(`<!doctype html><style>
    body{font:16px sans-serif} .tiny{font-size:9px} .edge{font-size:10.96px} .ok{font-size:11px}
    .mark::before{content:"NEW";font-size:8px} .dot::after{content:"\\2022";font-size:6px}
    .closed{display:none} .katex,.face,.mine{font-size:7px}
    .gone::before{content:"GONE";font-size:5px;display:none} .holder{font-size:6px}
  </style>
  <p class="tiny">nine</p><p class="tiny">nine again</p><p class="edge">rounds to eleven</p><p class="ok">eleven</p>
  <p class="mark">generated</p><p class="dot">bullet only</p>
  <div class="closed"><p class="tiny" id="hidden">hidden nine</p></div>
  <p class="gone ok">no generated text</p>
  <div class="holder"><script>var held = 1;</script><style>.held{color:red}</style><noscript>no script</noscript><template><p>kept</p></template></div>
  <span class="katex"><span>x</span></span><div class="face" data-slide-face><p>face text</p></div><p class="mine">left out</p>
  <svg id="half" width="100" height="50" viewBox="0 0 200 100"><text x="5" y="40" font-size="16">half</text><text x="5" y="80" font-size="24">big</text></svg>
  <svg id="full" width="200" height="100" viewBox="0 0 200 100"><text x="5" y="40" font-size="16">full</text></svg>`);
  const found = (await smallText(page, {ignore: '.mine'})).map(item => [item.px, item.count, item.text, item.pseudo]);
  assert.deepEqual(found, [[8, 1, '"NEW"', true], [8, 1, 'half', false], [9, 2, 'nine', false], [9, 1, 'hidden nine', false]],
    'Small text: generated text, a label in a drawing at half scale, shown and hidden HTML text; nothing else');
  assert.equal((await smallText(page)).some(item => item.text === 'left out'), true, 'Without ignore, the named text counts');
  await assert.rejects(() => assertTextSize(page, {ignore: '.mine'}), /Text below 11 px[\s\S]*8 px, 1x in p\.mark::before/,
    'assertTextSize names the size, the count and the place');
  assert.deepEqual(await assertTextSize(page, {min: 6, ignore: '.dot'}), [], 'A lower limit passes the same page');
  await page.close();
}

(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    if (engine === 'chromium') await reviewSlideFaces(browser);
    await reviewZoom(browser);
    await reviewReaderWork(browser);
    if (engine !== 'chromium') { console.log(`Verified in ${engine}: the zoom view and the reader's work.`); return; }
    await reviewSmallText(browser);
    await reviewFacesAfterChapterChange(browser);
    await reviewReaderEdges(browser);
    await reviewPlotToggleChips(browser);
    const page = await browser.newPage({viewport:{width:480,height:320}});
    await page.setContent(`<!doctype html><style>
      body {margin:0} img {width:40px;height:40px;position:absolute;left:0}
      #clip {position:absolute;left:10px;top:20px;width:300px;height:110px;overflow:auto}
      #inside {position:relative;width:900px;height:280px}
      #visible {top:0} #clipped {top:200px}
      #inactive {position:absolute;top:140px} #below {top:800px}
    </style><div id="clip"><div id="inside">
      <img id="visible" src="${image}" alt="Visible fixture">
      <img id="clipped" loading="lazy" src="${broken}" alt="Clipped broken fixture">
    </div></div>
    <div id="inactive" inert><img id="inactive-image" loading="lazy" src="${broken}" alt="Inactive fixture"></div>
    <img id="below" loading="lazy" src="${broken}" alt="Below viewport fixture">`);
    const initial = await checkLayout(page);
    assert.deepEqual(initial.images.map(item => item.id), ['visible'],
      'Inactive, below-viewport and fully clipped lazy images must not fail visible media');
    assert.equal(initial.overflow.rootOverflow, false,
      'Wide content belongs inside the local scroll region');

    // Bring the same broken lazy image into its clipping ancestor's visible
    // area. A check that uses only viewport rectangles would miss this change.
    await page.locator('#clip').evaluate(node => {node.scrollTop = 160;});
    await assert.rejects(() => visibleMedia(page, {timeout:300}),
      /Timeout|timeout/, 'A visible broken image must fail the media gate');
    await page.locator('#clipped').evaluate((node, source) => {node.src = source;}, image);
    assert.deepEqual((await visibleMedia(page)).map(item => item.id), ['clipped']);

    // A real root-level escape must fail; the intentional scroll region above
    // remains allowed. Keep this element vertically in the viewport.
    await page.evaluate(() => {
      const escape = document.createElement('div');
      escape.id = 'escape';
      escape.style.cssText = 'position:absolute;left:10px;top:180px;width:700px;height:40px';
      document.body.append(escape);
    });
    const overflow = await measureOverflow(page);
    assert.equal(overflow.rootOverflow, true);
    assert.ok(overflow.offenders.some(item => item.id === 'escape'));
    await assert.rejects(() => assertHorizontalContainment(page), /Root overflow/);
    await page.setContent(`<!doctype html><style>body{margin:0}#stage{height:120px;overflow:hidden}
      #chapter{height:100px;overflow:hidden}#chapter p{height:300px;margin:0}</style>
      <div id="stage"><section id="chapter"><div class="slide-face">face</div><p>long chapter</p></section></div>`);
    const shot = path.join(require('node:os').tmpdir(), `kit-capture-${process.pid}.png`);
    assert.equal((await captureElement(page, '#chapter', shot)).height, 100);
    const whole = await captureElement(page, '#chapter', shot, {unclip:true, hide:['.slide-face']});
    assert.equal(whole.height, 300, 'An unclipped capture shows the whole chapter without its hidden face');
    await fs.rm(shot, {force:true});
    await page.close();
    await reviewSmallReaders(browser);
    console.log('Verified shared browser helpers: stacked slide faces at 390 px (sideways overflow, clipped text, parts outside, page styles) and the empty band at 1600 px, faces measured after the reader chapter slide, text below 11 px (hidden, generated and drawing text; formulas, faces and named parts left out), plot toggle chips in the zoomed figure at 1600 and 390 px (series colours, one-line labels, wrapping bar), one/two/three-chapter scope, clipped/inactive lazy media, visible broken media, contained scrolling, root overflow, element capture.');
  } finally {await browser.close();}
})().catch(error => {console.error(error);process.exitCode = 1;});
