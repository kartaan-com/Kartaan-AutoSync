/* Checks for AutoSync driven by the seller's AI (AD1, D818/D820).
 *
 * Run: node extension/bridge.test.js
 *
 * **THE ONES THAT MATTER:** (1) with the switch off every tool says so and nothing is kept; (2) an ask is refused, in words, before anything is
 * kept, for each reason in the brief; (3) an ask never starts while the computer is in use or a run is going, and never twice; (4) it goes through
 * the Run now door, not around it; (5) `connectNative` is opened in one file only, and only by turning the switch on.
 */

import { readFileSync, readdirSync } from 'node:fs';
import { deepStrictEqual } from 'node:assert';
import { installFakeChrome } from '../test/fake-chrome.js';
import {
  AI_ALARM, AI_ASKS, AI_NOTE, AI_OLD_COPIED, AI_SPENT, AI_SWITCH, copyTheOldFiles,BRIDGE_TOOLS, GIVE_UP_AFTER_MS, HOST, MOST_WAITING, NEEDS_THE_SWITCH, aiState, answerTheBridge,
  keepWatching, MOST_TO_SAVE, makeThePort, noteAFile, processTheAsks, saveToThePc, setTheSwitch, slimAsk, whyThisAskIsRefused,
} from './bridge.js';
import { createHash } from 'node:crypto';
import { IDLE_SECONDS } from './idle.js';
import { LAST_LANDED, THE_NIGHT, theDay } from './nightly.js';
import { THE_QUEUE } from './screen.js';

process.on('uncaughtException', (err) => { console.log(`FAIL  the checks stopped part way through: ${(err && err.stack) || String(err)}`); process.exit(1); });
process.on('unhandledRejection', (err) => { console.log(`FAIL  something was waited on and never came back: ${(err && err.stack) || String(err)}`); process.exit(1); });
let failures = 0; let ran = 0;
function check(name, passed) { ran++; console.log(`${passed ? 'PASS' : 'FAIL'}  ${name}`); if (!passed) failures++; }

const BOOK = JSON.parse(readFileSync(new URL('recipes.json', import.meta.url), 'utf8'));
const NOW = new Date(2026, 9, 31, 10, 0).getTime(); // 31 Oct 2026, 10:00 local; yesterday is 2026-10-30
const reportsOf = BOOK.reports.filter((r) => ['flipkart', 'meesho'].includes(r.platform) && BOOK.recipes[r.id]);

/** A stand-in for "how it stands" and the Run now door, with just what the AI door reads and calls. */
function rig({ left = 20, driveAt = 1, panel = 'a-panel', clock = () => NOW } = {}) {
  const fake = installFakeChrome({ now: clock });
  const { chrome } = fake;
  const state = { runNow: [], left, driveAt, panel, refuseRunNow: '', cannot: [] };
  const parts = {
    theBook: async () => BOOK,
    now: clock,
    panelAnswer: async (asked) => {
      if (asked.do === 'how-it-stands') {
        const night = (await chrome.storage.local.get(THE_NIGHT))[THE_NIGHT] || null;
        return {
          stands: {
            setUp: { done: Boolean(state.driveAt && state.panel), driveConnectedAt: state.driveAt, panel: state.panel, driveSaid: '' },
            night,
            /* As the real panel answers: Meesho needs the panel name, Flipkart and Amazon only the Drive. */
            platforms: 'platforms' in state ? state.platforms : ['flipkart', 'meesho', 'amazon'].map((id) => ({
              id, ready: Boolean(state.driveAt) && (id !== 'meesho' || Boolean(state.panel)),
            })),
            flipkart: { allowedADay: 20, askedForToday: 20 - state.left, leftToday: state.left },
            timed: 'timed' in state ? state.timed : { said: 'The timed sync will fetch: 0 reports' },
            reports: state.reports || reportsOf.map((r) => ({ id: r.id, name: r.name, platform: r.platform, canBeFetched: true, state: '', say: '' })),
            cannotBeFetched: state.cannot,
          },
        };
      }
      if (asked.do === 'run-now') {
        state.runNow.push(asked);
        if (state.refuseRunNow) return { wrong: state.refuseRunNow };
        /* The real door writes the night before it answers. */
        if (state.writesANight !== false) await chrome.storage.local.set({ [THE_NIGHT]: { startedAt: clock(), finishedAt: 0, doing: asked.reportIds[0], left: [], done: [] } });
        return { started: ['x'] };
      }
      if (asked.do === 'reload-the-extension') {
        state.reloads = (state.reloads || 0) + 1;
        if (state.refuseReload) return { wrong: state.refuseReload };
        return { reloading: true };
      }
      return {};
    },
    openThePort: () => { state.opened = (state.opened || 0) + 1; },
    closeThePort: () => { state.closed = (state.closed || 0) + 1; },
    isConnected: () => false,
  };
  return { fake, chrome, parts, state };
}
const call = (r, tool, args) => answerTheBridge(r.chrome, r.parts, { tool, args });
const asksOf = async (r) => (await r.chrome.storage.local.get(AI_ASKS))[AI_ASKS] || [];
const FK = { reportIds: ['fk_orders'], from: '2026-05-01', to: '2026-05-31' };
const settle = () => new Promise((res) => setTimeout(res, 40));
const same = (a, b) => { try { deepStrictEqual(a, b); return true; } catch (wrong) { return false; } };
const FAR = new Date(2031, 2, 15, 10, 0).getTime(); // a clock nowhere near the real one, so an answer taken from the real clock is seen
const switchedOn = async (r, computer = 'active') => { await r.chrome.storage.local.set({ [AI_SWITCH]: true }); r.fake.setTheComputer(computer); };
const anAsk = (id, over = {}) => ({ id, reportIds: ['fk_orders'], from: '2026-05-01', to: '2026-05-02', askedAt: NOW, state: 'waiting', waitingFor: 'computer', results: [], files: [], ...over });
const keepAsks = (r, list) => r.chrome.storage.local.set({ [AI_ASKS]: list });
const nameOf = (id) => BOOK.reports.find((x) => x.id === id).name;

{
  // AS3 round D: an empty notebook falls back to Drive's own file names; a full one is believed and Drive is not asked.
  const r = rig();
  await switchedOn(r);
  r.state.reports = [
    { id: 'az_health', name: 'AZ Health', platform: 'amazon', canBeFetched: true, state: '' },
    { id: 'me_views', name: 'ME Views', platform: 'meesho', canBeFetched: true, state: '' },
    { id: 'fk_orders', name: 'FK Orders', platform: 'flipkart', canBeFetched: true, state: '' },
    { id: 'me_orders', name: 'ME Orders', platform: 'meesho', canBeFetched: true, state: '' },
  ];
  await r.chrome.storage.local.set({ [LAST_LANDED]: { fk_orders: ['2026-05-30'] } });
  const asked = [];
  r.parts.whatIsHeld = async ({ reportId }) => {
    asked.push(reportId);
    if (reportId === 'me_orders') throw new Error('Drive said no');
    return reportId === 'az_health' ? ['amazon_az_health_2026-10-22.csv', 'amazon_az_health_2026-10-01_to_2026-11-02.csv', 'notes.txt'] : ['meesho_me_views.csv'];
  };
  const s = (await call(r, 'autosync_status', {})).result;
  const day = (id) => s.reports.find((x) => x.id === id).last_landed_day;
  check('AS3D: an empty notebook shows the newest day in the Drive file names', day('az_health') === '2026-11-02');
  check('AS3D: a Drive name with no day, or a Drive refusal, leaves it null (never a crash)', day('me_views') === null && day('me_orders') === null);
  check('AS3D: a report the notebook knows is believed and Drive is not asked about it', day('fk_orders') === '2026-05-30' && !asked.includes('fk_orders'));
  delete r.parts.whatIsHeld;
  check('AS3D: with no way to look at Drive the status still answers', (await call(r, 'autosync_status', {})).result.reports.length === 4);
}

{
  check('the tools AutoSync answers are exactly the four the bridge lists', BRIDGE_TOOLS.join() === 'autosync_status,autosync_run,autosync_result,autosync_reload');
  check('the helper is the shared Kartaan Bridge host', HOST === 'com.kartaan.bridge');
}

{
  /* **THE AI CAN ASK AUTOSYNC TO LOAD ITS OWN FILES AGAIN (D912)** -- through the panel's own reload door, never while an ask of the AI is running. */
  const r = rig();
  await switchedOn(r);
  const said = await call(r, 'autosync_reload', {});
  check('reload with the switch on goes through the reload door once and says it is loading again', said.ok === true && r.state.reloads === 1 && said.result.message.includes('loading its own files again'));
  r.state.refuseReload = 'A run is going, so the extension was not reloaded.';
  const refused = await call(r, 'autosync_reload', {});
  check('and what the reload door refuses (a run going) is passed on in words, with nothing reloaded', refused.ok === false && refused.error.includes('A run is going') && r.state.reloads === 2);
  r.state.refuseReload = '';
  await keepAsks(r, [anAsk('aaaaaaaa11111111', { state: 'running', startedAt: NOW })]);
  const before = r.state.reloads;
  const running = await call(r, 'autosync_reload', {});
  check('an ask of the AI that is running refuses the reload before the door is asked', running.ok === false && running.error.includes('ask from your AI is running') && r.state.reloads === before);
  await keepAsks(r, [anAsk('bbbbbbbb22222222')]);
  const waiting = await call(r, 'autosync_reload', {});
  check('a waiting ask does not stop it: waiting asks are kept in storage and are still waiting afterwards', waiting.ok === true && (await asksOf(r)).length === 1 && (await asksOf(r))[0].state === 'waiting');
}

{
  const r = rig();
  for (const tool of BRIDGE_TOOLS) {
    const said = await call(r, tool, tool === 'autosync_run' ? FK : {});
    check(`${tool}: with the switch off it says so in plain words`, said.ok === false && said.error === NEEDS_THE_SWITCH);
  }
  check('with the switch off nothing was kept and nothing was started', (await asksOf(r)).length === 0 && r.state.runNow.length === 0);
}

{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  const said = await call(r, 'autosync_status', {});
  check('status reads every report with its id, name, platform and whether it can be fetched', said.ok && said.result.reports.length === reportsOf.length
    && said.result.reports.every((x) => x.id && x.name && x.platform && x.can_be_fetched === true));
  check('status says plainly how many of Flipkart\'s twenty are left, and whether the computer is in use', said.result.flipkart_requests_left_today === 20 && said.result.computer_in_use_now === true);
  check('status names the build that is running', typeof said.result.build.running === 'string' && said.result.build.running.length > 0);
  check('status names the extension version the browser gives', said.result.build.version === '9.9.9-stand-in');
  r.chrome.runtime.getManifest = () => ({ version: '9.8.7' });
  const saidWithVersion = await call(r, 'autosync_status', {});
  check('and a version the browser gives is the one status shows', saidWithVersion.result.build.version === '9.8.7');
  check('status has no ask yet', said.result.latest_ask === null && said.result.waiting_asks === 0);
  check('status is plain JSON (a Server could serve it unchanged)', JSON.stringify(JSON.parse(JSON.stringify(said))) === JSON.stringify(said));
}

