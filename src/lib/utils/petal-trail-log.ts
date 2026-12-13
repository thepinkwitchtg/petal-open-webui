// 🛰️ the trail's flight recorder (slice A50 · part 2) · every move of the trail, in memory only: where her voice was
// (the audio's clock), the part sounding and its sentence's start and length (as its event told them), the row the
// trail moved to, the reply, and why it moved (sounding · clock · heal · skip · seek · visibility · remount). a ring
// of the last 300 moves.
//
//  · an "odd move" is found by itself: the lead stepping back (inside its sentence, or to an earlier one), or jumping
//    more than one sentence ahead with no seek and no skip on the way (nor the page coming back into view: the trail
//    held while she couldn't see it, and meets her where she is). the ring around it is kept (its episode: the
//    moves before it and the few after), for the hidden panel (Ctrl+Alt+V) and the next 🚩 (it rides in her
//    playback's timeline), or a one-tap "send the trail" from the panel
//  · each odd move carries a first guess at its cause, from what the recorder saw around it (the audio's clock going
//    back, her reply drawn again under the lead, a sentence event that came late or out of order, a sentence shorter
//    than a look at her clock, a second copy of the reply)
//  · numbers and ids only, never her words. nothing leaves the page unless she flags or sends it
//  · 🛰️ A55 · a third odd move, the drift: when a sentence's true length comes (its take is over) the lead's place is
//    held against her voice on that length; more than DRIFT_S apart, it drifted (it ran ahead and waited for her, or
//    lagged and hopped to her) · the recorder saw no back nor jump in those, so a drift went unrecorded before
export type TrailWhy = 'sounding' | 'clock' | 'heal' | 'skip' | 'seek' | 'visibility' | 'remount' | 'redrawn'; // 🛰️ A59b · redrawn: her words drawn again under the sentence (found again)
export type TrailWhat = 'lay' | 'place' | 'catch' | 'slip' | 'rest' | 'clear' | 'time';
export type TrailOddKind = 'back' | 'jump' | 'drift';
export type TrailMove = {
	n: number; // its number since the page opened
	t: number; // ms on the page's clock (performance.now)
	seq: number; // her ask
	kind: string; // stream · clips · line
	mid: string | null; // the reply
	cur: number | null; // the audio's currentTime (s)
	part: number | null; // the part sounding (the thread's idx)
	start: number | null; // its sentence's start on the player's clock (s), as its event told it
	duration: number | null; // and its length (s) · an estimate until its take is over
	estimated: boolean;
	order: number | null; // when its event arrived (the stream's own order)
	row: number | null; // the row the trail moved to (its idx) · null: the lead rests
	lead: number | null; // ms into its road where the lead is drawn after the move (null: not drawn)
	road: number | null; // the road's length (ms)
	p: number | null; // where the lead is on its road after the move (0 → 1)
	from: number | null; // where it was on the same road just before the move (0 → 1 · null: not drawn there)
	take: number;
	screen: string | null; // the copy of her reply it's drawn in (its screen id)
	why: TrailWhy;
	what: TrailWhat; // lay: a road under a sentence · place: the lead set on her clock · catch: a pin that moved it ·
	// slip: the lead found behind where it was last seen on its road, with no move of ours (the page's engine moved it) ·
	// 🛰️ A55 · time: the road timed again with its sentence's true length (the lead keeps its share of the road)
	odd?: TrailOddKind;
	cause?: string;
	voice?: string | null; // 🎙️ A51 · the voice its sentence is spoken in (a voice tag's, or her home voice)
};
export type TrailOdd = { n: number; move: TrailMove; before: TrailMove[]; after: TrailMove[] };
export type TrailSnapshot = {
	v: 1;
	kind: 'petal-trail';
	at: number; // wall ms
	since: number; // page ms when the first move was kept
	keys: readonly string[]; // each move is a row of these, in this order
	moves: unknown[][]; // the ring, and the moves around each odd one (once each, by n)
	odd: { n: number; odd: TrailOddKind | undefined; cause: string | undefined; from: number; to: number }[];
	counts: { moves: number; odd: number; back: number; jump: number; drift: number; refused: number };
};
const KEYS = ['n', 't', 'seq', 'kind', 'mid', 'cur', 'part', 'start', 'duration', 'estimated', 'order', 'row', 'lead',
	'road', 'p', 'from', 'take', 'screen', 'why', 'what', 'odd', 'cause', 'voice'] as const; // 🎙️ A51 · voice last

export const TRAIL_RING = 300;
const BEFORE = 40; // moves kept before an odd move
const AFTER = 20; // and after it
const EPISODES = 12; // odd moves kept at most (the newest)
const BACK_MS = 15; // a lead this much behind where it was drawn, in the same sentence: a step back
export const DRIFT_S = 0.25; // 🛰️ A55 · a lead this far from her voice on its sentence's true length: it drifted

