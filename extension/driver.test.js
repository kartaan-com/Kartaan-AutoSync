/* Checks for the ten things the Python side asks of a page.
 *
 * Run: node extension/driver.test.js
 *
 * **THIS IS THE FILE THAT DID NOT EXIST BEFORE.** The reference drove both
 * portals from about 3,800 lines of JavaScript with no checks at all, because
 * none of it could run without a real login and a real portal. Every failure it
 * had for three months was a button that had moved, found days later by a
 * seller noticing missing data. The whole reason the driver holds no knowledge
 * is so that what it DOES hold -- counting, refusing, waiting, reporting -- can
 * be read by a checks file on an ordinary machine with no account.
 *
 * The things only this can prove:
 *
 *   - **A BUTTON WITH A SPAN INSIDE IT IS ONE THING, NOT TWO.** Without that
 *     rule every ordinary lookup would refuse as ambiguous and nothing would
 *     ever be clicked;
 *   - **TWO THINGS READING THE SAME WORDS ANSWER TWO.** That is the nine-day
 *     payments outage, and it is the single reason `find` answers a count;
 *   - **A PAGE PART-WAY THROUGH DRAWING IS NOT A PAGE THAT IS SIGNED OUT.**
 *     Across 71 real occurrences in the reference's log, 54 were the first and
 *     harmless;
 *   - **A SWITCHED-OFF BUTTON IS SAID, NOT SILENTLY CLICKED AT.**
 */

import { FakeNode, installFakeBrowser } from '../test/fake-browser.js';
import {
  BY_A_REAL_BUTTON,
  BY_PRESSABLE_TEXT, BY_ROLE_AND_TEXT, BY_TEST_ID, BY_TEXT, BY_THE_CONTROL_BESIDE,
  BY_THE_BUTTON_BESIDE, BY_THE_LINK_ENDING, BY_THE_LABEL_IN_TEST_ID,
  CAUGHT_A_FILE, THE_CALLS, ASKED_ONLY_BY_THE_WALK,
  pageDoor, theCatcherSaid, theExtensionIsGone, aFileReallyComesFrom,
  DECLINED_A_LINK, looksLikeASpreadsheet, onThePlatformsOwnSite, whatThePageTriedToOpen,
  aBannerRecorder, whatABannerSays,
} from './driver.js';

process.on('uncaughtException', (err) => {
  console.log(`FAIL  the checks stopped part way through: ${(err && err.message) || String(err)}`);
  process.exit(1);
});
process.on('unhandledRejection', (err) => {
  console.log(`FAIL  something was waited on and never came back: ${(err && err.message) || String(err)}`);
  process.exit(1);
});

let failures = 0;
let ran = 0;

/* IF THIS FILE STOPS BEFORE ITS TALLY, THE RUN MUST NOT READ AS A CLEAN PASS.
 * Everything below waits on something, so stopping half way is the likely
 * shape of a failure here rather than an unlikely one. */
let reachedTheEnd = false;
process.on('exit', (code) => {
  if (reachedTheEnd || code !== 0) return;
  console.log('FAIL  the checks stopped before the end -- something they waited on never came back');
  process.exitCode = 1;
});

function check(name, passed) {
  ran++;
  console.log(`${passed ? 'PASS' : 'FAIL'}  ${name}`);
  if (!passed) failures++;
}

/** What a call refused with, or empty text if it did not refuse. */
function said(fn) {
  try {
    fn();
  } catch (wrong) {
    return (wrong && wrong.message) || String(wrong);
  }
  return '';
}

/** The same, for a call that waits before it refuses. */
async function saidAfterWaiting(fn) {
  try {
    await fn();
  } catch (wrong) {
    return (wrong && wrong.message) || String(wrong);
  }
  return '';
}

/* ---------------------------------------------------------- building a page */

function monthKeyOf(y, m) { return y * 12 + (m - 1); }

/** One thing on a page. `box` is where the browser painted it -- a real one
 *  gives a menu that is not showing no size at all, and that is what tells it
 *  apart from one that is. */
function thing(tag, text, { box, ...properties } = {}) {
  const made = new FakeNode(tag);
  if (text) made.textContent = text;
  for (const [name, value] of Object.entries(properties)) {
    if (name === 'attrs') for (const [a, v] of Object.entries(value)) made.setAttribute(a, v);
    else made[name] = value;
  }
  if (box) made.setRect(box);
  return made;
}

const NOT_PAINTED = { top: 0, bottom: 0, left: 0, right: 0, width: 0, height: 0 };
const BIG = { top: 0, bottom: 400, left: 0, right: 600, width: 600, height: 400 };

/* **HIS OWN EVIDENCE.** Signed out, Flipkart serves its public marketing site,
 * whose menu reads these four words. A signed-in page mid-draw shows the
 * seller's own top bar and none of them. */
const PUBLIC_MENU = ['Sell Online', 'Fees and Commission', 'Grow', 'Shopsy'];

function aPage() {
  return installFakeBrowser({ width: 1280, height: 800 });
}

function doorOn({ go = async () => {}, takeFile = async () => null } = {}) {
  return pageDoor({ go, takeFile, signedOutSigns: PUBLIC_MENU });
}

/** Every date box on a page, for reading back what was put into them. */
function everyDateBox(page) {
  const found = [];
  const walk = (node) => {
    if (node.tagName === 'input' && node.type === 'date') found.push(node);
    for (const child of node.children) walk(child);
  };
  walk(page.body);
  return found;
}

/* ------------------------------------------------------- the contract itself */

{
  const page = aPage();
  const door = doorOn();
  /* **THESE TWO SAID EIGHT UNTIL `wait` WAS ADDED AND NINE UNTIL `click_away`
   * WAS, and they are rewritten with each change rather than deleted for going
   * red.** The ninth asks the page nothing -- Meesho builds an orders export on
   * its own servers and the page shows nothing at all while it happens. The
   * tenth NAMES nothing: shutting a menu is a click where nothing is, and it is
   * its own instruction because pressing the opener a second time is a guess
   * that it toggles. */
  /* **AND THE ONE QUESTION ONLY THE WALK ASKS, NAMED SEPARATELY (2026-09-14).**
   * `where_they_sit` is not a call the Python side makes, so it is not in the
   * eleven -- and a door growing a twelfth thing nobody named still goes red. */
  /* **AND TWO MORE ONLY THE WALK ASKS, HIS RULING OF 2026-09-14:** the banners the
   * page showed, and shutting pop-ups before a page's first step. Named, and
   * still kept out of the Python eleven. */
  check('the door answers exactly the eleven Python calls and the three the walk asks',
    JSON.stringify(Object.keys(door).sort())
      === JSON.stringify([...THE_CALLS, ...ASKED_ONLY_BY_THE_WALK].sort()));
  check('and no walk-only question is dressed up as a Python call',
    ASKED_ONLY_BY_THE_WALK.length === 9
      && ASKED_ONLY_BY_THE_WALK.every((one) => !THE_CALLS.includes(one))
      && ['where_they_sit', 'banners_seen', 'close_pop_ups', 'type_in', 'try_signing_in', 'row_texts', 'new_rows', 'click_the_new_row', 'rows_listed']
        .every((one) => ASKED_ONLY_BY_THE_WALK.includes(one)));
  check('and there are eleven of them', THE_CALLS.length === 11);
  /* **THE ELEVENTH IS THE ONLY ONE THAT BRINGS A VALUE BACK.** Everything else
   * presses, waits or counts. Meesho sells no export of the day's views. */
  check('and the eleventh is the one that reads a number off a page',
    THE_CALLS.includes('read_number'));
  check('the names are spelt the way the Python side spells them',
    THE_CALLS.includes('pick_range') && THE_CALLS.includes('needs_signing_in')
    && THE_CALLS.includes('take_file') && THE_CALLS.includes('page_text')
    && THE_CALLS.includes('wait') && THE_CALLS.includes('click_away'));
  check('a page is there to be read', page.body.tagName === 'body');
}

{
  /* **THE ONE CALL THAT ASKS THE PAGE NOTHING, AND IT REALLY HAS TO PASS TIME.**
   * A `wait` that returned at once would leave the recipe reading as though it
   * had waited thirty-five seconds for Meesho to build a file while reloading
   * the page instantly -- which is the fault it exists to fix, wearing the fix's
   * own name. Driven with a fiftieth of a second rather than read.
   *
   * **SECONDS, NOT MILLISECONDS.** Every other patience on a step is in seconds,
   * and a `wait` that took milliseconds would make `patience=35` a thirty-fifth
   * of a second -- indistinguishable from no wait at all, and green everywhere. */
  const door = doorOn();
  const started = Date.now();
  await door.wait(0.05);
  const took = Date.now() - started;
  check('waiting passes real time', took >= 45);
  check('and it is counted in seconds, not in milliseconds', took < 5000);
  /* Nothing, and a number that is not one, are nought rather than for ever. A
   * step whose wait never returned would hang the walk with nothing to say. */
  const alsoStarted = Date.now();
  await door.wait(undefined);
  await door.wait(-3);
  check('and nothing to wait for is no wait at all, never a walk that hangs',
    Date.now() - alsoStarted < 1000);
}

{
  /* **THE ONE CALL THAT NAMES NOTHING, AND IT REALLY HAS TO CLICK.**
   *
   * **THIS IS THE REFERENCE'S OWN GESTURE** (`content/meesho.js:865`,
   * `document.body.click()`): a portal menu is shut by clicking OUTSIDE it,
   * which is what every one of them listens for. It is here as its own call, and
   * not as a second press of whatever opened the menu, because a second press is
   * a guess that the control toggles -- and a wrong guess is silent. Both
   * presses do nothing, the list is never redrawn, and six rounds of it look
   * exactly like a night that works.
   *
   * **AND IT MUST NOT PRESS ANYTHING ON THE PAGE.** A click that landed on a
   * control would be a button pressed that no recipe ever asked for. */
  const page = aPage();
  const door = doorOn();
  let bodyHeard = 0;
  let buttonHeard = 0;
  const button = thing('button', 'Export data', { box: BIG });
  button.addEventListener('click', () => { buttonHeard += 1; });
  page.body.append(button);
  page.body.addEventListener('click', () => { bodyHeard += 1; });

  door.click_away();
  check('clicking away really clicks, and it clicks the page itself', bodyHeard === 1);
  check('and it presses nothing that is on the page', buttonHeard === 0);
}

{
  /* THE TWO HANDED IN ARE PASSED STRAIGHT THROUGH, not wrapped. Anything this
   * added around them would be a second place for a rule to live. */
  const went = [];
  const door = doorOn({ go: async (where) => { went.push(where); }, takeFile: async () => 'bytes' });
  check('going somewhere is the one it was handed', typeof door.go === 'function');
  await door.go('https://example.test/panel');
  check('and it is called with the address it was given', went[0] === 'https://example.test/panel');
  check('taking the file is the one it was handed', (await door.take_file()) === 'bytes');
}

{
  check('a door with no way of going anywhere is refused',
    said(() => pageDoor({ takeFile: async () => null, signedOutSigns: PUBLIC_MENU }))
      .includes('going to an address'));
  check('a door with no way of taking a file is refused',
    said(() => pageDoor({ go: async () => {}, signedOutSigns: PUBLIC_MENU }))
      .includes('taking the file'));
  /* A door that cannot tell it has been signed out would report every report as
   * a broken button, which is how the reference's queue died on the spot. */
  check('a door with no signed-out words at all is refused',
    said(() => pageDoor({ go: async () => {}, takeFile: async () => null }))
      .includes('could never tell that somebody has been signed out'));
  check('and so is one with only a single word to go on',
    said(() => pageDoor({ go: async () => {}, takeFile: async () => null, signedOutSigns: ['Grow'] }))
      .includes('could never tell that somebody has been signed out'));
  check('two is enough to build one',
    said(() => pageDoor({ go: async () => {}, takeFile: async () => null, signedOutSigns: ['Grow', 'Shopsy'] })) === '');
}

{
  /* A content script starts running before the page it was put into has a body.
   * Asked then, everything here would report an empty page -- which reads
   * exactly like a portal that has renamed every button. */
  aPage();
  const door = doorOn();
  const wasThere = globalThis.document;
  globalThis.document = undefined;
  check('with no page there at all it refuses rather than reporting an empty one',
    said(() => door.page_text()).includes('no page here to read'));
  globalThis.document = { body: null };
  check('and a page with nothing in it yet is refused the same way',
    said(() => door.page_text()).includes('no page here to read'));
  globalThis.document = wasThere;
  check('and once the page is back it reads it', door.page_text() === '');
}

/* ------------------------------------------------------------ counting things */

{
  const page = aPage();
  const door = doorOn();
  /* A BUTTON WITH A SPAN INSIDE IT. This is what nearly every real portal
   * button is, and counted plainly it matches at the span, at the button and at
   * everything wrapping them. */
  const button = thing('button');
  button.append(thing('span', 'Download Orders Data'));
  page.body.append(button);

  check('a button with words inside a span is one thing, not several',
    (await door.find(BY_TEXT, 'Download Orders Data')) === 1);
  check('and asked for a control, it is still one thing',
    (await door.find(BY_ROLE_AND_TEXT, 'Download Orders Data')) === 1);
  check('something that is not there at all answers none',
    (await door.find(BY_TEXT, 'Download Returns Data')) === 0);
}

{
  const page = aPage();
  const door = doorOn();
  /* **THE NINE-DAY OUTAGE, BUILT AS IT REALLY WAS.** A chart legend reading
   * "Payments to Date", earlier in the page than the menu item of the same
   * name. The reference took the first match. */
  page.body.append(thing('span', 'Payments to Date'));
  page.body.append(thing('button', 'Payments to Date'));

  check('two things reading the same words answer two, not one',
    (await door.find(BY_TEXT, 'Payments to Date')) === 2);
  check('and nothing is clicked when it is two',
    said(() => door.click(BY_TEXT, 'Payments to Date')).includes('2 things'));
  check('the refusal says which words could not be settled',
    said(() => door.click(BY_TEXT, 'Payments to Date')).includes('Payments to Date'));
  check('and that nothing was clicked, so nobody goes looking for what it did',
    said(() => door.click(BY_TEXT, 'Payments to Date')).includes('Nothing was clicked'));
  /* ASKED FOR A CONTROL, the legend is not one -- which is the fix as well as
   * the trap. */
  check('asked for a control, a chart legend is not one of them',
    (await door.find(BY_ROLE_AND_TEXT, 'Payments to Date')) === 1);
}

{
  const page = aPage();
  const door = doorOn();
  const showing = thing('button', 'Export');
  const waitingToBeShown = thing('button', 'Export', { box: NOT_PAINTED });
  page.body.append(showing, waitingToBeShown);
  check('a menu the browser has not painted is not counted',
    (await door.find(BY_TEXT, 'Export')) === 1);

  const hidden = thing('button', 'Export', { hidden: true });
  page.body.append(hidden);
  check('nor one the page says is hidden', (await door.find(BY_TEXT, 'Export')) === 1);

  /* Wide and no height at all is a collapsed menu, not a button on the page. */
  page.body.append(thing('button', 'Export', {
    box: { top: 0, bottom: 0, left: 0, right: 300, width: 300, height: 0 },
  }));
  check('nor one with width but no height', (await door.find(BY_TEXT, 'Export')) === 1);
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('button', 'Download Listings Report'));
  check('an exact match does not answer to a longer name',
    (await door.find(BY_TEXT, 'Download')) === 0);
  check('a loose match does', (await door.find(BY_TEXT, 'Download', false)) === 1);
  check('capitals do not decide it',
    (await door.find(BY_TEXT, 'download listings report')) === 1);
  check('and the words are read with the spacing squeezed out',
    (await door.find(BY_TEXT, '  Download   Listings Report ')) === 1);
}

{
  const page = aPage();
  const door = doorOn();
  /* Words laid out across several lines, the way a portal writes them. */
  const button = thing('button');
  button.append(thing('span', 'Request New\n   Report'));
  page.body.append(button);
  check('a button whose words run over two lines still matches the phrase',
    (await door.find(BY_ROLE_AND_TEXT, 'Request New Report')) === 1);
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('div', 'Submit', { attrs: { role: 'button' } }));
  check('something that says it is a button counts as a control',
    (await door.find(BY_ROLE_AND_TEXT, 'Submit')) === 1);
  page.body.replaceChildren(thing('div', 'Submit'));
  check('and a plain box of words does not',
    (await door.find(BY_ROLE_AND_TEXT, 'Submit')) === 0);
  page.body.replaceChildren(thing('input', '', { type: 'submit', value: 'Submit' }));
  check('a button drawn as an input is found by the words on it',
    (await door.find(BY_ROLE_AND_TEXT, 'Submit')) === 1);
  page.body.replaceChildren(thing('input', '', { type: 'button', value: 'Submit' }));
  check('and so is one of the other kind of input button',
    (await door.find(BY_ROLE_AND_TEXT, 'Submit')) === 1);
  /* A box somebody types into is not something to press, however it is
   * labelled. */
  page.body.replaceChildren(thing('input', '', { type: 'text', value: 'Submit' }));
  check('but a box somebody types into is not a control',
    (await door.find(BY_ROLE_AND_TEXT, 'Submit')) === 0);
}

{
  /* **AND NOT SOMETHING PRESSABLE EITHER, HOWEVER ITS CURSOR IS STYLED -- HIS
   * OWN ADS FSN REPORT, 2026-09-14.** It refused three times on "2 things match
   * Consolidated FSN Report", and the refusal named them: the Report Type list's
   * own SEARCH BOX, pointer cursor, holding the report's name as its value; and
   * the real option, a `div` in the popover. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const search = thing('input', '', { type: 'text', value: 'Consolidated FSN Report' });
  search.style.cursor = 'pointer';
  search.click = () => pressed.push('the search box');
  const popover = thing('div', '', { attrs: { id: 'popover-content' } });
  const option = thing('div', 'Consolidated FSN Report');
  option.style.cursor = 'pointer';
  option.click = () => pressed.push('the option');
  popover.append(option);
  page.body.append(search, popover);
  check('a search box holding the words is not a pressable match for them',
    (await door.find(BY_PRESSABLE_TEXT, 'Consolidated FSN Report')) === 1);
  door.click(BY_PRESSABLE_TEXT, 'Consolidated FSN Report');
  check('and it is the option that is pressed, never the search box',
    pressed.length === 1 && pressed[0] === 'the option');
  /* **A BUTTON DRAWN AS AN INPUT STILL COUNTS**, which is the case reading an
   * input's value exists for. */
  page.body.replaceChildren(thing('input', '', { type: 'submit', value: 'Export data' }));
  check('while a button drawn as an input is still pressable by its words',
    (await door.find(BY_PRESSABLE_TEXT, 'Export data')) === 1);
}

{
  /* **MEESHO'S SUPPLIER PANEL, AS IT REALLY IS.** Read off his own on
   * 2026-08-27, signed in and fully drawn: no button, no link, and not one role
   * attribute on the whole page. The sidebar's "Orders" is an `h5` and "Manage
   * Orders" is a `p`, and the ONLY thing marking either as pressable is that the
   * cursor changes over it. */
  const page = aPage();
  const door = doorOn();
  const heading = thing('h5', 'Orders');
  heading.style.cursor = 'pointer';
  page.body.append(heading, thing('p', 'Orders placed this week'));

  check('a heading the page shows as pressable is found by its words',
    (await door.find(BY_PRESSABLE_TEXT, 'Orders')) === 1);
  /* **AND IT IS NOT A CONTROL, which is the whole reason this way exists.** */
  check('while asking for a control finds nothing on such a page',
    (await door.find(BY_ROLE_AND_TEXT, 'Orders')) === 0);

  /* Words that are merely written on the page are not pressable. */
  const plain = thing('p', 'Returns');
  page.body.append(plain);
  check('words nobody can press are not found this way',
    (await door.find(BY_PRESSABLE_TEXT, 'Returns')) === 0);
  plain.style.cursor = 'pointer';
  check('and the same words become findable once the page says they can be pressed',
    (await door.find(BY_PRESSABLE_TEXT, 'Returns')) === 1);
}

{
  /* **THE NINE-DAY OUTAGE, ON A PAGE WITH NO CONTROLS AT ALL.** The payments
   * page carries a chart legend reading "Payments to Date" exactly like the menu
   * item. Matching on words alone finds two and refuses -- safe, and useless,
   * because payments would then never fetch again. Asked for as something
   * pressable, the legend is not one. */
  const page = aPage();
  const door = doorOn();
  const legend = thing('p', 'Payments to Date');
  const menuItem = thing('p', 'Payments to Date');
  menuItem.style.cursor = 'pointer';
  page.body.append(legend, menuItem);

  check('words alone still find both and refuse',
    (await door.find(BY_TEXT, 'Payments to Date')) === 2);
  check('while the pressable one is found on its own',
    (await door.find(BY_PRESSABLE_TEXT, 'Payments to Date')) === 1);

  const pressed = [];
  menuItem.addEventListener('click', () => pressed.push('menu'));
  legend.addEventListener('click', () => pressed.push('legend'));
  door.click(BY_PRESSABLE_TEXT, 'Payments to Date');
  check('and it is the menu item that is pressed, not the chart', pressed.length === 1 && pressed[0] === 'menu');

  /* **AND IF THE LEGEND WERE PRESSABLE TOO, IT STILL REFUSES.** The rule that
   * two matches is a failure is not weakened by this way of looking. */
  legend.style.cursor = 'pointer';
  check('two pressable things of one name is still a refusal',
    (await door.find(BY_PRESSABLE_TEXT, 'Payments to Date')) === 2);
  check('and nothing more was pressed',
    said(() => door.click(BY_PRESSABLE_TEXT, 'Payments to Date')).includes('2 things')
    && pressed.length === 1);
}

{
  /* **A PRESSABLE THING PASSES ITS CURSOR DOWN TO EVERYTHING INSIDE IT**, which
   * is how a real page behaves and is why the innermost rule matters more here
   * than anywhere. The stand-in does not inherit, so this is built the way a
   * real page arrives: both marked. */
  const page = aPage();
  const door = doorOn();
  const wrapper = thing('div');
  const inner = thing('span', 'Bulk Stock Update');
  wrapper.style.cursor = 'pointer';
  inner.style.cursor = 'pointer';
  wrapper.append(inner);
  page.body.append(wrapper);
  check('a pressable thing wrapping a pressable thing is still one thing',
    (await door.find(BY_PRESSABLE_TEXT, 'Bulk Stock Update')) === 1);
}

{
  /* **ASKING FOR A PRESSABLE THING CAN NEVER FIND LESS THAN ASKING FOR A
   * CONTROL, and that is deliberate.** A plain button in Chrome has the ordinary
   * arrow cursor unless somebody styled it -- so a rule that asked only about
   * the cursor would miss real buttons, and the same Meesho panel that has no
   * controls in its sidebar has twenty-three of them on its home page. */
  const page = aPage();
  const door = doorOn();
  const button = thing('button', 'Export data');
  page.body.append(button);
  check('an ordinary button with no cursor of its own is still pressable',
    button.style.cursor === '' && (await door.find(BY_PRESSABLE_TEXT, 'Export data')) === 1);
  check('and it is a control as well', (await door.find(BY_ROLE_AND_TEXT, 'Export data')) === 1);

  /* And the two together are still one thing, not two. */
  const also = thing('div', 'Submit', { attrs: { role: 'button' } });
  also.style.cursor = 'pointer';
  page.body.append(also);
  check('something that is both a control and pressable is counted once',
    (await door.find(BY_PRESSABLE_TEXT, 'Submit')) === 1);
}

/* ------------- the button on the row some words name (A57), and both halves
 * of why it needs to know what else that row says */

{
  /* **FLIPKART'S REPORTS CENTRE REQUEST DIALOG, READ OFF HIS OWN PANEL ON
   * 2026-09-11, ROW BY ROW.** Each row is a `span` naming a report and a real
   * `button` reading `REQUEST REPORT` beside it. **The name is a `span` with
   * `cursor: auto`** -- a row heading, pressing it does nothing -- and the five
   * buttons read identical words, so by its words alone a step finds five and
   * refuses. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const dialog = thing('div');
  for (const name of ['DBD Breached Shipments Report', 'Orders', 'Returns']) {
    const row = thing('div');
    const label = thing('span', name);
    const button = thing('button', 'REQUEST REPORT');
    button.click = () => pressed.push(name);
    row.append(label, button);
    dialog.append(row);
  }
  page.body.append(dialog);

  check('the report name is not pressable, so nothing can find it that way',
    (await door.find(BY_PRESSABLE_TEXT, 'Orders')) === 0);
  check('and its words alone find every row button, which is a refusal',
    (await door.find(BY_A_REAL_BUTTON, 'REQUEST REPORT')) === 3);
  check('THE BUTTON ON THE ROW THOSE WORDS NAME IS FOUND, and it is exactly one',
    (await door.find(BY_THE_BUTTON_BESIDE, 'Orders')) === 1);
  door.click(BY_THE_BUTTON_BESIDE, 'Orders');
  check('and it is that row button that is pressed, and not another',
    pressed.length === 1 && pressed[0] === 'Orders');
  /* **FLIPKART MOVED ORDERS FROM THE FIRST ROW TO THE THIRD (his screenshot, 12 Dec 2026):** the row is found by its name, wherever it sits. */
  const moved = thing('div');
  moved.append(dialog.children[0], dialog.children[2], dialog.children[1]);
  dialog.remove();
  page.body.append(moved);
  door.click(BY_THE_BUTTON_BESIDE, 'Orders');
  check('with Orders moved to the third row, its own button is still the one pressed',
    (await door.find(BY_THE_BUTTON_BESIDE, 'Orders')) === 1 && pressed.length === 2 && pressed[1] === 'Orders');
}

{
  /* **AND THE SAME WORD IS ON THE PAGE TWICE, WHICH IS WHY IT ALSO ASKS WHAT
   * ELSE THAT ROW SAYS.** Behind the dialog sits the list of reports already
   * requested, and `Orders` is a leaf there too -- in a row with its own
   * Download button. Both walk up to a button, so without narrowing the step
   * finds two and refuses. **The dialog's row says `REQUEST REPORT`; the
   * list's row does not.** */
  const page = aPage();
  const door = doorOn();
  const pressed = [];

  const dialogRow = thing('div');
  const dialogName = thing('span', 'Orders');
  const request = thing('button', 'REQUEST REPORT');
  request.click = () => pressed.push('the request button');
  dialogRow.append(dialogName, request);

  const listRow = thing('div');
  const listName = thing('span', 'Orders');
  const range = thing('span', 'Aug 31 2026 To Sep 01 2026');
  const download = thing('button', 'Download');
  download.click = () => pressed.push('the download button');
  listRow.append(listName, range, download);

  page.body.append(dialogRow, listRow);

  check('both rows walk up to a button, so the words alone find two and refuse',
    (await door.find(BY_THE_BUTTON_BESIDE, 'Orders')) === 2);
  check('narrowed by what else that row says, it is one again',
    (await door.find(BY_THE_BUTTON_BESIDE, 'Orders', true, 0, [], 'REQUEST REPORT')) === 1);
  door.click(BY_THE_BUTTON_BESIDE, 'Orders', true, [], false, 'REQUEST REPORT');
  check('and it is the request button, never the one in the list behind it',
    pressed.length === 1 && pressed[0] === 'the request button');
}

/* ------------------------ a label is a control, and it has no pointer (A57) */

