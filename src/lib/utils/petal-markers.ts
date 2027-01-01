import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🌙 trip markers · shared state for the status chip and the ✧ marks on replies
// the server is the truth (it replays markers.jsonl and writes auto-transitions when it
// notices a boundary); between reads the page only re-derives the phase from the
// timestamps it was given. no polling: a read happens on mount, when the page comes
// back into view, after every action, and when a boundary passes while she's looking.
// ✧ A-FLUID (lily, dec 31: "the orbits/climax reporting slowly … this needs to be restored for fluidity") · a mark she
// taps is drawn first and saved after: the reply's ✧, the menu's choices, the diary's quick marks and the chip's
// outcome change in the tap's own frame, the write leaves behind it, and a write that fails takes the change back with
// one quiet line (marksFailed) · a status the chip ends or a window it closes leaves the chip at once too · what the
// marks path cost before (her phone, the replica, the CPU at 4×): the ✧ tap 323 ms to its mark (its write, then the
// menu), a climax two writes in a row, the chip's line a write and then one or two fresh reads of /now
import { writable, type Writable } from 'svelte/store';
import { toast } from 'svelte-sonner';
import {
	getChatById,
	getChatPinnedStatusById,
	toggleChatPinnedStatusById,
	updateChatFolderIdById
} from '$lib/apis/chats';
import { refreshSidebar } from '$lib/stores/chatList';
import { isSavedChatId } from '$lib/utils/chatId';
import {
	getMarkers,
	getMarkersNow,
	postMarker,
	postStrain,
	postTrip,
	undoStrain,
	type MarkersNow,
	type MarkerStrain,
	type MarkerTimeline,
	type MarkerVia,
	type MarkerVow,
	type After,
	type Outcome,
	type Quality,
	type StrainAsk
} from '$lib/apis/petal-markers';
import { MARKS } from '$lib/utils/petal-marks'; // 🎀 A-DIARY · her marks, one home

export const markersNow = writable<MarkersNow | null>(null);
export const markersError = writable<string | null>(null);

let inflight: Promise<void> | null = null;
let wrote = 0; // ✧ A-FLUID · the chip's writes begun: a read that left before one never draws its picture
/** `fresh`: a read already on its way may have left before what was just written, so another follows it (and the
 *  one that left before never draws: what the chip let go of at once stays gone until the read after it) */
export const refreshMarkers = (fresh = false): Promise<void> => {
	if (inflight) return fresh ? inflight.then(() => refreshMarkers()) : inflight;
	const at = wrote;
	inflight = (async () => {
		try {
			const n = await getMarkersNow(petalToken());
			if (at === wrote) markersNow.set(n);
			markersError.set(null);
		} catch (e) {
			markersError.set(`${e}`);
		} finally {
			inflight = null;
		}
	})();
	return inflight;
};

export const markerVia = (): MarkerVia =>
	typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches ? 'phone' : 'owui';

// ✧ A-FLUID · what the chip lets go of leaves its view at once: a window closed, a status or mark voided (the rig's
// read follows) · a status she ends stays until that read, which brings the window its end opens (gone first, the chip
// would say nothing in between) · a write that fails puts it back
const letGoNow = (body: Record<string, unknown>): (() => void) | null => {
	const ref = typeof body.ref === 'string' ? body.ref : null;
	if (!ref || !['integration.end', 'void'].includes(String(body.kind))) return null;
	let was: MarkersNow | null = null;
	markersNow.update((n) => {
		if (!n) return n;
		was = n;
		const keepT = (x: MarkerTimeline | null) => (x && x.id === ref && body.kind === 'void' ? null : x);
		const keepW = <W extends { id: string }>(w: W | null | undefined) => (w && w.id === ref ? null : (w ?? null));
		return {
			...n,
			status: keepT(n.status),
			also: n.also.filter((x) => keepT(x)),
			integration: keepW(n.integration),
			...(n.integrations ? { integrations: n.integrations.filter((w) => keepW(w)) } : {})
		};
	});
	return () => was && markersNow.update((n) => (n === null ? n : was));
};

