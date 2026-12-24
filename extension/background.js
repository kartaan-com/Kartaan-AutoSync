/* The half of the extension that a page cannot be: the clock, the queue, and
 * the record of what happened.
 *
 * **THE TWO FAULTS THIS FILE EXISTS TO MAKE IMPOSSIBLE**, both read live out of
 * his own Chrome on 2026-08-27, and between them they are why nothing has run
 * since 25 August and why the day it last ran left no trace:
 *
 *   1. **THE CLOCK STOPPED AND NOTHING PUT IT BACK.** The reference asks for its
 *      daily alarm in exactly one place -- when the extension is installed. An
 *      alarm is cleared by a reload, by a browser restart and by every update,
 *      so once it went, nothing was ever going to ask for it again, and the
 *      extension sat idle for ever with an empty queue.
 *   2. **A RUN THAT WAS INTERRUPTED WROTE NOTHING DOWN.** Everything the
 *      reference records -- the log, the day board, the summary -- is written in
 *      one function, and the path taken when a portal asks somebody to sign in
 *      does not call it. On 25 August ten real files were fetched and every
 *      layer that exists to record them stayed silent.
 *
 * **NEITHER IS FIXED BY REMEMBERING. BOTH ARE FIXED BY SHAPE:**
 *
 *   - the alarm is asked for **every time this worker starts**, which is Google's
 *     own advice and is stronger than the two events -- because neither
 *     `onStartup` nor `onInstalled` fires when an alarm is cleared while Chrome
 *     is running, and that is the case that leaves it idle for ever;
 *   - a run's record is written **before anything that can end a run**, and
 *     there is one way out of a run rather than several.
 *
 * **AND NOTHING IS KEPT IN A VARIABLE.** Chrome shuts this worker down after
 * thirty seconds of quiet and says plainly that "any global variables you set
 * will be lost". A run takes minutes -- a Meesho orders export alone can take
 * five. So the run's state lives in `chrome.storage.local`, which is cleared only
 * when the extension is removed, and every function here reads it back rather
 * than trusting anything held in memory.
 *
 * The whole of that reading is the "Chrome MV3" section of `docs/WORKING.md`.
 */

import { catchTheNextFile } from './catch-blob.js';
import {
  RELAY_TO_THE_PAGE, aFileReallyComesFrom, looksLikeASpreadsheet, onThePlatformsOwnSite,
} from './driver.js';
import { ARMED_FOR_MS, aTabToWalkIn, goTo } from './doors.js';
import {
  A_CAMPAIGN_ID, FAILED, TOO_BIG_TO_CARRY, theDaysOfARangeName, whyTheDayIsRefused, whyTheRangeIsRefused,
} from './walk.js';
import {
  ASKS_A_RANGE, CATCH_UP_REACH_DAYS, ONE_AT_A_TIME, RECHECK_ALARM, SPENDS_THE_ALLOWANCE, TAB_CLOSED_SAY, carryTheNightOn, rememberLastLanded, theDay,
} from './nightly.js';
import { IDLE_ALARM, askAgainIfWaiting, carryOnWaiting, computerInUse, startWhenFree } from './idle.js';

/** The day landed in this file's own name, whichever of the two dated shapes
 *  it is written in (see `whyTheseAreNotNames`): the ordinary
 *  `platform_report_YYYY-MM-DD.ext`, or one file per campaign,
 *  `platform_report_YYYY-MM-DD_campaign.ext`. */
function theDayInAFileName(fileName) {
  return (String(fileName || '').match(/_(\d{4}-\d{2}-\d{2})(?:_[A-Za-z0-9_-]+)?\.[a-z0-9]+$/i) || [])[1] || '';
}

/** Every day landed in this file's own name: each day from the first to the last of a range file
 *  (`platform_report_FROM_to_TO.ext`, one request for several days), the one day of any other dated
 *  name, and nothing at all for a name that only looks like a range. **A RANGE IS ASKED FIRST,
 *  because `theDayInAFileName` above would read its `_to_TO` as a campaign and answer the FROM day
 *  alone** -- and the days inside would then look like holes. Same rule as `landing.days_in_name`. */
export function theDaysInAFileName(fileName) {
  const ofARange = theDaysOfARangeName(fileName);
  if (ofARange) return ofARange;
  const one = theDayInAFileName(fileName);
  return one ? [one] : [];
}

/**
 * After a file lands: for Flipkart traffic, remember the last day it really held --
 * the latest date inside it, never later than the day in its name. Rumee's watermark
 * (`D:\rumee-auto-sync\content\flipkart.js:2560-2575`), A53.
 *
 * **JOB 6: AND FOR EVERY DATED REPORT, EVERY DAY THIS LANDING ALSO SAW ALREADY
 * IN THE FOLDER GOES INTO WHAT `daysNobodyTried` READS.** `alreadyThere` is
 * `drive.landTheFile`'s own Drive-folder listing, asked anyway for the
 * put-or-replace decision, so this costs nothing extra. **This is what lets a
 * hole BEHIND a later landed day be found at all** (F14: `me_orders` landed
 * 09-16, then 09-20, with 09-17..09-19 missing between them) -- the day just
 * landed alone would only ever move a high-water mark forward, past the hole,
 * the same fault a single "last landed" scalar could never see round.
 */
export async function afterALanding(chrome, { reportId, fileName, alreadyThere = [] }) {
  /* **A PAST PIECE ASKED BY HAND FOR A ONE-A-NIGHT REPORT IS NOT KEPT IN THE RECORD OF LANDED DAYS**: Drive's file names say what it holds (`theDaysInDrive`), and a January file would otherwise become the report's first landed day and make every day since look missed. */
  const reach = new Date(Date.now());
  reach.setDate(reach.getDate() - CATCH_UP_REACH_DAYS);
  const notTooOld = (day) => !ONE_AT_A_TIME.includes(reportId) || day >= theDay(reach);
  const days = theDaysInAFileName(fileName).filter(notTooOld);
  /* **ONE AT A TIME, NOT `Promise.all`.** `rememberLastLanded` reads, adds and
   * writes back the whole record in one storage read/write; several run
   * together would each read the same starting record and the last write
   * would win, losing every day but its own.
   *
   * **EVERY DAY OF A RANGE FILE, THIS LANDING'S AND THOSE ALREADY IN THE FOLDER (P16).** Remembering
   * only its last day, `daysNobodyTried` would see the days inside a range as holes and fetch them
   * again -- on Flipkart's orders and payments that spends the twenty a second time. */
  for (const day of [...days, ...(alreadyThere || []).flatMap((one) => theDaysInAFileName(one && one.name))].filter(notTooOld)) {
    // eslint-disable-next-line no-await-in-loop
    await rememberLastLanded(chrome, reportId, day);
  }
}

/* The reports fetched one file per campaign -- those whose recipe has
 * `campaignsFrom`. A check holds this list to recipes.json. */
export const NAMED_PER_CAMPAIGN = ['fk_ads_overall'];

/** Why these are not a report and a file name this half will act on, or null.
 *
 *  **THIS IS THE ONE BOUNDARY IN THE EXTENSION WHERE A NAME CROSSES FROM THE
 *  HALF THAT RUNS BESIDE THE PORTAL'S OWN CODE INTO THE HALF THAT HOLDS THE
 *  SELLER'S DRIVE PERMISSION**, and until this existed nothing on it asked a
 *  question. `reportId` becomes the NAME OF A FOLDER in the seller's Drive and
 *  goes into a Drive search as part of a quoted string; `fileName` becomes the
 *  name a file is put away under, and the nightly run reads the day back out of
 *  exactly that name.
 *
 *  **BOTH ARE ASKED FOR THE SHAPE THIS PRODUCT ACTUALLY MAKES, not merely for
 *  the absence of something dangerous.** Every report is `me_`/`fk_`/`az_` and
 *  lower-case letters, digits and underscores; every name this product writes is
 *  `platform_report_YYYY-MM-DD.ext`. Asking for the shape refuses a quote, a
 *  slash, a `..` and everything else nobody has thought of yet -- a list of
 *  forbidden characters is a list somebody adds to after each one is found.
 */
export function whyTheseAreNotNames(reportId, fileName) {
  const report = String(reportId ?? '');
  const called = String(fileName ?? '');
  if (!/^[a-z0-9_]{1,64}$/.test(report)) {
    return `"${report}" is not the name of a report this can put a file away for, so `
      + 'nothing has been put in the seller\'s Drive.';
  }
  /* **EVERY NAME THIS PRODUCT WRITES CARRIES ITS DAY** (his D473, 20 Oct: Meesho views too is one new
   * file a day, where it was once one undated running list). The ordinary shape first. */
  const shaped = /^[a-z0-9]{1,32}_[a-z0-9_]{1,64}_(\d{4}-\d{2}-\d{2})\.[a-z0-9]{1,8}$/.exec(called);
  /* **THE SECOND NAME: ONE FILE PER CAMPAIGN.** When more than one campaign ran,
   * the walk puts the campaign id after the day (`walk.theCampaignsFileName`,
   * the reference's own rule), so the day is no longer last. Refused here on the
   * 2026-09-21 run, which lost every day with live ads. Allowed only for a
   * report fetched per campaign, only under its own report id, and the campaign
   * part is `A_CAMPAIGN_ID`'s own letters -- no dot, slash or quote. */
  /* **THE THIRD NAME: ONE REQUEST FOR SEVERAL DAYS (P16).** `platform_report_FROM_to_TO.ext`, and
   * narrower than the dated form: the report id in the name has to be the
   * very report this message is about. Both ends real days, FROM before TO, no more days than one
   * press takes (`whyTheRangeIsRefused`). **AND ONLY FOR THE REPORTS ASKED FOR IN ONE REQUEST** (`ASKS_A_RANGE`: the Flipkart ones and Meesho orders), so a stray range name for any other report never reaches the Drive. **AND IT IS NEVER A PER-CAMPAIGN NAME** -- that shape would
   * read `_to_TO` as a campaign id, so a range-looking name for a report fetched per campaign is
   * refused outright rather than let through under the other shape. */
  const ranged = !ASKS_A_RANGE.includes(report) ? null : new RegExp('^[a-z0-9]{1,32}_' + report
    + '_(\\d{4}-\\d{2}-\\d{2})_to_(\\d{4}-\\d{2}-\\d{2})\\.[a-z0-9]{1,8}$').exec(called);
  const perCampaign = NAMED_PER_CAMPAIGN.includes(report) && !/_\d{4}-\d{2}-\d{2}_to_\d{4}-\d{2}-\d{2}\./.test(called)
    ? new RegExp('^[a-z0-9]{1,32}_' + report + '_(\\d{4}-\\d{2}-\\d{2})_[A-Za-z0-9_-]{1,64}\\.[a-z0-9]{1,8}$').exec(called)
    : null;
  if (!shaped && !perCampaign && !ranged) {
    return `"${called}" is not a name this product writes, so nothing has been put in the `
      + 'seller\'s Drive. A file is put away as platform_report_YYYY-MM-DD.extension, or as '
      + 'platform_report_YYYY-MM-DD_to_YYYY-MM-DD.extension when it is several days in one request.';
  }
  if (ranged) {
    const notARange = whyTheRangeIsRefused(ranged[1], ranged[2]);
    return notARange ? `${called}: ${notARange}` : null;
  }
  /* **AND THE DAY IN IT HAS TO BE A REAL DAY.** `2026-02-31` is the right shape
   * and is not a day, and a file under it is one `landing.data_date_in` answers
   * None for -- a file in the folder that no reader can ever reach. */
  const notADay = whyTheDayIsRefused((shaped || perCampaign)[1]);
  if (notADay) return `${called}: ${notADay}`;
  return null;
}

