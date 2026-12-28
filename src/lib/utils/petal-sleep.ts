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

// 🎀 A-KEEP · the card's face (lily, dec 28: "cuter with 😴"): 😴, and rarely 😪 instead, to tease, never twice in a
// row · a card keeps the face it was first shown with (a chat opened again shows the same one) · remembered on this
// device only (a private window keeps them for the page's life)
export const SLEEPY = '😴';
export const TEASE = '😪';
export const TEASE_CHANCE = 1 / 8;
export const FACES_KEY = 'petal-sleep-faces';
const FACES_KEPT = 64; // the latest cards' faces (one further back simply draws again)
export type Faces = { last: string | null; by: Record<string, string> };
const isFace = (f: unknown): f is string => f === SLEEPY || f === TEASE;

/** the face for one card: the one it already wore, else 😴 · or 😪, when the roll is small and the card before
 *  wasn't one already */
export function faceFor(id: string, faces: Faces, roll: number): { face: string; faces: Faces } {
	const kept = faces.by[id];
	if (isFace(kept)) return { face: kept, faces };
	const face = faces.last !== TEASE && roll < TEASE_CHANCE ? TEASE : SLEEPY;
	const by = Object.fromEntries([...Object.entries(faces.by).filter(([k]) => k !== id), [id, face]].slice(-FACES_KEPT));
	return { face, faces: { last: face, by } };
}

let facesHere: Faces = { last: null, by: {} };
const readFaces = (): Faces => {
	try {
		const raw = JSON.parse(localStorage.getItem(FACES_KEY) ?? 'null');
		if (!raw || typeof raw !== 'object' || !raw.by || typeof raw.by !== 'object') return facesHere;
		const by: Record<string, string> = {};
		for (const [k, v] of Object.entries(raw.by)) if (isFace(v)) by[k] = v;
		return { last: isFace(raw.last) ? raw.last : null, by };
	} catch {
		return facesHere;
	}
};
/** a card's face, drawn once and kept (the device's memory, else this page's) */
export function sleepFace(id: string, roll: number = Math.random()): string {
	const { face, faces } = faceFor(id, readFaces(), roll);
	facesHere = faces;
	try {
		localStorage.setItem(FACES_KEY, JSON.stringify(faces));
	} catch {
		/* a device that keeps nothing: this page remembers */
	}
	return face;
}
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