{
  /* **HIS OWN FLIPKART REPORTS CENTRE, READ ELEMENT BY ELEMENT ON 2026-09-11.**
   * The `Requested`, `Scheduled` and `All` tabs are each a **`<label>` with
   * `cursor: default`** -- no role, no button, no pointer. **So before `label`
   * joined the control tags, NEITHER way of looking could find them**: not as a
   * control, and not as something pressable, because the cursor never changes.
   * A recipe asking for the Requested tab could only answer that it was not on
   * the page, on every night, for ever.
   *
   * **AND IT IS THE BROWSER'S OWN RULE, NOT FLIPKART'S**, which is the test
   * everything on that list has to pass: a click on a `<label>` is delivered by
   * the browser to the input it labels. These tabs each wrap a radio nobody
   * sees. */
  const page = aPage();
  const door = doorOn();
  const tab = thing('label', 'Requested');
  page.body.append(tab);
  check('a tab drawn as a label with no pointer cursor is a control',
    tab.style.cursor === '' && (await door.find(BY_ROLE_AND_TEXT, 'Requested')) === 1);
  check('and so it is pressable too, which is what a recipe asks for',
    (await door.find(BY_PRESSABLE_TEXT, 'Requested')) === 1);
  /* **AND IT IS NOT A REAL BUTTON**, so the strictest way still tells them
   * apart -- the way `me_payments` needs to find the one thing in the modal. */
  check('but it is not a real button, so the strictest way still says no',
    (await door.find(BY_A_REAL_BUTTON, 'Requested')) === 0);
}

{
  /* **THE REASON WIDENING THIS LIST DID NOT BREAK A WORKING REPORT.** A label
   * wrapping words that something inside it also carries would be a SECOND
   * match of one thing -- and two matches is a refusal, so a Meesho report that
   * works today could have started refusing. **Only the innermost element
   * carrying the words is counted**, so the span wins and the label around it is
   * not a second answer. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const wrapper = thing('label');
  const inner = thing('span', 'Export Data');
  inner.style.cursor = 'pointer';
  inner.click = () => pressed.push('the span');
  wrapper.click = () => pressed.push('the label');
  wrapper.append(inner);
  page.body.append(wrapper);
  check('a label wrapping the same words is not a second match of them',
    (await door.find(BY_PRESSABLE_TEXT, 'Export Data')) === 1);
  door.click(BY_PRESSABLE_TEXT, 'Export Data');
  check('and it is the innermost thing that is pressed, not the label around it',
    pressed.length === 1 && pressed[0] === 'the span');
}

{
  const page = aPage();
  const door = doorOn();
  /* **MEESHO'S PAYMENTS PAGE, READ OFF HIS OWN PANEL ON 2026-09-11 WITH THE
   * EXPORT MODAL OPEN.** Two things read the single word "Download": the opener
   * at the top right, a `div` wearing `role="button"`, and the real `<button>`
   * inside the modal. His own runs said "2 things match" twice -- once asking for
   * something pressable, once asking for a control -- because both of those match
   * both things. `role="button"` is exactly how a page declares a div to be a
   * control, so no test of control-ness can ever separate them. */
  const opener = thing('div', 'Download', { attrs: { role: 'button', tabindex: '0' } });
  opener.style.cursor = 'pointer';
  const inTheModal = thing('button', 'Download');
  page.body.append(opener, inTheModal);

  check('asking for a control finds both, which is the refusal his run reported',
    (await door.find(BY_ROLE_AND_TEXT, 'Download')) === 2);
  check('and asking for pressable words finds both as well',
    (await door.find(BY_PRESSABLE_TEXT, 'Download')) === 2);
  check('asking for a real button finds the one in the modal and nothing else',
    (await door.find(BY_A_REAL_BUTTON, 'Download')) === 1);
  /* **AND IT IS THE RIGHT ONE OF THE TWO, not merely one of them.** A count of
   * one proves the step would click; it does not prove what it would click. */
  const pressed = [];
  inTheModal.click = () => pressed.push('the modal');
  opener.click = () => pressed.push('the opener');
  door.click(BY_A_REAL_BUTTON, 'Download');
  check('and it is the modal it presses, not the opener',
    pressed.length === 1 && pressed[0] === 'the modal');

  /* **A DIV THAT SAYS IT IS A BUTTON IS STILL NOT ONE.** Alone on a page it is
   * found by every other way here and by this one never. */
  const page2 = aPage();
  const door2 = doorOn();
  page2.body.append(thing('div', 'Export', { attrs: { role: 'button' } }));
  check('a div wearing the role alone is a control but not a real button',
    (await door2.find(BY_ROLE_AND_TEXT, 'Export')) === 1
      && (await door2.find(BY_A_REAL_BUTTON, 'Export')) === 0);
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('button', 'anything at all', { attrs: { 'data-testid': 'export-button' } }));
  check('a thing the page names itself is found by that name',
    (await door.find(BY_TEST_ID, 'export-button')) === 1);
  check('and the words on it are not what is being matched',
    (await door.find(BY_TEST_ID, 'anything at all')) === 0);
}

/* **AMAZON ADS CALLS ITS TEST ID `data-test-id` (his console output of 27 Oct 2026):** the Create report form's column checkboxes are `li` rows named `option-root-Date range` and `option-root-Date`, the one stable thing that tells the Date range COLUMN from the report period field and from the column's own tooltip text. */
{
  const page = aPage();
  const door = doorOn();
  const column = thing('li', 'Date range', { attrs: { 'data-test-id': 'option-root-Date range', role: 'treeitem' } });
  page.body.append(column, thing('label', 'Date range'), thing('li', 'Date', { attrs: { 'data-test-id': 'option-root-Date' } }));
  check('a thing Amazon Ads names with data-test-id is found by that name, one thing each',
    (await door.find(BY_TEST_ID, 'option-root-Date range')) === 1 && (await door.find(BY_TEST_ID, 'option-root-Date')) === 1);
}

{
  const door = doorOn();
  /* NOT ANSWERED WITH NOUGHT. A way of finding something this does not
   * understand, answered "nothing found", looks exactly like the button having
   * been renamed -- and would be written into the log as the platform
   * changing. */
  let refused = '';
  try {
    await door.find('xpath', '//button');
  } catch (wrong) {
    refused = wrong.message;
  }
  check('a way of finding something nobody knows is refused, not answered none',
    refused.includes('not a way of finding something'));
  check('and the refusal says which ways it does know',
    refused.includes('text') && refused.includes('role') && refused.includes('test-id')
    && refused.includes('pressable'));
  check('clicking through an unknown way is refused too',
    said(() => door.click('xpath', '//button')).includes('not a way of finding something'));
}

/* ------------------------------------------------- which row it is on */

{
  /* **HIS OWN RETURNS PAGE, AS IT REALLY IS.** Meesho keeps every export ever
   * made, each row reading `completed_delivered_last_2_week | 25 Aug 2026,
   * 04:49 PM | Download`. Ten of them today. Looking for "Download" finds ten
   * and refuses -- right, and useless. The recipe knows which day it wants. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const madeOn = ['25 Aug 2026, 04:49 PM', '24 Aug 2026, 06:29 PM', '22 Aug 2026, 08:09 PM'];
  for (const when of madeOn) {
    const row = thing('div');
    row.append(thing('span', 'completed_delivered_last_2_week'), thing('span', when));
    const press = thing('div', 'Download');
    press.style.cursor = 'pointer';
    press.addEventListener('click', () => pressed.push(when));
    row.append(press);
    page.body.append(row);
  }

  check('every row carries the same words, so asking plainly finds them all',
    (await door.find(BY_PRESSABLE_TEXT, 'Download')) === 3);
  check('and nothing is pressed, because which one was meant cannot be known',
    said(() => door.click(BY_PRESSABLE_TEXT, 'Download')).includes('3 things'));

  check('naming the day finds exactly the one on that row',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, '24 Aug 2026')) === 1);
  door.click(BY_PRESSABLE_TEXT, 'Download', true, '24 Aug 2026');
  check('and it is that row that is pressed, not the newest',
    pressed.length === 1 && pressed[0] === '24 Aug 2026, 06:29 PM');

  /* **A DAY THAT IS NOT THERE FINDS NOTHING, rather than the nearest one.** A
   * file from the wrong day looks perfectly fine afterwards. */
  check('a day with no row of its own finds nothing at all',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, '23 Aug 2026')) === 0);
  check('and nothing more was pressed', pressed.length === 1);

  /* **IT ONLY EVER TAKES MATCHES AWAY.** Words that are on every row narrow
   * nothing, and the step still refuses rather than guessing. */
  check('words that are on every row narrow nothing and still refuse',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0,
                     ['completed_delivered_last_2_week'])) === 3);

  /* ---------- SEVERAL WAYS THE SAME ROW COULD BE NAMED (A53)
   *
   * **NEITHER PORTAL WRITES A DAY ONLY ONE WAY**, and the working reference does
   * not pretend they do: it builds five spellings on Flipkart and six on Meesho
   * and takes a row that carries ANY of them. Committing to one is what put a
   * spelling on Flipkart that the reference's own matcher excludes. */
  check('given several ways one day could be written, a row matching any of them counts',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0,
                     ['Aug 24 2026', '24 Aug 2026', '2026-08-24'])) === 1);
  check('and the one that matched need not be the first tried',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0,
                     ['nothing like it', 'still nothing', '22 Aug 2026'])) === 1);
  /* **THEY ALL NAME THE SAME DAY, so a longer list can never reach a different
   * row -- only a right row that would otherwise have been missed.** */
  check('while a list of spellings none of which is on the page still finds nothing',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0,
                     ['Aug 23 2026', '23 Aug 2026', '2026-08-23'])) === 0);
  check('and an empty list narrows nothing at all, which is most lookups',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, [])) === 3);
  door.click(BY_PRESSABLE_TEXT, 'Download', true, ['Aug 22 2026', '22 Aug 2026']);
  check('and clicking with a list presses the row one of them named',
    pressed.length === 2 && pressed[1] === '22 Aug 2026, 08:09 PM');
}

/* ------------------- TWO RIGHT ROWS, WHICH IS NOT TWO WRONG ONES (2026-09-11)
 *
 * **HIS OWN MEESHO ORDERS PANEL, READ IN HIS SIGNED-IN CHROME THAT MORNING.**
 * Ten Download rows. `near` cut them to TWO, and both were genuinely the day
 * asked for -- `2026-09-10_2026-09-10_2026-09-11`, one made at 08:51 AM and one
 * at 08:30 AM, because he ran the export twice. The walk refused, and the day
 * went unfetched for a reason that was no fault at all. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  /* The file name carries FROM, TO and the day the export was MADE. The two
   * that survive the day filter are the first two; the other eight are other
   * days, and are what makes this ten rows rather than two. */
  const rows = [
    ['2026-09-10_2026-09-10_2026-09-11', '11 Sep 2026, 08:51 AM'],
    ['2026-09-10_2026-09-10_2026-09-11', '11 Sep 2026, 08:30 AM'],
    ['2026-09-08_2026-09-08_2026-09-09', '9 Sep 2026, 09:02 AM'],
    ['2026-09-07_2026-09-07_2026-09-08', '8 Sep 2026, 08:44 AM'],
    ['2026-09-06_2026-09-06_2026-09-07', '7 Sep 2026, 08:40 AM'],
    ['2026-09-05_2026-09-05_2026-09-06', '6 Sep 2026, 08:55 AM'],
    ['2026-09-04_2026-09-04_2026-09-05', '5 Sep 2026, 08:31 AM'],
    ['2026-09-03_2026-09-03_2026-09-04', '4 Sep 2026, 08:38 AM'],
    ['2026-09-02_2026-09-02_2026-09-03', '3 Sep 2026, 08:47 AM'],
    ['2026-09-01_2026-09-01_2026-09-02', '2 Sep 2026, 08:52 AM'],
  ];
  for (const [called, when] of rows) {
    const row = thing('div');
    row.append(thing('p', called), thing('p', when));
    /* A `span` with a pointer cursor, which is what Meesho really draws. */
    const press = thing('span', 'Download');
    press.style.cursor = 'pointer';
    press.addEventListener('click', () => pressed.push(when));
    row.append(press);
    page.body.append(row);
  }
  /* **HOW MEESHO NAMES THE ROW: the day the export was MADE**, which is the
   * third date in the file name and the one `me_orders` narrows by. */
  const theDay = ['11 Sep 2026', '2026-09-11'];

  check('ten rows carry the word, which is what the panel really showed',
    (await door.find(BY_PRESSABLE_TEXT, 'Download')) === 10);
  check('and the day narrows the ten to the two he really made that morning',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay)) === 2);
  /* **THE WHOLE RULE, IN ONE LINE.** Told it may take the newest of several that
   * a day already narrowed, it presses the topmost -- 08:51, not 08:30. */
  /* **`said` RATHER THAN A BARE CALL, so that the day this rule is taken out
   * again the check below goes red by its own name instead of stopping the whole
   * file on a throw nobody can place. */
  said(() => door.click(BY_PRESSABLE_TEXT, 'Download', true, theDay, true));
  check('TWO ROWS OF THE RIGHT DAY: THE NEWEST IS TAKEN, NOT REFUSED',
    pressed.length === 1 && pressed[0] === '11 Sep 2026, 08:51 AM');

  /* **AND THE PAYMENTS INCIDENT STAYS RED.** Nothing narrowed these ten: no
   * day, so nothing distinguishes a right row from a chart legend that reads
   * like a menu item. Permission to take the newest must not reach this. */
  check('SEVERAL WITH NOTHING NARROWING THEM STILL REFUSES, EVEN TOLD TO TAKE THE NEWEST',
    said(() => door.click(BY_PRESSABLE_TEXT, 'Download', true, [], true))
      .includes('10 things'));
  check('and nothing more was pressed', pressed.length === 1);
}

/* ------- THREE REPORTS, ONE END DATE, AND ONLY THE KIND BETWEEN THEM (2026-09-11)
 *
 * **FLIPKART'S REQUESTED LIST, AS THE REFERENCE DESCRIBES IT.** Orders, returns
 * and settled transactions are all asked for on the same night over the same
 * range, so on any ordinary morning all three rows end `To 06 Jun 2026`.
 * Narrowed by the day alone, one lookup matches three rows -- and the rule
 * directly above, which takes the newest of several a day already narrowed,
 * then presses whichever is topmost. **That is the payments file landing under
 * the orders name and being read into the seller's books as sales.**
 *
 * The reference asks the report's own kind FIRST and the date second, of the
 * same row (`content/flipkart.js` `findReportRowDownloadBtn` opens with
 * `if (!rowLow.includes(subLow)) continue;`). These checks are that test. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  /* **THE ROW AS THE REFERENCE QUOTES IT:** kind, sub-kind, the range, the
   * state, then the control. The topmost is deliberately NOT the orders one --
   * taking the topmost is precisely the fault. */
  const rows = [
    ['Payment Reports', 'Settled Transactions'],
    ['Fulfilment Reports', 'Returns'],
    ['Fulfilment Reports', 'Orders'],
  ];
  for (const [kind, subKind] of rows) {
    const row = thing('div');
    row.append(thing('span', kind), thing('span', subKind),
      thing('span', '05 Jun 2026 To 06 Jun 2026'), thing('span', 'Generated'));
    const press = thing('span', 'Download');
    press.style.cursor = 'pointer';
    press.addEventListener('click', () => pressed.push(subKind));
    row.append(press);
    page.body.append(row);
  }
  const theDay = ['To 06 Jun 2026', 'To Jun 6 2026'];

  check('all three rows carry the same end date, which is what the night really shows',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay)) === 3);
  /* **THE FAULT ITSELF, PINNED.** Told it may take the newest of several the day
   * narrowed, and with nothing else narrowing them, it presses the topmost --
   * and the topmost here is payments. */
  said(() => door.click(BY_PRESSABLE_TEXT, 'Download', true, theDay, true));
  check('and the day alone would have pressed the payments row under the orders name',
    pressed.length === 1 && pressed[0] === 'Settled Transactions');

  check('THE KIND OF REPORT THE ROW IS FOR CUTS THE THREE TO ONE',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay, 'Orders')) === 1);
  door.click(BY_PRESSABLE_TEXT, 'Download', true, theDay, true, 'Orders');
  check('AND IT IS THE ORDERS ROW THAT IS PRESSED, NOT THE TOPMOST',
    pressed.length === 2 && pressed[1] === 'Orders');

  /* **THE OTHER TWO ARE REACHABLE BY THEIR OWN KIND**, which is what makes this
   * a narrowing rather than a rule that only ever finds orders. */
  check('and each of the other two is reached by its own kind',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay,
                     'Settled Transactions')) === 1
    && (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay, 'Returns')) === 1);

  /* **IT NARROWS, IT NEVER LOOSENS.** A kind on no row takes the right row away
   * too, and nought found refuses -- which is the safe direction. */
  check('a kind that is on no row finds nothing at all, rather than the nearest',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay, 'Tax Reports')) === 0);
  /* **AND BOTH TESTS ARE ASKED OF THE SAME ROW.** Asked of any row, the kind on
   * one row and the day on another would both be satisfied by the page. */
  check('and the kind is asked of the row the day named, not of the page',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0,
                     ['To 07 Jun 2026'], 'Orders')) === 0);
  /* **AND WITH NOTHING NAMING THE DAY IT STILL REFUSES**, so this cannot become
   * a second way in for the incident the refusal exists for. */
  check('several with nothing narrowing them still refuses, kind or no kind',
    said(() => door.click(BY_PRESSABLE_TEXT, 'Download', true, [], true, 'Orders'))
      .includes('3 things'));
  check('and nothing more was pressed', pressed.length === 2);
}

/* ------ A ROW REACHES SIX LEVELS ABOVE ITS CONTROL AND NO FURTHER (2026-09-11)
 *
 * **HIS OWN MEESHO CLAIMS PANEL, MEASURED ANCESTOR BY ANCESTOR.** The panel's
 * own menu button carries the single word `Download`, exactly as every row in
 * the list below it does. Climbing from that button, **nine levels up**, the
 * page's heading block contains `11 Sep` -- so the button counted as today's
 * row. The real row matched **one level up**. Two matched, the button is first
 * in the page, and the rule that takes the newest of several took it: **the walk
 * pressed the menu shut and then waited five minutes for a file nobody had asked
 * for**, and reported it as the platform having changed. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  /* **THE HEADING BLOCK, WHICH IS WHERE THE DAY REALLY IS.** Nine levels above
   * the menu button on the real page; three here, which is the same fault at a
   * size a checks file can hold. */
  const header = thing('div');
  header.append(thing('span', 'Claim Tracking All (146) Open (3) Filter by: Created Date 11 Sep'));
  const menu = thing('span', 'Download');
  menu.style.cursor = 'pointer';
  menu.addEventListener('click', () => pressed.push('the menu button'));
  /* **EIGHT WRAPPERS BETWEEN THE BUTTON AND THE HEADING**, so the day really is
   * further above it than a row ever reaches. Nine on the real page. */
  let inside = menu;
  for (let deep = 0; deep < 8; deep += 1) {
    const wrapper = thing('div');
    wrapper.append(inside);
    inside = wrapper;
  }
  header.append(inside);
  page.body.append(header);

  /* The exported files, each row with its own Download, below the heading. */
  for (const [called, when] of [
    ['Supplier-1244938_Status-all_Created-from-13-06-2026-to-11-09-2026', '11 Sept 2026, 10:20 AM'],
    ['Supplier-1244938_Status-all_Created-from-12-06-2026-to-10-09-2026', '10 Sept 2026, 08:01 PM'],
  ]) {
    const row = thing('div');
    row.append(thing('p', called), thing('p', when));
    const press = thing('span', 'Download');
    press.style.cursor = 'pointer';
    press.addEventListener('click', () => pressed.push(when));
    row.append(press);
    page.body.append(row);
  }

  /* **THE SPELLING THAT DID IT IS THE ONE WITH NO YEAR.** `recipes.py` calls it
   * the loosest thing in that file and keeps it knowingly; it is safe inside a
   * row and was not safe nine levels above one. */
  const theDay = ['11 Sep 2026', '11 Sep', '11-09-2026'];

  check('three things on the page carry the word, the menu button and two rows',
    (await door.find(BY_PRESSABLE_TEXT, 'Download')) === 3);
  check('AND THE DAY NARROWS THEM TO THE ONE ROW, not to the menu button as well',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, theDay)) === 1);
  door.click(BY_PRESSABLE_TEXT, 'Download', true, theDay, true);
  check('SO IT IS THE ROW THAT IS PRESSED, NOT THE BUTTON THAT SHUTS THE MENU',
    pressed.length === 1 && pressed[0] === '11 Sept 2026, 10:20 AM');

  /* **AND YESTERDAY'S ROW IS STILL REACHABLE BY ITS OWN DAY**, so this is a
   * narrowing and not a rule that only ever finds the topmost. */
  check('and yesterday is still reached by its own day',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['10-09-2026'])) === 1);
  /* **AND A DAY ON NO ROW FINDS NOTHING, rather than the heading that mentions
   * it.** This is the whole check in one line. */
  check('while a day that is only in the heading finds nothing at all',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['146'])) === 0);
  check('and nothing more was pressed', pressed.length === 1);
}

/* **A NAME WRITTEN TWICE, A BOX ONCE (his first live Amazon run, 27 Oct 2026).** The ads form has "Report name" as a heading and again as a label, so the words match two things and a wait on them refused; the box beside them is one. */
{
  const page = aPage();
  const door = doorOn();
  const box = thing('input', '', { type: 'text', value: 'Campaign - 10/26/2026' });
  const field = thing('div');
  field.append(thing('label', 'Report name'), box);
  page.body.append(thing('h4', 'Report name'), field);
  check('the words written twice match two things, which is why waiting on them refused',
    (await door.find(BY_TEXT, 'Report name')) === 2);
  check('and the box beside them is exactly one thing, so waiting on the box does not refuse',
    (await door.find(BY_THE_CONTROL_BESIDE, 'Report name')) === 1);
}

/* ------------------------------- the box a label names, not the label (A53) */

{
  /* **FLIPKART'S REPORTS CENTRE, AS THE DOCUMENT RECORDS IT.** The words
   * "Select Date Range" are a plain leaf with the calendar hidden behind a box
   * beside them. A step that pressed the WORDS could never have worked twice
   * over: the words are not pressable, and the box does not carry them -- what
   * an input carries is its VALUE, which there is the range currently showing
   * (`DOCS.md:1803`). */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const row = thing('div');
  const label = thing('span', 'Select Date Range');
  const box = thing('input', '', { type: 'text', value: '01 Jun 2026 - 06 Jun 2026' });
  box.addEventListener('click', () => pressed.push('the box'));
  label.addEventListener('click', () => pressed.push('the label'));
  row.append(label, box);
  page.body.append(row);

  check('the label is not something a person can press, so pressable finds nothing',
    (await door.find(BY_PRESSABLE_TEXT, 'Select Date Range')) === 0);
  /* **AND NOTHING READING WORDS REACHES THE BOX EITHER**, which is the other
   * half of why a fifth way of finding had to exist. */
  check('and the box does not carry those words at all -- it carries its own value',
    (await door.find(BY_TEXT, 'Select Date Range')) === 1
    && (await door.find(BY_TEXT, '01 Jun 2026 - 06 Jun 2026')) === 1);

  check('THE BOX A LABEL NAMES IS FOUND, and it is exactly one thing',
    (await door.find(BY_THE_CONTROL_BESIDE, 'Select Date Range')) === 1);
  door.click(BY_THE_CONTROL_BESIDE, 'Select Date Range');
  check('and it is the BOX that is pressed, never the words',
    pressed.length === 1 && pressed[0] === 'the box');

  /* **A CALENDAR ICON WHERE THERE IS NO INPUT**, which is the second of the
   * three things the reference reaches for. */
  const page2 = aPage();
  const door2 = doorOn();
  const iconRow = thing('div');
  const iconLabel = thing('span', 'Select Date Range');
  const icon = thing('svg', '', { attrs: { class: 'calendar-icon' } });
  iconRow.append(iconLabel, icon);
  page2.body.append(iconRow);
  check('where the portal draws an icon instead of an input, the icon is the box',
    (await door2.find(BY_THE_CONTROL_BESIDE, 'Select Date Range')) === 1);

  /* **AND A LABEL WITH NOTHING BESIDE IT FINDS NOTHING, rather than pressing
   * the container it sits in.** The reference falls back to clicking the whole
   * row; that is a guess, and a click landing somewhere nobody has measured is
   * worse than a refusal that says what it was looking for. */
  const page3 = aPage();
  const door3 = doorOn();
  page3.body.append(thing('div', 'Select Date Range'));
  check('and a label with no box beside it finds nothing, rather than guessing',
    (await door3.find(BY_THE_CONTROL_BESIDE, 'Select Date Range')) === 0);
}

{
  /* **TYPING INTO THE BOX A LABEL NAMES (2026-09-15)** -- Flipkart's campaign
   * search, whose Download stays off until a campaign is typed and chosen. */
  const page = aPage();
  const door = doorOn();
  const row = thing('div');
  const label = thing('span', 'Campaign ID');
  const box = thing('input', '', { type: 'text', value: '' });
  const heard = [];
  box.addEventListener('input', () => heard.push('input'));
  row.append(label, box);
  page.body.append(row);
  door.type_in(BY_THE_CONTROL_BESIDE, 'Campaign ID', true, [], '', '0PTESTCAMP001');
  check('WORDS ARE TYPED INTO THE BOX A LABEL NAMES', box.value === '0PTESTCAMP001');
  check('and the page is told, the way typing tells it', heard.length >= 1);
  const page2 = aPage();
  const door2 = doorOn();
  page2.body.append(thing('div', 'Campaign ID'));
  let refused = '';
  try {
    door2.type_in(BY_TEXT, 'Campaign ID', true, [], '', 'x');
  } catch (wrong) {
    refused = wrong.message;
  }
  check('and something that is not a box is never typed into, and says so',
    refused.includes('nothing there can be typed into'));
}

{
  /* **A LIST THAT PICKS ON BUTTON DOWN (2026-09-15)** -- Flipkart's campaign
   * suggestion, measured on his page: a bare click selected nothing. */
  const page = aPage();
  const door = doorOn();
  const suggestion = thing('div', 'ID 0PTESTCAMP001');
  let picked = 0;
  suggestion.addEventListener('mousedown', () => { picked += 1; });
  page.body.append(suggestion);
  door.click(BY_TEXT, '0PTESTCAMP001', false);
  check('A PLAIN PRESS NEVER REACHES A LIST THAT PICKS ON BUTTON DOWN', picked === 0);
  door.click(BY_TEXT, '0PTESTCAMP001', false, [], false, '', true);
  check('while a press like a mouse does, once', picked === 1);
}

/* --------------------------------------------------------------- waiting */

{
  const page = aPage();
  const door = doorOn();
  check('with no patience at all, something absent answers none at once',
    (await door.find(BY_TEXT, 'Generated', false, 0)) === 0);

  setTimeout(() => page.body.append(thing('span', 'Generated')), 60);
  check('given time, it waits for the page to draw the thing',
    (await door.find(BY_TEXT, 'Generated', false, 3)) === 1);
}

{
  const door = doorOn();
  aPage();
  const startedAt = Date.now();
  const many = await door.find(BY_TEXT, 'never appears', true, 0.3);
  check('and when the time runs out it answers none', many === 0);
  check('having actually waited rather than answered at once', Date.now() - startedAt >= 250);
}

{
  const page = aPage();
  const door = doorOn();
  /* **THE MID-DRAW SHAPE OF THE NINE-DAY OUTAGE.** The legend is drawn, and the
   * menu item of the same name arrives a moment later. Answering the instant
   * one thing matched would say "exactly one" -- and one is the answer that
   * clicks. */
  page.body.append(thing('span', 'Payments to Date'));
  setTimeout(() => page.body.append(thing('button', 'Payments to Date')), 40);
  check('a second match arriving a moment later is counted, not missed',
    (await door.find(BY_TEXT, 'Payments to Date', true, 2)) === 2);
}

