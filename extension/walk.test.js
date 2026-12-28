/* Checks for the walk.
 *
 * Run: node extension/walk.test.js
 *
 * **A FAKE MEESHO, DELIBERATELY AWKWARD.** It covers itself with a promotion the
 * way the real one does, it offers two things of the same name the way the
 * payments page does, and it hands back nothing when a file is built inside the
 * page. A stand-in kinder than the real thing is this project's most expensive
 * recurring fault -- four times over -- so this one is written to be nasty.
 *
 * **AND THE MOST IMPORTANT CHECK IS THAT THIS ANSWERS WHAT THE PYTHON DOOR
 * ANSWERS.** D107 moved the walking into JavaScript and named the cost out loud:
 * two descriptions of one walk, and nothing mechanical comparing them. These are
 * the same cases the Python's own checks make, deliberately -- so the two can be
 * read side by side by a person and seen to agree.
 */

import { readFileSync } from 'node:fs';
import {
  A_PERSON_BETWEEN_TWO_STEPS, A_PERSON_LOOKS_AT_A_NEW_PAGE, aMomentLikeAPerson,
  BUILT_IN_THE_PAGE,
  COVERED_UP,
  FAILED,
  FOUND_NOTHING,
  FOUND_SEVERAL,
  LANDED,
  NOTHING_TO_FETCH,
  NeedsSigningIn,
  STILL_WAITING,
  capture,
  hasNotFinished,
  looksLikeAPage,
  daysBefore,
  theFileName,
  whyTheRangeIsRefused,
  theDaysOfARangeName,
  howManyDaysBetween,
  MOST_DAYS_IN_A_RANGE_FILE,
  theWalk,
  TOO_BIG_TO_CARRY,
  theDaysInWords,
  theDayOfTheRun,
  whyTheDayIsRefused,
  whatIsCovering,
  whyStepIsRefused,
  NOT_AVAILABLE_YET,
  withWhatThePageShowed,
  theCampaignsIn,
  withEachCampaign,
  theCampaignsFileName,
  theRowsItCouldBe,
} from './walk.js';
import { TOO_BIG } from './catch-blob.js';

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

const DAY = '2026-08-26';
const PANEL = 'growth/some-panel';

/* **A RUN THAT ENDS BY THROWING IS NOT A CHECK GOING RED**, and this file is
 * where that lesson was learnt in Python the same day: sixty-one deliberate
 * breakages of `browser_door.py` were "noticed" only by its checks file falling
 * over. Same cure here. */
const THREW = [];
const NOTHING = { state: 'it threw instead of answering', reportId: '', say: '', pageWas: '' };

const SAID = [];

/* ------------------------------------------------------ the book, as data */

const step = (one) => ({ patience: 30, why: 'doing a thing', ...one });
const find = (what, rest = {}) => ({ how: 'role', what, exact: true, ...rest });

const BOOK = {
  recipes: {
    me_orders: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/orders',
          why: 'opening the orders page' }),
        step({ do: 'wait-for', find: find('Download Orders Data', { called: 'the download menu' }),
          patience: 45, why: 'waiting for the orders page to finish drawing' }),
        step({ do: 'click', find: find('Download Orders Data', { called: 'the download menu' }),
          why: 'opening the download menu' }),
        step({ do: 'pick-range', patience: 20, why: 'setting the day to export' }),
        step({ do: 'click', find: find('Export data'), why: 'asking for the export' }),
        step({ do: 'take-file', find: find('Download'), patience: 300,
          why: 'taking the finished file' }),
      ],
    },
    /* **THE ONE REPORT THAT IS NOT A FILE ANYWHERE.** Meesho sells no export of
     * the day's views, so the figures are read off two cards on the dashboard and
     * written as that day's own one-row file. Same shape as the real `me_views`. */
    me_views: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/home',
          why: 'opening the dashboard' }),
        step({ do: 'wait-for', find: find('Views'), patience: 60,
          why: 'waiting for the dashboard cards to finish drawing' }),
        step({ do: 'read-number', find: find('Views'), patience: 30,
          why: 'reading the views for the day' }),
        step({ do: 'read-number', find: find('Orders'), patience: 30,
          why: 'reading the orders for the day' }),
        step({ do: 'add-to-the-list', patience: 30,
          why: 'writing the day as its own file' }),
      ],
    },
    /* **THE SWEEP: NOTHING IS PRESSED AND NO FILE IS OFFERED.** Meesho's ads
     * figures come from two of its own addresses, asked from inside the
     * signed-in page. Same shape as the real `me_ads`. */
    me_ads: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/ads',
          patience: 60, why: 'opening the ads page' }),
        step({ do: 'sweep-the-ads', patience: 600,
          why: 'asking for every campaign that is running' }),
      ],
    },
    /* **ONCE PER CAMPAIGN (2026-09-15)** -- the shape of the real `fk_ads_overall`,
     * whose campaigns come from what the ads daily file named for the day. */
    fk_ads_overall: {
      readyInMinutes: 0,
      toAsk: [],
      campaignsFrom: { report: 'fk_ads_daily', idColumn: 'Campaign ID', dayColumn: 'Date' },
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/ads', patience: 60,
          why: 'opening the ads page' }),
        step({ do: 'pick-range', why: 'setting the day' }),
        step({ do: 'type-in', find: find('Campaign ID'), words: '{campaign}', forEachCampaign: true,
          why: 'typing the campaign id' }),
        step({ do: 'click', find: find('{campaign}', { exact: false }), forEachCampaign: true,
          pressLikeAMouse: true, why: 'pressing its suggestion' }),
        step({ do: 'take-file', find: find('Download'), forEachCampaign: true, patience: 90,
          why: 'taking its file' }),
      ],
    },
    fk_ads_daily: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/ads', patience: 60,
          why: 'opening the ads page' }),
        step({ do: 'take-file', find: find('Download'), patience: 90, why: 'taking the daily file' }),
      ],
    },
    /* **THE KEYWORDS (2026-09-15)** -- read off the traffic report's pop-ups and put
     * away as one file by the reading step. Same shape as the real `fk_keywords`. */
    fk_keywords: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/traffic', patience: 60,
          why: 'opening the traffic report' }),
        step({ do: 'read-the-keywords', patience: 60,
          why: 'reading every listing\'s top search keywords' }),
      ],
    },
    /* **A TABLE READ OFF A PAGE, PAGE BY PAGE (job 15)**, put away as one file by the reading step. Same shape as the real
     * `me_pricing`. */
    me_pricing: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/pricing', patience: 60, why: 'opening the pricing page' }),
        step({ do: 'read-the-table', table: 'meesho-pricing', patience: 120, why: 'reading the pricing table' }),
      ],
    },
    /* **TWO PAGES, WHICH IS THE SHAPE THE REAL `me_orders` HAS.** Its take list
     * goes to the orders page, asks for the export, and then GOES BACK to the
     * same address to collect it -- so a real walk of it spans three pages and
     * two teardowns. Nothing in this file could see that before D200, because
     * the harness walked a recipe in one go and the product cannot. */
    me_two_pages: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/orders',
          why: 'opening the orders page' }),
        step({ do: 'wait-for', find: find('Download Orders Data'), why: 'waiting for it to draw' }),
        step({ do: 'click', find: find('Export data'), why: 'asking for the export' }),
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/orders',
          patience: 60, why: 'going back for the finished file' }),
        step({ do: 'wait-for', find: find('Download'), why: 'waiting for the file to be offered' }),
        step({ do: 'take-file', find: find('Download'), patience: 300, why: 'taking it' }),
      ],
    },
    /* **A DAY AND A PANEL NAMED TWICE IN ONE ADDRESS (cycle 46, R6#15).** No
     * real recipe does this today; nothing stopped one, and a recipe is DATA --
     * added without touching walk.js, by whoever is fixing a platform at the
     * time. Filling by name replaces the first one only, so the second would go
     * out as the word {day}, on the platform, at night, with nobody watching. */
    me_twice_over: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go',
          address: 'https://supplier.example.invalid/panel/{panel}/o/{panel}?from={day}&to={day}',
          why: 'opening a page that names the day and the panel twice each' }),
        step({ do: 'take-file', find: find('Download'), patience: 60, why: 'taking the file' }),
      ],
    },
    /* A RECIPE THAT NAMES A ROW BY THE DAY IN WORDS. His returns page reads
     * `25 Aug 2026`, and no two platforms write it the same way -- so the recipe
     * says WHOSE wording it means and the walk works the words out from what
     * crossed. **This stand-in portal's wording is deliberately nothing like
     * either real one** -- see `daysInWords` below. */
    me_in_words: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r',
          why: 'opening the returns page' }),
        step({ do: 'take-file',
          find: find('Download', { near: 'made on {day_in_words}', dayInWordsIs: 'loud',
            dayInWordsOf: 'about' }),
          patience: 60, why: 'taking the file' }),
      ],
    },
    /* A RECIPE THAT WAITS FOR A ROW NAMED BY THE DAY, then takes it (his fifth live Amazon run, 27 Oct 2026: a day with two Done rows made the WAIT refuse "2 things match" though the take step takes the newest). */
    me_waits_for_a_day: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r', why: 'opening the list' }),
        step({ do: 'wait-for',
          find: find('Download', { near: 'made on {day_in_words}', dayInWordsIs: 'loud', dayInWordsOf: 'about' }),
          patience: 60, why: 'waiting for the finished row' }),
        step({ do: 'take-file',
          find: find('Download', { near: 'made on {day_in_words}', dayInWordsIs: 'loud', dayInWordsOf: 'about' }),
          patience: 60, why: 'taking the file' }),
      ],
    },
    /* A RECIPE WHOSE FIRST CONTROL TOGGLES. Flipkart's Reports Centre hides its
     * calendar behind a date box and then a Custom chip, and both of them
     * toggle -- so the reference presses the box again on every third look for
     * the chip, and the chip again once while waiting for the calendar. Both
     * were dropped when those steps were carried across on 2026-09-10. */
    me_toggles: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'click', find: find('Box'), patience: 6, why: 'opening the box' }),
        step({ do: 'click', find: find('Chip'), patience: 12, why: 'choosing the chip',
          pressAgain: { by: find('Box'), after: 2, times: 3 } }),
        step({ do: 'take-file', find: find('Download'), patience: 60, why: 'taking the file' }),
      ],
    },
    /* **AND THE SAME RECIPE WITHOUT THE PRESSING**, so the difference between
     * them is the thing being measured rather than the stand-in being kind. */
    me_toggles_unpressed: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'click', find: find('Box'), patience: 6, why: 'opening the box' }),
        step({ do: 'click', find: find('Chip'), patience: 4, why: 'choosing the chip' }),
        step({ do: 'take-file', find: find('Download'), patience: 60, why: 'taking the file' }),
      ],
    },
    /* A RECIPE WHOSE ROW IS NAMED BY THE DAY THE EXPORT WAS **MADE**, not the
     * day it is about. That is Meesho's real exported-files panel: a returns
     * export is always the last two weeks, so the only day on the row is the
     * moment the file was built. **One recipe naming a wording proves the words
     * go in; this proves the walk reads WHICH DAY they are.** */
    me_made_today: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r',
          why: 'opening the returns page' }),
        step({ do: 'take-file',
          find: find('Download', { near: 'made on {day_in_words}', dayInWordsIs: 'loud',
            dayInWordsOf: 'made' }),
          patience: 60, why: 'taking the file' }),
      ],
    },
    /* **THE OTHER PORTAL, WHICH WRITES THE SAME DAY DIFFERENTLY.** One recipe
     * naming a wording proves the words go in; two prove the walk reads WHICH
     * wording, rather than having one answer it applies to everybody. */
    me_in_quiet_words: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r',
          why: 'opening the returns page' }),
        step({ do: 'take-file',
          find: find('Download', { near: 'made on {day_in_words}', dayInWordsIs: 'quiet',
            dayInWordsOf: 'about' }),
          patience: 60, why: 'taking the file' }),
      ],
    },
    /* **A ROW NAMED IN WORDS WITH NOBODY'S WORDING SAID.** There is nothing to
     * fill it in from, and a guess finds no row at all for nine days of every
     * month. */
    me_words_no_portal: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r',
          why: 'opening the returns page' }),
        step({ do: 'take-file', find: find('Download', { near: 'made on {day_in_words}' }),
          patience: 60, why: 'taking the file' }),
      ],
    },
    /* **A WORDING THAT NEVER CROSSED.** Same shape, different cause: the recipe
     * says whose, and the book has no such portal in it. */
    me_words_unknown_portal: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r',
          why: 'opening the returns page' }),
        step({ do: 'take-file',
          find: find('Download', { near: 'made on {day_in_words}', dayInWordsIs: 'nobody' }),
          patience: 60, why: 'taking the file' }),
      ],
    },
    /* **AN ADDRESS NAMING THE DAY IN A PORTAL'S OWN WORDING.** An address has no
     * lookup on it, so there is nowhere to say whose wording it meant. */
    me_words_in_address: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/r/{day_in_words}',
          why: 'opening a page named by the day in words' }),
        step({ do: 'take-file', find: find('Download'), patience: 60, why: 'taking the file' }),
      ],
    },
    me_catalog: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/inventory',
          why: 'opening the inventory page' }),
        step({ do: 'wait-for', find: find('Bulk Stock Update', { called: 'the bulk stock button' }),
          patience: 45, why: 'waiting for the inventory page to finish drawing' }),
        step({ do: 'click', find: find('Bulk Stock Update', { called: 'the bulk stock button' }),
          why: 'opening the bulk stock panel' }),
        step({ do: 'take-file', find: find('Download'), patience: 60, why: 'taking the stock file' }),
      ],
    },
    fk_orders: {
      readyInMinutes: 30,
      toAsk: [
        step({ do: 'go', address: 'https://seller.example.invalid/report-centre',
          why: 'opening the reports centre' }),
        step({ do: 'pick-range', rangeDays: 2, switchedOffDaysChangeTheCursor: true,
          why: "setting the two-day range Flipkart insists on" }),
        step({ do: 'click', find: find('Submit'), why: 'submitting the request' }),
      ],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/report-centre',
          why: 'coming back for orders' }),
        step({ do: 'take-file', find: find('Download'), patience: 90, why: 'taking the file' }),
      ],
    },
    fk_exact: {
      readyInMinutes: 0,
      toAsk: [
        step({ do: 'go', address: 'https://seller.example.invalid/report-centre', why: 'opening the reports centre' }),
        step({ do: 'pick-range', rangeDays: 1, chooseFirst: 'Exact dates', typedAs: '{mm}/{dd}/{yyyy}', why: 'one exact day' }),
        step({ do: 'click', find: find('Submit'), why: 'submitting the request' }),
      ],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/report-centre', why: 'coming back' }),
        step({ do: 'take-file', find: find('Download'), patience: 90, why: 'taking the file' }),
      ],
    },
    snapshot_no_ask: {
      readyInMinutes: 0,
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/s', why: 'going there' }),
        step({ do: 'take-file', find: find('Download', { called: 'the download button' }),
          patience: 60, why: 'taking the snapshot' }),
      ],
    },
    no_find_file: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/n', why: 'going there' }),
        step({ do: 'take-file', patience: 60, why: 'taking whatever the page produced' }),
      ],
    },
    no_file: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [
        step({ do: 'go', address: 'https://seller.example.invalid/x', why: 'going somewhere' }),
      ],
    },
    bad_recipe: {
      readyInMinutes: 0,
      toAsk: [],
      toTake: [step({ do: 'teleport', why: 'the impossible' })],
    },
  },
  whatItMeans: {
    'found-nothing': 'It is not on the page at all. Either the platform renamed it, or the page had not finished drawing.',
    'found-several': 'More than one thing on the page matches, so which one was meant cannot be known. Nothing was clicked.',
    'covered-up': 'Something is covering the page, so a click aimed at the page hits that instead. The button is there; it is underneath something.',
    'built-in-the-page': 'The platform now builds this file inside the page itself and hands over a temporary handle, which cannot be fetched a second time. This is a door closing, not something to retry.',
  },
  buildsInThePageSince: { fk_orders: '2026-08-22' },
  /* **HOW EACH PORTAL WRITES A DAY, exported out of `autosync/recipes.py`.**
   *
   * **NOT THE REAL MONTH NAMES AND NOT THE REAL NOUGHT RULE, DELIBERATELY.** The
   * real ones are `Jan`..`Dec` on both portals, with Meesho dropping the leading
   * nought and Flipkart keeping it. Written that way here, a walk carrying its
   * own month table and its own opinion about the nought would produce exactly
   * the right answer and every check would stay green -- which is precisely how
   * a reviewer defeated an earlier session in this repository. With these
   * values, only a walk that actually READS what crossed can pass. */
  daysInWords: {
    loud: {
      months: ['JANU', 'FEBR', 'MARC', 'APRI', 'MAYY', 'JUNE',
        'JULY', 'AUGU', 'SEPT', 'OCTO', 'NOVE', 'DECE'],
      spellings: ['{dd} {Mon} {yyyy}', '{Mon}/{dd}'],
    },
    quiet: {
      months: ['ja', 'fe', 'mr', 'ap', 'my', 'jn', 'jl', 'au', 'se', 'oc', 'nv', 'dc'],
      spellings: ['{d} {Mon} {yyyy}'],
    },
  },
  /* **WHAT A LANDED FILE IS CALLED, exported out of the Python by
   * `tools/export_recipes.py`.** Written out here by hand because this is a
   * stand-in book -- and `export_recipes_checks.py` is what holds the real one
   * to `landing.file_name_for`, report by report. */
  fileNames: {
    me_orders: { platform: 'meesho', extension: 'csv' },
    me_views: { platform: 'meesho', extension: 'csv' },
    me_ads: { platform: 'meesho', extension: 'csv' },
    me_ads_summary: { platform: 'meesho', extension: 'csv' },
    me_ads_catalog: { platform: 'meesho', extension: 'csv' },
    me_two_pages: { platform: 'meesho', extension: 'csv' },
    me_in_words: { platform: 'loud', extension: 'csv' },
    me_made_today: { platform: 'loud', extension: 'csv' },
    me_toggles: { platform: 'meesho', extension: 'csv' },
    me_toggles_unpressed: { platform: 'meesho', extension: 'csv' },
    me_in_quiet_words: { platform: 'quiet', extension: 'csv' },
    me_catalog: { platform: 'meesho', extension: 'csv' },
    snapshot_no_ask: { platform: 'meesho', extension: 'csv' },
    no_find_file: { platform: 'meesho', extension: 'csv' },
    fk_orders: { platform: 'flipkart', extension: 'xlsx' },
    fk_exact: { platform: 'flipkart', extension: 'xlsx' },
    fk_ads_overall: { platform: 'flipkart', extension: 'csv' },
    fk_ads_daily: { platform: 'flipkart', extension: 'csv' },
    fk_keywords: { platform: 'flipkart', extension: 'csv' },
    me_pricing: { platform: 'meesho', extension: 'csv' },
    bad_recipe: { platform: 'meesho', extension: 'csv' },
  },
};

/* ------------------------------------------------------- a stand-in portal */

/** A file nobody asked for, handed over by something else on the portal's page.
 *
 *  **NINES SO IT CANNOT BE MISTAKEN FOR THE GENUINE ONE.** The stand-in's real
 *  file is `1,2,3,4,5`; this is nine nines. A check that only counted bytes
 *  could be satisfied by the wrong file of the right length, which is the shape
 *  of a check that cannot fail. */
const SOMEBODY_ELSES = new Uint8Array([9, 9, 9, 9, 9, 9, 9, 9, 9]);

/** Let the page's own code have a turn. **A REAL AWAIT, NOT A PRETEND ONE.**
 *  Every `await` in the walk is a moment when the portal's own scripts run, and
 *  a stand-in that never yields is a stand-in kinder than the real thing. */
const aMoment = (ms = 0) => new Promise((done) => { setTimeout(done, ms); });