export const writeMarker = async (body: Record<string, unknown>) => {
	wrote += 1;
	const back = letGoNow(body);
	let r;
	try {
		r = await post(body); // in her order, with the ✧ marks
	} catch (e) {
		back?.();
		throw e;
	}
	await refreshMarkers(true); // A-DIARY · the chip never shows the picture from before it: the read after it says the rest
	return r;
};

/** a new status, past or present (one lock: the start, then her real end) · dry_run writes nothing */
export const writeTrip = async (body: Record<string, unknown>) => {
	const r = await postTrip(petalToken(), { via: markerVia(), ...body });
	if (r.written) await refreshMarkers(true);
	return r;
};

/** 🍄 A-DIARY · a strain kept in her table (added, or one she opened changed) · her table is read again before this
 *  answers, so it can be picked at once */
export const keepStrain = async (ask: StrainAsk) => {
	const r = await postStrain(petalToken(), ask);
	await refreshMarkers(true);
	return r;
};

/** …and taken back: her table exactly as it was before that write, while nothing else moved in it */
export const takeBackStrain = async (backup: string, sha: string) => {
	await undoStrain(petalToken(), backup, sha);
	await refreshMarkers(true);
};

/** a strain's numbers, said short: "potency × 1.4 · lasts × 1.2" · none yet: it's only a name and a note */
export const strainText = (s: Pick<MarkerStrain, 'potency' | 'duration_x'>) =>
	[s.potency !== null ? `potency × ${s.potency}` : '', s.duration_x !== null ? `lasts × ${s.duration_x}` : '']
		.filter(Boolean)
		.join(' · ') || 'not tuned yet';

// ── time ─────────────────────────────────────────────────────
export const nowS = () => Math.floor(Date.now() / 1000);

export type Phase = 'upcoming' | 'peak' | 'active' | 'integration' | 'over';

export const phaseAt = (tl: MarkerTimeline, t: number): Phase => {
	if (t < tl.taken_at) return 'upcoming';
	if (tl.end === null || t < tl.end) {
		if (tl.peak && tl.peak[0] <= t && t < tl.peak[1]) return 'peak';
		return 'active';
	}
	const ig = tl.integration;
	if (ig && !ig.empty && ig.opens_at <= t && t < ig.closes_at) return 'integration';
	return 'over';
};

/** the next moment the chip's picture changes on its own (a phase edge), or null */
export const nextEdge = (n: MarkersNow | null, t: number): number | null => {
	if (!n) return null;
	const edges: number[] = [];
	const s = n.status;
	if (s) {
		edges.push(s.taken_at);
		if (s.peak) edges.push(s.peak[0], s.peak[1]);
		if (s.end !== null) edges.push(s.end);
		if (s.integration) edges.push(s.integration.opens_at, s.integration.closes_at);
	}
	if (n.integration) edges.push(n.integration.closes_at);
	const future = edges.filter((e) => e > t);
	return future.length ? Math.min(...future) : null;
};

/** 42m · 5h 12m · 2d 4h */
export const span = (seconds: number) => {
	const m = Math.max(0, Math.round(seconds / 60));
	if (m < 60) return `${m}m`;
	const h = Math.floor(m / 60);
	if (h < 24) return `${h}h${m % 60 ? ` ${String(m % 60).padStart(2, '0')}m` : ''}`;
	const d = Math.floor(h / 24);
	return `${d}d${h % 24 ? ` ${h % 24}h` : ''}`;
};

const WEEK = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
const pad = (n: number) => String(n).padStart(2, '0');