const ring: TrailMove[] = [];
const episodes: TrailOdd[] = [];
const open: TrailOdd[] = []; // episodes still filling their "after"
let n = 0;
let since = 0;
let counts = { moves: 0, odd: 0, back: 0, jump: 0, drift: 0, refused: 0 };
const watchers = new Set<() => void>();
// the last drawn place, per ask (the lead's position the next move is held against)
let drawn: TrailMove | null = null;
let gap: TrailWhy[] = []; // the whys seen since it (a seek or a skip on the way lets a jump be)
// the rows laid since the last drawn place (a sentence shorter than a look was laid and gone before a place)
let laid: TrailMove[] = [];

const nowMs = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());
const r3 = (x: number | null | undefined) => (typeof x === 'number' && Number.isFinite(x) ? Math.round(x * 1000) / 1000 : null);
const r0 = (x: number | null | undefined) => (typeof x === 'number' && Number.isFinite(x) ? Math.round(x) : null);
const r4 = (x: number | null | undefined) => (typeof x === 'number' && Number.isFinite(x) ? Math.round(x * 10000) / 10000 : null);

/** a first guess at why a move was odd, from what the recorder saw around it (the episode holds the rest) */
function guess(m: TrailMove, prev: TrailMove, odd: 'back' | 'jump'): string {
	const recent = ring.slice(-8);
	if (odd === 'back' && m.what === 'slip')
		return "the lead went back by itself between two looks (the page's animation engine counted its place anew: a change of speed or length)";
	if (odd === 'back') {
		if (m.cur !== null && prev.cur !== null && m.cur + 0.05 < prev.cur && !gap.includes('seek'))
			return 'the audio clock went back with no seek (a rebuffer resetting currentTime)';
		if (m.row === prev.row) {
			if (recent.some((x) => x.what === 'lay' && x.row === m.row && x.why === 'redrawn'))
				return 'her words drawn again under the sentence (found again where they are, the lead put back at her clock)';
			if (recent.some((x) => x.what === 'lay' && x.row === m.row && x.why === 'remount'))
				return 'her reply drawn again under the lead (the road laid again, the lead put back at her clock)';
			if (recent.some((x) => x.what === 'lay' && x.row === m.row && x.n > prev.n))
				return 'the road laid again under the same sentence (the lead put back at her clock, behind where it was)';
			if (m.screen !== prev.screen) return 'a second copy of her reply (the lead moved to another screen)';
			if (m.take !== prev.take) return 'a take made again (the sentence begins anew on her clock)';
			return 'the lead was drawn ahead of her voice, then set back to it';
		}
		if (m.order !== null && prev.order !== null && m.order > prev.order)
			return 'a sentence event out of order (an earlier sentence told after a later one)';
		if (m.screen !== prev.screen) return 'a second copy of her reply (found again in another screen)';
		return "the follower's place for the sentence (found earlier in her reply than the one before)";
	}
	const between = laid.filter((x) => x.row !== null && x.row > (prev.row ?? -1) && x.row < (m.row ?? 0));
	if (between.length) return 'a sentence shorter than a look at her clock (laid, never drawn: the last-300-ms window)';
	if (m.estimated || recent.some((x) => x.estimated)) return 'a sentence event arriving late (its words told after her voice began them)';
	if (m.order !== null && prev.order !== null && m.order < prev.order) return 'a sentence event out of order';
	if (m.screen !== prev.screen) return 'a second copy of her reply (found again in another screen)';
	return 'sentences between them never sounded on the trail (their events missing or stale)';
}

/** 🛰️ A55 · why the lead stood away from her voice when its sentence's true length came: the guess it ran on */
function guessDrift(m: TrailMove, off: number): string {
	const s = (ms: number) => (ms / 1000).toFixed(2);
	const said = off > 0 ? `ahead of her voice by ${off.toFixed(2)} s (it waited for her)` : `behind her voice by ${(-off).toFixed(2)} s (it hopped to her)`;
	const was = [...ring]
		.reverse()
		.find((x) => x.seq === m.seq && x.mid === m.mid && x.row === m.row && x.take === m.take && x.estimated && x.road);
	const voice = m.voice ? ` in ${m.voice}` : '';
	if (was?.road && m.road && Math.abs(was.road - m.road) / m.road > 0.12)
		return `its length was guessed while she heard it${voice} (${s(was.road)} s guessed, ${s(m.road)} s true): the lead ran ${said}`;
	return `the lead stood ${said} when its true length came${voice}`;
}

function keep(m: TrailMove) {
	ring.push(m);
	if (ring.length > TRAIL_RING) ring.splice(0, ring.length - TRAIL_RING);
	for (let i = open.length - 1; i >= 0; i--) {
		const ep = open[i];
		if (ep.n === m.n) continue;
		ep.after.push(m);
		if (ep.after.length >= AFTER) open.splice(i, 1);
	}
}