function aPortal(how = {}) {
  const it = {
    went: [], clicked: [], ranges: [], cursorToldFor: [], exactTold: [], stepsSeen: 0, patienceTold: [],
    nearAsked: [], rowsAsked: [], tookFile: 0, numbersRead: [], rowsAdded: [], sweeps: [],
    handedOver: [], turns: 0, waited: [], clickedAway: 0,
    /* **THE MENU, AS MEESHO REALLY BEHAVES.** Its list of finished exports is
     * drawn AS it opens and never again while it is open. So this holds the two
     * facts that follow: whether it is open, and how many times it has been SHUT
     * and opened again. Counting clicks instead would let a loop that never shut
     * it pass. */
    menuOpen: false, shutSinceLastOpened: false, reopened: 0,
    /* **WHAT HAPPENED AND IN WHAT ORDER.** The whole of this is about WHEN the
     * catcher is armed relative to the click that builds the file, and an order
     * is the only thing that can be checked about a when. */
    whatHappened: [],
    /* **THE PAGE'S OWN WORLD, IN MINIATURE.** `catch-blob.js` lives here in the
     * real thing: armed with one secret, it takes the FIRST file the page builds
     * and is then spent. Arming afresh throws away anything already caught,
     * exactly as `content.js` does (`caught = null` before the new secret). */
    theCatcher: { armedFor: null, caught: null, armedTimes: 0 },
    /* **WHAT WAS ACTUALLY PUT AWAY, recorded rather than counted.** A stand-in
     * that answered "yes" would leave every walk looking perfectly right with
     * the bytes on the floor -- which is exactly the state this recorded the
     * day it was added. */
    putAway: [],
  };
  /* **WHERE THE BYTES GO, in miniature.** The real one is a message to the
   * background half, which is the only side that can reach `chrome.identity`. */
  /* **THE OTHER WAY A DAY IS PUT AWAY: a one-row file for the day.** Recorded
   * rather than counted, for the same reason `putAway` is -- a stand-in that
   * answered "yes" leaves every walk looking right with the numbers on the
   * floor. */
  it.addToTheList = async ({ reportId, fileName, header, row, forTheDay }) => {
    if (how.driveRefuses) throw new Error(how.driveRefuses);
    it.rowsAdded.push({ reportId, fileName, header, row, forTheDay });
    return { size: header.length + row.length + 1 };
  };

  /* **WHICH CAMPAIGNS RAN, in miniature (2026-09-15).** `how.campaigns` is what the
   * background half holds for the day; left out, nothing was ever kept. */
  it.campaignsKept = [];
  it.keepTheCampaigns = async ({ reportId, dataDate, campaigns }) => {
    it.campaignsKept.push({ reportId, dataDate, campaigns });
    return { kept: campaigns.length };
  };
  it.theCampaigns = async () => (how.campaigns === undefined ? null : how.campaigns);
  /* **THE KEYWORDS, in miniature (2026-09-15).** `how.keywords` is what the page
   * gave back; left out, one listing's one keyword. */
  it.readTheKeywords = async ({ dataDate }) => (how.keywords !== undefined ? how.keywords : {
    rows: [['DJ 14 Bahubali', 'jhumka earrings', '45%', '12%']],
    listings: 1,
    pages: 1,
    csv: `Date,SKU,Keyword,Impression %,Clicks %\n"${dataDate}","DJ 14 Bahubali","jhumka earrings","45%","12%"`,
  });

  /* **A TABLE, in miniature (job 15).** `how.table` is what the page gave back, or an error to throw. */
  it.readTheTable = async ({ table }) => {
    if (how.tableRefuses) throw new Error(how.tableRefuses);
    return how.table !== undefined ? how.table : { csv: `"Product"
"${table}"`, rows: 1, pages: 1 };
  };

  /* **THE SWEEP, in miniature.** `how.swept` is what the platform's own addresses
   * came back with; `how.sweepRefuses` is that going wrong. */
  it.sweepTheAds = async ({ dataDate, patience }) => {
    it.sweeps.push({ dataDate, patience });
    if (how.sweepRefuses) throw new Error(how.sweepRefuses);
    return how.swept || { lookedAt: 37, running: 0, files: [] };
  };

  /* **WHAT THE SELLER'S DRIVE ALREADY HOLDS FOR A REPORT, by file name (N018)**: `how.held`, or nothing; `how.heldNothing` leaves the walk with no way of asking. */
  it.whatIsHeld = how.noWayOfAsking ? undefined : async () => {
    if (how.heldRefuses) throw new Error(how.heldRefuses);
    return how.held || [];
  };
  it.putTheFile = async ({ reportId, fileName, body, partial }) => {
    if (how.driveRefuses) throw new Error(how.driveRefuses);
    it.putAway.push({
      reportId,
      fileName,
      partial: partial === true,
      size: body ? body.length : 0,
      /* **WHOSE FILE IT WAS, not just how big.** Two files of the same length
       * are not the same file, and this whole section is about one being swapped
       * for the other. */
      startsWith: body && body.length ? body[0] : null,
    });
    /* **HOW BIG DRIVE SAYS IT REALLY LANDED (F15, Job 8, A65, 2026-09-23).**
     * Left out, this answers the way `background.js` did before the fix --
     * with no size at all, so the walk falls back to the bytes it sent.
     * `how.landedSize` stands in for a zip that `drive.js` unzipped before
     * upload, the same way `how.driveRefuses` stands in for Drive saying no. */
    return how.landedSize === undefined ? { put: 'an-id' } : { put: 'an-id', size: how.landedSize };
  };

  /** Something else on the portal's page hands the browser a file of its own.
   *
   *  **THIS IS NOT A HYPOTHETICAL.** A portal page carries adverts and tag
   *  managers, and every one of them can call `URL.createObjectURL`. It does not
   *  have to stand in front of anything -- it stands beside it. `armedFor` is
   *  spent on the first file that comes past, whoever built it. */
  const somethingElseOnThePage = (moment) => {
    if (!(how.alsoOnThePage || []).includes(moment)) return;
    if (!it.theCatcher.armedFor) return;
    it.theCatcher.caught = SOMEBODY_ELSES;
    it.theCatcher.armedFor = null;
    it.whatHappened.push(`somebody else handed over a file ${moment}`);
  };

  /* **ARMING THE CATCHER, WHICH IS A ROUND TRIP TO THE BACKGROUND** --
   * `chrome.scripting.executeScript` puts `catch-blob.js` into the page's own
   * world. The page's own scripts run during it, which is why the moment
   * straight after it is one this stand-in can be told to fire at.
   *
   * **NOT ON THE DOOR, because the door is the ten calls the Python side makes
   * and the Python has no catcher.** Handed to the walk on its own, like
   * `putTheFile`. */
  it.armTheCatcher = async () => {
    it.theCatcher.armedFor = `a fresh secret ${it.theCatcher.armedTimes}`;
    it.theCatcher.armedTimes += 1;
    it.theCatcher.caught = null;
    it.whatHappened.push('armed');
    await aMoment();
    somethingElseOnThePage('the instant it is armed');
  };

  it.door = {
    /* **THE ELEVENTH CALL: a number read off a card, not a file taken off a
     * portal.** Meesho sells no export of the day's views. `how.cards` is what
     * the page is standing there showing, keyed by the label; `how.cardRefuses`
     * is the page having drawn a label with no number beside it, which is the
     * failure that matters and the one the reference could only report as
     * "selectors need updating". */
    async read_number(kind, what, exact, patience, near, alsoSaying, reads) {
      it.numbersRead.push({ what, near, patience, reads });
      if (how.cardRefuses) throw new Error(how.cardRefuses);
      const cards = how.cards || { Views: 34877, Orders: 6 };
      if (!(what in cards)) {
        throw new Error(`Nothing on the page matches "${what}", so no number was read.`);
      }
      return cards[what];
    },
    async go(address, patience, nextAt) {
      if (how.goRefuses) throw new Error(how.goRefuses);
      it.went.push(address);
      it.patienceTold.push(['go', patience]);
      /* **WHAT THE REAL BACKGROUND IS HANDED, and it is recorded because it is
       * the only thing that survives the page.** Everything else this stand-in
       * remembers would be lost with the page in front of a seller; this number
       * is the walk's whole memory. */
      it.handedOver.push(nextAt);
      /* A page that has been loaded again has nothing open on it. */
      it.menuOpen = false;
      it.shutSinceLastOpened = false;
    },
    async needs_signing_in() {
      /* **SIGNED OUT PART WAY THROUGH, which is a case that could not exist
       * before D200 and now can.** A walk spans several pages; the portal can
       * end the session between any two of them. */
      if (how.signedOutFromTurn !== undefined) return it.turns >= how.signedOutFromTurn;
      return Boolean(how.signedOut);
    },
    async overlays() {
      const after = how.coveredAfter;
      if (after !== undefined && it.stepsSeen < after) return [];
      if (how.covered || after !== undefined) {
        /* **THE REAL ONE, off his own Chrome: a promotion on a full-screen
         * backdrop.** The backdrop is what a click aimed at the page hits, and
         * it carries no words of its own -- the words are on the panel. */
        return [
          { width: 1280, height: 800, text: '', blocks: true },
          { width: 414, height: 330, text: 'Abhi Update Karein ! Participate Now', blocks: false },
        ];
      }
      /* **THE DOWNLOAD MENU THE RECIPE OPENS ITSELF**, measured on his own
       * payments page: a dialog, 232 x 196, nothing laid over anything. */
      if (how.ownMenu) {
        /* **MEASURED ON HIS OWN INVENTORY PAGE.** The "Bulk Stock Update" panel
         * the recipe opens sits on a backdrop the size of the whole window --
         * and the Download the recipe wants is inside it. */
        return [
          { width: 1600, height: 664, text: 'Bulk Stock Update Step 1 Download', blocks: true },
          { width: 280, height: 136, text: 'Bulk Stock Update Step 1 Download', blocks: false },
        ];
      }
      if (how.smallNotice) return [{ width: 250, height: 60, text: 'Saved', blocks: false }];
      return [];
    },
    async find(kind, what, exact, patience, near) {
      it.stepsSeen += 1;
      it.patienceTold.push(['find', patience]);
      /* **WHICH ROW IT WAS ASKED TO LOOK ON, kept.** This is what the whole of
       * the day-in-words fix comes to on the page: a lookup narrowed to a row
       * that either names the day the way the portal writes it, or names a row
       * no page has ever carried. A stand-in that dropped it would let the
       * placeholder cross unfilled with nothing anywhere looking wrong. */
      it.nearAsked.push(near);
      /* **AND EVERY WAY THE ROW COULD BE NAMED, FLAT.** A lookup is narrowed to
       * several spellings of one day now, and matches on any of them -- so a
       * check asking whether one spelling reached the page needs them apart. */
      it.rowsAsked.push(...(Array.isArray(near) ? near : [near]));
      it.whatHappened.push(`found ${what}`);
      if (how.findThrowsFor && what === how.findThrowsFor) throw new Error('the page was torn down while looking');
      /* **A PORTAL DRAWS ITSELF IN PIECES AND TAKES ITS TIME OVER IT** -- 10 to
       * 25 seconds was measured on his own Flipkart account. Every one of those
       * seconds is a moment the page's own scripts are running. */
      if (how.slowToDraw) await aMoment(how.slowToDraw);
      somethingElseOnThePage('while the page is drawing');
      /* **A CONTROL THAT IS NOT THERE UNTIL THE ONE IN FRONT OF IT HAS BEEN
       * PRESSED AGAIN.** Flipkart's date box toggles, so a press that arrives
       * while the sub-page is still drawing opens nothing at all -- and the step
       * after it waits out its whole patience at a page that will never change.
       * Told to, this stand-in behaves that way. */
      if (how.chipAfterPresses !== undefined && what === 'Chip') {
        return it.clicked.filter((one) => one === 'Box').length >= how.chipAfterPresses ? 1 : 0;
      }
      /* **A THING THAT APPEARS ONLY AFTER ANOTHER IS PRESSED (N018: Amazon's saved report appears in the list once its creation is pressed).** */
      if (how.appearsAfter && what in how.appearsAfter) return it.clicked.includes(how.appearsAfter[what]) ? 1 : 0;
      if (how.matches && what in how.matches) return how.matches[what];
      /* **A PROMOTION HIDES WHAT IS UNDERNEATH IT.** That is what makes a
       * covering worth reporting at all: the lookup fails, and the reason is
       * not that the button was renamed. A panel the recipe opened itself does
       * NOT hide anything -- it contains the very thing being looked for --
       * which is why `ownMenu` below leaves this alone. */
      const after = how.coveredAfter;
      const covered = how.covered || (after !== undefined && it.stepsSeen > after);
      if (covered) return 0;
      /* **THE FINISHED FILE IS NOT IN THE LIST YET, and this is the only way to
       * say so.** Meesho draws its list of finished exports as the download menu
       * OPENS, so the list only ever changes when the menu is shut and opened
       * again. With nothing reopening it, the row never appears at all. */
      /* **WORDS THAT ARE NOT ON THE PAGE RIGHT NOW** -- a banner that has gone,
       * or a row that is not listed. */
      if (how.notOnThePage && how.notOnThePage.includes(what)) return 0;
      /* **A BUTTON THE PORTAL DRAWS ONLY AFTER THE PAGE IS LOADED AGAIN (N036).** */
      if (how.appearsAfterAReload && how.appearsAfterAReload.includes(what) && it.went.length < 1) return 0;
      /* **A POP-UP THAT OPENED LATE HIDES IT UNTIL IT IS CLOSED**: the page-level close (the first) does not reveal it, the retry's close (the second) does. */
      if (how.hiddenUntilClosedTwice && how.hiddenUntilClosedTwice.includes(what) && (!how.closes || !how.closes.length || (it.closedPopUps || 0) < 2)) return 0;
      if (how.appearsAfterReopens !== undefined && what === 'Download') {
        return it.menuOpen && it.reopened >= how.appearsAfterReopens ? 1 : 0;
      }
      /* **A CONTROL THE PORTAL TAKES AWAY PART WAY THROUGH.** Told to, this one
       * takes the opener away the moment the menu is shut -- the one moment in
       * the whole walk when nothing is holding it open. */
      if (how.openerGoesWhenShut && what === 'Download Orders Data' && it.clickedAway) return 0;
      return 1;
    },
    async click(kind, what, exact, near, newestOfSeveral, alsoSaying, likeAMouse) {
      if (likeAMouse) it.pressedLikeAMouse = [...(it.pressedLikeAMouse || []), what];
      /* **EVERY PRESS ASKED FOR, AND A PRESS SOMETHING STANDS IN THE WAY OF (AJ7 proving).** `how.blockedClicks` presses are refused before they land. */
      it.clickTries = (it.clickTries || 0) + 1;
      (it.clickArgs = it.clickArgs || []).push([newestOfSeveral, Boolean(likeAMouse)]);
      if (how.blockedClicks && it.clickTries <= how.blockedClicks) throw new Error('something is in the way');
      /* **A CONTROL THAT IS NOT THERE CANNOT BE CLICKED, AND THE REAL DOOR
       * THROWS.** `driver.js` looks the thing up and refuses when nothing
       * matches. A stand-in that quietly accepted the click would let a walk
       * which never looked first look exactly like one that did. */
      if (how.openerGoesWhenShut && what === 'Download Orders Data' && it.clickedAway) {
        throw new Error("Nothing on the page matches 'Download Orders Data'.");
      }
      it.clicked.push(what);
      (it.clickedNear = it.clickedNear || []).push(near);
      it.whatHappened.push(`clicked ${what}`);
      /* **OPENING A SHUT MENU IS THE ONLY THING THAT REDRAWS ITS LIST.** Pressed
       * while it is already open this counts for nothing at all -- which is
       * exactly what a second press of the opener is worth if Meesho's opener
       * does not toggle. */
      if (!it.menuOpen) {
        it.menuOpen = true;
        if (it.shutSinceLastOpened) { it.reopened += 1; it.shutSinceLastOpened = false; }
      }
    },
    /* **TYPING (2026-09-15)**, recorded rather than counted. */
    async type_in(kind, what, exact, near, alsoSaying, words) {
      it.typed = [...(it.typed || []), words];
      it.whatHappened.push(`typed ${words}`);
    },
    /* **SHUTTING IT IS A CLICK WHERE NOTHING IS**, which is the reference's own
     * gesture (`content/meesho.js:865`, `document.body.click()`). */
    async click_away() {
      it.clickedAway += 1;
      it.whatHappened.push('clicked away');
      it.menuOpen = false;
      it.shutSinceLastOpened = true;
    },
    /* **NOTHING IS REALLY SLEPT FOR, AND THE NUMBER IS KEPT.** A stand-in that
     * really waited would put minutes into this file; one that forgot the number
     * would let a wait of nought seconds pass as a wait of thirty-five. */
    async wait(seconds) {
      it.waited.push(seconds);
      it.whatHappened.push(`waited ${seconds}`);
    },
    /* **WHICH CALENDAR IT IS STANDING IN FRONT OF IS RECORDED TOO.** Flipkart's
     * Reports Centre switches a day off two different ways and one of them shows
     * only in the cursor -- that portal's own habit, so the recipe carries it
     * and the door has to be told. A stand-in that dropped it would let a recipe
     * say so while the door never heard it, which is the exact shape of "the
     * comment said it and the code did not". */
    async pick_range(from, to, patience, alsoByTheCursor, chooseFirst, typedAs) {
      it.ranges.push([from, to]);
      it.exactTold.push([chooseFirst, typedAs]);
      it.cursorToldFor.push(alsoByTheCursor);
      it.patienceTold.push(['pick_range', patience]);
      /* **A DAY THE PORTAL HAS NOT BUILT, REFUSED THE WAY THE REAL DOOR REFUSES
       * IT** -- words, and the mark `driver.js` puts on them. */
      if (how.dayNotBuilt) {
        const notBuilt = new Error(`${to} is on the calendar but the portal has it switched off.`);
        notBuilt.dayNotAvailable = true;
        throw notBuilt;
      }
    },
    async take_file(patience) {
      it.tookFile += 1;
      it.patienceTold.push(['take_file', patience]);
      it.whatHappened.push('took the file');
      /* **THE PLATFORM'S OWN SERVER IS BEING WAITED ON HERE.** The click has
       * gone; the page is posting to Meesho and will build the file when the
       * answer comes back. On a slow morning that is not instant, and this is
       * the gap a fix with a clock in it would fail inside. */
      if (how.slowToBuildTheFile) await aMoment(how.slowToBuildTheFile);
      /* **WHOEVER GOT THERE FIRST IS WHAT ARRIVES.** `content.js` takes the
       * first message it accepts and the catcher is spent on the first file it
       * sees -- so a file somebody else built displaces the genuine one, which is
       * the whole of the harm. */
      if (it.theCatcher.caught) return it.theCatcher.caught;
      if (how.theFileIsBuiltInThePage) {
        /* **THE ONLY PLACE THESE BYTES EVER EXIST IS INSIDE THE PAGE**, so
         * nothing arrives at all unless the catcher was armed for them. Without
         * this, a change that stopped arming altogether would look like a fix. */
        if (!it.theCatcher.armedFor) return null;
        it.theCatcher.armedFor = null;
      }
      if (how.builtInPage) return null;
      if (how.emptyFile) return new Uint8Array(0);
      /* **THE PORTAL ANSWERING A FILE ADDRESS WITH ITS SIGN-IN PAGE.** It is a
       * file, it has a size, and everything downstream believes the day
       * arrived -- `doors.js` calls it the worst possible outcome. */
      if (how.signInPage) {
        return new TextEncoder().encode('<!doctype html><html><body>Sign in');
      }
      return how.bytes || new Uint8Array([1, 2, 3, 4, 5]);
    },
    /* **THE WALK-ONLY QUESTION (2026-09-14).** Answered only when a check says
     * where the matches sit; otherwise it answers nothing, which is what a real
     * door with no matches to describe answers. */
    /* **THE WORDS OF THE ROW EACH MATCHING CONTROL SITS IN (N018): the walk-only question the settlements walk asks.** `how.rows` is what the page lists, in page order. */
    async row_texts() {
      it.whatHappened.push('read the rows');
      return how.rows || [];
    },
    /* **THE NEW-ROW QUESTIONS (R1200).** `how.rowsNow` is what the list shows when the collect looks; a row is new when it is not cancelled out by an equal row in `before`. */
    async rows_listed() {
      if (how.rowsRefuse) throw new Error(how.rowsRefuse);
      it.whatHappened.push('read the rows');
      return how.rows || [];
    },
    async new_rows(what1, what2, exact, patience, alsoSaying, before) {
      it.whatHappened.push('looked for new rows');
      if (how.newRowsHiddenUntilClosed && !(it.closedPopUps > 0)) { it.newRows = []; return 0; }
      const unused = [...before];
      it.newRows = (how.rowsNow || how.rows || []).filter((row) => {
        const at = unused.indexOf(row);
        if (at === -1) return true;
        unused.splice(at, 1);
        return false;
      });
      return it.newRows.length;
    },
    async click_the_new_row(what1, what2, exact, alsoSaying, before) {
      it.newRowTries = (it.newRowTries || 0) + 1;
      if (how.blockedNewRowPresses && it.newRowTries <= how.blockedNewRowPresses) throw new Error('something is in the way');
      it.whatHappened.push('pressed the new row');
      it.pressedNewRow = (it.pressedNewRow || 0) + 1;
      it.clicked.push('the new row');
    },
    async where_they_sit() {
      return how.whereTheySit || [];
    },
    /* **THE BANNERS THE PAGE SHOWED, AND THE POP-UPS SHUT (2026-09-14).** */
    async banners_seen() {
      return how.banners || [];
    },
    async close_pop_ups() {
      it.closedPopUps = (it.closedPopUps || 0) + 1;
      if (how.closeRefusesAfter !== undefined && it.closedPopUps > how.closeRefusesAfter) throw new Error('boom');
      return how.closes || [];
    },
    async page_text() {
      return how.page || 'Welcome back   Manage and grow your business';
    },
  };
  return it;
}

/**
 * Walk a report the way the extension really walks one: in TURNS.
 *
 * **THIS IS NOT A CONVENIENCE, IT IS THE STAND-IN BEING HONEST (D200).** A walk
 * no longer runs to the end inside one page. Going somewhere destroys the page
 * that asked, so the walk hands back "carrying on, from step N", and the page
 * Chrome draws next starts again at N. A harness that called the walk once and
 * expected an outcome would be testing a product that does not exist -- and
 * would have gone green on the very fault that killed three walks on his own
 * panel.
 *
 * So this loop IS `content.js` and the background, in miniature: the number is
 * the only thing carried across, a fresh walk is built each turn, and nothing
 * the previous turn held survives.
 */
/** Every pause the walk took, in the order it took them. Written down instead
 *  of slept: see the `pause` handed in below. */
const PACED = [];

function aWalk(portal, book = BOOK) {
  return async (reportId, day, rest = {}) => {
    let startAt = 0;
    for (let turn = 0; turn < 40; turn += 1) {
      portal.turns += 1;
      /* **BUILT AGAIN EVERY TURN, exactly as the page half is.** Sharing one
       * walk across turns would let a variable carry state that a real page
       * loses, which is the kindness that hides this whole class of fault. */
      /* **THE CATCHER IS ARMED AT THE START OF THE TURN, WHICH IS WHERE
       * `content.js` ARMS IT TODAY** -- `takeATurn` sends `arm-the-catcher`
       * before the first step runs. It is here rather than inside the walk
       * because that is where the product puts it, and a harness that put it
       * somewhere kinder would be testing a product that does not exist. */
      // eslint-disable-next-line no-await-in-loop
      await portal.armTheCatcher();
      const walking = theWalk({
        door: portal.door, book, say: (line) => SAID.push(line), putTheFile: portal.putTheFile, whatIsHeld: portal.whatIsHeld,
        armTheCatcher: portal.armTheCatcher,
        addToTheList: portal.addToTheList,
        sweepTheAds: portal.sweepTheAds,
        keepTheCampaigns: portal.keepTheCampaigns,
        theCampaigns: portal.theCampaigns,
        readTheKeywords: portal.readTheKeywords,
        readTheTable: portal.readTheTable,
        /* **THE PACING IS WRITTEN DOWN RATHER THAN SLEPT.** A walk paces itself
         * like a person now -- a few seconds on landing, about a second between
         * actions -- and a harness that really slept would turn 252 checks into
         * a quarter of an hour of nothing. **The numbers are still asserted**,
         * further down, off this very list. */
        pause: (ms) => { PACED.push({ reportId, turn, ms }); },
      });
      let answer;
      try {
        // eslint-disable-next-line no-await-in-loop
        answer = await walking(reportId, day, { panel: PANEL, startAt, ...rest });
      } catch (wrong) {
        if (wrong instanceof NeedsSigningIn) throw wrong;
        THREW.push(`${reportId}: ${wrong && wrong.message}`);
        return NOTHING;
      }
      if (!hasNotFinished(answer)) return answer;
      startAt = answer.at;
    }
    THREW.push(`${reportId}: it kept carrying on and never finished`);
    return NOTHING;
  };
}

/* ----------------------------------------- the four words, and the answer */

/* **THE SAME FOUR WORDS THE PYTHON DOOR ANSWERS.** A fifth spelling of "it
 * worked" is a report the runner cannot read, and that is the whole of D100:
 * one report list, one log, one board, the door a detail underneath. */
check('a report that came back is "landed"', LANDED === 'landed');
check('one still being built is "still-waiting"', STILL_WAITING === 'still-waiting');
check('one that went wrong is "failed"', FAILED === 'failed');
check('and there being nothing to fetch is spelt as the Python spells it',
  NOTHING_TO_FETCH === 'nothing-to-fetch');
check('and every failure has its own name rather than one shared one',
  new Set([FOUND_NOTHING, FOUND_SEVERAL, COVERED_UP, BUILT_IN_THE_PAGE]).size === 4);

/* --------------------------------------------------------- the small parts */

check('a step that is not a step is refused',
  whyStepIsRefused('go somewhere') === 'That is not a step.');
/* **NOTHING AT ALL IS ASKED ABOUT FIRST**, or reading what it says to do falls
 * over and the failure is a crash rather than a refusal naming the recipe. */
check('and nothing at all is refused rather than falling over',
  whyStepIsRefused(null) === 'That is not a step.');
check('a kind nobody knows is refused', whyStepIsRefused(step({ do: 'teleport' })) !== null);
check('going nowhere is refused', whyStepIsRefused(step({ do: 'go', address: '' })) !== null);
check('a click with nothing to look for is refused',
  whyStepIsRefused(step({ do: 'click' })) !== null);
check('so is a wait with nothing to look for',
  whyStepIsRefused(step({ do: 'wait-for' })) !== null);
check('a way of finding something with no words is refused',
  whyStepIsRefused(step({ do: 'click', find: { how: 'role', what: '' } })) !== null);
check('a step that waits no time at all is refused',
  whyStepIsRefused(step({ do: 'go', address: 'x', patience: 0 })) !== null);
/* **NOT DECORATION.** Without it a failure can only say what could not be found. */
check('a step that does not say what it is for is refused',
  whyStepIsRefused({ do: 'go', address: 'x', patience: 5, why: '' }) !== null);
check('a good step is not refused',
  whyStepIsRefused(step({ do: 'go', address: 'x' })) === null);
/* **A STEP THAT ONLY WAITS, AND WHY IT IS NOT A WAIT-FOR.** Meesho builds an
 * orders export on its own servers and the page shows nothing at all while it
 * happens, so there is nothing to look at -- only time to pass. Written with
 * something to look for, a wait would pass its time and never look at it, and
 * the recipe would read as though it had waited FOR that thing. */
check('a step that only waits is not refused for having nothing to look for',
  whyStepIsRefused(step({ do: 'wait', patience: 35 })) === null);
check('but one that names something to look for is refused',
  whyStepIsRefused(step({ do: 'wait', patience: 35, find: find('Download') })) !== null);
check('and the reason sends whoever wrote it to the step that does look',
  String(whyStepIsRefused(step({ do: 'wait', patience: 35, find: find('D') }))).includes('wait-for'));
/* **SHUTTING SOMETHING AND OPENING IT AGAIN BETWEEN LOOKS.** The same rules the
 * Python holds, because a recipe reaching the extension has already left the
 * place those were checked. */
const reopening = (rest = {}) => step({
  do: 'take-file', find: find('Download'),
  lookAgain: { by: find('Download Orders Data'), times: 6, after: 30, ...rest },
});
check('a take-file step may say what to shut and open again',
  whyStepIsRefused(reopening()) === null);
check('but nothing else may',
  whyStepIsRefused(step({
    do: 'click', find: find('x'), lookAgain: { by: find('y'), times: 6, after: 30 },
  })) !== null);
check('it has to say what to shut and open again',
  whyStepIsRefused(reopening({ by: find('') })) !== null);
check('looking again no times at all is refused',
  whyStepIsRefused(reopening({ times: 0 })) !== null);
/* **NOUGHT SECONDS SHUT IS A MENU THAT WAS NEVER SHUT.** It would be opened
 * again on the same list it was closed on, every time. */
check('and so is shutting it for no time at all',
  whyStepIsRefused(reopening({ after: 0 })) !== null);

check('a page with nothing over it is clear', whatIsCovering([]) === null);
check('and no list at all is clear', whatIsCovering(null) === null);
check('a small notice is ordinary furniture',
  whatIsCovering([{ width: 250, height: 80, text: 'Saved', blocks: false }]) === null);
check('a wide but shallow banner is too',
  whatIsCovering([{ width: 1200, height: 60, text: 'Upcoming Policy Update', blocks: false }]) === null);
check('but something laid over the whole page is',
  whatIsCovering([{ width: 1280, height: 800, text: 'Abhi Update Karein', blocks: true }])
  === 'Abhi Update Karein');
/* **A BACKDROP CARRIES NO WORDS.** They are on the panel sitting on it, and
 * without them a failure cannot say WHICH promotion it was. */
check('and when the thing in the way says nothing, the words come from what sits on it',
  whatIsCovering([
    { width: 1280, height: 800, text: '', blocks: true },
    { width: 414, height: 330, text: 'Abhi Update Karein', blocks: false },
  ]) === 'Abhi Update Karein');
/* **THE NEAR-MISS.** Judged by size these were four pixels apart. */
check('a menu the door opened itself is not something covering the page',
  whatIsCovering([{ width: 232, height: 196, text: 'GST Report', blocks: false }]) === null);
check('and neither is a big dialog that is not laid over anything',
  whatIsCovering([{ width: 600, height: 400, text: 'big but in the flow', blocks: false }]) === null);

check('the page is kept as one line of words',
  capture('  Payments \n   settled ') === 'Payments settled');
check('and a very long page is cut to what a log can hold',
  capture('x'.repeat(2500)).length === 1500);
check('and nothing at all is kept as nothing', capture(null) === '');

check('a two-day range ends on the day being fetched',
  daysBefore('2026-08-26', 1) === '2026-08-25');
check('and a one-day range is the day itself', daysBefore('2026-08-26', 0) === '2026-08-26');
check('and it steps back over the end of a month',
  daysBefore('2026-08-01', 1) === '2026-07-31');
/* **AND ASKED TO STEP BACK BY NOTHING AT ALL, IT ANSWERS THE DAY.** Left to work
 * it out, "nothing" is not a number and the answer comes back as the words
 * "Invalid Date" -- a date the platform would simply refuse, silently. */
check('asked to step back by nothing at all, it answers the day itself',
  daysBefore('2026-08-26', undefined) === '2026-08-26');

/* ------------------------- the day that is asked for, not pressed or downloaded */

{
  /* **THREE REPORTS' FILES OUT OF ONE PAIR OF CALLS.** Asking Meesho for the same
   * campaign three times to write three files would be three times the load on
   * somebody else's server for the same answer. */
  const portal = aPortal({ swept: { lookedAt: 9, running: 3, files: [
    { reportId: 'me_ads', text: 'Date\n1' },
    { reportId: 'me_ads_summary', text: 'Date\n22' },
    { reportId: 'me_ads_catalog', text: 'Date\n333' },
  ] } });
  /* Yesterday, the day a sync is normally for: the lifetime master belongs to it (AS9 1c). */
  const YDAY = daysBefore(theDayOfTheRun(), 1);
  const got = await aWalk(portal)('me_ads', YDAY);
  check('a sweep that found something lands', got.state === LANDED);
  check('and all three files went away, each under its own report',
    portal.putAway.map((one) => one.reportId).join(',')
      === 'me_ads,me_ads_summary,me_ads_catalog');
  /* **EACH UNDER ITS OWN REPORT'S NAME, NOT THREE COPIES OF ONE NAME.** Named by
   * the report that swept, all three would land in one folder and two reports
   * would be empty for ever. */
  check('and each is named for the report it belongs to',
    portal.putAway.map((one) => one.fileName).join(',')
      === `meesho_me_ads_${YDAY}.csv,meesho_me_ads_summary_${YDAY}.csv,`
        + `meesho_me_ads_catalog_${YDAY}.csv`);
  check('and the answer counts every byte of all three',
    got.size === portal.putAway.reduce((all, one) => all + one.size, 0));
  check('and says how many campaigns were running out of how many',
    got.say.includes('3 of 9 campaigns were running'));
  check('the sweep was told which day to ask about', portal.sweeps[0].dataDate === YDAY);
  /* **AS9 1c: AN OLDER DAY GETS ITS BY-DAY FILES ONLY**, never today's lifetime totals under that day's name. */
  const back = aPortal({ swept: { lookedAt: 9, running: 3, files: [
    { reportId: 'me_ads', text: 'Date\n1' }, { reportId: 'me_ads_summary', text: 'Date\n22' }, { reportId: 'me_ads_catalog', text: 'Date\n333' },
  ] } });
  const old = await aWalk(back)('me_ads', DAY);
  check('a past day lands only the by-day summary and catalogue files',
    old.state === LANDED && back.putAway.map((one) => one.reportId).join(',') === 'me_ads_summary,me_ads_catalog');
  /* AS9b review: a past day whose sweep gave only the lifetime master has nothing to file, and says so instead of throwing. */
  const onlyMaster = aPortal({ swept: { lookedAt: 9, running: 3, files: [{ reportId: 'me_ads', text: 'Date\n1' }] } });
  const bare = await aWalk(onlyMaster)('me_ads', DAY);
  check('a past day with only the lifetime master files nothing and says so', bare.state === NOTHING_TO_FETCH && onlyMaster.putAway.length === 0
    && String(bare.say).includes('lifetime') && String(bare.say).includes(DAY));
}

