// 🌘 A-VIBES-e · the dusk at the edges, hers to tune (lily dec 31: the edge fade felt too dark, and she wants to set how
// far it reaches and how strong it is, on her computer and on her phone apart)
//
//  · words that leave the screen dissolve under a still sheet at the top and the foot of a conversation (A-SKIN-b, the
//    skin's surface.css) · three dials in 💗 vibes: how far it reaches from the top and from the foot, in px, and how
//    strong it is at the very edge, 0–100%
//  · where they start is what the skin draws: 56 · 80 · 100%. at that nothing is written at all, on the page or in her
//    account, so nothing changes until she moves one
//  · for every look, each device its own (ui.petalDusk, apart from her looks: it is about her screen, not her words)
//  · the list of her chats follows in its own measure, and the clear air a jump lands in, the first and last line of a
//    chat and a long code block's header all move with it (surface.css reads the same three numbers)
//  · while she drags, only one small sheet in <head> is rewritten, at most once a frame, aimed at the few pieces that
//    draw the dusk (never the whole page) · her account hears of it when she lets go · nothing here runs at rest
//
// the pure pieces are tested in petal-regression/unit/dusk.test.ts

import { get } from 'svelte/store';

import { updateUserSettings } from '$lib/apis/users';
import { settings } from '$lib/stores';
import { petalToken } from '$lib/utils/petal-auth';
import { DEVICES, type Device } from '$lib/utils/petal-vibes';

/** how far it reaches from the top and from the foot (px), how strong at the very edge (%) */
export type Dusk = { top: number; foot: number; strength: number };
export type Dusks = Record<Device, Dusk>;
export type Dial = keyof Dusk;

export const DUSK_V = 1;
export const DIALS: Dial[] = ['top', 'foot', 'strength'];
/** the skin's own (surface.css: 3.5rem · 5rem · 1) */
export const DUSK: Dusk = { top: 56, foot: 80, strength: 100 };
export const DIAL_MAX: Dusk = { top: 160, foot: 160, strength: 100 };
export const DIAL_STEP: Dusk = { top: 4, foot: 4, strength: 5 };

/** a dial's number, made whole: on one of its steps, inside its range */
export const clampDial = (k: Dial, n: unknown): number => {
	const v = typeof n === 'number' && Number.isFinite(n) ? n : DUSK[k];
	return Math.min(DIAL_MAX[k], Math.max(0, Math.round(v / DIAL_STEP[k]) * DIAL_STEP[k]));
};
export const stepDial = (k: Dial, n: number, dir: 1 | -1): number => clampDial(k, clampDial(k, n) + dir * DIAL_STEP[k]);

export const isFirst = (d: Dusk): boolean => DIALS.every((k) => d[k] === DUSK[k]);

/** her dusk as she saved it (ui.petalDusk), each device made whole: what she never moved is the skin's own */
export function dusksOf(settings: unknown): Dusks {
	const raw = (settings as Record<string, unknown> | null | undefined)?.petalDusk;
	const o = raw && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {};
	const one = (d: Device): Dusk => {
		const s = o[d] && typeof o[d] === 'object' ? (o[d] as Record<string, unknown>) : {};
		return { top: clampDial('top', s.top), foot: clampDial('foot', s.foot), strength: clampDial('strength', s.strength) };
	};
	return { pc: one('pc'), phone: one('phone') };
}

/** one device's dials moved (the other device's stay) */
export function withDusk(all: Dusks, d: Device, patch: Partial<Dusk>): Dusks {
	const next = { ...all[d] };
	for (const k of DIALS) if (patch[k] !== undefined) next[k] = clampDial(k, patch[k]);
	return { ...all, [d]: next };
}

/** what her account keeps: only a device she moved, or null (let go: the skin's own again) */
export function savedDusk(all: Dusks): ({ v: number } & Partial<Dusks>) | null {
	const moved = DEVICES.filter((d) => !isFirst(all[d]));
	return moved.length ? { v: DUSK_V, ...Object.fromEntries(moved.map((d) => [d, all[d]])) } : null;
}

const rem = (px: number) => `${px / 16}rem`;
/** the three numbers as the skin reads them · with no strength there is no dusk, so nothing makes room for one either */
export function duskVars(d: Dusk): Record<'--dusk-top' | '--dusk-foot' | '--dusk-k', string> {
	const on = d.strength > 0;
	return { '--dusk-top': rem(on ? d.top : 0), '--dusk-foot': rem(on ? d.foot : 0), '--dusk-k': String(d.strength / 100) };
}

/** the pieces that draw the dusk or stand clear of it: the very list surface.css gives its own numbers to (the two are
 *  read against each other in unit/dusk.test.ts) */