/* ------------------------------------------------------------------ refusals */
const refuses = async (name, args, words, setup = null) => {
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  if (setup) await setup(r);
  const said = await call(r, 'autosync_run', args);
  check(`refused: ${name}`, said.ok === false && words.test(said.error) && (await asksOf(r)).length === 0 && r.state.runNow.length === 0);
  return said;
};
{
  await refuses('a report that is not on the list', { ...FK, reportIds: ['fk_nothing'] }, /not a report AutoSync can fetch/);
  await refuses('a report named twice', { ...FK, reportIds: ['fk_orders', 'fk_orders'] }, /named twice/);
  await refuses('a future day', { ...FK, to: '2026-11-05' }, /not over yet/);
  await refuses('today, which is not over', { ...FK, from: '2026-10-31', to: '2026-10-31' }, /not over yet/);
  await refuses('a range the wrong way round', { ...FK, from: '2026-05-31', to: '2026-05-01' }, /earlier day/);
  await refuses('a range longer than one press takes', { ...FK, from: '2026-03-01', to: '2026-05-31' }, /days at a time/);
  await refuses('not a day', { ...FK, from: '2026-02-30' }, /not a day/);
  await refuses('a report that only exists for now, asked for a past stretch', { reportIds: ['fk_listings'], from: '2026-05-01', to: '2026-05-31' }, /can only be fetched for yesterday/);
  await refuses('the Drive not connected', FK, /Drive is not connected/, async (r) => { r.state.driveAt = 0; });
  const fl = await refuses('more of Flipkart\'s twenty than are left', { reportIds: ['fk_orders', 'fk_payments'], from: '2026-05-01', to: '2026-05-31' }, /2 reports a day|20 reports a day and 1 are left/, async (r) => { r.state.left = 1; });
  check('the allowance refusal says when it can run again', /midnight|tomorrow/.test(fl.error));
  await refuses('Meesho without the seller\'s panel name', { reportIds: ['me_orders'], from: '2026-05-01', to: '2026-05-31' }, /panel/i, async (r) => { r.state.panel = ''; });
}

/* ------------------------------------------- R208 run 2 (0.1.44): TODAY, when every report asked for is set to today */
{
  const TODAY = '2026-10-31'; // NOW is 31 Oct 2026, 10:00
  const RETURNS = ['fk_returns', 'me_returns', 'az_returns'];
  const SETUP = 'kartaan-autosync-setup';
  const askToday = async (reportIds, setup) => {
    const r = rig();
    await r.chrome.storage.local.set({ [AI_SWITCH]: true });
    if (setup) await r.chrome.storage.local.set({ [SETUP]: setup });
    const said = await call(r, 'autosync_run', { reportIds, from: TODAY, to: TODAY });
    return { r, said };
  };
  const all = await askToday(RETURNS);
  check('a Bridge ask for today\'s returns (all three, nothing saved, so returns default to today) is kept, not refused as "not over yet"',
    all.said.ok !== false && !!all.said.result && (await asksOf(all.r)).length === 1);
  const one = await askToday(['me_returns']);
  check('Meesho returns for today alone is kept (it exports what is there now: not refused as "only for yesterday")', one.said.ok !== false && (await asksOf(one.r)).length === 1);
  const started = await askToday(RETURNS);
  await processTheAsks(started.r.chrome, started.r.parts);
  check('and the kept ask is started: the check made again at the moment of starting lets today through too', started.r.state.runNow.length === 1 && started.r.state.runNow[0].from === TODAY);
  const mixed = await askToday(['fk_returns', 'fk_orders']);
  check('today with one report that is for yesterday among them is still refused', mixed.said.ok === false && /not over yet/.test(mixed.said.error));
  const chosen = await askToday(RETURNS, { days: { fk_returns: 'yesterday' } });
  check('a returns report the seller set to yesterday is not asked for today', chosen.said.ok === false && /not over yet/.test(chosen.said.error));
  const seller = await askToday(['fk_orders'], { days: { fk_orders: 'today' } });
  check('a report the seller chose "today" for may be asked for today', seller.said.ok !== false && (await asksOf(seller.r)).length === 1);
  const TODAY_ASK = { reportIds: ['fk_returns'], from: TODAY, to: TODAY };
  const STANDS = { now: NOW, panel: 'p', leftToday: 20, spentByOthers: 0, waitingCount: 0 };
  check('the pre-check on its own refuses today unless it is told today is allowed (the default is no)',
    /not over yet/.test(whyThisAskIsRefused(BOOK, TODAY_ASK, STANDS)) && whyThisAskIsRefused(BOOK, TODAY_ASK, { ...STANDS, todayIsAllowed: true }) === '');
  const later = await askToday(['fk_returns']);
  const future = await call(later.r, 'autosync_run', { reportIds: ['fk_returns'], from: '2026-11-01', to: '2026-11-01' });
  check('tomorrow is still refused, whatever the settings', future.ok === false && /not over yet/.test(future.error));
}

{
  check('a report that CAN go back is fine for a past stretch (Flipkart orders, 1-31 May)', whyThisAskIsRefused(BOOK, FK, { now: NOW, panel: 'p', leftToday: 20, spentByOthers: 0, waitingCount: 0 }) === '');
  check('Amazon orders, which asks exact dates since R1200, is fine for a past stretch (1-31 Jan)', whyThisAskIsRefused(BOOK, { reportIds: ['az_orders'], from: '2026-01-01', to: '2026-01-31' }, { now: NOW, panel: 'p', leftToday: 20, spentByOthers: 0, waitingCount: 0 }) === '');
  check('AS9 1c: Meesho ads may be asked for a past stretch (its by-day files are real for a past day; the walk leaves out the lifetime master)',
    whyThisAskIsRefused(BOOK, { reportIds: ['me_ads'], from: '2026-10-28', to: '2026-10-29' }, { now: NOW, panel: 'p', leftToday: 20, spentByOthers: 0, waitingCount: 0 }) === '');
  check('a report that only exists for now is fine for yesterday alone', whyThisAskIsRefused(BOOK, { reportIds: ['fk_listings'], from: '2026-10-30', to: '2026-10-30' }, { now: NOW, panel: 'p', leftToday: 20, spentByOthers: 0, waitingCount: 0 }) === '');
  check('exactly the days left is allowed, one more is not', whyThisAskIsRefused(BOOK, { ...FK, reportIds: ['fk_orders', 'fk_payments'] }, { now: NOW, panel: 'p', leftToday: 2, spentByOthers: 0, waitingCount: 0 }) === ''
    && whyThisAskIsRefused(BOOK, { ...FK, reportIds: ['fk_orders', 'fk_payments'] }, { now: NOW, panel: 'p', leftToday: 2, spentByOthers: 1, waitingCount: 0 }) !== '');
  check('free reports never touch the allowance', whyThisAskIsRefused(BOOK, { reportIds: ['me_orders'], from: '2026-05-01', to: '2026-05-31' }, { now: NOW, panel: 'p', leftToday: 0, spentByOthers: 0, waitingCount: 0 }) === '');
}

/* ------------------------------------------------------------------ waiting */
{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  const said = await call(r, 'autosync_run', FK);
  check('an ask while the computer is in use is kept as waiting and returns at once with an id', said.ok && said.result.state === 'waiting' && /^[0-9a-f]{16}$/.test(said.result.ask_id));
  check('it did NOT start, and the one-minute alarm will look again', r.state.runNow.length === 0 && Boolean(await r.chrome.alarms.get(AI_ALARM)));
  const result = await call(r, 'autosync_result', {});
  check('the result says it is waiting for the computer to be free', result.ok && result.result.state === 'waiting' && /waiting for the computer to be free/i.test(result.result.message));
  const st = await call(r, 'autosync_status', {});
  check('and so does the status', st.result.waiting_asks === 1 && st.result.latest_ask.state === 'waiting');
  const shown = await aiState(r.chrome, r.parts);
  check('the panel line reads "Asked by your AI: <reports>, <dates> -- waiting for the computer to be free"',
    shown.asks.length === 1 && /^Asked by your AI: .+, 2026-05-01 to 2026-05-31 -- waiting for the computer to be free$/.test(shown.asks[0].panel_line));
  const twin = await call(r, 'autosync_run', FK);
  check('the same ask again is the same ask, not kept twice', twin.ok && twin.result.ask_id === said.result.ask_id && (await asksOf(r)).length === 1);

  await processTheAsks(r.chrome, r.parts);
  check('while the computer stays in use, a minute later it still has not started', r.state.runNow.length === 0);
  r.fake.setTheComputer('idle');
  await processTheAsks(r.chrome, r.parts);
  check('once the computer has been left alone, it starts, through the Run now door with exactly the reports and days asked', r.state.runNow.length === 1
    && r.state.runNow[0].do === 'run-now' && r.state.runNow[0].reportIds.join() === 'fk_orders' && r.state.runNow[0].from === '2026-05-01' && r.state.runNow[0].to === '2026-05-31');
  check('and it is written down as running', (await asksOf(r))[0].state === 'running');
  await processTheAsks(r.chrome, r.parts);
  await processTheAsks(r.chrome, r.parts);
  check('asked to move on again (the alarm, a restart), it is NOT started a second time', r.state.runNow.length === 1);
}

{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('idle');
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW - 60000, finishedAt: 0, doing: 'fk_returns', left: [], done: [] } });
  const said = await call(r, 'autosync_run', FK);
  check('with a run already going the ask waits for it (and the status says which wait)', said.ok && said.result.state === 'waiting' && r.state.runNow.length === 0
    && /run that is going now/.test((await call(r, 'autosync_result', {})).result.message));
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW - 60000, finishedAt: NOW - 1000, doing: null, left: [], done: [] } });
  await processTheAsks(r.chrome, r.parts);
  check('when that run is over, the ask starts', r.state.runNow.length === 1);
}