{
  /* **HIS OWN CASE TODAY: 37 campaigns and not one running.** His ruling was to
   * collect only the ones that are running, told plainly what that means.
   *
   * **THE REFERENCE REPORTS THE JOB DONE AND WRITES NOTHING**, so a seller sees
   * an empty folder and a clean night -- the exact shape of fault this product
   * exists against. This is the fourth word: there was nothing to fetch, and why. */
  const portal = aPortal();
  const got = await aWalk(portal)('me_ads', DAY);
  check('no campaign running is "nothing to fetch", not a success and not a failure',
    got.state === NOTHING_TO_FETCH);
  check('and nothing at all was put in the Drive', portal.putAway.length === 0);
  check('and it says how many there were and why none of them counted',
    got.say.includes('No ad campaign ran on')
      && got.say.includes('none of the 37 campaigns') && got.say.includes('not a failed fetch'));
}

{
  const portal = aPortal({ sweepRefuses: 'Meesho answered 503' });
  const got = await aWalk(portal)('me_ads', DAY);
  check("a sweep that went wrong is this report's failure, not a crash",
    got.state === FAILED && got.say.includes('Meesho answered 503'));
  check('and it names the step it was doing',
    got.say.includes('asking for every campaign'));
  check('and what the page really was travels with it', got.pageWas.length > 0);
}

{
  /* **A WALK BUILT WITH NO WAY OF SWEEPING REFUSES THAT STEP BY NAME, rather
   * than every walk refusing to be built.** Only one recipe in the book sweeps. */
  const portal = aPortal();
  const walking = theWalk({
    door: portal.door, book: BOOK, say: () => {}, putTheFile: portal.putTheFile,
    armTheCatcher: portal.armTheCatcher, addToTheList: portal.addToTheList, pause: () => {},
  });
  const first = await walking('me_ads', DAY, { panel: PANEL });
  const got = await walking('me_ads', DAY, { panel: PANEL, startAt: first.at });
  check('a walk with no way of sweeping fails that report and says so',
    got.state === FAILED && got.say.includes('no way of reaching them'));
  /* **AND AN ORDINARY REPORT IS UNTOUCHED BY THAT.** A walk that refused to be
   * built at all would take every other report down with the one that sweeps. */
  const ordinary = await aWalk(aPortal())('me_orders', DAY);
  check('while a report that presses buttons is unaffected', ordinary.state === LANDED);
}

/* --------------------------- N018: a table read with no row for the day is NOTHING TO FETCH; a table never drawn is a FAILURE
 * **THE SAME THREE CASES THE PYTHON DOOR'S OWN CHECKS MAKE** (`browser_door_checks.py`), side by side: Amazon publishes a settlement statement weekly, so on six days in seven
 * the table is drawn and no row ends on the day (Control's ruling, 26 Oct 2026). */
{
  const statements = {
    recipes: {
      me_orders: {
        readyInMinutes: 0,
        toAsk: [],
        toTake: [
          step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/statements', why: 'opening the statements' }),
          step({ do: 'wait-for', find: find('Statement Period', { called: 'the statements table' }), patience: 45,
            why: 'waiting for the statements table to draw' }),
          step({ do: 'take-file', find: find('Download Flat File V2'), patience: 5,
            noRowIsNothingToFetch: 'No statement ended on that day, so there is nothing to fetch.',
            why: 'taking the statement that ended on the day' }),
        ],
      },
    },
    whatItMeans: BOOK.whatItMeans,
    daysInWords: BOOK.daysInWords,
    fileNames: BOOK.fileNames,
  };
  const none = await aWalk(aPortal({ matches: { 'Download Flat File V2': 0 } }), statements)('me_orders', DAY);
  check('a table that was drawn and has no row for the day is NOTHING TO FETCH, not a failure',
    none.state === NOTHING_TO_FETCH && none.say.includes('No statement ended on that day'));
  const never = await aWalk(aPortal({ matches: { 'Statement Period': 0, 'Download Flat File V2': 0 } }), statements)('me_orders', DAY);
  check('but a table that was never drawn stays a FAILURE, even though the row is missing too', never.state === FAILED);
  const there = await aWalk(aPortal(), statements)('me_orders', DAY);
  check('and with the row there the file is taken as before', there.state === LANDED);
}

/* --------------------------- N018: A STEP THAT IS DONE ONLY WHEN SOMETHING IS NOT THERE (his word D728: AutoSync creates the saved ads report the first time it is missing, and never again)
 * **THE CHECK IS ASKED OF THE PAGE AT THE MOMENT OF THE STEP**, so a thing the walk has just made counts as there for every step after it, and a page that already has it never has it made twice. */
{
  const onlyIfNotThere = {
    recipes: {
      me_orders: {
        readyInMinutes: 0,
        toAsk: [],
        toTake: [
          step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/reports', why: 'opening the list' }),
          step({ do: 'wait-for', find: find('Create report'), patience: 30, why: 'waiting for the list' }),
          step({ do: 'click', find: find('Create it'), onlyIfAbsent: find('Saved row'), why: 'creating the saved report, once' }),
          step({ do: 'click', find: find('Run'), why: 'running it' }),
          step({ do: 'take-file', find: find('Download'), patience: 30, why: 'taking the file' }),
        ],
      },
    },
    whatItMeans: BOOK.whatItMeans,
    daysInWords: BOOK.daysInWords,
    fileNames: BOOK.fileNames,
  };
  const missing = aPortal({ appearsAfter: { 'Saved row': 'Create it' } });
  const gotMissing = await aWalk(missing, onlyIfNotThere)('me_orders', DAY);
  check('MISSING -> CREATED ONCE: with the saved row not on the page the creating step is pressed, and the walk goes on to run it',
    gotMissing.state === LANDED && missing.clicked.filter((one) => one === 'Create it').length === 1 && missing.clicked.includes('Run'));
  const again = aPortal({ appearsAfter: { 'Saved row': 'Create it' } });
  again.clicked.push('Create it');
  const gotAgain = await aWalk(again, onlyIfNotThere)('me_orders', DAY);
  check('PRESENT -> NOT CREATED AGAIN: with the saved row already there the creating step is not pressed, said, and the walk still runs it',
    gotAgain.state === LANDED && again.clicked.filter((one) => one === 'Create it').length === 1 && again.clicked.includes('Run')
    && SAID.some((line) => line.includes('creating the saved report, once') && line.includes('already there')));
  const twice = aPortal({ appearsAfter: { 'Saved row': 'Create it' } });
  await aWalk(twice, onlyIfNotThere)('me_orders', DAY);
  await aWalk(twice, onlyIfNotThere)('me_orders', DAY);
  check('NOTHING IS CREATED TWICE: two walks on one portal press the creating step once between them', twice.clicked.filter((one) => one === 'Create it').length === 1);
  /* **A LOOK THAT ERRORS IS NOT "ABSENT"** (the Opus review, 26 Oct 2026): a page torn down mid-look would have been read as a missing report and a SECOND saved report made, after which every later day is refused. */
  const torn = aPortal({ appearsAfter: { 'Saved row': 'Create it' }, findThrowsFor: 'Saved row' });
  const gotTorn = await aWalk(torn, onlyIfNotThere)('me_orders', DAY);
  check('A LOOK THAT FAILS IS A FAILURE, never "not there": nothing is created and the walk says why',
    gotTorn.state === FAILED && !torn.clicked.includes('Create it'));
  check('and what it says is the step, the thing looked for, what went wrong, and that nothing was done rather than risk doing it twice; with the page the walk saw',
    gotTorn.say.includes('looking for Saved row failed (the page was torn down while looking)') && gotTorn.say.includes('rather than risk doing it twice') && gotTorn.pageWas.length > 0);
  /* **AND THE FIRST LOOK, on the list a step has just opened, WAITS FOR THE LIST** rather than taking three seconds of an empty page for a missing report. */
  const opening = {
    recipes: { me_orders: { readyInMinutes: 0, toAsk: [], toTake: [
      step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/new', patience: 60, onlyIfAbsent: find('Saved row'), why: 'creating: opening the form' }),
      step({ do: 'take-file', find: find('Download'), patience: 30, why: 'taking the file' }),
    ] } },
    whatItMeans: BOOK.whatItMeans, daysInWords: BOOK.daysInWords, fileNames: BOOK.fileNames,
  };
  const waiting = aPortal();
  await aWalk(waiting, opening)('me_orders', DAY);
  check('the look at the start of a creating run waits up to twenty seconds, and the looks after it on the form take three',
    waiting.patienceTold.some(([kind, seconds]) => kind === 'find' && seconds === 20));
  const refusedStep = whyStepIsRefused(step({ do: 'click', find: find('x'), onlyIfAbsent: { how: 'role' } }));
  check('a condition with nothing to look for is refused in words, a recipe fault', typeof refusedStep === 'string' && refusedStep.includes('only when'));
  check('and so is one that names what to look for but not how',
    String(whyStepIsRefused(step({ do: 'click', find: find('x'), onlyIfAbsent: { what: 'x' } }))).includes('only when'));
  check('while one that says both is let through', whyStepIsRefused(step({ do: 'click', find: find('x'), onlyIfAbsent: { how: 'role', what: 'x' } })) === null);
  check('EVERY STEP THAT LOOKS FOR SOMETHING IS REFUSED WITHOUT SAYING WHAT, one by one',
    ['click', 'wait-for', 'read-number', 'type-in', 'take-every-new'].every((kind) => String(whyStepIsRefused(step({ do: kind }))).includes('has to say what to look for')));
}

/* --------------------------- N018: a step that reads a PERCENTAGE says so to the door; one that does not says nothing */
{
  const health = {
    recipes: {
      me_views: {
        readyInMinutes: 0,
        toAsk: [],
        toTake: [
          step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/health', why: 'opening the dashboard' }),
          step({ do: 'wait-for', find: find('Views'), patience: 60, why: 'waiting for the cards' }),
          step({ do: 'read-number', find: find('Views', { called: 'Account Health Rating' }), reads: '', patience: 30, why: 'reading the rating' }),
          step({ do: 'read-number', find: find('Orders', { called: 'Late Dispatch Rate' }), reads: 'percent', patience: 30, why: 'reading the late dispatch rate' }),
          step({ do: 'add-to-the-list', patience: 30, why: 'writing the day as its own file' }),
        ],
      },
    },
    whatItMeans: BOOK.whatItMeans,
    daysInWords: BOOK.daysInWords,
    fileNames: BOOK.fileNames,
  };
  const portal = aPortal({ cards: { Views: 187, Orders: 1.4 } });
  const got = await aWalk(portal, health)('me_views', DAY);
  check('a step that reads a percentage asks the door for one, and a plain step asks for nothing special',
    got.state === LANDED && portal.numbersRead.length === 2 && portal.numbersRead[0].reads === '' && portal.numbersRead[1].reads === 'percent');
  check('and both figures reach the day\'s row under the names the recipe gives them',
    portal.rowsAdded.length === 1 && portal.rowsAdded[0].header === 'Date,Account Health Rating,Late Dispatch Rate' && portal.rowsAdded[0].row.endsWith(',187,1.4'));
}

/* --------------------------- R1200: ONLY A ROW THAT APPEARED AFTER THE REQUEST (Control's answer of 23 Dec 2026)
 * **A ROW IS NEVER PICKED BY ITS DAY ALONE, because last night's file shows the same days.** The rows already listed are read just before the press and handed back with the asking answer; the collect takes only a finished row
 * that was not among them, and two new rows at once is a stop that says so. */
{
  const ORDERS = {
    recipes: {
      me_orders: {
        readyInMinutes: 2,
        toAsk: [
          step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/orders', why: 'opening the orders page' }),
          step({ do: 'note-the-rows', find: find('Download', { alsoSaying: 'Last Updated Date' }), patience: 10, why: 'reading the rows already listed' }),
          step({ do: 'click', find: find('Request'), why: 'asking for the orders' }),
        ],
        toTake: [
          step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/orders', why: 'coming back to the orders' }),
          step({ do: 'take-the-new-row', find: find('Download', { alsoSaying: 'Last Updated Date' }), patience: 30, why: 'taking the row that appeared after asking' }),
        ],
      },
    },
    whatItMeans: BOOK.whatItMeans,
    daysInWords: BOOK.daysInWords,
    fileNames: BOOK.fileNames,
  };
  const LAST_NIGHT = 'Last Updated Date 01/01/2026 - 01/30/2026 Ready Download';
  const THIS_RUN = 'Last Updated Date 01/01/2026 - 01/30/2026 Ready Download (made now)';
  const asked = aPortal({ rows: [LAST_NIGHT] });
  const gotAsk = await aWalk(asked, ORDERS)('me_orders', DAY);
  check('the asking turn reads the finished rows before pressing Request and hands them back with the answer',
    gotAsk.state === 'still-waiting' && JSON.stringify(gotAsk.rowsBefore) === JSON.stringify([LAST_NIGHT])
    && asked.whatHappened.indexOf('read the rows') !== -1 && asked.clicked.includes('Request')
    && asked.whatHappened.indexOf('read the rows') < asked.whatHappened.indexOf('clicked Request'));
  const old = aPortal({ rows: [LAST_NIGHT], rowsNow: [LAST_NIGHT], patience: 1 });
  const gotOld = await aWalk(old, ORDERS)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [LAST_NIGHT] });
  check("LAST NIGHT'S FILE ALREADY ON THE LIST PICKS NOTHING: no new row means nothing is pressed and no file is taken",
    gotOld.state === FAILED && old.pressedNewRow === undefined && old.tookFile === 0);
  const fresh = aPortal({ rows: [LAST_NIGHT], rowsNow: [LAST_NIGHT, THIS_RUN] });
  const gotFresh = await aWalk(fresh, ORDERS)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [LAST_NIGHT] });
  check('ONE NEW ROW: only it is pressed, and its file is taken',
    gotFresh.state === LANDED && fresh.pressedNewRow === 1 && fresh.tookFile === 1 && fresh.putAway.length === 1);
  const twins = aPortal({ rowsNow: [LAST_NIGHT, LAST_NIGHT] });
  const gotTwins = await aWalk(twins, ORDERS)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [LAST_NIGHT] });
  check('a row equal to one that was already listed counts once: the second equal row is the new one',
    gotTwins.state === LANDED && twins.pressedNewRow === 1);
  const two = aPortal({ rowsNow: [LAST_NIGHT, THIS_RUN, `${THIS_RUN} 2`] });
  const gotTwo = await aWalk(two, ORDERS)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [LAST_NIGHT] });
  check('TWO NEW ROWS AT ONCE: it stops, says so, and presses and takes nothing',
    gotTwo.state === FAILED && gotTwo.listStop === true && gotTwo.say.includes('2 new rows') && two.pressedNewRow === undefined && two.tookFile === 0);
  const noList = aPortal({ rowsNow: [LAST_NIGHT, THIS_RUN] });
  const gotNoList = await aWalk(noList, ORDERS)('me_orders', DAY, { askedAlready: DAY });
  check('with no list kept from before the request it refuses, because any row could be last night\'s file',
    gotNoList.state === FAILED && gotNoList.listStop === true && gotNoList.say.includes('not held') && noList.pressedNewRow === undefined && noList.tookFile === 0);
  check('a step that notes or takes the new row has to say what to look for',
    ['note-the-rows', 'take-the-new-row'].every((kind) => String(whyStepIsRefused(step({ do: kind }))).includes('has to say what to look for')));
}

/* --------------------------- N018: EVERY CLOSED STATEMENT THE DRIVE DOES NOT ALREADY HOLD (Control's ruling of 26 Oct 2026)
 * **AMAZON'S WEEKLY SETTLEMENT STATEMENTS.** The walk asks the page for the words of every row that has a Download, files each under the day its period ENDED, skips what the Drive already holds, and takes each of
 * the rest in turn -- so a week closed late or a missed run is picked up next time. It is taken by the row's own period words, never by a day. */
{
  const statements = {
    recipes: {
      me_orders: {
        readyInMinutes: 0,
        toAsk: [],
        toTake: [
          step({ do: 'go', address: 'https://supplier.example.invalid/panel/{panel}/statements', why: 'opening the statements' }),
          step({ do: 'wait-for', find: find('Statement Period', { called: 'the statements table' }), patience: 45, why: 'waiting for the table to draw' }),
          step({ do: 'take-every-new', find: find('Download Flat File V2'), patience: 20,
            noRowIsNothingToFetch: 'No closed settlement statement is new, so there is nothing to fetch.',
            why: 'taking every closed statement the Drive does not hold' }),
        ],
      },
    },
    whatItMeans: BOOK.whatItMeans,
    daysInWords: BOOK.daysInWords,
    fileNames: BOOK.fileNames,
  };
  const ROW_20 = '13/10/2026 – 20/10/2026 View summary ₹6,491.00 Download Flat File V2';
  const ROW_13 = '6/10/2026 – 13/10/2026 View summary ₹4,781.80 Download Flat File V2';
  const one = aPortal({ rows: [ROW_20, ROW_13], held: [`meesho_me_orders_2026-10-13.csv`] });
  const gotOne = await aWalk(one, statements)('me_orders', DAY);
  check('ONE NEW: the statement the Drive does not hold is taken, filed under the day it ENDED, pressed by its own period words',
    gotOne.state === LANDED && one.putAway.length === 1 && one.putAway[0].fileName === 'meesho_me_orders_2026-10-20.csv'
    && one.clickedNear.length === 1 && JSON.stringify(one.clickedNear[0]) === JSON.stringify(['13/10/2026 – 20/10/2026']));
  check('and the one already held is neither pressed nor put again', one.tookFile === 1 && !one.putAway.some((f) => f.fileName.endsWith('2026-10-13.csv')));
  const two = aPortal({ rows: [ROW_20, ROW_13], held: [] });
  const gotTwo = await aWalk(two, statements)('me_orders', DAY);
  check('TWO NEW: both are taken, in the order the page lists them, each under its own end day',
    gotTwo.state === LANDED && two.putAway.map((f) => f.fileName).join() === 'meesho_me_orders_2026-10-20.csv,meesho_me_orders_2026-10-13.csv' && two.tookFile === 2);
  check('and the answer names both files', gotTwo.say.includes('2026-10-20') && gotTwo.say.includes('2026-10-13'));
  const none = aPortal({ rows: [ROW_20, ROW_13], held: ['meesho_me_orders_2026-10-20.csv', 'meesho_me_orders_2026-10-13.csv'] });
  const gotNone = await aWalk(none, statements)('me_orders', DAY);
  check('NONE NEW: nothing is pressed or put, and it is NOTHING TO FETCH in the recipe\'s own words, not a failure',
    gotNone.state === NOTHING_TO_FETCH && gotNone.say.includes('nothing to fetch') && none.putAway.length === 0 && none.tookFile === 0 && none.clicked.length === 0);
  const open = aPortal({ rows: ['20/10/2026 – Present Download Flat File V2', ROW_20], held: [] });
  const gotOpen = await aWalk(open, statements)('me_orders', DAY);
  check('ONE STILL OPEN (a row with no closed period): it is skipped and SAID, and the closed one is still taken',
    gotOpen.state === LANDED && open.putAway.length === 1 && open.putAway[0].fileName === 'meesho_me_orders_2026-10-20.csv'
    && SAID.some((line) => line.includes('Present')));
  const blind = aPortal({ rows: [ROW_20], noWayOfAsking: true });
  const gotBlind = await aWalk(blind, statements)('me_orders', DAY);
  check('a walk with no way of asking what the Drive holds FAILS in words rather than taking everything again',
    gotBlind.state === FAILED && gotBlind.say.includes('holds') && blind.putAway.length === 0);
  const noRows = aPortal({ rows: [], held: [] });
  const gotNoRows = await aWalk(noRows, statements)('me_orders', DAY);
  check('but a page with NO Download control at all is a FAILURE, not "nothing new": rows drawing late or a renamed control would otherwise read as nothing to fetch every week (the Opus review, 26 Oct 2026)',
    gotNoRows.state === FAILED && gotNoRows.say.includes('Download Flat File V2'));
  const blank = aPortal({ rows: ['20/10/2026 – Present Download Flat File V2'], held: [] });
  const gotBlank = await aWalk(blank, statements)('me_orders', DAY);
  check('while rows that are all still open (no closed period) ARE nothing to fetch', gotBlank.state === NOTHING_TO_FETCH && blank.putAway.length === 0);
const odd = aPortal({ rows: ['Oct 13 to Oct 20 Download Flat File V2', ROW_20], held: [] });  const gotOdd = await aWalk(odd, statements)('me_orders', DAY);  check('A ROW WITH A DOWNLOAD BUT NEITHER A PERIOD NOR "Present" IS A FAILURE IN WORDS, never skipped as open: Amazon writing its dates another way would otherwise read as nothing to fetch every week (the Opus review of the AJ2 join)',    gotOdd.state === FAILED && gotOdd.say.includes('Oct 13') && odd.putAway.length === 0);
  check('and that failure carries the page it showed', gotOdd.pageWas.length > 0);
  const unseen = aPortal({ rows: [ROW_20], held: [], matches: { 'Download Flat File V2': 0 } });
  const gotUnseen = await aWalk(unseen, statements)('me_orders', DAY);
  check('and the walk WAITS for a control first: none turning up in the step\'s patience is a failure before any row is read',
    gotUnseen.state === FAILED && unseen.putAway.length === 0);
  /* ---- the proving run's survivors: what each answer SAYS and CARRIES, not only its state. A seller reads these words, and what the page really showed travels with a failure. */
  check('the failure for no control turning up says which control and how long it waited, and carries the page',
    gotUnseen.say.includes('no Download Flat File V2 turned up on the page in 20 seconds') && gotUnseen.pageWas.length > 0);
  check('and the failure for no row at all carries the page too', gotNoRows.pageWas.length > 0);
  check('and the failure for a walk with no way of asking says why: a second copy of each statement would be put in the Drive', gotBlind.say.includes('second copy of each'));
  check('and a recipe that says nothing of its own for "none new" is answered in the walk\'s own words, not an empty one',
    gotNone.say === 'No closed settlement statement is new, so there is nothing to fetch.'
    && (await aWalk(aPortal({ rows: [ROW_20], held: ['meesho_me_orders_2026-10-20.csv'] }), {
      ...statements, recipes: { me_orders: { ...statements.recipes.me_orders, toTake: statements.recipes.me_orders.toTake.map((one) => (one.do === 'take-every-new' ? { ...one, noRowIsNothingToFetch: undefined } : one)) } },
    })('me_orders', DAY)).say === 'Every closed statement the page shows is already held, so there is nothing to fetch.');
  const torn = aPortal({ rows: [ROW_20], held: [], findThrowsFor: 'Download Flat File V2' });
  const gotTorn = await aWalk(torn, statements)('me_orders', DAY);
  check('a page that fails while it is looked at fails the step in its own words, with the page it showed',
    gotTorn.state === FAILED && gotTorn.say.startsWith('taking every closed statement the Drive does not hold: ') && gotTorn.say.includes('torn down while looking') && gotTorn.pageWas.length > 0 && torn.putAway.length === 0);
  const noDrive = aPortal({ rows: [ROW_20], heldRefuses: 'the Drive said no' });
  const gotNoDrive = await aWalk(noDrive, statements)('me_orders', DAY);
  check('a Drive that cannot be looked at fails in words, and nothing is taken',
    gotNoDrive.state === FAILED && gotNoDrive.say.includes('could not be looked at') && gotNoDrive.say.includes('the Drive said no') && noDrive.tookFile === 0);
  const unnamed = await aWalk(aPortal({ rows: [ROW_20], held: [] }), { ...statements, fileNames: {} })('me_orders', DAY);
  check('a recipe file that does not say what the report\'s file is called fails in words, and nothing is put anywhere',
    unnamed.state === FAILED && unnamed.say.includes('saying what me_orders\'s file is called'));
  const signIn = aPortal({ rows: [ROW_20, ROW_13], held: [], signInPage: true });
  const gotSignIn = await aWalk(signIn, statements)('me_orders', DAY);
  check('a statement that comes back as a sign-in page is the failure the take reports, and nothing is put away after it',
    gotSignIn.state === FAILED && signIn.putAway.length === 0 && signIn.tookFile === 1);
  const full = aPortal({ rows: [ROW_20, ROW_13], held: [], driveRefuses: 'the seller has run out of Drive' });
  const gotFull = await aWalk(full, statements)('me_orders', DAY);
  check('a statement the Drive refused fails naming the file it was for and what the Drive said',
    gotFull.state === FAILED && gotFull.fileName === 'meesho_me_orders_2026-10-20.csv'
    && gotFull.say.startsWith('meesho_me_orders_2026-10-20.csv could not be put in the seller\'s Drive: ') && gotFull.say.includes('run out of Drive'));
  check('and what was landed names the first file and carries the bytes of all of them',
    gotTwo.fileName === 'meesho_me_orders_2026-10-20.csv' && gotTwo.size === 10);
}

/* --------------------------- the day that is read off a page, not downloaded */

