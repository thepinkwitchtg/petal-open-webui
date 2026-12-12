// 🖼️ pictures in long chats (A58) · her setting (Settings → 🌸 Petal → 🖼️) and a chat's pin (the 💗 heart's row)
//  · the steady start (on by default): what changes from turn to turn rides after the history (her card's section after
//    a `{{petal_now}}` line, the state trail with it, the notes set after her words go after her pictures), so vLLM
//    keeps the start of her prompt and reads each picture once
//  · pictures fade into Petal's notes (off by default): once `after` of her replies follow a picture, Petal receives
//    her own note of what she saw in its place (written while she still had it, kept with the message); the chat
//    keeps every picture, only what Petal receives changes
//  · the pin keeps every picture of one chat (creative focus): a heart row, never a bar button
//  · numbers only cross the wire here: no note and no word of a chat
import { WEBUI_API_BASE_URL } from '$lib/constants';
import { isSavedChatId } from '$lib/utils/chatId';

export type PicturesPrefs = { steady: boolean; expire: boolean; after: number };
export const PICTURES_DEFAULTS: PicturesPrefs = { steady: true, expire: false, after: 3 };
export const AFTER_CHOICES = [1, 2, 3, 4, 5, 8, 12, 20];

/** her setting, kept inside its ranges (the rig checks it again) */
export function picturesPrefs(settings: unknown): PicturesPrefs {
	const raw = (settings as { petalPictures?: Partial<PicturesPrefs> } | null)?.petalPictures ?? {};
	const n = raw.after;
	const after = typeof n === 'number' && Number.isFinite(n) ? Math.min(50, Math.max(1, Math.round(n))) : PICTURES_DEFAULTS.after;
	return {
		steady: typeof raw.steady === 'boolean' ? raw.steady : PICTURES_DEFAULTS.steady,
		expire: typeof raw.expire === 'boolean' ? raw.expire : PICTURES_DEFAULTS.expire,
		after
	};
}

export type PictureState = {
	keep: boolean;
	expire: boolean;
	after: number;
	steady: boolean;
	pictures: number; // along the chat's current branch
	noted: number; // holding her note
	fading: number; // Petal receives as her notes on the next turn
	waiting: number; // old enough to fade, still waiting for her note
};

const door = (chatId: string) => `${WEBUI_API_BASE_URL}/petal/pictures/chat/${encodeURIComponent(chatId)}`;

/** the chat's pictures in numbers · null for a temporary chat, a chat not hers, or any failure */
export async function pictureState(token: string, chatId: string | null): Promise<PictureState | null> {
	if (!token || !chatId || !isSavedChatId(chatId)) return null;
	try {
		const res = await fetch(door(chatId), { headers: { Accept: 'application/json', Authorization: `Bearer ${token}` } });
		return res.ok ? await res.json() : null;
	} catch {
		return null;
	}
}

/** keep every picture of this chat (true), or let them fade by her setting (false) → the new numbers */
export async function pinPictures(token: string, chatId: string, keep: boolean): Promise<PictureState | null> {
	if (!token || !isSavedChatId(chatId)) return null;
	try {
		const res = await fetch(door(chatId), {
			method: 'POST',
			headers: { 'Content-Type': 'application/json', Accept: 'application/json', Authorization: `Bearer ${token}` },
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
	parts.push(`${t('fade after')} ${st.after} ${st.after === 1 ? t('reply') : t('replies')}`);
	if (st.waiting) parts.push(`${st.waiting} ${t('waiting for her note')}`);
	return parts.join(' · ');
}