{
  const page = aPage();
  const door = doorOn();
  /* **THE OTHER HALF OF THAT SETTLE, AND IT COST `me_payments` (2026-09-11).**
   * The count taken after the settle used to be handed straight back -- nought
   * included -- so a thing that was on the page and then was not ended the wait
   * in a quarter of a second. A step allowed forty-five seconds spent 250
   * milliseconds of them and reported "it is not on the page at all", which
   * reads as a portal that has changed rather than a page still drawing.
   *
   * **THE MENU DOES NOT GO AWAY HERE, IT STOPS SAYING THE WORD**, which is the
   * shape a portal redrawing itself actually has: the same place on the page,
   * different words in it for a moment. */
  const early = thing('span', 'Download');
  page.body.append(early);
  setTimeout(() => { early.textContent = 'Downloading 1 of 3'; }, 100);
  setTimeout(() => page.body.append(thing('button', 'Download')), 600);
  const startedAt = Date.now();
  const many = await door.find(BY_TEXT, 'Download', true, 3);
  check('a thing that stops matching before the settle is waited for, not called absent',
    many === 1);
  check('and the waiting really carried on past the settle',
    Date.now() - startedAt >= 600);
}

/* ------------------------------------------- reading a number off a page */

/* **MEASURED ON HIS OWN MEESHO DASHBOARD, 2026-09-11.** The card is built exactly
 * like this: the label, the card's own day in brackets, the figure with a comma
 * in it, and how much it moved as a percentage. */
function aCard(label, day, figure, moved) {
  const card = thing('div');
  const head = thing('div');
  head.append(thing('p', label), thing('span', day));
  card.append(head, thing('p', figure), thing('span', moved));
  return card;
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(aCard('Views', '(10 Sep)', '34,877', '14.15%'));
  check('the number a label names is read, commas and all',
    (await door.read_number(BY_TEXT, 'Views')) === 34877);
  /* **THE TWO THINGS IN THE SAME CARD THAT MUST NOT BE TAKEN.** The day is the
   * card's own and the percentage is how much the figure moved -- either would
   * be taken by a rule that merely looked for digits, and a wrong number is
   * worse than none because nothing about it looks wrong afterwards. */
  check('and the day in the card is not mistaken for it',
    (await door.read_number(BY_TEXT, 'Views')) !== 10);
  check('and neither is how much it moved',
    (await door.read_number(BY_TEXT, 'Views')) !== 14);
}

{
  const page = aPage();
  const door = doorOn();
  /* **THREE LEVELS UP THE TWO CARDS MERGE**, which is why the climb is two. A
   * climb of three reads the views figure for orders, quietly. */
  const both = thing('div');
  both.append(aCard('Views', '(10 Sep)', '34,877', '14.15%'),
    aCard('Orders', '(10 Sep)', '6', '2.00%'));
  page.body.append(both);
  check('two cards side by side are read apart, not together',
    (await door.read_number(BY_TEXT, 'Views')) === 34877
      && (await door.read_number(BY_TEXT, 'Orders')) === 6);
}

{
  const page = aPage();
  const door = doorOn();
  /* **AND THE CLIMB REALLY STOPS AT TWO, WHICH THE CHECK ABOVE CANNOT SHOW.**
   * There the number is found at two and the loop returns, so a longer climb
   * would never be taken and raising the limit changes nothing. **This is the
   * card that proves it:** its own two levels hold no number at all, and the
   * block three levels up holds its NEIGHBOUR'S. A climb of three reads 34,877
   * as the order count, silently, and a wrong number is worse than none because
   * nothing about it looks wrong afterwards. */
  const both = thing('div');
  const mine = thing('div');
  const head = thing('div');
  head.append(thing('p', 'Orders'), thing('span', '(10 Sep)'));
  mine.append(head);
  const neighbour = thing('div');
  neighbour.append(thing('p', '34,877'));
  both.append(mine, neighbour);
  page.body.append(both);
  check("a card whose own levels hold no number refuses, rather than taking the next one's",
    (await saidAfterWaiting(() => door.read_number(BY_TEXT, 'Orders')))
      .includes('no plain number'));
}

{
  const page = aPage();
  const door = doorOn();
  /* **HIS SIDEBAR CARRIES `Orders` TOO**, so the words alone match twice. */
  page.body.append(thing('p', 'Orders'), aCard('Orders', '(10 Sep)', '6', '2.00%'));
  check('a label that matches twice is refused rather than guessed at',
    (await saidAfterWaiting(() => door.read_number(BY_TEXT, 'Orders'))).includes('2 things'));
  /* **AND THE DAY THE CARD CARRIES IS WHAT TELLS THEM APART**, which is the same
   * tool every other lookup here uses to say which row it means. */
  check('and narrowed by the day the card carries, it reads the one that has it',
    (await door.read_number(BY_TEXT, 'Orders', true, 0, ['10 Sep'])) === 6);
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('p', 'Views'));
  check('a label with no number beside it says so, rather than saying not found',
    (await saidAfterWaiting(() => door.read_number(BY_TEXT, 'Views')))
      .includes('no plain number'));
  const empty = aPage();
  const door2 = doorOn();
  check('and a label that is not there at all says that instead',
    (await saidAfterWaiting(() => door2.read_number(BY_TEXT, 'Views')))
      .includes('Nothing on the page matches'));
  check('the page is there to be read', empty.body.tagName === 'body');
}

/* --------------------------------------------------------------- clicking */

{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const button = thing('button', 'Export data');
  button.addEventListener('click', () => pressed.push('yes'));
  page.body.append(button);

  door.click(BY_ROLE_AND_TEXT, 'Export data');
  check('the one thing that matches is clicked', pressed.length === 1);
  /* **CLICKING MATCHES THE WHOLE PHRASE UNLESS IT IS TOLD NOT TO.** A part of a
   * name matching loosely is how a chart legend gets pressed instead of a menu
   * item. */
  check('a part of the name does not press the button',
    said(() => door.click(BY_TEXT, 'Export')).includes('Nothing on the page matches'));
  check('and pressed loosely on purpose, it does', pressed.length === 1
    && (door.click(BY_TEXT, 'Export', false), pressed.length === 2));
  check('nothing that is not there can be clicked',
    said(() => door.click(BY_TEXT, 'Export everything')).includes('Nothing on the page matches'));
  check('and that refusal names what was being looked for',
    said(() => door.click(BY_TEXT, 'Export everything')).includes('Export everything'));
}

{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  /* A click on the words inside a button reaches the button, the way a real
   * one does. */
  const button = thing('button');
  button.addEventListener('click', () => pressed.push('yes'));
  button.append(thing('span', 'Submit'));
  page.body.append(button);

  door.click(BY_TEXT, 'Submit');
  check('clicking the words inside a button presses the button', pressed.length === 1);
}

{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const button = thing('button', 'Submit', { disabled: true });
  button.addEventListener('click', () => pressed.push('yes'));
  page.body.append(button);

  check('a switched-off button is said, not silently clicked at',
    said(() => door.click(BY_ROLE_AND_TEXT, 'Submit')).includes('switched off'));
  check('and nothing was pressed', pressed.length === 0);

  page.body.replaceChildren(thing('div', 'Submit', {
    attrs: { role: 'button', 'aria-disabled': 'true' },
  }));
  check('one that only says it is switched off is treated the same way',
    said(() => door.click(BY_ROLE_AND_TEXT, 'Submit')).includes('switched off'));
}

{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const first = thing('button', 'Download');
  first.addEventListener('click', () => pressed.push('first'));
  page.body.append(first);
  check('one match now', (await door.find(BY_ROLE_AND_TEXT, 'Download')) === 1);

  /* THE PAGE CARRIES ON DRAWING BETWEEN ONE CALL AND THE NEXT. Clicking must
   * count again rather than trust what it was told a moment ago. */
  page.body.append(thing('button', 'Download'));
  check('a second one arriving after the count still refuses the click',
    said(() => door.click(BY_ROLE_AND_TEXT, 'Download')).includes('2 things'));
  check('and neither of them was pressed', pressed.length === 0);
}

/* ------------------------------------------------------------ a date range */

{
  const page = aPage();
  const door = doorOn();
  const heard = [];
  const from = thing('input', '', { type: 'date' });
  const to = thing('input', '', { type: 'date' });
  /* **HEARD FROM AROUND THE BOXES, NOT ON THEM.** React listens at the top of
   * the page, not on each box, so an event that does not travel upwards is one
   * React never hears -- and the page then submits the dates it had before,
   * with the right ones showing on the screen the whole time. */
  const form = thing('div');
  form.addEventListener('input', (e) => heard.push(`input:${e.target === from ? 'from' : 'to'}`));
  form.addEventListener('change', (e) => heard.push(`change:${e.target === from ? 'from' : 'to'}`));
  form.append(from, to);
  page.body.append(form);

  await door.pick_range('2026-08-25', '2026-08-26');
  check('the first date box takes the start of the range', from.value === '2026-08-25');
  check('the second takes the end', to.value === '2026-08-26');
  /* SAYING THE BOX CHANGED IS NOT DECORATION. Both portals are built with
   * React, which keeps its own copy of what is in every box and never looks at
   * the box again unless it is told. */
  check('the page is told the first box changed, from around it',
    heard.includes('input:from') && heard.includes('change:from'));
  /* AND THE STAND-IN REALLY IS CARRYING IT UPWARD RATHER THAN SHRUGGING. An
   * event that says it does not travel reaches only the box, so a check that
   * listens from around it would go on passing whether the driver said the
   * event travels or not. */
  const onlyHere = [];
  form.addEventListener('keyup', () => onlyHere.push('form'));
  from.addEventListener('keyup', () => onlyHere.push('box'));
  from.dispatchEvent(new Event('keyup'));
  check('an event that does not travel is heard at the box and nowhere else',
    onlyHere.length === 1 && onlyHere[0] === 'box');
  check('and the second one too',
    heard.includes('input:to') && heard.includes('change:to'));
}

{
  const page = aPage();
  const door = doorOn();
  check('with no date boxes at all it refuses and says so',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))).includes('0 date boxes were found'));
  check('and says plainly that nothing was set, so nobody reads it as half done',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))).includes('no dates were set'));

  page.body.append(thing('input', '', { type: 'date' }));
  check('with only one it refuses rather than guessing what the other would be',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))).includes('1 date boxes were found'));

  page.body.append(thing('input', '', { type: 'date' }), thing('input', '', { type: 'date' }));
  check('with three it refuses rather than picking two of them',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))).includes('3 date boxes were found'));
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(
    thing('input', '', { type: 'date' }),
    thing('input', '', { type: 'date' }),
    thing('input', '', { type: 'date', box: NOT_PAINTED }),
    /* A box somebody types a date into by hand is not a date box, and neither
     * is anything that is not a box at all. Counted, either of them would take
     * a range of two boxes up to three and the whole step would refuse. */
    thing('input', '', { type: 'text' }),
    thing('div', 'from', { type: 'date' })
  );
  check('a date box the browser never painted is not one of them, nor is a plain box',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
}

{
  /* **PUT IN THE WAY A BROWSER PUTS IT IN.** React keeps its own copy of what is
   * in every box and ignores one that was changed behind its back, so the value
   * has to go through the browser's own setter. That setter exists in a browser
   * and not in the stand-in, which is the one place in the driver where the two
   * genuinely differ -- so here is one, behaving as a browser's does. */
  const page = aPage();
  const door = doorOn();
  const throughTheBrowser = [];
  const standInValue = Object.getOwnPropertyDescriptor(FakeNode.prototype, 'value');
  class PretendInputElement {}
  Object.defineProperty(PretendInputElement.prototype, 'value', {
    configurable: true,
    get() { return standInValue.get.call(this); },
    set(v) { throughTheBrowser.push(v); standInValue.set.call(this, v); },
  });
  globalThis.HTMLInputElement = PretendInputElement;

  const from = thing('input', '', { type: 'date' });
  const to = thing('input', '', { type: 'date' });
  page.body.append(from, to);
  await door.pick_range('2026-08-25', '2026-08-26');

  check("both dates go in through the browser's own setter when there is one",
    throughTheBrowser.length === 2);
  check('and they still end up in the boxes',
    from.value === '2026-08-25' && to.value === '2026-08-26');
  delete globalThis.HTMLInputElement;
}

{
  /* **THE DATE PICKER IS DRAWN BY THE CLICK BEFORE IT.** Asked the instant that
   * click returns, the boxes are not there yet -- and a step that refuses then
   * reads as the portal having changed, which it has not. */
  const page = aPage();
  const door = doorOn();
  setTimeout(() => page.body.append(
    thing('input', '', { type: 'date' }),
    thing('input', '', { type: 'date' })
  ), 80);
  check('given time, it waits for the date picker to be drawn',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 3))) === '');
  check('and the dates went in once it was',
    everyDateBox(page)[0].value === '2026-08-25' && everyDateBox(page)[1].value === '2026-08-26');

  const empty = aPage();
  const startedAt = Date.now();
  check('with no patience given it refuses at once rather than hanging',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))).includes('0 date boxes were found'));
  check('having not waited', Date.now() - startedAt < 200 && empty.body.children.length === 0);
}

/* ---------------------------------------- a date range on a CALENDAR
 *
 * **THIS IS THE HOLE THE PRODUCT FELL DOWN, AND IT IS WORTH SAYING PLAINLY.**
 * The step that sets a date range was written to find two date boxes and type
 * into them. **Meesho has no date boxes. It has a calendar.** On his own panel
 * on 2026-09-09 it reported "0 were found, so no dates were set" -- nought,
 * because there never were any, on any night. **Flipkart's Reports Centre is a
 * calendar too**, so the one strategy the step had worked on neither portal.
 *
 * Everything below is read off the working reference, which has driven both
 * calendars every night for months: `content/meesho.js fillMeeshoDates` and
 * `content/flipkart.js` StepD/StepE. Every label format and every count in here
 * was paid for against the real portals and is not re-derived.
 */

const MONTHS_IN_FULL = ['January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'];
const MONTHS_ABBREVIATED = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WEEKDAYS_ABBREVIATED = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/** How Meesho's orders and returns modals label a day: "Fri May 01 2026". */
function meeshoOrdersLabel(y, m, d) {
  return `${WEEKDAYS_ABBREVIATED[new Date(y, m - 1, d).getDay()]} `
    + `${MONTHS_ABBREVIATED[m - 1]} ${String(d).padStart(2, '0')} ${y}`;
}

/** How Meesho's payments page labels the same day: "Jun 2, 2026". */
function meeshoPaymentsLabel(y, m, d) {
  return `${MONTHS_ABBREVIATED[m - 1]} ${d}, ${y}`;
}

/**
 * One month's panel, drawn the way both portals draw one: a heading reading
 * "August 2026" and a grid of day cells under it.
 *
 * `label` decides which of the two shapes it is. Given one, the cells carry an
 * aria-label naming the whole day -- that is Meesho. Given none, they carry the
 * day number and nothing else, and the only thing saying which month they are
 * in is the heading above them -- that is Flipkart's react-dates calendar,
 * where the reference finds the day by walking DOWN from the heading.
 */
function aMonthPanel(y, m, { label = null, days = 30 } = {}) {
  const panel = thing('div');
  panel.append(thing('div', `${MONTHS_IN_FULL[m - 1]} ${y}`));
  const grid = thing('div');
  for (let d = 1; d <= days; d += 1) {
    const cell = thing('td', String(d));
    if (label) cell.setAttribute('aria-label', label(y, m, d));
    grid.append(cell);
  }
  panel.append(grid);
  return panel;
}