{
  const portal = aPortal();
  const got = await aWalk(portal)('me_views', DAY);
  check('a day read off two cards is put away as a row', got.state === LANDED);
  check('and it went into the day\'s own file, named by the day (his D473)',
    portal.rowsAdded.length === 1 && portal.rowsAdded[0].fileName === `meesho_me_views_${DAY}.csv`);
  /* **THE COLUMNS ARE THE RECIPE'S ORDER, NOT A BROWSER'S.** A file whose
   * columns can change order between two nights is a file nothing can read. */
  check('the header is the day and then the cards, in the order the recipe reads them',
    portal.rowsAdded[0].header === 'Date,Views,Orders');
  /* **AND THE DAY IS WRITTEN THE WAY EVERYTHING ELSE HERE WRITES ONE.** ISO, the
   * same spelling the file names carry and the same one that reaches the ERP. */
  check('and the row is that day, ISO, with the two figures after it',
    portal.rowsAdded[0].row === `${DAY},34877,6`);
  check('and the day is handed over on its own as well, so the row can be replaced',
    portal.rowsAdded[0].forTheDay === DAY);
  check('both cards were really read', portal.numbersRead.length === 2);
  check('and nothing was downloaded, because there is nothing to download',
    portal.putAway.length === 0 && portal.tookFile === 0);
  check('and it says in words what it added', got.say.includes(`${DAY},34877,6`));
}

{
  /* **A LABEL ON THE PAGE WITH NO NUMBER BESIDE IT IS ITS OWN FAILURE.** The
   * reference could only report this as "selectors need updating" after dumping
   * fifty elements into a console nobody reads in the morning. */
  const portal = aPortal({ cardRefuses: '"Views" is on the page and there is no plain number beside it.' });
  const got = await aWalk(portal)('me_views', DAY);
  check('a card with no number in it fails, and nothing is written',
    got.state === FAILED && portal.rowsAdded.length === 0);
  check('and the failure says which step and what the door said',
    got.say.includes('reading the views') && got.say.includes('no plain number'));
  /* **AND WHAT THE PAGE REALLY WAS TRAVELS WITH IT**, exactly as it does for
   * every other failure here. Written anywhere else it is written where nobody
   * looks. */
  check('and what the page really said travels with it', got.pageWas.length > 0);
}

{
  /* **A DRIVE THAT REFUSED IS THIS REPORT'S FAILURE, NOT A CRASH**, the same as
   * for a file. The night writes it down, moves on, and the day is owed again. */
  const portal = aPortal({ driveRefuses: 'the columns have changed' });
  const got = await aWalk(portal)('me_views', DAY);
  check('a list that refused the row is a failure that says so',
    got.state === FAILED && got.say.includes('columns have changed'));
  check('and it names the file the row was for',
    got.fileName === `meesho_me_views_${DAY}.csv`);
}

/* ------------------------------- moving like a person, so a portal does not block */

/* **HIS INSTRUCTION, 2026-09-11:** *"portals may block if it is an automated
 * approach which is downloading theirs"*. The reference has paced itself since it
 * was written -- four to five seconds on landing, about a second after pressing
 * something -- and nothing here did until now. */
{
  check('a pause on landing is never shorter than the least it may be',
    aMomentLikeAPerson(A_PERSON_LOOKS_AT_A_NEW_PAGE, () => 0)
      === A_PERSON_LOOKS_AT_A_NEW_PAGE.least);
  check('and never longer than the most it may be',
    aMomentLikeAPerson(A_PERSON_LOOKS_AT_A_NEW_PAGE, () => 0.999999)
      === A_PERSON_LOOKS_AT_A_NEW_PAGE.least + A_PERSON_LOOKS_AT_A_NEW_PAGE.upTo);
  /* **A DICE THAT ANSWERS 1 EXACTLY IS STILL INSIDE THE RANGE.** `Math.random`
   * never does, and something handed in one day will. */
  check('and a dice answering one exactly is still inside the range',
    aMomentLikeAPerson(A_PERSON_BETWEEN_TWO_STEPS, () => 1)
      === A_PERSON_BETWEEN_TWO_STEPS.least + A_PERSON_BETWEEN_TWO_STEPS.upTo);
  /* **THE RANDOM PART IS THE POINT.** A pause that is the same every time is
   * itself a signature, which is why the reference randomises every one of its
   * own sleeps. */
  check('landing takes longer than carrying on, because it is a page just drawn',
    A_PERSON_LOOKS_AT_A_NEW_PAGE.least > A_PERSON_BETWEEN_TWO_STEPS.least
      + A_PERSON_BETWEEN_TWO_STEPS.upTo);
  check('and neither is a fixed number, because a fixed pause is a signature too',
    A_PERSON_LOOKS_AT_A_NEW_PAGE.upTo > 0 && A_PERSON_BETWEEN_TWO_STEPS.upTo > 0);
}

{
  /* **THREE PAGES AND TWO TEARDOWNS**, which is what `me_two_pages` is for. Six
   * steps are walked in all, and every one of them is walked exactly once. */
  PACED.length = 0;
  const got = await aWalk(aPortal())('me_two_pages', DAY);
  check('the two-page walk finishes, so what follows is about a real walk',
    got.state === LANDED);
  check('every step this walk took was paced, and none of them twice',
    PACED.length === 6);
  /* **THE STEPS AN EARLIER PAGE ALREADY WALKED ARE NOT PACED AGAIN.** A walk
   * resuming at step 4 reads steps 0 to 3 and skips the doing of them; pacing
   * them would add pauses for work nobody is doing, and on a long recipe that is
   * minutes of a walk sitting still for no reason. Six steps, six pauses, is the
   * whole of that. */
  const perTurn = [0, 1, 2].map((t) => PACED.filter((one) => one.turn === t).map((one) => one.ms));
  check('and they fall one page at a time, as the pages really do',
    JSON.stringify(perTurn.map((one) => one.length)) === JSON.stringify([1, 3, 2]));

  const landing = (ms) => ms >= A_PERSON_LOOKS_AT_A_NEW_PAGE.least
    && ms <= A_PERSON_LOOKS_AT_A_NEW_PAGE.least + A_PERSON_LOOKS_AT_A_NEW_PAGE.upTo;
  const carryingOnPace = (ms) => ms >= A_PERSON_BETWEEN_TWO_STEPS.least
    && ms <= A_PERSON_BETWEEN_TWO_STEPS.least + A_PERSON_BETWEEN_TWO_STEPS.upTo;

  check('the first thing every page does is take in the page, the longer pause',
    perTurn.every((one) => landing(one[0])));
  /* **AND A PAGE THE WALK RESUMED IN LANDS LIKE ANY OTHER.** It really is a new
   * page -- Chrome drew it a moment ago -- so the walk carrying a number across
   * must not make it look like the middle of one. */
  check('including the two pages the walk resumed in, which really are new pages',
    landing(perTurn[1][0]) && landing(perTurn[2][0]));
  check('and everything after that on the same page is the shorter one',
    perTurn.every((one) => one.slice(1).every(carryingOnPace)));
}

/* ------------------------------------------------------------ an ordinary run */

{
  SAID.length = 0;
  const portal = aPortal();
  const got = await aWalk(portal)('me_orders', DAY);
  check('a report is fetched all the way through', got.state === LANDED);
  check('and the bytes are counted', got.size === 5);
  check('and it says so in words a person reads -- AND SAYS WHERE IT WENT',
    got.say === `Landed 5 bytes in the seller's Drive as meesho_me_orders_${DAY}.csv.`);
  /* **THE ANSWER CARRIES EVERY FIELD, ALWAYS.** A field that is simply absent
   * and a field that is empty read the same to a person and differently to the
   * runner, which asks all of them. */
  check('the answer names the report it is about', got.reportId === 'me_orders');
  check('and the day it is about', got.dataDate === DAY);
  /* **AND IT CARRIES THE NAME IT WAS PUT AWAY UNDER.** It used to carry `null`,
   * because nothing supplied one and nothing put the file anywhere -- the answer
   * had a field for a name and the product had no file. */
  check('and carries the name the file was put away under',
    'fileName' in got && got.fileName === `meesho_me_orders_${DAY}.csv`);
  check('and nothing in flight, because nothing is',
    'theirId' in got && got.theirId === null);
  check('and a page, empty because nothing went wrong',
    'pageWas' in got && got.pageWas === '');
  check('and a size', 'size' in got);

  const named = await aWalk(aPortal())('me_orders', DAY,
    { fileName: 'meesho_me_orders_2026-08-26.csv' });
  check('and given a name to land under, it carries that',
    named.fileName === 'meesho_me_orders_2026-08-26.csv');
  /* **REACHED BY ADDRESS.** That is what steps round the promotion. */
  check('it went straight to the page address', portal.went.some((a) => a.includes('/orders')));
  check('and the seller\'s own panel was filled in',
    portal.went.some((a) => a.includes(PANEL)));

  /* **EVERY OCCURRENCE, NOT THE FIRST.** What stood in walk.js said the long
   * name had to be filled before the short one because the short sits inside
   * it. It does not, so the ordering was never load-bearing -- and while a
   * false reason sat there, the thing that IS load-bearing had nothing on it. */
  const twice = aPortal();
  await aWalk(twice)('me_twice_over', DAY);
  check('a day and a panel named twice in one address are both filled, both times',
    twice.went.some((a) => !a.includes('{') && a.split(DAY).length === 3
      && a.split(PANEL).length === 3));

  /* **AND THE DAY WRITTEN THE WAY THE PORTAL WRITES IT, WORKED OUT HERE AND NOT
   * HANDED IN (A52).** It used to be an option on the walk, and NOTHING anywhere
   * ever supplied one -- so every lookup narrowed to a row in the portal's own
   * wording was narrowed to `2026-08-26`, which appears on no row of either
   * portal. `me_returns` and `me_claims` had been broken that way since they
   * were written; Flipkart's three joined them the night they were given a row
   * to match.
   *
   * **THE EXPECTED WORDS ARE WRITTEN OUT BY HAND**, and they come out of the
   * stand-in book's own invented month names -- so a walk carrying a month table
   * of its own cannot produce them. */
  const inWords = aPortal();
  await aWalk(inWords)('me_in_words', DAY);
  check('a row named by the day in words is looked for in the portal\'s own wording',
    inWords.rowsAsked.includes('made on 26 AUGU 2026'));
  check('and nothing goes to the page still holding the placeholder',
    inWords.rowsAsked.every((one) => !String(one || '').includes('{')));
  /* **AND EVERY WAY THAT PORTAL WRITES THE DAY GOES, NOT THE FIRST ONE.** The
   * working reference builds five spellings on Flipkart and six on Meesho and
   * takes a row carrying any of them; committing to one is what put a spelling
   * on Flipkart that its own matcher excludes. */
  check('and every spelling that portal writes goes with it, not just the first',
    inWords.rowsAsked.includes('made on AUGU/26'));
  /* **THE OTHER PORTAL, SAME DAY, DIFFERENT WORDS.** One wording filled in
   * proves the placeholder is filled; two prove the walk reads WHICH. */
  const quietly = aPortal();
  await aWalk(quietly)('me_in_quiet_words', DAY);
  check('and another portal\'s wording of the same day is its own, not the first one\'s',
    quietly.rowsAsked.includes('made on 26 au 2026'));
  /* **THE LEADING NOUGHT IS THE WHOLE OF WHAT THE TWO REAL PORTALS DISAGREE
   * ABOUT**, and it only shows on a day whose number is under ten. Meesho writes
   * `1 Sep 2026`; Flipkart's Reports Centre writes `05 Jun 2026`. */
  const SINGLE_FIGURE = '2026-09-05';
  const withNought = aPortal();
  await aWalk(withNought)('me_in_words', SINGLE_FIGURE);
  check('a day under ten keeps its nought where the portal writes one',
    withNought.rowsAsked.includes('made on 05 SEPT 2026'));
  const withoutNought = aPortal();
  await aWalk(withoutNought)('me_in_quiet_words', SINGLE_FIGURE);
  check('and loses it where the portal does not',
    withoutNought.rowsAsked.includes('made on 5 se 2026'));

  /* ---------- WHICH DAY NAMES THE ROW (A53)
   *
   * **WHOSE WORDING AND WHICH DAY ARE TWO QUESTIONS, and the fix of 2026-09-10
   * answered only the first.** It put Meesho's wording on those lookups and then
   * filled it with the day being FETCHED. Meesho's panel stamps a row with the
   * moment the file was built -- so on a run of the 27th fetching the 26th, the
   * row reads `27 Aug 2026, 04:49 PM` and the lookup asked for `26 Aug 2026`.
   *
   * **THE DAY FETCHED HERE IS JANUARY AND THE RUN IS NOT**, so the two can never
   * be confused, and the expectation is arithmetic done by hand rather than the
   * walk's own answer read back. */
  const LONG_AGO = '2026-01-01';
  const madeToday = aPortal();
  await aWalk(madeToday)('me_made_today', LONG_AGO);
  const now = new Date();
  const bookMonth = BOOK.daysInWords.loud.months[now.getMonth()];
  const byHand = `made on ${String(now.getDate()).padStart(2, '0')} ${bookMonth} `
    + `${now.getFullYear()}`;
  check('A ROW NAMED BY THE DAY THE EXPORT WAS MADE CARRIES THE DAY OF THE RUN',
    madeToday.rowsAsked.includes(byHand));
  check('AND NOT THE DAY BEING FETCHED, which is on no row of that panel',
    !madeToday.rowsAsked.includes('made on 01 JANU 2026'));
  /* **AND THE OTHER ANSWER IS UNTOUCHED.** A walk that had one answer for both
   * would pass one of these two and fail the other, whichever answer it had. */
  const aboutIt = aPortal();
  await aWalk(aboutIt)('me_in_words', LONG_AGO);
  check('while a row named by the day it is ABOUT still carries the day being fetched',
    aboutIt.rowsAsked.includes('made on 01 JANU 2026'));

  /* **THE DAY OF THE RUN IS READ OFF THE BROWSER'S OWN CLOCK**, because the
   * export is made by this machine at this moment, in the seller's own timezone,
   * and the portal stamps the row in that same timezone. Asked with a moment
   * handed in so this says something exact rather than something about now. */
  check('the day of the run is written the way the scheduled sync reads one back',
    theDayOfTheRun(new Date(2026, 8, 5)) === '2026-09-05');
  check('and a single-figure month and day both keep their nought',
    theDayOfTheRun(new Date(2026, 0, 1)) === '2026-01-01');
  check('and the last day of the year is not rolled into the next one',
    theDayOfTheRun(new Date(2026, 11, 31)) === '2026-12-31');

  /* ---------- A CONTROL THAT TOGGLES IS PRESSED AGAIN WHILE WAITING (A53)
   *
   * **THE REFERENCE HAS DONE THIS EVERY NIGHT FOR MONTHS AND IT WAS DROPPED
   * WITH NO REASON GIVEN.** Flipkart's date box opens nothing if the press
   * arrives while the sub-page is still drawing, so the step after it waits out
   * its whole patience at a page that will never change and then reports the
   * chip as missing. */
  const toggling = aPortal({ chipAfterPresses: 2 });
  const pressed = await aWalk(toggling)('me_toggles', DAY);
  check('A CONTROL THAT NEEDS PRESSING AGAIN IS PRESSED AGAIN, AND THE WALK GETS PAST IT',
    pressed.state === LANDED);
  check('and the box really was pressed more than once',
    toggling.clicked.filter((one) => one === 'Box').length >= 2);
  /* **AND THE SAME PORTAL DEFEATS A STEP THAT DOES NOT PRESS AGAIN**, which is
   * what makes the check above about the pressing rather than about the
   * stand-in being generous. */
  const notPressing = aPortal({ chipAfterPresses: 2 });
  const unpressed = await aWalk(notPressing)('me_toggles_unpressed', DAY);
  check('while a step that does not press again never sees the chip at all',
    unpressed.state === FAILED);
  /* **PRESSED AGAIN ONLY WHEN IT IS NEEDED.** A control pressed again every time
   * would be pressed once to open and once to shut it. */
  const alreadyThere = aPortal();
  await aWalk(alreadyThere)('me_toggles', DAY);
  check('and a control that was there straight away is pressed once and no more',
    alreadyThere.clicked.filter((one) => one === 'Box').length === 1);

  /* ---------- A RECIPE NAMING ANOTHER PORTAL'S WORDING NEVER WALKS (A53)
   *
   * **THE PYTHON ALREADY REFUSED THIS AND IT WAS NOT ENOUGH.** Its refusal lives
   * in `recipes.steps_for`, which the tool that writes `recipes.json` has never
   * called -- so a wording edited by hand into the shipped file reached the
   * portal with nothing anywhere complaining. */
  const crossed = {
    ...BOOK,
    recipes: {
      ...BOOK.recipes,
      me_in_words: {
        ...BOOK.recipes.me_in_words,
        toTake: BOOK.recipes.me_in_words.toTake.map((one) => (one.find
          ? { ...one, find: { ...one.find, dayInWordsIs: 'quiet' } } : one)),
      },
    },
  };
  const wrongPortal = aPortal();
  const refusedWording = await aWalk(wrongPortal, crossed)('me_in_words', DAY);
  check('A RECIPE ASKING FOR ANOTHER PORTAL\'S WORDING FAILS BEFORE ANYTHING IS LOOKED FOR',
    refusedWording.state === FAILED && wrongPortal.rowsAsked.length === 0);
  check('and it names both portals, so the fix is obvious',
    refusedWording.say.includes('loud') && refusedWording.say.includes('quiet'));
  /* **AND A WORDING NOBODY WROTE DOWN IS ITS OWN REFUSAL** -- that is a typo,
   * the one above is the wrong portal. */
  const nobodys = {
    ...BOOK,
    recipes: {
      ...BOOK.recipes,
      me_in_words: {
        ...BOOK.recipes.me_in_words,
        toTake: BOOK.recipes.me_in_words.toTake.map((one) => (one.find
          ? { ...one, find: { ...one.find, dayInWordsIs: 'louder' } } : one)),
      },
    },
  };
  const typo = await aWalk(aPortal(), nobodys)('me_in_words', DAY);
  check('and a wording nobody wrote down is refused too, and says so differently',
    typo.state === FAILED && typo.say.includes('no wording of a day is written down'));
  /* **A LOOKUP THAT DOES NOT SAY WHOSE WORDING CANNOT BE FILLED IN, AND IT
   * REFUSES RATHER THAN GUESSING.** A guess is wrong on one of the two portals
   * for nine days of every month, and wrong in the silent direction. */
  const noPortal = await aWalk(aPortal())('me_words_no_portal', DAY);
  check('a row named in words with nobody\'s wording said is a failure',
    noPortal.state === FAILED);
  check('and it says there is no wording for it, not that a button is missing',
    noPortal.say.includes('no wording of a day') && !noPortal.say.includes('renamed'));
  const unknown = await aWalk(aPortal())('me_words_unknown_portal', DAY);
  check('and a wording that never crossed is a failure too',
    unknown.state === FAILED && unknown.say.includes('"nobody"'));
  /* **AN ADDRESS NAMES THE DAY PLAINLY OR NOT AT ALL**, because whose wording is
   * said on a lookup and an address has none. */
  const inAddress = await aWalk(aPortal())('me_words_in_address', DAY);
  check('an address naming the day in a portal\'s own wording is refused',
    inAddress.state === FAILED
    && inAddress.say === "An address names the day plainly, not in a platform's own wording.");
  check('the date range was set to the day being fetched',
    portal.ranges.length === 1 && portal.ranges[0][0] === DAY && portal.ranges[0][1] === DAY);
  /* **THIS USED TO BE `SAID.length > 0` AND THAT READ NOTHING.** It passed
   * before every step announced itself and after, and it would pass if the line
   * printed `undefined`. A check that cannot tell those apart is not guarding
   * the thing its own name claims. */
  check('more was said than the three clicks -- every step announces itself now',
    SAID.length > portal.clicked.length);
  /* **TWO SHAPES OF LINE, AND BOTH ARE NAMED.** Every step announces itself
   * before it is attempted; and a control that toggles says when it was pressed
   * again and why, because a press that is not said is a press nobody can tell
   * from a step that simply took longer. A pattern that allowed anything at all
   * would let a line reading `undefined` through, which is what this guards. */
  check('and each line names the report, and either its place in the walk or the press',
    SAID.every((line) => /^[a-z_]+: step \d+ of \d+, .+\.$/.test(line)
      || /^[a-z_]+: (pressed .+ again, because it is a control that toggles\.|.+ could not be pressed again -- .+)$/.test(line)));
  check('and no line says undefined',
    SAID.every((line) => !line.includes('undefined')));
  /* **A WAIT LOOKS AND DOES NOT CLICK.** Otherwise the download menu is opened
   * and then opened again, which closes it. */
  check('the things meant to be clicked were clicked',
    JSON.stringify(portal.clicked) === JSON.stringify(['Download Orders Data', 'Export data', 'Download']));
  check('and the thing only waited for was not clicked twice',
    portal.clicked.filter((one) => one === 'Download Orders Data').length === 1);
}

{
  /* **F15 (Job 8, A65, 2026-09-23): THE LANDED SIZE IS WHAT DRIVE ACTUALLY
   * HOLDS, NOT WHAT CAME DOWN.** Measured on `me_payments` 09-20: the run log
   * said 8,155 bytes -- the zip that came down -- while Drive held 9,033, the
   * spreadsheet `drive.js` unzips out of it before uploading. `how.landedSize`
   * stands in for that real, bigger, post-unzip number. */
  const portal = aPortal({ landedSize: 9033 });
  const got = await aWalk(portal)('me_orders', DAY);
  check('a report whose zip is opened before landing reports the size that really landed',
    got.size === 9033);
  check('not the size of what was sent to be put away',
    portal.putAway[0].size !== 9033 && got.size !== portal.putAway[0].size);
  check('and says so in words, with the real number',
    got.say === `Landed 9033 bytes in the seller's Drive as meesho_me_orders_${DAY}.csv.`);
}

{
  /* **AND WHEN NOTHING SAYS THE REAL SIZE, THE OLD NUMBER STILL WORKS.** A
   * caller with no size to give back -- an older wiring, or a stub in a test
   * that never set `how.landedSize` -- must not turn every landing into a
   * `0 bytes` file. */
  const portal = aPortal();
  const got = await aWalk(portal)('me_orders', DAY);
  check('with no landed size handed back, the bytes sent are still reported',
    got.size === portal.putAway[0].size && got.size > 0);
}

{
  /* A snapshot report has no date range at all -- it is a picture of right now. */
  const portal = aPortal();
  await aWalk(portal)('me_catalog', DAY);
  check('a snapshot report is not asked for a date range', portal.ranges.length === 0);
}

{
  /* **HOW A CALENDAR SWITCHES A DAY OFF REACHES THE DOOR, OR IT MIGHT AS WELL
   * NOT BE IN THE RECIPE.** Flipkart's Reports Centre has two mechanisms and one
   * of them shows only in the cursor; the door refuses to read the cursor unless
   * it is told to, because an ordinary unstyled cell has no pointer cursor
   * either. Said in the recipe and dropped on the way, the second mechanism is
   * caught by nothing at all -- and nothing in the walk would look wrong. */
  const flipkart = aPortal();
  await aWalk(flipkart)('fk_orders', DAY);
  check('a calendar the recipe says reads the cursor is passed on as such',
    JSON.stringify(flipkart.cursorToldFor) === JSON.stringify([true]));
  /* **AND EVERY OTHER CALENDAR IS TOLD THE OPPOSITE, not merely left unsaid.**
   * Undefined would read as false today and is one careless default away from
   * reading as true. */
  const meesho = aPortal();
  await aWalk(meesho)('me_orders', DAY);
  check('and a calendar that says nothing about it is told so plainly',
    JSON.stringify(meesho.cursorToldFor) === JSON.stringify([false]));
  /* **THE DROPDOWN OPTION AND THE WAY A DAY IS TYPED REACH THE DOOR TOO** (AJ12): said in the recipe and dropped on the way, a day would be picked the old way and nothing would look wrong. */
  const exact = aPortal();
  await aWalk(exact)('fk_exact', DAY);
  check('a recipe that names the dropdown option and how a day is typed has both passed on to the door',
    JSON.stringify(exact.exactTold) === JSON.stringify([['Exact dates', '{mm}/{dd}/{yyyy}']]));
  check('and a recipe that says neither tells the door plain empty words, not nothing',
    JSON.stringify(meesho.exactTold) === JSON.stringify([['', '']]));
}

{
  /* **EVERY WAIT IS TOLD ITS OWN STEP'S NUMBER.** The Python had this missing
   * entirely for a while: a step that waits five minutes for Meesho to build a
   * file asked once and gave up. */
  const portal = aPortal();
  await aWalk(portal)('me_orders', DAY);
  const told = Object.fromEntries(portal.patienceTold);
  check('going somewhere is told how long to wait', told.go === 30);
  check('setting the dates is told its own number', told.pick_range === 20);
  check('and taking the file is told the five minutes the recipe says',
    portal.patienceTold.some(([call, n]) => call === 'take_file' && n === 300));
  check('and the numbers are not all the same, so one shared value cannot pass this',
    new Set(portal.patienceTold.map(([, n]) => n)).size > 1);
}

/* ------------------------------ something covering the page is its own failure */

{
  const portal = aPortal({ covered: true });
  const got = await aWalk(portal)('me_orders', DAY);
  check('a promotion covering the panel is a failure', got.state === FAILED);
  /* **AND THE ORDER MATTERS.** The covering is asked about only once the lookup
   * has already failed, so a panel the recipe opened itself costs nothing --
   * see the check below on the door's own menu. */
  check('and it says the page is covered, not that a button is missing',
    got.say.includes('covering the page') && !got.say.includes('renamed'));
  /* **NAMED IN THE SELLER'S WORDS, not by the raw text on the button.** */
  check('and it names what it was looking for, in words a person reads',
    got.say.includes('the download menu'));
  check('and what it was trying to do at the time',
    got.say.includes('waiting for the orders page'));
  check('and that the button is there, underneath', got.say.includes('underneath something'));
  check('nothing was clicked while something was in the way', portal.clicked.length === 0);
  check('and what was on the page is kept with the failure', got.pageWas !== '');
  /* **JOB 3B, 2026-09-22: THE COVERING NAMES ITSELF, SO THE NEXT ONE OF THESE
   * DOES NOT NEED A LIVE SESSION TO FIND OUT WHAT IT WAS.** The backdrop here
   * carries no words of its own -- the words are on the panel sitting on it,
   * exactly as measured on his own Meesho -- and `whatIsCovering` already
   * falls back to that panel's words. Until now they were worked out and then
   * thrown away. */
  check('and the covering panel\'s own words are in the failure, not thrown away',
    got.say.includes('Abhi Update Karein'));
}

{
  const portal = aPortal({ smallNotice: true });
  check('a small notice does not stop the run',
    (await aWalk(portal)('me_orders', DAY)).state === LANDED);
}