/** 21:40 today · sat 17:40 within a week · nov 8 17:40 beyond */
export const clock = (s: number, t: number = nowS()) => {
	const d = new Date(s * 1000);
	const hm = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
	const today = new Date(t * 1000);
	if (d.toDateString() === today.toDateString()) return hm;
	if (Math.abs(s - t) < 6 * 86400) return `${WEEK[d.getDay()]} ${hm}`;
	return `${d.toLocaleString('en', { month: 'short' }).toLowerCase()} ${d.getDate()} ${hm}`;
};

export const doseText = (dose: string | null, unit: string | null) => {
	if (dose === null || dose === undefined || dose === '') return '';
	return /[a-zµ]/i.test(dose) || !unit ? dose : `${dose} ${unit}`;
};

// ── ✧ marks on replies, per chat (slices A11 · A11.1) ────────
// ✧ an orbit is the primary gesture: one tap, its outcome open until she says held or leaked.
// 🦋 a climax is reached from the ✧ menu, deliberate. its quality (🔮 owned · 💗 received ·
// 🕳 hollow) and after-feel (fed · neutral · hollow) stay on the event, set later by Petal's
// digestion layer: no picker sets them (A13).
// both may live away from any chat (the diary); a temp chat keeps them without any link
// (contract 0), so there the page only remembers what it tapped itself.
export type ReplyMarks = {
	orbit?: { id: string; at: number; outcome: Outcome };
	climax?: { id: string; at: number; quality: Quality; after: After };
};
type Marks = Record<string, ReplyMarks>;

const markStores = new Map<string, Writable<Marks>>();
const markAsked = new Map<string, number>(); // chatId → when we last asked (one ask per chat, not per message)

export const marksFor = (chatId: string) => {
	let st = markStores.get(chatId);
	if (!st) {
		st = writable<Marks>({});
		markStores.set(chatId, st);
	}
	if (!isSavedChatId(chatId)) return st;
	const asked = markAsked.get(chatId);
	if (asked === undefined || (asked < 0 && Date.now() + asked > 60_000)) {
		markAsked.set(chatId, Date.now());
		const into = st;
		Promise.all([
			getMarkers(petalToken(), { kind: 'orbit', chat_id: chatId }),
			getMarkers(petalToken(), { kind: 'climax', chat_id: chatId })
		])
			.then(([orbits, climaxes]) => {
				const m: Marks = {};
				for (const o of orbits)
					if (o.message_id)
						m[o.message_id] = {
							...m[o.message_id],
							orbit: { id: o.id, at: o.at, outcome: o.outcome ?? null }
						};
				for (const c of climaxes)
					if (c.message_id)
						m[c.message_id] = {
							...m[c.message_id],
							climax: { id: c.id, at: c.at, quality: c.quality ?? null, after: c.after ?? null }
						};
				into.update((cur) => {
					// a tap that landed while we were asking wins over the older read
					const out: Marks = { ...m };
					for (const [k, v] of Object.entries(cur)) out[k] = { ...out[k], ...v };
					return out;
				});
			})
			.catch(() => markAsked.set(chatId, -Date.now())); // offline → ask again after a minute
	}
	return st;
};

const patchMarks = (
	chatId: string,
	messageId: string,
	patch: Partial<ReplyMarks> | null,
	drop?: keyof ReplyMarks
) =>
	marksFor(chatId).update((m) => {
		const cur: ReplyMarks = { ...(m[messageId] ?? {}) };
		if (drop) delete cur[drop];
		Object.assign(cur, patch ?? {});
		const out = { ...m, [messageId]: cur };
		if (!cur.orbit && !cur.climax) delete out[messageId];
		return out;
	});

/** every open chat's view of one mark, patched in place (the diary and the chip act by id) */
const patchById = (id: string, fn: (v: ReplyMarks) => ReplyMarks) => {
	for (const st of markStores.values())
		st.update((m) => {
			let hit = false;
			const out: Marks = {};
			for (const [k, v] of Object.entries(m)) {
				if (v.orbit?.id === id || v.climax?.id === id) {
					hit = true;
					out[k] = fn(v);
				} else out[k] = v;
			}
			return hit ? out : m;
		});
};