/** Which days on this panel got pressed, in order, written as whole days. */
function watchTheDays(panel, y, m) {
  const pressed = [];
  const walk = (node) => {
    if (node.tagName === 'td') {
      const d = Number(node.textContent);
      node.addEventListener('click', () => pressed.push(
        `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
      ));
    }
    for (const child of node.children) walk(child);
  };
  walk(panel);
  return pressed;
}

/** Every day cell on a panel, for styling them the way a real one is styled.
 *  A react-dates day that can be pressed carries `cursor: pointer`; a plain
 *  stand-in cell carries nothing, which is the difference the cursor rule
 *  turns on. */
function everyDayCell(panel) {
  const found = [];
  const walk = (node) => {
    if (node.tagName === 'td') found.push(node);
    for (const child of node.children) walk(child);
  };
  walk(panel);
  return found;
}

/** One thing under here carrying that aria-label. */
function labelled(node, label) {
  if (node.getAttribute('aria-label') === label) return node;
  for (const child of node.children) {
    const found = labelled(child, label);
    if (found) return found;
  }
  return null;
}

{
  /* **MEESHO'S ORDERS MODAL, AND THIS IS THE CHECK THAT WAS RED.** No date box
   * anywhere on the page; a calendar, whose cells name the day they are. */
  const page = aPage();
  const door = doorOn();
  const panel = aMonthPanel(2026, 8, { label: meeshoOrdersLabel, days: 31 });
  const pressed = watchTheDays(panel, 2026, 8);
  page.body.append(panel);

  check('a calendar with no date boxes on the page still gets the range set',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
  check('and the two days pressed are the two asked for, in that order',
    JSON.stringify(pressed) === JSON.stringify(['2026-08-25', '2026-08-26']));
}

{
  /* **HIS REAL MEESHO ORDERS MODAL, READ OFF THE LIVE PAGE ON 2026-09-11**, and
   * every line of it is a measurement rather than a reading of code:
   *
   *   - not one `input[type="date"]` anywhere on the modal;
   *   - the From and To boxes are `type="text"` and `readOnly`, placeholders
   *     "Select From Date" and "DD/MM/YYYY" -- **typing into them could never
   *     have worked**;
   *   - the day cells say `aria-label="Tue Sep 01 2026"`;
   *   - **and the month is a DROPDOWN of all twelve names, so what the heading
   *     reads is "JanuaryFebruaryMarch..." and never "September 2026".**
   *
   * The step used to ask whether a month heading was showing before it would
   * believe a calendar was there at all. On this page no heading can ever
   * match, so it refused -- "0 date boxes were found and no calendar was
   * showing" -- **while the cells beside it were naming the day outright.** */
  const page = aPage();
  const door = doorOn();

  const modal = thing('div');
  const months = thing('select');
  for (const name of MONTHS_IN_FULL) months.append(thing('option', name));
  modal.append(months);
  modal.append(thing('button', '', { attrs: { 'aria-label': 'Previous month' } }));
  modal.append(thing('button', '', { attrs: { 'aria-label': 'Next month' } }));

  const from = thing('input', '', { type: 'text', readOnly: true, placeholder: 'Select From Date' });
  const to = thing('input', '', { type: 'text', readOnly: true, placeholder: 'DD/MM/YYYY' });
  modal.append(from, to);

  const grid = thing('div');
  for (let d = 1; d <= 30; d += 1) {
    grid.append(thing('td', String(d), { attrs: { 'aria-label': meeshoOrdersLabel(2026, 9, d) } }));
  }
  modal.append(grid);
  const pressed = watchTheDays(grid, 2026, 9);
  page.body.append(modal);

  check('a calendar whose month is a dropdown, so no heading ever matches, still gets the range set',
    (await saidAfterWaiting(() => door.pick_range('2026-09-01', '2026-09-02'))) === '');
  check('and the two days pressed are the two asked for',
    JSON.stringify(pressed) === JSON.stringify(['2026-09-01', '2026-09-02']));
  check('and the read-only boxes it could never have typed into were left alone',
    from.value === '' && to.value === '');
}

for (const [start, end, from, expectedMonth] of [
  ['2026-09-15', '2026-09-16', 10, 9],
  ['2026-09-30', '2026-09-30', 10, 9],
  ['2026-09-15', '2026-09-16', 8, 9],
]) {
  /* **A85, 2026-10-20: HIS REAL MEESHO, A DAY IN ANOTHER MONTH.** The modal
   * opens on the current month (October) and its month is a dropdown, so no
   * heading ever reads "September 2026". 27, 28 and 30 September failed with
   * "0 date boxes ... no month heading" -- the day was not on the page, no
   * heading could ever say a calendar was there, and nothing pressed the
   * previous-month arrow. The cells' own labels say which month is showing.
   * The grid also draws a few greyed days of the month before and after, which
   * must not count as the month on show (the first review caught that). */
  const page = aPage();
  const door = doorOn();
  let showing = from;
  const modal = thing('div');
  const months = thing('select');
  for (const name of MONTHS_IN_FULL) months.append(thing('option', name));
  const holder = thing('div');
  const draw = () => {
    holder.textContent = '';
    for (let d = 28; d <= 30; d += 1) {
      holder.append(thing('td', String(d), { attrs: { 'aria-label': meeshoOrdersLabel(2026, showing - 1, d) } }));
    }
    for (let d = 1; d <= 30; d += 1) {
      holder.append(thing('td', String(d), { attrs: { 'aria-label': meeshoOrdersLabel(2026, showing, d) } }));
    }
    for (let d = 1; d <= 3; d += 1) {
      holder.append(thing('td', String(d), { attrs: { 'aria-label': meeshoOrdersLabel(2026, showing + 1, d) } }));
    }
  };
  const back = thing('button', '', { attrs: { 'aria-label': 'Previous month' } });
  back.addEventListener('click', () => { showing -= 1; draw(); });
  const on = thing('button', '', { attrs: { 'aria-label': 'Next month' } });
  on.addEventListener('click', () => { showing += 1; draw(); });
  draw();
  modal.append(months, back, on, thing('input', '', { type: 'text', readOnly: true, placeholder: 'Select From Date' }),
    thing('input', '', { type: 'text', readOnly: true, placeholder: 'DD/MM/YYYY' }), holder);
  page.body.append(modal);

  check(`${start} from a calendar open on month ${from}, with no readable heading and neighbours' greyed days, is reached`,
    (await saidAfterWaiting(() => door.pick_range(start, end))) === '');
  check(`and it stopped on month ${expectedMonth} rather than stepping past it`, showing === expectedMonth);
}

{
  /* **THE SAME STEPPING FOR THE PAYMENTS WAY OF WRITING A DAY ("Jun 2, 2026")**,
   * with no heading. Forty hidden cells of another month and forty cells whose
   * month name is not a month sit beside it: neither may outvote the month
   * really on show, or the calendar is stepped the wrong way. */
  const page = aPage();
  const door = doorOn();
  let showing = 10;
  const modal = thing('div');
  const holder = thing('div');
  const draw = () => {
    holder.textContent = '';
    for (let d = 1; d <= 30; d += 1) {
      holder.append(thing('td', String(d), { attrs: { 'aria-label': meeshoPaymentsLabel(2026, showing, d) } }));
    }
    for (let d = 1; d <= 31; d += 1) {
      holder.append(thing('td', String(d), { box: NOT_PAINTED, attrs: { 'aria-label': meeshoPaymentsLabel(2026, 1, d) } }));
      holder.append(thing('td', String(d), { attrs: { 'aria-label': `Foo ${d}, 2026` } }));
    }
  };
  const back = thing('button', '', { attrs: { 'aria-label': 'Previous month' } });
  back.addEventListener('click', () => { showing -= 1; draw(); });
  draw();
  modal.append(back, holder);
  page.body.append(modal);

  check('payments-style labels with no heading are stepped back to the right month',
    (await saidAfterWaiting(() => door.pick_range('2026-09-15', '2026-09-16'))) === '');
  check('and hidden cells and cells with no real month did not outvote the month on show', showing === 9);
}

{
  /* **THE SAME PORTAL WRITES THE SAME DAY TWO DIFFERENT WAYS**, and the
   * reference knows both because it was caught by the second: orders and
   * returns say "Fri May 01 2026", payments says "Jun 2, 2026". */
  const page = aPage();
  const door = doorOn();
  const panel = aMonthPanel(2026, 8, { label: meeshoPaymentsLabel, days: 31 });
  const pressed = watchTheDays(panel, 2026, 8);
  page.body.append(panel);

  check("the payments page's own way of writing a day is understood too",
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
  check('and it pressed the right two days',
    JSON.stringify(pressed) === JSON.stringify(['2026-08-25', '2026-08-26']));
}

{
  /* **FLIPKART'S REPORTS CENTRE, WHICH LABELS NOTHING.** Its cells carry the
   * day number and nothing else, so the only thing saying which month a "25"
   * belongs to is the heading above it -- and it draws TWO months side by side.
   * The reference picked the wrong month here once (10 May for 10 Jun) and
   * fixed it by walking down from the heading rather than up from the cell. */
  const page = aPage();
  const door = doorOn();
  const august = aMonthPanel(2026, 8, { days: 31 });
  const september = aMonthPanel(2026, 9, { days: 30 });
  const pressedInAugust = watchTheDays(august, 2026, 8);
  const pressedInSeptember = watchTheDays(september, 2026, 9);
  const both = thing('div');
  both.append(august, september);
  page.body.append(both);

  check('a calendar that labels nothing is driven by the heading above the days',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
  check('and with two months side by side it pressed the days in the right one',
    JSON.stringify(pressedInAugust) === JSON.stringify(['2026-08-25', '2026-08-26']));
  check('and pressed nothing at all in the other month', pressedInSeptember.length === 0);
}

{
  /* **A CALENDAR OPENS ON WHATEVER MONTH IT LIKES**, and the day wanted is
   * often not on it. The reference steps through up to fourteen months, and it
   * goes BACKWARDS as readily as forwards -- a night catching up an old day
   * needs the arrow the other way. */
  const page = aPage();
  const door = doorOn();
  let showing = 10;
  const holder = thing('div');
  const draw = () => {
    holder.textContent = '';
    holder.append(aMonthPanel(2026, showing, { label: meeshoOrdersLabel, days: 31 }));
  };
  const back = thing('button', '', { attrs: { 'aria-label': 'Previous Month' } });
  back.addEventListener('click', () => { showing -= 1; draw(); });
  const on = thing('button', '', { attrs: { 'aria-label': 'Next Month' } });
  on.addEventListener('click', () => { showing += 1; draw(); });
  draw();
  page.body.append(back, on, holder);

  check('a calendar showing the wrong month is stepped backwards to the right one',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
  check('and it stopped on the month it wanted rather than stepping past it', showing === 8);
}

{
  const page = aPage();
  const door = doorOn();
  let showing = 6;
  const holder = thing('div');
  const draw = () => {
    holder.textContent = '';
    holder.append(aMonthPanel(2026, showing, { label: meeshoOrdersLabel, days: 31 }));
  };
  const on = thing('button', '>');
  on.addEventListener('click', () => { showing += 1; draw(); });
  draw();
  page.body.append(on, holder);

  check('and forwards when the day wanted is later, with an arrow that has no name at all',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
  check('landing on the right month', showing === 8);
}

{
  /* **AN ARROW DRAWN AS A CHARACTER RATHER THAN A WORD**, which is the commoner
   * shape. The driver spells these five characters as numbers because every
   * file here is plain ASCII and the commit gate reads a diff through Windows'
   * own encoding, which cannot read an arrow -- so this presses a real one and
   * proves the spelling is still the character it means. */
  const page = aPage();
  const door = doorOn();
  let showing = 7;
  const holder = thing('div');
  const draw = () => {
    holder.textContent = '';
    holder.append(aMonthPanel(2026, showing, { label: meeshoOrdersLabel, days: 31 }));
  };
  const on = thing('button', '\u203a');
  on.addEventListener('click', () => { showing += 1; draw(); });
  draw();
  page.body.append(on, holder);

  check('an arrow written as a character rather than a word still steps the month',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === '');
  check('and it landed on the month it wanted', showing === 8);
}

{
  /* **A DAY THAT IS NOT THERE IS SAID, AND WHAT WAS LOOKED FOR IS SAID WITH
   * IT.** "Not found" on its own is the failure this whole product exists to
   * stop: a month of diagnosis went at a button that had not moved. */
  const page = aPage();
  const door = doorOn();
  page.body.append(aMonthPanel(2026, 8, { label: meeshoOrdersLabel, days: 20 }));
  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'));
  check('a day the calendar does not carry is refused', refused !== '');
  check('and the refusal says both ways that day would have been written',
    refused.includes(meeshoOrdersLabel(2026, 8, 25))
    && refused.includes(meeshoPaymentsLabel(2026, 8, 25)));
  check('and says plainly that nothing was set', refused.includes('No dates were set'));
}

{
  /* **TWO THINGS CLAIMING TO BE THE SAME DAY IS A REFUSAL, NOT A COIN TOSS**,
   * and it is the same rule `find` answers a count for. A file of the wrong
   * days is worse than no file, because nothing about it looks wrong after. */
  const page = aPage();
  const door = doorOn();
  const one = thing('td', '25', { attrs: { 'aria-label': meeshoOrdersLabel(2026, 8, 25) } });
  const two = thing('td', '25', { attrs: { 'aria-label': meeshoOrdersLabel(2026, 8, 25) } });
  page.body.append(aMonthPanel(2026, 8, { days: 31 }), one, two);
  check('two things claiming to be the same day refuses rather than picking one',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))).includes('2 things'));
}

{
  /* **A DAY THE PORTAL HAS SWITCHED OFF IS SAID, NOT SILENTLY CLICKED AT.**
   * Read off his own Flipkart on 2026-07-13: a day whose report period has not
   * opened yet keeps its ordinary look and is given `pointer-events: none`, so
   * a click does nothing at all and the step after fails somewhere unrelated. */
  const page = aPage();
  const door = doorOn();
  const panel = aMonthPanel(2026, 8, { label: meeshoOrdersLabel, days: 31 });
  page.body.append(panel);
  labelled(panel, meeshoOrdersLabel(2026, 8, 26)).style.pointerEvents = 'none';
  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'));
  check('a day the portal has switched off is refused rather than clicked at',
    refused.includes('switched off'));
  check('and the refusal names the day', refused.includes('2026-08-26'));
  check('and it is not reported as the day being missing',
    !refused.includes('is not on the calendar'));
}

{
  /* **AND THE REFUSAL CARRIES A MARK, NOT ONLY WORDS -- HIS RULING, 2026-09-14.**
   * A day the portal has not built is "not available yet" rather than a failure,
   * and the walk tells the two apart by this mark alone, so the sentence stays
   * free to change. */
  const page = aPage();
  const door = doorOn();
  const panel = aMonthPanel(2026, 8, { label: meeshoOrdersLabel, days: 31 });
  page.body.append(panel);
  labelled(panel, meeshoOrdersLabel(2026, 8, 26)).style.pointerEvents = 'none';
  let thrown = null;
  try {
    await door.pick_range('2026-08-25', '2026-08-26');
  } catch (wrong) {
    thrown = wrong;
  }
  check('a day the portal has not built is marked as not available, not only described',
    Boolean(thrown) && thrown.dayNotAvailable === true);
}

{
  /* **THE SECOND WAY THE SAME PORTAL SWITCHES A DAY OFF, WHICH THE CHECK ABOVE
   * CANNOT SEE AT ALL.** Confirmed with the browser's own tools on 2026-07-14,
   * a day later than the one above: a day genuinely outside the range gets a
   * `blocked_out_of_range` class that **leaves pointer-events entirely alone**
   * and says so only in the cursor -- `no-drop` where a day that really can be
   * pressed says `pointer`. Two techniques, one grey day on the screen, and one
   * check could never have caught both.
   *
   * **AND IT IS ASKED FOR RATHER THAN ASSUMED, which is the other half of the
   * lesson.** "Anything that is not a pointer is switched off" is that one
   * portal's habit and not a rule of browsers, so the same page and the same
   * cell, with the recipe not saying so, is pressed. */
  const page = aPage();
  const door = doorOn();
  const panel = aMonthPanel(2026, 8, { days: 31 });
  for (const cell of everyDayCell(panel)) cell.style.cursor = 'pointer';
  everyDayCell(panel).find((one) => one.textContent === '26').style.cursor = 'no-drop';
  page.body.append(panel);
  const refused = await saidAfterWaiting(
    () => door.pick_range('2026-08-25', '2026-08-26', 0, true));
  check('on a calendar that says it in the cursor, a day switched off that way is refused',
    refused.includes('switched off') && refused.includes('2026-08-26'));
  /* **AND NOT ONE THAT KEEPS ITS POINTER**, or the rule would refuse every day
   * on the calendar and read exactly like the portal being shut. */
  const pressed = watchTheDays(panel, 2026, 8);
  check('and a day on that same calendar that keeps its pointer is still pressed',
    (await saidAfterWaiting(() => door.pick_range('2026-08-24', '2026-08-25', 0, true))) === ''
    && JSON.stringify(pressed) === JSON.stringify(['2026-08-24', '2026-08-25']));
}

{
  /* **THE NEXT MONTH'S FIRST DAYS, DRAWN GREYED AT THE END OF THIS MONTH'S GRID.**
   * Measured on his Flipkart traffic calendar, 2026-09-14: the `Sep 2026` panel
   * reads `1 ... 30 1 2 3 4`, the spill-over days `cursor: not-allowed`, and
   * asking for 09-01 refused on two "1"s. */
  const spillOver = (switchOffTheRealOne = false) => {
    const panel = aMonthPanel(2026, 9, { days: 30 });
    for (const cell of everyDayCell(panel)) cell.style.cursor = 'pointer';
    const grid = everyDayCell(panel)[0].parentNode;
    for (let d = 1; d <= 4; d += 1) {
      const next = thing('td', String(d));
      next.style.cursor = 'not-allowed';
      grid.append(next);
    }
    const real = everyDayCell(panel)[0];
    if (switchOffTheRealOne) real.style.cursor = 'not-allowed';
    return { panel, real, greyed: everyDayCell(panel)[30] };
  };

  {
    const page = aPage();
    const door = doorOn();
    const { panel, real, greyed } = spillOver();
    const hits = [];
    real.addEventListener('click', () => hits.push('real'));
    greyed.addEventListener('click', () => hits.push('greyed'));
    page.body.append(panel);
    check('a greyed spill-over day is not mistaken for the day asked for',
      (await saidAfterWaiting(() => door.pick_range('2026-09-01', '2026-09-01', 0, true))) === ''
      && hits.length > 0 && hits.every((one) => one === 'real'));
  }
  {
    const page = aPage();
    const door = doorOn();
    const { panel } = spillOver();
    page.body.append(panel);
    check('and on a calendar the recipe says nothing about, the next month\'s days after the month\'s own run are not counted',
      (await saidAfterWaiting(() => door.pick_range('2026-09-01', '2026-09-01'))) === '');
  }
  {
    /* **THE PREVIOUS MONTH'S LAST DAYS LEAD THE GRID (Flipkart ads, 28 Oct 2026: October opens `27 28 29 30` of September, so "27" matched twice and all five ads reports failed).**
     * No cursor flag here: the order of the days alone says which "27" is October's. */
    const page = aPage();
    const door = doorOn();
    const panel = thing('div');
    panel.append(thing('div', 'October 2026'));
    const grid = thing('div');
    const leading = [27, 28, 29, 30].map((d) => thing('td', String(d)));
    const own = Array.from({ length: 31 }, (_, i) => thing('td', String(i + 1)));
    grid.append(...leading, ...own);
    panel.append(grid);
    const hits = [];
    leading[0].addEventListener('click', () => hits.push('september'));
    own[26].addEventListener('click', () => hits.push('october'));
    page.body.append(panel);
    check('a day also drawn at the head of the grid from the month before is the month\'s own day',
      (await saidAfterWaiting(() => door.pick_range('2026-10-27', '2026-10-27'))) === ''
      && hits.length > 0 && hits.every((one) => one === 'october'));
  }
  {
    const page = aPage();
    const door = doorOn();
    const { panel } = spillOver(true);
    page.body.append(panel);
    check('and when the real day is greyed too, it is switched off, not ambiguous',
      (await saidAfterWaiting(() => door.pick_range('2026-09-01', '2026-09-01', 0, true)))
        .includes('switched off'));
  }
  {
    /* **ONLY DAY NUMBERS THAT ARE ON SHOW SAY WHERE THE MONTH STARTS:** a "1" in the grid that is not painted (a hidden spare) is not the month's first day. */
    const page = aPage();
    const door = doorOn();
    const panel = thing('div');
    panel.append(thing('div', 'October 2026'));
    const grid = thing('div');
    const spare = thing('td', '1', { box: NOT_PAINTED });
    const leading = [27, 28, 29, 30].map((d) => thing('td', String(d)));
    const own = Array.from({ length: 31 }, (_, i) => thing('td', String(i + 1)));
    grid.append(spare, ...leading, ...own);
    panel.append(grid);
    const hits = [];
    leading[0].addEventListener('click', () => hits.push('september'));
    own[26].addEventListener('click', () => hits.push('october'));
    page.body.append(panel);
    check('a hidden "1" does not start the month early, so the month before\'s day is still not taken',
      (await saidAfterWaiting(() => door.pick_range('2026-10-27', '2026-10-27'))) === ''
      && hits.length > 0 && hits.every((one) => one === 'october'));
  }
  {
    /* **NO "1" TO START THE MONTH FROM: THE CELLS COME AS THEY WERE FOUND** (so two of the same day stay two and are refused as ambiguous, not narrowed to the last). */
    const page = aPage();
    const door = doorOn();
    const panel = thing('div');
    panel.append(thing('div', 'October 2026'));
    const grid = thing('div');
    const first = thing('td', '27');
    const second = thing('td', '27');
    grid.append(thing('td', '26'), first, thing('td', '28'), second);
    panel.append(grid);
    const hits = [];
    first.addEventListener('click', () => hits.push('first'));
    second.addEventListener('click', () => hits.push('second'));
    page.body.append(panel);
    const refused = await saidAfterWaiting(() => door.pick_range('2026-10-27', '2026-10-27'));
    check('with no "1" in the grid, two of the same day are refused rather than one of them taken', refused !== '' && hits.length === 0);
  }
}

{
  /* **THE SAME CELL, ON A CALENDAR THE RECIPE SAYS NOTHING ABOUT, IS PRESSED.**
   * An ordinary unstyled cell has no pointer cursor either, so a door that read
   * the cursor everywhere would refuse days that are perfectly available on
   * somebody else's portal. That is why this is a fact the recipe carries. */
  const page = aPage();
  const door = doorOn();
  const panel = aMonthPanel(2026, 8, { days: 31 });
  everyDayCell(panel).find((one) => one.textContent === '26').style.cursor = 'no-drop';
  const pressed = watchTheDays(panel, 2026, 8);
  page.body.append(panel);
  check('the same day on a calendar the recipe says nothing about is pressed as normal',
    (await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26'))) === ''
    && JSON.stringify(pressed) === JSON.stringify(['2026-08-25', '2026-08-26']));
}

{
  /* **BOXES STILL WIN WHERE A PORTAL REALLY HAS THEM.** Neither of his does
   * today -- both are calendars -- but the reference tries native date boxes
   * first on both platforms, and where exactly two exist there is nothing to
   * guess about which is which. */
  const page = aPage();
  const door = doorOn();
  const from = thing('input', '', { type: 'date' });
  const to = thing('input', '', { type: 'date' });
  const panel = aMonthPanel(2026, 8, { label: meeshoOrdersLabel, days: 31 });
  const pressed = watchTheDays(panel, 2026, 8);
  page.body.append(from, to, panel);
  await door.pick_range('2026-08-25', '2026-08-26');
  check('with two date boxes AND a calendar, the boxes are used',
    from.value === '2026-08-25' && to.value === '2026-08-26');
  check('and nothing on the calendar was pressed', pressed.length === 0);
}

/* ------------------------------------------------ something over the page */

{
  const page = aPage();
  const door = doorOn();
  check('a clear page has nothing over it', door.overlays().length === 0);

  /* **READ OFF HIS OWN MEESHO PANEL ON 2026-08-27.** The promotion sits on
   * role="dialog", its close control is an `<img>` with no class, no label and
   * no text, and Escape does not shut it. Nothing here tries. */
  page.body.append(thing('div', 'Abhi Update Karein', {
    attrs: { role: 'dialog' }, box: BIG,
  }));
  const over = door.overlays();
  check('a promotion sitting over the page is reported', over.length === 1);
  check('with the size the browser painted it', over[0].width === 600 && over[0].height === 400);
  check('and the words on it, so it can be recognised again',
    over[0].text === 'Abhi Update Karein');
  /* **A DIALOG THAT FLOWS WITH THE PAGE DOES NOT SWALLOW A CLICK.** */
  check('and it does not block, because nothing is laid over the page',
    over[0].blocks === false);
}

{
  /* **THE NEAR-MISS THAT CHANGED THIS RULE, both sides measured on his own
   * Meesho on 2026-08-28.** The download menu the recipe opens ON PURPOSE
   * declares itself a dialog and is 232 x 196. The promotion that cost a month
   * of "button not found" is 414 x 330 and sits on a full-screen backdrop.
   * Judged by size, four pixels separated them. */
  const page = aPage();
  const door = doorOn();
  const menu = thing('div', 'GST ReportTax InvoicePayments to Date', {
    attrs: { role: 'dialog' },
    box: { top: 0, bottom: 196, left: 0, right: 232, width: 232, height: 196 },
  });
  page.body.append(menu);
  check('a menu the door opened itself is not something covering the page',
    door.overlays().every((one) => one.blocks === false));

  /* Now the promotion: the same kind of dialog, but laid over everything. */
  const backdrop = thing('div', '', {
    box: { top: 0, bottom: 800, left: 0, right: 1280, width: 1280, height: 800 },
  });
  backdrop.style.position = 'fixed';
  page.body.append(backdrop);
  check('while a backdrop laid over the whole window does block',
    door.overlays().some((one) => one.blocks === true));

  /* And one that is laid over the page but only covers a corner does not. */
  page.body.replaceChildren();
  const corner = thing('div', 'Saved', {
    box: { top: 0, bottom: 80, left: 0, right: 250, width: 250, height: 80 },
  });
  corner.style.position = 'fixed';
  page.body.append(corner);
  check('and a small notice pinned to a corner does not block',
    door.overlays().every((one) => one.blocks === false));

  /* Nor does something the size of the window that simply flows with it -- that
   * is the page's own content, not a covering. */
  page.body.replaceChildren();
  page.body.append(thing('main', 'the whole page', {
    box: { top: 0, bottom: 800, left: 0, right: 1280, width: 1280, height: 800 },
  }));
  check('nor does the page own content, which is not laid over anything',
    door.overlays().length === 0);

  /* **MEASURED ON HIS OWN FLIPKART SELLER INSIGHTS, 2026-09-21 (A58, Job 3).**
   * The only full-window thing laid over that page was
   * `div.styles__Backdrop-sc-93p85o-1`: fixed, 1280 x 529, and
   * `visibility: hidden` with `opacity: 0` -- a drawer's backdrop kept ready,
   * not shown. It made every miss on that page read "something is covering the
   * page". A backdrop nobody can see, or that lets clicks through, covers
   * nothing. */
  const hiddenOne = (set) => {
    page.body.replaceChildren();
    const sheet = thing('div', '', {
      box: { top: 0, bottom: 800, left: 0, right: 1280, width: 1280, height: 800 },
    });
    sheet.style.position = 'fixed';
    set(sheet.style);
    page.body.append(sheet);
    return door.overlays().every((one) => one.blocks === false);
  };
  check('a full-window backdrop that is visibility:hidden does not block',
    hiddenOne((s) => { s.visibility = 'hidden'; }));
  check('nor one drawn with opacity 0',
    hiddenOne((s) => { s.opacity = '0'; }));
  check('nor one that lets every click through (pointer-events: none)',
    hiddenOne((s) => { s.pointerEvents = 'none'; }));

  /* **A82, MEASURED BY CONTROL ON HIS REPORTS CENTRE 2026-10-20.** The only full-window thing was Flipkart's own
   * content panel: fixed, 479 elements, holding the table. It is the page, not a sheet over it. */
  const contentPanel = (inside) => {
    page.body.replaceChildren();
    const panel = thing('section', 'ReportsRequest New Report', {
      box: { top: 0, bottom: 800, left: 0, right: 1280, width: 1280, height: 800 },
    });
    panel.style.position = 'fixed';
    for (const one of inside) panel.append(one);
    page.body.append(panel);
    return door.overlays().every((one) => one.blocks === false);
  };
  check('a fixed full-window panel that holds the table of the page is the page, not a covering',
    contentPanel([thing('table', 'rows')]));
  check('and so is one that holds a role=table grid',
    contentPanel([thing('div', 'rows', { attrs: { role: 'table' } })]));
  check('and so is one that simply holds a whole page of elements',
    contentPanel(Array.from({ length: 160 }, () => thing('div', 'x'))));
  page.body.replaceChildren();
  const wrap = thing('div', '', { box: { top: 0, bottom: 800, left: 0, right: 1280, width: 1280, height: 800 } });
  wrap.style.position = 'fixed';
  wrap.append(thing('div', 'Big sale', {
    attrs: { role: 'dialog' }, box: { top: 100, bottom: 430, left: 100, right: 514, width: 414, height: 330 },
  }));
  page.body.append(wrap);
  wrap.append(thing('table', 'a table inside the promotion'));
  check('and still blocks when the promotion carries a table, because a box holding a dialog is a sheet',
    door.overlays().some((one) => one.blocks === true));
  check('but a backdrop with a small promotion in it still blocks',
    door.overlays().some((one) => one.blocks === true));

  /* **UNDER INVESTIGATION, JOB 3B, 2026-09-22 -- NOT YET NAMED AS THE CAUSE.**
   * `fk_views` read "something is covering the page" again in the 03:30 timed
   * sync, after Job 3's hidden-backdrop fix. Looking at what "sits over the
   * whole page" measures: `position`, `visibility`, `opacity`, `pointer-events`
   * and a box `width`/`height` at least 90% of the window -- **never where that
   * box actually SITS**. A React picker kept mounted and moved off-screen
   * (`transform: translate(-9999px, 0)`, or a large negative `left`) after its
   * own "Done" is clicked -- which is exactly what `fk_views` presses right
   * before this wait -- would still report a box that size and still pass
   * every check here, though it swallows no click at all. **This is written
   * down because it is a real gap, not because it is proved to be today's
   * cause** -- his console line settles that. */
  const offScreenOne = (left) => {
    page.body.replaceChildren();
    const sheet = thing('div', '', {
      box: { top: 0, bottom: 800, left, right: left + 1280, width: 1280, height: 800 },
    });
    sheet.style.position = 'fixed';
    page.body.append(sheet);
    return door.overlays().every((one) => one.blocks === false);
  };
  check('a full-size backdrop moved off-screen does not block',
    offScreenOne(-4000));

  /* **THE EDGES OF THAT MEASUREMENT (EX1, 2026-10-03).** Only a box that does
   * not overlap the window at all stops blocking. Anything that overlaps it
   * still blocks what it covers, so nothing that blocked before stops. */
  const placed = (box) => {
    page.body.replaceChildren();
    const sheet = thing('div', '', { box });
    sheet.style.position = 'fixed';
    page.body.append(sheet);
    return door.overlays().some((one) => one.blocks === true);
  };
  const full = (left, top) => ({
    top, bottom: top + 800, left, right: left + 1280, width: 1280, height: 800,
  });
  check('a full-size backdrop moved off to the right does not block', !placed(full(4000, 0)));
  check('nor one moved above the window', !placed(full(0, -4000)));
  check('nor one moved below it', !placed(full(0, 4000)));
  check('nor one whose right edge only just touches the window edge', !placed(full(-1280, 0)));
  check('a backdrop in its place still blocks', placed(full(0, 0)));
  check('and one slid part-way off to the left still blocks what it covers',
    placed(full(-640, 0)));
  check('and one slid part-way off the top still blocks what it covers',
    placed(full(0, -400)));
  check('and one slid just a little off the window still blocks', placed(full(-100, -50)));
  check('and one overhanging the window on every side still blocks',
    placed({ top: -50, bottom: 850, left: -50, right: 1330, width: 1380, height: 900 }));
  /* A box that gives a size and no position is judged by size, as it always was. */
  check('a box that reports only its size is still judged by size',
    placed({ width: 1280, height: 800 }));
  /* An absolutely positioned one scrolled out of a container reads the same way
   * as a translated one: its window position is off the window. */
  page.body.replaceChildren();
  const scrolledAway = thing('div', '', { box: full(0, -2400) });
  scrolledAway.style.position = 'absolute';
  page.body.append(scrolledAway);
  check('an absolute backdrop scrolled out of the window does not block',
    door.overlays().every((one) => one.blocks === false));
  /* A dialog moved off-screen is still said to be there, but not to block. */
  page.body.replaceChildren();
  const parkedDialog = thing('div', 'Pick a date', { attrs: { role: 'dialog' }, box: full(-4000, 0) });
  parkedDialog.style.position = 'fixed';
  page.body.append(parkedDialog);
  check('a dialog parked off-screen is still reported', door.overlays().length === 1);
  check('but it does not block', door.overlays()[0].blocks === false);
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('div', 'a', { attrs: { 'aria-modal': 'true' }, box: BIG }));
  check('one that says only that it is modal is reported too', door.overlays().length === 1);
  check('and it says whether it would swallow a click',
    'blocks' in door.overlays()[0]);

  page.body.replaceChildren(thing('dialog', 'b', { box: BIG }));
  check('and so is a real dialog element', door.overlays().length === 1);

  page.body.replaceChildren(thing('div', 'c', { attrs: { role: 'dialog' }, box: NOT_PAINTED }));
  check('a dialog that is not being painted is not over anything',
    door.overlays().length === 0);
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('div', 'x'.repeat(400), { attrs: { role: 'dialog' }, box: BIG }));
  check('a great deal of words on it is cut down to something a log can hold',
    door.overlays()[0].text.length === 300);
}

/* **WORDS THE PAGE'S STYLE SHEET HIDES ARE NOT READ (his fourth live Amazon run, 27 Oct 2026):** the browser's own answer for how a node looks (display none, or hidden), not only the marks written on the node. */
{
  const page = aPage();
  const door = doorOn();
  const looksLike = new Map();
  const standIn = globalThis.getComputedStyle;
  globalThis.getComputedStyle = (node) => looksLike.get(node) || { display: 'block', visibility: 'visible' };
  const gone = thing('p', 'gone by display');
  const unseen = thing('p', 'gone by visibility');
  const shown = thing('p', 'shown');
  looksLike.set(gone, { display: 'none', visibility: 'visible' });
  looksLike.set(unseen, { display: 'block', visibility: 'hidden' });
  page.body.append(gone, unseen, shown);
  check('words a style sheet hides, by display or by visibility alone, are not read; the rest are',
    door.page_text() === 'shown');
  /* A node with no style of its own is not asked how it looks, and with no way of asking nothing is asked at all. */
  const bare = thing('p', 'no style', { style: null });
  page.body.append(bare);
  globalThis.getComputedStyle = (node) => (node.style ? { display: 'block', visibility: 'visible' } : { display: 'none', visibility: 'hidden' });
  check('a node with no style is read as it is, not asked how it looks', door.page_text().includes('no style'));
  globalThis.getComputedStyle = standIn;
}

/* ---------------------------------------------------------- what is on the page */

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('h1', 'Payments'), thing('p', '   settled    on\n 25 August '));
  check('the page is read back as the words on it',
    door.page_text() === 'Payments settled on 25 August');

  page.body.replaceChildren(thing('p', 'y'.repeat(9000)));
  check('and a very long page is cut down rather than sent whole',
    door.page_text().length === 5000);
}

/* **A PAGE'S SCRIPT TEXT IS NOT WHAT IT SAYS (his first live Amazon run, 27 Oct 2026).** Every "the page said" line of that run's log was Amazon's own script text, because the page was read as its
 * whole `textContent`, which holds the text of every `script` and `style`. It is read as what a person reads: no script, no style, and the words inside an open shadow root. */
{
  const page = aPage();
  const door = doorOn();
  const host = thing('kat-button', '');
  host.shadowRoot = { children: [thing('span', 'Request Report'), thing('style', '.kat{color:red}')] };
  page.body.append(
    thing('script', "csa('Config', {}); window.csa = 1;"),
    thing('style', '.a-button{margin:0}'),
    thing('noscript', 'Enable JavaScript'),
    thing('h1', 'All Orders'),
    host,
    thing('p', 'XML File available through API'),
  );
  check('the page is read as the words a person reads, not its script or style text',
    door.page_text() === 'All Orders Request Report XML File available through API');
}

/* **THE FRESH REVIEW'S FINDINGS ON THE SAME READ (27 Oct 2026).** Words placed directly in a shadow root are a TEXT node, not an element, so a root read only through `children` drops them; pieces of one
 * figure drawn next to each other (`<b>13</b>/10/2026`) must not be split by a space when a ROW is read (a period has none); and Amazon's own components (`kat-*`) can carry their words in a `label` attribute. */
{
  const page = aPage();
  const door = doorOn();
  const host = thing('kat-label', '');
  host.shadowRoot = { children: [], childNodes: [{ nodeType: 3, nodeValue: '13/10/2026 – 20/10/2026' }, { nodeType: 8, textContent: 'A COMMENT NOBODY READS' }] };
  const button = thing('kat-button', '');
  button.setAttribute('label', 'Request');
  page.body.append(host, button);
  check('words placed directly in a shadow root are read, not only its elements',
    door.page_text().includes('13/10/2026 – 20/10/2026') && !door.page_text().includes('A COMMENT'));
  check('and a kat component\'s label attribute is read as the words on it',
    door.page_text().includes('Request'));
}
{
  const page = aPage();
  const door = doorOn();
  const cell = thing('span', '', { box: BIG });
  cell.append(thing('b', '13', { box: BIG }), thing('i', '/10/2026', { box: BIG }));
  const row = thing('div', '', { box: BIG });
  const button = thing('button', 'Download Flat File V2', { box: BIG });
  button.style.cursor = 'pointer';
  row.append(cell, button);
  page.body.append(row);
  const rows = await door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, '');
  check('pieces of one figure drawn side by side are not split when a row is read',
    rows.length === 1 && rows[0].includes('13/10/2026'));
}