{
  /* **THE PANEL THE RECIPE OPENS ITSELF, as it really is on his own inventory
   * page: it sits on a full-screen backdrop AND CONTAINS THE VERY DOWNLOAD the
   * recipe is about to press.** Asked about before the lookup, the door would
   * refuse to carry on because of a panel it had just opened. Asked after a
   * lookup that FAILED, it costs nothing at all. */
  const portal = aPortal({ ownMenu: true });
  check('a panel the door opened itself, over the whole window, does not stop the run',
    (await aWalk(portal)('me_orders', DAY)).state === LANDED);
}

{
  /* The promotion does not always arrive first. A run that got all the way to
   * the download and then hit one must not report a missing button. */
  const portal = aPortal({ coveredAfter: 2 });
  const got = await aWalk(portal)('me_catalog', DAY);
  check('a page covered at the last step is still reported as covered', got.state === FAILED);
  check('and says so rather than blaming the download', got.say.includes('covering the page'));
  check('and keeps the page', got.pageWas !== '');
  check('and says what it was doing at the time', got.say.includes('taking the stock file'));
}

{
  /* A take-file step that names what it presses says that name; one that presses
   * nothing at all says "the file", rather than the word "undefined". */
  const named = aPortal({ coveredAfter: 0 });
  const one = await aWalk(named)('snapshot_no_ask', DAY);
  check('a covered download names itself in the seller own words',
    one.say.includes('the download button'));

  /* **A TAKE-FILE STEP THAT PRESSES NOTHING HAS NO LOOKUP TO EXPLAIN.** The file
   * either comes or it does not, and a covering is not the reason either way --
   * so it goes straight to asking for the file. */
  const bare = aPortal({ coveredAfter: 0, builtInPage: true });
  const two = await aWalk(bare)('no_find_file', DAY);
  check('a take-file step that presses nothing goes straight for the file',
    two.say.includes('builds this file inside the page') && !two.say.includes('undefined'));
}

{
  /* A recipe with no asking phase written down at all is a one-shot report, the
   * same as one with an empty asking phase. */
  const portal = aPortal();
  check('a recipe that does not mention an asking phase is simply fetched',
    (await aWalk(portal)('snapshot_no_ask', DAY)).state === LANDED);
}

/* ------------------------------ ambiguity is a failure, not a coin toss */

{
  /* **HIS OWN ADS FSN REPORT, 2026-09-14.** It refused twice saying *"2 things
   * match Consolidated FSN Report"*, and by hand, on the same page, there was
   * one. **The walk refuses on a COUNT and never reaches `click`'s own words**,
   * so the detail the door had been taught to give never surfaced. The refusal
   * now asks the door where each match sits -- and a count alone is no longer
   * the whole of what a person is told. */
  const portal = aPortal({
    matches: { 'Export data': 2 },
    whereTheySit: ['<div> in <div#popover-content> in <div>', '<span> in <div role=status> in <div>'],
  });
  const got = await aWalk(portal)('me_orders', DAY);
  check('a refusal on several says where each match sits',
    got.say.includes('They sit:') && got.say.includes('#popover-content')
    && got.say.includes('role=status'));
  check('and still says how many, and that nothing was clicked',
    got.say.includes('2 things match') && got.say.includes('Nothing was clicked'));
}

{
  /* **A WAIT FOR A ROW NAMED BY THE DAY MAY SEE SEVERAL (his fifth live Amazon run, 27 Oct 2026):** two Done rows of the same day are two RIGHT rows, and the take step takes the newest; a wait with nothing narrowed still refuses. */
  const portal = aPortal({ matches: { Download: 2 } });
  const got = await aWalk(portal)('me_waits_for_a_day', DAY);
  check('a wait narrowed by the day carries on when two rows of that day are there',
    !String(got.say).includes('things match') && portal.tookFile === 1);
}

{
  /* **AND A DOOR WITH NOTHING TO SAY LEAVES THE SENTENCE AS IT WAS.** Asked
   * inside a failure, the question must never become one. */
  const portal = aPortal({ matches: { 'Export data': 2 } });
  const got = await aWalk(portal)('me_orders', DAY);
  check('with no places to name, the refusal says nothing about where',
    got.state === FAILED && !got.say.includes('They sit:'));
}

{
  const portal = aPortal({ matches: { 'Export data': 2 } });
  const got = await aWalk(portal)('me_orders', DAY);
  check('two things of the same name is a failure', got.state === FAILED);
  check('and it says how many matched', got.say.includes('2 things match'));
  check('and that nothing was clicked', got.say.includes('Nothing was clicked'));
  check('and nothing really was', !portal.clicked.includes('Export data'));
  check('and the page is kept so it can be worked out', got.pageWas !== '');
  /* **A FAILURE CARRIES THE SAME FIELDS A SUCCESS DOES.** The runner asks all of
   * them whatever happened, and a field that is simply absent is not the same as
   * one that is empty. */
  check('a failure carries no file name rather than leaving the field off',
    'fileName' in got && got.fileName === null);
  check('and a size of nothing', 'size' in got && got.size === 0);
  check('and nothing in flight', 'theirId' in got && got.theirId === null);
}

{
  /* **NAMED IN THE SELLER'S WORDS WHEN TWO MATCH, TOO.** The nine-day outage was
   * two things of one name, and the line that reports it has to be readable or
   * nobody acts on it. */
  const portal = aPortal({ matches: { 'Download Orders Data': 2 } });
  const got = await aWalk(portal)('me_orders', DAY);
  check('two things of one name names it as a person reads it',
    got.say.includes('the download menu') && got.say.includes('2 things match'));
  check('and nothing was clicked', portal.clicked.length === 0);
}

{
  const portal = aPortal({ matches: { 'Download Orders Data': 0 } });
  const got = await aWalk(portal)('me_orders', DAY);
  check('something that is not on the page is a failure', got.state === FAILED);
  check('and it says what was being attempted, not only what was missing',
    got.say.includes('waiting for the orders page'));
  check('and names the thing in words a person reads', got.say.includes('the download menu'));
  check('and suggests it may have been renamed', got.say.includes('renamed'));
  check('and keeps the page', got.pageWas !== '');
}

{
  /* The same two guards on the LAST step, where the file is taken. */
  const portal = aPortal({ matches: { Download: 2 } });
  const got = await aWalk(portal)('me_catalog', DAY);
  check('two downloads of the same name is a failure too', got.state === FAILED);
  check('and no file was taken', portal.tookFile === 0);

  const none = aPortal({ matches: { Download: 0 } });
  const missing = await aWalk(none)('me_catalog', DAY);
  check('and a download that is not there is a failure', missing.state === FAILED);
  check('with the page kept', missing.pageWas !== '');

  const twoNamed = aPortal({ matches: { Download: 2 } });
  const several = await aWalk(twoNamed)('snapshot_no_ask', DAY);
  check('two downloads of one name says which name, as a person reads it',
    several.say.includes('the download button') && several.say.includes('2 things match'));
  check('and what it was doing', several.say.includes('taking the snapshot'));
  const noneNamed = aPortal({ matches: { Download: 0 } });
  const gone = await aWalk(noneNamed)('snapshot_no_ask', DAY);
  check('and a missing one says the same name', gone.say.includes('the download button'));

  /* **BUT A STEP THAT NARROWED TO A DAY AND STILL HAS TWO IS TWO RIGHT ROWS.**
   * Read off his own Meesho on 2026-09-11: the day filter cut ten Download rows
   * to two, and both were genuinely the day asked for, because he ran the export
   * twice that morning. `me_catalog` above narrows by nothing and still refuses
   * -- that is the payments outage and it stays red. `me_in_words` names its row
   * by the day, so two is not ambiguity and the newest is taken. */
  const twoOfTheDay = aPortal({ matches: { Download: 2 } });
  const landed = await aWalk(twoOfTheDay)('me_in_words', DAY);
  check('TWO ROWS OF THE DAY IT ASKED FOR ARE NOT AMBIGUOUS, AND THE FILE IS TAKEN',
    landed.state === LANDED);
  check('and the file really was put away', twoOfTheDay.putAway.length === 1);
}

/* ------------------------- a file built inside the page is a door closing */

{
  const portal = aPortal({ builtInPage: true });
  const got = await aWalk(portal)('fk_orders', DAY, { askedAlready: DAY });
  check('a file built inside the page is a failure', got.state === FAILED);
  check('and it says the platform changed how it hands the file over',
    got.say.includes('builds this file inside the page'));
  check('and that it is a door closing rather than something to retry',
    got.say.includes('door closing'));
  /* **SAID WITH THE DAY IT STARTED**, so it reads as known rather than as
   * tonight's news. */
  check('and says how long this has been happening', got.say.includes('since 2026-08-22'));
  check('and the page is still kept alongside it', got.pageWas !== '');

  const other = aPortal({ builtInPage: true });
  const quiet = await aWalk(other)('me_catalog', DAY);
  check('a report it has not happened to says nothing about a date',
    !quiet.say.includes('since'));
}

{
  const portal = aPortal({ emptyFile: true });
  const got = await aWalk(portal)('me_catalog', DAY);
  check('a file with nothing in it does not land', got.state === FAILED);
  check('and says nothing was written', got.say.includes('nothing has been written'));
}

/* ----------------------------- signing in is not this report's fault */

{
  const portal = aPortal({ signedOut: true });
  let wasItsOwnKind = false;
  let message = '';
  try {
    await aWalk(portal)('me_orders', DAY);
  } catch (wrong) {
    wasItsOwnKind = wrong instanceof NeedsSigningIn;
    message = wrong.message;
  }
  check('being signed out is its own kind of problem', wasItsOwnKind === true);
  check('and it says nothing can be fetched until somebody signs in',
    message.includes('until somebody does'));
  check('and that every report after it would fail the same way',
    message.includes('every report after this one'));
  check('and nothing was driven at all', portal.clicked.length === 0);
}

/* --------------------------------------------- two phases, asked once */

{
  const portal = aPortal();
  const asked = await aWalk(portal)('fk_orders', DAY);
  check('asking for a two-phase report is a success, not a failure',
    asked.state === STILL_WAITING);
  check('and it holds the day it was asked (R239), not the day it is about', asked.theirId === theDayOfTheRun());
  check('and says roughly how long it will take', asked.say.includes('30 minutes'));
  /* **AND THAT THIS SYNC COLLECTS IT AT ITS END RATHER THAN ASKING AGAIN** (A53,
   * Rumee's way), because a line that only says "asked for it" reads like
   * something went unfinished. */
  check('and that it is collected at the end of this sync rather than asked for again',
    asked.say.includes('collected at the end of this sync rather than asked for again'));
  check('and it pressed Submit', portal.clicked.includes('Submit'));
  /* **THE SMALLEST RANGE FLIPKART TAKES IS TWO DAYS**, and it names the row by
   * the END date, which is the day being fetched. */
  check('the two-day range ends on the day being fetched',
    portal.ranges[0][0] === '2026-08-25' && portal.ranges[0][1] === DAY);

  /* **NEVER ASKED TWICE.** Flipkart allows twenty requests a day and the
   * reference burned through them re-submitting reports that had worked. */
  const back = aPortal();
  const collected = await aWalk(back)('fk_orders', DAY, { askedAlready: DAY });
  check('the next run collects it', collected.state === LANDED);
  check('and never presses Submit again', !back.clicked.includes('Submit'));

  /* A one-shot report handed a stale in-flight id simply fetches -- the safer
   * way round. */
  const one = aPortal();
  check('a one-shot report handed a stale id just fetches',
    (await aWalk(one)('me_catalog', DAY, { askedAlready: 'anything' })).state === LANDED);
}

/* ------------------------------------------------ a recipe that is wrong */

{
  const portal = aPortal();
  const got = await aWalk(portal)('me_nonsense', DAY);
  check('a report nobody has heard of is a failure, not a crash', got.state === FAILED);
  check('and says the browser door does not know how to fetch it',
    got.say.includes('browser door knows how to fetch'));
  check('and nothing was driven at all', portal.went.length === 0);
}

{
  const portal = aPortal();
  const got = await aWalk(portal)('bad_recipe', DAY);
  check('a bad step is a fault in the product and says so', got.state === FAILED);
  check('rather than reading as the platform having changed',
    got.say.includes('This recipe is wrong'));
}

{
  const portal = aPortal();
  const got = await aWalk(portal)('no_file', DAY);
  check('a recipe that never takes a file is a fault in the recipe', got.state === FAILED);
  check('and says which end of it is missing',
    got.say.includes('missing its last step'));
}

{
  const walking = theWalk({
    door: aPortal().door, book: BOOK, say: () => {}, putTheFile: async () => ({}),
    armTheCatcher: async () => {}, pause: () => {},
    addToTheList: async () => ({ size: 0 }),
  });
  const got = await walking('me_orders', DAY, { panel: '' });
  check('a Meesho report with no panel name is a failure', got.state === FAILED);
  check('and says the panel name is the seller\'s own data',
    got.say.includes("seller's own data"));
  /* **WHILE FLIPKART NEEDS NONE.** A requirement of one platform must not be
   * applied to the other. */
  /* **WALKED IN TURNS, because a Flipkart recipe really goes somewhere** and a
   * single call now answers "carrying on" rather than an outcome. Left as one
   * call this read as a failure, which is the harness lying about the product. */
  const fk = aPortal();
  check('while a Flipkart one needs no panel name at all',
    (await aWalk(fk)('fk_orders', DAY, { panel: '', askedAlready: DAY })).state === LANDED);
}

{
  /* The walk cannot be built without its four parts. */
  const refused = (fn) => { try { fn(); return ''; } catch (e) { return e.message; } };
  const put = async () => ({});
  const arm = async () => {};
  check('a walk with no door is refused',
    refused(() => theWalk({ book: BOOK, say: () => {}, putTheFile: put, armTheCatcher: arm }))
      .includes('door to the page'));
  check('a walk with no recipes is refused',
    refused(() => theWalk({ door: {}, say: () => {}, putTheFile: put, armTheCatcher: arm }))
      .includes('book of recipes'));
  check('a walk with nowhere to say what it is doing is refused',
    refused(() => theWalk({ door: {}, book: BOOK, putTheFile: put, armTheCatcher: arm }))
      .includes('say what it is doing'));
  /* **AND A WALK WITH NOWHERE TO PUT THE FILE IS REFUSED, which is the whole of
   * what was wrong.** It fetched the seller's report, counted the bytes,
   * reported LANDED and dropped them -- and it looked exactly like working. */
  check('A WALK WITH NOWHERE TO PUT THE FILE IS REFUSED',
    refused(() => theWalk({ door: {}, book: BOOK, say: () => {}, armTheCatcher: arm }))
      .includes('somewhere to put the file'));
  check('and the refusal says what would otherwise happen, not just that it is missing',
    refused(() => theWalk({ door: {}, book: BOOK, say: () => {}, armTheCatcher: arm }))
      .includes('report that it had landed'));
  /* **AND A WALK WITH NO WAY OF ARMING THE CATCHER IS REFUSED (A44).** It would
   * fetch every report that comes down as a download and quietly never notice
   * one the page builds inside itself -- which reads as a portal that renamed a
   * button, and sent a month of diagnosis at the wrong thing once already. */
  check('A WALK WITH NO WAY OF ARMING THE CATCHER IS REFUSED',
    refused(() => theWalk({ door: {}, book: BOOK, say: () => {}, putTheFile: put }))
      .includes('arming the catcher'));
  check('and that refusal says what would otherwise go missing',
    refused(() => theWalk({ door: {}, book: BOOK, say: () => {}, putTheFile: put }))
      .includes('would never arrive'));
}

/* ------------------------------------- THE BYTES ACTUALLY GO SOMEWHERE (D171)
 *
 * **`extension/drive.js` IS 24 KB, 66 CHECKS, FINISHED -- AND WAS IMPORTED BY
 * NOTHING BUT ITS OWN TEST FILE.** The walk took the file and dropped it. So no
 * report a browser fetched had ever reached a real Drive, and a seller who had
 * set everything up correctly would still have seen Amazon and nothing else:
 * `me_orders` and `fk_orders` come this way, and the nightly run was reading
 * folders the browser never put anything in.
 */
{
  const portal = aPortal();
  const got = await aWalk(portal)('me_orders', DAY);
  check('THE FILE THE WALK TOOK IS ACTUALLY PUT SOMEWHERE', portal.putAway.length === 1);
  check('and it is the bytes that came back, not a count of them',
    portal.putAway.length === 1 && portal.putAway[0].size === 5);
  check('and it is put away under the report it belongs to',
    portal.putAway.length === 1 && portal.putAway[0].reportId === 'me_orders');
  /* **THE NAME IS THE PYTHON'S RULE, and it is not decoration**: the nightly run
   * takes the day out of the NAME and refuses a file that has none, so a name
   * invented here is a file that can never be read back out of the folder. */
  check('AND UNDER THE NAME THE NIGHTLY RUN CAN READ THE DAY OUT OF',
    portal.putAway.length === 1
    && portal.putAway[0].fileName === `meesho_me_orders_${DAY}.csv`);
  check('and the walk says it landed, and says where',
    got.state === LANDED && got.fileName === `meesho_me_orders_${DAY}.csv`
    && got.say.includes("seller's Drive"));
}

{
  /* **A DRIVE THAT REFUSED IS THIS REPORT'S FAILURE, NOT A LANDING.** Reported
   * as landed, the day would be written down as fetched and never tried again --
   * and the file would be nowhere. */
  const portal = aPortal({ driveRefuses: 'the seller has run out of Drive' });
  const got = await aWalk(portal)('me_orders', DAY);
  check('A FILE THAT COULD NOT BE PUT IN THE DRIVE IS NOT REPORTED AS LANDED',
    got.state === FAILED);
  check('and the reason Drive gave is carried, not replaced with one of ours',
    got.say.includes('run out of Drive'));
  check('and it still says how many bytes came back, so it is plain the fetch worked',
    got.say.includes('5 bytes'));
  check('and nothing was put away', portal.putAway.length === 0);
}

{
  /* **A SIGN-IN PAGE IS NEVER PUT IN THE SELLER'S DRIVE AS THEIR DAY'S REPORT.**
   *
   * **THE GUARD EXISTED AND SAT ON ONE OF THREE PATHS.** `content.js` applied
   * `looksLikeAPage` only to its own fallback fetch; the background's fetch and
   * the blob the page catches went straight past it. That cost nothing while the
   * bytes were being dropped on the floor -- **the moment they started reaching
   * Drive it became the difference between a clean failure and a sign-in page
   * filed as the day's report.** */
  const portal = aPortal({ signInPage: true });
  const got = await aWalk(portal)('me_orders', DAY);
  check("A SIGN-IN PAGE IS NOT PUT IN THE DRIVE AS THE DAY'S REPORT",
    got.state === FAILED && portal.putAway.length === 0);
  check('and it says the browser has been signed out, not that the report is broken',
    got.say.includes('signed this browser out'));
  check('and it says the bytes were thrown away rather than filed',
    got.say.includes('thrown away'));
}

{
  /* **A REPORT THE BOOK SAYS NOTHING ABOUT IS NOT GIVEN A MADE-UP NAME.** A file
   * in the seller's Drive under a name the scheduled sync cannot read the day out
   * of sits there for ever while the ledger stays empty. */
  const bookWithNoNames = { ...BOOK, fileNames: {} };
  const portal = aPortal();
  const got = await aWalk(portal, bookWithNoNames)('me_orders', DAY);
  check('A REPORT WITH NO NAME IN THE BOOK IS A FAILURE, NOT A GUESSED NAME',
    got.state === FAILED && got.say.includes('is called'));
  check('and nothing is put away under a name nobody decided',
    portal.putAway.length === 0);
  check('the name is worked out from the book, never from anything in this file',
    theFileName(BOOK, 'me_orders', DAY) === `meesho_me_orders_${DAY}.csv`
    && theFileName(BOOK, 'me_orders', '') === ''
    && theFileName(BOOK, 'nothing_like_this', DAY) === ''
    && theFileName({}, 'me_orders', DAY) === '');
}

{
  /* ---------- THE DAY IS ASKED SOMETHING BEFORE IT BECOMES A FILE NAME (A33)
   *
   * **THE DAY IS THE ONE THING IN A WALK THAT NOBODY IN THIS REPOSITORY WROTE.**
   * It arrives as an argument to `startTheNight`, crosses the night's record and
   * the background's messages, and comes out in TWO places: the address a step
   * goes to, and the NAME the file is put away under. `theFileName` asked only
   * that it was not empty, so `05/09/2026` made `me_orders_05/09/2026.csv` --
   * and `landing.data_date_in` reads a day back out of a name with
   * `(\d{4}-\d{2}-\d{2})` and answers None for that one. **A file whose name has
   * no day in it is a file no reader can ever reach**, which is what
   * `landing.undated` exists for: seven real files sat like that for six weeks.
   */
  check('a day written the platform\'s way, not the run\'s, is refused',
    whyTheDayIsRefused('05/09/2026') !== null);
  check('and so is one with nothing in it at all', whyTheDayIsRefused('') !== null);
  check('and so is one that is the right shape and not a real day',
    whyTheDayIsRefused('2026-02-31') !== null);
  check('and a real day is not refused', whyTheDayIsRefused(DAY) === null);
  /* **AND A DAY WITH ANYTHING ROUND IT IS REFUSED RATHER THAN TIDIED (A33R).**
   * The first version of this guard trimmed before testing, so `" 2026-09-08 "`
   * came back good -- and `filledIn` then put the spaces straight into the
   * address a step goes to, because the caller uses the value it was HANDED and
   * not the tidy copy the guard made. **A guard that answers about a value
   * nobody uses is the fault this whole session is about.** Found by an
   * independent reviewer, not by these checks. */
  check('a day with spaces round it is refused, not quietly tidied',
    whyTheDayIsRefused(` ${DAY} `) !== null
    && whyTheDayIsRefused(`
${DAY}`) !== null
    && whyTheDayIsRefused(`${DAY}	`) !== null);
  check('and one that is only whitespace is refused too',
    whyTheDayIsRefused('   ') !== null);
  /* **AND THE ONE THAT MATTERS: IT IS REFUSED BEFORE A REPORT IS SPENT ON IT.**
   * The seller's Reports Centre allows twenty requests a day. */
  const portal = aPortal();
  const wrongDay = await aWalk(portal)('me_orders', '05/09/2026');
  check('A WALK GIVEN A DAY THE RUN CANNOT READ BACK FAILS BEFORE IT FETCHES',
    wrongDay.state === FAILED && wrongDay.say.includes('05/09/2026'));
  check('and nothing is put away under a name nothing would ever open',
    portal.putAway.length === 0);
  /* **AND `theFileName` ASKS THE SAME QUESTION, so a caller reaching it another
   * way gets the same answer rather than a name with a slash in it.** */
  check('and the name is never built out of a day like that',
    theFileName(BOOK, 'me_orders', '05/09/2026') === ''
    && theFileName(BOOK, 'me_orders', '2026-02-31') === '');
}

{
  /* ---------- ONE DAY, WRITTEN THE WAY ONE PORTAL WRITES IT (A52)
   *
   * **THE RULE IS NOT IN THIS FILE AND IT IS NOT IN `walk.js` EITHER.** It comes
   * out of `autosync/recipes.py` through `tools/export_recipes.py` -- one entry
   * per portal, carrying that portal's month names and whether a day under ten
   * takes a leading nought. Asked directly here, of the stand-in book whose
   * month names are nothing like the real ones, so nothing can pass by knowing
   * what a real month is called.
   *
   * **THE EXPECTED WORDS ARE WRITTEN OUT BY HAND**, never built from the same
   * parts the answer is built from -- that would be an echo rather than a second
   * opinion. */
  check('a day is written every way the portal that crossed writes one',
    JSON.stringify(theDaysInWords(BOOK, 'loud', '2026-08-26'))
    === JSON.stringify(['26 AUGU 2026', 'AUGU/26']));
  check('and the nought is the SHAPE\'s, kept on a day under ten',
    theDaysInWords(BOOK, 'loud', '2026-09-05')[0] === '05 SEPT 2026');
  check('while a shape that drops it drops it',
    theDaysInWords(BOOK, 'quiet', '2026-09-05')[0] === '5 se 2026');
  check('and the same day reads differently for the two of them',
    theDaysInWords(BOOK, 'loud', '2026-01-01')[0] === '01 JANU 2026'
    && theDaysInWords(BOOK, 'quiet', '2026-01-01')[0] === '1 ja 2026');
  /* **THE TWO PIECES ADDED FOR AMAZON'S NUMERIC ROW DATES (N018, 26 Oct 2026)**: a two-digit year (`{yy}`) and a month with no nought (`{m}`). Written out by hand, with a stand-in book
   * so nothing passes by knowing what the real one holds. */
  const NUMERIC = { daysInWords: { numeric: { months: [], spellings: ['{dd}/{mm}/{yy}', '{d}/{m}/{yyyy}'] } } };
  check('a day is also written with a two-digit year and a month with no nought (Amazon\'s order and statement rows)',
    JSON.stringify(theDaysInWords(NUMERIC, 'numeric', '2026-09-06')) === JSON.stringify(['06/09/26', '6/9/2026'])
    && JSON.stringify(theDaysInWords(NUMERIC, 'numeric', '2026-10-26')) === JSON.stringify(['26/10/26', '26/10/2026']));
  check('the last month of the year is the last one in the list, not one past it',
    theDaysInWords(BOOK, 'quiet', '2026-12-31')[0] === '31 dc 2026');
  /* **SEVERAL SPELLINGS, NOT ONE, and the second one proves the walk reads the
   * whole list rather than the first entry.** Neither real portal writes a day
   * only one way, and the working reference builds five on Flipkart and six on
   * Meesho rather than choosing between them. */
  check('a portal that writes a day two ways answers with both',
    theDaysInWords(BOOK, 'loud', '2026-08-26').length === 2);
  check('and the second one is built from the same crossed month names',
    theDaysInWords(BOOK, 'loud', '2026-08-26')[1] === 'AUGU/26');
  /* **A PIECE NOBODY FILLS IN STAYS ON THE PAGE AS ITS OWN CHARACTERS**, and the
   * lookup then narrows to a row nothing carries. The padded day and the plain
   * one are asked for together because they are the pair most easily read as
   * one. */
  check('a shape naming both the padded day and the plain one fills both',
    theDaysInWords({ daysInWords: { one: { months: BOOK.daysInWords.quiet.months,
      spellings: ['{dd}{d}'] } } }, 'one', '2026-06-05')[0] === '055');
  /* **A PORTAL THAT DID NOT CROSS IS A REFUSAL, NOT A FALLBACK.** Filled in with
   * anything else, the lookup narrows to a row the page does not carry and the
   * night reports a renamed button. */
  const refused = (whose) => {
    try {
      theDaysInWords(BOOK, whose, DAY);
      return '';
    } catch (wrong) {
      return wrong.message;
    }
  };
  check('a portal the book says nothing about is refused, by name',
    refused('nobody').includes('"nobody"'));
  check('and so is a lookup that never said whose wording it meant',
    refused('') !== '' && refused(undefined) !== '');
}

