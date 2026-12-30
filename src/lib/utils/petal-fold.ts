// 🪭 A-VIBES-d · her long messages fold (lily dec 25: in creative chats she pastes a lot, and a long paste of hers took
// the whole screen every time she scrolled past it)
//
//  · a sent message of hers longer than her threshold (8 lines at first, 4–40 in 💗 vibes, or off) shows its first 3
//    lines, a fourth dissolving, and one small word, "unfold" · one more tap folds it again · Petal's replies never fold
//  · lines are counted from her text alone, never measured on the page: each of its own lines is a row, a long one
//    counts the rows it wraps into at her size on this device (her bubble's widest line, set once per device below)
//  · the fold itself is a CSS clamp on her bubble (UserMessage.svelte): copy, edit and the voice read the whole text,
//    which is all there, only folded out of sight · nothing measures or redraws while she's idle
//  · each message remembers its open/folded state for the session (this tab): open ones are listed, folded is where
//    a long one starts · editing a message opens it, and so does a jump to it (search, the diary) · an edit she sends
//    folds again (A-SKIN): the message she sent and the one she edited; her own tap opens either after that
//  · each chat may say otherwise in its ⋯: on · off · as the heart says (her rules keep the newest 500 chats' words)
//
// the pure pieces are tested in petal-regression/unit/fold.test.ts

import { derived, get, writable } from 'svelte/store';

import { updateUserSettings } from '$lib/apis/users';
import { settings } from '$lib/stores';
import { petalToken } from '$lib/utils/petal-auth';
import { currentLook, DEFAULT_SIZES, deviceOf, saved, vibesOf, type Device } from '$lib/utils/petal-vibes';

export const FOLD_SHOW = 3; // the lines a folded message lets her read; a fourth dissolves (UserMessage.svelte's clamp: 4lh)
export const LINES_MIN = 4; // a threshold always above what a fold shows
export const LINES_MAX = 40;
export const LINES_DEFAULT = 8;
export const CHATS_KEEP = 500;
export const OPEN_KEEP = 2000;
export const OPEN_KEY = 'petal-fold-open';

export type ChatFold = 'on' | 'off';
export type FoldRules = { on: boolean; lines: number; chats: Record<string, ChatFold> };
export const FOLD_DEFAULTS: FoldRules = { on: true, lines: LINES_DEFAULT, chats: {} };

/** her words' widest line on each device, in px, and an average letter of hers in ems (Josefin at her weights,
 *  measured once on the replica: 772 px on a computer, 291 on a phone beside their strand (A-SKIN), 0.46 em a letter) ·
 *  only a long line uses them */
export const ROW_PX: Record<Device, number> = { pc: 772, phone: 291 };
export const LETTER_EM = 0.46;

export const clampLines = (n: number): number =>
	Math.min(LINES_MAX, Math.max(LINES_MIN, Math.round(Number.isFinite(n) ? n : LINES_DEFAULT)));
export const stepLines = (n: number, dir: 1 | -1): number => clampLines(n + dir);

/** her fold rules as saved (ui.petalFold), made whole: on unless she turned it off, 8 lines unless she chose others */
export function foldRulesOf(settings: unknown): FoldRules {
	const raw = (settings as Record<string, unknown> | null | undefined)?.petalFold;
	const s = raw && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {};
	const c = s.chats && typeof s.chats === 'object' && !Array.isArray(s.chats) ? (s.chats as Record<string, unknown>) : {};
	const chats: Record<string, ChatFold> = {};
	for (const [id, mode] of Object.entries(c).slice(-CHATS_KEEP))
		if (id && id.length <= 80 && (mode === 'on' || mode === 'off')) chats[id] = mode;
	return { on: s.on !== false, lines: clampLines(typeof s.lines === 'number' ? s.lines : LINES_DEFAULT), chats };
}

/** this chat's own word (on · off), or null: it does as the heart says */
export const chatFoldOf = (rules: FoldRules, chatId: string | null | undefined): ChatFold | null =>
	(chatId && rules.chats[chatId]) || null;

/** do her long messages fold in this chat? its own word wins, else the heart's switch */
export const foldsIn = (rules: FoldRules, chatId?: string | null): boolean => {
	const own = chatFoldOf(rules, chatId);
	return own ? own === 'on' : rules.on;
};

/** this chat's word set (on · off), or given back to the heart (null) · the newest 500 chats' words kept */
export function withChatFold(rules: FoldRules, chatId: string, mode: ChatFold | null): FoldRules {
	const chats = { ...rules.chats };
	delete chats[chatId];
	if (mode) chats[chatId] = mode;
	const ids = Object.keys(chats);
	return { ...rules, chats: ids.length > CHATS_KEEP ? Object.fromEntries(ids.slice(-CHATS_KEEP).map((id) => [id, chats[id]])) : chats };
}