// ✧ A-FLUID · her writes leave one after another, in the order she tapped (the page already shows them all): a quick
// held-then-leaked reaches the rig as held, then leaked · a write that fails never holds up the next
let writes: Promise<unknown> = Promise.resolve();
const post = (body: Record<string, unknown>) => {
	const p = writes.then(() => postMarker(petalToken(), { via: markerVia(), ...body }));
	writes = p.catch(() => {});
	return p;
};

// ✧ A-FLUID · a mark drawn before the rig has named it wears a pending id until it does; anything that acts on it by id
// (her next tap) waits for the real one · a write that fails says so in one quiet line, and the mark goes back
const pending = new Map<string, Promise<string>>();
const named = new Map<string, string>(); // a pending id → the rig's, once it named it (a later tap may still hold the first)
let pendingN = 0;
const pendingId = (kind: string) => `pending-${kind}-${Date.now().toString(36)}-${++pendingN}`;
const realId = async (id: string) => named.get(id) ?? (pending.has(id) ? await pending.get(id)! : id);
export const marksFailed = writable<{ at: number; line: string } | null>(null);
const quietly = (what: string, e: unknown): Error => {
	const line = `${what} · not kept: ${String(e).slice(0, 120)}`;
	marksFailed.set({ at: Date.now(), line });
	toast.message(line, { duration: 4000 });
	return Object.assign(new Error(String(e)), { told: true }); // said once: a caller says nothing more
};
/** a failure the marks already said in their one quiet line */
export const toldAlready = (e: unknown) => !!(e && typeof e === 'object' && (e as { told?: boolean }).told);
/** a new mark's write, behind its drawing: the pending id becomes the rig's, or the drawing goes back */
const keepBehind = (tmp: string, write: () => Promise<{ id: string }>, undo: () => void, what: string) => {
	const p = write().then(
		(r) => {
			named.set(tmp, r.id);
			swapId(tmp, r.id);
			pending.delete(tmp);
			return r.id;
		},
		(e) => {
			pending.delete(tmp);
			undo();
			throw quietly(what, e);
		}
	);
	pending.set(tmp, p);
	p.catch(() => {});
	return p;
};
/** every open chat's view of a mark drawn under a pending id, given its real one */
const swapId = (tmp: string, id: string) => {
	for (const st of markStores.values())
		st.update((m) => {
			let hit = false;
			const out: Marks = {};
			for (const [k, v] of Object.entries(m)) {
				const o = v.orbit?.id === tmp ? { ...v.orbit, id } : v.orbit;
				const c = v.climax?.id === tmp ? { ...v.climax, id } : v.climax;
				if (o !== v.orbit || c !== v.climax) hit = true;
				out[k] = { ...(o ? { orbit: o } : {}), ...(c ? { climax: c } : {}) };
			}
			return hit ? out : m;
		});
};
/** the chip's view of an orbit's window, changed in place */
const patchNowWindow = (id: string, outcome: Outcome) =>
	markersNow.update((n) => {
		if (!n) return n;
		const fix = <W extends { id: string; outcome?: Outcome }>(w: W | null | undefined) =>
			w && w.id === id ? { ...w, outcome } : (w ?? null);
		return { ...n, integration: fix(n.integration), ...(n.integrations ? { integrations: n.integrations.map((w) => fix(w)!) } : {}) };
	});

const anchor = (chatId: string, messageId: string) =>
	isSavedChatId(chatId) ? { chat_id: chatId, message_id: messageId, temp: false } : { temp: true };

// ── 🔥 the vow's brake (8b · A13) ──────────────────────────
/** the start of today, on her clock (the rig keeps the same one) */
export const todayStart = (t: number = nowS()) => {
	const d = new Date(t * 1000);
	d.setHours(0, 0, 0, 0);
	return Math.floor(d.getTime() / 1000);
};