/* **TEXT THE PAGE HIDES IS NOT TEXT A PERSON READS, AND TWO CELLS DRAWN AS SPANS ARE TWO CELLS (the fresh review of 27 Oct 2026).** A node marked hidden, aria-hidden or display:none is left out (the page's hidden menus come first
 * in its body and filled the failure line); and a `span` is not run on into its neighbour, because real tables draw their cells as spans and `Statement 2` beside `6/10/2026` must not read `26/10/2026`. */
{
  const page = aPage();
  const door = doorOn();
  const hiddenOne = thing('div', 'Hidden menu words');
  hiddenOne.hidden = true;
  const ariaHidden = thing('div', 'Screen reader only words');
  ariaHidden.setAttribute('aria-hidden', 'true');
  const none = thing('div', 'Not displayed words');
  none.style.display = 'none';
  page.body.append(hiddenOne, ariaHidden, none, thing('p', 'What is on the screen'));
  check('words the page hides (hidden, aria-hidden, display none) are not read', door.page_text() === 'What is on the screen');
}
/* **A POP-UP THE PAGE KEEPS CLOSED IS NOT READ EITHER (his fourth live Amazon run, 27 Oct 2026):** the selling-experience dialog, the survey and the Seller Assistant error spent the failure line's characters. A closed `dialog`
 * and anything the page's style hides (display none or visibility hidden, as the browser works it out) are left out; an OPEN dialog is read. */
{
  const page = aPage();
  const door = doorOn();
  const closed = thing('dialog', 'Closed survey words');
  const openOne = thing('dialog', 'Open dialog words', { attrs: { open: '' } });
  const styled = thing('div', 'Styled away words');
  styled.style.display = 'none';
  const invisible = thing('div', 'Invisible words');
  invisible.style.visibility = 'hidden';
  page.body.append(closed, openOne, styled, invisible, thing('p', 'Report rows'));
  const said = door.page_text();
  check('a closed dialog and words the style hides are not read, an open dialog is',
    !said.includes('Closed survey') && !said.includes('Styled away') && !said.includes('Invisible') && said.includes('Open dialog words') && said.includes('Report rows'));
}
/* **A ROW WITH TWO DOWNLOADS, AND THE SECOND IS THE ONE WANTED (his fifth live Amazon run, 27 Oct 2026: az_returns):** Amazon's returns rows read `All Returns | 27 October 2026 at 4:49:28 pm IST | Download Download` (the XML, then the TSV). Each Download held the OTHER
 * match, so neither counted as sitting in a row and the lookup found nothing. Asked for by the second-of-two way, a row may hold its own pair, the newest day's row is the first in the page, and the TSV is the second of that pair. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const rowOf = (when, tag) => {
    const row = thing('div', '', { box: BIG });
    row.append(thing('span', 'All Returns', { box: BIG }), thing('span', when, { box: BIG }));
    /* TODAY'S rows carry an XML Download then a TSV Download; OLDER rows carry only the TSV (his Chrome, 27 Oct 2026). */
    for (const kind of (tag === 'old' ? ['tsv'] : ['xml', 'tsv'])) {
      const press = thing('a', 'Download', { box: BIG, attrs: { href: `/reports/report-${tag}.${kind}` } });
      press.style.cursor = 'pointer';
      press.addEventListener('click', () => pressed.push(`${tag} ${kind}`));
      row.append(press);
    }
    page.body.append(row);
  };
  rowOf('27 October 2026 at 4:49:28 pm IST', 'newest');
  rowOf('27 October 2026 at 8:07:10 am IST', 'earlier');
  rowOf('26 October 2026 at 6:36:21 am IST', 'old');
  check('plain pressable words find nothing on a row holding two Downloads, as the live run did',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['27 October 2026'], 'All Returns')) === 0);
  check('the link-ending way finds the one TSV link of each of today\'s rows and none of another day\'s',
    (await door.find(BY_THE_LINK_ENDING, '.tsv', true, 0, ['27 October 2026'], 'All Returns')) === 2);
  door.click(BY_THE_LINK_ENDING, '.tsv', true, ['27 October 2026'], true, 'All Returns');
  check('and it presses the TSV of the newest row, never the XML', pressed.length === 1 && pressed[0] === 'newest tsv');
}
/* **THE ADS ROW IS DONE ONLY WHEN ITS STATUS READS Completed (his Chrome, 27 Oct 2026):** Last run shows the new time the moment Run is pressed while Report status still reads Processing. Another report that is Completed today must not count. */
{
  const page = aPage();
  const door = doorOn();
  const rowOf = (name, status, lastRun) => {
    const row = thing('div', '', { box: BIG });
    const state = thing('span', status, { box: BIG });
    row.append(thing('span', name, { box: BIG }), state, thing('span', lastRun, { box: BIG }));
    page.body.append(row);
    return state;
  };
  const other = rowOf('Campaign - 10/26/2026T08:46:55', 'Completed', '27 Oct, 2026 9:30 AM');
  const ours = rowOf('Kartaan campaign by day', 'Processing', '27 Oct, 2026 9:01 PM');
  const older = rowOf('Kartaan old report', 'Completed', '26 Oct, 2026 9:30 AM');
  const mine = (day) => door.find(BY_TEXT, 'Completed', true, 0, [day], 'Kartaan campaign by day');
  check('a row still Processing is not Completed even with today as its last run, and another report that is Completed today does not stand in for it',
    (await mine('27 Oct, 2026')) === 0);
  ours.textContent = 'Completed';
  check('and the same row reading Completed with today as its last run is found, alone',
    (await mine('27 Oct, 2026')) === 1);
  check('while a Completed row of another day is never found for today', other !== older && (await mine('26 Oct, 2026')) === 0);
}
/* **THE ADS LIST IS A GRID THAT DRAWS EACH ROW IN TWO HALVES THAT SHARE `aria-rowindex` (his Chrome, 28 Oct 2026):** the left half holds the report name, its Actions and the Report status, the centre half holds Last modified and Last run, so today's date is never inside the half that holds the name and the status. A row's other half counts as part of the row. */
{
  const page = aPage();
  const door = doorOn();
  const left = thing('div', '', { box: BIG });
  const centre = thing('div', '', { box: BIG });
  const halves = (index, name, status, lastRun) => {
    const leftRow = thing('div', '', { box: BIG, attrs: { role: 'row', 'aria-rowindex': String(index) } });
    const nameCell = thing('div', '', { box: BIG });
    const actions = thing('button', '', { box: BIG });
    actions.append(thing('span', 'Actions', { box: BIG }));
    nameCell.append(thing('a', name, { box: BIG }), actions);
    const statusCell = thing('div', '', { box: BIG });
    const state = thing('p', status, { box: BIG });
    statusCell.append(state);
    leftRow.append(nameCell, statusCell, thing('div', '27 Oct, 2026', { box: BIG }));
    const centreRow = thing('div', '', { box: BIG, attrs: { role: 'row', 'aria-rowindex': String(index) } });
    centreRow.append(thing('div', lastRun, { box: BIG }), thing('div', '—', { box: BIG }));
    left.append(leftRow);
    centre.append(centreRow);
    return state;
  };
  halves(2, 'Campaign - 10/26/2026T08:46:55', 'Completed', '28 Oct, 2026 1:10 AM IST');
  const ours = halves(3, 'Kartaan campaign by day', 'Processing', '28 Oct, 2026 3:00 AM IST');
  halves(4, 'Kartaan old report', 'Completed', '26 Oct, 2026 3:00 AM IST');
  page.body.append(left, centre);
  const completedToday = (day) => door.find(BY_TEXT, 'Completed', true, 0, [day], 'Kartaan campaign by day');
  const actionsToday = (day) => door.find(BY_THE_BUTTON_BESIDE, 'Kartaan campaign by day', true, 0, [day], 'Actions');
  check('the saved report still Processing is not Completed, though its Last run is today in the OTHER half and another report is Completed today',
    (await completedToday('28 Oct, 2026')) === 0);
  check('and its Actions button is found by the date held in the other half of the row',
    (await actionsToday('28 Oct, 2026')) === 1 && (await actionsToday('26 Oct, 2026')) === 0);
  ours.textContent = 'Completed';
  check('once the status reads Completed, the row is found by the Last run date in the other half, alone',
    (await completedToday('28 Oct, 2026')) === 1 && (await completedToday('29 Oct, 2026')) === 0);
}
/* **A `kat-button` LABEL WITH A TRAILING SPACE IS THE SAME WORDS (his Chrome, 28 Oct 2026: the listings Download is `label="Download "`).** */
{
  const page = aPage();
  const door = doorOn();
  const download = thing('kat-button', '', { box: BIG, attrs: { label: 'Download ' } });
  download.style.cursor = 'pointer';
  page.body.append(download);
  check('a kat-button whose label has a trailing space is found by the plain word', (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, [], '')) === 1);
}
/* **THE COLUMN'S CHECKBOX IS TOGGLED BY ITS LABEL, NOT BY THE ROW (his Chrome, 27 Oct 2026, proved by the checkbox state before and after each click):** pressing `li[data-test-id="option-root-Date range"]` does nothing; the `label` inside it toggles it. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const row = thing('li', '', { box: BIG, attrs: { 'data-test-id': 'option-root-Date range' } });
  row.addEventListener('click', () => pressed.push('the row'));
  const label = thing('label', 'Date range', { box: BIG });
  label.addEventListener('click', () => pressed.push('the label'));
  row.append(label);
  page.body.append(row);
  door.click(BY_THE_LABEL_IN_TEST_ID, 'option-root-Date range');
  check('a column row is pressed by the label inside it, never by the row itself', pressed[0] === 'the label');
}
{
  const page = aPage();
  const door = doorOn();
  const row = thing('div', '', { box: BIG });
  row.append(thing('span', 'Statement 2', { box: BIG }), thing('span', '6/10/2026 – 13/10/2026', { box: BIG }));
  const button = thing('button', 'Download Flat File V2', { box: BIG });
  button.style.cursor = 'pointer';
  row.append(button);
  page.body.append(row);
  const rows = await door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, '');
  check('two cells drawn as spans are two cells, so their digits are not glued together',
    rows.length === 1 && rows[0].includes('6/10/2026 – 13/10/2026') && !rows[0].includes('26/10/2026'));
}

/* **A STATEMENT'S DOWNLOAD DRAWN DEEP INSIDE COMPONENTS (his second live Amazon run, 27 Oct 2026):** the row's words held only the button, because every component layer is a level and the climb gave up after six. A row is read up to twelve levels, still stopping at the first level that holds another statement's control. */
{
  const page = aPage();
  const door = doorOn();
  const aStatement = (period) => {
    const row = thing('div', '', { box: BIG });
    row.append(thing('span', period, { box: BIG }));
    let inside = thing('div', '', { box: BIG });
    const button = thing('button', 'Download Flat File V2', { box: BIG });
    button.style.cursor = 'pointer';
    inside.append(button);
    for (let level = 0; level < 8; level += 1) { const outer = thing('div', '', { box: BIG }); outer.append(inside); inside = outer; }
    row.append(inside);
    return row;
  };
  const table = thing('div', '', { box: BIG });
  table.append(aStatement('13/10/2026 – 20/10/2026'), aStatement('6/10/2026 – 13/10/2026'));
  page.body.append(table);
  const rows = await door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, '');
  check('a control drawn eight layers deep still reads its own row\'s period, and never the next row\'s',
    rows.length === 2 && rows[0].includes('13/10/2026 – 20/10/2026') && !rows[0].includes('6/10/2026') && rows[1].includes('6/10/2026 – 13/10/2026') && !rows[1].includes('13/10/2026 –'));
}

/* **HIS SECOND LIVE AMAZON RUN (27 Oct 2026, v0.1.22 build fab9caf).** Every failure line still showed the Seller Central side menu, because the menu is the first 400 words of the page; the ads form's "Report name" matched the
 * input AND a help icon beside it; and a failure should say which controls the page had. The page's navigation is left out of its words, the one box a label names is the typed-in one when there is one, and a failure carries
 * the words of what could be pressed. */
{
  const page = aPage();
  const door = doorOn();
  const side = thing('div', 'Account health Performance notifications');
  side.setAttribute('role', 'navigation');
  page.body.append(thing('nav', 'Orders Returns Payments menu'), thing('aside', 'Seller Assistant'), side, thing('h1', 'All Orders'), thing('p', 'XML File available'));
  check('the page\'s navigation (nav, aside, role navigation) is not part of the words a failure says it saw',
    door.page_text() === 'All Orders XML File available');
}
{
  const page = aPage();
  const door = doorOn();
  const request = thing('button', 'Request', { box: BIG });
  request.style.cursor = 'pointer';
  page.body.append(thing('p', 'Choose a date', { box: BIG }), request);
  check('and when something can be pressed the words of what can be pressed follow the page\'s own words',
    door.page_text() === 'Choose a date Request || pressable: Request');
}
{
  /* Only what is on show AND can be pressed is listed: a button that is not painted is left out, and so is a painted thing that cannot be pressed. */
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('p', 'Choose a date', { box: BIG }), thing('button', 'Hidden button', { box: NOT_PAINTED }));
  check('a button that is not painted, and words that cannot be pressed, are not listed as pressable',
    door.page_text() === 'Choose a date Hidden button');
}
{
  /* A pressable with no words (an icon) and one whose words run past 60 characters are not listed either, so a failure line is not spent on them. */
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('p', 'Choose a date', { box: BIG }), thing('button', '', { box: BIG }), thing('button', 'w'.repeat(80), { box: BIG }));
  check('a pressable with no words, or with a very long run of them, is not listed as pressable',
    !door.page_text().includes('pressable:'));
}
{
  const page = aPage();
  const door = doorOn();
  const input = thing('input', '', { type: 'text', value: 'Campaign - 10/27/2026', box: BIG });
  const icon = thing('i', '', { box: BIG });
  icon.style.cursor = 'pointer';
  const field = thing('div', '', { box: BIG });
  field.append(thing('label', 'Report name', { box: BIG }), icon, input);
  const heading = thing('div', '', { box: BIG });
  heading.append(thing('h4', 'Report name', { box: BIG }), icon);
  page.body.append(heading, field);
  check('the box a label names is the one something is typed in, never a help icon beside the words',
    (await door.find(BY_THE_CONTROL_BESIDE, 'Report name')) === 1);
}
/* -------------------------------------------------- is it asking to sign in? */

{
  const page = aPage();
  const door = doorOn();
  /* **A SIGNED-IN PAGE PART-WAY THROUGH DRAWING.** The seller's own top bar,
   * no sidebar yet. 54 of 71 real occurrences were this, and calling it
   * "signed out" is why a month of them read as one problem. */
  page.body.append(thing('div', 'Rumee Jewellery'), thing('div', 'Loading'));
  check('a page that has simply not finished drawing is not asking to sign in',
    door.needs_signing_in() === false);
}

{
  const page = aPage();
  const door = doorOn();
  /* **THE FAULT FOUND ON HIS OWN MEESHO, 2026-08-27.** Read as a run of letters
   * anywhere on the page, "Grow" matches inside "Grow Business" -- and that
   * word is not on the page at all as a thing anybody could press. It is the
   * loose match that cost nine days of payments, in the fix for a different
   * problem. */
  /* TWO of them, both hiding inside a longer name -- because the rule needs two
   * to fire, and one alone would pass whether the words were matched whole or
   * not. This is the check that would have caught the live fault. */
  page.body.append(thing('a', 'Grow Business'), thing('a', 'Shopsy Partner Programme'));
  check('signs hidden inside longer names are not signs',
    door.needs_signing_in() === false);
  check('and each of them really is on the page, loosely speaking',
    (await door.find(BY_ROLE_AND_TEXT, 'Grow', false)) === 1
    && (await door.find(BY_ROLE_AND_TEXT, 'Shopsy', false)) === 1);

  /* Nor is one that is merely written on the page rather than being a menu
   * item: the marketing site's menu is a row of things you can press. */
  page.body.replaceChildren(thing('p', 'Sell Online'), thing('p', 'Shopsy'));
  check('nor are two words merely written somewhere on the page',
    door.needs_signing_in() === false);

  page.body.replaceChildren(thing('a', 'Sell Online'));
  check('one menu item on its own is not enough either',
    door.needs_signing_in() === false);

  page.body.append(thing('a', 'Shopsy'));
  check('the public menu, which carries them together, is',
    door.needs_signing_in() === true);

  /* And a menu item the browser is not painting is not on the page. */
  page.body.replaceChildren(
    thing('a', 'Sell Online'), thing('a', 'Shopsy', { box: NOT_PAINTED })
  );
  check('and a menu item that is not being painted does not count',
    door.needs_signing_in() === false);
}


{
  const page = aPage();
  const door = doorOn();
  page.body.append(
    thing('input', '', { type: 'text' }),
    thing('input', '', { type: 'password' })
  );
  check('a box asking for a password is the portal asking, whatever else is on it',
    door.needs_signing_in() === true);

  page.body.replaceChildren(thing('input', '', { type: 'password', box: NOT_PAINTED }));
  check('and one that is not being painted is not being asked for',
    door.needs_signing_in() === false);

  page.body.replaceChildren(thing('input', '', { type: 'text' }));
  check('an ordinary box somebody types in is not the portal asking',
    door.needs_signing_in() === false);
  /* Stands for anything on the page that is not a box at all. A real one has no
   * kind to read; this one is given the kind that matters, so the rule that
   * only a box counts is the thing being proved. */
  page.body.replaceChildren(thing('div', 'password', { type: 'password' }));
  check('nor is something that merely says the word',
    door.needs_signing_in() === false);
}


/* --------------- a message from the page, and whether to believe it (D135) */

/* **THE PORTAL'S PAGE IS SOMEBODY ELSE'S CODE WITH SOMEBODY ELSE'S ADVERTS IN
 * IT.** Cycle 46 found that a message from it was believed on nothing but its
 * having come from that page -- so an advert could have posted bytes of its own
 * and they would have gone into the seller's Drive under a real report's name. */
{
  const theWindow = {};
  const genuine = {
    source: theWindow,
    currentTarget: theWindow,
    data: { kartaan: CAUGHT_A_FILE, secret: 'the-secret', file: 'the-genuine-file' },
  };
  const found = theCatcherSaid(genuine, 'the-secret');
  check('a message carrying the secret we are waiting for is ours', found !== null);
  check('and it hands back what was said', found.file === 'the-genuine-file');

  /* **THE FORGERY, and it is the whole reason this function exists.** Right
   * name, right page, right shape -- and no secret. */
  const forged = {
    source: theWindow,
    currentTarget: theWindow,
    data: { kartaan: CAUGHT_A_FILE, file: 'a-file-of-their-own' },
  };
  check('a message with no secret at all is refused',
    theCatcherSaid(forged, 'the-secret') === null);
  check('and one carrying the wrong secret is refused',
    theCatcherSaid({ ...forged, data: { ...forged.data, secret: 'a-guess' } }, 'the-secret') === null);
  /* **AND YESTERDAY'S SECRET IS THE WRONG SECRET.** The page can read one out of
   * the genuine message the moment it arrives; a fresh one every file is what
   * makes that too late to be any use. */
  check('and one carrying the secret from the file before is refused',
    theCatcherSaid({ ...forged, data: { ...forged.data, secret: 'the-one-before' } },
      'the-secret') === null);

  /* **NOTHING IS BELIEVED WHEN NOTHING IS BEING WAITED FOR.** Otherwise a
   * message arriving between two reports is read as belonging to the second. */
  check('nothing at all is believed when no file is being waited for',
    theCatcherSaid(genuine, null) === null);

  /* **AND NOT FROM ANOTHER FRAME.** A portal page can embed somebody else's, and
   * a message from it arrives at this same listener. */
  check('a message from a different window is refused',
    theCatcherSaid({ ...genuine, source: {} }, 'the-secret') === null);

  /* Ordinary page chatter is not an error, it is simply not ours. */
  check('a message that is not about a file at all is not ours',
    theCatcherSaid({ source: theWindow, currentTarget: theWindow, data: { hello: 1 } },
      'the-secret') === null);
  check('and neither is one with nothing in it',
    theCatcherSaid({ source: theWindow, currentTarget: theWindow }, 'the-secret') === null);
  check('and neither is nothing at all', theCatcherSaid(null, 'the-secret') === null);

  /* ---- AN ADDRESS IS NOT A FILE, AND IT IS NARROWED TWICE (2026-09-11)
   *
   * **THE BYTES OF A FILE CROSSED AS BYTES THE BROWSER ITSELF COPIED. AN
   * ADDRESS IS A STRING THE PAGE CHOSE**, and the extension goes and fetches
   * whatever it names with the seller's own cookies. An address nobody narrowed
   * is a way to put anything at all into the seller's Drive under a real
   * report's name -- the same harm as D135, by a shorter road. */
  const saying = (address) => theCatcherSaid({
    source: theWindow,
    currentTarget: theWindow,
    data: { kartaan: CAUGHT_A_FILE, secret: 'the-secret', address },
  }, 'the-secret');

  check('AN ADDRESS A REPORT REALLY COMES FROM IS BELIEVED',
    saying('https://storage.googleapis.com/meesho-prod/inventory.xlsx?X-Goog-Signature=aa')
      !== null);
  /* **THE ONE MEASURED ON HIS OWN PANEL ON 11 SEPTEMBER 2026**, 884 characters
   * of signed Google storage link behind a `target="_blank"` anchor. */
  check('and so is the one his own Meesho panel really hands over',
    aFileReallyComesFrom('https://storage.googleapis.com/x?y=1'));
  check('and a Flipkart one is reached by its own name, not by the Meesho one',
    aFileReallyComesFrom('https://seller-api.flipkart.com/a/b.csv'));
  /* **THE LISTING FILE, MEASURED ON HIS OWN PANEL 2026-09-14** -- opened with
   * `window.open(..., "_blank")`, which Chrome blocked while nothing took it. */
  check('AND FLIPKART\'S LISTING FILE, BY ITS OWN PATH, IS BELIEVED',
    saying('https://seller.flipkart.com/napi/listing/stockFileDownload?requestId=ab&fileName=S_listing.xls')
      !== null);
  check('while the portal\'s other addresses on the same name are still refused',
    saying('https://seller.flipkart.com/napi/riddler/fetchAssignedQuestionsCount?x=1') === null);

  /* **AMAZON'S LISTING FILE (his Chrome, 28 Oct 2026):** the Download kat-button calls `window.open('/listing/downloadfile?...')`, and a script click is no user gesture, so Chrome blocks it unless the catcher takes the address. By its own path only. */
  check("AND AMAZON'S LISTING FILE, BY ITS OWN PATH, IS BELIEVED",
    saying('https://sellercentral.amazon.in/listing/downloadfile?fileId=ab&name=All_Listings.txt') !== null);
  check("while Seller Central's other addresses are still refused",
    saying('https://sellercentral.amazon.in/home') === null && saying('https://evil.example/listing/downloadfile?x=1') === null);

  /* **AMAZON'S SETTLEMENT FILE (his Chrome, 28 Oct 2026):** "Download Flat File V2" opens a short-lived tab on `/payments/reports/download?referenceId=...&contentType=text/xls&fileName=...txt` and the file downloads from it; the catcher takes that path on Seller Central only. */
  check("AND AMAZON'S SETTLEMENT FILE, BY ITS OWN PATH, IS BELIEVED",
    saying('https://sellercentral.amazon.in/payments/reports/download?referenceId=00000000001&contentType=text/xls&fileName=00000000001.txt&ref_=xx_myp_allstmts_download') !== null);
  check("while Seller Central's other payments addresses and another host's same path are still refused",
    saying('https://sellercentral.amazon.in/payments/dashboard') === null && saying('https://evil.example/payments/reports/download?x=1') === null);

  /* **THE FORGERY THIS ONE STOPS.** Right page, right secret shape, right
   * everything -- and an address belonging to whoever wrote the advert. */
  check('AN ADDRESS THE PAGE CHOSE FOR ITSELF IS REFUSED, secret or no secret',
    saying('https://an-advert.example.com/whatever.xlsx') === null);
  check('and so is one on the portal own name, which is not where files come from',
    saying('https://supplier.meesho.com/panel/v3/new/services/x/inventory') === null);
  /* **AND NOT OVER A PLAIN CONNECTION.** A report fetched over `http:` can be
   * replaced in flight by anything between here and there. */
  check('and so is the same address without the secure connection',
    saying('http://storage.googleapis.com/x?y=1') === null);
  check('and so is one that is not an address at all',
    saying('') === null && saying('javascript:alert(1)') === null);
  /* **THE WORD IS NOT ENOUGH -- IT HAS TO BE THE HOST (review finding, 2026-10-05).** This used to be
   * written down as a known limit, because the list matched anywhere in the address; now the host
   * and the path are what is looked at. */
  check('a file that merely mentions the name in its path is NOT taken',
    saying('https://somewhere.example.com/storage.googleapis.com/x') === null);
  check('nor one that mentions it in its query, or in a host that only contains it',
    saying('https://evil.example/x?storage.googleapis.com') === null
    && saying('https://storage.googleapis.com.evil.example/x') === null
    && saying('https://notamazonaws.com/x') === null);
  check('a path word counts only on a platform host or its file storage',
    saying('https://evil.example/downloadorders/x.csv') === null
    && saying('https://seller.flipkart.com/napi/downloadorders/x.csv') !== null);
  check('a real storage link, with a query, on the storage host or a subdomain of it is still taken',
    saying('https://storage.googleapis.com/b/x.xlsx?sig=1') !== null
    && saying('https://bucket.s3.amazonaws.com/x.xlsx?sig=1') !== null);

  /* **AND A FILE STILL CROSSES AS A FILE**, untouched by any of this. */
  check('and a message carrying a file rather than an address is unaffected',
    theCatcherSaid(genuine, 'the-secret') !== null);
}

{
  /* ---- A LINK THAT IS NOT ON THE LIST (HIS RULING, 2026-09-14)
   *
   * **HIS QUESTION:** what happens when a real report link is not on the list?
   * Named when it is let go, and -- on the platform's own site only -- taken and
   * kept only if the bytes really open as a spreadsheet. */
  const bytesOf = (...numbers) => new Uint8Array(numbers);
  const textOf = (text) => new TextEncoder().encode(text);
  check('AN .xlsx (A ZIP) OPENS AS A SPREADSHEET', looksLikeASpreadsheet(bytesOf(0x50, 0x4b, 0x03, 0x04, 1, 2)));
  check('and so does an old .xls', looksLikeASpreadsheet(bytesOf(0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1)));
  check('and so does a CSV', looksLikeASpreadsheet(textOf('Order ID,SKU,Quantity\nOD1,DJ-5,1\n')));
  check('A WEB PAGE DOES NOT, whatever the server called it',
    !looksLikeASpreadsheet(textOf('<!doctype html><html><body>Sign in</body></html>')));
  check('nor does plain text with no columns', !looksLikeASpreadsheet(textOf('hello\nworld\n')));
  check('nor does nothing at all', !looksLikeASpreadsheet(new Uint8Array(0)) && !looksLikeASpreadsheet(null));

  const flipkartPage = 'https://seller.flipkart.com/index.html#dashboard/listings-management';
  check('A LINK ON FLIPKART\'S OWN SITE, ASKED FROM A FLIPKART PAGE, IS ON THE PLATFORM\'S OWN SITE',
    onThePlatformsOwnSite('https://seller.flipkart.com/napi/listing/somethingNew?x=1', flipkartPage));
  check('but not when the page asking is Meesho\'s',
    !onThePlatformsOwnSite('https://seller.flipkart.com/napi/x', 'https://supplier.meesho.com/panel/v3/new/'));
  check('and never another site, whatever page asks',
    !onThePlatformsOwnSite('https://files.example.com/report.xls', flipkartPage));
  check('and never over a plain connection',
    !onThePlatformsOwnSite('http://seller.flipkart.com/napi/x', 'http://seller.flipkart.com/index.html'));

  const theSameWindow = {};
  const asTheCatcherSaysIt = (address, origin) => theCatcherSaid({
    source: theSameWindow, currentTarget: theSameWindow, origin,
    data: { kartaan: CAUGHT_A_FILE, secret: 's', address },
  }, 's');
  const unlisted = asTheCatcherSaysIt('https://seller.flipkart.com/napi/listing/somethingNew', 'https://seller.flipkart.com');
  check('A NEW LINK ON THE SAME SITE IS BELIEVED ONLY AS SOMETHING STILL TO BE PROVED A SPREADSHEET',
    unlisted !== null && unlisted.mustBeASpreadsheet === true);
  check('while a new link on another site is still refused outright',
    asTheCatcherSaysIt('https://files.example.com/report.xls', 'https://seller.flipkart.com') === null);
  const listed = asTheCatcherSaysIt('https://storage.googleapis.com/x.xlsx', 'https://supplier.meesho.com');
  check('and a link on the list is believed as before, with nothing added to prove',
    listed !== null && listed.mustBeASpreadsheet === undefined);

  check('NOTHING LET GO SAYS NOTHING', whatThePageTriedToOpen([]) === '' && whatThePageTriedToOpen(null) === '');
  const named = whatThePageTriedToOpen(['https://files.example.com/report.xls?token=the-key', 'not an address']);
  check('A LINK LET GO IS NAMED IN A FAILURE -- WITHOUT THE KEY AFTER THE ?',
    named.includes('https://files.example.com/report.xls') && !named.includes('the-key'));
  const { readFileSync: readIt } = await import('node:fs');
  check('and the catcher spells "a link it did not take" exactly as this file does',
    readIt(new URL('./catch-blob.js', import.meta.url), 'utf8').includes(`'${DECLINED_A_LINK}'`));
}