/** a move of the trail: kept, held against the last drawn place, and marked odd when it steps back or jumps */
export function trailMove(o: Omit<TrailMove, 'n' | 't' | 'odd' | 'cause'>): TrailMove {
	const m: TrailMove = {
		...o,
		cur: r3(o.cur),
		start: r3(o.start),
		duration: r3(o.duration),
		lead: r0(o.lead),
		road: r0(o.road),
		p: r4(o.p),
		from: r4(o.from),
		n: ++n,
		t: Math.round(nowMs())
	};
	if (!since) since = m.t;
	counts.moves += 1;
	if (drawn && drawn.seq !== m.seq) {
		drawn = null;
		gap = [];
		laid = [];
	}
	if (m.what === 'clear') {
		keep(m);
		drawn = null;
		gap = [];
		laid = [];
		tellAll();
		return m;
	}
	gap.push(m.why);
	if (m.what === 'lay') laid.push(m);
	// 🛰️ A55 · the road timed with its true length: the lead's place on it, held against her voice
	if (m.what === 'time' && m.row !== null && m.lead !== null && m.cur !== null && m.start !== null && !gap.includes('seek')) {
		const off = m.lead / 1000 - (m.cur - m.start);
		if (Math.abs(off) > DRIFT_S) mark(m, 'drift', guessDrift(m, off));
	}
	const placed = (m.what === 'place' || m.what === 'catch' || m.what === 'slip') && m.row !== null && m.p !== null;
	if (placed && drawn && drawn.mid === m.mid && drawn.row !== null && m.row !== null) {
		const seek = gap.includes('seek');
		let odd: 'back' | 'jump' | undefined;
		if (!seek) {
			// the same road: held against where the lead was just before (a fraction of its road: a take re-timed keeps
			// its place), or where it was last drawn
			const road = m.road || drawn.road || 0;
			const was = m.from ?? drawn.p;
			const slack = road > 0 ? Math.max(0.004, BACK_MS / road) : 1;
			if (m.row === drawn.row && m.take === drawn.take) {
				if (was !== null && m.p !== null && m.p < was - slack) odd = 'back';
			} else if (m.row < drawn.row) odd = 'back';
			// a jump: more than one sentence ahead, with no seek, no skip on the way, and not the page coming back into
			// view (the trail held while she couldn't see it, and meets her where she is now)
			else if (m.row > drawn.row + 1 && !gap.includes('skip') && !gap.includes('visibility')) odd = 'jump';
		}
		if (odd) mark(m, odd, guess(m, drawn, odd), drawn.row);
	}
	keep(m);
	if (placed) {
		drawn = m;
		gap = [];
		laid = [];
	}
	tellAll();
	return m;
}

/** an odd move: counted, and its episode kept (the moves before it now, the few after it as they come) */
function mark(m: TrailMove, odd: TrailOddKind, cause: string, fromRow: number | null = m.row) {
	m.odd = odd;
	m.cause = cause;
	counts.odd += 1;
	counts[odd] += 1;
	const ep: TrailOdd = { n: m.n, move: m, before: ring.slice(-BEFORE), after: [] };
	episodes.push(ep);
	if (episodes.length > EPISODES) episodes.splice(0, episodes.length - EPISODES);
	open.push(ep);
	if (typeof console !== 'undefined') console.info(`🛰️ the trail: an odd move (${odd}) · s${fromRow} → s${m.row} · ${cause}`);
}

/** a second follower asked to draw her voice and was refused (the door keeps one): counted */
export function trailRefused() {
	counts.refused += 1;
}

function tellAll() {
	for (const fn of watchers)
		try {
			fn();
		} catch {}
}

/** the panel redraws when the trail moves (never on a timer) */
export function onTrailMove(fn: () => void): () => void {
	watchers.add(fn);
	return () => watchers.delete(fn);
}

export const trailMoves = (): TrailMove[] => ring.slice();
export const trailOdd = (): TrailOdd[] => episodes.slice();
export const trailCounts = () => ({ ...counts, kept: ring.length });

/** what rides with a 🚩 (or "send the trail"): the ring and the moves around each odd one, numbers and ids only, as
 *  rows of `keys` · within `maxBytes` (the oldest odd moves go first: her playback's timeline door takes 256 KB) */
export function trailSnapshot(maxBytes = 160_000): TrailSnapshot {
	let eps = episodes.slice();
	const build = (): TrailSnapshot => {
		const all = new Map<number, TrailMove>();
		for (const m of ring) all.set(m.n, m);
		for (const e of eps) for (const m of [...e.before, e.move, ...e.after]) all.set(m.n, m);
		const moves = [...all.values()]
			.sort((a, b) => a.n - b.n)
			.map((m) => KEYS.map((k) => (m as unknown as Record<string, unknown>)[k] ?? null));
		const odd = eps.map((e) => ({
			n: e.n,
			odd: e.move.odd,
			cause: e.move.cause,
			from: e.before[0]?.n ?? e.n,
			to: e.after[e.after.length - 1]?.n ?? e.n
		}));
		return { v: 1, kind: 'petal-trail', at: Date.now(), since, keys: KEYS, moves, odd, counts: { ...counts } };
	};
	let snap = build();
	while (eps.length && JSON.stringify(snap).length > maxBytes) {
		eps = eps.slice(1);
		snap = build();
	}
	return snap;
}

/** the tests start clean */
export function trailLogReset() {
	ring.length = 0;
	episodes.length = 0;
	open.length = 0;
	n = 0;
	since = 0;
	counts = { moves: 0, odd: 0, back: 0, jump: 0, drift: 0, refused: 0 };
	drawn = null;
	gap = [];
	laid = [];
}