export const DUSK_AT = [
	'#chat-pane::before',
	'#chat-pane > *',
	'#chat-pane > *::before',
	"#chat-pane section[aria-labelledby='chat-conversation']",
	'#chat-pane [data-petal-code] > .sticky',
	'#chat-pane [data-petal-code] > .sticky::before',
	'#navbar-bg-gradient-to-b',
	'#sidebar .sidebar-bg-gradient-to-b',
	'#sidebar .sidebar-bg-gradient-to-t',
	'#sidebar .sidebar ~ .overflow-y-auto'
];
/** a phone is a coarse pointer (as the skin, hush, the keyboard and vibes decide) */
const HERE: Record<Device, string> = { pc: 'not all and (pointer: coarse)', phone: '(pointer: coarse)' };

/** the small sheet that carries her dials to the skin · '' while both devices are as they began */
export function duskCss(all: Dusks): string {
	return DEVICES.filter((d) => !isFirst(all[d]))
		.map((d) => {
			const set = Object.entries(duskVars(all[d])).map(([k, v]) => `${k}: ${v}`).join('; ');
			return `@media ${HERE[d]} { ${DUSK_AT.map((s) => `html.petal.petal ${s}`).join(', ')} { ${set} } }`;
		})
		.join('\n');
}

// ── the page ──

export const DUSK_SHEET = 'petal-dusk';
let sheet: HTMLStyleElement | null = null;
let worn = '';
let next: Dusks | null = null;
let frame = 0;

/** her place in an open chat while a dusk that reaches far makes room at its two ends: at its end it stays at its end (the
 *  newest line in clear air), at its start at its start, and anywhere between the words hold still while the dusk moves */
const holdPlace = (write: () => void): void => {
	const held = [...document.querySelectorAll<HTMLElement>("#chat-pane > [id='messages-container']")]
		.filter((b) => b.clientHeight > 0)
		.map((b) => {
			const first = b.querySelector("[id^='message-']");
			return { b, first, y: first?.getBoundingClientRect().top ?? 0, start: b.scrollTop < 4, end: b.scrollHeight - b.clientHeight - b.scrollTop < 4 };
		});
	write();
	for (const { b, first, y, start, end } of held) {
		if (end) b.scrollTop = b.scrollHeight;
		else if (!start && first) b.scrollTop += first.getBoundingClientRect().top - y;
	}
};

const wear = (all: Dusks): void => {
	if (typeof document === 'undefined') return;
	const css = duskCss(all);
	if (css === worn) return;
	worn = css;
	holdPlace(() => {
		if (!css) {
			sheet?.remove();
			sheet = null;
			return;
		}
		if (!sheet) {
			sheet = document.createElement('style');
			sheet.id = DUSK_SHEET;
			document.head.append(sheet);
		}
		sheet.textContent = css;
	});
};
const letPreviewGo = () => {
	if (frame) cancelAnimationFrame(frame);
	frame = 0;
	next = null;
};

/** a dial under her finger: the page behind follows, once a frame at most · nothing is saved yet */
export function previewDusk(all: Dusks): void {
	next = all;
	if (frame || typeof requestAnimationFrame === 'undefined') return;
	frame = requestAnimationFrame(() => {
		frame = 0;
		if (next) wear(next);
		next = null;
	});
}

let started: (() => void) | null = null;
/** once per page (the app's layout): her dusk, worn as her settings say */
export function startDusk(): () => void {
	if (started) return started;
	let had: unknown = {};
	const stop = settings.subscribe((s) => {
		const now = (s as Record<string, unknown> | null | undefined)?.petalDusk;
		if (now === had) return; // another setting of hers changed
		had = now;
		letPreviewGo();
		wear(dusksOf(s));
	});
	started = () => {
		stop();
		letPreviewGo();
		wear({ pc: DUSK, phone: DUSK });
		started = null;
	};
	return started;
}

// her dials saved: on this page at once, in her account a moment later (one save for a run of taps, in her order)
let pending: { petalDusk: ReturnType<typeof savedDusk> } | null = null;
let timer: ReturnType<typeof setTimeout> | null = null;
let saving: Promise<unknown> = Promise.resolve();
export const DUSK_SAVE_MS = 500;
export function setDusk(all: Dusks, now = false): void {
	const kept = savedDusk(all);
	const s = { ...((get(settings) ?? {}) as Record<string, unknown>) };
	if (kept) s.petalDusk = kept;
	else delete s.petalDusk;
	letPreviewGo();
	settings.set(s as unknown as Parameters<typeof settings.set>[0]);
	wear(all); // (a dial let go right where it began has nothing new to tell the store)
	pending = { petalDusk: kept };
	if (timer) clearTimeout(timer);
	timer = setTimeout(() => {
		timer = null;
		saving = saving.then(async () => {
			const ui = pending;
			pending = null;
			if (ui) await updateUserSettings(petalToken(), { ui }).catch(() => null); // null: that key let go in her account
		});
	}, now ? 0 : DUSK_SAVE_MS);
}