{
  /* ---------- HOW BIG IS WORTH CARRYING AT ALL (A33)
   *
   * **THE BYTES DO NOT GO STRAIGHT TO DRIVE FROM HERE.** They cross to the
   * background half as a message, and a message is turned into text on the way
   * -- one number and one comma per byte -- so a 40 MB file crosses as roughly
   * 160 MB. The catcher already refuses a file this big; the take-file half,
   * which is the OTHER way a file arrives, was refused by nothing at all.
   *
   * **HIS REAL FILES ARE ONE TO A HUNDRED KILOBYTES, WHICH IS WHY THIS NEEDED
   * WRITING DOWN RATHER THAN LEAVING TO BE NOTICED.** */
  /* **A REAL ARRAY OF REAL BYTES, allocated rather than pretended at.** A
   * stand-in with a `length` and nothing behind it would pass this check and
   * tell us nothing about what the walk does with a file that big. */
  const huge = aPortal({ bytes: new Uint8Array(TOO_BIG_TO_CARRY + 1) });
  const tooBig = await aWalk(huge)('me_orders', DAY);
  check('A FILE TOO BIG TO CARRY ACROSS IS REFUSED, AND SAYS HOW BIG IT WAS',
    tooBig.state === FAILED && tooBig.say.includes(String(TOO_BIG_TO_CARRY + 1)));
  check('and nothing that big is handed to the browser half',
    huge.putAway.length === 0);
  check('and the walk still names the file it was about, so the failure can be read',
    tooBig.fileName === `meesho_me_orders_${DAY}.csv`);
}

{
  /* **A FAILURE THE BOOK HAS NO WORDS FOR IS SAID PLAINLY, NOT INVENTED.** A
   * reassuring sentence nobody can trace back is worse than an awkward one. */
  const thin = { recipes: BOOK.recipes, whatItMeans: {}, buildsInThePageSince: {} };
  const portal = aPortal({ matches: { 'Download Orders Data': 0 } });
  const got = await aWalk(portal, thin)('me_orders', DAY);
  check('a failure the recipe file has no words for says exactly that',
    got.say.includes('no explanation in the recipe file'));
}

/* ------------------------------------- D200: a walk that outlives its own page */

/* **THE FAULT THESE EXIST FOR.** The walk runs inside the portal's own page and
 * its first `go` destroys that page. Three walks died on his own Meesho panel on
 * 5 September with "the message channel closed before a response was received",
 * which is what a page torn down mid-sentence looks like from the other side.
 * Every check below would have gone red on the old shape. */

{
  const portal = aPortal();
  const walking = theWalk({
    door: portal.door, book: BOOK, say: () => {}, putTheFile: portal.putTheFile,
    armTheCatcher: portal.armTheCatcher,
    addToTheList: async () => ({ size: 0 }),
  });
  const first = await walking('me_orders', DAY, { panel: PANEL });
  check('going somewhere ends the turn rather than carrying on in a page that is gone',
    hasNotFinished(first));
  /* **NO `state` AT ALL, and that is the safety rather than a tidiness.**
   * Everything downstream reads `state` first. A thing without one cannot be
   * filed as an outcome by anybody, however carelessly it is passed on. */
  check('and it is not any kind of answer -- it carries no state for anything to read',
    first.state === undefined);
  check('and it says where the next page picks the walk up', first.at === 1);
  check('and the walk really did go somewhere before saying so', portal.went.length === 1);
  check('and it handed that same number to the background, which is all that survives',
    portal.handedOver.join(',') === '1');
  /* **NOTHING PAST THE `go` RAN.** In a real Chrome nothing COULD have; a walk
   * that clicked here would be clicking in a page that no longer exists. */
  check('and nothing after it was done, because there was no page left to do it in',
    portal.clicked.length === 0 && portal.tookFile === 0);
}

check('a walk still going is told apart from one that landed',
  hasNotFinished({ carryingOn: 'carrying-on', at: 3 })
  && !hasNotFinished({ state: LANDED })
  && !hasNotFinished(null));

{
  /* **PICKED UP WHERE IT WAS LEFT, and the steps before it are NOT done again.**
   * Done again, the download menu the first page opened is opened a second time
   * -- which closes it -- and the export is asked for twice. */
  const portal = aPortal();
  const walking = theWalk({
    door: portal.door, book: BOOK, say: () => {}, putTheFile: portal.putTheFile,
    armTheCatcher: portal.armTheCatcher,
    addToTheList: async () => ({ size: 0 }),
  });
  const got = await walking('me_orders', DAY, { panel: PANEL, startAt: 1 });
  check('a walk picked up part way through finishes', got.state === LANDED);
  check('and it does not go anywhere a second time', portal.went.length === 0);
  check('and it clicks each thing once, not twice',
    portal.clicked.join(',') === 'Download Orders Data,Export data,Download');
}

{
  /* **THREE PAGES AND TWO TEARDOWNS, which is the real `me_orders`.** A walk
   * that survived only its FIRST teardown would pass every other check here and
   * still die on the one recipe that goes somewhere twice -- and that is exactly
   * the shape of "it worked once while somebody watched". */
  const portal = aPortal();
  const got = await aWalk(portal)('me_two_pages', DAY);
  check('a recipe that goes somewhere twice still lands', got.state === LANDED);
  check('and it took three pages to do it, one per turn', portal.turns === 3);
  check('and the place was handed over at each teardown, never the same number twice',
    portal.handedOver.join(',') === '1,4');
  check('and nothing was clicked twice across the three pages',
    portal.clicked.join(',') === 'Export data,Download');
}

{
  /* **THE SESSION ENDING BETWEEN TWO PAGES IS NOT A BROKEN BUTTON.** It is the
   * one failure that is nobody's report's fault, and calling it anything else
   * buries the only thing a person has to do. */
  /* **THE THIRD PAGE, so two pages of real work have already happened.** Caught
   * on the very first page this would prove nothing about a walk in flight. */
  const portal = aPortal({ signedOutFromTurn: 3 });
  let said = '';
  try {
    await aWalk(portal)('me_two_pages', DAY);
  } catch (wrong) {
    said = wrong instanceof NeedsSigningIn ? wrong.message : `the wrong kind: ${wrong.message}`;
  }
  check('a session that expires half way through a walk is caught on the next page',
    said.includes('asking to be signed in to'));
  check('and it is caught before anything on that page is clicked, the earlier work done',
    portal.clicked.join(',') === 'Export data');
}

{
  /* **A RECIPE THAT IS WRONG BEFORE THE RESUME POINT IS STILL REFUSED.** The
   * steps already walked are still read: a fault in the product must be found on
   * the night it exists, not on whichever later night a walk happens to start
   * from step nought. */
  const portal = aPortal();
  const bent = {
    ...BOOK,
    recipes: {
      ...BOOK.recipes,
      me_two_pages: {
        ...BOOK.recipes.me_two_pages,
        toTake: BOOK.recipes.me_two_pages.toTake.map(
          (one, at) => (at === 0 ? { ...one, do: 'teleport' } : one)
        ),
      },
    },
  };
  const walking = theWalk({
    door: portal.door, book: bent, say: () => {}, putTheFile: portal.putTheFile,
    armTheCatcher: portal.armTheCatcher,
    addToTheList: async () => ({ size: 0 }),
  });
  const got = await walking('me_two_pages', DAY, { panel: PANEL, startAt: 4 });
  check('a bad step before the resume point is still a refusal, not skipped past',
    got.state === FAILED && got.say.includes('This recipe is wrong'));
}

{
  /* **A53: A PAGE PICKED UP AFTER A `go` TO AN ADDRESS WITH `#` IS MOVED THERE
   * FIRST.** `goTo` loads only the page before the `#` now. */
  const HASHED = 'https://supplier.example.invalid/index.html#dashboard/orders?tab=all';
  const hashed = {
    ...BOOK,
    recipes: {
      ...BOOK.recipes,
      me_two_pages: {
        ...BOOK.recipes.me_two_pages,
        toTake: BOOK.recipes.me_two_pages.toTake.map(
          (one, at) => (at === 3 ? { ...one, address: HASHED } : one)
        ),
      },
    },
  };
  const walkingWith = (book, routeTo) => {
    const portal = aPortal();
    return theWalk({
      door: portal.door, book, say: () => {}, putTheFile: portal.putTheFile,
      armTheCatcher: portal.armTheCatcher, addToTheList: async () => ({ size: 0 }),
      pause: () => {}, routeTo,
    });
  };
  const routed = [];
  const keep = async ({ address }) => { routed.push(address); };
  await walkingWith(hashed, keep)('me_two_pages', DAY, { panel: PANEL, startAt: 4 });
  check('a page picked up after a go to an address with # is moved to that route first',
    routed.length === 1 && routed[0] === HASHED);
  const stayed = await walkingWith(hashed, async () => {
    throw new Error('it stayed on #dashboard/page-not-found.');
  })('me_two_pages', DAY, { panel: PANEL, startAt: 4 });
  check('and a route it cannot reach fails the report, saying where the page stayed',
    stayed.state === FAILED && stayed.say.includes('page-not-found'));
  const noWay = await walkingWith(hashed, null)('me_two_pages', DAY, { panel: PANEL, startAt: 4 });
  check('and a walk handed no way to move the page fails in words',
    noWay.state === FAILED && noWay.say.includes('no way to move the page'));
  routed.length = 0;
  await walkingWith(BOOK, keep)('me_two_pages', DAY, { panel: PANEL, startAt: 4 });
  check('while a page picked up after a go with no # is not moved', routed.length === 0);
}

{
  /* **A53: A RANGE CAN START ON AN EARLIER DAY** (Flipkart traffic, from the day
   * after the last one captured). */
  const portal = aPortal();
  const earlier = new Date(Date.parse(`${DAY}T00:00:00Z`) - 5 * 24 * 60 * 60 * 1000)
    .toISOString().slice(0, 10);
  await aWalk(portal)('me_orders', DAY, { fromDay: earlier });
  check('a report asked from an earlier day starts its range on that day and ends on the day',
    Boolean(portal.ranges[0]) && portal.ranges[0][0] === earlier && portal.ranges[0][1] === DAY);
}

{
  /* **P16 (D424): ONE REQUEST FOR SEVERAL DAYS LEAVES A FILE NAMED FOR BOTH ENDS**, and only when the
   * first day is before the last. `landing.file_name_for_range` is the same sentence in Python and
   * `export_recipes_checks.py` holds the two equal. */
  check('a range is named for both its ends',
    theFileName(BOOK, 'fk_orders', '2026-10-03', '2026-09-29') === 'flipkart_fk_orders_2026-09-29_to_2026-10-03.xlsx');
  check('a range of one day is a day file, named as ever',
    theFileName(BOOK, 'fk_orders', '2026-10-03', '2026-10-03') === 'flipkart_fk_orders_2026-10-03.xlsx'
    && theFileName(BOOK, 'fk_orders', '2026-10-03', '') === 'flipkart_fk_orders_2026-10-03.xlsx');
  check('a range the wrong way round, or not made of real days, answers no name at all',
    theFileName(BOOK, 'fk_orders', '2026-09-29', '2026-10-03') === ''
    && theFileName(BOOK, 'fk_orders', '2026-10-03', '2026-02-30') === ''
    && theFileName(BOOK, 'fk_orders', '2026-10-03', '29/09/2026') === '');
  check('31 days are named and 32 are not',
    theFileName(BOOK, 'fk_orders', '2026-10-01', '2026-09-01') !== ''
    && theFileName(BOOK, 'fk_orders', '2026-10-02', '2026-09-01') === '');
  check('days between are counted with both ends', howManyDaysBetween('2026-09-29', '2026-10-03') === 5
    && howManyDaysBetween('2026-09-30', '2026-10-01') === 2 && MOST_DAYS_IN_A_RANGE_FILE === 31);
  check('why a range is refused names the cause in words',
    String(whyTheRangeIsRefused('2026-10-03', '2026-09-29')).includes('before the last')
    && String(whyTheRangeIsRefused('2026-09-01', '2026-10-02')).includes('32 days')
    && whyTheRangeIsRefused('2026-09-29', '2026-10-03') === null);
  check('the days in a range name are every day, and a name that only looks like a range gives none and one that is not a range gives nothing to read',
    theDaysOfARangeName('a_fk_orders_2026-09-29_to_2026-10-03.xlsx').join() === '2026-09-29,2026-09-30,2026-10-01,2026-10-02,2026-10-03'
    && theDaysOfARangeName('a_fk_orders_2026-09-01_to_2026-10-02.xlsx').length === 0
    && theDaysOfARangeName('a_fk_orders_2026-10-03_to_2026-09-29.xlsx').length === 0
    && theDaysOfARangeName('a_fk_orders_2026-10-03.xlsx') === undefined);
  const portal = aPortal();
  await aWalk(portal)('me_orders', DAY, { fromDay: '2026-08-20', namedAsARange: true });
  check('A WALK TOLD THE RANGE NAMES THE FILE IT PUTS AWAY FOR BOTH ENDS',
    portal.putAway.length === 1 && portal.putAway[0].fileName === `meesho_me_orders_2026-08-20_to_${DAY}.csv`);
  const traffic = aPortal();
  await aWalk(traffic)('me_orders', DAY, { fromDay: '2026-08-20' });
  check('while a walk given a range to start from but not told to name it by one keeps the end day (traffic)',
    traffic.putAway.length === 1 && traffic.putAway[0].fileName === `meesho_me_orders_${DAY}.csv`);
}

{
  /* **A53: AT THE SIGN-IN WALL, ONE ATTEMPT -- HIS RULING.** */
  const walkWith = (door, options = {}) => {
    const portal = aPortal();
    const marks = [];
    const walking = theWalk({
      door: { ...portal.door, ...door }, book: BOOK, say: () => {}, putTheFile: portal.putTheFile,
      armTheCatcher: portal.armTheCatcher, addToTheList: async () => ({ size: 0 }), pause: () => {},
      markTriedSigningIn: async () => { marks.push(1); },
    });
    return { run: () => walking('me_orders', DAY, { panel: PANEL, ...options }), marks };
  };
  let signedIn = false;
  let tries = 0;
  const works = walkWith({
    needs_signing_in: async () => !signedIn,
    try_signing_in: async () => { tries += 1; signedIn = true; return true; },
  });
  const carried = await works.run();
  check('signed in by the one attempt, the report carries on',
    tries === 1 && works.marks.length === 1 && carried.state !== FAILED);

  let triesAgain = 0;
  const fails = walkWith({
    needs_signing_in: async () => true,
    try_signing_in: async () => { triesAgain += 1; return false; },
  });
  let paused = '';
  try { await fails.run(); } catch (wrong) { paused = wrong instanceof NeedsSigningIn ? 'paused' : ''; }
  check('an attempt that does not sign in pauses the sync for the seller, after exactly one try',
    paused === 'paused' && triesAgain === 1);

  let triesThird = 0;
  const already = walkWith({
    needs_signing_in: async () => true,
    try_signing_in: async () => { triesThird += 1; return true; },
  }, { triedSigningIn: true });
  let pausedAgain = '';
  try { await already.run(); } catch (wrong) { pausedAgain = wrong instanceof NeedsSigningIn ? 'paused' : ''; }
  check('and a page that loads after the attempt does not try again',
    pausedAgain === 'paused' && triesThird === 0);
}

/* ------------------------ a sign-in page is not a report, however big it is */

/* **`doors.js` NAMES THIS THE WORST POSSIBLE OUTCOME IN ITS OWN WORDS**: a
 * portal that has signed the browser out answers a file address with its sign-in
 * page, at 200 -- and it is a file, it has a size, and everything downstream
 * believes the day arrived. A26R4 found that the new page-side retry had
 * reopened exactly that door. */
const asBytes = (text) => new TextEncoder().encode(text);

check('a page served where a report was asked for is recognised as a page',
  looksLikeAPage(asBytes('<!DOCTYPE html><html><body>Sign in')));
check('and so is one with no doctype', looksLikeAPage(asBytes('<html lang="en">')));
/* **LEADING SPACE AND CAPITALS ARE HOW THIS GETS PAST A LOOSER TEST.** */
check('and one that begins with whitespace or capitals',
  looksLikeAPage(asBytes('\n  <!doctype HTML>')));
check('and any other markup a portal might answer with',
  looksLikeAPage(asBytes('<?xml version="1.0"?><error>')));

/* **AND EVERY REAL FILE THIS PRODUCT FETCHES IS LEFT ALONE.** A guard that
 * refused a real report would lose the day just as surely as one that let a page
 * through, and it would be blamed on the platform. */
check('a spreadsheet is not a page', !looksLikeAPage(new Uint8Array([80, 75, 3, 4, 20, 0])));
check('a csv is not a page', !looksLikeAPage(asBytes('Order Id,SKU,Quantity\n123,ABC,2')));
check('and a csv whose first column happens to be angle-bracketed is judged on its first byte',
  !looksLikeAPage(asBytes('Date,Views\n2026-09-05,9200')));
check('and nothing at all is not a page either, because it is a different failure',
  !looksLikeAPage(new Uint8Array(0)) && !looksLikeAPage(null));
check('a PDF, a picture or a program is refused as not-a-report, whatever it was called',
  looksLikeAPage(asBytes('%PDF-1.7 a bank statement'))
  && looksLikeAPage(new Uint8Array([0x89, 0x50, 0x4e, 0x47, 13, 10]))
  && looksLikeAPage(new Uint8Array([0xff, 0xd8, 0xff, 0xe0]))
  && looksLikeAPage(asBytes('GIF89a'))
  && looksLikeAPage(new Uint8Array([0x4d, 0x5a, 0x90, 0])));
check('and an old-format spreadsheet, a zip and a csv that merely starts with letters are still taken',
  !looksLikeAPage(new Uint8Array([0xd0, 0xcf, 0x11, 0xe0, 0xa1]))
  && !looksLikeAPage(asBytes('Pending,Order,1,2'))
  && !looksLikeAPage(asBytes('MY ORDER,SKU,1,2')));

/* --------------- somebody else's script on the same page as the report */

/* **THE HARM THESE ARE ABOUT, SAID ONCE.** A file the page builds inside itself
 * can only be noticed from inside that page, beside the portal's own code and
 * whatever adverts it carries. If something else on that page gets a file of its
 * own caught instead, those bytes go on to `land-the-file`, `drive.js` REPLACES
 * the genuine file of that day under the genuine report name, and the Python
 * reads it into the seller's ledger as real sales. **It is not a crash. It is
 * wrong money in a seller's books, silently, under a real report name.**
 *
 * **AND THE STAND-IN IS DELIBERATELY HARSHER THAN A REVIEWER WOULD BE.** The
 * page's own scripts get a turn at every await the walk makes, because in a real
 * Chrome they do. */

{
  /* **THE WIDE WINDOW: armed at the start of the turn, and the file not taken
   * until the last step.** In between the page draws itself -- 10 to 25 seconds
   * measured on his own account -- and every one of those seconds is a moment
   * something else on the page can hand over a file and be caught. */
  const portal = aPortal({
    theFileIsBuiltInThePage: true,
    alsoOnThePage: ['while the page is drawing'],
  });
  const came = await aWalk(portal)('me_catalog', DAY);
  check("a file handed over by something else on the page while the page is still drawing "
    + "does not reach the seller's Drive",
    portal.putAway.every((one) => one.startsWith !== 9));
  check('and the genuine file is the one that lands',
    came.state === LANDED && came.size === 5 && portal.putAway.length === 1);
}

{
  /* **THE NARROW WINDOW, AND IT IS STILL OPEN.** Arming is a round trip to the
   * background; the page's own scripts run during it. A script that simply keeps
   * calling `URL.createObjectURL` is caught the instant the catcher is armed,
   * however close to the click that arming happens.
   *
   * **THIS CHECK ASSERTS THE FAULT, NOT THE FIX, AND THAT IS DELIBERATE.** It is
   * written the way `background.test.js` pins the download-cancel not surviving
   * the walk: a known fault, held in place so it cannot quietly change. **THE DAY
   * THE HOLE IS REALLY CLOSED THIS GOES RED** -- and then it is rewritten inside
   * that change, never deleted for going red. */
  const portal = aPortal({
    theFileIsBuiltInThePage: true,
    alsoOnThePage: ['the instant it is armed'],
  });
  await aWalk(portal)('me_catalog', DAY);
  check('AND THE HOLE IS NOT CLOSED: a script that hands over a file the instant the catcher '
    + "is armed still reaches the seller's Drive, however late the arming happens",
    portal.putAway.some((one) => one.startsWith === 9));
}

{
  /* **A SLOW PORTAL ON A SLOW MORNING, WHICH IS THE OTHER HALF OF THE ANSWER.**
   * Narrowing WHEN a catch is believed is only worth having if it cannot lose a
   * genuine file, and the two obvious narrowings -- "only within N seconds of the
   * click" and "only while the page is quick" -- both lose one on a real seller's
   * Meesho at nine in the morning.
   *
   * **SO THIS IS THE CHECK THAT A CLOCK WOULD FAIL.** The portal takes its time
   * drawing AND takes its time between the click and the file, and the file still
   * lands. Nothing in what is believed measures time. */
  const portal = aPortal({
    theFileIsBuiltInThePage: true,
    slowToDraw: 60,
    slowToBuildTheFile: 250,
  });
  const came = await aWalk(portal)('me_catalog', DAY);
  check('a portal that is slow to draw and slow to build the file still lands it',
    came.state === LANDED && came.size === 5);
  check("and nothing in what is believed measures time, so a slow morning cannot lose a day",
    portal.putAway.length === 1 && portal.putAway[0].startsWith === 1);
}

{
  /* **WHERE THE ARMING SITS IN THE ORDER, WHICH IS THE WHOLE OF THIS CHANGE.**
   * The lookup can wait out its whole patience; the arming must come after it and
   * immediately before the click, because the click is what makes the page build
   * the file and there is no later moment. */
  const portal = aPortal({ theFileIsBuiltInThePage: true });
  await aWalk(portal)('me_catalog', DAY);
  const order = portal.whatHappened.join(' -> ');
  check('the catcher is armed after the lookup and immediately before the click that '
    + 'builds the file',
    order.includes('found Download -> armed -> clicked Download -> took the file'));
  /* **A RE-ARM, NOT A MOVE, AND THAT IS DELIBERATE.** The turn still arms at its
   * start, because the same message is what arms the download-cancel in the
   * background half and moving THAT is a different change with a different risk.
   * What closes the wide window is the SECOND arming: `content.js` throws away
   * whatever it is holding and starts waiting for a new secret, so a file caught
   * while the page was drawing is not merely disbelieved -- it is gone. */
  check('and it is armed again for the file even though the turn armed once already, so a file '
    + 'caught while the page was drawing is thrown away',
    order.indexOf('armed') < order.indexOf('found Download')
    && order.lastIndexOf('armed') > order.indexOf('found Download'));
}

{
  /* **AND IT FAILS CLOSED.** If the arming itself cannot be done -- the
   * background half being restarted is the ordinary reason -- `content.js` is
   * left waiting for nothing and refuses every message, including one the
   * earlier arming would have believed. **Falling back to the older secret would
   * be the one thing this change exists to stop**, so the walk stops instead and
   * the report fails out loud. */
  const portal = aPortal({ theFileIsBuiltInThePage: true });
  const walking = theWalk({
    door: portal.door, book: BOOK, say: () => {}, putTheFile: portal.putTheFile,
    armTheCatcher: async () => { throw new Error('The browser half is restarting.'); },
    addToTheList: async () => ({ size: 0 }),
  });
  let stoppedWith = '';
  try {
    await walking('me_catalog', DAY, { panel: PANEL, startAt: 1 });
  } catch (wrong) {
    stoppedWith = (wrong && wrong.message) || '';
  }
  check('an arming that cannot be done stops the walk out loud rather than taking the file '
    + 'on an older secret',
    stoppedWith.includes('restarting') && portal.putAway.length === 0);
}

/* ------------- a step that only waits, and a menu shut and opened again */

/* Both of these are one recipe's steps swapped for the shape being asked about,
 * so nothing here depends on his real book -- `extension/recipes.test.js` drives
 * the real one. */
const bookWhere = (toTake) => ({
  ...BOOK,
  recipes: { ...BOOK.recipes, me_orders: { ...BOOK.recipes.me_orders, toAsk: [], toTake } },
});

/* **EVERY NUMBER HERE IS ONE HIS BOOK DOES NOT USE, AND THAT IS THE POINT.**
 * His orders recipe waits 35, shuts for 30 and tries 6 times. A walk that
 * ignored the recipe and carried those three numbers of its own would pass every
 * check written against them and fail nothing. So nothing below uses one:
 * eleven seconds, three seconds, twice, and seven seconds of patience.
 * `extension/recipes.test.js` drives his real book with his real numbers. */
const ODD = { patience: 7, times: 2, after: 3, waitFor: 11 };

{
  /* **THE WALK REALLY PASSES THE TIME, AND LOOKS AT NOTHING WHILE IT DOES.** A
   * `wait` that quietly did nothing would leave a recipe reading as though it
   * had waited for the platform to finish, and reloading the page instantly --
   * which is the fault it exists to fix, wearing the fix's own name.
   *
   * **THE STEP BEFORE IT LOOKS FOR SOMETHING, and it is there so this can go
   * red.** With the wait first in the list, "it looked at nothing before it" is
   * true of any wait at all -- there was nothing before it to look with. Sat
   * between two lookups, a wait that peeked at the page shows up. */
  const portal = aPortal();
  const got = await aWalk(portal, bookWhere([
    step({ do: 'wait-for', find: find('Ready'), why: 'waiting for the page to draw' }),
    step({ do: 'wait', patience: ODD.waitFor, why: 'waiting while the platform builds the file' }),
    step({ do: 'take-file', find: find('Download'), why: 'taking the finished file' }),
  ]))('me_orders', DAY);
  check('a step that only waits waits, and for exactly as long as the recipe says',
    got.state === LANDED && portal.waited.length === 1 && portal.waited[0] === ODD.waitFor);
  check('and it looked at nothing while it did, because there was nothing to look at',
    portal.whatHappened.join(' -> ').includes(
      `found Ready -> waited ${ODD.waitFor} -> found Download`));
}

