// 📜 A53 · Petal names her chats, and their names grow with them (backend: utils/petal_titles.py)
//  · her settings: `petalTitles {on, turns, gap_h, older}` (synced with every device she signs in on), from
//    Settings → 🌸 Petal → 📜 Titles. on by default: OWUI's titler rests (the first message stands as a placeholder)
//    and Petal names the chat after her first reply, then after every `turns` more replies, or right after a return
//    from a rest of `gap_h` hours. chats from before titles grew only with `older` on, or the chat's own evolve
//  · her rename is a lock (the rig notes it): Petal never names that chat again until its 📜 sheet hands it back
//  · a title lands as one socket event (`petal:title`): patched in place where the chat shows, no refetch (nothing
//    reorders, nothing flashes) and no toast; a page listening for it (the 📜 sheet) hears it as a window event
import { get, writable } from 'svelte/store';

import { chatId, chatTitle } from '$lib/stores';
import { cachedChats } from '$lib/stores/chatCache';
import { patchChatTitle } from '$lib/stores/chatList';

export type TitleRules = { on: boolean; turns: number; gap_h: number; older: boolean };
export const TITLE_DEFAULTS: TitleRules = { on: true, turns: 8, gap_h: 6, older: false };
export const TURN_CHOICES = [3, 5, 8, 12, 20, 30, 50];
export const GAP_CHOICES = [1, 3, 6, 12, 24, 48];

const num = (v: unknown, lo: number, hi: number, round = false): number | null => {
	const n = typeof v === 'number' ? v : typeof v === 'string' && v.trim() ? Number(v) : NaN;
	if (!Number.isFinite(n)) return null;
	const kept = Math.min(Math.max(n, lo), hi);
	return round ? Math.round(kept) : kept;
};

/** her rules over the defaults, each kept inside its range (the rig reads the same ranges) */
export const titlesOf = (settings: unknown): TitleRules => {
	const raw = ((settings as Record<string, unknown> | null)?.petalTitles ?? {}) as Record<string, unknown>;
	return {
		on: typeof raw.on === 'boolean' ? raw.on : TITLE_DEFAULTS.on,
		turns: num(raw.turns, 1, 500, true) ?? TITLE_DEFAULTS.turns,
		gap_h: num(raw.gap_h, 0.25, 1440) ?? TITLE_DEFAULTS.gap_h,
		older: typeof raw.older === 'boolean' ? raw.older : TITLE_DEFAULTS.older
	};
};

/** Petal names chats now: the page leaves OWUI's own title generation alone (the rig rests it too) */
export const titlesOn = (settings: unknown) => titlesOf(settings).on;

export type TitleEvent = { state?: string; title?: string; by?: string; why?: string };

/** the layout's socket handler, for one `petal:title` event: a written title patched where it shows, quietly */
export const onPetalTitle = (id: string, data: TitleEvent | null | undefined) => {
	if (!id || !data || typeof data !== 'object') return;
	if (data.state === 'written' && typeof data.title === 'string' && data.title) {
		patchChatTitle(id, data.title);
		const cached = cachedChats.get(id);
		if (cached) {
			cached.title = data.title;
			if (cached.chat && typeof cached.chat === 'object') cached.chat.title = data.title;
		}
		if (get(chatId) === id) chatTitle.set(data.title);
	}
	if (typeof window !== 'undefined')
		window.dispatchEvent(new CustomEvent('petal:title', { detail: { chatId: id, ...data } }));
};

/** the 📜 sheet: the chat it's open for (a chat's menu sets it, the sheet clears it), one sheet for the whole app */
export const titlesSheet = writable<string | null>(null);

/** a title row's who, in a word and a mark */
export const BY_MARK: Record<string, string> = {
	petal: '·', // 🧹 A-NOEMOJI · the words beside it say who (was 🌸, ✍🏻)
	renamed: '✎',
	restored: '↺',
	before: '·',
	changed: '✎'
};
