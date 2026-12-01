// Real-browser check of the shared shell on pages without the reader, opened
// from disk (file://), and of printing with motion left on:
// - below 900 px the closed drawer takes no keyboard focus; the menu button
//   states aria-expanded, opening moves focus into the drawer, Escape closes it
//   and returns focus to the button, which stays reachable while the drawer is open;
// - the source links and code chips of a Reference page are at least 24 px tall;
// - a long address in Reference prose, and a formula far right in a scrolling
//   table, do not widen the page;
// - printing shows no fold mid-fade.
// The other browser suites run with reduced motion, which hides a running fade.
// PAGE_SHELL_CAPTURES=<folder> also saves screenshots.
const {chromium} = require('../node_modules/playwright');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');
const {assertHorizontalContainment} = require('../tooling/browser_checks.cjs');

const kit = path.resolve(__dirname, '..');
const python = process.env.DOCS_PYTHON || 'python3';
const captures = process.env.PAGE_SHELL_CAPTURES || '';
const ADDRESS = 'https://example.org/' + 'a-long-address-without-a-break/'.repeat(6) + '0123456789abcdef'.repeat(4);
const COMMAND = 'python -m project.experiments.study --smoke --config configs/base.yaml --seeds 0 1 2 3 --out runs/smoke-check';

function run(command, args, cwd) {
  const env = {...process.env};
  delete env.DOCSITE_PROJECT_ROOT;
  delete env.GITHUB_SHA;
  return execFileSync(command, args, {cwd, env, stdio: ['ignore', 'pipe', 'pipe']}).toString();
}

function buildFixture() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'docs-kit-page-shell-'));
  run('git', ['init', '-q'], root);
  run(python, [path.join(kit, 'docsite.py'), 'init', root], kit);
  fs.mkdirSync(path.join(root, 'notes'));
  fs.writeFileSync(path.join(root, 'notes/long.md'), [
    '# Long note', '', `Prose with a bare address ${ADDRESS} in a sentence.`, '',
    `A linked address: [${ADDRESS}](${ADDRESS}).`, '', '```python', 'print("a code block")', '```', '',
    `Test the pipeline with \`${COMMAND}\` from the project root.`, '', `- In a list: \`${COMMAND}\``, '',
    '| File | Role |', '|---|---|', '| `tooling/source_pages.py` | renders a repository file |', '',
    '<pre><b><code>two  spaces\nand a second line</code></b></pre>', '',
  ].join('\n'));
  fs.writeFileSync(path.join(root, 'notes/math.md'), [
    '# Math note', '',
    '| Quantity | Meaning | Where the method uses it | Unit | Symbol |', '|---|---|---|---|---|',
    '| Lateral acceleration of the body | measured at the centre of gravity | steady-state comparison | m/s² | $a_y$ |',
    '| Yaw rate of the body | measured by the inertial unit | transient response comparison | rad/s | $\\dot\\psi$ |', '',
    `Test the pipeline with \`${COMMAND}\` from the project root.`, '',
  ].join('\n'));
  // A topic page without the reader, with the same command and a build-sheet label that keeps its code whole.
  fs.mkdirSync(path.join(root, 'docs/topics/plain'));
  fs.writeFileSync(path.join(root, 'docs/topics/plain/index.md'), [
    '+++', 'title = "Plain"', 'toc = []', 'reader = false', 'math = true', 'page_only = "a fixture"', 'page_css = ["build-sheet.css"]', '+++', '',
    '# Plain', '', `Test the pipeline with \`${COMMAND}\` from the project root.`, '',
    '<div class="bs-part"><span class="bs-label">Label with <code>code kept whole</code></span></div>', '',
    // Set in capitals by the theme; code, a formula and marked text inside keep their letters.
    '<p><span class="bs-badge">weight <code>ε</code> under 10 <span class="keep-case">ms</span> at \\(\\kappa\\)</span></p>', '',
    // An arrow label is itself a span set in capitals, so its rule also matches the spans inside it.
    '<div class="bs-arrow"><span>after <code>ε</code> in 10 <span class="keep-case">ms</span> at \\(\\kappa\\)</span></div>', '',
    '| File | Role |', '|---|---|', '| `tooling/source_pages.py` | renders a repository file |', '',
    '```python', 'print("a code block")', '```', '',
  ].join('\n'));
  // A chapter of the reader page whose headline carries a marked unit; its toolbar label repeats the headline.
  fs.appendFileSync(path.join(root, 'docs/topics/guide/index.md'), [
    '', '## A warm request <em>answers</em> in about 226 <span class="keep-case">ms</span>, cold in 2 <span class="keep-case">s</span>', '',
    'The headline and the toolbar label name the same units.', '',
    // A headline that holds a mark and no text: the reader still starts.
    '<h2 id="unnamed"><span class="keep-case"></span></h2>', '', 'A chapter whose headline is empty.', '',
  ].join('\n'));
  const config = path.join(root, 'docs/site/site.toml');
  fs.writeFileSync(config, fs.readFileSync(config, 'utf8').replace(
    '# reference_roots = ["docs"]', 'reference_roots = ["docs", "notes"]')
    + '\n[[nav]]\nlabel = "Plain"\nfile = "plain.html"\ngroup = "guide"\n'
    + '\n[[source_pages]]\nsource = "notes/math.md"\nslug = "math-note"\ntitle = "Math note"\nmath = true\n');
  run('git', ['add', '-A'], root);
  run(python, [path.join(kit, 'docsite.py'), 'build', '--project', root], kit);
  return root;
}