/* ------------- a page whose extension was reloaded under it (11 Sep 2026) */

/* **TWICE IN ONE DAY A DEAD PAGE WAS READ AS AN EMPTY RECORD.** The swallow in
 * `content.js` answered `null` to both the ordinary torn-down-mid-sentence case
 * and the permanent one, and `null` reads as "asked, and there was nothing
 * there". These two are the whole of the difference. */
{
  const gone = theExtensionIsGone({});
  check('a page whose extension is gone is answered, not given nothing',
    gone !== null && gone.extensionWasReloaded === true
      && /reload the page/i.test(gone.wrong));

  check('and an ordinary failure with the extension still there is still swallowed',
    theExtensionIsGone({ id: 'aaaabbbbccccddddeeeeffffgggghhhh' }) === null);
}


/* ------------- a thing drawn rather than pressed, and the press that walks up */

{
  /* **HIS OWN ADS REPORT, 2026-09-14: `found[0].click is not a function`.** A
   * calendar's month arrow is drawn as a picture, and the innermost thing
   * carrying it is an `<svg>`. **`click()` is a method of HTML elements and an
   * SVG element has none**, so pressing the innermost thing threw a JavaScript
   * error -- and what reached the seller was a sentence about a function, naming
   * no report, no page and no control.
   *
   * **WALKING UP IS WHAT A PERSON'S CLICK DOES.** A picture inside a button is
   * not the button. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const button = thing('button');
  const picture = thing('svg', 'Submit');
  picture.style.cursor = 'pointer';
  delete picture.click;
  Object.defineProperty(picture, 'click', { value: undefined, configurable: true });
  button.click = () => pressed.push('the button');
  button.append(picture);
  page.body.append(button);

  check('a picture with the words on it is what the innermost rule finds',
    (await door.find(BY_PRESSABLE_TEXT, 'Submit')) === 1);
  door.click(BY_PRESSABLE_TEXT, 'Submit');
  check('and the press goes to the button around it, not to the picture',
    pressed.length === 1 && pressed[0] === 'the button');
}

{
  /* **AND WHEN NOTHING AROUND IT CAN BE PRESSED, IT SAYS SO NAMING THE TAG**
   * rather than throwing a language error at a seller. */
  const page = aPage();
  const door = doorOn();
  const picture = thing('svg', 'Submit');
  picture.style.cursor = 'pointer';
  Object.defineProperty(picture, 'click', { value: undefined, configurable: true });
  Object.defineProperty(page.body, 'click', { value: undefined, configurable: true });
  page.body.append(picture);
  let said = '';
  try { door.click(BY_PRESSABLE_TEXT, 'Submit'); } catch (wrong) { said = wrong.message; }
  check('nothing pressable anywhere is a sentence, not a crash about a function',
    said.includes('drawn rather than pressed') && said.includes('<svg>'));
  check('and it never says anything about a function',
    !said.includes('is not a function'));
}


/* ------------ an ambiguous refusal names where each match sits (A58) */

{
  /* **HIS OWN ADS FSN REPORT, 2026-09-14.** It refused saying *"2 things match
   * Consolidated FSN Report"* -- and by hand, on the same page, there was one.
   * The page the walk kept did not contain the words at all, so a count and
   * nothing else could only be answered by guessing. **The refusal now carries
   * the shape of each match, and nothing of the page's own words.** */
  const page = aPage();
  const door = doorOn();
  const list = thing('div', '', { attrs: { id: 'popover-content' } });
  const option = thing('div', 'Consolidated FSN Report');
  option.style.cursor = 'pointer';
  list.append(option);
  const shown = thing('div', '', { attrs: { role: 'status' } });
  const echo = thing('span', 'Consolidated FSN Report');
  echo.style.cursor = 'pointer';
  shown.append(echo);
  page.body.append(list, shown);
  let said = '';
  try { door.click(BY_PRESSABLE_TEXT, 'Consolidated FSN Report'); } catch (wrong) { said = wrong.message; }
  check('an ambiguous refusal still says how many matched',
    said.includes('2 things on the page match'));
  check('and names where each one sits, so the next run is a measurement',
    said.includes('#popover-content') && said.includes('role=status'));
}

{
  /* ---- BANNERS AND POP-UPS (HIS RULING, 2026-09-14)
   *
   * **HIS WORDS:** banners "come and go very frequently. So your code has to be
   * that fast." A red banner on his returns page was gone before anybody read
   * it. Banners are kept by their words the moment they are drawn; pop-ups are
   * shut by a control that says it closes something, never in the top bar. */
  const alert = thing('div', 'Report is requested successfully.', { attrs: { role: 'alert' }, box: BIG });
  check('A BANNER THAT SAYS IT IS AN ALERT IS READ',
    whatABannerSays(alert) === 'Report is requested successfully.');
  const toast = thing('div', 'Report has already been requested',
    { className: 'styles__Toast-sc-1 red', box: BIG });
  check('and so is one named like a toast, however the page styles it',
    whatABannerSays(toast) === 'Report has already been requested');
  check('while an ordinary piece of the page is not a banner',
    whatABannerSays(thing('div', 'Date of Closure', { box: BIG })) === '');
  const topBar = thing('header', '', { box: BIG });
  const bell = thing('div', '3 new notifications', { className: 'notification-count', box: BIG });
  topBar.append(bell);
  check('and nothing in the top bar counts, though its bell is named like one',
    whatABannerSays(bell) === '');

  const recorder = aBannerRecorder({ now: () => 7 });
  const page = aPage();
  const holder = thing('div', '', { box: BIG });
  const flash = thing('div', 'Something went wrong. Please try again', { attrs: { role: 'status' }, box: BIG });
  holder.append(flash);
  page.body.append(holder);
  recorder.look(holder);
  flash.remove();
  check('A BANNER THAT CAME AND WENT AT ONCE IS STILL KEPT, WORDS ONLY',
    recorder.seen().length === 1 && recorder.seen()[0].words === 'Something went wrong. Please try again');
  recorder.look(flash);
  check('and the same banner seen twice in a row is kept once', recorder.seen().length === 1);

  const withAPopUp = aPage();
  const door = doorOn();
  const bar = thing('header', '', { box: BIG });
  const barClose = thing('button', '', { attrs: { 'aria-label': 'Close' }, box: BIG });
  bar.append(barClose);
  const dialog = thing('div', '', { attrs: { role: 'dialog' }, box: BIG });
  const dialogClose = thing('button', '', { attrs: { 'aria-label': 'Close' }, box: BIG });
  dialog.append(dialogClose);
  withAPopUp.body.append(bar, dialog);
  const pressedWhich = [];
  barClose.addEventListener('click', () => pressedWhich.push('top bar'));
  dialogClose.addEventListener('click', () => { pressedWhich.push('dialog'); dialog.remove(); });
  const closed = door.close_pop_ups();
  check('A POP-UP\'S OWN CLOSE BUTTON IS PRESSED BEFORE THE FIRST STEP', pressedWhich.includes('dialog'));
  check('BUT NOTHING IN THE TOP BAR IS EVER PRESSED', !pressedWhich.includes('top bar'));
  check('and it says what it closed', closed.length === 1);

  const nothingToClose = aPage();
  const quietDoor = doorOn();
  const okButton = thing('button', 'OK', { box: BIG });
  let okPressed = false;
  okButton.addEventListener('click', () => { okPressed = true; });
  nothingToClose.body.append(okButton);
  check('and a button that merely says "OK" is never pressed',
    quietDoor.close_pop_ups().length === 0 && !okPressed);

  /* **MEASURED ON HIS OWN MEESHO PANEL, 2026-09-16.** The promotion that stopped
   * `me_views` is laid over the whole window and its only way out is a picture of
   * a cross: an `<img src=".../cross-grey.svg">` with no label, no role and no
   * pointer cursor. Every rule here asked the page to SAY it closed something. */
  const withACross = aPage();
  const crossDoor = doorOn();
  const promo = thing('div', '', { className: 'fixed inset-0 z-modal', box: BIG });
  const cross = thing('img', '', { attrs: { src: 'https://x.com/merlin/lined/cross-grey.svg' }, box: BIG });
  const takePart = thing('button', 'Participate Now', { box: BIG });
  promo.append(cross, takePart);
  withACross.body.append(promo);
  let crossPressed = false;
  let tookPart = false;
  cross.addEventListener('click', () => { crossPressed = true; promo.remove(); });
  takePart.addEventListener('click', () => { tookPart = true; });
  const shut = crossDoor.close_pop_ups();
  check('A PROMOTION WHOSE ONLY WAY OUT IS A PICTURE OF A CROSS IS SHUT',
    crossPressed && shut.length === 1);
  check('and nothing that would join the promotion is ever pressed', !tookPart);

  /* The reference's own text route (`content/meesho.js:301`), and the reason it
   * is kept inside an overlay: a bare "x" on a portal page could be anything. */
  const withWords = aPage();
  const wordDoor = doorOn();
  const sheet = thing('div', '', { attrs: { role: 'dialog' }, box: BIG });
  const later = thing('span', 'Maybe later', { box: BIG });
  sheet.append(later);
  const looseX = thing('span', 'x', { box: BIG });
  withWords.body.append(sheet, looseX);
  let saidLater = false;
  let looseXPressed = false;
  later.addEventListener('click', () => { saidLater = true; sheet.remove(); });
  looseX.addEventListener('click', () => { looseXPressed = true; });
  const byWords = wordDoor.close_pop_ups();
  check('a way out named in words inside an overlay is pressed',
    saidLater && byWords.length === 1);
  check('and the same word loose on the page is left alone', !looseXPressed);

  /* **AMAZON'S SURVEY, SEEN ON HIS SAFE-T AND PRODUCT REPORTS PAGES, 27 Oct 2026**, opened about 30 s after the page drew: a `div[role=dialog]` of class `awsui_root`, its Close
   * button `button[aria-label="Close"]` of class `awsui_dismiss-control`, and beside it "Remind me in an hour" and "Submit". Only the Close X is pressed, never Submit. */
  const withASurvey = aPage();
  const surveyDoor = doorOn();
  const survey = thing('div', '', { attrs: { role: 'dialog' }, className: 'awsui_root_1abc', box: BIG });
  const surveyX = thing('button', '', { attrs: { 'aria-label': 'Close' }, className: 'awsui_dismiss-control_1abc', box: BIG });
  const remind = thing('button', 'Remind me in an hour', { box: BIG });
  const submitSurvey = thing('button', 'Submit', { box: BIG });
  survey.append(surveyX, remind, submitSurvey);
  withASurvey.body.append(survey);
  const surveyPressed = [];
  surveyX.addEventListener('click', () => { surveyPressed.push('close'); survey.remove(); });
  remind.addEventListener('click', () => surveyPressed.push('remind'));
  submitSurvey.addEventListener('click', () => surveyPressed.push('submit'));
  const surveyClosed = surveyDoor.close_pop_ups();
  check('AMAZON\'S SURVEY IS SHUT BY ITS CLOSE X', surveyPressed.includes('close') && surveyClosed.length === 1);
  check('and neither "Remind me in an hour" nor Submit is ever pressed', surveyPressed.length === 1);
}

{
  /* **THE PASSWORD BOX IS CLICKED FIRST, THEN LOG IN -- HIS RULING, 2026-09-16.**
   * *"Try to click on the password box; if a password is saved it will pop up,
   * and then click the login button. If able to login continue with the job,
   * else send notification and wait for resume."* Chrome offers a saved password
   * on the box it belongs to, so clicking the email box first fills the address,
   * leaves the password empty, and presses Log in on a form that cannot pass. */
  const loginPage = aPage();
  const door = doorOn();
  const form = thing('form', '', { box: BIG });
  const email = thing('input', '', { type: 'text', box: BIG });
  const password = thing('input', '', { type: 'password', box: BIG });
  const logIn = thing('button', 'Log in', { box: BIG });
  form.append(email, password, logIn);
  loginPage.body.append(form);
  const order = [];
  email.addEventListener('click', () => order.push('email box'));
  password.addEventListener('click', () => order.push('password box'));
  logIn.addEventListener('click', () => {
    order.push('Log in');
    /* What a saved password getting through looks like: the wall is gone. */
    password.remove();
  });
  check('the page counts as asking to be signed in to', door.needs_signing_in() === true);
  const signedIn = await door.try_signing_in();
  check('THE PASSWORD BOX IS PRESSED FIRST, AND THE EMAIL BOX IS NOT',
    order[0] === 'password box' && !order.includes('email box'));
  check('and the Log in button is pressed after it', order[1] === 'Log in');
  check('and a sign-in that got through is answered as signed in, so the job carries on',
    signedIn === true && door.needs_signing_in() === false);

  /* Still walled: it answers no, and the walk pauses and asks the seller. */
  const stillOut = aPage();
  const shutDoor = doorOn();
  const shutForm = thing('form', '', { box: BIG });
  shutForm.append(thing('input', '', { type: 'password', box: BIG }),
    thing('button', 'Log in', { box: BIG }));
  stillOut.body.append(shutForm);
  check('a sign-in that did not get through is answered as still signed out',
    (await shutDoor.try_signing_in()) === false);
}

/* --------------------------------------------- N018: a component's OPEN shadow root is part of the page
 * **AMAZON'S PRODUCT REPORTS PAGE DRAWS ITS REPORT-TYPE LIST INSIDE A `kat-dropdown`'S OPEN SHADOW ROOT** (seen 26 Oct 2026: the options -- All Listings Report, Referral Fee Preview Report --
 * are in `shadowRoot`, none in the light tree). A search that only walks `children` cannot see one of them, so no recipe could ever choose a report type there. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const dropdown = thing('kat-dropdown', '', { box: BIG });
  const option = thing('div', 'All Listings Report', { box: BIG });
  option.style.cursor = 'pointer';
  option.click = () => pressed.push('the option in the shadow root');
  /* **A REAL SHADOW ROOT IS A FRAGMENT WITH CHILDREN AND NO BOX**, so it is a plain object here, not a node a size could be asked of. */
  dropdown.shadowRoot = { children: [option] };
  page.body.append(dropdown);
  check('a word that sits only inside a component\'s open shadow root is found',
    (await door.find(BY_PRESSABLE_TEXT, 'All Listings Report')) === 1);
  door.click(BY_PRESSABLE_TEXT, 'All Listings Report');
  check('and it is that option that is pressed',
    pressed.length === 1 && pressed[0] === 'the option in the shadow root');
  check('while a word that is nowhere on the page is still nowhere', (await door.find(BY_PRESSABLE_TEXT, 'Cancelled Listings Report', true, 0)) === 0);
}

/* **AND A ROW IS FOUND THROUGH A SHADOW ROOT TOO (the Opus review of N018's range, finding 4).** Amazon's `Download` controls are `kat-button`s; if the word is drawn inside the button's shadow root, the
 * climb from it to its row has to step from the root to the HOST (a real root has no parent of its own), or every take narrowed to a day finds nothing. */
{
  const page = aPage();
  const door = doorOn();
  const row = thing('div', '', { box: BIG });
  row.append(thing('b', 'All Listings Report 25 October 2026 at 10:31 pm', { box: BIG }));
  const host = thing('kat-button', '', { box: BIG });
  const label = thing('span', 'Download', { box: BIG });
  label.style.cursor = 'pointer';
  const root = { children: [label], host, parentNode: null, nodeType: 11 };
  label.parentNode = root;
  host.shadowRoot = root;
  row.append(host);
  page.body.append(row);
  check('a word inside a component\'s shadow root is narrowed to its row through the host',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['25 October 2026'], 'All Listings Report')) === 1);
  check('and a row that does not name the day still has none of them',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['26 October 2026'], 'All Listings Report')) === 0);
}

/* **AND THE "THIS ALREADY HOLDS ANOTHER MATCH, SO IT IS NOT A ROW" GUARD SEES THROUGH SHADOW ROOTS TOO (the Opus review, finding 3).** `Node.contains` never crosses into a shadow root, so with every Download inside a
 * `kat-button` the climb never stopped at the row and reached the whole list, whose words name every day: yesterday's Download then counted as today's. */
{
  const page = aPage();
  const door = doorOn();
  const list = thing('div', '', { box: BIG });
  const aRow = (heading) => {
    const row = thing('div', '', { box: BIG });
    row.append(thing('b', heading, { box: BIG }));
    const host = thing('kat-button', '', { box: BIG });
    const label = thing('span', 'Download', { box: BIG });
    label.style.cursor = 'pointer';
    const root = { children: [label], host, parentNode: null, nodeType: 11 };
    label.parentNode = root;
    host.shadowRoot = root;
    row.append(host);
    return row;
  };
  list.append(aRow('All Listings Report 24 October 2026 at 10:31 pm'), aRow('All Listings Report 25 October 2026 at 10:31 pm'));
  page.body.append(list);
  check('TWO ROWS WITH THEIR DOWNLOAD IN A SHADOW ROOT: narrowed to the day, only that row\'s control matches, not both because the list names both days',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['25 October 2026'], 'All Listings Report')) === 1);
  check('and each row\'s words are its own, from the same climb', JSON.stringify(door.row_texts(BY_PRESSABLE_TEXT, 'Download', true, 'All Listings Report').map((one) => one.includes('24 October') !== one.includes('25 October'))) === '[true,true]');

/* **A LINK HAS A `host` TOO (the Opus review of the AJ2 join, finding 1, HIGH):** in a real browser `<a href>` carries `.host`, the page's address as TEXT, so a climb that took any parent with a `host` for a shadow root's host stepped
 * onto a string and every control inside a link matched twice or not at all, on every portal. Only a real shadow root (a document fragment) steps to its host. */
{
  const page = aPage();
  const door = doorOn();
  const row = thing('div', '', { box: BIG });
  row.append(thing('b', 'All Listings Report 25 October 2026 at 10:31 pm', { box: BIG }));
  const link = thing('a', '', { box: BIG, host: 'sellercentral.amazon.in' });
  const word = thing('span', 'Download', { box: BIG });
  word.style.cursor = 'pointer';
  link.append(word);
  row.append(link);
  page.body.append(row);
  check('A CONTROL INSIDE A LINK THAT CARRIES A TEXT `host` IS ONE MATCH, and narrowed to its day it is still found',
    (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, [], '') === 1 && (await door.find(BY_PRESSABLE_TEXT, 'Download', true, 0, ['25 October 2026'], 'All Listings Report')) === 1));
}
}

/* --------------------------------------------- N018: a PERCENTAGE read off a card (Amazon's Account Health, 26 Oct 2026)
 * **ADDED BESIDE THE PLAIN-NUMBER READ, NEVER IN PLACE OF IT.** A card there reads `Late Dispatch Rate`, `1.4%`, `2 of 111 orders`, `30 days`; the plain read takes whole numbers only and would take
 * the `2`. A step says it wants a percentage; one that does not says nothing and reads exactly as it always did -- the Meesho views checks above are that proof. */
{
  const page = aPage();
  const door = doorOn();
  const card = thing('div');
  card.append(thing('a', 'Late Dispatch Rate'), thing('span', '1.4%'), thing('span', '2 of 111 orders'), thing('span', '30 days'));
  page.body.append(card);
  check('a percentage is read as the number it is, with its decimals',
    (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'percent')) === 1.4);
  const whole = thing('div');
  whole.append(thing('a', 'Valid Tracking Rate'), thing('span', '100%'), thing('span', '64 of 64 shipments'));
  page.body.append(whole);
  check('and a whole percentage is read too', (await door.read_number(BY_TEXT, 'Valid Tracking Rate', true, 0, [], '', 'percent')) === 100);
  let plainSaid = '';
  try { await door.read_number(BY_TEXT, 'Valid Tracking Rate'); } catch (wrong) { plainSaid = String(wrong.message); }
  check('the same card read the PLAIN way is still refused as before: no whole number beside it, and it is not handed the percentage or the 64',
    plainSaid.includes('no plain number'));
  const plainCard = thing('div');
  plainCard.append(thing('a', 'Account Health Rating'), thing('span', '187'), thing('span', '0 - 1000'));
  page.body.append(plainCard);
  check('while a whole number beside its label is read the plain way exactly as before', (await door.read_number(BY_TEXT, 'Account Health Rating')) === 187);
  const bare = aPage();
  const bareCard = thing('div');
  bareCard.append(thing('a', 'Order Defect Rate'), thing('span', '0 of 128 orders'));
  bare.body.append(bareCard);
  let said = '';
  try { await door.read_number(BY_TEXT, 'Order Defect Rate', true, 0, [], '', 'percent'); } catch (wrong) { said = String(wrong.message); }
  check('a card with a label and no percentage beside it is refused in words, never filled with another number', said.includes('no plain number') || said.includes('no percentage'));
}

/* **AMAZON'S ACCOUNT HEALTH DRAWS A METRIC'S FIGURE FOUR LEVELS ABOVE ITS NAME (read from his Chrome, 27 Oct 2026):** the name is an `a`, and the row `div` four parents up holds `Target`, `0%`, `0 of 136 orders`, `60 days`. The percentage read climbed only two levels and
 * found nothing. A percentage is looked for as high as the row, the first `%` leaf is the figure, and the row of the next metric is never reached. */
{
  const page = aPage();
  const door = doorOn();
  const metric = (name, figure) => {
    const row = thing('div');
    const first = thing('div');
    const second = thing('div');
    const third = thing('div');
    third.append(thing('a', name));
    second.append(third);
    first.append(second);
    row.append(first, thing('b', 'Target'), thing('span', figure), thing('span', '0 of 136 orders'), thing('span', '60 days'));
    return row;
  };
  page.body.append(metric('Order Defect Rate', '0%'), metric('Late Dispatch Rate', '1.69%'));
  check('a percentage four levels above its label is read from the label\'s own row',
    (await door.read_number(BY_TEXT, 'Order Defect Rate', true, 0, [], '', 'percent')) === 0
    && (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'percent')) === 1.69);
}

/* **AMAZON'S STATEMENT DOWNLOAD IS A `kat-button` WHOSE WORDS ARE ONLY IN ITS `label` (read from his Chrome, 27 Oct 2026):** the light text is empty, so a lookup by words found it nowhere though the page text showed it. A component with no words of its own is read by its label. */
{
  const page = aPage();
  const door = doorOn();
  const row = thing('div', '', { box: BIG });
  row.append(thing('span', '20/10/2026 – 27/10/2026', { box: BIG }));
  const download = thing('kat-button', '', { box: BIG, attrs: { label: 'Download Flat File V2' } });
  download.style.cursor = 'pointer';
  row.append(download);
  page.body.append(row);
  check('a kat-button with empty light text is found by the words of its label',
    (await door.find(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, 0, [], '')) === 1);
}

/* **THE LABEL IS READ ONLY FOR A COMPONENT WITH NO WORDS OF ITS OWN, AND ONLY FOR A `kat-*` ONE:** a `kat-button` that has its own words is found by those, not by a label it also carries, and a plain element with a label and no words is not found by the label. */
{
  const page = aPage();
  const door = doorOn();
  const withWords = thing('kat-button', 'Other thing', { box: BIG, attrs: { label: 'Download Flat File V2' } });
  withWords.style.cursor = 'pointer';
  const plain = thing('div', '', { box: BIG, attrs: { label: 'Download Plain Label' } });
  plain.style.cursor = 'pointer';
  page.body.append(withWords, plain);
  check('a kat-button with words of its own is found by them', (await door.find(BY_PRESSABLE_TEXT, 'Other thing', true, 0, [], '')) === 1);
  check('and not by the label it also carries', (await door.find(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, 0, [], '')) === 0);
  check('and a plain element with a label and no words is not found by the label', (await door.find(BY_PRESSABLE_TEXT, 'Download Plain Label', true, 0, [], '')) === 0);
}

/* **THE STATEMENT'S OWN DOWNLOAD IS TAKEN BY ITS PERIOD (his sixth live Amazon run, 28 Oct 2026: "not on the page at all" though the row shows Download Flat File V2):** the `kat-button`'s words sit in its shadow root, a span in a slot in a button, so the row is more than six levels above them. Reading the rows found every statement (twelve levels), but taking one narrowed to its period climbed only six and found none. A period written as a statement's is narrowed within the same twelve levels, still stopping at the first level that holds another statement's control. */
{
  const page = aPage();
  const door = doorOn();
  const table = thing('div', '', { box: BIG });
  const aStatement = (period) => {
    const row = thing('div', '', { box: BIG });
    const cell = thing('div', '', { box: BIG });
    row.append(thing('span', period, { box: BIG }), cell);
    const host = thing('kat-button', '', { box: BIG, attrs: { label: 'Download Flat File V2' } });
    const word = thing('span', 'Download Flat File V2', { box: BIG });
    word.style.cursor = 'pointer';
    const slot = thing('div', '', { box: BIG });
    const wrapper = thing('div', '', { box: BIG });
    const button = thing('div', '', { box: BIG });
    slot.append(word);
    wrapper.append(slot);
    button.append(wrapper);
    const root = { children: [button], host, parentNode: null, nodeType: 11 };
    button.parentNode = root;
    host.shadowRoot = root;
    const inCell = thing('div', '', { box: BIG });
    inCell.append(host);
    cell.append(inCell);
    return row;
  };
  table.append(aStatement('13/10/2026 – 20/10/2026'), aStatement('20/10/2026 – 27/10/2026'));
  page.body.append(table);
  check('a statement\'s Download deep in a shadow root is found by its own period, alone',
    (await door.find(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, 0, ['20/10/2026 – 27/10/2026'], '')) === 1);
}

/* --------------------------------------------- N018: Amazon's own STATUS WORD beside a rate (Control's word 26 Oct 2026: "At Risk", "Healthy", exactly as the page prints it)
 * **A BLANK IS NOTHING, NEVER A FAILURE:** the word list is from what Amazon is known to print, the page was not seen with every word on it, so a card with no word we know leaves the cell empty and the figures still land. */
{
  const page = aPage();
  const door = doorOn();
  const risk = thing('div');
  risk.append(thing('a', 'Late Dispatch Rate'), thing('span', '1.4%'), thing('span', 'At Risk'), thing('span', 'Target: below 4%'));
  const fine = thing('div');
  fine.append(thing('a', 'Valid Tracking Rate'), thing('span', '100%'), thing('span', 'Healthy'));
  const unknown = thing('div');
  unknown.append(thing('a', 'Order Defect Rate'), thing('span', '0%'), thing('span', 'something Amazon has not shown us'));
  page.body.append(risk, fine, unknown);
  check('the status word beside a rate is read exactly as the page prints it', (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'status')) === 'At Risk');
  check('and a healthy one too', (await door.read_number(BY_TEXT, 'Valid Tracking Rate', true, 0, [], '', 'status')) === 'Healthy');
  check('a card with no word this knows gives an empty answer, not a failure and not another card\'s word',
    (await door.read_number(BY_TEXT, 'Order Defect Rate', true, 0, [], '', 'status')) === '');
  let said = '';
  try { await door.read_number(BY_TEXT, 'Not On This Page', true, 0, [], '', 'status'); } catch (wrong) { said = String(wrong.message); }
  check('a label that is not on the page is still refused in words', said.includes('Nothing on the page matches'));
}

