import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 😴 the sleep check (slice A61b) · when the sleep watcher's latest guess says she's asleep, the next reply that
// finishes carries a small check: its guess and how sure, in plain words, and two taps, right · wrong
//  · the rig decides and keeps everything (routers/petal_sleep.py → utils/petal_sleep.py): the page only asks once a
//    reply is finished, and shows the stamp it gets back (`petal_sleep` on that reply)
//  · her tap goes to the rig, and the rig tells the watcher (never this page: the watcher refuses a browser)
//  · when she writes within the guess's window, the rig has already said wrong for her (measured); her tap always
//    outranks it
//  · her setting `petalSleepCheck {on, window_min}` (window empty = the watcher's own), Settings → 🌸 Petal and a row
//    in the heart · admin only · temporary chats keep no check
import { WEBUI_API_BASE_URL } from '$lib/constants';

export type SleepVerdict = 'right' | 'wrong';
export type SleepPart = { verdict: SleepVerdict; at?: number; after_min?: number; sent?: boolean; refused?: string };
export type SleepStamp = {
	guess_id: string;
	question?: string;
	at?: number; // the moment the guess is about (seconds)
	said?: 'asleep' | 'awake';
	p?: number; // how sure
	window_min?: number;
	shown_at?: number;
	hers?: SleepPart; // her tap
	auto?: SleepPart; // measured: she wrote within the window
};
export type SleepRules = { on: boolean; window_min: number | null };
export const SLEEP_DEFAULTS: SleepRules = { on: true, window_min: null };
export const WINDOW_RANGE: [number, number] = [1, 1440];

/** her `petalSleepCheck` setting, read the way the rig reads it (anything unreadable keeps its default) */
export function sleepRules(settings: unknown): SleepRules {
	const raw = ((settings as { petalSleepCheck?: unknown } | null)?.petalSleepCheck ?? {}) as Record<string, unknown>;
	const on = typeof raw.on === 'boolean' ? raw.on : SLEEP_DEFAULTS.on;
	const m = raw.window_min;
	const window_min =
		typeof m === 'number' && Number.isFinite(m)
			? Math.min(WINDOW_RANGE[1], Math.max(WINDOW_RANGE[0], Math.round(m)))
			: null;
	return { on, window_min };
}

/** what stands on a check now: her tap outranks what was measured */
export function standing(stamp: SleepStamp | null | undefined): { verdict: SleepVerdict; by: 'her' | 'measured' } | null {
	if (stamp?.hers?.verdict) return { verdict: stamp.hers.verdict, by: 'her' };
	if (stamp?.auto?.verdict) return { verdict: stamp.auto.verdict, by: 'measured' };
	return null;
}

const clock = (s: number | undefined) =>
	typeof s === 'number' && s > 0
		? new Date(s * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
		: '';

/** "asleep at 02:20?" · the question in plain words */
export function guessWords(stamp: SleepStamp | null | undefined): string {
	const at = clock(stamp?.at);
	return at ? `asleep at ${at}?` : 'asleep?';
}

/** "the sleep watcher's guess · 82 % sure" */
export function sureWords(stamp: SleepStamp | null | undefined): string {
	const p = stamp?.p;
	return typeof p === 'number' ? `the sleep watcher's guess · ${Math.round(p * 100)} % sure` : "the sleep watcher's guess";
}

/** what stands, in plain words: "you said right" · "wrong · you wrote 3 min after" */
export function standingWords(stamp: SleepStamp | null | undefined): string {
	const s = standing(stamp);
	if (!s) return '';
	if (s.by === 'her') return `you said ${s.verdict}`;
	const after = stamp?.auto?.after_min;
	return typeof after === 'number' ? `wrong · you wrote ${after} min after` : 'wrong · you were writing';
}

/** a reply just finished (a saved chat of hers): does it carry a check? → its stamp, or null */
export async function askSleep(token: string, chatId: string, messageId: string): Promise<SleepStamp | null> {
	try {
		const res = await fetch(`${WEBUI_API_BASE_URL}/petal/sleep/ask`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json', ...petalAuth(token) },
			body: JSON.stringify({ chat_id: chatId, message_id: messageId })
		});
		if (!res.ok) return null;
		const out = (await res.json()) as { show?: boolean; why?: string; stamp?: SleepStamp };
		if (out.show !== true || !out.stamp?.guess_id) return null;
		console.log('😴 the sleep check asks:', out.why);
		return out.stamp;
	} catch {
		return null;
	}
}

/** her tap: the rig tells the watcher · → {stamp, sent, why} or null when the rig couldn't be reached */
export async function labelSleep(
	token: string,
	chatId: string,
	messageId: string,
	verdict: SleepVerdict
): Promise<{ stamp: SleepStamp; sent: boolean; why?: string } | null> {
	try {
		const res = await fetch(`${WEBUI_API_BASE_URL}/petal/sleep/label`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json', ...petalAuth(token) },
			body: JSON.stringify({ chat_id: chatId, message_id: messageId, verdict })
		});
		if (!res.ok) return null;
		return await res.json();
	} catch {
		return null;
	}
}

export type SleepStatus = {
	on: boolean;
	window_min: number | null;
	watcher: { answers: boolean; why: string | null; window_min: number | null; guess: { said: string; p: number; at: number } | null };
	counts: Record<string, number>;
};

export async function sleepStatus(token: string): Promise<SleepStatus | null> {
	try {
		const res = await fetch(`${WEBUI_API_BASE_URL}/petal/sleep/status`, {
			headers: { Accept: 'application/json', ...petalAuth(token) }
		});
		return res.ok ? await res.json() : null;
	} catch {
		return null;
	}
}