const drawer = page => page.evaluate(() => {
  const bar = document.getElementById('sidebar'), menu = document.getElementById('menu'), active = document.activeElement;
  return {open: document.body.classList.contains('nav-open'), expanded: menu.getAttribute('aria-expanded'),
    controls: menu.getAttribute('aria-controls'), inert: bar.inert,
    // The page behind the drawer is everything in the content but the top bar, which holds the menu button.
    contentInert: [...document.querySelector('main.content').children].filter(node => !node.classList.contains('topbar')).every(node => node.inert),
    topbarInert: !!menu.closest('[inert]'),
    focusInDrawer: !!active.closest('#sidebar'), focusOnMenu: active === menu};
});

(async () => {
  const root = buildFixture();
  const html = path.join(root, '.build/docs/html');
  const url = name => pathToFileURL(path.join(html, name)).href;
  if (captures) fs.mkdirSync(captures, {recursive: true});
  const browser = await chromium.launch({headless: true});
  const checked = [];
  try {
    // Motion stays on in every context of this suite.
    const context = await browser.newContext({viewport: {width: 390, height: 844}});
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });

    for (const name of ['index.html', 'notes.long.md.html']) {
      await page.goto(url(name));
      assert.equal(await page.evaluate(() => document.body.classList.contains('reader-enabled')), false, name + ' has no reader');
      let state = await drawer(page);
      assert.deepEqual({open: state.open, expanded: state.expanded, controls: state.controls, inert: state.inert, contentInert: state.contentInert},
        {open: false, expanded: 'false', controls: 'sidebar', inert: true, contentInert: false}, name + ': closed drawer');
      // The closed drawer is off screen; no Tab stop may land in it.
      const links = await page.locator('#sidebar a[href], #sidebar summary').count();
      assert.ok(links > 3, name + ': the drawer holds links');
      for (let stop = 0; stop < 12; stop++) {
        await page.keyboard.press('Tab');
        assert.equal(await page.evaluate(() => !!document.activeElement.closest('#sidebar')), false,
          `${name}: Tab stop ${stop + 1} lands in the closed drawer`);
      }
      await page.focus('#menu');
      await page.keyboard.press('Enter');
      state = await drawer(page);
      assert.deepEqual({open: state.open, expanded: state.expanded, inert: state.inert, contentInert: state.contentInert,
        topbarInert: state.topbarInert, focusInDrawer: state.focusInDrawer},
        {open: true, expanded: 'true', inert: false, contentInert: true, topbarInert: false, focusInDrawer: true}, name + ': open drawer');
      if (captures) { await page.waitForTimeout(250); await page.screenshot({path: path.join(captures, `390-drawer-${name}.png`)}); }
      await page.keyboard.press('Escape');
      state = await drawer(page);
      assert.deepEqual({open: state.open, expanded: state.expanded, inert: state.inert, contentInert: state.contentInert, focusOnMenu: state.focusOnMenu},
        {open: false, expanded: 'false', inert: true, contentInert: false, focusOnMenu: true}, name + ': Escape closes the drawer');
      // The menu button closes it by keyboard: the drawer covers the button for a pointer, but it stays focusable.
      await page.keyboard.press('Enter');
      assert.equal((await drawer(page)).open, true);
      await page.focus('#menu');
      assert.equal((await drawer(page)).focusOnMenu, true, name + ': the menu button takes focus while the drawer is open');
      await page.keyboard.press('Enter');
      state = await drawer(page);
      assert.deepEqual({open: state.open, expanded: state.expanded, contentInert: state.contentInert},
        {open: false, expanded: 'false', contentInert: false}, name + ': the menu button closes the drawer');
      // The backdrop closes it too, and a class another script sets is followed.
      await page.click('#menu');
      await page.mouse.click(370, 600);
      assert.equal((await drawer(page)).open, false, name + ': the backdrop closes the drawer');
      await page.evaluate(() => document.body.classList.add('nav-open'));
      await page.waitForFunction(() => !document.getElementById('sidebar').inert);
      await page.evaluate(() => document.body.classList.remove('nav-open'));
      await page.waitForFunction(() => document.getElementById('sidebar').inert
        && ![...document.querySelector('main.content').children].some(node => node.inert));
    }
    checked.push('drawer: no focus while closed, aria-expanded, focus moves in, Escape and backdrop close');

    // A wide window shows the sidebar beside the page: never inert, whatever the class says.
    await page.setViewportSize({width: 1600, height: 1000});
    await page.goto(url('notes.long.md.html'));
    assert.equal((await drawer(page)).inert, false, 'wide: the sidebar takes focus');
    const inertParts = () => page.evaluate(() => [document.getElementById('sidebar').inert,
      [...document.querySelector('main.content').children].some(node => node.inert)]);
    await page.evaluate(() => document.body.classList.add('nav-open'));
    await page.waitForTimeout(100);
    assert.deepEqual(await inertParts(), [false, false], 'wide: nothing is inert with the class set');
    if (captures) await page.screenshot({path: path.join(captures, '1600-reference.png')});
    // The window narrows and widens with the drawer open: the page behind is inert only while narrow.
    await page.setViewportSize({width: 390, height: 844});
    await page.waitForFunction(() => [...document.querySelector('main.content').children].some(node => node.inert));
    await page.setViewportSize({width: 1600, height: 1000});
    await page.waitForFunction(() => ![...document.querySelector('main.content').children].some(node => node.inert));
    assert.deepEqual(await inertParts(), [false, false], 'widened with the drawer open: nothing stays inert');
    await page.setViewportSize({width: 390, height: 844});
    checked.push('wide window: sidebar and page stay reachable, also after a resize with the drawer open');

    // Reference page: target sizes and no sideways scroll.
    await page.goto(url('notes.long.md.html'));
    await page.hover('.codeblock');
    const sizes = await page.evaluate(() => Object.fromEntries(['.source-origin a', '.cb-chips .cb-copy'].map(selector =>
      [selector, Math.min(...[...document.querySelectorAll(selector)].map(node => node.getBoundingClientRect().height))])));
    for (const [selector, height] of Object.entries(sizes)) assert.ok(height >= 24, `${selector} is ${height} px tall, below 24 px`);
    await assertHorizontalContainment(page);
    if (captures) await page.screenshot({path: path.join(captures, '390-reference.png'), fullPage: true});
    checked.push('Reference page: 24 px targets, long address wraps');

    await page.goto(url('math-note.html'));
    await page.waitForSelector('td .katex');
    const table = await page.evaluate(() => {
      const box = document.querySelector('td .katex').closest('.scroll');
      return {scrolls: box.scrollWidth > box.clientWidth, formulaLeft: document.querySelector('td .katex').getBoundingClientRect().left, width: innerWidth};
    });
    assert.ok(table.scrolls && table.formulaLeft > table.width, 'the fixture formula lies right of the window: ' + JSON.stringify(table));
    await assertHorizontalContainment(page);
    checked.push('formula in a scrolling table does not widen the page');

    // A long command as inline code wraps on a listed and on a registered Reference page and on a topic page
    // without the reader; a code block keeps its lines.
    for (const name of ['notes.long.md.html', 'math-note.html', 'plain.html']) {
      for (const width of [1440, 1100, 901]) {
        await page.setViewportSize({width, height: 900});
        await page.goto(url(name));
        const code = await page.evaluate(command => {
          const inline = [...document.querySelectorAll('.content :not(pre) > code')].filter(node => node.textContent === command);
          const block = document.querySelector('.content pre code');
          const style = selector => { const node = document.querySelector(selector); return node && getComputedStyle(node); };
          return {found: inline.length, right: Math.max(...inline.map(node => node.getBoundingClientRect().right)),
            page: document.documentElement.scrollWidth, block: block && getComputedStyle(block).whiteSpace,
            nested: style('.content pre b code')?.whiteSpace, cell: style('.content td code')?.overflowWrap,
            wraps: getComputedStyle(inline[0]).overflowWrap};
        }, COMMAND);
        assert.ok(code.found >= 1, `${name} holds the long command`);
        assert.ok(code.right <= width && code.page <= width, `${name} at ${width} px: the command reaches ${code.right} px, the page is ${code.page} px wide`);
        if (code.block) assert.equal(code.block, 'pre', 'a code block keeps its lines');
        assert.equal(code.wraps, 'anywhere', 'inline code may break inside a long word');
        if (name === 'plain.html') {
          assert.equal(await page.evaluate(() => document.body.classList.contains('reader-enabled')), false, 'the fixture page has no reader');
          assert.equal(code.cell, 'normal', 'code in a table cell of a topic page is as before');
          assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('.bs-label code')).whiteSpace), 'nowrap',
            'a build-sheet label keeps its code on one line');
          const cases = await page.evaluate(() => Object.fromEntries(['.bs-badge', '.bs-badge code', '.bs-badge .keep-case', '.bs-badge .katex']
            .map(selector => [selector, getComputedStyle(document.querySelector(selector)).textTransform])));
          assert.deepEqual(cases, {'.bs-badge': 'uppercase', '.bs-badge code': 'none', '.bs-badge .keep-case': 'none', '.bs-badge .katex': 'none'},
            'a badge is set in capitals; code, marked text and a formula inside keep their letters');
          const arrow = await page.evaluate(() => Object.fromEntries(
            ['.bs-arrow > span', '.bs-arrow code', '.bs-arrow .keep-case', '.bs-arrow .katex', '.bs-arrow .katex .mord']
              .map(selector => [selector, getComputedStyle(document.querySelector(selector)).textTransform])));
          assert.deepEqual(arrow, {'.bs-arrow > span': 'uppercase', '.bs-arrow code': 'none', '.bs-arrow .keep-case': 'none',
            '.bs-arrow .katex': 'none', '.bs-arrow .katex .mord': 'none'},
            'an arrow label is set in capitals by a rule that matches every span inside it; code, marked text and a formula keep their letters');
        }
        if (name === 'notes.long.md.html') {
          assert.equal(code.nested, 'pre', 'code deeper inside a hand-written pre keeps its lines');
          assert.equal(code.cell, 'break-word', 'code in a table cell leaves the narrowest width of its column alone');
        }
        await assertHorizontalContainment(page);
      }
    }
    checked.push('a long inline command wraps on Reference pages and on a topic page without the reader at 1440, 1100 and 901 px; code blocks, table cells and build-sheet labels are as before; code, a formula and keep-case text keep their letters in a badge set in capitals');

    // Print with motion on: the reader opens every fold; none may still fade.
    await page.setViewportSize({width: 1280, height: 900});
    await page.goto(url('guide.html'));
    await page.waitForSelector('body.reader-enabled');
    // A build sheet sets headline and toolbar label in capitals; a marked unit keeps its letters in both.
    const label = await page.evaluate(() => {
      const marks = [...document.querySelectorAll('.chapter-label .keep-case')];
      const node = marks[0]?.closest('.chapter-label');
      const headline = node?.closest('section').querySelector('.chapter-headline');
      return node && {text: node.textContent, units: marks.map(mark => mark.textContent), label: getComputedStyle(node).textTransform,
        unit: [...new Set(marks.map(mark => getComputedStyle(mark).textTransform))], children: node.children.length,
        headline: headline.textContent.trim(), headlineUnit: getComputedStyle(headline.querySelector('.keep-case')).textTransform,
        plain: [...document.querySelectorAll('.chapter-label')].filter(other => other !== node && other.children.length).length};
    });
    assert.deepEqual(label, {text: 'A warm request answers in about 226 ms, cold in 2 s', units: ['ms', 's'], label: 'uppercase', unit: ['none'],
      children: 2, headline: 'A warm request answers in about 226 ms, cold in 2 s', headlineUnit: 'none', plain: 0},
      'the toolbar label repeats the headline with its marked units and no other markup');
    checked.push('a chapter label set in capitals keeps the marked units of its headline');
    await page.emulateMedia({media: 'print'});
    const print = await page.evaluate(() => {
      window.dispatchEvent(new Event('beforeprint'));
      const folds = [...document.querySelectorAll('details.fold[open] > .fold-content')];
      return {folds: folds.length, fading: folds.filter(node => node.getAnimations().some(a => a.playState === 'running')).length,
        pale: folds.filter(node => Number(getComputedStyle(node).opacity) < 1).length};
    });
    assert.ok(print.folds > 0, 'printing opens the folds');
    assert.deepEqual({fading: print.fading, pale: print.pale}, {fading: 0, pale: 0}, 'print shows no fold mid-fade: ' + JSON.stringify(print));
    await page.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    await page.emulateMedia({media: 'screen'});
    checked.push(`print: ${print.folds} folds open, none fading`);

    assert.deepEqual(errors, []);
    await context.close();
    console.log(JSON.stringify({checked, result: 'pass'}));
  } finally {
    await browser.close();
    fs.rmSync(root, {recursive: true, force: true});
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