{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  const a = (await call(r, 'autosync_run', FK)).result.ask_id;
  const b = (await call(r, 'autosync_run', { reportIds: ['me_orders'], from: '2026-05-01', to: '2026-05-31' })).result.ask_id;
  r.fake.setTheComputer('idle');
  await processTheAsks(r.chrome, r.parts);
  check('two asks at once: the first starts, the second keeps waiting', r.state.runNow.length === 1 && r.state.runNow[0].reportIds[0] === 'fk_orders'
    && (await asksOf(r)).map((x) => x.state).join() === 'running,waiting');
  // The first one's run finishes.
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW + 1, finishedAt: NOW + 5000, doing: null, left: [], done: [{ reportId: 'fk_orders', state: 'landed', say: 'ok', size: 10, dataDate: '2026-05-31' }] } });
  await noteAFile(r.chrome, 'flipkart_orders_2026-05-01_to_2026-05-31.xlsx');
  await processTheAsks(r.chrome, r.parts);
  const asks = await asksOf(r);
  check('when the first run ends it is done, with what landed and the file name', asks[0].id === a && asks[0].state === 'done' && asks[0].results[0].state === 'landed'
    && asks[0].files.join() === 'flipkart_orders_2026-05-01_to_2026-05-31.xlsx');
  check('BR1: the finished ask carries the run\'s end time and the results exactly as the night wrote them',
    asks[0].finishedAt === NOW + 5000 && asks[0].startedAt === NOW && asks[0].nightStartedAt === NOW
    && same(asks[0].results, [{ report: 'fk_orders', day: '2026-05-31', state: 'landed', said: 'ok' }]));
  check('and then, in order, the second starts', asks[1].id === b && r.state.runNow.length === 2 && r.state.runNow[1].reportIds[0] === 'me_orders');
  const done = await call(r, 'autosync_result', { ask_id: a });
  check('autosync_result reads the outcome back in plain words', done.ok && done.result.state === 'done' && /1 landed/.test(done.result.message) && done.result.files_landed.length === 1);
  const none = await call(r, 'autosync_result', { ask_id: 'ffffffffffffffff' });
  check('an unknown ask id is said so, with the ids there are', none.ok === false && /No ask has the id/.test(none.error) && none.error.includes(a));
}

{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('idle');
  r.state.refuseRunNow = 'Kartaan said this sync may not run (status 403).';
  const said = await call(r, 'autosync_run', FK);
  await settle();
  const kept = (await asksOf(r))[0];
  check('the answer to the AI comes at once, as "asked, waiting" (the start is not waited for)', said.ok && said.result.state === 'waiting');
  check('if the Run now door itself says no, the ask is refused with its words and not retried', kept.state === 'refused' && /Kartaan said this sync may not run/.test(kept.why));
  await processTheAsks(r.chrome, r.parts);
  check('and nothing is started later', r.state.runNow.length === 1);
}

{
  // An update or restart while an ask is running: the running ask is followed by reading the night, never started again.
  let t = NOW;
  const r = rig({ clock: () => t });
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('idle');
  r.state.writesANight = false; // the extension is restarted before the run's night is written
  await call(r, 'autosync_run', FK);
  await settle();
  await processTheAsks(r.chrome, r.parts); // a fresh worker after the update
  check('after an update the running ask is still running and was not started again', (await asksOf(r))[0].state === 'running' && r.state.runNow.length === 1);
  t += GIVE_UP_AFTER_MS + 1000;
  await processTheAsks(r.chrome, r.parts);
  const failed = (await asksOf(r))[0];
  check('a run that never began is called failed, in words, after ten minutes -- and still never started again', failed.state === 'failed' && /Ask again/.test(failed.why) && r.state.runNow.length === 1);
}

{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  const days = ['2026-05-01', '2026-05-02', '2026-05-03', '2026-05-04', '2026-05-05', '2026-05-06'];
  let last;
  for (const d of days) last = await call(r, 'autosync_run', { reportIds: ['me_orders'], from: d, to: d });
  check(`no more than ${MOST_WAITING} asks wait at once`, (await asksOf(r)).length === MOST_WAITING && last.ok === false && /already waiting/.test(last.error));
}

{
  // The switch.
  const r = rig();
  r.fake.setTheComputer('active');
  await setTheSwitch(r.chrome, r.parts, true);
  check('turning the switch on opens the helper and sets the one-minute alarm', r.state.opened === 1 && Boolean(await r.chrome.alarms.get(AI_ALARM)));
  await call(r, 'autosync_run', FK);
  await setTheSwitch(r.chrome, r.parts, false);
  const dropped = (await asksOf(r))[0];
  check('turning it off closes the helper and drops waiting asks, in words', r.state.closed === 1 && dropped.state === 'failed' && /turned AutoSync's AI switch off/.test(dropped.why) && !(await r.chrome.alarms.get(AI_ALARM)));
  check('with the switch off again every tool says so', (await call(r, 'autosync_status', {})).error === NEEDS_THE_SWITCH);
}

{
  // The port: opens only through the switch; a call comes in, an answer goes out; no helper installed turns the switch off in words.
  const r = rig();
  const opened = [];
  const sent = [];
  let listeners;
  r.chrome.runtime.connectNative = (name) => {
    opened.push(name);
    listeners = { msg: [], gone: [] };
    return { onMessage: { addListener: (f) => listeners.msg.push(f) }, onDisconnect: { addListener: (f) => listeners.gone.push(f) }, postMessage: (m) => sent.push(m), disconnect: () => {} };
  };
  const thePort = makeThePort(r.chrome, r.parts);
  await keepWatching(r.chrome, r.parts, thePort);
  check('with the switch off nothing opens the helper, however often the worker wakes', opened.length === 0 && !thePort.isOpen());
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  await keepWatching(r.chrome, r.parts, thePort);
  check('with it on, waking opens exactly one connection to com.kartaan.bridge', opened.join() === HOST && thePort.isOpen());
  await keepWatching(r.chrome, r.parts, thePort);
  check('and not a second', opened.length === 1);
  await Promise.all(listeners.msg.map((f) => f({ id: 7, tool: 'autosync_status', args: {} })));
  await new Promise((res) => setTimeout(res, 20));
  check('a tool call on the port is answered with the same id', sent.length === 1 && sent[0].id === 7 && sent[0].ok === true);
  await Promise.all(listeners.msg.map((f) => f({ id: 8, tool: 'fill_ticked', args: {} })));
  await new Promise((res) => setTimeout(res, 20));
  check('a tool that is not AutoSync\'s (say a Tune tool) is refused in words', sent[1].id === 8 && sent[1].ok === false && /not an AutoSync tool/.test(sent[1].error));
  r.chrome.runtime.lastError = { message: 'Specified native messaging host not found.' };
  await Promise.all(listeners.gone.map((f) => f()));
  r.chrome.runtime.lastError = undefined;
  check('no helper on the computer: the switch goes off and says why in plain words', (await r.chrome.storage.local.get(AI_SWITCH))[AI_SWITCH] === false
    && /Kartaan Bridge \(the MCP server\) is not set up/i.test((await aiState(r.chrome, r.parts)).note));
}

{
  // Review H1: the alarm is put back on every waking (Chrome can clear it on an update or restart), so a waiting ask is not stranded.
  const r = rig();
  const thePort = makeThePort(r.chrome, { ...r.parts });
  r.chrome.runtime.connectNative = () => ({ onMessage: { addListener() {} }, onDisconnect: { addListener() {} }, postMessage() {}, disconnect() {} });
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  await call(r, 'autosync_run', FK);
  await r.chrome.alarms.clear(AI_ALARM);
  await keepWatching(r.chrome, r.parts, thePort);
  check('a cleared alarm is back after the worker wakes', Boolean(await r.chrome.alarms.get(AI_ALARM)));
  r.fake.setTheComputer('idle');
  await keepWatching(r.chrome, r.parts, thePort);
  check('and the waiting ask then starts without anybody asking again', r.state.runNow.length === 1);
}

{
  // Review M1/M2/M3, security M1, idle error.
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('idle');
  r.chrome.idle.queryState = async () => { throw new Error('no answer'); };
  await call(r, 'autosync_run', FK);
  await settle();
  check('if Chrome cannot say whether the seller is at the computer, an ask from the AI does NOT start', r.state.runNow.length === 0);
}
{
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  let held = false;
  const quick = r.parts.panelAnswer;
  r.parts.panelAnswer = async (asked) => {
    if (asked.do !== 'run-now') return quick(asked);
    held = true;
    await new Promise((res) => setTimeout(res, 300)); // Kartaan's check and a slow portal page
    return { started: ['x'] };
  };
  await call(r, 'autosync_run', FK);
  r.fake.setTheComputer('idle');
  const slow = processTheAsks(r.chrome, r.parts);
  await settle();
  const t0 = Date.now();
  const st = await call(r, 'autosync_status', {});
  check('while a run is being started (slow), status is still answered at once and nothing waits behind it', held && st.ok && Date.now() - t0 < 200);
  await slow;
}
{
  // The AI's own daily ceiling.
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  const out = [];
  for (let i = 0; i < 9; i += 1) {
    out.push(await call(r, 'autosync_run', { reportIds: ['fk_orders', 'fk_payments'], from: `2026-05-0${i + 1}`, to: `2026-05-0${i + 1}` }));
    await settle();
    await r.chrome.storage.local.set({ [AI_ASKS]: (await asksOf(r)).map((x) => ({ ...x, state: 'done' })) }); // finished, so only the daily ceiling can stop the next
  }
  check('the AI may ask for at most 16 of Flipkart\'s 20 a day (4 are kept for the seller\'s own runs)', out.slice(0, 8).every((x) => x.ok) && out[8].ok === false && /may use 16/.test(out[8].error) && /midnight/.test(out[8].error));
  const many = rig();
  await many.chrome.storage.local.set({ [AI_SWITCH]: true });
  many.fake.setTheComputer('active');
  let blocked = null;
  for (let i = 1; i <= 101; i += 1) {
    const day = new Date(Date.UTC(2025, 0, i)).toISOString().slice(0, 10);
    // Free reports, one day each; each batch of five is allowed to finish so the five-waiting limit is not what stops it.
    const a = await many.parts.theBook();
    const said = await call(many, 'autosync_run', { reportIds: ['me_orders'], from: day, to: day });
    if (!said.ok && /already waiting/.test(said.error)) {
      const asks = await asksOf(many);
      await many.chrome.storage.local.set({ [AI_ASKS]: asks.map((x) => ({ ...x, state: 'done' })) });
      i -= 1;
    } else if (!said.ok) { blocked = said; break; }
  }
  check('and for at most 100 asks a day, however small', blocked && /100 is the most a day/.test(blocked.error));
}
{
  // Review M2: a run that some other start began in the gap is never adopted as the ask's.
  let t = NOW;
  const r = rig({ clock: () => t });
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('idle');
  r.state.writesANight = false;
  await call(r, 'autosync_run', FK);
  await settle();
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW + 5000, finishedAt: NOW + 9000, doing: null, left: [], done: [{ reportId: 'fk_returns', state: 'landed', say: 'x', size: 1 }] } });
  t = NOW + 20000;
  await processTheAsks(r.chrome, r.parts);
  const ask = (await asksOf(r))[0];
  check('a timed sync that started in the gap is not adopted: its results are not the ask\'s', ask.state === 'running' && ask.results.length === 0);
}
{
  // Review M1: a two-website ask is not called done in the gap between its websites.
  let t = NOW;
  const r = rig({ clock: () => t });
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('idle');
  await call(r, 'autosync_run', { reportIds: ['fk_orders', 'me_orders'], from: '2026-05-01', to: '2026-05-31' });
  await settle();
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW, finishedAt: NOW + 1000, doing: null, left: [], done: [{ reportId: 'fk_orders', state: 'landed', say: 'x', size: 1 }] }, [THE_QUEUE]: [] });
  t = NOW + 30000;
  await processTheAsks(r.chrome, r.parts);
  check('the list is empty and the first website has ended, yet the ask is still running (the next website is being started)', (await asksOf(r))[0].state === 'running');
  t = NOW + 1000 + 3 * 60 * 1000 + 1;
  await processTheAsks(r.chrome, r.parts);
  check('three minutes after the last run ended it is done', (await asksOf(r))[0].state === 'done');
}
{
  // Security review M2: asked again at the moment of starting.
  const r = rig();
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  r.fake.setTheComputer('active');
  await call(r, 'autosync_run', { reportIds: ['fk_orders', 'fk_payments'], from: '2026-05-01', to: '2026-05-31' });
  r.state.left = 1; // the seller's own timed run spent the day's allowance while the ask waited
  r.fake.setTheComputer('idle');
  await processTheAsks(r.chrome, r.parts);
  const ask = (await asksOf(r))[0];
  check('an ask whose allowance was spent while it waited is refused, in words, instead of started', ask.state === 'refused' && /no longer possible/.test(ask.why) && r.state.runNow.length === 0);
  const forged = rig();
  await forged.chrome.storage.local.set({ [AI_SWITCH]: true, [AI_ASKS]: [{ id: 'aaaaaaaaaaaaaaaa', reportIds: ['not_a_report'], from: '2026-05-01', to: '2026-05-31', askedAt: NOW, state: 'waiting', results: [], files: [] }] });
  forged.fake.setTheComputer('idle');
  await processTheAsks(forged.chrome, forged.parts);
  check('an ask written into storage by anything else is checked like any other, and refused', (await asksOf(forged))[0].state === 'refused' && forged.state.runNow.length === 0);
}

