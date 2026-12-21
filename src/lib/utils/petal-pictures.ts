import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🖼️ pictures in long chats (A58 · A58b · A59) · her setting (Settings → 🌸 Petal → 🖼️) and a chat's pin (the 💗 heart's row)
//  · every picture reaches vLLM with its name (the rig adds `uuid`, the sha256 of its bytes, at the send): its vision
//    tower reads a picture once and finds it again on every later reply · her prompt itself is sent as it always was
//  · pictures fade after her reply (A59, on by default): a picture rides until Petal has replied to the message that
//    carried it, then Petal receives her own note of what she saw in its place (written while she still had it, kept
//    with the message) · `after` gives a picture more turns · the chat keeps every picture, only what Petal receives
//    changes · her hands on each picture and message live in petal-hands.ts
//  · the pin keeps every picture of one chat whole (art sessions): a heart row, never a bar button · an art chat can
//    start pinned (her setting, off by default: her art cards, her art modes)
//  · numbers only cross the wire here: no note and no word of a chat
import { WEBUI_API_BASE_URL } from '$lib/constants';
import { isSavedChatId } from '$lib/utils/chatId';

export type PicturesPrefs = {
	v: 2;
	expire: boolean;
	after: number;
	pin_art: boolean;
	art_cards: string[];
	art_modes: string[];
};
export const PICTURES_DEFAULTS: PicturesPrefs = { v: 2, expire: true, after: 1, pin_art: false, art_cards: [], art_modes: [] };
export const AFTER_CHOICES = [1, 2, 3, 4, 5, 8, 12, 20];

const names = (raw: unknown, cap: number): string[] =>
	Array.isArray(raw)
		? raw
				.filter((x): x is string => typeof x === 'string' && x.trim() !== '')
				.map((x) => x.trim().slice(0, 200))
				.slice(0, cap)
		: [];

/** her setting, kept inside its ranges (the rig reads it the same way) · a save without `v: 2` (A58's, which shipped
 * fading off) keeps its fading only when she had turned it on, and then its count of replies too */
export function picturesPrefs(settings: unknown): PicturesPrefs {
	const raw = ((settings as { petalPictures?: Record<string, unknown> } | null)?.petalPictures ?? {}) as Record<
		string,
		unknown
	>;
	const hers = raw.v === 2 || raw.expire === true;
	const n = raw.after;
	const after =
		hers && typeof n === 'number' && Number.isFinite(n)
			? Math.min(50, Math.max(1, Math.round(n)))
			: PICTURES_DEFAULTS.after;
	return {
		v: 2,
		expire: hers && typeof raw.expire === 'boolean' ? raw.expire : PICTURES_DEFAULTS.expire,
		after,
		pin_art: typeof raw.pin_art === 'boolean' ? raw.pin_art : PICTURES_DEFAULTS.pin_art,
		art_cards: names(raw.art_cards, 50),
		art_modes: names(raw.art_modes, 20)
	};
}

export type PictureState = {
	keep: boolean;
	expire: boolean;
	after: number;
	pictures: number; // along the chat's current branch
	noted: number; // holding her note
	fading: number; // Petal receives as her notes on the next turn
	waiting: number; // old enough to fade, still waiting for her note
};

const door = (chatId: string) => `${WEBUI_API_BASE_URL}/petal/pictures/chat/${encodeURIComponent(chatId)}`;

/** the chat's pictures in numbers · null for a temporary chat, a chat not hers, or any failure */
export async function pictureState(token: string, chatId: string | null): Promise<PictureState | null> {
	if ((!token && !petalSignedIn()) || !chatId || !isSavedChatId(chatId)) return null;
	try {
		const res = await fetch(door(chatId), { headers: { Accept: 'application/json', ...petalAuth(token) } });
		return res.ok ? await res.json() : null;
	} catch {
		return null;
	}
}

/** keep every picture of this chat (true), or let them fade by her setting (false) → the new numbers */
export async function pinPictures(token: string, chatId: string, keep: boolean): Promise<PictureState | null> {
	if ((!token && !petalSignedIn()) || !isSavedChatId(chatId)) return null;
	try {
		const res = await fetch(door(chatId), {
			method: 'POST',
			headers: { 'Content-Type': 'application/json', Accept: 'application/json', ...petalAuth(token) },
			body: JSON.stringify({ keep })
		});
		return res.ok ? await res.json() : null;
	} catch {
		return null;
	}
}

/** the heart row's small line, in plain words */
export function pictureLine(st: PictureState | null, t: (s: string) => string): string {
	if (!st) return t('this chat');
	const n = `${st.pictures} ${st.pictures === 1 ? t('picture') : t('pictures')}`;
	if (st.keep) return `${n} · ${t('every one stays')}`;
	if (!st.expire) return `${n} · ${t('pictures never fade (your setting)')}`;
	const parts = [n];
	if (st.fading) parts.push(`${st.fading} ${st.fading === 1 ? t('reaches her as her note') : t('reach her as her notes')}`);
	parts.push(st.after === 1 ? t('fade after her reply') : `${t('fade after')} ${st.after} ${t('replies')}`);
	if (st.waiting) parts.push(`${st.waiting} ${t('waiting for her note')}`);
	return parts.join(' · ');
}