/** the heart's switch · a step of her threshold folds again (a number is a yes) */
export const withFoldOn = (rules: FoldRules, on: boolean): FoldRules => ({ ...rules, on });
export const withFoldLines = (rules: FoldRules, lines: number): FoldRules => ({ ...rules, on: true, lines: clampLines(lines) });

/** letters in one row of her bubble on a device at her size there */
export const perRowOf = (d: Device, sizePx: number): number =>
	Math.max(12, Math.floor(ROW_PX[d] / (LETTER_EM * (Number.isFinite(sizePx) && sizePx > 0 ? sizePx : DEFAULT_SIZES[d].her.size))));

/** the rows her text takes: each of its own lines, a long one counted by the rows it wraps into · `stop`: counting
 *  ends once past it (a huge paste is never read to its end just to say it is long) */
export function rowsOf(text: string, perRow: number, stop = Number.POSITIVE_INFINITY): number {
	const t = (text ?? '').trimEnd();
	if (!t) return 0;
	const per = Math.max(1, Math.floor(perRow));
	let rows = 0;
	let from = 0;
	while (from <= t.length) {
		let end = t.indexOf('\n', from);
		if (end < 0) end = t.length;
		const line = t.slice(from, end).replace(/\r$/, '');
		rows += Math.max(1, Math.ceil(line.length / per));
		if (rows > stop) return rows;
		from = end + 1;
	}
	return rows;
}

/** is her message long enough to fold? more rows than her threshold */
export const isLong = (text: string, perRow: number, lines: number): boolean => rowsOf(text, perRow, lines) > lines;

// ── the page (her settings and this tab's session) ──

/** this device, by her pointer (as hush, the keyboard and vibes decide) */
export const foldDevice: Device = deviceOf(typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches);
/** her bubbles' size on a device: the look she wears, or the skin's own when she saved none */
export const herSizeOf = (s: unknown, d: Device): number =>
	saved(s) ? currentLook(vibesOf(s)).sizes[d].her.size : DEFAULT_SIZES[d].her.size;

/** her rules and this device's letters a row, read once per change of her settings (never per message) */
export const foldRules = derived(settings, ($s) => foldRulesOf($s));
export const foldRow = derived(settings, ($s) => perRowOf(foldDevice, herSizeOf($s, foldDevice)));

const readOpen = (): string[] => {
	try {
		const a = JSON.parse(sessionStorage.getItem(OPEN_KEY) ?? '[]');
		return Array.isArray(a) ? a.filter((x): x is string => typeof x === 'string' && x.length <= 80).slice(-OPEN_KEEP) : [];
	} catch {
		return [];
	}
};
const keepOpen = (set: Set<string>) => {
	try {
		sessionStorage.setItem(OPEN_KEY, JSON.stringify([...set].slice(-OPEN_KEEP)));
	} catch {
		/* a private tab without storage: remembered on this page only */
	}
};

/** the messages she opened in this tab's session (a long one starts folded) */
export const foldOpen = writable<Set<string>>(new Set(typeof sessionStorage !== 'undefined' ? readOpen() : []));

/** a message opened (her tap, her edit, a jump to it) · remembered for the session */
export function openFold(id: string | null | undefined): void {
	if (!id) return;
	foldOpen.update((s) => {
		if (s.has(id)) return s;
		const next = new Set(s);
		next.add(id);
		if (next.size > OPEN_KEEP) next.delete(next.values().next().value as string);
		keepOpen(next);
		return next;
	});
}

/** a message folded again (her tap, or her edit sent) */
export function foldAgain(id: string | null | undefined): void {
	if (!id) return;
	foldOpen.update((s) => {
		if (!s.has(id)) return s;
		const next = new Set(s);
		next.delete(id);
		keepOpen(next);
		return next;
	});
}

// her rules saved: on this page at once, in her account a breath later (one save for a run of taps, in her order)
let pending: FoldRules | null = null;
let timer: ReturnType<typeof setTimeout> | null = null;
let saving: Promise<unknown> = Promise.resolve();
export const FOLD_SAVE_MS = 500;
export function setFold(rules: FoldRules, now = false): void {
	const s = (get(settings) ?? {}) as Record<string, unknown>;
	settings.set({ ...s, petalFold: rules } as unknown as Parameters<typeof settings.set>[0]);
	pending = rules;
	if (timer) clearTimeout(timer);
	timer = setTimeout(() => {
		timer = null;
		saving = saving.then(async () => {
			const petalFold = pending;
			pending = null;
			if (petalFold) await updateUserSettings(petalToken(), { ui: { petalFold } }).catch(() => null);
		});
	}, now ? 0 : FOLD_SAVE_MS);
}