/* ================================================================ BR1: exact words and fields (the prover's survivors) */
{
  // What an ask says about itself: every field, every state.
  const book = { reports: [{ id: 'a', name: 'Alpha' }, { id: 'c', name: 'Gamma' }, { id: 'n' }] };
  const base = { id: 'abcd', reportIds: ['c', 'zzz', 'n'], from: '2026-05-01', to: '2026-05-02', askedAt: 0, state: 'waiting', waitingFor: 'computer', results: [], files: [] };
  check('BR1: report names come from the book, fall back to the id when unknown or unnamed', same(slimAsk(book, base).report_names, ['Gamma', 'zzz', 'n']));
  check('BR1: a book with no reports at all gives the ids', same(slimAsk({}, base).report_names, ['c', 'zzz', 'n']));
  const full = {
    ...base,
    state: 'done',
    startedAt: 1000,
    finishedAt: 2000,
    results: [
      { report: 'c', day: '2026-05-01', state: 'landed', said: 'ok', extra: 'x' },
      { report: 'zzz', day: '', state: 'failed', said: 'no' },
      { report: 'n', day: 'd', state: 'nothing-to-fetch', said: '' },
    ],
    files: ['f1.xlsx'],
  };
  check('BR1: a finished ask says everything about itself, in these fields and no others', same(slimAsk(book, full), {
    ask_id: 'abcd',
    reports: ['c', 'zzz', 'n'],
    report_names: ['Gamma', 'zzz', 'n'],
    from: '2026-05-01',
    to: '2026-05-02',
    state: 'done',
    message: 'Finished: 1 landed, 1 did not, 1 had nothing to fetch.',
    asked_at: '1970-01-01T00:00:00.000Z',
    started_at: '1970-01-01T00:00:01.000Z',
    finished_at: '1970-01-01T00:00:02.000Z',
    results: [
      { report: 'c', day: '2026-05-01', state: 'landed', said: 'ok' },
      { report: 'zzz', day: '', state: 'failed', said: 'no' },
      { report: 'n', day: 'd', state: 'nothing-to-fetch', said: '' },
    ],
    files_landed: ['f1.xlsx'],
  }));
  const bare = slimAsk(book, base);
  check('BR1: an ask not yet started or finished has no started_at or finished_at', !('started_at' in bare) && !('finished_at' in bare) && bare.asked_at === '1970-01-01T00:00:00.000Z');
  const said = (over) => slimAsk(book, { ...base, ...over }).message;
  check('BR1: waiting for the computer', said({}) === 'Waiting for the computer to be free (it has to be left alone for 3 minutes).');
  check('BR1: waiting for a run', said({ waitingFor: 'run' }) === 'Waiting for the run that is going now to finish.');
  check('BR1: running', said({ state: 'running' }) === 'AutoSync is fetching these now.');
  check('BR1: done with nothing recorded', said({ state: 'done' }) === 'Finished, with nothing recorded against the reports.');
  check('BR1: refused says why, or says Refused.', said({ state: 'refused', why: 'because' }) === 'because' && said({ state: 'refused' }) === 'Refused.');
  check('BR1: failed says why, or says Did not finish.', said({ state: 'failed', why: 'because' }) === 'because' && said({ state: 'failed' }) === 'Did not finish.');
  check('BR1: a state it does not know says nothing', said({ state: 'strange' }) === '');
}

{
  // Status: every field.
  const r = rig();
  await switchedOn(r);
  r.state.reports = [
    { id: 'fk_orders', name: 'FK Orders', platform: 'flipkart', canBeFetched: true, state: 'landed', say: 'fine' },
    { id: 'fk_returns', name: 'FK Returns', platform: 'flipkart', canBeFetched: false, state: 'failed' },
    { id: 'me_orders', name: 'ME Orders', platform: 'meesho', canBeFetched: true, state: '' },
  ];
  r.state.cannot = [{ id: 'x', name: 'X', why: 'because', junk: 1 }];
  await r.chrome.storage.local.set({ [LAST_LANDED]: { fk_orders: ['2026-05-02', '2026-05-30', '2026-05-10'], fk_returns: [] } });
  const s = (await call(r, 'autosync_status', {})).result;
  check('BR1: status says each report\'s id, name, platform, whether it can be fetched, its last run and the last day that landed', same(s.reports, [
    { id: 'fk_orders', name: 'FK Orders', platform: 'flipkart', can_be_fetched: true, fetched_with: '', last_run: { state: 'landed', said: 'fine' }, last_landed_day: '2026-05-30' },
    { id: 'fk_returns', name: 'FK Returns', platform: 'flipkart', can_be_fetched: false, fetched_with: '', last_run: { state: 'failed', said: '' }, last_landed_day: null },
    { id: 'me_orders', name: 'ME Orders', platform: 'meesho', can_be_fetched: true, fetched_with: '', last_run: null, last_landed_day: null },
  ]));
  r.state.reports = [
    { id: 'me_ads', name: 'ME Ads', platform: 'meesho', canBeFetched: true, state: '' },
    { id: 'me_ads_catalog', name: 'ME Ads catalogue', platform: 'meesho', canBeFetched: true, fetchedBy: 'Fetched by the Meesho ads sweep.', broughtBy: 'me_ads', state: '' },
  ];
  const together = (await call(r, 'autosync_status', {})).result;
  check('AJ13a: a report fetched by another report\'s run is not listed as fetchable alone, and says which report brings it',
    together.reports[0].can_be_fetched === true && together.reports[0].fetched_with === ''
    && together.reports[1].can_be_fetched === false && together.reports[1].fetched_with === 'me_ads');
  check('AJ13a: and asking for it alone is refused, saying which report to ask for instead',
    whyThisAskIsRefused({ ...BOOK, madeByAnother: { me_ads_catalog: 'x' }, broughtBy: { me_ads_catalog: 'me_ads' }, recipes: { ...BOOK.recipes } }, { reportIds: ['me_ads_catalog'], from: '2026-10-30', to: '2026-10-30' },
      { now: NOW, panel: 'p', leftToday: 20, spentByOthers: 0, waitingCount: 0 }).includes('Ask for me_ads instead'));
  check('BR1: status lists what cannot be fetched with its reason, and nothing else about it', same(s.cannot_be_fetched, [{ id: 'x', name: 'X', why: 'because' }]));
  check('BR1: status top fields', s.ready_to_run === true && s.drive_connected === true && s.run_going_now === false && s.waiting_asks === 0
    && s.computer_in_use_now === true && s.flipkart_requests_left_today === 20 && s.flipkart_requests_a_day === 20
    && s.timed_sync === 'The timed sync will fetch: 0 reports' && s.latest_ask === null);
  r.state.timed = undefined;
  r.state.cannot = undefined;
  const none = (await call(r, 'autosync_status', {})).result;
  check('BR1: no timed sync and nothing listed as unfetchable read as empty, not as a crash', none.timed_sync === '' && same(none.cannot_be_fetched, []));
  r.state.timed = {};
  check('BR1: a timed sync with no words reads as empty', (await call(r, 'autosync_status', {})).result.timed_sync === '');
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW - 1000, finishedAt: 0, doing: 'fk_orders', left: [], done: [] } });
  check('BR1: a run that has not finished is going now', (await call(r, 'autosync_status', {})).result.run_going_now === true);
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW - 1000, finishedAt: NOW - 500, doing: null, left: [], done: [] } });
  check('BR1: a run that has finished is not going now', (await call(r, 'autosync_status', {})).result.run_going_now === false);
  r.state.driveAt = 0;
  const nodrive = (await call(r, 'autosync_status', {})).result;
  check('BR1: with no Drive, not ready and not connected', nodrive.ready_to_run === false && nodrive.drive_connected === false);
  r.state.driveAt = 1;
  r.state.panel = '';
  const nopanel = (await call(r, 'autosync_status', {})).result;
  check('BR1: with a Drive but no panel name, connected and still ready (Flipkart and Amazon need no panel name, AJ9 6)', nopanel.ready_to_run === true && nopanel.drive_connected === true);
  /* AJ9 proving: ready needs BOTH the Drive and a platform that is ready, each asked alone. */
  r.state.platforms = [{ id: 'flipkart', ready: false }, { id: 'meesho', ready: false }];
  check('AJ9: a Drive connected but no platform ready is not ready to run', (await call(r, 'autosync_status', {})).result.ready_to_run === false);
  r.state.platforms = undefined;
  check('AJ9: a Drive connected and no platform list at all is not ready to run, and does not stop the answer', ((await call(r, 'autosync_status', {})).result || {}).ready_to_run === false);
  r.state.driveAt = 0;
  r.state.platforms = [{ id: 'flipkart', ready: true }];
  check('AJ9: a platform ready but no Drive connected is not ready to run', (await call(r, 'autosync_status', {})).result.ready_to_run === false);
  r.state.driveAt = 1;
  delete r.state.platforms;
  const asks = [anAsk('a1111111'), anAsk('a2222222', { state: 'done' })];
  await keepAsks(r, asks);
  const withAsks = (await call(r, 'autosync_status', {})).result;
  check('BR1: status counts only the waiting asks and shows the latest', withAsks.waiting_asks === 1 && withAsks.latest_ask.ask_id === 'a2222222' && withAsks.latest_ask.state === 'done');
}