/* The one name the daily alarm has. Written once: two spellings of an alarm's
 * name is one alarm created and a different one looked for, and nothing would
 * ever say so. */
export const DAILY = 'kartaan-autosync-daily';

/* **THE SECOND TIMED RUN OF THE DAY (AJ13a, his order of 3 Nov 2026, D918).** The morning run is `DAILY`, at 8:00 am unless he chose another hour; this
 * one is at 4 pm and fetches ONLY the reports that are not ready by the morning (`THE_EVENING_REPORTS`, screen.js). Its own name, for the
 * reason `DAILY` has one. */
export const EVENING = 'kartaan-autosync-evening';
export const THE_EVENING_AT = Object.freeze({ hour: 16, minute: 0 });

/* **OWN TIMES (R250, his D1035, replacing the named 6 pm "returns run"): a report may have a time of its own.** One alarm per DISTINCT own time, named `OWN` + HH:MM; the reports
 * whose own time it is are fetched when it fires. The three returns reports default to an own time of 18:00 (and the day "today"). The list of times is written by the worker
 * whenever a report's time is saved (`setTheOwnTimes`); with nothing ever written the one time is 18:00. */
export const OWN = 'kartaan-autosync-own-';
export const THE_OWN_TIMES = 'kartaan-autosync-own-times';
export const THE_OWN_DEFAULT = Object.freeze(['18:00']);
const A_TIME_OF_DAY = /^([01]\d|2[0-3]):[0-5]\d$/;

/* Every day, and it is a period rather than a one-off on purpose: a one-off that
 * fires while Chrome is shut is simply never delivered, and nothing reschedules
 * it. */
export const EVERY_DAY_IN_MINUTES = 24 * 60;

/* What the run's own record is called in storage. */
export const THE_RUN = 'kartaan-autosync-run';

/* What a run can be. **A run that was interrupted is its own word**, because
 * "failed" and "somebody has to sign in" are not the same thing and telling them
 * apart is what stops every report after the first being called broken. */
export const RUNNING = 'running';
export const FINISHED = 'finished';
export const NEEDS_SIGNING_IN = 'needs-signing-in';
export const STOPPED = 'stopped';

/* The one name the keeping-awake alarm has. */
export const STAY_AWAKE = 'kartaan-autosync-awake';

/* How often it fires, in minutes. **TWO, WHICH IS THE REFERENCE'S NUMBER**, and
 * comfortably above the half minute Chrome refuses to honour. */
export const EVERY_TWO_MINUTES = 2;

/**
 * Make sure something wakes this worker regularly, whatever else has happened.
 *
 * **WHAT THIS IS FOR, SAID EXACTLY, BECAUSE IT IS EASY TO BELIEVE IT DOES MORE
 * THAN IT DOES:**
 *
 * `makeSureTheClockIsSet` is asked every time this worker starts, which is the
 * right shape -- **but nothing starts a worker that nothing is waking.** If the
 * daily alarm is cleared while Chrome is running, the one thing that would have
 * woken this worker tomorrow is the thing that is gone, so the check that would
 * have put it back never runs. That is the nine-day outage, and the current
 * shape narrows it rather than closing it. An alarm every two minutes closes it:
 * whatever else happens, something wakes this worker, and waking is when the
 * daily alarm is put back.
 *
 * **WHAT IT DOES NOT DO, and this matters more than what it does.** It does NOT
 * keep the worker alive. Chrome still shuts it down after thirty seconds of
 * quiet; this only means it is started again soon. **So anything held in a
 * variable is still lost between walks' steps** -- including the armed
 * download-cancel in `doors.js`, which has to be a variable because the cancel
 * must happen with no `await` in front of it. That hole is real, it is not this,
 * and pretending this closes it would be worse than leaving it open.
 */
export async function makeSureTheWorkerIsWoken(chrome) {
  const already = await chrome.alarms.get(STAY_AWAKE);
  if (already) return false;
  await chrome.alarms.create(STAY_AWAKE, {
    periodInMinutes: EVERY_TWO_MINUTES,
    persistAcrossSessions: true,
  });
  return true;
}

/**
 * Make sure the daily alarm exists, and say whether it had to be created.
 *
 * **ASKED EVERY TIME THE WORKER STARTS, not only when the extension is installed
 * or the profile launches.** Google's own words: "it is best to make sure
 * important alarms exists each time your service worker starts up." That is
 * stronger than the two events, and the difference is the whole of the outage:
 * `onStartup` fires when a profile first launches and `onInstalled` when the
 * extension is installed or updated, and **neither of them fires when an alarm
 * is cleared while Chrome is running.**
 */
export async function makeSureTheClockIsSet(chrome) {
  const already = await chrome.alarms.get(DAILY);
  if (already) return false;
  /* **THE HOUR THE SELLER CHOSE IS PUT BACK WITH IT, and without this line the
   * choice quietly moves.** The alarm survives a browser restart, so the hour
   * usually survives with it -- but the whole reason this function is asked on
   * every worker start is that an alarm CAN be cleared while Chrome is running,
   * and the nine-day outage is what that cost. Put back without the hour, the
   * daily run would silently move to whatever time the worker happened to wake,
   * for ever, with nothing on screen saying it had moved. */
  const chosen = (await theHourItRuns(chrome)) || UNTIL_A_SELLER_CHOOSES;
  await chrome.alarms.create(DAILY, {
    when: whenThatHourNextComes(chosen, Date.now()),
    periodInMinutes: EVERY_DAY_IN_MINUTES,
    /* Set out loud rather than left to the default. The documentation asks for
     * it explicitly "to maximize compatibility across browsers", and it is the
     * difference between an alarm surviving a browser restart and not. */
    persistAcrossSessions: true,
  });
  return true;
}

/** Make sure the 4 pm alarm exists, and say whether it had to be created. Its hour is the saved one (R250), or 4 pm until one is saved. */
export async function makeSureTheEveningIsSet(chrome) {
  const already = await chrome.alarms.get(EVENING);
  if (already) return false;
  await chrome.alarms.create(EVENING, {
    when: whenThatHourNextComes(await theEveningAt(chrome), Date.now()),
    periodInMinutes: EVERY_DAY_IN_MINUTES,
    persistAcrossSessions: true,
  });
  return true;
}

/** The own times the alarms should be at: what the worker last wrote, or 18:00 when nothing was ever written (a damaged record is the default, never a bad time). */
export async function theOwnTimes(chrome) {
  const kept = (await chrome.storage.local.get(THE_OWN_TIMES))[THE_OWN_TIMES];
  if (!Array.isArray(kept)) return [...THE_OWN_DEFAULT];
  return [...new Set(kept.filter((one) => A_TIME_OF_DAY.test(one)))].sort();
}

const anOwnAlarmAt = (at) => {
  const [hour, minute] = at.split(':').map(Number);
  return { when: whenThatHourNextComes({ hour, minute }, Date.now()), periodInMinutes: EVERY_DAY_IN_MINUTES, persistAcrossSessions: true };
};

/** Make sure one alarm exists for each own time, and none for a time nobody has any more; say whether one had to be created. */
export async function makeSureTheOwnTimesAreSet(chrome) {
  const wanted = await theOwnTimes(chrome);
  for (const alarm of await chrome.alarms.getAll()) {
    if (alarm.name.startsWith(OWN) && !wanted.includes(alarm.name.slice(OWN.length))) await chrome.alarms.clear(alarm.name);
  }
  let made = false;
  for (const at of wanted) {
    if (await chrome.alarms.get(`${OWN}${at}`)) continue;
    await chrome.alarms.create(`${OWN}${at}`, anOwnAlarmAt(at));
    made = true;
  }
  return made;
}

/** Save the own times the reports have now (only real times of day, each once), and make the alarms again the way `setTheHour` does. */
export async function setTheOwnTimes(chrome, times) {
  const kept = [...new Set((times || []).filter((one) => A_TIME_OF_DAY.test(one)))].sort();
  await chrome.storage.local.set({ [THE_OWN_TIMES]: kept });
  for (const alarm of await chrome.alarms.getAll()) {
    if (alarm.name.startsWith(OWN)) await chrome.alarms.clear(alarm.name);
  }
  for (const at of kept) await chrome.alarms.create(`${OWN}${at}`, anOwnAlarmAt(at));
  return kept;
}

/* ------------------------------------------------------- the hour it runs at */