/* --------------------------------------------- N018: the words of every row that holds a control
 * **ASKED ONLY BY THE WALK.** Amazon's All Statements page lists a statement per row, each closed one with its own `Download Flat File V2`; the walk has to know WHICH statement each control belongs to
 * before it presses any of them, so it asks the page for the words of the row each one sits in. The row is the largest ancestor (within six levels) that holds that control and no other. */
{
  const page = aPage();
  const door = doorOn();
  const aRow = (words, withButton) => {
    const row = thing('div', '', { box: BIG });
    row.append(thing('span', words, { box: BIG }));
    if (withButton) {
      const button = thing('button', 'Download Flat File V2', { box: BIG });
      button.style.cursor = 'pointer';
      row.append(button);
    } else {
      row.append(thing('span', 'Available after settlement close', { box: BIG }));
    }
    return row;
  };
  const table = thing('div', '', { box: BIG });
  table.append(aRow('20/10/2026 – Present', false), aRow('13/10/2026 – 20/10/2026 View summary', true), aRow('6/10/2026 – 13/10/2026 View summary', true));
  page.body.append(thing('h1', 'All Statements', { box: BIG }), table);
  const rows = await door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, '');
  check('the words of the row each control sits in are handed back, one per control, in page order, never the whole table',
    Array.isArray(rows) && rows.length === 2 && rows[0].includes('13/10/2026 – 20/10/2026') && rows[1].includes('6/10/2026 – 13/10/2026')
    && !rows[0].includes('6/10/2026') && !rows[1].includes('13/10/2026 – 20/10/2026'));
  check('and a row that has no such control is not in the answer', !rows.some((one) => one.includes('Present')));
  check('and a page with none answers an empty list, not a refusal', (await door.row_texts(BY_PRESSABLE_TEXT, 'Nothing like this', true, '')).length === 0);
  check('the call is one only the walk asks', ASKED_ONLY_BY_THE_WALK.includes('row_texts') && !THE_CALLS.includes('row_texts'));
}

/* --------------------------------------------- R1200: ONLY A ROW THAT WAS NOT ON THE LIST BEFORE (Control's answer of 23 Dec 2026)
 * The finished rows are read before the request is pressed; a row that is among them, even one with the same words, is never taken; the new one is counted and pressed only when it is exactly one. */
{
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const aRow = (words) => {
    const row = thing('div', '', { box: BIG });
    row.append(thing('span', words, { box: BIG }));
    const button = thing('button', 'Download', { box: BIG });
    button.style.cursor = 'pointer';
    button.click = () => pressed.push(words);
    row.append(button);
    return row;
  };
  const table = thing('div', '', { box: BIG });
  table.append(aRow('Last Updated Date 01/01 - 01/30 Ready'));
  page.body.append(thing('h1', 'Order reports', { box: BIG }), table);
  const before = await door.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date');
  check('the finished row already listed is read before the request', before.length === 1);
  check("and with nothing new on the list no row is counted, and pressing one is refused: last night's file is never taken",
    (await door.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 0, 'Last Updated Date', before)) === 0
    && (() => { try { door.click_the_new_row(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date', before); return false; } catch (wrong) { return pressed.length === 0 && String(wrong.message).includes('0 new rows'); } })());
  table.append(aRow('Last Updated Date 01/01 - 01/30 Ready (this run)'));
  check('a row that appeared after the request is counted as the one new row', (await door.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 0, 'Last Updated Date', before)) === 1);
  door.click_the_new_row(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date', before);
  check('and only that row is pressed, never the older one', pressed.length === 1 && pressed[0].includes('this run'));
  table.append(aRow('Last Updated Date 01/01 - 01/30 Ready (another)'));
  check('two new rows at once are counted as two and pressing is refused with nothing pressed',
    (await door.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 0, 'Last Updated Date', before)) === 2
    && (() => { try { door.click_the_new_row(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date', before); return false; } catch (wrong) { return pressed.length === 1 && String(wrong.message).includes('2 new rows'); } })());
  table.append(aRow('Last Updated Date 01/01 - 01/30 Ready'));
  check('a second row with the very same words as the one held before is a new row: each held row cancels out only one row now',
    (await door.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 0, 'Last Updated Date', before)) === 3);
  check('the two calls are ones only the walk asks', ['rows_listed', 'new_rows', 'click_the_new_row'].every((one) => ASKED_ONLY_BY_THE_WALK.includes(one) && !THE_CALLS.includes(one)));
}

/* **R1200-1: THE FINISHED-ROW READER STOPS AT A GRID ROW AND READS ITS OTHER HALF.** A grid row that does not say `Last Updated Date` is no finished row, even when the page around the grid has that choice in it; and a row drawn in two halves sharing `aria-rowindex` counts when the other half says it. */
{
  const page = aPage();
  const door = doorOn();
  const gridRow = (index, words) => {
    const row = thing('div', '', { box: BIG, attrs: { role: 'row', 'aria-rowindex': String(index) } });
    const button = thing('button', 'Download', { box: BIG });
    button.style.cursor = 'pointer';
    row.append(thing('span', words, { box: BIG }), button);
    return row;
  };
  const grid = thing('div', '', { box: BIG });
  grid.append(gridRow(1, 'Order report 01/01 - 01/30'));
  page.body.append(thing('div', '', { box: BIG }), grid);
  page.body.append(thing('label', 'Last Updated Date', { box: BIG }));
  const choice = page.body.children[page.body.children.length - 1];
  grid.append(choice);
  check("a grid row that does not say Last Updated Date is not a finished row, even with that choice elsewhere around the grid",
    (await door.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date')).length === 0);
  const halves = aPage();
  const door2 = doorOn();
  const leftHalf = thing('div', '', { box: BIG, attrs: { role: 'row', 'aria-rowindex': '2' } });
  const button = thing('button', 'Download', { box: BIG });
  button.style.cursor = 'pointer';
  leftHalf.append(thing('span', 'Order report', { box: BIG }), button);
  const centreHalf = thing('div', '', { box: BIG, attrs: { role: 'row', 'aria-rowindex': '2' } });
  centreHalf.append(thing('span', 'Last Updated Date 12/23', { box: BIG }));
  halves.body.append(leftHalf, centreHalf);
  const rows = await door2.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date');
  check('and a row drawn in two halves counts when its other half says it, read as one row',
    rows.length === 1 && rows[0].includes('Order report') && rows[0].includes('Last Updated Date 12/23'));
}

/* **A ROW WHOSE PERIOD IS DRAWN INSIDE A COMPONENT (his first live Amazon run, 27 Oct 2026).** The walk found each closed statement's Download and then read an EMPTY row ("no period this walk can read"), because the row's words were its
 * `textContent`, and words drawn inside an open shadow root are not in it. A row is read as a person reads it, shadow roots included. */
{
  const page = aPage();
  const door = doorOn();
  const aRow = (period) => {
    const row = thing('div', '', { box: BIG });
    const cell = thing('kat-label', '', { box: BIG });
    cell.shadowRoot = { children: [thing('span', period, { box: BIG })] };
    const button = thing('button', 'Download Flat File V2', { box: BIG });
    button.style.cursor = 'pointer';
    row.append(cell, button);
    return row;
  };
  const table = thing('div', '', { box: BIG });
  table.append(aRow('13/10/2026 – 20/10/2026'), aRow('6/10/2026 – 13/10/2026'));
  page.body.append(table);
  const rows = await door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, '');
  check('a period drawn inside a component is in the words of its row, one row each',
    rows.length === 2 && rows[0].includes('13/10/2026 – 20/10/2026') && rows[1].includes('6/10/2026 – 13/10/2026') && !rows[0].includes('6/10/2026'));
}

/* --------------------------------------------- proving survivors closed: the figure readers look at LEAVES only, only PAINTED ones, and the status word never borrows a neighbour's
 * **EACH CHECK BELOW IS WRITTEN AGAINST A DELIBERATE CHANGE NO EARLIER CHECK NOTICED** (the proving run on the AJ2 join): a reader that took a wrapper for a leaf, took a hidden leaf, stopped counting percentages, or
 * threw where it should have answered nothing. */
{
  /* A FIGURE SPLIT ACROSS TWO LEAVES IS NOT ONE FIGURE: only a LEAF is read, never a wrapper whose words happen to add up to one. */
  const page = aPage();
  const door = doorOn();
  const split = thing('div');
  const wrapper = thing('span');
  wrapper.append(thing('b', '1'), thing('b', '.4%'));
  split.append(thing('a', 'Late Dispatch Rate'), wrapper);
  page.body.append(split);
  let said = '';
  try { await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'percent'); } catch (wrong) { said = String(wrong.message); }
  check('a percentage written across two leaves is not read off the wrapper around them', said.includes('no percentage'));
  const splitStatus = aPage();
  const card = thing('div');
  const risk = thing('span');
  risk.append(thing('b', 'At '), thing('b', 'Risk'));
  card.append(thing('a', 'Late Dispatch Rate'), risk);
  splitStatus.body.append(card);
  check('and a status word written across two leaves is not read off the wrapper either: nothing is the answer',
    (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'status')) === '');
}

{
  /* A LEAF DRAWN WITH NO SIZE IS NOT ON THE PAGE, whatever it says. */
  const page = aPage();
  const door = doorOn();
  const card = thing('div');
  card.append(thing('a', 'Late Dispatch Rate'), thing('span', '9%', { box: NOT_PAINTED }), thing('span', '1.4%'));
  page.body.append(card);
  check('a percentage kept in the page with no size is not the one read', (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'percent')) === 1.4);
  const other = aPage();
  const statuses = thing('div');
  statuses.append(thing('a', 'Late Dispatch Rate'), thing('span', '1.4%'), thing('span', 'At Risk', { box: NOT_PAINTED }), thing('span', 'Healthy'));
  other.body.append(statuses);
  check('and a status word kept in the page with no size is not counted, so the painted one is the answer',
    (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'status')) === 'Healthy');
}

{
  /* ONE CARD'S WORD, NEVER ANOTHER'S: reaching above the card, where there are two percentages or two words, is nothing. */
  const page = aPage();
  const door = doorOn();
  const both = thing('div');
  const mine = thing('div');
  mine.append(thing('a', 'Late Dispatch Rate'), thing('span', '1.4%'));
  const theirs = thing('div');
  theirs.append(thing('a', 'Valid Tracking Rate'), thing('span', '100%'), thing('span', 'Healthy'));
  both.append(mine, theirs);
  page.body.append(both);
  check('a card with no word of its own is not given the neighbouring card\'s (two percentages above it, one word)',
    (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'status')) === '');
  const crowded = aPage();
  const one = thing('div');
  one.append(thing('a', 'Late Dispatch Rate'), thing('span', '1.4%'), thing('span', 'At Risk'), thing('span', 'Healthy'));
  crowded.body.append(one);
  check('and two words under one percentage are nothing too: which of them is meant cannot be known',
    (await door.read_number(BY_TEXT, 'Late Dispatch Rate', true, 0, [], '', 'status')) === '');
}

{
  /* A CARD ALONE ON THE PAGE, WITH NO WORD WE KNOW, ANSWERS NOTHING AT EVERY LEVEL OF THE CLIMB AND STILL DOES NOT FAIL. */
  const page = aPage();
  const door = doorOn();
  const lone = thing('div');
  lone.append(thing('a', 'Order Defect Rate'), thing('span', '0%'), thing('span', 'something Amazon has not shown us'));
  page.body.append(lone);
  let thrown = '';
  let got = null;
  try { got = await door.read_number(BY_TEXT, 'Order Defect Rate', true, 0, [], '', 'status'); } catch (wrong) { thrown = String(wrong.message); }
  check('the only card on the page with no known status word gives an empty answer, never a refusal', got === '' && thrown === '');
}

{
  /* THE ROW CLIMB ENDS AT THE TOP OF THE PAGE: a control with nothing above it but the body is read, not climbed past. */
  const page = aPage();
  const door = doorOn();
  const button = thing('button', 'Download Flat File V2', { box: BIG });
  button.style.cursor = 'pointer';
  page.body.append(button);
  let thrown = '';
  let rows = null;
  try { rows = door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2', true, ''); } catch (wrong) { thrown = String(wrong.message); }
  check('a control with nothing above it but the page itself still has its row read', thrown === '' && Array.isArray(rows) && rows.length === 1);
}

{
  /* THE WORDS ARE MATCHED WHOLE UNLESS THE CALLER SAYS OTHERWISE, and a way nobody knows is refused, as everywhere else in this door. */
  const page = aPage();
  const door = doorOn();
  const aRow = (name) => {
    const row = thing('div', '', { box: BIG });
    const button = thing('button', name, { box: BIG });
    button.style.cursor = 'pointer';
    row.append(thing('span', name, { box: BIG, className: '' }), button);
    return row;
  };
  const table = thing('div', '', { box: BIG });
  table.append(aRow('Download Flat File V2'), aRow('Download Flat File V2 archive'));
  page.body.append(table);
  check('a row asked for with no say on exactness is asked for whole: the control that only STARTS with the words is not a second match',
    door.row_texts(BY_PRESSABLE_TEXT, 'Download Flat File V2').length === 1);
  check('and a way of finding this door does not know is refused in words, never answered with an empty list',
    said(() => door.row_texts('xpath', '//button')).includes('not a way of finding something'));
}

{
  /* A CALENDAR WHOSE HEADINGS SIT TOGETHER, APART FROM THEIR DAYS: climbing from a heading, the first level that takes in the OTHER month's heading is given up, never searched. */
  const page = aPage();
  const door = doorOn();
  const august = aMonthPanel(2026, 8, { days: 31 });
  const september = aMonthPanel(2026, 9, { days: 30 });
  const headings = thing('div');
  headings.append(thing('div', 'August 2026'), thing('div', 'September 2026'));
  const grids = thing('div');
  grids.append(august.children[1], september.children[1]);
  const pressedInAugust = watchTheDays(grids.children[0], 2026, 8);
  const pressedInSeptember = watchTheDays(grids.children[1], 2026, 9);
  const holder = thing('div');
  holder.append(headings, grids);
  page.body.append(holder);
  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-25'));
  check('headings in a row of their own, days in grids below: a day that could be either month\'s is not pressed in either, and the pick is refused in words',
    refused.includes('is not on the calendar') && pressedInAugust.length === 0 && pressedInSeptember.length === 0);
}

{
  /* **THE 1ST OF A MONTH (AJ10, 1 Nov 2026): the calendar opens on the NEW month and the last day of the month before must still be reached.** Month-ends, a year end, a leap February. */
  const cases = [
    ['2026-11-01 -> 31 Oct', 2026, 11, '2026-10-31', 10, 31],
    ['2027-01-01 -> 31 Dec (year turns back too)', 2027, 1, '2026-12-31', 12, 31],
    ['2026-03-01 -> 28 Feb (short month, not 31)', 2026, 3, '2026-02-28', 2, 28],
    ['2028-03-01 -> 29 Feb (leap year)', 2028, 3, '2028-02-29', 2, 29],
  ];
  for (const [name, y, m, iso, wantM, wantD] of cases) {
    const page = aPage();
    const door = doorOn();
    let showing = monthKeyOf(y, m);
    const holder = thing('div');
    let pressed = [];
    const draw = () => {
      holder.textContent = '';
      const yy = Math.floor(showing / 12);
      const mm = (showing % 12) + 1;
      const panel = aMonthPanel(yy, mm, { label: meeshoOrdersLabel, days: new Date(yy, mm, 0).getDate() });
      for (const cell of panel.children[1].children) {
        cell.addEventListener('click', () => pressed.push(`${yy}-${String(mm).padStart(2, '0')}-${String(cell.textContent).padStart(2, '0')}`));
      }
      holder.append(panel);
    };
    const back = thing('button', '', { attrs: { 'aria-label': 'Previous month' } });
    back.addEventListener('click', () => { showing -= 1; draw(); });
    draw();
    page.body.append(back, holder);
    const said = await saidAfterWaiting(() => door.pick_range(iso, iso));
    check(`${name}: the picker turns back and the day is pressed`,
      said === '' && pressed.includes(iso) && showing === monthKeyOf(Number(iso.slice(0, 4)), wantM));
  }
}

{
  /* A "<" of the page's own comes first and changes nothing: it is dropped after one press, and the real arrow is used. */
  const page = aPage();
  const door = doorOn();
  let showing = monthKeyOf(2026, 11);
  let decoyPresses = 0;
  const holder = thing('div');
  const draw = () => {
    holder.textContent = '';
    holder.append(aMonthPanel(Math.floor(showing / 12), (showing % 12) + 1, { label: meeshoOrdersLabel, days: 31 }));
  };
  const decoy = thing('button', '<');
  decoy.addEventListener('click', () => { decoyPresses += 1; });
  const back = thing('button', '', { attrs: { 'aria-label': 'Previous' } });
  back.addEventListener('click', () => { showing -= 1; draw(); });
  draw();
  page.body.append(decoy, back, holder);
  const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
  check('an arrow that changes nothing is pressed once, then the next one is used', said === '' && decoyPresses === 1 && (showing % 12) + 1 === 10);
}

{
  /* A picker that will not turn is said in words, never given up on silently. */
  const page = aPage();
  const door = doorOn();
  const holder = thing('div');
  holder.append(aMonthPanel(2026, 11, { label: meeshoOrdersLabel, days: 30 }));
  const back = thing('button', '', { attrs: { 'aria-label': 'Previous month' } });
  page.body.append(back, holder);
  const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
  check('a picker that refuses to turn is refused in plain words naming the month',
    said.includes('could not be turned to October 2026'));
}

{
  /* **HIS REAL MEESHO ORDERS CALENDAR, OPEN ON NOVEMBER (read from his Chrome, 2 Nov 2026):** no heading text at all -- the month and the year are two dropdowns of every month name and the years 2021-2026 -- day cells are buttons labelled "Sun Nov 01 2026" (the days after today switched off), the back arrow is an icon button labelled "Previous month" with no text, and "Next month" is switched off. */
  const page = aPage();
  const door = doorOn();
  let showing = monthKeyOf(2026, 11);
  const holder = thing('div');
  const pressed = [];
  const draw = () => {
    holder.textContent = '';
    const yy = Math.floor(showing / 12);
    const mm = (showing % 12) + 1;
    const days = new Date(yy, mm, 0).getDate();
    for (let d = 1; d <= days; d += 1) {
      const off = showing === monthKeyOf(2026, 11) && d > 2;
      const cell = thing('button', String(d), { attrs: { 'aria-label': meeshoOrdersLabel(yy, mm, d) }, disabled: off });
      cell.addEventListener('click', () => pressed.push(`${yy}-${String(mm).padStart(2, '0')}-${String(d).padStart(2, '0')}`));
      holder.append(cell);
    }
  };
  const selects = thing('div');
  const monthSelect = thing('select', '', { className: 'appearance-none border-none bg-transparent text-2xl' });
  for (const name of MONTHS_IN_FULL) monthSelect.append(thing('option', name));
  const yearSelect = thing('select', '', { className: 'appearance-none border-none bg-transparent text-2xl' });
  for (let y = 2021; y <= 2026; y += 1) yearSelect.append(thing('option', String(y)));
  selects.append(monthSelect, yearSelect);
  const back = thing('button', '', { attrs: { 'aria-label': 'Previous month' } });
  back.addEventListener('click', () => { showing -= 1; draw(); });
  const on = thing('button', '', { attrs: { 'aria-label': 'Next month' }, disabled: true });
  draw();
  let decoyPresses = 0;
  const decoy = thing('button', 'Go back', { className: 'back-link' });
  decoy.addEventListener('click', () => { decoyPresses += 1; });
  const modal = thing('div');
  modal.append(decoy, selects, back, on, holder);
  page.body.append(modal);
  const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
  check('and a page-wide "Go back" control sitting before the arrow is never pressed', decoyPresses === 0);
  check('his real Meesho orders calendar opened on November: 31 Oct is reached and pressed', said === '' && pressed.includes('2026-10-31'));
}

{
  /* **HIS FLIPKART ADS CALENDAR, OPEN ON NOVEMBER (read from his Chrome, 2 Nov 2026):** the header is a control holding a picture, "November" and "2026" in two small controls, and another control holding a picture -- no label, class or word says which way either arrow turns. Days are plain cells in a table beside the header. The arrow before the heading is back. */
  const cases = [['back is the first picture', false], ['a calendar whose first arrow turns the wrong way is refused in words', true]];
  for (const [name, swapped] of cases) {
    const page = aPage();
    const door = doorOn();
    let showing = monthKeyOf(2026, 11);
    const pressed = [];
    const container = thing('div');
    const header = thing('div');
    const first = thing('div', '', { className: 'Clickable' });
    first.append(thing('svg'));
    const last = thing('div', '', { className: 'Clickable' });
    last.append(thing('svg'));
    const badge = thing('div');
    const monthBadge = thing('div', '', { className: 'Clickable' });
    const yearBadge = thing('div', '', { className: 'Clickable' });
    const monthText = thing('div');
    const yearText = thing('div');
    monthBadge.append(monthText);
    yearBadge.append(yearText);
    badge.append(monthBadge, yearBadge);
    header.append(first, badge, last);
    const table = thing('table');
    const draw = () => {
      const yy = Math.floor(showing / 12);
      const mm = (showing % 12) + 1;
      monthText.textContent = MONTHS_IN_FULL[mm - 1];
      yearText.textContent = String(yy);
      table.textContent = '';
      for (let d = 1; d <= new Date(yy, mm, 0).getDate(); d += 1) {
        const cell = thing('td', String(d), { className: 'Day' });
        cell.addEventListener('click', () => pressed.push(`${yy}-${String(mm).padStart(2, '0')}-${String(d).padStart(2, '0')}`));
        table.append(cell);
      }
    };
    first.addEventListener('click', () => { showing += swapped ? 1 : -1; draw(); });
    last.addEventListener('click', () => { showing += swapped ? -1 : 1; draw(); });
    draw();
    container.append(header, table);
    page.body.append(container);
    const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
    check(`Flipkart ads calendar with unlabelled arrows: ${name}`,
      swapped ? (said.includes('the wrong way') && said.includes('could not be reached')) : (said === '' && pressed.includes('2026-10-31') && showing === monthKeyOf(2026, 10)));
  }
}

{
  /* **FLIPKART TRAFFIC, THE CALENDAR AFTER "CUSTOM" (read from his Chrome, 2 Nov 2026, checked by hand):** two grids with a heading each ("Nov 2026", "Dec 2026"), day cells carrying the whole day in data-date-value ("Mon Oct 26 2026"), every cell switched off while it shows Nov|Dec, and one press of the "Previous DAY" button gives Sep|Oct with September and October enabled -- each panel also drawing the neighbouring month's days switched off. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  let left = monthKeyOf(2026, 11);
  const root = thing('div');
  const grids = thing('div');
  const draw = () => {
    grids.textContent = '';
    for (const key of [left, left + 1]) {
      const yy = Math.floor(key / 12);
      const mm = (key % 12) + 1;
      const grid = thing('div');
      grid.append(thing('label', `${MONTHS_ABBREVIATED[mm - 1]} ${yy}`));
      const table = thing('table');
      const days = new Date(yy, mm, 0).getDate();
      const cellFor = (y, m, d, off) => {
        const cell = thing('td', String(d), { attrs: { 'data-date-value': meeshoOrdersLabel(y, m, d) }, disabled: off });
        cell.addEventListener('click', () => pressed.push(`${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`));
        return cell;
      };
      const everythingOff = left === monthKeyOf(2026, 11);
      for (let d = 1; d <= days; d += 1) table.append(cellFor(yy, mm, d, everythingOff));
      /* the next month's first days, greyed, drawn at the foot of this panel */
      const next = new Date(yy, mm, 1);
      for (let d = 1; d <= 3; d += 1) table.append(cellFor(next.getFullYear(), next.getMonth() + 1, d, true));
      grid.append(table);
      grids.append(grid);
    }
  };
  const previous = thing('div', '', { attrs: { role: 'button', 'aria-label': 'Previous DAY', 'data-value': 'nav-left' } });
  previous.addEventListener('click', () => { left -= 2; draw(); }); /* one press turns the pair of panels back two months, as on his page */
  draw();
  root.append(previous, grids);
  page.body.append(root);
  const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
  check('Flipkart traffic calendar: one press of Previous DAY and the enabled 31 Oct (not its switched-off copy in the next panel) is pressed',
    said === '' && pressed.filter((one) => one === '2026-10-31').length === 2 && left === monthKeyOf(2026, 9));
}

{
  /* The same calendar with the month left on Nov|Dec and no way back: 1 Nov is switched off, which is "not built yet", said in words and marked, never pressed. */
  const page = aPage();
  const door = doorOn();
  const pressed = [];
  const grids = thing('div');
  for (const mm of [11, 12]) {
    const grid = thing('div');
    grid.append(thing('label', `${MONTHS_ABBREVIATED[mm - 1]} 2026`));
    const table = thing('table');
    for (let d = 1; d <= 30; d += 1) {
      const cell = thing('td', String(d), { attrs: { 'data-date-value': meeshoOrdersLabel(2026, mm, d) }, disabled: true });
      cell.addEventListener('click', () => pressed.push(d));
      table.append(cell);
    }
    grid.append(table);
    grids.append(grid);
  }
  page.body.append(grids);
  let caught = null;
  try { await door.pick_range('2026-11-01', '2026-11-01'); } catch (wrong) { caught = wrong; }
  check('a day the portal has switched off on that calendar is refused as not built yet, and nothing is pressed',
    Boolean(caught) && caught.dayNotAvailable === true && pressed.length === 0);
}

{
  /* **THE UNLABELLED ARROWS BESIDE A MONTH HEADING (AJ10 proving): how far up the heading is looked from, what counts as an arrow, and what does not.** The heading sits `depth` wrappers deep; the arrow is `kind`. */
  const run = async (depth, makeArrow, wanted) => {
    const page = aPage();
    const door = doorOn();
    let showing = monthKeyOf(2026, 11);
    const container = thing('div');
    const header = thing('div');
    const back = makeArrow();
    const on = makeArrow();
    const monthText = thing('div');
    const yearText = thing('div');
    let inner = thing('div');
    inner.append(thing('div', '', { className: 'Clickable' }), thing('div', '', { className: 'Clickable' }));
    inner.children[0].append(monthText);
    inner.children[1].append(yearText);
    for (let level = 1; level < depth; level += 1) {
      const wrap = thing('div');
      wrap.append(inner);
      inner = wrap;
    }
    header.append(back, inner, on);
    const table = thing('table');
    const draw = () => {
      const yy = Math.floor(showing / 12);
      const mm = (showing % 12) + 1;
      monthText.textContent = MONTHS_IN_FULL[mm - 1];
      yearText.textContent = String(yy);
      table.textContent = '';
      for (let d = 1; d <= new Date(yy, mm, 0).getDate(); d += 1) table.append(thing('td', String(d), { className: 'Day' }));
    };
    back.addEventListener('click', () => { showing -= 1; draw(); });
    draw();
    container.append(header, table);
    page.body.append(container);
    const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
    return wanted ? (said === '' && showing === monthKeyOf(2026, 10)) : (said !== '' && showing === monthKeyOf(2026, 11));
  };
  const withASvg = () => { const arrow = thing('div'); arrow.append(thing('svg')); return arrow; };
  const emptyAndPointing = () => { const arrow = thing('div'); arrow.style.cursor = 'pointer'; return arrow; };
  check('an arrow two wrappers above the heading is found by climbing', await run(3, withASvg, true));
  check('and one four levels up is not looked for', await run(4, withASvg, false));
  check('an empty control with a pointer cursor is an arrow', await run(1, emptyAndPointing, true));
  check('an empty plain box is not', await run(1, () => thing('div'), false));
  check('a control with words on it is not a wordless arrow', await run(1, () => { const arrow = withASvg(); arrow.textContent = 'Back'; return arrow; }, false));
  check('and one that is not painted is not taken', await run(1, () => { const arrow = withASvg(); arrow.setRect(NOT_PAINTED); return arrow; }, false));
}

{
  /* **THE LINE THE TRAFFIC REPORT SAYS THE DAY IN (read from his Chrome, 2 Nov 2026): "Showing for duration: 31 Oct 2026".** Looked for with the day written into the words around it, so a different day never counts -- not even 1 Oct against 31 Oct. */
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('p', 'Showing for duration: 31 Oct 2026'));
  const seen = (day) => door.find(BY_TEXT, 'Showing for duration', false, 0, `Showing for duration: ${day}`, '');
  check('the line naming the day chosen is found when it says the day owed', (await seen('31 Oct 2026')) === 1);
  check('and not when it says another day', (await seen('30 Oct 2026')) === 0);
  check('and 1 Oct is not found inside 31 Oct', (await seen('1 Oct 2026')) === 0);
}

{
  /* **THE `All` CHIP UNDER `Others` (read from his Dell Chrome, 2 Nov 2026): the chip is a LABEL three levels below the group holding `Others`; another leaf `All` (a DIV) sits under an ancestor six levels up that holds both.** Looked for exactly, with `Others` as the row, only the LABEL may count. */
  const page = aPage();
  const door = doorOn();
  const pointing = (node) => { node.style.cursor = 'pointer'; return node; };
  const label = pointing(thing('label', 'All', { box: BIG }));
  const w1 = thing('div', '', { box: BIG }); w1.append(label);
  const w2 = thing('div', '', { box: BIG }); w2.append(w1);
  const group = thing('div', '', { box: BIG }); group.append(thing('span', 'Others', { box: BIG })); group.append(w2);
  let wrapped = pointing(thing('div', 'All', { box: BIG }));
  for (let up = 0; up < 5; up += 1) { const outer = thing('div', '', { box: BIG }); outer.append(wrapped); wrapped = outer; }
  const top = thing('div', '', { box: BIG }); top.append(wrapped); top.append(group);
  page.body.append(top);
  check('the All chip under Others is found as exactly one thing, the label, not the other All six levels up', (await door.find(BY_PRESSABLE_TEXT, 'All', true, 0, ['Others'], '')) === 1);
}

{
  /* **HOW A DAY CELL SAYS WHICH DAY IT IS (mutation prover, AJ10b): `data-date` carrying the plain day, and `data-date-value` carrying "Mon Oct 26 2026", must each be enough on their own.** No month heading and no day number is shown, so the cell is found only by what it says. */
  const run = async (attrs) => {
    const page = aPage();
    const door = doorOn();
    const pressed = [];
    for (const [d, extra] of [[30, { 'data-date': '2026-10-30', 'data-date-value': meeshoOrdersLabel(2026, 10, 30) }], [31, attrs]]) {
      const cell = thing('div', '', { attrs: extra });
      cell.addEventListener('click', () => pressed.push(d));
      page.body.append(cell);
    }
    const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
    return said === '' && pressed.length === 2 && pressed.every((one) => one === 31);
  };
  check('a day cell naming its day only in data-date (2026-10-31) is found and pressed', await run({ 'data-date': '2026-10-31' }));
  check('a day cell naming its day only in data-date-value (Sat Oct 31 2026) is found and pressed', await run({ 'data-date-value': meeshoOrdersLabel(2026, 10, 31) }));
  check('and a cell whose data-date is another day is not taken for it', !(await run({ 'data-date': '2026-10-29' })));
}

{
  /* **ONLY THE FIRST ARROW BESIDE A MONTH HEADING IS KEPT (mutation prover, AJ10b).** The arrow beside the heading does nothing; a second wordless control one level further up (the page's own "<") would turn the calendar back. Only the nearest one beside the heading is an arrow, so the calendar is not reached and that other control is never pressed. */
  const page = aPage();
  const door = doorOn();
  let showing = monthKeyOf(2026, 11);
  let decoyPresses = 0;
  const outer = thing('div');
  const decoy = thing('div', '', { className: 'Clickable' });
  decoy.append(thing('svg'));
  const header = thing('div');
  const first = thing('div', '', { className: 'Clickable' });
  first.append(thing('svg'));
  const last = thing('div', '', { className: 'Clickable' });
  last.append(thing('svg'));
  const badge = thing('div');
  const monthBadge = thing('div', '', { className: 'Clickable' });
  const yearBadge = thing('div', '', { className: 'Clickable' });
  const monthText = thing('div');
  const yearText = thing('div');
  monthBadge.append(monthText);
  yearBadge.append(yearText);
  badge.append(monthBadge, yearBadge);
  header.append(first, badge, last);
  const table = thing('table');
  const draw = () => {
    const yy = Math.floor(showing / 12);
    const mm = (showing % 12) + 1;
    monthText.textContent = MONTHS_IN_FULL[mm - 1];
    yearText.textContent = String(yy);
    table.textContent = '';
    for (let d = 1; d <= new Date(yy, mm, 0).getDate(); d += 1) table.append(thing('td', String(d), { className: 'Day' }));
  };
  decoy.addEventListener('click', () => { decoyPresses += 1; showing -= 1; draw(); });
  draw();
  outer.append(decoy, header);
  page.body.append(outer, table);
  const said = await saidAfterWaiting(() => door.pick_range('2026-10-31', '2026-10-31'));
  check('only the nearest arrow beside the month heading is used: a farther wordless control is not pressed and the month is not reached', said !== '' && decoyPresses === 0 && showing === monthKeyOf(2026, 11));
}

{
  /* **THE SAME DAY DRAWN TWICE, ONE SWITCHED OFF (mutation prover, AJ10b).** The enabled copy is the day, wherever it sits; with both switched off the day is "not built yet", never "ambiguous". */
  const run = async (offFlags) => {
    const page = aPage();
    const door = doorOn();
    const pressed = [];
    offFlags.forEach((off, index) => {
      const cell = thing('td', '', { attrs: { 'data-date-value': meeshoOrdersLabel(2026, 10, 31) }, disabled: off });
      cell.addEventListener('click', () => pressed.push(index));
      page.body.append(cell);
    });
    let caught = null;
    try { await door.pick_range('2026-10-31', '2026-10-31'); } catch (wrong) { caught = wrong; }
    return { caught, pressed };
  };
  for (const flags of [[true, false], [false, true]]) {
    const got = await run(flags);
    check(`the same day drawn twice, switched off ${flags[0] ? 'first' : 'second'}: only the enabled copy is pressed`, got.caught === null && got.pressed.length === 2 && got.pressed.every((one) => flags[one] === false));
  }
  const both = await run([true, true]);
  check('the same day drawn twice, both switched off: refused as not built yet and nothing pressed', Boolean(both.caught) && both.caught.dayNotAvailable === true && both.pressed.length === 0);
}

/* **A DROPDOWN THAT DRAWS TWO PLAIN TEXT DATE BOXES (AJ12, R168; written by DeepSeek, applied and checked here).** The page's "Exact dates" option draws a From and a To box that are plain text, labelled as dates, and a day is typed month/day/year. */
{
  const page = aPage();
  const door = doorOn();
  const heard = [];
  const select = thing('select', '', { box: BIG });
  select.append(thing('option', 'Last 7 days', { value: 'last7' }));
  select.append(thing('option', 'Exact dates', { value: 'exactDates' }));
  const selectHome = thing('div');
  selectHome.addEventListener('change', (e) => heard.push(e.target === select ? 'select' : 'other'));
  selectHome.append(select);
  const from = thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG });
  const to = thing('input', '', { type: 'text', attrs: { 'aria-label': 'End date' }, box: BIG });
  page.body.append(selectHome, from, to);

  await door.pick_range('2026-08-25', '2026-08-26', 0, false, 'Exact dates', '{mm}/{dd}/{yyyy}');
  check('the exact dates dropdown is chosen', select.value === 'exactDates');
  check('the two text date boxes take month/day/year', from.value === '08/25/2026' && to.value === '08/26/2026');
  check('the page hears the dropdown change from around it', heard.includes('select'));
  const kinds = [];
  selectHome.addEventListener('input', (e) => kinds.push(e.type));
  selectHome.addEventListener('change', (e) => kinds.push(e.type));
  select.value = 'last7';
  await door.pick_range('2026-08-25', '2026-08-26', 0, false, 'Exact dates', '{mm}/{dd}/{yyyy}');
  check('and it hears an input and a change, in that order, as a real choice would give', kinds.join(',') === 'input,change');
}

