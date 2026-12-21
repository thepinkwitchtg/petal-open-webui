import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🌙 A50 · the veil from OWUI: her second key to the open floor (the rig's CLI stays the first). V-VEIL's door is
// reached only through the fork's server, which holds the key; a page sees the key's fingerprint at most.
//
//  · one store for every page (admin): whether the floor is open, until when (on this device's own clock: the rig
//    says how many seconds are left, never a wall time to trust across clocks), who opened it, whether the veil is
//    prepared here and why not
//  · it reads the rig when a page opens, when the page comes back into view, right after her own open or close, at
//    the floor's own end (it closes there by itself), and when a sentence spoken with the floor open starts sounding
//    while this device thought it closed (opened elsewhere). nothing polls: at rest with the floor closed, no timer
//    runs at all
//  · <html data-petal-floor="open"> follows it (utils/petal-floor-mark.ts: one mark, A48's sounding and this)
//  · the ritual's hold: `use:hold` opens only after a press held for 3 s; a tap, a click or a quick key never does
import { get, writable } from 'svelte/store';
import {
	closeVeil,
	getVeil,
	openVeil,
	VeilRefused,
	type Floor,
	type VeilAnswer,
	type VeilNow
} from '$lib/apis/petal-voice';
import { markFloor, onFloorSounding } from '$lib/utils/petal-floor-mark';

export type Veil = {
	open: boolean;
	until: number | null; // ms on this device's clock (read time + the rig's left_s)
	via: 'cli' | 'owui' | null;
	scope: string | null;
	groups: string[];
	up: boolean; // her voice answered
	studio: boolean;
	prepared: boolean;
	why: string | null; // why the veil can't open from here (plain words), when it can't
	fingerprint: string | null;
	durations: number[];
	note: { min: number; max: number };
	opensPerDay: number;
	opensLeft: number | null; // known once an open answered
	read: number; // ms
};

export const VEIL_HOLD_MS = 3000;
export const veil = writable<Veil | null>(null);

const token = () => petalToken();
const nowMs = () => Date.now();

/** the floor the rig told → open, and until when on this device's clock */
export function floorOpen(f: Floor | null | undefined, at: number = nowMs()): { open: boolean; until: number | null } {
	if (!(f?.up || f?.gate) || f.state !== 'open') return { open: false, until: null };
	const left = typeof f.left_s === 'number' && Number.isFinite(f.left_s) ? f.left_s : null;
	if (left !== null && left <= 0) return { open: false, until: null };
	return { open: true, until: left !== null ? at + left * 1000 : null };
}

/** minutes left in her words: "42 min" · "1 h 05" · "less than a minute" (counted up: 41 min 10 s reads 42) */
export function leftWords(until: number | null, at: number = nowMs()): string {
	if (until === null) return 'open';
	const ms = until - at;
	if (ms <= 60_000) return ms > 0 ? 'less than a minute' : 'closing';
	const m = Math.ceil(ms / 60_000);
	if (m < 60) return `${m} min`;
	const h = Math.floor(m / 60);
	return `${h} h ${String(m % 60).padStart(2, '0')}`;
}

/** when the minutes shown next change (ms from now): the label is written once a minute, never animated */
export function nextChange(until: number | null, at: number = nowMs()): number | null {
	if (until === null) return null;
	const ms = until - at;
	if (ms <= 0) return null;
	const r = ms % 60_000;
	return (r === 0 ? 60_000 : r) + 20;
}

function apply(info: VeilNow | null, f: Floor | null, at: number, extra: Partial<Veil> = {}): Veil {
	const was = get(veil);
	const { open, until } = floorOpen(f, at);
	const v: Veil = {
		open,
		until,
		via: open ? (f?.via ?? 'cli') : null,
		scope: open ? (f?.scope ?? null) : null,
		groups: open && Array.isArray(f?.groups) ? (f?.groups as string[]) : [],
		up: !!(f?.up || f?.gate), // the gate answered: the veil's door is the gate's own
		studio: !!f?.studio,
		prepared: info ? info.prepared : (was?.prepared ?? false),
		why: info ? info.why : (was?.why ?? null),
		fingerprint: info ? info.fingerprint : (was?.fingerprint ?? null),
		durations: info?.durations ?? was?.durations ?? [900, 3600, 7200],
		note: info?.note ?? was?.note ?? { min: 8, max: 2000 },
		opensPerDay: info?.opens_per_day ?? was?.opensPerDay ?? 4,
		opensLeft: was?.opensLeft ?? null,
		read: at,
		...extra
	};
	veil.set(v);
	markFloor('veil', v.open);
	armEnd(v);
	return v;
}

// ── the floor's own end: read the rig once it's due (it closes there by itself) ──────────────────────────────
let endTimer: ReturnType<typeof setTimeout> | null = null;
function armEnd(v: Veil) {
	if (endTimer) clearTimeout(endTimer);
	endTimer = null;
	if (!v.open || v.until === null) return;
	const ms = Math.max(0, v.until - nowMs()) + 1000;
	endTimer = setTimeout(() => {
		endTimer = null;
		readVeil();
	}, Math.min(ms, 2 ** 31 - 1));
}

let reading: Promise<Veil | null> | null = null;
/** read the rig now (one read at a time) */
export function readVeil(): Promise<Veil | null> {
	if (reading) return reading;
	reading = (async () => {
		try {
			const at = nowMs();
			const info = await getVeil(token());
			return apply(info, info.floor, at);
		} catch (e) {
			// the fork can't say (offline, not an admin): the mark rests, nothing else changes
			const was = get(veil);
			if (was?.open && was.until !== null && was.until <= nowMs()) apply(null, null, nowMs());
			return get(veil);
		} finally {
			reading = null;
		}
	})();
	return reading;
}

/** her own open, after the ritual: the answer is the floor (no second read) */
export async function openTheVeil(forS: number, note: string): Promise<Veil> {
	const at = nowMs();
	const ans: VeilAnswer = await openVeil(token(), forS, note);
	return apply(null, ans.floor, at, {
		opensLeft: typeof ans.opens_left === 'number' ? ans.opens_left : null,
		fingerprint: ans.fingerprint ?? get(veil)?.fingerprint ?? null
	});
}

/** one tap: closing is the safe side */
export async function closeTheVeil(): Promise<Veil> {
	const at = nowMs();
	const ans: VeilAnswer = await closeVeil(token());
	return apply(null, ans.floor, at);
}

export { VeilRefused };

// ── every page: read on open, when the page comes back, and when the floor is heard open elsewhere ───────────
let started = 0;
let soundingAt = 0;
let stopSounding: (() => void) | null = null;
const back = () => {
	if (typeof document !== 'undefined' && document.visibilityState === 'visible') readVeil();
};

/** the layout starts it once (admins only); returns its stop */
export function startVeil(): () => void {
	started += 1;
	if (started === 1) {
		readVeil();
		if (typeof document !== 'undefined') document.addEventListener('visibilitychange', back);
		stopSounding = onFloorSounding((open) => {
			// a sentence spoken with the floor open is sounding, and this device thought it closed: it was
			// opened elsewhere (the rig's CLI, another device). once a minute at most
			if (!open || get(veil)?.open) return;
			const t = nowMs();
			if (t - soundingAt < 60_000) return;
			soundingAt = t;
			readVeil();
		});
	}
	return () => {
		started = Math.max(0, started - 1);
		if (started) return;
		if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', back);
		stopSounding?.();
		stopSounding = null;
		if (endTimer) clearTimeout(endTimer);
		endTimer = null;
	};
}

// ── the ritual's hold ─────────────────────────────────────────────────────────────────────────────────────────
export type HoldOptions = { ms?: number; disabled?: boolean; done: () => void };

/** a press held for `ms` (3 s) opens; letting go, leaving, a lost pointer or focus, any shorter press: nothing.
 *  a click alone never opens (a tap is a click). the button wears data-holding while it's held (the fill draws
 *  from that, and only then) */
export function hold(node: HTMLElement, opts: HoldOptions) {
	let o = opts;
	let timer: ReturnType<typeof setTimeout> | null = null;
	let since = 0;
	const ms = () => o.ms ?? VEIL_HOLD_MS;
	const wear = (on: boolean) => node.toggleAttribute('data-holding', on);
	const start = () => {
		if (o.disabled || timer) return;
		since = performance.now();
		wear(true);
		timer = setTimeout(() => {
			timer = null;
			wear(false);
			if (!o.disabled && performance.now() - since >= ms() - 25) o.done();
		}, ms());
	};
	const stop = () => {
		if (timer) clearTimeout(timer);
		timer = null;
		wear(false);
	};
	const down = (e: PointerEvent) => {
		if (e.button !== 0 || o.disabled) return;
		e.preventDefault();
		try {
			node.setPointerCapture(e.pointerId);
		} catch {}
		start();
	};
	const keyDown = (e: KeyboardEvent) => {
		if (e.key !== ' ' && e.key !== 'Enter') return;
		e.preventDefault();
		if (!e.repeat) start();
	};
	const keyUp = (e: KeyboardEvent) => {
		if (e.key === ' ' || e.key === 'Enter') stop();
	};
	const swallow = (e: Event) => e.preventDefault();
	const on: [string, EventListener][] = [
		['pointerdown', down as EventListener],
		['pointerup', stop],
		['pointercancel', stop],
		['lostpointercapture', stop],
		['keydown', keyDown as EventListener],
		['keyup', keyUp as EventListener],
		['blur', stop],
		['click', swallow],
		['contextmenu', swallow]
	];
	for (const [k, f] of on) node.addEventListener(k, f);
	return {
		update(n: HoldOptions) {
			o = n;
			if (o.disabled) stop();
		},
		destroy() {
			stop();
			for (const [k, f] of on) node.removeEventListener(k, f);
		}
	};
}