{
  // Flipkart's allowance already promised to earlier asks.
  const r = rig({ left: 2 });
  await switchedOn(r);
  await keepAsks(r, [anAsk('a1111111'), anAsk('a2222222', { reportIds: ['fk_payments'] }), anAsk('a3333333', { reportIds: ['fk_orders', 'fk_payments'], state: 'done' })]);
  const said = await call(r, 'autosync_run', { reportIds: ['fk_orders'], from: '2026-06-01', to: '2026-06-02' });
  check('BR1: what waiting asks have promised counts against the day\'s allowance, and says so', said.ok === false
    && said.error === 'Not asked: Flipkart allows 20 reports a day and 2 are left today, 2 of them already promised to earlier asks; this ask needs 1. '
    + 'The count starts again after midnight on the seller\'s computer. Ask for fewer, or ask again tomorrow.');
  const r2 = rig({ left: 2 });
  await switchedOn(r2);
  await keepAsks(r2, [anAsk('a1111111'), anAsk('a3333333', { reportIds: ['fk_orders', 'fk_payments'], state: 'done' }), anAsk('a4444444', { reportIds: ['fk_orders', 'fk_payments'], state: 'running' })]);
  const fine = await call(r2, 'autosync_run', { reportIds: ['fk_payments'], from: '2026-06-01', to: '2026-06-02' });
  check('BR1: asks that are done or running have promised nothing more', fine.ok === true && fine.result.state === 'waiting');
}

{
  // The ask as kept; the same ask twice; the AI's own count of the day.
  const r = rig({ clock: () => FAR });
  await switchedOn(r);
  const first = await call(r, 'autosync_run', FK);
  const kept = (await asksOf(r))[0];
  check('BR1: an ask is kept as asked, at the time it was asked, waiting for the computer', kept.id === first.result.ask_id && same(kept.reportIds, ['fk_orders']) && kept.from === FK.from && kept.to === FK.to
    && kept.askedAt === FAR && kept.state === 'waiting' && kept.waitingFor === 'computer' && same(kept.results, []) && same(kept.files, []));
  check('BR1: and the answer says it was asked, what it waits for, and where to read the outcome', first.result.message === 'Asked. Waiting for the computer to be free (it has to be left alone for 3 minutes). Read the outcome with autosync_result.');
  check('BR1: the AI\'s count of the day is kept in the seller\'s own day', same((await r.chrome.storage.local.get(AI_SPENT))[AI_SPENT], { day: theDay(FAR), flipkart: 1, asks: 1 }));
  const again = await call(r, 'autosync_run', FK);
  check('BR1: the same ask while it waits says so in words', again.ok === true && again.result.ask_id === first.result.ask_id && again.result.state === 'waiting'
    && again.result.message === 'This same ask is already in. Waiting for the computer to be free (it has to be left alone for 3 minutes).');
  await settle(); // the start the ask above set going has to finish before the stored asks are rewritten
  await keepAsks(r, (await asksOf(r)).map((x) => ({ ...x, state: 'running' })));
  const running = await call(r, 'autosync_run', { ...FK, reportIds: ['fk_orders'] });
  await settle();
  check('BR1: the same ask while it runs says so in words', running.ok === true && running.result.state === 'running' && running.result.message === 'This same ask is already in. AutoSync is fetching these now.');
  await keepAsks(r, (await asksOf(r)).map((x) => ({ ...x, state: 'done' })));
  const next = await call(r, 'autosync_run', FK);
  check('BR1: the same ask once it is done is a new ask', next.ok === true && next.result.ask_id !== first.result.ask_id && (await asksOf(r)).length === 2);
  const order = rig();
  await switchedOn(order);
  const one = await call(order, 'autosync_run', { reportIds: ['fk_orders', 'fk_payments'], from: '2026-05-01', to: '2026-05-31' });
  const two2 = await call(order, 'autosync_run', { reportIds: ['fk_payments', 'fk_orders'], from: '2026-05-01', to: '2026-05-31' });
  check('BR1: the same reports named in another order are the same ask', two2.result.ask_id === one.result.ask_id);
  const other = await call(order, 'autosync_run', { reportIds: ['fk_orders', 'fk_payments'], from: '2026-05-01', to: '2026-05-30' });
  check('BR1: another last day is another ask', other.ok === true && other.result.ask_id !== one.result.ask_id);
}

{
  // Reading an ask back, and the words on a bad request.
  const r = rig();
  await switchedOn(r);
  check('BR1: with no ask yet, the result says so', same(await call(r, 'autosync_result', {}), { ok: true, result: { message: 'No ask has been made yet.' } }));
  check('BR1: null or missing arguments are read as none', same(await call(r, 'autosync_result', null), { ok: true, result: { message: 'No ask has been made yet.' } })
    && same(await call(r, 'autosync_result', undefined), { ok: true, result: { message: 'No ask has been made yet.' } }));
  await keepAsks(r, [anAsk('a1111111'), anAsk('a2222222', { state: 'done' })]);
  const bad = { ok: false, error: 'ask_id is the id autosync_run gave.' };
  check('BR1: an ask_id that is not text is refused in words', same(await call(r, 'autosync_result', { ask_id: 5 }), bad));
  check('BR1: an ask_id that is not hexadecimal is refused in words', same(await call(r, 'autosync_result', { ask_id: 'zzzzzzzz' }), bad) && same(await call(r, 'autosync_result', { ask_id: 'ABCDEF12' }), bad));
  check('BR1: an ask_id too short is refused in words', same(await call(r, 'autosync_result', { ask_id: 'abc1234' }), bad));
  const unknown = await call(r, 'autosync_result', { ask_id: 'abcdef12' });
  check('BR1: an id that is no ask names the ones that are', unknown.ok === false && unknown.error === 'No ask has the id abcdef12. The latest ones are: a1111111, a2222222.');
  check('BR1: no id reads the latest ask', (await call(r, 'autosync_result', {})).result.ask_id === 'a2222222' && (await call(r, 'autosync_result', { ask_id: 'a1111111' })).result.ask_id === 'a1111111');
  const listError = { ok: false, error: 'reportIds must be a list of 1 to 30 report ids from autosync_status.' };
  const days = { from: '2026-05-01', to: '2026-05-02' };
  check('BR1: reportIds that is not a list is refused in words', same(await call(r, 'autosync_run', { ...days, reportIds: 'fk_orders' }), listError) && same(await call(r, 'autosync_run', { ...days }), listError)
    && same(await call(r, 'autosync_run', null), listError) && same(await call(r, 'autosync_run', undefined), listError) && same(await call(r, 'autosync_run', ['fk_orders']), listError));
  check('BR1: an empty list is refused in words', same(await call(r, 'autosync_run', { ...days, reportIds: [] }), listError));
  const many = Array.from({ length: 31 }, (_, i) => `fk_${i}`);
  check('BR1: more than 30 is refused in words', same(await call(r, 'autosync_run', { ...days, reportIds: many }), listError));
  check('BR1: exactly 30 passes this test (and is then judged on what it names)', (await call(r, 'autosync_run', { ...days, reportIds: many.slice(0, 30) })).error.startsWith('Not asked: '));
  check('BR1: something that is not text in the list is refused in words', same(await call(r, 'autosync_run', { ...days, reportIds: [5] }), listError) && same(await call(r, 'autosync_run', { ...days, reportIds: ['fk_orders', null] }), listError));
  check('BR1: an id with capitals, spaces or marks is refused in words', same(await call(r, 'autosync_run', { ...days, reportIds: ['FK_ORDERS'] }), listError) && same(await call(r, 'autosync_run', { ...days, reportIds: ['fk orders'] }), listError)
    && same(await call(r, 'autosync_run', { ...days, reportIds: ['x'.repeat(41)] }), listError));
  const dayError = { ok: false, error: 'from and to must be days written like 2026-05-01.' };
  check('BR1: a first or last day that is not text is refused in words', same(await call(r, 'autosync_run', { reportIds: ['fk_orders'], from: 20260501, to: '2026-05-31' }), dayError)
    && same(await call(r, 'autosync_run', { reportIds: ['fk_orders'], from: '2026-05-01', to: 20260531 }), dayError) && same(await call(r, 'autosync_run', { reportIds: ['fk_orders'] }), dayError));
  const broke = rig();
  await switchedOn(broke);
  broke.parts.panelAnswer = async () => { throw new Error('boom'); };
  check('BR1: if AutoSync cannot read how it stands, the AI is told so in words', same(await call(broke, 'autosync_status', {}), { ok: false, error: 'AutoSync could not answer: boom' }));
  broke.parts.panelAnswer = async () => { throw 'plain words'; };
  check('BR1: a thing thrown that is plain text is told as it is', same(await call(broke, 'autosync_status', {}), { ok: false, error: 'AutoSync could not answer: plain words' }));
  broke.parts.panelAnswer = async () => { throw new Error('y'.repeat(300)); };
  check('BR1: and no more than 200 characters of it', (await call(broke, 'autosync_status', {})).error === `AutoSync could not answer: ${'y'.repeat(200)}`);
  check('BR1: a tool that is not AutoSync\'s is named, cut short', same(await call(r, 'nonsense', {}), { ok: false, error: '"nonsense" is not an AutoSync tool.' }));
}

{
  // Starting: when the door itself throws, and what a refused or vanished ask looks like.
  const boom = rig({ clock: () => FAR });
  await switchedOn(boom, 'idle');
  const quick = boom.parts.panelAnswer;
  boom.parts.panelAnswer = async (asked) => { if (asked.do === 'run-now') throw new Error('door broke'); return quick(asked); };
  await call(boom, 'autosync_run', FK);
  await settle();
  const k = (await asksOf(boom))[0];
  check('BR1: if the Run now door throws, the ask is refused with the words and the time', k.state === 'refused' && k.why === 'AutoSync would not start it: door broke' && k.finishedAt === FAR && k.nightStartedAt === undefined);
  const text = rig();
  await switchedOn(text, 'idle');
  const q2 = text.parts.panelAnswer;
  text.parts.panelAnswer = async (asked) => { if (asked.do === 'run-now') throw 'plain words'; return q2(asked); };
  await call(text, 'autosync_run', FK);
  await settle();
  check('BR1: a plain text thrown is told as it is', (await asksOf(text))[0].why === 'AutoSync would not start it: plain words');
  const refusing = rig({ clock: () => FAR });
  await switchedOn(refusing, 'idle');
  refusing.state.refuseRunNow = 'No, said Kartaan.';
  await call(refusing, 'autosync_run', FK);
  await settle();
  const rf = (await asksOf(refusing))[0];
  check('BR1: if the door answers no, the ask is refused with its words and the time', rf.state === 'refused' && rf.why === 'AutoSync would not start it: No, said Kartaan.' && rf.finishedAt === FAR);

  const gone = rig();
  await switchedOn(gone, 'idle');
  const q3 = gone.parts.panelAnswer;
  gone.parts.panelAnswer = async (asked) => { if (asked.do === 'run-now') { await keepAsks(gone, []); return { wrong: 'x' }; } return q3(asked); };
  await keepAsks(gone, [anAsk('a1111111')]);
  await processTheAsks(gone.chrome, gone.parts);
  check('BR1: an ask that vanished while it was being started is left vanished', (await asksOf(gone)).length === 0);
  const other = rig();
  await switchedOn(other, 'idle');
  const q4 = other.parts.panelAnswer;
  other.parts.panelAnswer = async (asked) => { if (asked.do === 'run-now') { await keepAsks(other, (await asksOf(other)).map((x) => ({ ...x, state: 'done' }))); return { wrong: 'x' }; } return q4(asked); };
  await keepAsks(other, [anAsk('a1111111')]);
  await processTheAsks(other.chrome, other.parts);
  const od = (await asksOf(other))[0];
  check('BR1: an ask that is no longer running when the door answers is not turned into a refusal', od.state === 'done' && od.why === undefined);

  const stale = rig();
  await switchedOn(stale, 'idle');
  stale.state.writesANight = false;
  await stale.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW - 100000, finishedAt: NOW - 90000, doing: null, left: [], done: [] } });
  await keepAsks(stale, [anAsk('a1111111')]);
  await processTheAsks(stale.chrome, stale.parts);
  const sa = (await asksOf(stale))[0];
  check('BR1: an older run already in storage is not taken for the ask\'s own', sa.state === 'running' && sa.nightStartedAt === undefined && stale.state.runNow.length === 1);
  const quiet = rig();
  await switchedOn(quiet, 'idle');
  quiet.state.writesANight = false;
  await keepAsks(quiet, [anAsk('a1111111')]);
  await processTheAsks(quiet.chrome, quiet.parts);
  check('BR1: with no run in storage at all, starting is still written down and does not fall over', (await asksOf(quiet))[0].state === 'running' && (await asksOf(quiet))[0].nightStartedAt === undefined);
}