/** the moment a new mark on a reply lands at: a reply from a past day is annotated at its own
 * moment (so it sits on its day, and no integration window opens now); today's is the tap itself */
export const markMoment = (msgAt: number | null | undefined): number | undefined =>
	msgAt && msgAt < todayStart() ? Math.floor(msgAt) : undefined;

/** while a vow is alive, today's moments hold back both 🦋 a climax and ✧ an orbit (an orbit is
 * a climax held); a past day stays open. mirrors the server's own check (core._brake). */
export const vowBrakes = (vow: MarkerVow | null | undefined, moment: number = nowS()) =>
	!!vow && !vow.ended_by && nowS() < vow.until && moment >= todayStart();

/** 🔥 a vow, committed (8b): its name, until when, her words · it begins now, never backdated */
export const commitVow = async (vow: string, until: number, words: string) => {
	const r = await post({ kind: 'vow.start', vow: vow.trim(), until, words: words.trim() });
	await refreshMarkers();
	return r;
};

/** 🔥 a release: a conscious act, her reason kept beside it */
export const releaseVow = async (id: string, reason: string) => {
	await post({ kind: 'vow.release', ref: id, reason: reason.trim() });
	await refreshMarkers();
};

/** ✧ one tap on a reply: an orbit with its outcome open (it opens its own integration window) ·
 * `at` = markMoment(the reply's time): only a past day's reply carries its own moment */
export const castOrbit = async (chatId: string, messageId: string, at?: number) => {
	const tmp = pendingId('orbit');
	patchMarks(chatId, messageId, { orbit: { id: tmp, at: at ?? nowS(), outcome: null } }); // ✧ A-FLUID · drawn first
	const id = await keepBehind(
		tmp,
		() => post({ kind: 'orbit', outcome: null, ...(at ? { at } : {}), ...anchor(chatId, messageId) }),
		() => patchMarks(chatId, messageId, null, 'orbit'),
		'✧ orbit'
	);
	refreshMarkers();
	return id;
};

/** ✧ an orbit away from any chat (the diary's quick button) */
export const castFreeOrbit = async () => {
	const { id } = await post({ kind: 'orbit', outcome: null, temp: false });
	refreshMarkers();
	return id;
};

/** 🦋 a climax away from any chat (the diary's quick button · contract 1 bends for it, A11.1) */
export const castFreeClimax = async () => {
	const { id } = await post({ kind: 'climax', quality: null, after: null, temp: false });
	refreshMarkers();
	return id;
};

/** held · leaked · or back to open (null), from the ✧ menu, the chip or the diary */
export const setOutcome = async (orbitId: string, outcome: Outcome) => {
	// ✧ A-FLUID · drawn first (the reply's ✧, the chip's window), saved after, put back if the write fails
	let was: Outcome | undefined;
	patchById(orbitId, (v) => {
		if (v.orbit) was = v.orbit.outcome;
		return v.orbit ? { ...v, orbit: { ...v.orbit, outcome } } : v;
	});
	let wasNow: Outcome | undefined;
	markersNow.subscribe((n) => {
		const w = [n?.integration, ...(n?.integrations ?? [])].find((x) => x?.id === orbitId);
		if (w) wasNow = w.outcome ?? null;
	})();
	patchNowWindow(orbitId, outcome);
	try {
		await post({ kind: 'amend', ref: await realId(orbitId), fields: { outcome } });
	} catch (e) {
		if (was !== undefined) patchById(orbitId, (v) => (v.orbit ? { ...v, orbit: { ...v.orbit, outcome: was ?? null } } : v));
		if (wasNow !== undefined) patchNowWindow(orbitId, wasNow ?? null);
		throw toldAlready(e) ? e : quietly('✧ orbit', e);
	}
	refreshMarkers();
};