/* What the chosen hour is called in storage. **Its own record rather than a
 * field on the run**: it is a setting, and it must outlive every run there has
 * ever been. */
export const THE_HOUR = 'kartaan-autosync-hour';

/**
 * The hour used until a seller chooses one.
 *
 * **WITHOUT THIS THE DAILY ALARM COULD BE PUSHED OUT FOR EVER, and that is the
 * other half of the nine-day outage.** Chrome's own documentation: "If neither
 * `when` nor `delayInMinutes` is set for a repeating alarm, `periodInMinutes` is
 * used as the default for `delayInMinutes`." So an alarm created with a period
 * of a day and nothing else first fires a DAY LATER -- and every event that
 * clears alarms starts that day again from nought. An extension updated once a
 * day never fires its daily alarm at all. Found by an independent reviewer,
 * 2026-09-09, in the very function written to close the other half of this.
 *
 * **HALF PAST TWO IN THE MORNING, in the seller's own time.** A night runs with
 * nobody watching, and the reference has run at this end of the night for
 * months. A seller who chooses their own hour replaces it; nobody has to.
 */
export const UNTIL_A_SELLER_CHOOSES = Object.freeze({ hour: 8, minute: 0 });

/** The hour the seller chose, or nothing at all when they never have. */
export async function theHourItRuns(chrome) {
  const held = await chrome.storage.local.get(THE_HOUR);
  const kept = held[THE_HOUR];
  if (!kept) return null;
  const hour = Number(kept.hour);
  const minute = Number(kept.minute);
  /* **ASKED ON THE WAY OUT AS WELL AS ON THE WAY IN.** A record that is not a
   * time of day gives `setHours(NaN)` and then an alarm asked for at `NaN`, and
   * an alarm Chrome cannot make is a daily run that never happens. Read as "no
   * hour chosen", the seller gets the default and a run, which is the answer
   * that costs nothing. */
  if (!Number.isInteger(hour) || !Number.isInteger(minute)
      || hour < 0 || hour > 23 || minute < 0 || minute > 59) {
    return null;
  }
  return { hour, minute };
}

/**
 * Why that is not a time of day, or nothing at all.
 *
 * **ASKED OF EXACTLY WHAT THE BOX HANDS BACK, never of a tidied copy of it.**
 * That is `walk.js`'s own lesson about the day a walk is fetching, arriving
 * here: a time box hands back the text `"09:00"`, and an UNANSWERED one hands
 * back `""` -- which `Number` turns into 0. Asked as two numbers, an empty box
 * therefore sets the daily run to midnight and looks exactly like somebody
 * choosing midnight. So the text itself is what is asked.
 */
export function whyThatIsNotATimeOfDay(said) {
  const text = String(said ?? '');
  if (!text) {
    return 'No time was chosen. Pick one on the clock and press Save.';
  }
  if (!/^\d{2}:\d{2}$/.test(text)) {
    return `"${text}" is not a time of day. It is written as hours and minutes, like 04:30.`;
  }
  const [hour, minute] = text.split(':').map(Number);
  if (hour > 23 || minute > 59) {
    return `"${text}" is not a time of day.`;
  }
  return null;
}

/** The time of day that text says, or nothing when it does not say one. */
export function theTimeOfDayIn(said) {
  if (whyThatIsNotATimeOfDay(said)) return null;
  const [hour, minute] = String(said).split(':').map(Number);
  return { hour, minute };
}

/**
 * When that hour next comes round, as a moment.
 *
 * **IN THE SELLER'S OWN TIME, because it is the seller's own night.** A run at
 * "four in the morning" means four where they are.
 */
export function whenThatHourNextComes({ hour, minute }, now) {
  const today = new Date(now);
  today.setHours(hour, minute, 0, 0);
  if (today.getTime() > now) return today.getTime();
  return today.getTime() + EVERY_DAY_IN_MINUTES * 60000;
}

/**
 * Set the hour the daily run happens at.
 *
 * **THE ALARM IS CLEARED AND MADE AGAIN, because Chrome has no way to move
 * one.** `alarms.create` with a name that already exists replaces it -- the
 * documentation says so -- but clearing first makes that true rather than
 * assumed, and leaves nothing behind if the create throws.
 */
export async function setTheHour(chrome, { at, now = () => Date.now() }) {
  const wrong = whyThatIsNotATimeOfDay(at);
  if (wrong) throw new Error(wrong);
  const { hour, minute } = theTimeOfDayIn(at);
  await chrome.storage.local.set({ [THE_HOUR]: { hour, minute } });
  await chrome.alarms.clear(DAILY);
  const when = whenThatHourNextComes({ hour, minute }, now());
  await chrome.alarms.create(DAILY, {
    when,
    periodInMinutes: EVERY_DAY_IN_MINUTES,
    persistAcrossSessions: true,
  });
  return when;
}

/* ------------------------------------------- the evening time, and the own times (R250) */

/* What the evening time is called in storage: a seller setting saved like the morning one (`THE_HOUR`). */
export const THE_EVENING_SAVED = 'kartaan-autosync-evening-hour';

/** A saved time of day, or the fallback when nothing valid is saved (a bad record is the default, never NaN -- the same check as `theHourItRuns`). */
async function aSavedTime(chrome, key, fallback) {
  const kept = (await chrome.storage.local.get(key))[key];
  if (!kept) return fallback;
  const hour = Number(kept.hour);
  const minute = Number(kept.minute);
  if (!Number.isInteger(hour) || !Number.isInteger(minute) || hour < 0 || hour > 23 || minute < 0 || minute > 59) return fallback;
  return { hour, minute };
}

/** The evening run's time: the saved one, or 4 pm. */
export const theEveningAt = (chrome) => aSavedTime(chrome, THE_EVENING_SAVED, THE_EVENING_AT);

/** The two named runs' times now, each as hours and minutes. */
export async function theRunTimes(chrome) {
  return {
    morning: (await theHourItRuns(chrome)) || UNTIL_A_SELLER_CHOOSES,
    evening: await theEveningAt(chrome),
  };
}

/** What the panel is told about the clock: the two saved times as HH:MM, and when each alarm will really next fire (from Chrome's own alarms, not from the saved times). `own` lists each own time with its next firing. */
export async function theClock(chrome) {
  const chosen = await theHourItRuns(chrome);
  const at = (t) => `${String(t.hour).padStart(2, '0')}:${String(t.minute).padStart(2, '0')}`;
  const times = await theRunTimes(chrome);
  const next = async (name) => {
    const alarm = await chrome.alarms.get(name);
    return (alarm && (alarm.scheduledTime || alarm.when)) || null;
  };
  const own = [];
  for (const time of await theOwnTimes(chrome)) own.push({ time, at: await next(`${OWN}${time}`) });
  return {
    times: { morning: at(times.morning), evening: at(times.evening) },
    chosen: chosen ? at(chosen) : '',
    nextAt: await next(DAILY),
    eveningAt: await next(EVENING),
    own,
  };
}