{
  // Starting only while the switch is on; asked again at the moment of starting.
  const off = rig();
  await keepAsks(off, [anAsk('a1111111')]);
  off.fake.setTheComputer('idle');
  await processTheAsks(off.chrome, off.parts);
  check('BR1: with the switch off nothing waiting is started, whoever moves things on', off.state.runNow.length === 0 && (await asksOf(off))[0].state === 'waiting');
  const drive = rig({ clock: () => FAR });
  await switchedOn(drive);
  await call(drive, 'autosync_run', FK);
  drive.state.driveAt = 0;
  drive.fake.setTheComputer('idle');
  await processTheAsks(drive.chrome, drive.parts);
  const d = (await asksOf(drive))[0];
  check('BR1: a Drive lost while the ask waited refuses it at the moment of starting, in words, with the time', d.state === 'refused' && drive.state.runNow.length === 0 && d.finishedAt === FAR
    && d.why === 'Checked again when it was about to start, and no longer possible: the seller\'s Google Drive is not connected');
}

{
  // A run that never began: only a quiet gap fails the ask.
  const never = async (setup) => {
    let t = NOW;
    const r = rig({ clock: () => t });
    await switchedOn(r, 'idle');
    r.state.writesANight = false;
    await call(r, 'autosync_run', FK);
    await settle();
    t = NOW + GIVE_UP_AFTER_MS + 1000;
    if (setup) await setup(r);
    await processTheAsks(r.chrome, r.parts);
    return (await asksOf(r))[0];
  };
  check('BR1: while a run is going, an ask that seems not to have begun is still waited for',
    (await never((r) => r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW + 5000, finishedAt: 0, doing: 'fk_orders', left: [], done: [] } }))).state === 'running');
  check('BR1: while the list of runs is not empty, it is still waited for',
    (await never((r) => r.chrome.storage.local.set({ [THE_QUEUE]: ['fk_orders'] }))).state === 'running');
  const finished = await never((r) => r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW - 50000, finishedAt: NOW - 40000, doing: null, left: [], done: [] } }));
  check('BR1: an older run that has finished does not hold it, and the failure carries the time', finished.state === 'failed' && finished.finishedAt === NOW + GIVE_UP_AFTER_MS + 1000);
  check('BR1: an empty list of runs does not hold it either',
    (await never((r) => r.chrome.storage.local.set({ [THE_QUEUE]: [] }))).state === 'failed');
}

{
  // What the night wrote, read as the ask's own.
  const r = rig();
  await switchedOn(r, 'idle');
  await call(r, 'autosync_run', FK);
  await settle();
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW, finishedAt: NOW + 1000, doing: null, left: [], done: [{ reportId: 'fk_orders', state: 'failed' }] } });
  await processTheAsks(r.chrome, r.parts);
  const a = (await asksOf(r))[0];
  check('BR1: a result with no day and no words reads as an empty day and empty words', a.state === 'done' && same(a.results, [{ report: 'fk_orders', day: '', state: 'failed', said: '' }]) && a.finishedAt === NOW + 1000);
  check('BR1: and the ask says how it went in words', slimAsk(BOOK, a).message === 'Finished: 0 landed, 1 did not, 0 had nothing to fetch.');
}

{
  // AJ13a: a report that landed but is missing from the night's list is still named, and counted.
  const r = rig();
  await switchedOn(r, 'idle');
  await keepAsks(r, [anAsk('c3333333', {
    state: 'running', startedAt: NOW, nightStartedAt: NOW, reportIds: ['fk_orders', 'fk_returns'], files: ['flipkart_fk_returns_2026-11-02.xlsx'],
  })]);
  await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW, finishedAt: NOW + 1000, doing: null, left: [], done: [{ reportId: 'fk_orders', state: 'failed', say: 'no', dataDate: '2026-05-02' }] } });
  await processTheAsks(r.chrome, r.parts);
  const a = (await asksOf(r))[0];
  const slim = slimAsk(BOOK, a);
  check('AJ13a: every report asked is in the results; one with a landed file but no night entry reads as landed',
    a.state === 'done' && slim.results.length === 2 && slim.results.find((x) => x.report === 'fk_returns').state === 'landed');
  check('AJ13a: and the words count it: 1 landed, 1 did not', slim.message === 'Finished: 1 landed, 1 did not, 0 had nothing to fetch.');
  await keepAsks(r, [anAsk('d4444444', { state: 'running', startedAt: NOW, nightStartedAt: NOW, reportIds: ['fk_orders', 'fk_returns'] })]);
  await processTheAsks(r.chrome, r.parts);
  const b = slimAsk(BOOK, (await asksOf(r))[0]);
  check('AJ13a: a report with neither a night entry nor a file is named as unrecorded, and counts as not landed',
    b.results.find((x) => x.report === 'fk_returns').state === 'unrecorded' && /0 landed, 2 did not/.test(b.message));
  await keepAsks(r, [anAsk('f6666666', { state: 'running', startedAt: NOW, nightStartedAt: NOW, reportIds: ['me_ads'], files: ['meesho_me_ads_summary_2026-11-02.csv'] })]);
  await processTheAsks(r.chrome, r.parts);
  check('AJ13a: a landed file of a report whose id only starts the same (me_ads_summary) is not taken for this one (me_ads)',
    slimAsk(BOOK, (await asksOf(r))[0]).results.find((x) => x.report === 'me_ads').state === 'unrecorded');
  const partlyAsk = slimAsk(BOOK, anAsk('e5555555', { state: 'done', results: [{ report: 'me_pricing', day: '', state: 'partial', said: 'PARTIAL' }, { report: 'fk_orders', day: '', state: 'landed', said: '' }] }));
  check('AJ13a: a partly fetched report is counted as partly, not as landed or failed', partlyAsk.message === 'Finished: 1 landed, 0 did not, 0 had nothing to fetch, 1 partly fetched.');
  const more = slimAsk(BOOK, anAsk('e5555556', { state: 'done', results: [{ report: 'a', state: 'partial' }, { report: 'b', state: 'landed' }, { report: 'c', state: 'landed' }, { report: 'd', state: 'failed' }] }));
  check('and the partly fetched are counted as themselves when the landed are not the same number', more.message === 'Finished: 2 landed, 1 did not, 0 had nothing to fetch, 1 partly fetched.');
  check('and a finished ask with none partly says nothing about partly', !slim.message.includes('partly'));
  check('AJ13a: the words said for a report named from its file, and for one with no outcome, are plain',
    slim.results.find((x) => x.report === 'fk_returns').said === 'Its file flipkart_fk_returns_2026-11-02.xlsx landed.'
    && b.results.find((x) => x.report === 'fk_returns').said === 'AutoSync recorded no outcome for this report.');
}

{
  // Files that landed.
  const r = rig();
  await switchedOn(r);
  await noteAFile(r.chrome, 'nothing-running.xlsx');
  check('BR1: a file landing with no ask running is not kept anywhere', (await asksOf(r)).length === 0);
  await keepAsks(r, [anAsk('a1111111', { state: 'running', startedAt: NOW, files: Array.from({ length: 200 }, (_, i) => `f${i}.xlsx`) })]);
  await noteAFile(r.chrome, 'one-too-many.xlsx');
  check('BR1: at 200 files no more are kept', (await asksOf(r))[0].files.length === 200 && !(await asksOf(r))[0].files.includes('one-too-many.xlsx'));
  await keepAsks(r, [anAsk('a1111111', { state: 'running', startedAt: NOW })]);
  await noteAFile(r.chrome, 'a.xlsx');
  await noteAFile(r.chrome, 'a.xlsx');
  await noteAFile(r.chrome, 'x'.repeat(300));
  check('BR1: a file is kept once, and a long name is cut at 200', same((await asksOf(r))[0].files, ['a.xlsx', 'x'.repeat(200)]));
}

{
  // The panel's view.
  const r = rig();
  await switchedOn(r);
  const ids = ['fk_orders', 'fk_payments'];
  const line = (a) => `Asked by your AI: ${ids.map(nameOf).join(', ')}, 2026-05-01 to 2026-05-02`;
  await keepAsks(r, [
    anAsk('a1111111', { reportIds: ids }),
    anAsk('a2222222', { reportIds: ids, waitingFor: 'run' }),
    anAsk('a3333333', { reportIds: ids, state: 'running', startedAt: NOW }),
    anAsk('a4444444', { reportIds: ids, state: 'done' }),
    anAsk('a5555555', { reportIds: ids, state: 'refused' }),
    anAsk('a6666666', { reportIds: ids, state: 'failed' }),
  ]);
  await r.chrome.storage.local.set({ [AI_NOTE]: 'a note for the seller' });
  const shown = await aiState(r.chrome, r.parts);
  check('BR1: the panel shows the switch, the note, and the waiting and running asks only, in words', shown.on === true && shown.note === 'a note for the seller' && shown.connected === false
    && shown.asks.map((x) => x.ask_id).join() === 'a1111111,a2222222,a3333333'
    && same(shown.asks.map((x) => x.panel_line), [`${line()} -- waiting for the computer to be free`, `${line()} -- waiting for the run that is going now to finish`, `${line()} -- running now`])
    && shown.asks[0].state === 'waiting' && shown.asks[2].message === 'AutoSync is fetching these now.' && same(shown.asks[0].report_names, ids.map(nameOf)));
  check('BR1: and how long the computer must be left alone', shown.idle_seconds === IDLE_SECONDS && IDLE_SECONDS === 180);
  r.parts.isConnected = () => true;
  check('BR1: the panel says when the helper is connected', (await aiState(r.chrome, r.parts)).connected === true);
  delete r.parts.isConnected;
  check('BR1: and reads no word from the helper as not connected', (await aiState(r.chrome, r.parts)).connected === false);
  await r.chrome.storage.local.set({ [AI_SWITCH]: false });
  const offShown = await aiState(r.chrome, r.parts);
  check('BR1: with the switch off the panel shows it off and no asks', offShown.on === false && same(offShown.asks, []));
  const clean = rig();
  check('BR1: with no note the note is empty', (await aiState(clean.chrome, clean.parts)).note === '');
}