/** a climax's quality and/or after-feel (null clears one), from the ✧ menu or the diary */
export const setClimax = async (climaxId: string, fields: { quality?: Quality; after?: After }) => {
	let was: { quality: Quality; after: After } | undefined;
	patchById(climaxId, (v) => {
		if (v.climax) was = { quality: v.climax.quality, after: v.climax.after };
		return v.climax ? { ...v, climax: { ...v.climax, ...fields } } : v;
	});
	try {
		await post({ kind: 'amend', ref: await realId(climaxId), fields });
	} catch (e) {
		if (was) patchById(climaxId, (v) => (v.climax && was ? { ...v, climax: { ...v.climax, ...was } } : v));
		throw toldAlready(e) ? e : quietly(MARKS.climax + ' climax', e);
	}
	refreshMarkers();
};

/** unflag: the mark is voided (kept in the log, gone from the view) */
export const unflagMark = async (
	chatId: string,
	messageId: string,
	which: keyof ReplyMarks,
	id: string
) => {
	let was: ReplyMarks[keyof ReplyMarks] | undefined;
	marksFor(chatId).subscribe((m) => (was = m[messageId]?.[which]))();
	patchMarks(chatId, messageId, null, which); // ✧ A-FLUID · gone from the view at once
	try {
		await post({ kind: 'void', ref: await realId(id), reason: 'unflagged' });
	} catch (e) {
		if (was) patchMarks(chatId, messageId, { [which]: was } as Partial<ReplyMarks>);
		throw toldAlready(e) ? e : quietly(which === 'climax' ? MARKS.climax + ' climax' : '✧ orbit', e);
	}
	refreshMarkers();
};

/** the ✧ menu's choice for a reply: orbit · held, orbit · leaked, or 🦋 climax. from an orbit,
 * held/leaked is one amend (tap the lit one again → open); switching between orbit and climax
 * writes the new mark at the old one's moment, then the old one steps aside (a void). */
export const markAs = async (
	chatId: string,
	messageId: string,
	cur: ReplyMarks | null,
	target: 'held' | 'leaked' | 'climax',
	moment?: number // a reply without a mark yet: markMoment(its time)
) => {
	// ✧ A-FLUID · every choice is drawn in the tap's own frame: the writes leave behind it, in order, and a write that
	// fails puts the mark back as it was, with one quiet line
	if (!cur?.orbit && !cur?.climax) {
		const kind = target === 'climax' ? 'climax' : 'orbit';
		const extra = target === 'climax' ? { quality: null, after: null } : { outcome: target };
		const at = moment ?? nowS();
		const tmp = pendingId(kind);
		patchMarks(
			chatId,
			messageId,
			target === 'climax' ? { climax: { id: tmp, at, quality: null, after: null } } : { orbit: { id: tmp, at, outcome: target } }
		);
		await keepBehind(
			tmp,
			() => post({ kind, ...extra, ...(moment ? { at: moment } : {}), ...anchor(chatId, messageId) }),
			() => patchMarks(chatId, messageId, null, kind),
			kind === 'climax' ? MARKS.climax + ' climax' : '✧ orbit'
		);
	} else if (target === 'climax') {
		if (cur?.climax || !cur?.orbit) return;
		const orbit = cur.orbit;
		const at = orbit.at;
		const tmp = pendingId('climax');
		patchMarks(chatId, messageId, { climax: { id: tmp, at, quality: null, after: null } }, 'orbit');
		await keepBehind(
			tmp,
			async () => {
				const r = await post({ kind: 'climax', quality: null, after: null, at, ...anchor(chatId, messageId) });
				await post({ kind: 'void', ref: await realId(orbit.id), reason: 'it was a climax' });
				return r;
			},
			() => patchMarks(chatId, messageId, { orbit }, 'climax'),
			MARKS.climax + ' climax'
		);
	} else if (cur?.orbit) {
		return setOutcome(cur.orbit.id, cur.orbit.outcome === target ? null : target);
	} else if (cur?.climax) {
		const climax = cur.climax;
		const at = climax.at;
		const tmp = pendingId('orbit');
		patchMarks(chatId, messageId, { orbit: { id: tmp, at, outcome: target } }, 'climax');
		await keepBehind(
			tmp,
			async () => {
				const r = await post({ kind: 'orbit', outcome: target, at, ...anchor(chatId, messageId) });
				await post({ kind: 'void', ref: await realId(climax.id), reason: 'it was an orbit' });
				return r;
			},
			() => patchMarks(chatId, messageId, { climax }, 'orbit'),
			'✧ orbit'
		);
	} else return;
	refreshMarkers();
};