/** A time of day in the words a seller reads: 4:00 pm. */
export function inTheSellersWords({ hour, minute }) {
  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${hour < 12 ? 'am' : 'pm'}`;
}

const THE_RUN_NAMES = Object.freeze({ morning: 'Morning', evening: 'Evening' });

/** Why a time cannot be given to a run because another run has it, or nothing when it is free. Two runs may not share a time. */
export function whyTwoRunsClash(times, which, at) {
  for (const other of Object.keys(THE_RUN_NAMES)) {
    if (other === which) continue;
    if (times[other].hour === at.hour && times[other].minute === at.minute) {
      return `${THE_RUN_NAMES[which]} run cannot be at ${inTheSellersWords(at)}: the ${THE_RUN_NAMES[other].toLowerCase()} run is already then. Pick another time.`;
    }
  }
  return null;
}

/** Why a run cannot be moved to that text (not a time, or already taken by another run), or nothing. */
export async function whyThatRunTimeIsRefused(chrome, which, said) {
  if (!Object.keys(THE_RUN_NAMES).includes(which)) return 'Pick the morning or the evening run.';
  const wrong = whyThatIsNotATimeOfDay(said);
  if (wrong) return wrong;
  return whyTwoRunsClash(await theRunTimes(chrome), which, theTimeOfDayIn(said));
}

/** Why a report's own time is refused: not a time of day, or the same as the morning or the evening run (two runs may not share a time). Nothing when it is fine. */
export async function whyAnOwnTimeIsRefused(chrome, said) {
  const wrong = whyThatIsNotATimeOfDay(said);
  if (wrong) return wrong;
  const at = theTimeOfDayIn(said);
  const times = await theRunTimes(chrome);
  for (const [which, name] of Object.entries(THE_RUN_NAMES)) {
    if (times[which].hour === at.hour && times[which].minute === at.minute) {
      return `An own time cannot be ${inTheSellersWords(at)}: the ${name.toLowerCase()} run is already then. Pick another time.`;
    }
  }
  return null;
}

/** Set the evening time: saved, and the alarm cleared and made again the way `setTheHour` does it. */
export async function setARunTime(chrome, { which, at, now = () => Date.now() }) {
  if (which !== 'evening') throw new Error('Only the evening time is set here.');
  const refused = await whyThatRunTimeIsRefused(chrome, which, at);
  if (refused) throw new Error(refused);
  const { hour, minute } = theTimeOfDayIn(at);
  await chrome.storage.local.set({ [THE_EVENING_SAVED]: { hour, minute } });
  await chrome.alarms.clear(EVENING);
  const when = whenThatHourNextComes({ hour, minute }, now());
  await chrome.alarms.create(EVENING, { when, periodInMinutes: EVERY_DAY_IN_MINUTES, persistAcrossSessions: true });
  return when;
}

/**
 * Start a run, and write it down before anything is attempted.
 *
 * **WRITTEN DOWN FIRST, NOT AT THE END.** A record made only when a run finishes
 * is a record that does not exist for any run that did not -- which is every run
 * worth reading about. This is also what lets the next start see that one is
 * already going.
 */
export async function startTheRun(chrome, { at, doing }) {
  const held = await theRun(chrome);
  if (held && held.state === RUNNING) {
    return { ...held, alreadyGoing: true };
  }
  const run = {
    state: RUNNING,
    startedAt: at,
    finishedAt: null,
    /* What is still to do, and what has been done. **Both are written down at
     * every step**, because the worker can be shut down between any two of them
     * and whatever was only in a variable is gone. */
    left: [...doing],
    done: [],
    lines: [],
    why: '',
  };
  await write(chrome, run);
  return { ...run, alreadyGoing: false };
}

/**
 * Say what happened to one report, and write it down before going on.
 *
 * **ONE REPORT AT A TIME, EACH ONE SAVED AS IT HAPPENS.** The reference kept the
 * whole run in memory and wrote it out at the end, so an interruption took the
 * lot. Written as it goes, an interruption costs the report in flight and
 * nothing else.
 */
export async function recordOneReport(chrome, { reportId, state, say, at }) {
  const run = await theRun(chrome);
  if (!run || run.state !== RUNNING) {
    /* **REFUSED RATHER THAN INVENTED.** Recording against a run that is not
     * happening would build a record of a run nobody asked for, and it would
     * hide the real fault: something is calling this after the run ended. */
    throw new Error('Nothing can be recorded against a run that is not going.');
  }
  run.done.push({ reportId, state, say, at });
  run.left = run.left.filter((one) => one !== reportId);
  run.lines.push({ at, reportId, say });
  await write(chrome, run);
  return run;
}

/**
 * End the run, whatever ended it, and leave the record behind.
 *
 * **THE ONLY WAY OUT OF A RUN, AND IT ALWAYS WRITES.** The fault this replaces is
 * exactly one missing call: the reference's sign-in path skipped the one function
 * that writes the log, the board and the summary, so a run that fetched ten real
 * files left no trace of any of them. Here there is nothing to skip -- finishing,
 * being interrupted and being stopped all come through this one door, and the
 * record is written before anything else is done.
 *
 * **AND WHAT WAS ALREADY DONE IS KEPT.** A run that ends because a portal asks
 * for a sign-in has usually done real work first; calling the whole run a failure
 * throws that away and sends somebody looking for files that are already there.
 */
export async function endTheRun(chrome, { state, why = '', at }) {
  if (state === RUNNING) {
    throw new Error('A run cannot be ended by saying it is still going.');
  }
  const run = await theRun(chrome);
  if (!run) {
    /* Nothing to end. Said plainly rather than writing a run that never
     * started, which would put a phantom row on the day board. */
    return null;
  }
  const ended = { ...run, state, why, finishedAt: at };
  await write(chrome, ended);
  return ended;
}

/** The run as it stands, read back rather than remembered. */
export async function theRun(chrome) {
  const held = await chrome.storage.local.get(THE_RUN);
  return held[THE_RUN] || null;
}

async function write(chrome, run) {
  await chrome.storage.local.set({ [THE_RUN]: run });
}

/**
 * What a run that was cut short still owes.
 *
 * **A DAY IS NEVER LOST BECAUSE A RUN ENDED EARLY.** Whatever was left when it
 * stopped is what the next run starts with, on top of whatever is owed by then.
 * The reference emptied its queue on a sign-in prompt and the reports behind it
 * were simply never mentioned again.
 */
export function stillOwedFrom(run) {
  if (!run || run.state === RUNNING) return [];
  return [...run.left];
}

/* ------------------------------------------------- the walk that outlives its page */

/* What the walk in flight is called in storage.
 *
 * **A WALK NO LONGER FITS IN ONE PAGE, AND THAT IS CHROME'S RULE RATHER THAN A
 * CHOICE (D200).** The walk runs inside the portal's own page, because a service
 * worker is shut down after thirty seconds and a Meesho orders export takes five
 * minutes. But the walk's first step is to GO somewhere, and going somewhere
 * destroys the page that asked. Three walks died on his own Meesho panel on
 * 5 September with "the message channel closed before a response was received",
 * which is what that teardown looks like from this side.
 *
 * **SO THE PLACE IN THE WALK LIVES HERE, IN STORAGE, WHICH IS THE ONE THING
 * THAT SURVIVES BOTH THE PAGE AND THIS WORKER.** The page that Chrome draws next
 * asks for it and carries on. The reference has answered it this way for months:
 * its content script announces itself on every page load and asks the background
 * which job it is on, and the job lives in the background, never in the page. */
export const THE_WALK = 'kartaan-autosync-walk';

/* How long a walk in flight is still believed, in milliseconds.
 *
 * **THE SAME NUMBER AS THE DOWNLOAD-CANCEL'S, TAKEN FROM IT RATHER THAN WRITTEN
 * AGAIN.** They bound the same thing -- how long one walk may go on -- and two
 * copies of one number is how they come to disagree without anybody noticing.
 *
 * **AND IT HAS TO RUN OUT.** A tab the seller closes mid-walk, or a page that
 * never draws, would otherwise leave a record here for ever -- and the next
 * portal page that happened to open with that same tab number would pick up a
 * walk from some earlier night and start clicking. */
export const A_WALK_LASTS_MS = ARMED_FOR_MS;

/**
 * Start a walk, and write where it is before anything can tear the page down.
 *
 * **WRITTEN DOWN FIRST, for the same reason the run is.** A place recorded after
 * the navigation is a place recorded after the page that would have recorded it
 * has already gone.
 */
export async function beginTheWalk(chrome, { tabId, at = 0, startedAt = Date.now(), ...rest }) {
  const walk = {
    tabId, at, startedAt, carryOnUntil: startedAt + A_WALK_LASTS_MS, answer: null, ...rest,
  };
  await chrome.storage.local.set({ [THE_WALK]: walk });
  return walk;
}

/**
 * The walk this page should carry on, or nothing.
 *
 * **REFUSED FOR ANY OTHER TAB, AND FOR ONE THAT HAS RUN OUT OF TIME.** Every
 * portal page the seller opens asks this question -- it is a manifest content
 * script, it runs on all of them -- so answering loosely means an ordinary page
 * the seller opened themselves starts clicking through a report.
 */
export async function theWalkInFlight(chrome, { tabId, at = Date.now(), pickingItUp = false }) {
  const held = await chrome.storage.local.get(THE_WALK);
  const walk = held[THE_WALK] || null;
  if (!walk) return null;
  if (walk.tabId !== tabId) return null;
  if (walk.answer) return null;
  if (at >= walk.carryOnUntil) return null;
  /* **A PAGE TAKING IT UP SAYS WHICH STEP IT TOOK UP, AND THAT IS NOT
   * BOOKKEEPING (see the `go` below).** It is the only thing that can tell "the
   * page never drew" apart from "the page drew, carried on walking, and is still
   * loading the last advert".
   *
   * **THE STEP, NOT THE TIME.** Two readings of the clock a few lines apart come
   * back with the same millisecond on any quick machine, so a comparison of
   * times answers "no" to something that really did happen -- which fails in the
   * direction that kills a good walk. The step number cannot tie. */
  if (pickingItUp) {
    await chrome.storage.local.set({ [THE_WALK]: { ...walk, pickedUpFrom: walk.at } });
  }
  return walk;
}

/**
 * Move the place on, and say nothing else about it.
 *
 * **CALLED WHILE THE PAGE IS STILL THERE AND BEFORE IT IS SENT ANYWHERE.** This
 * is the one ordering in the whole file that cannot be got wrong: written
 * afterwards, the page is already gone and there is nothing left to write it.
 */
export async function theWalkMovedOn(chrome, { tabId, at }) {
  const held = await chrome.storage.local.get(THE_WALK);
  const walk = held[THE_WALK] || null;
  if (!walk || walk.tabId !== tabId) return null;
  const moved = { ...walk, at };
  await chrome.storage.local.set({ [THE_WALK]: moved });
  return moved;
}

/**
 * End the walk, whatever ended it, and leave the answer behind.
 *
 * **THE ONLY WAY OUT, and it always writes** -- the same shape as `endTheRun`
 * and for the same reason. The page that finished the walk is about to be
 * forgotten; if the answer is not written here it is not written anywhere.
 */
export async function endTheWalk(chrome, { tabId, answer, at = Date.now() }) {
  const held = await chrome.storage.local.get(THE_WALK);
  const walk = held[THE_WALK] || null;
  if (!walk) return null;
  if (tabId !== undefined && walk.tabId !== tabId) return null;
  const ended = { ...walk, answer: answer || null, finishedAt: at };
  await chrome.storage.local.set({ [THE_WALK]: ended });
  return ended;
}

/**
 * Start one report's walk in a tab, and hand it to the page half.
 *
 * **THE BOOKS ARE OPENED BEFORE THE PAGE IS TOLD ANYTHING, and that ordering is
 * the same one as `go`'s.** The walk's very first step is a `go`, so the page
 * that is being asked to start may be destroyed within a second of hearing. If
 * the record is not already written by then, `go` has nothing to move on, the
 * next page asks where the walk was and is told nothing, and the walk is over
 * before it began -- which reads exactly like the fault this all exists to fix.
 *
 * **AND THE ANSWER IS NOT AWAITED, because it is not coming.** The message that
 * starts a walk is replied to by a page that will be gone. Where the walk got to
 * is read back out of the record, which is why the record exists.
 */
export async function startAWalk(chrome, {
  /* **SIXTY, NOT THIRTY -- HIS FLIPKART VIEWS REPORT, 2026-09-14.** This waits
   * for the browser to call the whole page finished, and Flipkart's Seller
   * Insights was measured at 38 seconds for that (its own content was ready at
   * 3; the rest is pictures and other people's scripts), so the report failed
   * before its first step. A page that finishes sooner is not held any longer. */
  reportId, dataDate, openAt, patience = 60,
  /* Handed in only so a check can stand at the moment the page is sent
   * anywhere and read what was already written down. Everything else in this
   * file takes `chrome` the same way and for the same reason. */
  go = goTo,
  ...rest
}) {
  if (!openAt) {
    /* **NAMED RATHER THAN GUESSED.** Which portal page a report's walk starts
     * from is the recipe's business, not this file's -- this half knows no
     * platform and must not learn one. */
    throw new Error('A walk has to be told which portal page to start from.');
  }

  /* **THE TAB IS OURS, NOT WHICHEVER ONE SOMEBODY HAPPENED TO HAND OVER, and
   * that is the difference between this working at two in the morning and
   * not.** Chrome throttles a tab's timers when a different tab is selected in
   * that tab's window, or when that window is minimised -- **not** when the
   * screen is unattended and nobody is looking. A tab in the seller's own window
   * is, at night, one of many unselected tabs, and every wait in the walk is
   * stretched: the reference measured a fifteen-second wait taking nine minutes.
   * `aTabToWalkIn` answers with the only tab of a window of our own, unfocused
   * and not minimised. */
  const tab = await aTabToWalkIn(chrome, { address: 'about:blank', fresh: true });
  if (!tab || tab.id === undefined) {
    throw new Error('There is nowhere to walk: no tab could be opened.');
  }

  /* **THE BOOKS ARE OPENED BEFORE THE PAGE EXISTS, not merely before it is told
   * anything.** The page asks for its walk the moment it loads. Written after,
   * the page has already asked and been told nothing, and the walk is over
   * before it began.
   *
   * **AND THAT IS WHY THE TAB IS OPENED BLANK FIRST.** Opened straight at the
   * portal it would start loading while this line was still being written, and
   * which of the two won would depend on the night. */
  const walk = await beginTheWalk(chrome, { tabId: tab.id, reportId, dataDate, ...rest });

  /* **NOTHING IS PUSHED AT THE PAGE. THE PAGE ASKS.** An earlier version of this
   * sent the page a `walk` message the instant the tab was made -- at a blank
   * page, where our own half is not running and nothing was listening. The
   * reference has never done it that way: its content script announces itself on
   * every page load and asks the background which job it is on. **One way in,
   * used by the first page and by every page after it**, rather than a special
   * path for the first that only the first can get wrong. */
  try {
    await go(chrome, { tabId: tab.id, address: openAt, patienceSeconds: patience });
  } catch (wrong) {
    /* **A PAGE THAT HAS ALREADY TAKEN THE WALK UP MEANS IT STARTED (A53,
     * 2026-09-15).** Chrome's "finished" counts every late script; the page half
     * runs long before that. His `fk_claims` was written off as "could not be
     * started at all ... after 60 seconds" while its walk went on and put the file
     * in Drive -- the same case `carryOut`'s `go` already refuses to kill. */
    const since = (await chrome.storage.local.get(THE_WALK))[THE_WALK];
    if (since && since.tabId === tab.id && since.pickedUpFrom !== undefined && !since.answer) {
      return walk;
    }
    throw wrong;
  }
  return walk;
}

/**
 * Write down a walk that nobody is ever going to finish.
 *
 * **UNTIL THIS EXISTED, NOTHING ANYWHERE TURNED AN ABANDONED WALK INTO A
 * RECORDED FAILURE (A26R3).** A walk's answer was only ever written by the page
 * saying `walk-done` or by the tab being closed. If the page could not speak at
 * all -- the message failing, the worker gone, the page torn down between two
 * lines -- the record simply sat there saying nothing. Past its fifteen minutes
 * `theWalkInFlight` stopped handing it back, and that was the end of it: no
 * answer, no line, no report, and nothing anywhere saying why.
 *
 * **THAT IS THE FAULT `background.js` OPENS BY NAMING** -- "a run that was
 * interrupted wrote nothing down" -- arriving by a door nobody had watched.
 *
 * **IT HANGS OFF THE ALARM THAT WAKES THIS WORKER EVERY TWO MINUTES**, which is
 * the only thing that reliably happens when nothing else is happening. That is
 * the second job that alarm now does, and it is the more useful one.
 */
export async function sweepUpAnAbandonedWalk(chrome, { at = Date.now() } = {}) {
  const held = await chrome.storage.local.get(THE_WALK);
  const walk = held[THE_WALK] || null;
  if (!walk || walk.answer) return null;
  if (at < walk.carryOnUntil) return null;
  return endTheWalk(chrome, {
    tabId: walk.tabId,
    at,
    answer: {
      state: FAILED,
      reportId: walk.reportId || null,
      dataDate: walk.dataDate || null,
      /* **SAID AS WHAT IT IS.** "It stopped and never said why" is a different
       * problem from any of the named ones, and reporting it as one of those
       * would send somebody to look at the portal. */
      say: 'This report stopped part way through and never said what happened. '
        + 'Nothing has been written for it, and the run gave up waiting.',
      pageWas: '',
    },
  });
}

/**
 * A secret nothing but this extension can know, for one file.
 *
 * **THIS IS WHAT STOPS A PORTAL PAGE PUTTING ITS OWN BYTES IN THE SELLER'S
 * DRIVE (D135).** `catch-blob.js` has to run in the page's own world -- there is
 * nowhere else the bytes of a file the page built itself ever exist -- and
 * anything running there is beside somebody else's adverts. So the extension's
 * own half believes a message from that world only when it carries this, and it
 * is fresh for every file: the page cannot learn it before the genuine message
 * is sent, and by then the genuine message has been taken.
 *
 * **THIRTY-TWO BYTES FROM THE BROWSER'S OWN RANDOM SOURCE.** `Math.random` is
 * predictable by design and is documented as unsuitable for exactly this.
 */
export function aFreshSecret(crypto) {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return [...bytes].map((one) => one.toString(16).padStart(2, '0')).join('');
}

/**
 * Arm the catcher in one tab, and answer with the secret it will use.
 *
 * **PUT IN ONE FILE AT A TIME, NOT LOADED ON EVERY PORTAL PAGE.** It used to be
 * a content script sitting armed on every page the seller opened; now it exists
 * only for the moment a report is actually being fetched.
 *
 * **THE SECRET IS HANDED OVER AS AN ARGUMENT**, which is the whole point: it
 * never crosses `postMessage`, so nothing on the page can read it on the way in.
 */
export async function armTheCatcher(chrome, { tabId, secret }) {
  await chrome.scripting.executeScript({
    target: { tabId },
    world: 'MAIN',
    func: catchTheNextFile,
    args: [secret],
  });
  return secret;
}

/**
 * Answer the one question the page half cannot answer for itself.
 *
 * **WITHOUT THIS THE EXTENSION CANNOT FETCH A SINGLE REPORT** -- `content.js`
 * asks the background to go somewhere, to take a file and to write a line, and
 * cycle 46 found that nothing anywhere was listening. Everything was built and
 * nothing was joined up.
 *
 * **ONLY FROM OUR OWN PAGE HALF, and that is checked rather than assumed.**
 * `chrome.runtime.onMessage` also carries messages from other extensions and
 * from web pages that have been allowed to send them, and a message with no tab
 * behind it is not one of ours.
 */
export function answerThePage(chrome, parts) {
  /* **NOT ITSELF ASYNC, and that is not a detail.** A message this does not
   * recognise has to be refused BEFORE any promise exists, or the worker tells
   * Chrome it will answer later and then never does -- which holds the channel
   * open and throws away whatever another listener would have said. */
  return (asked, from) => {
    const tabId = from && from.tab && from.tab.id;
    if (!asked || !asked.do || !tabId) return null;
    if (from.id && from.id !== chrome.runtime.id) return null;
    if (!KNOWN.includes(asked.do)) return null;
    /* **AND THE PAGE'S OWN ADDRESS, AS CHROME GIVES IT**, which is what a new link
     * is asked to share its site with -- never what the page says about itself. */
    return carryOut(chrome, parts, asked, tabId, String(from.url || ''));
  };
}

/** What the page half may ask for. Written once, so refusing an unknown message
 *  and carrying out a known one cannot disagree about which is which. */
export const KNOWN = ['go', 'arm-the-catcher', 'take-file', 'fetch-this', 'land-the-file', 'what-is-held', 'say',
  'resume?', 'walk-done', 'add-to-the-list', 'keep-the-campaigns', 'the-campaigns', 'route-to',
  'tried-signing-in', 'reloaded-once'];

/** Where the campaigns that ran on a day are kept, by report and day (2026-09-15). */
export const THE_CAMPAIGNS = 'kartaan-autosync-campaigns';
/** How many report-days of campaigns are kept. Enough for a month of catching up. */
export const CAMPAIGN_DAYS_KEPT = 60;

/**
 * Keep the campaigns that ran on a day, as the ads daily file said.
 *
 * **ASKED SOMETHING, because a page sends it.** Each id goes on to be typed into a
 * portal's search box, so only an id that looks like one is kept, and a list that
 * is not all ids keeps nothing.
 */
export async function keepTheCampaigns(chrome, { reportId, dataDate, campaigns } = {}) {
  if (!/^[a-z]{2}_[a-z0-9_]{1,40}$/.test(String(reportId || ''))) {
    return { wrong: 'That is not a report, so no campaigns were kept.' };
  }
  if (whyTheDayIsRefused(dataDate)) return { wrong: 'That is not a day, so no campaigns were kept.' };
  if (!Array.isArray(campaigns) || campaigns.length > 100
    || !campaigns.every((one) => typeof one === 'string' && A_CAMPAIGN_ID.test(one))) {
    return { wrong: 'Those are not campaign ids, so nothing was kept.' };
  }
  const held = (await chrome.storage.local.get(THE_CAMPAIGNS))[THE_CAMPAIGNS] || {};
  const kept = { ...held, [`${reportId}|${dataDate}`]: [...new Set(campaigns)] };
  const oldestFirst = Object.keys(kept)
    .sort((a, b) => String(a.split('|')[1]).localeCompare(String(b.split('|')[1])));
  while (oldestFirst.length > CAMPAIGN_DAYS_KEPT) delete kept[oldestFirst.shift()];
  await chrome.storage.local.set({ [THE_CAMPAIGNS]: kept });
  return { kept: kept[`${reportId}|${dataDate}`].length };
}

/** The campaigns kept for a report and day, or null when none were ever kept --
 *  which is "not known", not "none ran". */
export async function theCampaignsKept(chrome, { reportId, dataDate } = {}) {
  const held = (await chrome.storage.local.get(THE_CAMPAIGNS))[THE_CAMPAIGNS] || {};
  const found = held[`${String(reportId)}|${String(dataDate)}`];
  return Array.isArray(found) ? found : null;
}

/** Where the panel lives, as one name. Asked of a message's sender below, and
 *  opened by the toolbar button in `worker.js` -- so the page that is opened and
 *  the page that is believed cannot be two different files. */
export const THE_PANEL = 'panel.html';

/** What the debug relay may ask for, and it is not `THE_PANEL_ASKS`. Connecting
 *  a Drive, saving the panel name and moving the daily clock stay panel-only,
 *  because a page we do not control should never be able to do those. */
export const THE_RELAY_ASKS = Object.freeze(['run-now', 'how-it-stands', 'reload-the-extension']);

/** May the relay be answered this? Separate and pure so both answers can be
 *  checked, which a constant read straight out of the module cannot be. */
export function theRelayAllows(on, asked) {
  return Boolean(on) && THE_RELAY_ASKS.includes(asked && asked.do);
}

/** An address without whatever follows the `?` or the `#`. */
export function theSamePage(address) {
  return String(address || '').split('#')[0].split('?')[0];
}

/**
 * Answer the panel, and nothing else.
 *
 * **ITS OWN LISTENER RATHER THAN MORE OF `answerThePage`, and the difference is
 * the question each one can ask.** The page half's listener requires a TAB
 * behind the message, because a content script always has one and a message from
 * another extension does not. **That is right for it and would be a weaker test
 * here**: this asks something the content script's listener cannot, that the
 * message came from THIS extension's own panel page, by name. A portal page
 * running our content script can therefore never start a night, connect a Drive
 * or move the daily clock -- and it could if these were simply added to `KNOWN`.
 *
 * `sender.url` is set by Chrome, not by whoever sent the message.
 */
export function answerThePanel(chrome, parts) {
  /* **NOT ITSELF ASYNC, for the same reason `answerThePage` is not.** A message
   * this does not recognise has to be refused BEFORE any promise exists, or the
   * worker tells Chrome it will answer later and then never does -- which holds
   * the channel open and throws away whatever another listener would have
   * said. */
  return (asked, from) => {
    if (!asked || !asked.do) return null;
    if (!from || from.id !== chrome.runtime.id) return null;
    /* **THE TOP OF A TAB, NEVER A FRAME INSIDE ONE, and this is the second lock
     * on a door that had one.** `sender.url` for a content script in a SUB-FRAME
     * is the sub-frame's address -- which is the classic shape of this bypass:
     * put a trusted address in a frame and inherit its identity. It cannot be
     * done today only because `panel.html` is not in the manifest's
     * `web_accessible_resources`, so no portal page can load it at all. **That is
     * one manifest key standing between a seller's Drive and a page we do not
     * control**, found by an independent reviewer on 2026-09-09, and a check now
     * pins it as well. This is the lock that does not depend on that key. */
    if (from.frameId !== undefined && from.frameId !== 0) return null;
    /* **COMPARED WITHOUT WHATEVER IS AFTER THE `?` OR THE `#`.** Those are the
     * same page -- a seller who bookmarks the panel with a fragment on the end
     * would otherwise get a panel that silently answers nothing, which reads as
     * the extension being broken. */
    /* **AND THE ONE HOLE IN THAT, OPENED ON 11 SEPTEMBER 2026 AND MEANT TO BE
     * SHUT.** While `RELAY_TO_THE_PAGE` is on, the walk's own page may ask these
     * two and only these two, so the fetching can be driven and read from a live
     * page instead of a screenshot at a time. Off, this clause is false for
     * everything and the door is exactly the door it was. */
    if (theSamePage(from.url) !== chrome.runtime.getURL(THE_PANEL)
      && !theRelayAllows(RELAY_TO_THE_PAGE, asked)) return null;
    if (!parts.mayAsk.includes(asked.do)) return null;
    return parts.answer(asked);
  };
}

async function carryOut(chrome, parts, asked, tabId, pageAddress = '') {
  const { goTo, takeTheFile, landTheFile, addARow, whatIsHeld, watching, say, secret } = parts;
  if (asked.do === 'resume?') {
    /* **EVERY PORTAL PAGE THE SELLER OPENS ASKS THIS**, because the page half is
     * a manifest content script and runs on all of them. Almost every answer is
     * nothing, and nothing is the safe answer: the alternative is an ordinary
     * page somebody opened themselves starting to click through a report. */
    return { walk: await theWalkInFlight(chrome, { tabId, pickingItUp: true }) };
  }
  if (asked.do === 'walk-done') {
    /* **THE ANSWER COMES BACK AS ITS OWN MESSAGE, NOT AS A REPLY.** A walk spans
     * several pages now, so the reply to the message that STARTED it went down
     * with the first page -- which is exactly the "message channel closed before
     * a response was received" seen three times on his own panel.
     *
     * **AND ONLY THE PAGE THAT CURRENTLY HAS THE WALK MAY END IT. THIS IS NOT
     * TIDINESS -- IT IS A FAULT HIS OWN CHROME REPORTED WHILE THIS WAS BEING
     * BUILT:** "The page keeping the extension port is moved into back/forward
     * cache, so the message channel is closed."
     *
     * A page the walk has LEFT is not always destroyed. Chrome may put it in the
     * back/forward cache instead -- frozen, not gone -- with its `go` message
     * still half-said. If anything ever thaws it (the seller pressing Back is
     * enough), that message fails, the walk in that old page throws, and the old
     * page reports a FAILURE for a walk that a newer page is running perfectly.
     * The day's report would be recorded as broken while it was in fact being
     * fetched.
     *
     * **SO EVERY PAGE SAYS WHICH STEP IT PICKED THE WALK UP AT, and only the
     * page whose number still matches is heard.** */
    const held = await theWalkInFlight(chrome, { tabId });
    if (held && asked.from !== undefined && Number(held.pickedUpFrom || 0) !== Number(asked.from)) {
      return { ended: false, stale: true };
    }
    watching.stopExpecting();
    const ended = Boolean(await endTheWalk(chrome, { tabId, answer: asked.answer }));
    /* **THE NIGHT IS MOVED ON THE MOMENT A WALK ENDS**, rather than waiting up
     * to two minutes for the alarm. The alarm is the safety net, not the
     * mechanism. */
    if (ended && parts.carryOn) await parts.carryOn();
    return { ended };
  }
  if (asked.do === 'go') {
    watching.forget();
    /* **THE PLACE IS HANDED OVER BEFORE THE PAGE IS SENT ANYWHERE, and this
     * ordering is the whole of D200.** The line below destroys the page that
     * asked for it. Written after, there is no page left to write it, no page
     * asks where the walk was, and the walk stops for ever -- silently, at
     * night, with nobody watching. */
    if (asked.at !== undefined) await theWalkMovedOn(chrome, { tabId, at: asked.at });
    try {
      await goTo(chrome, { tabId, address: asked.address, patienceSeconds: asked.patience });
    } catch (wrong) {
      /* **A PAGE THAT NEVER DRAWS ENDS THE WALK HERE, because there is nobody
       * else left to end it.** The page that asked is already gone, so throwing
       * this at its caller throws it at nothing: the walk would simply never be
       * picked up again and would sit in storage until its time ran out, with no
       * word anywhere of what went wrong.
       *
       * **UNLESS A PAGE HAS ALREADY TAKEN THE WALK UP, AND THAT IS NOT A CORNER
       * -- IT IS AN ORDINARY SLOW NIGHT.** "The page finished drawing" means
       * Chrome finished fetching EVERYTHING on it, adverts and trackers
       * included. The page half runs long before that, at `document_idle`, so on
       * a heavy portal the walk can be several steps along while Chrome still
       * calls the tab busy. Ending the walk here on that timer would kill a walk
       * that is working perfectly -- and it would only ever happen on a slow
       * connection, at night, never once while somebody was watching. */
      const since = await chrome.storage.local.get(THE_WALK);
      const now = since[THE_WALK];
      if (now && now.tabId === tabId && now.pickedUpFrom === asked.at) throw wrong;
      await endTheWalk(chrome, {
        tabId,
        answer: {
          state: FAILED,
          reportId: (asked.reportId || null),
          dataDate: (asked.dataDate || null),
          say: wrong.message,
          pageWas: '',
        },
      });
      throw wrong;
    }
    return { went: true };
  }
  if (asked.do === 'arm-the-catcher') {
    /* **THE DOWNLOAD IS ARMED HERE TOO, and here is the EARLIEST place.** This
     * is the first message the page half sends before the walk starts. `go` and
     * `say` also arrive before the click and would do -- **an earlier version of
     * this comment called this the only such point, and that was not true**
     * (A25R) -- but they arrive again and again, and an arm that is re-set every
     * few seconds never runs out. Armed on the take-file message instead --
     * after the click has already gone -- the platform's own server is being
     * raced, and losing that race is Chrome's Save-as window going up on a
     * seller nobody is watching.
     *
     * **AND IT NOW ARRIVES TWICE PER TURN, NOT ONCE (A44).** `walk.js` asks for
     * it again immediately before the click that builds the file, because a
     * catcher armed at the start of a turn sits armed through the whole of the
     * portal drawing itself -- and any script on that page can hand over a file
     * of its own and be caught instead. **The download-cancel is re-set by that
     * second arming and is not moved by it**, which is the whole reason the
     * first arming stays exactly where it is. */
    watching.expectAFile();
    return { secret: await armTheCatcher(chrome, { tabId, secret: secret() }) };
  }
  if (asked.do === 'land-the-file') {
    /* **THIS IS THE HALF THE EXTENSION FETCHED INTO NOWHERE WITHOUT.**
     * `extension/drive.js` was finished, checked and imported by nothing but its
     * own test file, so no report a browser fetched has ever reached a real
     * Drive -- which is why a perfectly configured seller would see Amazon and
     * nothing else.
     *
     * **IT IS DONE HERE, NOT IN THE PAGE, AND THAT IS CHROME'S RULE RATHER THAN
     * A PREFERENCE.** Putting a file in the seller's Drive needs
     * `chrome.identity` for their token, and `chrome.identity` is not exposed
     * to a content script at all. The page fetches the bytes -- sometimes it is
     * the only half that can, which is why the fallback in `content.js` exists
     * -- and hands them here.
     *
     * **A LIST OF NUMBERS, because a message carries nothing else.** The same
     * shape `take-file` already answers in, in the other direction.
     *
     * **AND A REFUSAL IS ANSWERED, NEVER THROWN.** Thrown, it reaches the page
     * as "the message port closed" -- a sentence about the bridge, said instead
     * of the sentence about Drive that somebody could act on. */
    if (typeof landTheFile !== 'function') {
      return { wrong: 'This browser half has no way of putting a file in the Drive.' };
    }
    /* **THE TWO NAMES ARE ASKED SOMETHING HERE, AND UNTIL NOW NEITHER WAS.**
     * They arrive in a message and go straight on: `reportId` becomes the name
     * of a folder in the seller's Drive AND goes into a Drive search as part of
     * a quoted string, and `fileName` becomes the name a file is put away
     * under. **This is the boundary between the half that runs beside the
     * portal's own code and the half that holds the seller's Drive
     * permission**, and a boundary that asks nothing of what crosses it is not
     * a boundary. `drive.folderFor` now escapes what it quotes as well; that is
     * the other lock on the same door, and neither is the only one. */
    const wrongName = whyTheseAreNotNames(asked.reportId, asked.fileName);
    if (wrongName) return { wrong: wrongName };
    /* **AND HOW MANY BYTES.** They came across as one number per byte, so the
     * message was already four times the file. `walk.js` refuses a file this
     * big before it sends one; this refuses one that arrived anyway. */
    const howMany = (asked.bytes || []).length;
    if (howMany > TOO_BIG_TO_CARRY) {
      return {
        wrong: `${howMany} bytes were handed over for ${asked.fileName}, which is more than `
          + `the ${TOO_BIG_TO_CARRY} this will carry. Nothing has been put in the Drive.`,
      };
    }
    try {
      const body = new Uint8Array(asked.bytes || []);
      const put = await landTheFile({ reportId: asked.reportId, fileName: asked.fileName, body });
      /* **A PARTLY READ TABLE IS SAVED BUT ITS DAY IS NOT REMEMBERED AS LANDED (AJ13a)**, so the hole-finder looks at that day again. */
      if (asked.partial !== true) {
        await afterALanding(chrome, {
          reportId: asked.reportId, fileName: asked.fileName, bytes: body, alreadyThere: put && put.alreadyThere,
        });
      }
      /* **THE SIZE THAT REALLY LANDED, NOT THE SIZE THAT WAS SENT (F15, Job 8,
       * A65, 2026-09-23).** `landTheFile` unzips a zip holding one spreadsheet
       * before it uploads (`unzip.js` `theSpreadsheetInside`), so what Drive
       * ends up holding is bigger than what came down. Handed back here, or
       * the only number the walk can report is the zip's own -- which is what
       * the run log said for `me_payments` while Drive held the unzipped size. */
      return { put: (put && put.id) || true, size: Number(put && put.size) || 0 };
    } catch (wrong) {
      return { wrong: (wrong && wrong.message) || String(wrong) };
    }
  }
  if (asked.do === 'what-is-held') {
    /* **WHICH FILE NAMES THE SELLER'S DRIVE ALREADY HOLDS FOR A REPORT (N018)** -- asked by the walk that takes every closed settlement statement it does not already have. Names only, nothing about what is
     * inside them. **ASKED THE SAME QUESTION OF THE REPORT'S NAME THAT `land-the-file` ASKS**, because it becomes a folder name in a Drive search; and a Drive that refused is answered as words, never thrown. */
    if (typeof whatIsHeld !== 'function') {
      return { wrong: 'This browser half has no way of looking at what the Drive holds.' };
    }
    const wrongReport = whyTheseAreNotNames(asked.reportId, '');
    if (wrongReport && wrongReport.includes('is not the name of a report')) return { wrong: wrongReport };
    try {
      const names = await whatIsHeld({ reportId: asked.reportId });
      return { names: (names || []).map((one) => String(one)) };
    } catch (wrong) {
      return { wrong: (wrong && wrong.message) || String(wrong) };
    }
  }
  if (asked.do === 'add-to-the-list') {
    /* **THE OTHER WAY A REPORT REACHES A DRIVE, and it exists because some
     * numbers are not a download at all.** Meesho shows the day's views on a card
     * and sells no export of them, so the page reads the figure and hands over a
     * ROW rather than a file.
     *
     * **IT IS ASKED THE SAME QUESTIONS `land-the-file` IS ASKED, and for the same
     * reason.** This is the boundary between the half that runs beside the
     * portal's own code and the half that holds the seller's Drive permission; a
     * boundary that asks nothing of what crosses it is not a boundary. The row
     * itself is built from numbers this extension read, not from anything the
     * page said. */
    if (typeof addARow !== 'function') {
      return { wrong: 'This browser half has no way of adding a row to a list in the Drive.' };
    }
    const wrongName = whyTheseAreNotNames(asked.reportId, asked.fileName);
    if (wrongName) return { wrong: wrongName };
    try {
      const added = await addARow({
        reportId: asked.reportId,
        fileName: asked.fileName,
        header: String(asked.header || ''),
        row: String(asked.row || ''),
        forTheDay: String(asked.forTheDay || ''),
      });
      return { added: true, size: (added && added.size) || 0, days: (added && added.days) || [] };
    } catch (wrong) {
      return { wrong: (wrong && wrong.message) || String(wrong) };
    }
  }
  if (asked.do === 'tried-signing-in') {
    /* **THE ONE SIGN-IN ATTEMPT IS WRITTEN ON THE WALK, for its own tab only (A53)**, so
     * the page that loads after signing in does not try again. */
    const held = (await chrome.storage.local.get(THE_WALK))[THE_WALK];
    if (!held || held.tabId !== tabId) return { marked: false };
    await chrome.storage.local.set({ [THE_WALK]: { ...held, triedSigningIn: true } });
    return { marked: true };
  }
  if (asked.do === 'reloaded-once') {
    /* **THE ONE RELOAD (his word, 28 Oct 2026) IS WRITTEN ON THE WALK, for its own tab only**, so the page that loads again does not reload a second time. */
    const held = (await chrome.storage.local.get(THE_WALK))[THE_WALK];
    if (!held || held.tabId !== tabId) return { marked: false };
    await chrome.storage.local.set({ [THE_WALK]: { ...held, reloadedOnce: true } });
    return { marked: true };
  }
  if (asked.do === 'route-to') {
    /* **MOVE THE ASKING PAGE TO A ROUTE, ONLY ON ITS OWN SITE (A53).** The site is
     * Chrome's `sender.url`, never what the page says about itself. */
    let asking;
    let going;
    try {
      asking = new URL(pageAddress).origin;
      going = new URL(String(asked.address || '')).origin;
    } catch (notAnAddress) {
      return { wrong: 'That is not an address on this page, so the page was not moved.' };
    }
    if (asking !== going) {
      return { wrong: `A page on ${asking} may only be moved within its own site, not to ${going}.` };
    }
    if (typeof parts.routeInThePage !== 'function') {
      return { wrong: 'This background has no way to move a page inside itself.' };
    }
    try {
      return await parts.routeInThePage(chrome, { tabId, address: String(asked.address) });
    } catch (couldNotMove) {
      return { wrong: (couldNotMove && couldNotMove.message) || String(couldNotMove) };
    }
  }
  if (asked.do === 'keep-the-campaigns') return keepTheCampaigns(chrome, asked);
  if (asked.do === 'the-campaigns') return { campaigns: await theCampaignsKept(chrome, asked) };
  if (asked.do === 'fetch-this') {
    /* **THE LINK THE PORTAL WAS ABOUT TO OPEN, ASKED FOR FROM THIS HALF
     * (2026-09-11).** Meesho's stock file leaves through an `<a target="_blank">`
     * to a signed `storage.googleapis.com` link, which Chrome refuses to open
     * because no person asked for it. The catcher suppresses that click and
     * hands the address over -- so **nothing downloads, there is no Save-as
     * window to race and nothing to cancel**, and the bytes go straight to the
     * seller's Drive.
     *
     * **ASKED FOR HERE FIRST, AND BY THE PAGE ONLY IF THIS IS REFUSED.** This
     * half holds the host permissions the manifest names, so a cross-origin
     * report store answers it where it answered the page with nothing at all --
     * measured on his own panel on 2026-09-11, where the page's own fetch of a
     * Google storage link came back "Failed to fetch". The other direction is
     * real too (D198: the reference's background fetch fails CORS on some
     * Flipkart CDN endpoints), which is why a refusal here hands back an address
     * rather than a failure.
     *
     * **AND THE ADDRESS IS ASKED THE SAME QUESTION A THIRD TIME.** It reached
     * the page half through `driver.theCatcherSaid`, which already refused
     * anything but a report store -- but this is the half that holds the
     * seller's Drive, and it does not take another half's word for where it is
     * about to send the seller's own cookies. */
    const listed = aFileReallyComesFrom(asked.address);
    /* **OR A NEW LINK ON THE VERY SITE THE ASKING PAGE IS ON -- HIS RULING,
     * 2026-09-14** -- fetched, and kept only if it really is a spreadsheet. See
     * `driver.THE_PLATFORMS_OWN_SITES` for the reason and the limit. */
    const toBeProved = !listed && onThePlatformsOwnSite(asked.address, pageAddress);
    if (!listed && !toBeProved) {
      return { wrong: `"${asked.address}" is not an address a report comes from, so nothing `
        + 'was fetched.' };
    }
    try {
      let held;
      try {
        held = await fetch(asked.address, { credentials: 'include' });
      } catch (refused) {
        /* **A SIGNED AMAZON STORAGE LINK CARRIES ITS PERMISSION IN ITSELF, SO IT IS ASKED AGAIN WITHOUT COOKIES (his second live Amazon run, 27 Oct 2026):** a storage host that answers `*` to a cross-origin ask does
         * not answer one that carries cookies, and the traffic file's link failed from both halves. Only a link that is signed in its own address gets this second ask. */
        if (!/[?&]X-Amz-Signature=/i.test(String(asked.address))) throw refused;
        held = await fetch(asked.address, { credentials: 'omit' });
      }
      if (!held.ok) return { couldNotFetch: `the platform said ${held.status}` };
      const bytes = new Uint8Array(await held.arrayBuffer());
      if (toBeProved && !looksLikeASpreadsheet(bytes)) {
        return { wrong: `"${String(asked.address).split('?')[0]}" is not a known report address, `
          + 'and what it gave back was not a spreadsheet, so nothing was kept.' };
      }
      return { bytes: [...bytes] };
    } catch (wrong) {
      return { couldNotFetch: (wrong && wrong.message) || String(wrong) };
    }
  }
  if (asked.do === 'take-file') {
    const held = await takeTheFile(chrome, watching, {
      patienceSeconds: asked.patience, fetch: (...args) => fetch(...args),
    });
    /* **A LIST OF NUMBERS, because a message carries nothing else.** The page
     * half turns it back into bytes. */
    /* **A REFUSED FETCH COMES BACK AS AN OBJECT WITH AN ADDRESS** (his fifth live Amazon run, az_ads: "held is not iterable"); it is handed on for the page half's own try, never spread as bytes. */
    if (held && held.couldNotFetch) return held;
    return held ? { bytes: [...held] } : null;
  }
  say(asked.line);
  return { said: true };
}

/** The one page that may ask this extension whether it is installed. */
export const THE_ERPS_ORIGIN = 'https://erp.kartaan.com';

/**
 * What the ERP's own page is told when it asks whether this extension is installed
 * (E82's job 16, A79). Chrome lets a page message an extension only if the manifest's
 * `externally_connectable` names the page; the sender's address is checked here as well,
 * because the manifest is the outer gate and this is the one that cannot be misread.
 *
 * **EXACTLY TWO FIELDS, AND NOTHING ABOUT THE SELLER.** Anything else, or anyone else,
 * gets no answer at all -- not a refusal, which would itself tell a page something.
 */
export function answerAnExternalAsk(chrome, asked, sender) {
  if (!asked || asked.kartaan !== 'are-you-installed') return undefined;
  let there;
  try {
    there = new URL(String((sender && sender.url) || ''));
  } catch (notAnAddress) {
    return undefined;
  }
  /* The scheme and host are compared on their own: `.origin` of a `blob:` address names the page that
   * made it, so it would pass here, and a userinfo address is only safe because `.host` is the real one. */
  if (there.protocol !== 'https:' || there.host !== new URL(THE_ERPS_ORIGIN).host) return undefined;
  return { kartaan: 'installed', version: chrome.runtime.getManifest().version };
}

/**
 * Wire the worker up.
 *
 * **EVERY LISTENER IS ADDED AT THE TOP LEVEL, and the clock is checked on the
 * way past.** The documentation is explicit that handlers "should be at the top
 * level of the script and not be nested inside functions" -- one registered
 * inside a function does not exist until something calls that function, and
 * after a restart nothing has.
 *
 * It is a function only so that a check can call it against a stand-in Chrome.
 * The real worker calls it once, at the top of the file, with nothing in
 * between.
 */
export function wireUp(chrome, {
  onDue, onEvening = null, onOwn = null, onRecheck = null, answer = null, whenATabGoes = null, carryOn = null, answerPanel = null,
  answerOutside = null,
}) {
  /* **THE PANEL'S OWN WAY BACK, and a second listener rather than a wider first
   * one.** Chrome hands a message to every listener until one says it will
   * answer; the page half's returns nothing for a panel message and this returns
   * nothing for a page one, so neither can be reached through the other's
   * door. */
  if (answerPanel) {
    chrome.runtime.onMessage.addListener((asked, from, reply) => {
      const coming = answerPanel(asked, from);
      if (!coming) return false;
      coming.then(reply).catch((wrong) => reply({ wrong: String((wrong && wrong.message) || wrong) }));
      return true;
    });
  }
  /* **A WEB PAGE'S WAY IN, top level like the rest, and answered on the spot.** Only pages the
   * manifest's `externally_connectable` names ever reach this; `answerOutside` checks again. */
  if (answerOutside && chrome.runtime.onMessageExternal) {
    chrome.runtime.onMessageExternal.addListener((asked, from, reply) => {
      const said = answerOutside(asked, from);
      if (said !== undefined) reply(said);
      return false;
    });
  }
  /* **THE PAGE HALF'S ONE WAY BACK.** Registered at the top level like every
   * other listener, because a listener added inside a function does not exist
   * until something calls that function -- and after a restart nothing has. */
  if (answer) {
    chrome.runtime.onMessage.addListener((asked, from, reply) => {
      const coming = answer(asked, from);
      if (!coming) return false;
      coming.then(reply).catch((wrong) => reply({ wrong: String((wrong && wrong.message) || wrong) }));
      /* Answering later is what this true means. Left off, Chrome closes the
       * channel the moment this returns and the answer is thrown away. */
      return true;
    });
  }
  /* **A TAB THAT IS CLOSED MID-WALK ENDS THE WALK, and says so.** A walk lives
   * across several pages now, so the seller closing the tab is not a small thing
   * -- nothing will ever ask where that walk was again. Without this it is a
   * silent hang: the record sits in storage saying "running" until its time runs
   * out, and the day's report is simply missing with no line anywhere saying
   * why. **And the download-cancel stays armed**, so the next file the seller
   * downloaded by hand would vanish in front of them. */
  if (chrome.tabs && chrome.tabs.onRemoved) {
    chrome.tabs.onRemoved.addListener(async (tabId) => {
      const walk = await theWalkInFlight(chrome, { tabId });
      if (!walk) return;
      if (whenATabGoes) whenATabGoes();
      await endTheWalk(chrome, {
        tabId,
        answer: {
          state: FAILED,
          reportId: walk.reportId || null,
          dataDate: walk.dataDate || null,
          say: `${TAB_CLOSED_SAY} ${await whoClosedIt(chrome)}`,
          pageWas: '',
        },
      });
    });
  }
  chrome.runtime.onInstalled.addListener(() => bothClocks(chrome));
  chrome.runtime.onStartup.addListener(() => bothClocks(chrome));
  chrome.alarms.onAlarm.addListener(async (alarm) => {
    /* **THE CLOCK IS PUT BACK EVEN HERE.** An alarm firing proves it existed a
     * moment ago and proves nothing about the next one -- an update between now
     * and tomorrow clears it, and this is the last moment anything is listening.
     */
    await bothClocks(chrome);
    /* **AND ON EVERY WAKING, NOT ONLY THE DAILY ONE.** A walk nobody is going to
     * finish has to be written down by something, and this is the only thing
     * that happens when nothing else is happening. */
    await sweepUpAnAbandonedWalk(chrome);
    /* **AND THE NIGHT IS MOVED ON HERE TOO, not only when a walk says it is
     * done.** A night that could only advance on one message is a night that
     * stalls for ever the one time that message does not arrive -- and nobody is
     * awake to notice. This is the only thing that reliably happens when nothing
     * else is happening. */
    if (carryOn) await carryOn();
    /* **THE HOURLY RE-CHECK STARTS ITS OWN SYNC (A53)**, never the daily one. */
    /* **AJ8 (his N063): THE AUTOMATIC STARTS WAIT FOR THE COMPUTER TO BE LEFT ALONE FOR 3 MINUTES**, and the alarm that
     * asks again starts whatever waited. Run now never comes through here. The walk being carried on above is not
     * stopped by this: only the starting of a run waits. */
    if (alarm && alarm.name === IDLE_ALARM) {
      await carryOnWaiting(chrome, { daily: onDue, evening: onEvening, own: onOwn, recheck: onRecheck });
      return;
    }
    if (alarm && alarm.name === RECHECK_ALARM) {
      if (onRecheck) await startWhenFree(chrome, 'recheck', onRecheck);
      return;
    }
    if (alarm && alarm.name === EVENING) {
      if (onEvening) await startWhenFree(chrome, 'evening', onEvening);
    }
    if (alarm && alarm.name.startsWith(OWN)) {
      const at = alarm.name.slice(OWN.length);
      if (onOwn && A_TIME_OF_DAY.test(at)) await startWhenFree(chrome, `own-${at}`, () => onOwn(at));
    }
    if (alarm && alarm.name !== DAILY) return;
    await startWhenFree(chrome, 'daily', onDue);
  });

  /* **AND ON THE WAY PAST, EVERY SINGLE TIME THIS WORKER WAKES.** This is the
   * one that catches an alarm cleared while Chrome was running, which is the
   * case neither event above covers and the one that leaves it idle for ever. */
  return bothClocks(chrome);
}

/** **AJ9 PIECE 1: WHY THE TAB WENT, IN PLAIN WORDS.** Chrome does not say who closed a tab, so the log says what is known:
 *  whether the computer was being used at that moment (most likely closed by hand) or left alone (Chrome or the page
 *  closed it). What happens next is said by `thatOneIsDone`, which knows whether a recheck follows. */
export async function whoClosedIt(chrome) {
  const used = await computerInUse(chrome);
  return used
    ? 'The computer was being used at that moment, so it was most likely closed by hand.'
    : 'The computer was being left alone at that moment, so Chrome or the page closed it.';
}

/** Both alarms, asked for together. **Written once**: two places asking for one
 *  of them and not the other is how the missing one goes unnoticed. */
async function bothClocks(chrome) {
  const daily = await makeSureTheClockIsSet(chrome);
  const evening = await makeSureTheEveningIsSet(chrome);
  const own = await makeSureTheOwnTimesAreSet(chrome);
  const awake = await makeSureTheWorkerIsWoken(chrome);
  await askAgainIfWaiting(chrome);
  return daily || evening || own || awake;
}