{
  /* **A FILE THAT IS NOT IN THE LIST YET IS STILL FETCHED.** Meesho draws that
   * list as the download menu opens, so an open menu shows what was ready at
   * that moment and never changes -- five minutes of looking at it is five
   * minutes of looking at the same picture. The reference shuts it by clicking
   * where nothing is, leaves it shut, looks the opener up again and presses it
   * once. */
  const portal = aPortal({ appearsAfterReopens: 2 });
  const got = await aWalk(portal, bookWhere([
    step({
      do: 'take-file', find: find('Download'), patience: ODD.patience,
      why: 'taking the finished file',
      lookAgain: { by: find('Download Orders Data'), times: ODD.times, after: ODD.after },
    }),
  ]))('me_orders', DAY);
  check('a file not in the list yet is still fetched, by shutting the menu and opening it again',
    got.state === LANDED);
  /* **THE ORDER IS THE CHECK, AND IT IS THE REFERENCE'S ORDER, ALL FOUR PARTS OF
   * IT.** Shut it, wait while it is shut, look the opener up AGAIN, press it
   * once. A round that waited on the OPEN menu would read "clicked Download
   * Orders Data -> waited 3 -> clicked away" and match none of this; so would a
   * round that pressed the opener twice and shut nothing; and so would one that
   * pressed at the opener without looking for it first. */
  check('and each round was: clicked away, left shut, looked again, opened again',
    portal.whatHappened.join(' -> ').split(
      `clicked away -> waited ${ODD.after} -> found Download Orders Data`
      + ' -> clicked Download Orders Data'
    ).length - 1 === ODD.times);
  /* **AND THE STAND-IN COUNTED THE SHUTTING, NOT THE CLICKING.** Its list only
   * reappears once the menu has genuinely been shut and opened again, which is
   * why a loop that pressed the opener twice cannot reach this line at all. */
  check('and the menu really was shut and reopened, not merely pressed at',
    portal.clickedAway === ODD.times && portal.reopened === ODD.times);
  check(`and how long it was left shut is the recipe's, not a number inside the walk`,
    portal.waited.length === ODD.times && portal.waited.every((one) => one === ODD.after));
  /* **AND THAT STEP'S OWN PATIENCE WENT TO BOTH ITS LOOKUPS** -- the one for the
   * file and the one that checks the opener is still there. */
  check(`and the patience on both lookups is the recipe's too`,
    portal.patienceTold.filter(([call]) => call === 'find')
      .every(([, one]) => one === ODD.patience));
}

{
  /* **AND IT GIVES UP.** A menu reopened until morning holds the night on one
   * report, and every report behind it goes unfetched. */
  const portal = aPortal({ appearsAfterReopens: 99 });
  const got = await aWalk(portal, bookWhere([
    step({
      do: 'take-file', find: find('Download', { called: 'the download menu' }),
      patience: ODD.patience, why: 'taking the finished file',
      lookAgain: { by: find('Download Orders Data'), times: ODD.times, after: ODD.after },
    }),
  ]))('me_orders', DAY);
  check('a file that never appears is a failure, not a menu reopened all night',
    got.state === FAILED);
  check('and it was tried as many times as the recipe says, no more',
    portal.clickedAway === ODD.times && portal.waited.length === ODD.times);
  check('and the failure names the thing in the words a person reads',
    got.say.includes('the download menu'));
  check('and it carries what the step was for, not a bare "nothing matched"',
    got.say.includes('taking the finished file'));
}

{
  /* **THE OPENER IS LOOKED FOR BEFORE IT IS PRESSED, AND IF IT HAS GONE THIS
   * STOPS.** The reference does exactly this (`if (!dlDropdown2) ... break`).
   * Without it the click throws straight past every failure this walk writes,
   * and the seller is told a control could not be found with no word of what was
   * being attempted -- the bare "button not found" that cost this project a
   * month. The stand-in takes the opener away the moment the menu is shut, and
   * throws at a click aimed at it, exactly as the real door does. */
  const portal = aPortal({ appearsAfterReopens: 99, openerGoesWhenShut: true });
  const got = await aWalk(portal, bookWhere([
    step({
      do: 'take-file', find: find('Download', { called: 'the download menu' }),
      patience: ODD.patience, why: 'taking the finished file',
      lookAgain: { by: find('Download Orders Data'), times: ODD.times, after: ODD.after },
    }),
  ]))('me_orders', DAY);
  check('an opener that has gone ends the walk rather than throwing out of it',
    got.state === FAILED);
  check('and it stops at the first round rather than shutting a menu that is not there again',
    portal.clickedAway === 1);
  check('and the failure still carries what the step was for',
    got.say.includes('taking the finished file'));
}

check(`nothing above ended by throwing rather than by answering -- ${THREW}`, THREW.length === 0);

{
  /* **THE TWO SIZE LIMITS ARE HELD TO EACH OTHER (A33R).** `walk.TOO_BIG_TO_CARRY`
   * says in its own words that it is "the same number `catch-blob.TOO_BIG`
   * uses", and nothing compared them: an independent reviewer changed one to
   * 8 MB and every JavaScript check in this extension stayed green. That is
   * `drive.js`'s own rule met again -- a rule SPELT differently in two places is
   * a bug nobody will ever find. */
  check('the size the walk will carry is the size the catcher will catch',
    TOO_BIG_TO_CARRY === TOO_BIG);
}

{
  /* **HIS RULING, 2026-09-14: A DAY THE PORTAL HAS NOT BUILT IS NOT A FAILURE.**
   * Measured the same day, Flipkart's Reports Centre greyed out every day after
   * the 11th. The walk refuses at the calendar -- before Submit -- and answers
   * its own state, so the night can remember the day and give back the request. */
  const portal = aPortal({ dayNotBuilt: true });
  const got = await aWalk(portal)('fk_orders', DAY);
  check('A DAY THE PORTAL HAS NOT BUILT IS ANSWERED AS NOT AVAILABLE YET, NOT AS A FAILURE',
    got.state === NOT_AVAILABLE_YET);
  check('and nothing after the calendar is pressed, so nothing was asked for',
    !portal.clicked.includes('Submit'));
  check('and it says the day will be tried again', got.say.includes('tried again on a later run'));
}

{
  /* ---- WHAT ELSE A WAIT COUNTS, POP-UPS, AND BANNERS (HIS RULING, 2026-09-14)
   *
   * **HIS WORDS:** "a banner it missed doesn't turn success into a failure", and
   * the banners the page showed go with every answer. */
  const aBook = {
    ...BOOK,
    recipes: {
      ...BOOK.recipes,
      waits_for_a_banner: {
        readyInMinutes: 5,
        toAsk: [
          step({ do: 'go', address: 'https://seller.example.invalid/asked', why: 'opening the page' }),
          step({ do: 'wait-for', find: find('successfully', { how: 'text', exact: false, called: 'the confirmation' }),
            patience: 5, why: 'confirming the request' }),
        ],
        toTake: [step({ do: 'go', address: 'https://seller.example.invalid/asked', why: 'coming back' })],
      },
      waits_exactly: {
        readyInMinutes: 5,
        toAsk: [
          step({ do: 'go', address: 'https://seller.example.invalid/asked', why: 'opening the page' }),
          step({ do: 'wait-for', find: find('Generated', { how: 'text' }), patience: 5,
            why: 'waiting for the row',
            orFind: find('Orders', { how: 'text', called: 'the request in the list' }) }),
        ],
        toTake: [step({ do: 'go', address: 'https://seller.example.invalid/asked', why: 'coming back' })],
      },
    },
  };
  const heard = aPortal({
    notOnThePage: ['successfully'], banners: [{ at: 1, words: 'Report is requested successfully.' }],
  });
  check('A LOOSE WAIT WHOSE WORDS A BANNER ALREADY SAID IS NOT A FAILURE',
    (await aWalk(heard, aBook)('waits_for_a_banner', DAY)).state === STILL_WAITING);
  check('while with no such banner it still fails, as it always did',
    (await aWalk(aPortal({ notOnThePage: ['successfully'] }), aBook)('waits_for_a_banner', DAY)).state === FAILED);
  check('A WAIT WHOSE THING IS NOT THERE IS CONFIRMED BY THE ROW IT MAY COUNT INSTEAD',
    (await aWalk(aPortal({ notOnThePage: ['Generated'] }), aBook)('waits_exactly', DAY)).state === STILL_WAITING);
  check('and by two such rows, a report asked twice for one day (R986)',
    (await aWalk(aPortal({ notOnThePage: ['Generated'], matches: { Orders: 2 } }), aBook)('waits_exactly', DAY)).state === STILL_WAITING);
  check('the confirmation shown twice confirms the request (R986)',
    (await aWalk(aPortal({ matches: { successfully: 2 } }), aBook)('waits_for_a_banner', DAY)).state === STILL_WAITING);
  check('but an exact wait is not rescued by a banner, and fails when nothing else counts',
    (await aWalk(aPortal({ notOnThePage: ['Generated', 'Orders'], banners: [{ at: 1, words: 'Generated' }] }),
      aBook)('waits_exactly', DAY)).state === FAILED);
  check('POP-UPS ARE CLOSED ONCE A PAGE, BEFORE ITS FIRST STEP', heard.closedPopUps === 1);
  const recipeOf = (id, steps) => ({ ...aBook, recipes: { ...aBook.recipes, [id]: {
    readyInMinutes: 5, toAsk: steps,
    toTake: [step({ do: 'go', address: 'https://seller.example.invalid/asked', why: 'coming back' })],
  } } });
  const goTo = step({ do: 'go', address: 'https://seller.example.invalid/asked', why: 'opening the page' });
  const press = (what) => step({ do: 'click', find: find(what, { how: 'text', called: what }), why: `pressing ${what}` });
  /* **A WAIT THAT NAMES A DAY IS NOT RESCUED BY A BANNER (AJ10, W7):** an old banner with the same words carries no day, and would pass the check for any day. */
  const namesADay = step({ do: 'wait-for', find: find('Showing for duration', { how: 'text', exact: false, near: 'Showing for duration: 31 Oct 2026' }), patience: 5, why: 'checking the day shown' });
  const saidBefore = [{ at: 1, words: 'Showing for duration: 30 Oct 2026' }];
  check('a loose wait that names a day is not counted as done by a banner saying the same words',
    (await aWalk(aPortal({ notOnThePage: ['Showing for duration'], banners: saidBefore }),
      recipeOf('names_a_day', [goTo, namesADay]))('names_a_day', DAY)).state === FAILED);
  check('while the same wait with no day named still is',
    (await aWalk(aPortal({ notOnThePage: ['Showing for duration'], banners: saidBefore }),
      recipeOf('names_no_day', [goTo, { ...namesADay, find: { ...namesADay.find, near: '' } }]))('names_no_day', DAY)).state === STILL_WAITING);
  /* **NEVER RIGHT AFTER OUR OWN CLICK (his sixth live run, 28 Oct 2026):** closing before every step shut the box the previous click had just opened, and Meesho's catalog, orders and payments failed. */
  const opens = aPortal({ closes: ['the box we just opened'] });
  const opened = await aWalk(opens, recipeOf('opens_then_presses', [goTo, press('Open the box'), press('Download'), press('Custom Date Range')]))('opens_then_presses', DAY);
  check('A CLICK THAT OPENS A BOX, THEN A PRESS INSIDE IT, SURVIVES: pop-ups are closed once on the page and never between our own steps',
    opens.closedPopUps === 1 && opens.clicked.join() === 'Open the box,Download,Custom Date Range' && opened.state === STILL_WAITING);
  /* **AMAZON'S SURVEY OPENS LATE (27 Oct 2026):** a target that cannot be found has what is in the way closed and is tried ONCE more. */
  const late = aPortal({ closes: ['a survey'], hiddenUntilClosedTwice: ['Orders'] });
  const afterTheSurvey = await aWalk(late, recipeOf('survey_late', [goTo, step({ do: 'wait-for', find: find('Orders', { how: 'text', called: 'the list' }), patience: 5, why: 'looking' })]))('survey_late', DAY);
  check('a target hidden by a pop-up that opened late is found once that pop-up is closed, and the step goes on',
    late.closedPopUps === 2 && afterTheSurvey.state === STILL_WAITING);
  const nothing = aPortal({ closes: [], hiddenUntilClosedTwice: ['Orders'] });
  const stuck = await aWalk(nothing, recipeOf('survey_late', [goTo, step({ do: 'wait-for', find: find('Orders', { how: 'text', called: 'the list' }), patience: 5, why: 'looking' })]))('survey_late', DAY);
  check('while a target that is missing with nothing to close still fails, as it always did, and is not tried again', stuck.state === FAILED && nothing.closedPopUps === 2);

  const shown = withWhatThePageShowed({ state: FAILED, say: 'could not find it.' },
    [{ words: 'Date range invalid' }, { words: 'Date range invalid' }]);
  check('A FAILURE CARRIES THE BANNERS THE PAGE SHOWED, once each',
    shown.say === 'could not find it. The page showed: "Date range invalid".' && shown.banners.length === 1);
  check('and a success carries them too',
    withWhatThePageShowed({ state: STILL_WAITING, say: 'Asked for it.' },
      [{ words: 'Report is requested successfully.' }]).say.includes('The page showed'));
  check('while an answer with no banners is left exactly as it was',
    withWhatThePageShowed({ state: FAILED, say: 'x' }, []).say === 'x');
  const stillGoing = { carryingOn: 'carrying-on', at: 2 };
  check('and a walk still carrying on is left alone', withWhatThePageShowed(stillGoing, [{ words: 'y' }]) === stillGoing);
}

{
  /* **WHICH AD CAMPAIGNS RAN, READ OUT OF THE ADS DAILY FILE (2026-09-15).** The
   * real file for the 13th, line for line and column for column as it landed in his
   * Drive -- with a stand-in campaign, name and figures, because this repository is
   * public and a seller's own campaign is not. */
  const DAILY = 'Start Time, 2026-09-13 00:00:00\nEnd Time, 2026-09-13 23:59:59\n'
    + 'Campaign ID,Campaign Name,Date,Ad Spend,Views,Clicks,Total converted units,Total Revenue (Rs.),ROI\n'
    + '0PTESTCAMP001,PLA_Campaign-Test,2026-09-13,100.00,1000,100,0,0.0000,0.0000\n';
  const COLUMNS = { idColumn: 'Campaign ID', dayColumn: 'Date' };
  check('THE CAMPAIGNS THAT RAN ARE READ OUT OF THE ADS DAILY FILE',
    JSON.stringify(theCampaignsIn(DAILY, COLUMNS, '2026-09-13')) === '["0PTESTCAMP001"]');
  check('and only the rows of that day count',
    JSON.stringify(theCampaignsIn(DAILY, COLUMNS, '2026-09-12')) === '[]');
  check('a campaign name holding a comma does not move the day into the wrong column, and each id counts once',
    JSON.stringify(theCampaignsIn('Campaign ID,Campaign Name,Date\nA1,"Diwali, big",2026-09-13\n'
      + 'A1,x,2026-09-13\nB2,y,2026-09-13\n', COLUMNS, '2026-09-13')) === '["A1","B2"]');
  check('a file with no such columns is not known, rather than none ran',
    theCampaignsIn('Date,Spend\n2026-09-13,1\n', COLUMNS, '2026-09-13') === null);
  check('and something that is not a campaign id is never kept',
    JSON.stringify(theCampaignsIn('Campaign ID,Date\n<b>x</b>,2026-09-13\n', COLUMNS, '2026-09-13')) === '[]');

  const RUN = [
    step({ do: 'go', address: 'https://seller.example.invalid/ads', why: 'opening' }),
    step({ do: 'type-in', find: find('Campaign ID'), words: '{campaign}', forEachCampaign: true, why: 'typing' }),
    step({ do: 'take-file', find: find('Download'), forEachCampaign: true, why: 'taking' }),
  ];
  const two = withEachCampaign(RUN, ['A1', 'B2']);
  check('A RUN DONE ONCE PER CAMPAIGN IS REPEATED FOR EACH, IN ORDER, WITH THE CAMPAIGN FILLED IN',
    JSON.stringify(two.map((one) => [one.do, one.words || (one.find && one.find.what) || '', one.campaign || '']))
      === JSON.stringify([['go', '', ''], ['type-in', 'A1', 'A1'], ['take-file', 'Download', 'A1'],
        ['type-in', 'B2', 'B2'], ['take-file', 'Download', 'B2']]));
  check('and each step knows which campaign of how many it is',
    two[4].campaignNumber === 2 && two[4].campaignsInAll === 2);
  check('while the recipe itself is left untouched', RUN[1].words === '{campaign}');
  check('ONE CAMPAIGN KEEPS THE REPORT\'S OWN FILE NAME',
    theCampaignsFileName('flipkart_fk_ads_overall_2026-09-13.csv', 'A1', 1)
      === 'flipkart_fk_ads_overall_2026-09-13.csv');
  check('while several carry their campaign before the extension',
    theCampaignsFileName('flipkart_fk_ads_overall_2026-09-13.csv', 'B2', 2)
      === 'flipkart_fk_ads_overall_2026-09-13_B2.csv');
  check('TYPING WITHOUT WORDS IS REFUSED, AND SO IS NAMING A CAMPAIGN OUTSIDE ITS RUN',
    Boolean(whyStepIsRefused(step({ do: 'type-in', find: find('Campaign ID') })))
    && Boolean(whyStepIsRefused(step({ do: 'type-in', find: find('Campaign ID'), words: '{campaign}' })))
    && whyStepIsRefused(step({ do: 'type-in', find: find('Campaign ID'), words: '{campaign}',
      forEachCampaign: true })) === null);
}

{
  /* **THE OVERALL REPORT, WALKED ONCE PER CAMPAIGN (2026-09-15).** */
  const notKnown = aPortal();
  const waiting = await aWalk(notKnown)('fk_ads_overall', DAY);
  check('A CAMPAIGN REPORT WHOSE CAMPAIGNS ARE NOT KNOWN YET IS NOT AVAILABLE YET, AND NOTHING IS TYPED',
    waiting.state === NOT_AVAILABLE_YET && !(notKnown.typed || []).length && notKnown.tookFile === 0);
  /* A57, Job 2: the night must be able to tell "the list was never fetched" from a
   * day the platform has not built, or it hands the day to him as "needs you". */
  check('and it says the campaign list is what is missing', waiting.listMissing === true);
  const noneRan = aPortal({ campaigns: [] });
  const nothing = await aWalk(noneRan)('fk_ads_overall', DAY);
  check('while a day no campaign ran is nothing to fetch',
    nothing.state === NOTHING_TO_FETCH && noneRan.tookFile === 0);

  const two = aPortal({ campaigns: ['A1', 'B2'] });
  const both = await aWalk(two)('fk_ads_overall', DAY);
  check('TWO CAMPAIGNS ARE TYPED, CHOSEN AND TAKEN IN TURN',
    both.state === LANDED && JSON.stringify(two.typed) === '["A1","B2"]'
    && JSON.stringify(two.clicked.filter((one) => one !== 'Download')) === '["A1","B2"]'
    && two.tookFile === 2);
  check('and each suggestion is pressed like a mouse, which is how that list picks a campaign',
    JSON.stringify(two.pressedLikeAMouse) === '["A1","B2"]');
  check('and each is its own file, named by its campaign',
    JSON.stringify(two.putAway.map((one) => one.fileName)) === JSON.stringify([
      `flipkart_fk_ads_overall_${DAY}_A1.csv`, `flipkart_fk_ads_overall_${DAY}_B2.csv`]));
  check('and the answer names both', both.say.includes('_A1.csv') && both.say.includes('_B2.csv'));
  const justOne = aPortal({ campaigns: ['A1'] });
  await aWalk(justOne)('fk_ads_overall', DAY);
  check('while one campaign keeps the report\'s own name',
    justOne.putAway.length === 1 && justOne.putAway[0].fileName === `flipkart_fk_ads_overall_${DAY}.csv`);

  const daily = aPortal({
    bytes: new TextEncoder().encode(`Campaign ID,Campaign Name,Date\nA1,x,${DAY}\nB2,y,${DAY}\n`),
  });
  const landedDaily = await aWalk(daily)('fk_ads_daily', DAY);
  check('THE ADS DAILY FILE KEEPS WHICH CAMPAIGNS RAN, AS IT LANDS',
    landedDaily.state === LANDED && daily.campaignsKept.length === 1
    && daily.campaignsKept[0].reportId === 'fk_ads_daily' && daily.campaignsKept[0].dataDate === DAY
    && JSON.stringify(daily.campaignsKept[0].campaigns) === '["A1","B2"]');
  const other = aPortal();
  await aWalk(other)('me_orders', DAY);
  check('while no other report keeps any', other.campaignsKept.length === 0);
}

{
  /* **FLIPKART'S TOP SEARCH KEYWORDS, READ OFF THE PAGE (2026-09-15).** */
  const read = aPortal();
  const landed = await aWalk(read)('fk_keywords', DAY);
  check('THE KEYWORDS READ OFF THE PAGE ARE PUT AWAY AS ONE FILE, UNDER THE REPORT\'S OWN NAME',
    landed.state === LANDED && read.putAway.length === 1
    && read.putAway[0].fileName === `flipkart_fk_keywords_${DAY}.csv`);
  const none = aPortal({ keywords: { rows: [], listings: 82, pages: 1, csv: '' } });
  const nothing = await aWalk(none)('fk_keywords', DAY);
  check('while not one keyword read is a failure saying how many listings were looked at, and nothing is put away',
    nothing.state === FAILED && nothing.say.includes('82 listings') && none.putAway.length === 0);
  const undated = await aWalk(aPortal({ keywords: { rows: [], listings: 0, pages: 0, shownDay: '', dayNotShown: true, csv: '' } }))('fk_keywords', DAY);
  check('a traffic report that does not say its day fails the walk instead of filing another day under this one',
    undated.state === 'failed' && undated.say.includes('does not say which day'));
  const partial = aPortal({ keywords: {
    rows: [['SKU1', 'kw', '1%', '2%']], listings: 3, pages: 1, notOpened: ['SKU2', 'SKU3'], csv: 'x',
  } });
  const partlyRead = await aWalk(partial)('fk_keywords', DAY);
  check('listings whose keyword pop-up never opened fail the walk, naming how many, and nothing is put away',
    partlyRead.state === 'failed' && partlyRead.say.includes('2 of 3 listings') && partial.putAway.length === 0);
  const older = aPortal({ keywords: { rows: [], listings: 0, pages: 0, shownDay: '2026-08-25', csv: '' } });
  const notYet = await aWalk(older)('fk_keywords', DAY);
  check('A LATEST DAY BEFORE THE ONE ASKED FOR IS NOT AVAILABLE YET, NAMING THE LATEST DAY',
    notYet.state === NOT_AVAILABLE_YET && notYet.say.includes('2026-08-25') && older.putAway.length === 0);
}

{
  /* **A TABLE READ OFF A PAGE (job 15).** */
  const read = aPortal();
  const landed = await aWalk(read)('me_pricing', DAY);
  check('A TABLE READ OFF THE PAGE IS PUT AWAY AS ONE FILE, UNDER THE REPORT NAME',
    landed.state === LANDED && read.putAway.length === 1 && read.putAway[0].fileName === `meesho_me_pricing_${DAY}.csv`);
  const part = aPortal({ table: { csv: '"Product","Incomplete"\n"x","INCOMPLETE: page 2 read 24 of 25 rows"', rows: 1, pages: 2, incomplete: [{ page: 2, read: 24, expected: 25 }] } });
  const partly = await aWalk(part)('me_pricing', DAY);
  check('AJ13a: a table with a short page is SAVED and the run says partial, not landed, naming the page and the rows',
    partly.state === 'partial' && part.putAway.length === 1 && partly.say.includes('page 2 showed 24 of 25 rows') && partly.say.startsWith('PARTIAL'));
  const held = aPortal({ held: [`meesho_me_pricing_${DAY}.csv`], table: { csv: 'x', rows: 1, pages: 2, incomplete: [{ page: 2, read: 24, expected: 25 }] } });
  const notReplaced = await aWalk(held)('me_pricing', DAY);
  check('AJ13a: a partly read table is NOT written when the Drive already holds a file of that name, and says so',
    notReplaced.state === 'partial' && held.putAway.length === 0 && notReplaced.say.includes('NOT saved') && notReplaced.say.includes('already holds'));
  const blind = aPortal({ heldRefuses: 'no answer', table: { csv: 'x', rows: 1, pages: 2, incomplete: [{ page: 2, read: 24, expected: 25 }] } });
  const notAsked = await aWalk(blind)('me_pricing', DAY);
  check('and when the Drive cannot be asked what it holds it is not written either',
    notAsked.state === 'partial' && blind.putAway.length === 0 && notAsked.say.includes('could not be asked'));
  check('AJ13a: the saved partial answer names the file, its size, how many rows over how many pages, and that every row is marked',
    partly.fileName === `meesho_me_pricing_${DAY}.csv` && partly.size === part.putAway[0].size
    && partly.say.includes('read 1 rows over 2 page(s)') && partly.say.includes(`The ${partly.size} bytes were saved in the seller's Drive as meesho_me_pricing_${DAY}.csv, every row marked INCOMPLETE.`));
  check('and the two answers that did not save it name the file too, and give the pages and rows read',
    notReplaced.fileName === `meesho_me_pricing_${DAY}.csv` && notAsked.fileName === `meesho_me_pricing_${DAY}.csv`
    && notReplaced.say.includes('the Drive already holds meesho_me_pricing_') && notReplaced.say.includes('read 1 rows over 2 page(s)'));
  check('AJ13a: and the file is handed over marked partial, so its day is not remembered as landed; a whole table is not',
    part.putAway[0].partial === true && read.putAway[0].partial === false);
  const refusing = aPortal({ tableRefuses: 'the columns are not the ones expected' });
  const refused = await aWalk(refusing)('me_pricing', DAY);
  check('while a table the reader refuses fails the walk with the reader own reason, and nothing is put away',
    refused.state === FAILED && refused.say.includes('columns are not the ones expected') && refusing.putAway.length === 0);
  check('and a step that reads a table must name one',
    whyStepIsRefused({ do: 'read-the-table', patience: 30, why: 'x' }) !== null
    && whyStepIsRefused({ do: 'read-the-table', table: 'meesho-pricing', patience: 30, why: 'x' }) === null
    && whyStepIsRefused({ do: 'go', address: 'https://x.invalid', table: 'meesho-pricing', patience: 30, why: 'x' }) !== null);
}