// ── 🌷 trip gathered · undo (contract 1.1) ───────────────────
// the ledger gathers a trip's chats into its OWUI folder when the harvest lands and keeps
// every move on the harvest line. OWUI only offers the undo, quietly, once per device:
// the latest gathered line it hasn't shown yet. seen ids (ids only, no content) live in
// localStorage. undo puts each chat back in its previous folder + pin — but only a chat
// that still sits in the trip folder (anything rearranged since is left alone). folders
// are never deleted.
type Move = { chat_id: string; prev_folder: string | null; prev_pinned: boolean };
const SEEN_KEY = 'petal-trip-gathered-seen';
const LOOKBACK_S = 14 * 86400;

const seenIds = (): string[] => {
	try {
		const v = JSON.parse(localStorage.getItem(SEEN_KEY) ?? '[]');
		return Array.isArray(v) ? v : [];
	} catch {
		return [];
	}
};
const markSeen = (ids: string[]) => {
	try {
		localStorage.setItem(SEEN_KEY, JSON.stringify([...new Set([...seenIds(), ...ids])].slice(-200)));
	} catch {
		/* private mode: it may offer again next time, nothing worse */
	}
};

const undoGather = async (line: { owui_folder: string | null; moved: Move[] }) => {
	const token = petalToken();
	let back = 0;
	let left = 0;
	for (const m of line.moved) {
		try {
			const chat = await getChatById(token, m.chat_id);
			if (!chat || (line.owui_folder && chat.folder_id !== line.owui_folder)) {
				left += 1; // moved since, or gone: hers now, not ours to pull back
				continue;
			}
			await updateChatFolderIdById(token, m.chat_id, m.prev_folder ?? undefined);
			const pinned = !!(await getChatPinnedStatusById(token, m.chat_id));
			if (pinned !== !!m.prev_pinned) await toggleChatPinnedStatusById(token, m.chat_id);
			back += 1;
		} catch {
			left += 1;
		}
	}
	await refreshSidebar(token).catch(() => {});
	toast.success(
		`${MARKS.gathered} ${back} chat${back === 1 ? '' : 's'} back where they lived${left ? ` · ${left} left as they are` : ''}`
	);
};

let gatherOffered = false;
export const offerGatherUndo = async () => {
	if (gatherOffered) return; // once per page load
	gatherOffered = true;
	try {
		const lines = (await getMarkers(petalToken(), {
			kind: 'harvest',
			from: nowS() - LOOKBACK_S
		})) as any[];
		const seen = new Set(seenIds());
		const fresh = lines
			.filter((e) => e.via === 'ledger' && Array.isArray(e.moved) && e.moved.length && !seen.has(e.id))
			.sort((a, b) => a.at - b.at);
		if (!fresh.length) return;
		markSeen(fresh.map((e) => e.id)); // quiet: offered once, the latest only
		const line = fresh[fresh.length - 1];
		const where = String(line.folder ?? '').replace(/\//g, ' · '); // her trip's own name, its emoji too
		toast.message(`${MARKS.gathered} trip gathered · ${where}`, {
			description: `${line.moved.length} chat${line.moved.length === 1 ? '' : 's'} moved into the trip folder`,
			action: { label: 'undo', onClick: () => undoGather(line).catch((e) => toast.error(`${MARKS.gathered} ${e}`)) }
		});
	} catch {
		/* offline or not admin: nothing to offer */
	}
};