{
  // The switch.
  const r = rig({ clock: () => FAR });
  const removed = [];
  r.chrome.permissions = { remove: async (x) => { removed.push(x); return true; } };
  await r.chrome.storage.local.set({ [AI_NOTE]: 'an old note' });
  r.fake.setTheComputer('active');
  check('BR1: turning it on answers on', same(await setTheSwitch(r.chrome, r.parts, true), { on: true }));
  check('BR1: and clears the old note', (await r.chrome.storage.local.get(AI_NOTE))[AI_NOTE] === '' && (await r.chrome.storage.local.get(AI_SWITCH))[AI_SWITCH] === true);
  await keepAsks(r, [anAsk('a1111111'), anAsk('a2222222', { state: 'running', startedAt: NOW }), anAsk('a3333333', { state: 'done' })]);
  check('BR1: turning it off answers off', same(await setTheSwitch(r.chrome, r.parts, false), { on: false }));
  check('BR1: and hands the helper permission back', same(removed, [{ permissions: ['nativeMessaging'] }]));
  const kept = await asksOf(r);
  check('BR1: and drops only the waiting asks, with the time and the words', kept[0].state === 'failed' && kept[0].finishedAt === FAR
    && kept[0].why === 'The seller turned AutoSync\'s AI switch off before this ask started.' && kept[1].state === 'running' && kept[1].finishedAt === undefined && kept[2].state === 'done');
  const lone = rig();
  check('BR1: with no permission calls to make, turning it off still works', same(await setTheSwitch(lone.chrome, lone.parts, false), { on: false }));
}

{
  // The port in detail.
  const r = rig();
  const opened = [];
  const sent = [];
  let listeners;
  let disconnected = 0;
  let broken = false;
  r.chrome.runtime.connectNative = (name) => {
    if (broken) throw new Error('nope');
    opened.push(name);
    listeners = { msg: [], gone: [] };
    return { onMessage: { addListener: (f) => listeners.msg.push(f) }, onDisconnect: { addListener: (f) => listeners.gone.push(f) }, postMessage: (m) => sent.push(m), disconnect: () => { disconnected += 1; } };
  };
  const thePort = makeThePort(r.chrome, r.parts);
  thePort.close();
  check('BR1: closing a port that is not open does nothing', disconnected === 0 && !thePort.isOpen());
  thePort.open();
  thePort.open();
  check('BR1: opening twice opens one connection', opened.length === 1 && thePort.isOpen());
  thePort.close();
  thePort.close();
  check('BR1: closing disconnects the helper once and the port is shut', disconnected === 1 && !thePort.isOpen());

  broken = true;
  let threw = false;
  try { thePort.open(); } catch (wrong) { threw = true; }
  await settle();
  check('BR1: when Chrome will not open the helper, it does not fall over, stays shut, and says why', threw === false && !thePort.isOpen()
    && (await aiState(r.chrome, r.parts)).note === 'Chrome would not open Kartaan Bridge: nope');
  broken = false;

  await switchedOn(r);
  await r.chrome.storage.local.set({ [AI_NOTE]: '' });
  thePort.open();
  const old = listeners;
  thePort.close();
  r.chrome.runtime.lastError = { message: 'Specified native messaging host not found.' };
  await Promise.all(old.gone.map((f) => f()));
  r.chrome.runtime.lastError = undefined;
  check('BR1: a goodbye from a port that was already closed does nothing', (await r.chrome.storage.local.get(AI_SWITCH))[AI_SWITCH] === true && (await aiState(r.chrome, r.parts)).note === '');

  thePort.open();
  r.chrome.runtime.lastError = { message: 'It went quiet.' };
  await Promise.all(listeners.gone.map((f) => f()));
  r.chrome.runtime.lastError = undefined;
  check('BR1: a helper that closes is noted in words, the port is shut, and the switch stays on', !thePort.isOpen() && (await r.chrome.storage.local.get(AI_SWITCH))[AI_SWITCH] === true
    && (await aiState(r.chrome, r.parts)).note === 'Kartaan Bridge (the MCP server) closed (It went quiet.). It is opened again within a minute while the switch is on.');
  thePort.open();
  await Promise.all(listeners.gone.map((f) => f()));
  check('BR1: with no reason given it says so', (await aiState(r.chrome, r.parts)).note === 'Kartaan Bridge (the MCP server) closed (no reason given). It is opened again within a minute while the switch is on.');
  thePort.open();
  r.chrome.runtime.lastError = { message: 'z'.repeat(200) };
  await Promise.all(listeners.gone.map((f) => f()));
  r.chrome.runtime.lastError = undefined;
  check('BR1: and no more than 120 characters of the reason', (await aiState(r.chrome, r.parts)).note.includes(`(${'z'.repeat(120)})`) && !(await aiState(r.chrome, r.parts)).note.includes('z'.repeat(121)));

  thePort.open();
  sent.length = 0;
  await Promise.all(listeners.msg.map((f) => f(null)));
  await settle();
  check('BR1: a message that is nothing is answered, with no id, as not a tool', same(sent, [{ id: null, ok: false, error: '"null" is not an AutoSync tool.' }]));
  sent.length = 0;
  await Promise.all(listeners.msg.map((f) => f({ id: 9, tool: 'autosync_run', args: FK })));
  await settle();
  check('BR1: a tool call carries its own arguments', sent.length === 1 && sent[0].id === 9 && sent[0].ok === true && sent[0].result.state === 'waiting');
  await r.chrome.storage.local.set({ [AI_NOTE]: 'Kartaan Bridge (the MCP server) closed (old). It is opened again within a minute while the switch is on.' });
  await Promise.all(listeners.msg.map((f) => f({ id: 11, tool: 'autosync_status', args: {} })));
  await settle();
  check('R160: once the helper answers, the old "helper closed" line is gone', (await aiState(r.chrome, r.parts)).note === '');
  const tooLate = listeners;
  thePort.close();
  sent.length = 0;
  await Promise.all(tooLate.msg.map((f) => f({ id: 10, tool: 'autosync_status', args: {} })));
  await settle();
  check('BR1: an answer for a port that has since closed is not sent', sent.length === 0);
}