{
  /* **JOB 9 (AP7): MEESHO'S EXPORTED FILES LABEL A RANGE `<from>_<to>_<made-on>` (INFERRED, NOT SEEN -- the
   * first live range export must confirm it).** The row is asked for by BOTH ends, so an earlier one-day
   * export of the last day cannot be taken for the range, and a one-day walk still asks `D_D_`. */
  const find = { near: '{from}_{day}_' };
  check('a range row is asked for by both ends of the range',
    theRowsItCouldBe(BOOK, find, '2026-10-20', '2026-10-22', '2026-10-18').join() === '2026-10-18_2026-10-20_');
  check('a one-day walk asks for the same day at both ends, which is how Meesho labels it',
    theRowsItCouldBe(BOOK, find, '2026-10-19', '2026-10-22').join() === '2026-10-19_2026-10-19_'
    && theRowsItCouldBe(BOOK, find, '2026-10-19', '2026-10-22', '').join() === '2026-10-19_2026-10-19_');
  check('a first day that is not before the last is no range, so both ends are the day',
    theRowsItCouldBe(BOOK, find, '2026-10-19', '2026-10-22', '2026-10-25').join() === '2026-10-19_2026-10-19_');
  /* AP11, from the proving run: a row named in a portal's words AND by the plain day fills both, every spelling. */
  check('a row named by the day in words and the plain day fills the plain day too, in every spelling',
    theRowsItCouldBe(BOOK, { near: '{day_in_words} / {day}', dayInWordsIs: 'loud' }, '2026-09-05', '2026-09-07').join('|')
    === '05 SEPT 2026 / 2026-09-05|SEPT/05 / 2026-09-05');
}

{
  /* **R1313-A: FLIPKART'S REQUESTED LIST HOLDS LAST NIGHT'S READY ROW ENDING THE SAME DAY AS A LONGER ASK** (his payments, 28 Dec 2026: a file named 3-25 Dec held 24-25). The shipped steps must take only the row with both ends. */
  const shipped = JSON.parse(readFileSync(new URL('./recipes.json', import.meta.url), 'utf8'));
  // Spelled as his Requested list writes them (run log 17 Dec 2026).
  const rows = { night: 'Settled Transactions Dec 24 2026 To Dec 25 2026 One Time Generated', wide: 'Settled Transactions Dec 3 2026 To Dec 25 2026 One Time Generated' };
  for (const id of ['fk_payments', 'fk_orders']) {
    const { toAsk, toTake } = shipped.recipes[id];
    const lookups = [...toAsk, ...toTake].flatMap((s) => [s.find, s.orFind]).filter((f) => f && f.near);
    const names = (row, fromDay) => lookups.map((f) => theRowsItCouldBe(shipped, f, '2026-12-25', '2026-12-28', fromDay).some((near) => row.includes(near)));
    check(`${id}: a typed range takes the row with both its ends, never a shorter row ending the same day`,
      lookups.length === 3 && names(rows.wide, '2026-12-03').every(Boolean) && !names(rows.night, '2026-12-03').some(Boolean));
    check(`${id}: a night's one day takes its own two-day row, never a longer one ending the same day`,
      names(rows.night, '').every(Boolean) && !names(rows.wide, '').some(Boolean));
  }
}

{
  /* **WHEN THE PLATFORM SHOWS ITS OWN ERROR, THE PAGE IS LOADED AGAIN ONCE (his word, 28 Oct 2026, Meesho's returns: "Something went wrong. Please try again after some time").** Only a failed walk, only with that sentence on the page, only once for the walk. */
  const address = 'https://seller.example.invalid/asked';
  const book = { ...BOOK, recipes: { ...BOOK.recipes, reload_me: {
    readyInMinutes: 5,
    toAsk: [
      step({ do: 'go', address, patience: 30, why: 'opening the page' }),
      step({ do: 'wait-for', find: find('Orders', { how: 'text', called: 'the list' }), patience: 5, why: 'looking' }),
    ],
    toTake: [step({ do: 'go', address, why: 'coming back' })],
  } } };
  const run = async (page, options = {}) => {
    const portal = aPortal({ notOnThePage: ['Orders'], page });
    const marks = [];
    const walking = theWalk({
      door: portal.door, book, say: () => {}, putTheFile: portal.putTheFile, armTheCatcher: portal.armTheCatcher,
      addToTheList: async () => ({ size: 0 }), pause: () => {}, markReloadedOnce: async () => { marks.push(1); },
    });
    return { portal, marks, answer: await walking('reload_me', DAY, { panel: PANEL, startAt: 1, ...options }) };
  };
  const first = await run('Returns   Something went wrong. Please try again after some time.');
  check('A FAILED WALK WITH THE PLATFORMS OWN ERROR ON THE PAGE LOADS THE PAGE AGAIN, from its own address and step, and marks that it did',
    hasNotFinished(first.answer) && first.answer.at === 1 && first.portal.went.length === 1 && first.portal.went[0].includes(address) && first.marks.length === 1);
  const second = await run('Returns   Something went wrong. Please try again after some time.', { reloadedOnce: true });
  check('but only once for the walk: the next time it fails as it did', second.answer.state === FAILED && second.portal.went.length === 0 && second.marks.length === 0);
  const plain = await run('Returns   Nothing special here');
  check('N036: a thing not found, with no error words on the page, loads the page again once too', hasNotFinished(plain.answer) && plain.portal.went.length === 1 && plain.marks.length === 1);
  const plainTwice = await run('Returns   Nothing special here', { reloadedOnce: true });
  check('N036: and after that one load a page that never has it fails exactly as before', plainTwice.answer.state === FAILED && plainTwice.portal.went.length === 0 && plainTwice.marks.length === 0);
  const flipkart = await run('Returns   Something went wrong Please try refreshing the page or check back in a few minutes. Refresh Page');
  check('N036: Flipkarts own words (Something went wrong Please try refreshing the page) are named as the platforms error', hasNotFinished(flipkart.answer) && flipkart.portal.went.length === 1);
  const late = { portal: aPortal({ appearsAfterAReload: ['Orders'] }) };
  const lateMarks = [];
  const lateWalk = theWalk({
    door: late.portal.door, book, say: () => {}, putTheFile: late.portal.putTheFile, armTheCatcher: late.portal.armTheCatcher,
    addToTheList: async () => ({ size: 0 }), pause: () => {}, markReloadedOnce: async () => { lateMarks.push(1); },
  });
  const lateFirst = await lateWalk('reload_me', DAY, { panel: PANEL, startAt: 1 });
  const lateSecond = await lateWalk('reload_me', DAY, { panel: PANEL, startAt: 1, reloadedOnce: true });
  check('N036: a page that draws the button only after a load carries on after the one reload and finds it', hasNotFinished(lateFirst) && late.portal.went.length === 1 && lateSecond.state !== FAILED);
  /* Review of 28 Oct: a not-found reload AFTER a request was pressed would press it a second time and spend Flipkart's daily allowance twice. */
  const afterPress = { ...book, recipes: { ...book.recipes, reload_press: {
    readyInMinutes: 5,
    toAsk: [
      step({ do: 'go', address, patience: 30, why: 'opening the page' }),
      step({ do: 'click', find: find('Submit', { how: 'pressable', called: 'the submit button' }), patience: 5, why: 'asking' }),
      step({ do: 'wait-for', find: find('Orders', { how: 'text', called: 'the list' }), patience: 5, why: 'looking' }),
    ],
    toTake: [step({ do: 'go', address, why: 'coming back' })],
  } } };
  const pressedPortal = aPortal({ notOnThePage: ['Orders'], page: 'Returns   Nothing special here' });
  const pressedMarks = [];
  const pressedAnswer = await theWalk({
    door: pressedPortal.door, book: afterPress, say: () => {}, putTheFile: pressedPortal.putTheFile, armTheCatcher: pressedPortal.armTheCatcher,
    addToTheList: async () => ({ size: 0 }), pause: () => {}, markReloadedOnce: async () => { pressedMarks.push(1); },
  })('reload_press', DAY, { panel: PANEL, startAt: 1 });
  check('a thing not found AFTER a request was pressed is never loaded again, which would press the request twice',
    pressedAnswer.state === FAILED && pressedPortal.went.length === 0 && pressedMarks.length === 0);
  const others = await run('Unable to load the generated reports.');
  check('Amazons own sentence does the same', hasNotFinished(others.answer));
}

{
  /* **AJ7 PROVING: THE RELOAD-ONCE RULE AND THE CLOSE-WHAT-IS-IN-THE-WAY RULE, EACH LINE OF THEM.** */
  const address = 'https://seller.example.invalid/asked';
  const goStep = step({ do: 'go', address, patience: 30, why: 'opening the page' });
  const pressing = (what, rest = {}) => step({ do: 'click', find: find(what, { how: 'text', called: what }), patience: 5, why: `pressing ${what}`, ...rest });
  const waiting = (what, rest = {}) => step({ do: 'wait-for', find: find(what, { how: 'text', called: 'the list', ...rest }), patience: 5, why: 'looking' });
  const back = [step({ do: 'go', address, why: 'coming back' })];
  const book = { ...BOOK, recipes: { ...BOOK.recipes,
    pressed: { readyInMinutes: 5, toAsk: [goStep, pressing('Submit'), waiting('Orders')], toTake: back },
    plain: { readyInMinutes: 5, toAsk: [goStep, waiting('Orders')], toTake: back },
    bare: { readyInMinutes: 5, toAsk: [waiting('Orders')], toTake: back },
    clicking: { readyInMinutes: 5, toAsk: [goStep, pressing('Go')], toTake: back },
    clickingLikeAMouse: { readyInMinutes: 5, toAsk: [goStep, pressing('Go', { pressLikeAMouse: true })], toTake: back },
    waitSeveral: { readyInMinutes: 5, toAsk: [goStep, waiting('Orders')], toTake: back },
    waitNarrowed: { readyInMinutes: 5, toAsk: [goStep, waiting('Orders', { near: ['Row one'] })], toTake: back },
    clickNarrowed: { readyInMinutes: 5, toAsk: [goStep, step({ do: 'click', find: find('Orders', { how: 'text', called: 'Orders', near: ['Row one'] }), patience: 5, why: 'pressing Orders' })], toTake: back },
    me_orders: { readyInMinutes: 0, toAsk: [], toTake: [step({ do: 'take-file', find: find('Download'), patience: 60, why: 'taking the file' })] },
  } };
  const walkerFor = (portal, marks, extra = {}) => theWalk({
    door: portal.door, book, say: () => {}, putTheFile: portal.putTheFile, armTheCatcher: portal.armTheCatcher,
    addToTheList: async () => ({ size: 0 }), pause: () => {}, markReloadedOnce: async () => { marks.push(1); }, ...extra,
  });
  const turnOf = async (recipe, how, options = {}, extra = {}) => {
    const portal = aPortal(how);
    const marks = [];
    const answer = await walkerFor(portal, marks, extra)(recipe, DAY, { panel: PANEL, startAt: 1, ...options });
    return { portal, marks, answer };
  };
  const filler = 'filler '.repeat(400);

  /* The platform's four own sentences each cause the one reload, on a walk that pressed something (so a thing-not-found reload cannot be what does it), and the words are found off the whole page, off the banners, in any case and spacing. */
  const sentences = ['Something went wrong. Please try again after some time', 'Unable to load the generated reports',
    'Report generation did not succeed', 'Something went wrong please try refreshing the page'];
  for (const sentence of sentences) {
    const onPage = await turnOf('pressed', { notOnThePage: ['Orders'], page: `Returns ${filler} ${sentence.toUpperCase().replace(' ', '\n  ')}` });
    check(`"${sentence}" far down the page, in capitals and over a line break, loads the page again once after a request was pressed`,
      hasNotFinished(onPage.answer) && onPage.portal.went.length === 1 && onPage.marks.length === 1);
    const inBanner = await turnOf('pressed', { notOnThePage: ['Orders'], page: 'Returns', banners: [{ at: 1, words: sentence }] });
    check(`"${sentence}" in a banner loads the page again once after a request was pressed`,
      hasNotFinished(inBanner.answer) && inBanner.portal.went.length === 1);
  }
  const quiet = await turnOf('pressed', { notOnThePage: ['Orders'], page: `Returns ${filler}`, banners: [{ at: 1, words: 'Saved' }] });
  check('a walk that pressed something and shows none of the platform\'s sentences is not loaded again',
    quiet.answer.state === FAILED && quiet.portal.went.length === 0 && quiet.marks.length === 0);
  const wrongPage = 'Returns Something went wrong. Please try again after some time';
  const succeeded = await turnOf('plain', { page: wrongPage });
  check('a walk that did not fail is not loaded again whatever the page says', succeeded.answer.state !== FAILED && succeeded.portal.went.length === 0 && succeeded.marks.length === 0);
  const noPageBefore = await turnOf('bare', { notOnThePage: ['Orders'], page: wrongPage }, { startAt: 0 });
  check('a walk that was not picked up after a go has no page to load again, and fails as it was', noPageBefore.answer.state === FAILED && noPageBefore.portal.went.length === 0 && noPageBefore.marks.length === 0);
  const noMark = await turnOf('plain', { notOnThePage: ['Orders'], page: wrongPage }, {}, { markReloadedOnce: undefined });
  check('with no way to remember a reload has happened, none is made', noMark.answer.state === FAILED && noMark.portal.went.length === 0);
  const noGo = aPortal({ notOnThePage: ['Orders'], page: wrongPage });
  delete noGo.door.go;
  const noGoMarks = [];
  const noGoAnswer = await walkerFor(noGo, noGoMarks)('plain', DAY, { panel: PANEL, startAt: 1 });
  check('with a door that cannot go anywhere, no reload is made', noGoAnswer.state === FAILED && noGo.went.length === 0 && noGoMarks.length === 0);
  const goRefused = await turnOf('plain', { notOnThePage: ['Orders'], page: wrongPage, goRefuses: 'offline' });
  check('a reload that the door refuses leaves the walk failed as it was, not lost', goRefused.answer && goRefused.answer.state === FAILED);

  /* The memory of a walk is cleared at the start of every turn, so a walker kept across turns does not carry a press or a page from the one before. */
  const how = { page: wrongPage };
  const sharedPortal = aPortal(how);
  const sharedMarks = [];
  const shared = walkerFor(sharedPortal, sharedMarks);
  await shared('plain', DAY, { panel: PANEL, startAt: 1 });
  how.notOnThePage = ['Orders'];
  const noGoThisTurn = await shared('bare', DAY, { panel: PANEL, startAt: 0 });
  check('the page a turn came from is forgotten when the next turn starts', noGoThisTurn.state === FAILED && sharedPortal.went.length === 0);
  const how2 = { notOnThePage: ['Orders'], page: 'Returns' };
  const sharedPortal2 = aPortal(how2);
  const shared2 = walkerFor(sharedPortal2, []);
  const afterPress = await shared2('pressed', DAY, { panel: PANEL, startAt: 1 });
  const noPressNow = await shared2('plain', DAY, { panel: PANEL, startAt: 1 });
  check('a press in one turn is forgotten when the next turn starts: a thing not found with nothing pressed this turn is loaded again',
    afterPress.state === FAILED && hasNotFinished(noPressNow) && sharedPortal2.went.length === 1);

  /* Closing what is in the way: once per step, and said. */
  const SAID_AT = SAID.length;
  const blockedOnce = aPortal({ blockedClicks: 1, closes: ['a survey'] });
  await aWalk(blockedOnce, book)('clicking', DAY);
  check('a press that something stands in the way of is tried once more after what was in the way is closed',
    blockedOnce.clickTries === 2 && blockedOnce.clicked.join() === 'Go' && blockedOnce.closedPopUps === 2
    && blockedOnce.clickArgs.every((one) => one[0] === false && one[1] === false));
  check('and it says what it closed', SAID.slice(SAID_AT).some((line) => line.includes('closed what was in the way, and trying this step once more -- a survey.')));
  const mouse = aPortal({ blockedClicks: 1, closes: ['a survey'] });
  await aWalk(mouse, book)('clickingLikeAMouse', DAY);
  check('both presses of a step that is pressed like a mouse are told so', mouse.clickArgs.length === 2 && mouse.clickArgs.every((one) => one[0] === false && one[1] === true));
  const SAID_REFUSED = SAID.length;
  const closeFails = aPortal({ blockedClicks: 5, closes: ['a survey'], closeRefusesAfter: 1 });
  const refusedAnswer = await aWalk(closeFails, book)('clicking', DAY);
  check('when what is in the way cannot be closed the press is not tried again, and the walk fails',
    closeFails.clickTries === 1 && refusedAnswer.state !== LANDED && refusedAnswer.state !== STILL_WAITING);
  check('and it says that it could not close it, with the reason', SAID.slice(SAID_REFUSED).some((line) => line.includes('could not close what was in the way -- boom')));
  const nothingToClose = aPortal({ blockedClicks: 5, closes: [] });
  await aWalk(nothingToClose, book)('clicking', DAY);
  check('when nothing was in the way the press is not tried again', nothingToClose.clickTries === 1);
  const onlyOnce = aPortal({ blockedClicks: 5, closes: ['a survey'], hiddenUntilClosedTwice: ['Go'] });
  await aWalk(onlyOnce, book)('clicking', DAY);
  check('what is in the way is closed only once for a step, even when the step is stopped a second time', onlyOnce.clickTries === 1 && onlyOnce.closedPopUps === 2);
  const SAID_NO_DOOR = SAID.length;
  const noCloser = aPortal({ notOnThePage: ['Orders'] });
  delete noCloser.door.close_pop_ups;
  const noCloserAnswer = await aWalk(noCloser, book)('plain', DAY);
  check('a door that cannot close pop-ups is not asked to, and the step fails as it did', noCloserAnswer.state === FAILED && !SAID.slice(SAID_NO_DOOR).some((line) => line.includes('in the way')));

  /* The take-file step does the same. */
  const hiddenDownload = aPortal({ closes: ['a survey'], hiddenUntilClosedTwice: ['Download'] });
  const taken = await aWalk(hiddenDownload, book)('me_orders', DAY);
  check('a file link hidden by a pop-up that opened late is found once it is closed, and the file is taken', taken.state === LANDED && hiddenDownload.closedPopUps === 2);
  const visibleDownload = aPortal({ closes: ['a survey'] });
  const takenPlain = await aWalk(visibleDownload, book)('me_orders', DAY);
  check('a file link that is there is taken without closing anything more', takenPlain.state === LANDED && visibleDownload.closedPopUps === 1);
  const blockedTake = aPortal({ blockedClicks: 1, closes: ['a survey'] });
  const blockedTaken = await aWalk(blockedTake, book)('me_orders', DAY);
  check('a file link press that something stands in the way of is tried once more after it is closed', blockedTaken.state === LANDED && blockedTake.clickTries === 2);
  const THREW_AT = THREW.length;
  const blockedForGood = aPortal({ blockedClicks: 1, closes: [] });
  const blockedGone = await aWalk(blockedForGood, book)('me_orders', DAY);
  check('and with nothing to close it is not tried again, and the file is not taken', blockedGone.state !== LANDED && blockedForGood.clickTries === 1 && blockedForGood.tookFile === 0 && THREW.length >= THREW_AT);

  /* A wait only looks, so it may see several (R986); a press never may. */
  const several = { matches: { Orders: 2 } };
  const severalWait = await aWalk(aPortal(several), book)('waitSeveral', DAY);
  check('a wait that sees the thing twice carries on', severalWait.state === STILL_WAITING);
  const narrowedWait = await aWalk(aPortal(several), book)('waitNarrowed', DAY);
  check('and so does a wait narrowed to a row of the day', narrowedWait.state === STILL_WAITING);
  const narrowedClick = await aWalk(aPortal(several), book)('clickNarrowed', DAY);
  check('a press narrowed to a row that sees several is still refused', narrowedClick.state === FAILED);
}

/* --------------------------- R1200-1 (proving): the new-row walk's edges -- what is checked before a step runs, what the asking turn waits for and says when it fails, and what happens when something stands in the way. */
{
  const rowStep = (kind, findRest = {}) => step({ do: kind, find: find('Download', { alsoSaying: 'Last Updated Date', ...findRest }), why: 'the rows' });
  check('a note or take step that says what a finished row says is allowed', ['note-the-rows', 'take-the-new-row'].every((kind) => !whyStepIsRefused(rowStep(kind))));
  check('a note or take step that does not say what a finished row says is refused in words',
    ['note-the-rows', 'take-the-new-row'].every((kind) => String(whyStepIsRefused(step({ do: kind, find: find('Download') }))).includes('has to say what a finished row says')));
  check('and one that names a day by a row word is refused, because the new row is the one that was not listed before: near as a word, near as a list, the day in words, the day it was made',
    [{ near: 'Aug 26' }, { near: ['Aug 26', ''] }, { dayInWordsIs: 'day' }, { dayInWordsOf: 'day' }]
      .every((rest) => ['note-the-rows', 'take-the-new-row'].every((kind) => String(whyStepIsRefused(rowStep(kind, rest))).includes('names no day'))));
  check('while empty near words name no day and are allowed', ['note-the-rows', 'take-the-new-row'].every((kind) => !whyStepIsRefused(rowStep(kind, { near: [''] })) && !whyStepIsRefused(rowStep(kind, { near: [] }))));

  const BOOKED = {
    recipes: { me_orders: { readyInMinutes: 2,
      toAsk: [step({ do: 'note-the-rows', find: find('Download', { alsoSaying: 'Last Updated Date' }), patience: 10, why: 'reading the rows already listed' }),
        step({ do: 'click', find: find('Request'), why: 'asking' })],
      toTake: [step({ do: 'take-the-new-row', find: find('Download', { alsoSaying: 'Last Updated Date' }), patience: 30, why: 'taking the new row' })] } },
    whatItMeans: BOOK.whatItMeans, daysInWords: BOOK.daysInWords, fileNames: BOOK.fileNames,
  };
  const OLD = 'Last Updated Date 01/01 - 01/30 Ready Download';
  const NEW = `${OLD} (made now)`;
  const asking = aPortal({ rows: [OLD] });
  await aWalk(asking, BOOKED)('me_orders', DAY);
  check("the asking turn looks for the rows with the step's own patience, before it reads them",
    asking.patienceTold.some((one) => one[0] === 'find' && one[1] === 10));
  const noRead = aPortal({ rowsRefuse: 'the list would not draw' });
  const gotNoRead = await aWalk(noRead, BOOKED)('me_orders', DAY);
  check('a list that cannot be read stops the asking turn in words, with the page, and Request is never pressed',
    gotNoRead.state === FAILED && gotNoRead.say.includes('reading the rows already listed: the list would not draw') && gotNoRead.pageWas.length > 0 && !noRead.clicked.includes('Request'));

  const fresh = aPortal({ rowsNow: [OLD, NEW] });
  await aWalk(fresh, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('the catcher is armed before the new row is pressed', fresh.whatHappened.indexOf('armed') !== -1 && fresh.whatHappened.indexOf('armed') < fresh.whatHappened.indexOf('pressed the new row'));
  const two = aPortal({ rowsNow: [OLD, NEW, `${NEW} 2`] });
  const gotTwo = await aWalk(two, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('two new rows at once carry the page it showed', gotTwo.state === FAILED && gotTwo.pageWas.length > 0);

  const hidden = aPortal({ rowsNow: [OLD, NEW], newRowsHiddenUntilClosed: true, closes: ['a pop-up'] });
  const gotHidden = await aWalk(hidden, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('a pop-up hiding the new row is closed once and the row is then found, pressed and taken',
    gotHidden.state === LANDED && hidden.closedPopUps === 1 && hidden.pressedNewRow === 1 && hidden.tookFile === 1);
  const nothingToClose = aPortal({ rowsNow: [OLD], patience: 1 });
  const gotNothing = await aWalk(nothingToClose, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('with no pop-up to close and no new row, it fails and takes nothing', gotNothing.state === FAILED && nothingToClose.tookFile === 0 && nothingToClose.pressedNewRow === undefined);

  const blocked = aPortal({ rowsNow: [OLD, NEW], blockedNewRowPresses: 1, closes: ['a pop-up'] });
  const gotBlocked = await aWalk(blocked, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('a press that something stands in the way of closes it, tries once more, and lands the file',
    gotBlocked.state === LANDED && blocked.pressedNewRow === 1 && blocked.newRowTries === 2 && blocked.closedPopUps >= 1);
  const stuck = aPortal({ rowsNow: [OLD, NEW], blockedNewRowPresses: 1 });
  const gotStuck = await aWalk(stuck, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('a press blocked with nothing to close is not tried again, and takes no file', gotStuck.state !== LANDED && stuck.pressedNewRow === undefined && stuck.tookFile === 0);

  /* **R1200-1, PROVING SURVIVORS: THE LINES THE CHECKS ABOVE LET THROUGH.** */
  const pressedAt = fresh.whatHappened.indexOf('pressed the new row');
  check('the catcher is armed straight before the new row is pressed, not only somewhere earlier in the turn', pressedAt > 0 && fresh.whatHappened[pressedAt - 1] === 'armed');
  check('the file is taken as the file that arrives, with the take step\'s own patience, and the list is not looked through a second time',
    JSON.stringify(fresh.patienceTold) === JSON.stringify([['take_file', 30]]) && fresh.whatHappened.filter((one) => one === 'looked for new rows').length === 1);
  const late = aPortal({ rowsNow: [OLD, NEW], newRowsHiddenUntilClosed: true });
  late.door.close_pop_ups = async () => {
    if (!late.whatHappened.includes('looked for new rows')) return [];
    late.closedPopUps = 1;
    return ['a pop-up'];
  };
  const gotLate = await aWalk(late, BOOKED)('me_orders', DAY, { askedAlready: DAY, rowsBefore: [OLD] });
  check('a pop-up that is only found once no new row shows is closed and the list is looked at again, then the row is pressed and taken',
    gotLate.state === LANDED && late.pressedNewRow === 1 && late.tookFile === 1 && late.whatHappened.filter((one) => one === 'looked for new rows').length === 2);
  check('noting the rows is one look for the list and one read, then the turn goes on to the next step and does not look for the same list again',
    asking.patienceTold.filter((one) => one[0] === 'find' && one[1] === 10).length === 1 && asking.whatHappened.filter((one) => one === 'found Download').length === 1);
}


const EXPECTED = 12 + 351 + 31 + 9 + 3 + 1 + 1 + 3 + 8 + 2 + 4 + 2 + 2 + 1 + 14 + 1 + 1 + 1 + 2 + 4 + 3 + 1 + 2 + 2 + 1 + 1 + 2 + 2 + 2 + 7 + 4 + 4;
if (ran !== EXPECTED) {
  console.log(`FAIL  checks went missing -- ${ran} ran, ${EXPECTED} expected`);
  failures++;
}

reachedTheEnd = true;
console.log(failures ? `\n${failures} FAILED (${ran} checks)` : `\nall ${ran} checks passed`);
process.exit(failures ? 1 : 0);