{
  const page = aPage();
  const door = doorOn();
  const heard = [];
  const select = thing('select', '', { box: BIG });
  select.append(thing('option', 'Exact dates', { value: 'exactDates' }));
  const selectHome = thing('div');
  selectHome.addEventListener('change', (e) => heard.push(e.target === select ? 'select' : 'other'));
  selectHome.append(select);
  page.body.append(selectHome,
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG }),
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'End date' }, box: BIG }));

  await door.pick_range('2026-08-25', '2026-08-26', 0, false, 'Exact dates', '{mm}/{dd}/{yyyy}');
  check('an option that is already chosen is left alone', heard.length === 0);
}

{
  const page = aPage();
  const door = doorOn();
  const dropdown = () => {
    const one = thing('select', '', { box: BIG });
    one.append(thing('option', 'Last 7 days', { value: 'last7' }));
    one.append(thing('option', 'Exact dates', { value: 'exactDates' }));
    return one;
  };
  page.body.append(dropdown(), dropdown());

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 0, false, 'Exact dates'));
  check('two dropdowns carrying the option refuse with the count, and say nothing was set',
    refused.includes('2 dropdowns') && refused.includes('so which dropdown was meant cannot be known. No dates were set.'));
}

{
  const page = aPage();
  const door = doorOn();
  const select = thing('select', '', { box: BIG });
  select.append(thing('option', 'Last 7 days', { value: 'last7' }));
  page.body.append(select);

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 0, false, 'Exact dates'));
  check('no dropdown with the option falls back to the usual refusal', refused.includes('0 date boxes were found') && refused.includes('no dates were set'));
  check('and the refusal says what the page had: its dropdown and that dropdown\'s options', refused.includes('1 painted dropdowns') && refused.includes('Last 7 days'));
}

{
  /* The refusal names each painted text box (label, kind, the first 12 letters of what it holds) and not the other things on the page. */
  const page = aPage();
  const door = doorOn();
  const select = thing('select', '', { box: BIG });
  select.append(thing('option', 'Last 7 days', { value: 'last7' }));
  page.body.append(select,
    thing('input', '', { type: 'text', value: 'abcdefghijklmnopqrstuv', attrs: { 'aria-label': 'Search' }, box: BIG }),
    thing('button', 'Go', { box: BIG }));

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 0, false, 'Exact dates', '{mm}/{dd}/{yyyy}'));
  check('the refusal counts only the painted text boxes, not a button', refused.includes('and 1 painted boxes'));
  check('and shows each one with its label, its kind and the first twelve letters it holds', refused.includes('input "Search" type=text value="abcdefghijkl"'));
}

{
  /* Only plain text boxes labelled as dates are date boxes: a number box with a date label beside two real ones is not a third. */
  const page = aPage();
  const door = doorOn();
  const from = thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG });
  const to = thing('input', '', { type: 'text', attrs: { 'aria-label': 'End date' }, box: BIG });
  page.body.append(from, to, thing('input', '', { type: 'number', attrs: { 'aria-label': 'Date offset' }, box: BIG }));

  await door.pick_range('2026-08-25', '2026-08-26', 0, false, '', '{mm}/{dd}/{yyyy}');
  check('a box that is not plain text is not counted as a date box', from.value === '08/25/2026' && to.value === '08/26/2026');
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG }));

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 0, false, '', '{mm}/{dd}/{yyyy}'));
  check('one text date box refuses with the count', refused.includes('1 date boxes were found'));
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG }),
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'End date' }, box: BIG }),
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG }));

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 0, false, '', '{mm}/{dd}/{yyyy}'));
  check('three text date boxes refuse with the count rather than picking two', refused.includes('3 date boxes were found'));
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG }),
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'Search' }, box: BIG }));

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 0, false, '', '{mm}/{dd}/{yyyy}'));
  check('a text box that does not call itself a date is not counted', refused.includes('1 date boxes were found'));
}

{
  /* **A FIELD ON THE SELLER'S PANEL IS SET ONCE, NEVER AGAIN (3 Nov 2026):** the HP's All Orders page put its dropdown back each time it was set, and a loop that set it on every look flickered his panel. The dropdown is set one time, then only looked at. */
  const page = aPage();
  const door = doorOn();
  const heard = [];
  const select = thing('select', '', { box: BIG });
  select.append(thing('option', 'Last 7 days', { value: 'last7' }));
  select.append(thing('option', 'Exact dates', { value: 'exactDates' }));
  select.value = 'last7';
  const selectHome = thing('div');
  selectHome.addEventListener('change', (e) => { heard.push(e.type); select.value = 'last7'; });
  selectHome.append(select);
  page.body.append(selectHome);

  const refused = await saidAfterWaiting(() => door.pick_range('2026-08-25', '2026-08-26', 1, false, 'Exact dates', '{mm}/{dd}/{yyyy}'));
  check('a dropdown the page puts back is set once, however many looks follow, and the refusal then says what the page had', heard.length === 1 && refused.includes('0 date boxes were found') && refused.includes('1 painted dropdowns'));
}

{
  const page = aPage();
  const door = doorOn();
  page.body.append(
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'Start date' }, box: BIG }),
    thing('input', '', { type: 'text', attrs: { 'aria-label': 'End date' }, box: BIG }));

  const refused = await saidAfterWaiting(() => door.pick_range('2026-8-25', '2026-08-26', 0, false, '', '{mm}/{dd}/{yyyy}'));
  check('a day that is not YYYY-MM-DD is refused as not a day, and nothing was set', refused.includes('is not a day') && refused.includes('No dates were set.'));
}

{
  const page = aPage();
  const door = doorOn();
  const from = thing('input', '', { type: 'date', box: BIG });
  const to = thing('input', '', { type: 'date', box: BIG });
  page.body.append(from, to);

  await door.pick_range('2026-08-25', '2026-08-26');
  check('without the new arguments the date boxes still take YYYY-MM-DD as before', from.value === '2026-08-25' && to.value === '2026-08-26');
}

{
  /* **THE SAME DAY NAMED TWICE, THE SECOND IN THE NEIGHBOUR MONTH'S PANEL (AJ13a, Flipkart claims, 3 Nov 2026: "2 things on the calendar say they are 2026-10-04").** The October panel's cell is the day. */
  const page = aPage();
  const door = doorOn();
  const october = aMonthPanel(2026, 10, { label: meeshoOrdersLabel, days: 31 });
  const november = aMonthPanel(2026, 11, { label: meeshoOrdersLabel, days: 30 });
  const spill = thing('td', '4');
  spill.setAttribute('aria-label', meeshoOrdersLabel(2026, 10, 4));
  november.children[1].append(spill);
  const holder = thing('div');
  holder.append(october, november);
  const pressedInOctober = watchTheDays(october, 2026, 10);
  const pressedInNovember = watchTheDays(november, 2026, 11);
  page.body.append(holder);
  const said = await saidAfterWaiting(() => door.pick_range('2026-10-04', '2026-10-04'));
  check('AJ13a: a day named in two panels is pressed in the panel of its own month, and nothing is pressed in the other',
    said === '' && pressedInOctober.includes('2026-10-04') && pressedInNovember.length === 0);
}

{
  /* With no heading to say which panel is which, two cells for one day are still refused, as before. */
  const page = aPage();
  const door = doorOn();
  const one = thing('td', '4');
  one.setAttribute('aria-label', meeshoOrdersLabel(2026, 10, 4));
  const two = thing('td', '4');
  two.setAttribute('aria-label', meeshoOrdersLabel(2026, 10, 4));
  page.body.append(thing('div'), one, two);
  const refused = await saidAfterWaiting(() => door.pick_range('2026-10-04', '2026-10-04'));
  check('AJ13a: two cells for one day with no month heading to tell them apart are still refused in words',
    refused.includes('2 things on the calendar say they are 2026-10-04'));
}

{
  /* **THE CLIMB FROM A MONTH'S HEADING (AJ13a, proving of 3 Nov 2026):** how far it goes, that it goes at all, and where it stops. */
  const monthWhoseHeadingIsDeep = (y, m, deep, withTheDays = true) => {
    const panel = thing('div');
    let inner = thing('div', `${MONTHS_IN_FULL[m - 1]} ${y}`);
    for (let level = 0; level < deep; level += 1) {
      const wrap = thing('div');
      wrap.append(inner);
      inner = wrap;
    }
    panel.append(inner);
    if (withTheDays) {
      const grid = thing('div');
      for (let d = 1; d <= 30; d += 1) {
        const cell = thing('td', String(d));
        cell.setAttribute('aria-label', meeshoOrdersLabel(y, m, d));
        grid.append(cell);
      }
      panel.append(grid);
    }
    return panel;
  };
  const withASpill = (panel) => {
    const spill = thing('td', '4');
    spill.setAttribute('aria-label', meeshoOrdersLabel(2026, 10, 4));
    panel.children[panel.children.length - 1].append(spill);
  };
  const tryIt = async (october, november, extra = []) => {
    const page = aPage();
    const door = doorOn();
    const holder = thing('div');
    holder.append(october, november);
    const pressedInOctober = watchTheDays(october, 2026, 10);
    const pressedInNovember = watchTheDays(november, 2026, 11);
    page.body.append(holder, ...extra);
    const said = await saidAfterWaiting(() => door.pick_range('2026-10-04', '2026-10-04'));
    return { said, pressedInOctober, pressedInNovember };
  };
  {
    const november = monthWhoseHeadingIsDeep(2026, 11, 0);
    withASpill(november);
    const got = await tryIt(monthWhoseHeadingIsDeep(2026, 10, 3), november);
    check('AJ13a: the climb goes up one level at a time from a heading that is a few levels below its panel, and presses the day there',
      got.said === '' && got.pressedInOctober.includes('2026-10-04') && got.pressedInNovember.length === 0);
  }
  {
    const november = monthWhoseHeadingIsDeep(2026, 11, 0);
    withASpill(november);
    const got = await tryIt(monthWhoseHeadingIsDeep(2026, 10, 7), november);
    check('and it does climb all 8 levels: a panel as far up as that is found and the day pressed there',
      got.said === '' && got.pressedInOctober.includes('2026-10-04') && got.pressedInNovember.length === 0);
  }
  {
    const november = monthWhoseHeadingIsDeep(2026, 11, 0);
    withASpill(november);
    const got = await tryIt(monthWhoseHeadingIsDeep(2026, 10, 8), november);
    check('and it climbs no more than 8 levels: a panel further up than that is not found, so the two cells are refused as before',
      got.said.includes('2 things on the calendar say they are 2026-10-04') && got.pressedInOctober.length === 0 && got.pressedInNovember.length === 0);
  }
  {
    /* October's heading sits alone in its own wrapper, its days elsewhere on the page; the first level holding the other month's heading is where the climb stops. */
    const october = monthWhoseHeadingIsDeep(2026, 10, 0, false);
    const november = monthWhoseHeadingIsDeep(2026, 11, 0);
    withASpill(november);
    const farDay = thing('td', '4');
    farDay.setAttribute('aria-label', meeshoOrdersLabel(2026, 10, 4));
    const elsewhere = thing('div');
    elsewhere.append(farDay);
    const got = await tryIt(october, november, [elsewhere]);
    check('AJ13a: the climb stops at the first level that also holds another month\'s heading, so it never settles on a day that is in the other month\'s panel',
      got.said.includes('2 things on the calendar say they are 2026-10-04') && got.pressedInNovember.length === 0);
  }
}

/* --------------------------------------------- R1200-1 (proving): the finished-row reader's edges -- how far up a row is looked for, a list that shares one ancestor, the way of finding being refused, the waiting, and the plain press. */
{
  const wrapped = (inner, times) => { let made = inner; for (let i = 0; i < times; i += 1) { const around = thing('div', '', { box: BIG }); around.append(made); made = around; } return made; };
  const aButton = (label, pressed, events) => {
    const button = thing('button', label, { box: BIG });
    button.style.cursor = 'pointer';
    button.click = () => pressed.push(label);
    button.dispatchEvent = (event) => { if (events) events.push(event.type); };
    return button;
  };
  const rowOf = (words, levels, pressed, events, label = 'Download') => {
    const row = thing('div', '', { box: BIG });
    row.append(thing('span', words, { box: BIG }), wrapped(aButton(label, pressed, events), levels));
    return row;
  };

  /* how far up the row is looked for: the row's own words may sit above the control by several levels, but only so many */
  const near = aPage();
  const nearDoor = doorOn();
  near.body.append(rowOf('Last Updated Date 01/01 Ready', 4, []));
  const nearRows = await nearDoor.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date');
  check('a control several levels below the words of its row still reads that row', nearRows.length === 1 && nearRows[0].includes('Last Updated Date 01/01'));
  const edge = aPage();
  const edgeDoor = doorOn();
  edge.body.append(rowOf('Last Updated Date 01/02 Ready', 11, []));
  check('the row that is twelve levels up is the last one looked at, and is read', (await edgeDoor.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date')).length === 1);
  const far = aPage();
  const farDoor = doorOn();
  far.body.append(rowOf('Last Updated Date 01/03 Ready', 12, []));
  check('a row thirteen levels up is not looked at, so the control is in no finished row', (await farDoor.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date')).length === 0);

  /* a list that shares one ancestor is not a row of either control, and the words are never taken from the whole list */
  const shared = aPage();
  const sharedDoor = doorOn();
  const list = thing('div', '', { box: BIG });
  list.append(thing('span', 'Last Updated Date', { box: BIG }), wrapped(aButton('Download', []), 1), wrapped(aButton('Download', []), 1));
  shared.body.append(list);
  check('two controls in one list whose only words sit above both are in no finished row', (await sharedDoor.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date')).length === 0);
  const two = aPage();
  const twoDoor = doorOn();
  const rows = thing('div', '', { box: BIG });
  rows.append(rowOf('Last Updated Date 01/04 Ready', 2, []), rowOf('Last Updated Date 01/05 Ready', 2, []));
  two.body.append(rows);
  const both = await twoDoor.rows_listed(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date');
  check('two proper rows are read one each, in page order, each with only its own words',
    both.length === 2 && both[0].includes('01/04') && !both[0].includes('01/05') && both[1].includes('01/05') && !both[1].includes('01/04'));

  /* the way of finding is refused in words, never answered with nothing, and nothing is pressed */
  const refused = aPage();
  const refusedDoor = doorOn();
  const refusedPresses = [];
  refused.body.append(rowOf('Last Updated Date 01/06 Ready', 0, refusedPresses));
  const refusedWith = async (call) => { try { await call(); return ''; } catch (wrong) { return String(wrong.message); } };
  check('an unknown way of finding is refused by all three calls, and nothing is pressed',
    (await refusedWith(() => refusedDoor.rows_listed('by magic', 'Download', true, 'Last Updated Date'))).includes('not a way of finding')
    && (await refusedWith(() => refusedDoor.new_rows('by magic', 'Download', true, 0, 'Last Updated Date', []))).includes('not a way of finding')
    && (await refusedWith(() => refusedDoor.click_the_new_row('by magic', 'Download', true, 'Last Updated Date', []))).includes('not a way of finding')
    && refusedPresses.length === 0);

  /* exact is the default: a control whose words only start with the name is not a match */
  const exact = aPage();
  const exactDoor = doorOn();
  const exactPresses = [];
  const exactEvents = [];
  exact.body.append(rowOf('Last Updated Date 01/07 Ready', 0, exactPresses, exactEvents), rowOf('Last Updated Date 01/08 Ready', 0, exactPresses, exactEvents, 'Download all'));
  check('with no exact given, only the control with exactly those words counts',
    (await exactDoor.rows_listed(BY_PRESSABLE_TEXT, 'Download', undefined, 'Last Updated Date')).length === 1
    && (await exactDoor.new_rows(BY_PRESSABLE_TEXT, 'Download', undefined, 0, 'Last Updated Date', [])) === 1);
  exactDoor.click_the_new_row(BY_PRESSABLE_TEXT, 'Download', undefined, 'Last Updated Date', []);
  check('and pressing it is a plain press: no mouse-down or mouse-up first, and only that one control', exactPresses.length === 1 && exactPresses[0] === 'Download' && exactEvents.length === 0);
  let noListGiven = '';
  try { exactDoor.click_the_new_row(BY_PRESSABLE_TEXT, 'Download', true, 'Last Updated Date'); } catch (wrong) { noListGiven = String(wrong.message); }
  check('with no list from before given, the one row there is counts as new', noListGiven === '' && exactPresses.length === 2);

  /* the waiting: a row drawn a moment later is found within the patience, a second one drawn right after it is counted too, and patience of none looks once */
  const late = aPage();
  const lateDoor = doorOn();
  const table = thing('div', '', { box: BIG });
  late.body.append(table);
  check('with no patience and nothing new it answers none at once', (await lateDoor.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 0, 'Last Updated Date', [])) === 0);
  setTimeout(() => table.append(rowOf('Last Updated Date 01/09 Ready', 0, [])), 400);
  check('a row drawn after 0.4 seconds is found when it may be waited for 2 seconds', (await lateDoor.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 2, 'Last Updated Date', [])) === 1);
  const settle = aPage();
  const settleDoor = doorOn();
  const settleTable = thing('div', '', { box: BIG });
  settle.body.append(settleTable);
  setTimeout(() => settleTable.append(rowOf('Last Updated Date 01/10 Ready', 0, [])), 50);
  setTimeout(() => settleTable.append(rowOf('Last Updated Date 01/11 Ready', 0, [])), 150);
  check('a second row drawn right after the first is counted too: the list is read again after it settles', (await settleDoor.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 2, 'Last Updated Date', [])) === 2);
  const never = aPage();
  const neverDoor = doorOn();
  never.body.append(thing('div', '', { box: BIG }));
  const started = Date.now();
  const none = await neverDoor.new_rows(BY_PRESSABLE_TEXT, 'Download', true, 1, 'Last Updated Date', []);
  const took = Date.now() - started;
  check('with nothing ever drawn it answers none after about the patience asked for, one second', none === 0 && took >= 900 && took < 3000);
}

const EXPECTED = 13 + 325 + 3 + 2 + 4 + 5 + 4 + 2 + 1 + 11 + 1 + 2 + 1 + 3 + 2 + 3 + 1 + 1 + 1 + 3 + 2 + 1 + 2 + 3 + 1 + 2 + 4 + 1 + 2 + 9 + 4 + 1 + 1 + 2 + 2 + 2 + 6 + 3 + 1 + 7 + 13 + 1 + 2 + 1 + 2 + 4 + 1 + 6 + 2 + 1;
if (ran !== EXPECTED) {
  console.log(`FAIL  checks went missing -- ${ran} ran, ${EXPECTED} expected`);
  failures++;
}

reachedTheEnd = true;
console.log(failures ? `\n${failures} FAILED (${ran} checks)` : `\nall ${ran} checks passed`);
process.exit(failures ? 1 : 0);