{
  // The only places the helper is opened, and the keys.
  const here = new URL('.', import.meta.url);
  const files = readdirSync(here).filter((f) => /\.js$/.test(f) && !/\.test\.js$/.test(f));
  const offenders = files.filter((f) => /connectNative/.test(readFileSync(new URL(f, here), 'utf8')) && f !== 'bridge.js');
  check('connectNative appears in bridge.js only', offenders.length === 0 && /connectNative/.test(readFileSync(new URL('bridge.js', here), 'utf8')));
  const manifest = JSON.parse(readFileSync(new URL('manifest.json', here), 'utf8'));
  check('nativeMessaging is an OPTIONAL permission (an update never switches the extension off), asked for at the switch', !manifest.permissions.includes('nativeMessaging')
    && manifest.optional_permissions.includes('nativeMessaging') && /permissions\.request\(\{ permissions: \['nativeMessaging'\] \}\)/.test(readFileSync(new URL('panel.js', here), 'utf8')));
  const worker = readFileSync(new URL('worker.js', here), 'utf8');
  check('a day written as one row (me_views, az_health) is kept against the running ask like a landed file, so its result does not say "no outcome" (R162)',
    /addARowTo\(chrome[^\n]*\n\s*(\/\*[^*]*\*\/\s*)?await noteAFile\(chrome, fileName\);/.test(worker));
  check('a day written as one row is remembered as landed for every day the file holds, so status does not say "never landed" (PS1 item 11)',
    /await noteAFile\(chrome, fileName\);[\s\S]{0,400}try \{[\s\S]{0,80}for \(const day of added\.days \|\| \[\]\) await rememberLastLanded\(chrome, reportId, day\);\s*\} catch/.test(worker)
    && /\brememberLastLanded\b[^;]*\} from '\.\/nightly\.js'/.test(worker));
  check('the AI switch is a panel-only ask, answered by the panel door', /mayAsk: \[\.\.\.THE_PANEL_ASKS, 'ai-switch'\]/.test(worker));
  const bridge = readFileSync(new URL('bridge.js', here), 'utf8');
  check('the AI door goes through the Run now door and never calls a walk, a Drive or a portal itself', /panelAnswer\(\{ do: 'run-now'/.test(bridge) && !/tabs\.|scripting\.|fetch\(/.test(bridge));
  check('no key-looking text in the AI door', !/AIzaSy|ghp_|amzn1\./.test(bridge));
}

{
  // The copy into the locked folder on this computer (D2370).
  const r = rig();
  /* The digest is worked out before a file is posted: wait for the post itself, not a fixed pause. */
  const postedAt = async (n) => { for (let i = 0; i < 2000 && posted.length < n; i++) await new Promise((go) => setImmediate(go)); };
  let msg, gone, posted = [];
  r.chrome.runtime.connectNative = () => ({ onMessage: { addListener: (f) => { msg = f; } }, onDisconnect: { addListener: (f) => { gone = f; } }, postMessage: (m) => posted.push(m), disconnect: () => {} });
  const thePort = makeThePort(r.chrome, r.parts);
  await saveToThePc(r.chrome, r.parts, thePort, 'meesho_me_orders_2026-10-14.csv', new Uint8Array([1, 2, 3]));
  check('with the switch off no file goes to the computer', posted.length === 0 && !thePort.isOpen());
  await r.chrome.storage.local.set({ [AI_SWITCH]: true });
  const body = new Uint8Array(70000).map((_, i) => i % 256);
  const one = saveToThePc(r.chrome, r.parts, thePort, 'meesho_me_orders_2026-10-14.csv', body);
  await postedAt(1);
  const sentFile = posted[0];
  check('with it on the whole file goes over the port with its name and checksum', sentFile.name === 'meesho_me_orders_2026-10-14.csv'
    && Buffer.from(sentFile.data, 'base64').equals(Buffer.from(body)) && sentFile.sha256 === createHash('sha256').update(body).digest('hex'));
  msg({ file: sentFile.file, ok: true });
  await one;
  check('a file that arrived says nothing', (await aiState(r.chrome, r.parts)).note === '');
  const two = saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-14.csv', body);
  await postedAt(2);
  msg({ file: posted[1].file, ok: false, error: 'the checksum does not match.' });
  await two;
  check('a file that was not kept is said under the switch, with why', /x_y_2026-10-14\.csv is in your Drive but not on this computer: the checksum does not match/.test((await aiState(r.chrome, r.parts)).note));
  const three = saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-15.csv', body);
  await postedAt(3);
  await gone();
  await three;
  check('a helper that closes first is said too, as closed', /2026-10-15\.csv is in your Drive but not on this computer: Kartaan Bridge closed before it answered\./.test((await aiState(r.chrome, r.parts)).note));
  const saidFor = async (name, port) => {
    const was = r.chrome.runtime.connectNative;
    r.chrome.runtime.connectNative = port;
    await saveToThePc(r.chrome, r.parts, makeThePort(r.chrome, r.parts), name, body);
    r.chrome.runtime.connectNative = was;
    return (await aiState(r.chrome, r.parts)).note;
  };
  check('a helper that cannot be opened is said', /2026-10-21\.csv is in your Drive but not on this computer: Kartaan Bridge could not be opened\./.test(
    await saidFor('x_y_2026-10-21.csv', () => { throw new Error('nope'); })));
  check('a file the port will not take is said with why', /2026-10-22\.csv is in your Drive but not on this computer: boom$/.test(
    await saidFor('x_y_2026-10-22.csv', () => ({ onMessage: { addListener: () => {} }, onDisconnect: { addListener: () => {} }, postMessage: () => { throw new Error('boom'); }, disconnect: () => {} }))));
  const sent = posted.length;
  await saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-16.csv', { length: MOST_TO_SAVE + 1 });
  check('a file too big for the helper is not sent, and is said', posted.length === sent && /2026-10-16\.csv is in your Drive but not on this computer: it is too big/.test((await aiState(r.chrome, r.parts)).note));
  let threw = false;
  await saveToThePc(r.chrome, r.parts, { isOpen: () => true, save: async () => { throw new Error('out of memory'); } }, 'x_y_2026-10-17.csv', body).catch(() => { threw = true; });
  check('a copy that breaks never fails the landing (the file is in Drive), and is said', !threw && /2026-10-17\.csv is in your Drive but not on this computer: out of memory/.test((await aiState(r.chrome, r.parts)).note));
  const wait = globalThis.setTimeout;
  globalThis.setTimeout = (f) => wait(f, 0);
  try {
    await saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-18.csv', body);
    check('a file the helper never answers is said', /2026-10-18\.csv is in your Drive but not on this computer: Kartaan Bridge did not answer/.test((await aiState(r.chrome, r.parts)).note));
    const after = posted.length;
    await saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-19.csv', body);
    check('a helper that let a file go unanswered is not made to keep every later file waiting', posted.length === after
      && /2026-10-19\.csv is in your Drive but not on this computer: Kartaan Bridge did not answer/.test((await aiState(r.chrome, r.parts)).note));
    check('and the port says it is deaf, so the old-files copy waits', thePort.isDeaf() === true);
    msg({ file: posted[after - 1].file, ok: true });
    check('a late answer makes it not deaf again', thePort.isDeaf() === false);
    const four = saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-20.csv', body);
    await postedAt(after + 1);
    check('a late answer from that helper lets the next file go again', posted.length === after + 1);
    msg({ file: posted[after].file, ok: true });
    await four;
  } finally { globalThis.setTimeout = wait; }
  check('an ordinary file does not ask the helper to replace', !('replace' in sentFile));
  const before = posted.length;
  const row = saveToThePc(r.chrome, r.parts, thePort, 'meesho_me_views_2026-10-14.csv', new Uint8Array([9]), true);
  await postedAt(before + 1);
  check('a day-row file asks the helper to replace even a bigger copy', posted[before].replace === true);
  msg({ file: posted[before].file, ok: true });
  await row;
  await saveToThePc(r.chrome, r.parts, thePort, 'x_y_2026-10-23.csv', null);
  check('a file Drive did not take, keeping its bigger one, is not sent to the computer, and is said', posted.length === before + 1
    && /x_y_2026-10-23\.csv was not copied to this computer: your Drive kept its bigger file/.test((await aiState(r.chrome, r.parts)).note));
  const worker = readFileSync(new URL('worker.js', new URL('.', import.meta.url)), 'utf8');
  check('both ways a file reaches the Drive also hand it to the computer, after the Drive', /await landTheFile\([\s\S]{0,700}await saveToThePc\(/.test(worker) && /await addARowTo\([\s\S]{0,300}await saveToThePc\([^\n]*added\.body, true\)/.test(worker));
  check('when Drive keeps its bigger file the smaller one is not handed over', /saveToThePc\([^\n]*landed\.keptTheBigger \? null :/.test(worker));
  check('the old files the worker hands over are read from Drive and never written to it', /oldFiles: \(\) => theOldReportFiles\(\)/.test(worker)
    && !/how:/.test(worker.slice(worker.indexOf('const theOldReportFiles'), worker.indexOf('/* **THE RECIPE BOOK'))));
}

{
  // The old report files, from Drive to this computer (P0-3).
  const said = { 'a.csv': { ok: true }, 'b.csv': { ok: true, already: true }, 'c.csv': { ok: false, error: 'refused' } };
  const files = ['a.csv', 'b.csv', 'c.csv', 'd.csv', 'e.csv'].map((name) => ({ id: name, name, size: name === 'e.csv' ? String(MOST_TO_SAVE + 1) : '3' }));
  const line = async (r) => (await r.chrome.storage.local.get(AI_NOTE))[AI_NOTE];
  const done = async (r) => (await r.chrome.storage.local.get(AI_OLD_COPIED))[AI_OLD_COPIED] === true;
  const start = async ({ list = files, answer = (name) => said[name], onRead = () => {} } = {}) => {
    const r = rig();
    const sent = [];
    const read = [];
    let lists = 0;
    let open = false;
    const thePort = { deaf: false, isDeaf() { return this.deaf; }, isOpen: () => open, open: () => { open = true; }, save: async (name) => { sent.push(name); return answer(name); } };
    r.parts.oldFiles = async () => {
      lists += 1;
      return { files: list, read: async (f) => { read.push(f.name); await onRead(r, f); if (f.name === 'd.csv') throw new Error('Drive said 404'); return new Uint8Array([1]); } };
    };
    await setTheSwitch(r.chrome, r.parts, true);
    return { r, sent, read, thePort, lists: () => lists, copy: () => copyTheOldFiles(r.chrome, r.parts, thePort) };
  };

  const one = await start();
  await Promise.all([one.copy(), one.copy()]);
  check('each old file is handed over once, even when asked twice at once', one.lists() === 1 && JSON.stringify(one.sent) === JSON.stringify(['a.csv', 'b.csv', 'c.csv']));
  check('a file too big to hand over is not even read', !one.read.includes('e.csv'));
  check('the one line counts the copied, the already there and the ones that could not be read, by name',
    (await line(one.r)) === 'Copied 1 old files, 1 already there, 3 could not be read (c.csv, d.csv, e.csv).');
  await one.copy();
  check('done once, it is not done again', one.lists() === 1 && (await done(one.r)));
  await setTheSwitch(one.r.chrome, one.r.parts, true);
  await one.copy();
  check('turning the switch on again looks again', one.lists() === 2);

  const none = await start({ list: [] });
  await none.copy();
  check('with nothing old in Drive it says so', (await line(none.r)) === 'Copied 0 old files, 0 already there, 0 could not be read.');

  const busy = await start();
  busy.r.chrome.idle.queryState = async () => 'active';
  await busy.copy();
  check('never while the seller is at the computer', busy.lists() === 0 && !(await done(busy.r)));

  const running = await start();
  await running.r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW, finishedAt: 0, doing: 'x', left: [], done: [] } });
  await running.copy();
  check('never while a run is going', running.lists() === 0);

  const off = await start();
  await setTheSwitch(off.r.chrome, off.r.parts, false);
  await off.copy();
  check('never with the switch off', off.lists() === 0);

  const stopped = await start({ onRead: async (r, f) => { if (f.name === 'a.csv') await setTheSwitch(r.chrome, r.parts, false); } });
  await stopped.copy();
  check('the switch going off stops it at the next file, and it is not marked done', stopped.read.length === 1 && !(await done(stopped.r)));
  check('the switch going off while a file is read does not open the port again', stopped.sent.length === 0 && !stopped.thePort.isOpen());

  const satDown = await start({ onRead: async (r, f) => { if (f.name === 'a.csv') r.chrome.idle.queryState = async () => 'active'; } });
  await satDown.copy();
  check('the seller sitting down mid-copy stops it before the file is handed over, not marked done', satDown.sent.length === 0 && !(await done(satDown.r)));

  const runStarts = await start({ onRead: async (r, f) => { if (f.name === 'b.csv') await r.chrome.storage.local.set({ [THE_NIGHT]: { startedAt: NOW, finishedAt: 0, doing: 'x', left: [], done: [] } }); } });
  await runStarts.copy();
  check('a run starting mid-copy stops it at once, not marked done', JSON.stringify(runStarts.sent) === JSON.stringify(['a.csv']) && !(await done(runStarts.r)));

  const noDrive = await start();
  noDrive.r.parts.oldFiles = async () => { throw new Error('Drive is not connected'); };
  await noDrive.copy();
  check('a Drive that cannot be listed is said and tried again later', (await line(noDrive.r)) === 'Old files are not copied yet: Drive is not connected' && !(await done(noDrive.r)));

  const deaf = await start({ answer: () => ({ ok: false, noHelper: true, error: 'the helper did not answer.' }) });
  await deaf.copy();
  check('a helper that does not answer ends the copy at once, and says so', deaf.sent.length === 1 && (await line(deaf.r)) === 'Old files were not all copied: the helper did not answer. They are copied once Kartaan Bridge answers again.');
  check('and it is not marked done, so a later waking tries again', !(await done(deaf.r)));
  deaf.thePort.deaf = true;
  await deaf.copy();
  check('while the port is deaf nothing is fetched from Drive again', deaf.lists() === 1 && deaf.sent.length === 1);
  deaf.thePort.deaf = false;
  await deaf.copy();
  check('once a new port answers, it does try again', deaf.lists() === 2 && deaf.sent.length === 2);

  const waking = await start();
  await keepWatching(waking.r.chrome, waking.r.parts, waking.thePort);
  check('the one-minute waking does the copy', waking.lists() === 1);

  const r = rig();
  const posted = [];
  let msg;
  r.chrome.runtime.connectNative = () => ({ onMessage: { addListener: (f) => { msg = f; } }, onDisconnect: { addListener: () => {} }, postMessage: (m) => posted.push(m), disconnect: () => {} });
  const thePort = makeThePort(r.chrome, r.parts);
  thePort.open();
  const saved = thePort.save('x_y_2026-10-14.csv', new Uint8Array([1]));
  for (let i = 0; i < 2000 && !posted.length; i++) await new Promise((go) => setImmediate(go)); // eslint-disable-line no-await-in-loop
  msg({ file: posted[0].file, ok: true, already: true });
  check('the helper saying it already holds a file is passed on', (await saved).already === true);
}

console.log(`\n${ran - failures} of ${ran} passed`);
process.exit(failures ? 1 : 0);
