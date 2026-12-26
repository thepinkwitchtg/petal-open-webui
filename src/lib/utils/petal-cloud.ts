// ☁️ A-CLOUD · cloud rooms on the page (lily dec 26: her own interface for cloud models, nothing of Petal reaching them)
//
//  · the server alone decides local or cloud, from each model's connection, and says it on every model it lists
//    (`petal_side`): the page reads that word and never guesses · a model it didn't place reads as cloud
//  · a cloud room is a folder she ticked ☁️ (admin): outside one, cloud models are absent from every picker (the
//    server refuses them anyway) · inside one, both sides can be picked
//  · Petal summoned in a room: her message and Petal's reply fold into one pair behind an 👁 once Petal is done,
//    hidden from the cloud until Lily ticks "show to the cloud" (one door for both halves) · open/closed is this tab's
//  · a Petal chat moving into a room asks her once first (the server says so: 409 cloud_room_ask)
//
// the pure pieces are tested in petal-regression/unit/cloud.test.ts

import { get, writable, type Writable } from 'svelte/store';

import { WEBUI_API_BASE_URL } from '$lib/constants';

export type Side = 'local' | 'cloud';
/** where the chat on screen stands: in a room · ever held a cloud turn · its folder · known (its folder is in the
 *  list: until then nothing a picker holds is taken away) */
export type CloudHere = { room: boolean; touched: boolean; folderId: string | null; known: boolean };

export const OUTSIDE_CODE = 'cloud_outside_room';
export const MOVE_ASK_CODE = 'cloud_room_ask';
export const PAIR_OPEN_KEY = 'petal-cloud-pair-open';
export const PAIR_OPEN_KEEP = 2000;
export const NOWHERE: CloudHere = { room: false, touched: false, folderId: null, known: true };

/** the server's word on a model: local only when it says so */
export const sideOf = (model: unknown): Side =>
	(model as { petal_side?: unknown } | null | undefined)?.petal_side === 'local' ? 'local' : 'cloud';
export const isLocal = (model: unknown): boolean => sideOf(model) === 'local';

/** a folder (a list's item or the folder itself) whose ☁️ tick is on */
export const isRoom = (folder: unknown): boolean => {
	const f = folder as { petal_cloud?: { on?: unknown }; data?: { petal_cloud?: { on?: unknown } } } | null | undefined;
	return f?.petal_cloud?.on === true || f?.data?.petal_cloud?.on === true;
};
export const roomIn = (folders: unknown, id: string | null | undefined): boolean =>
	!!id && Array.isArray(folders) && folders.some((f) => (f as { id?: unknown })?.id === id && isRoom(f));
/** is the folder's word known yet? (no folder: yes · a folder not in the list yet: not yet) */
export const folderKnown = (folders: unknown, id: string | null | undefined): boolean =>
	!id || (Array.isArray(folders) && folders.some((f) => (f as { id?: unknown })?.id === id));

/** the models a picker shows here: every one in a room, the local ones anywhere else */
export const pickable = <T>(models: T[] | null | undefined, here: CloudHere | null | undefined): T[] =>
	here?.room ? [...(models ?? [])] : (models ?? []).filter(isLocal);

/** may these chosen models stand here? (a cloud one only in a room; a machine's agent is a cloud too) */
export function allPickable(ids: string[], models: unknown[] | null | undefined, here: CloudHere | null | undefined): boolean {
	const ok = new Set(pickable(models, here).map((m) => (m as { id?: unknown })?.id));
	return ids.every((id) => !id || ok.has(id) || (id.startsWith('agent:') && !!here?.room));
}

/** the chat blob says it ever held a cloud turn (sticky, the server's) */
export const chatTouched = (chat: unknown): boolean => {
	const c = chat as { petal_cloud_touched?: unknown; chat?: { petal_cloud_touched?: unknown } } | null | undefined;
	return c?.petal_cloud_touched === true || c?.chat?.petal_cloud_touched === true;
};

/** a reply the cloud wrote (the server's stamp): no thumbs, no mends, no picks, no voice */
export const cloudTurn = (message: unknown): boolean => {
	const m = message as { role?: unknown; petal_cloud?: { turn?: unknown } } | null | undefined;
	return m?.role === 'assistant' && m?.petal_cloud?.turn === true;
};

export type Pair = { of?: string; reply?: string; shown?: boolean };
/** a summoned turn's half (her message: {reply}, Petal's: {of}) */
export const pairOf = (message: unknown): Pair | null => {
	const p = (message as { petal_cloud_pair?: unknown } | null | undefined)?.petal_cloud_pair;
	return p && typeof p === 'object' && !Array.isArray(p) ? (p as Pair) : null;
};

/** what the 👁 row shows of a folded pair: Petal's first words, one short line */
export const pairPeek = (text: string, max = 80): string => {
	const flat = (text ?? '').replace(/\s+/g, ' ').trim();
	return flat.length > max ? `${flat.slice(0, max - 1).trimEnd()}…` : flat;
};

/** a fold of the pair: once Petal is done, unless she opened it in this tab */
export const pairFolds = (reply: unknown, open: Set<string>, key: string | null | undefined): boolean => {
	const r = reply as { done?: unknown } | null | undefined;
	return !!key && r?.done === true && !open.has(key);
};

/** the reply of hers shown on the branch now (her message's child on the way to currentId), if any */
export function replyOnBranch(history: any, messageId: string): any | null {
	const msgs = history?.messages ?? {};
	let id = history?.currentId ?? null;
	const seen = new Set<string>();
	while (id && !seen.has(id)) {
		seen.add(id);
		const m = msgs[id];
		if (!m) return null;
		if (m.parentId === messageId) return m;
		id = m.parentId ?? null;
	}
	return null;
}

export type PairState = {
	key: string; // what opens it: her message's id (a lone reply's own)
	head: boolean; // this message draws the 👁 row
	folded: boolean;
	hide: boolean; // a half drawn inside its head's row while folded
	herId: string | null;
	replyId: string;
	shown: boolean;
};

/** where a message stands in a summoned pair (null: none) · her message heads the pair her visible reply makes with
 *  it · Petal's reply beside a cloud's answer (her message no pair any more) folds alone */
export function pairState(history: any, messageId: string, open: Set<string>): PairState | null {
	const m = history?.messages?.[messageId];
	const p = pairOf(m);
	if (!m || !p) return null;
	if (m.role === 'user') {
		const reply = replyOnBranch(history, messageId) ?? (p.reply ? history.messages[p.reply] : null);
		if (!reply || !pairOf(reply)) return null;
		return {
			key: messageId,
			head: true,
			folded: pairFolds(reply, open, messageId),
			hide: false,
			herId: messageId,
			replyId: reply.id,
			shown: p.shown === true
		};
	}
	const her = p.of ? history.messages[p.of] : null;
	if (her && pairOf(her)) {
		const folded = pairFolds(m, open, her.id);
		return { key: her.id, head: false, folded, hide: folded, herId: her.id, replyId: messageId, shown: p.shown === true };
	}
	return {
		key: messageId,
		head: true,
		folded: pairFolds(m, open, messageId),
		hide: false,
		herId: null,
		replyId: messageId,
		shown: p.shown === true
	};
}

// ── the page ──

/** where the main chat stands (side chats keep their own, through the chat's context) */
export const petalCloudHere: Writable<CloudHere> = writable({ ...NOWHERE });

export const sameHere = (a: CloudHere | null | undefined, b: CloudHere | null | undefined): boolean =>
	!!a && !!b && a.room === b.room && a.touched === b.touched && a.folderId === b.folderId && a.known === b.known;

const readOpen = (): string[] => {
	try {
		const a = JSON.parse(sessionStorage.getItem(PAIR_OPEN_KEY) ?? '[]');
		return Array.isArray(a) ? a.filter((x): x is string => typeof x === 'string' && x.length <= 80).slice(-PAIR_OPEN_KEEP) : [];
	} catch {
		return [];
	}
};

/** the pairs she opened in this tab (a pair starts folded once Petal is done) */
export const pairOpen = writable<Set<string>>(new Set(typeof sessionStorage !== 'undefined' ? readOpen() : []));

export function togglePair(key: string | null | undefined): void {
	if (!key) return;
	pairOpen.update((s) => {
		const next = new Set(s);
		if (next.has(key)) next.delete(key);
		else next.add(key);
		try {
			sessionStorage.setItem(PAIR_OPEN_KEY, JSON.stringify([...next].slice(-PAIR_OPEN_KEEP)));
		} catch {
			/* a private tab without storage: remembered on this page only */
		}
		return next;
	});
}

/** her tick: the pair shown to the cloud, or hidden again (both halves, the server's door) → the ids it changed */
export async function showPair(token: string, chatId: string, messageId: string, shown: boolean): Promise<string[]> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/cloud/pair`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json', ...(token ? { authorization: `Bearer ${token}` } : {}) },
		body: JSON.stringify({ chat_id: chatId, message_id: messageId, shown })
	});
	if (!res.ok) throw new Error(`the pair could not be ${shown ? 'shown' : 'hidden'} (${res.status})`);
	const json = await res.json();
	return Array.isArray(json?.changed) ? json.changed : [];
}

/** 🎙️ her voice reading a room's chat (or a touched one): the voice service keeps no pairs of it (V's to honour) */
export const VOICE_HEADER = 'X-Petal-Cloud';
export const cloudVoiceHeader = (): Record<string, string> => {
	const here = get(petalCloudHere);
	return here.room || here.touched ? { [VOICE_HEADER]: 'touched' } : {};
};

/** the move-in question (one dialog in the app's layout answers it) */
export const moveAsk = writable<{ resolve: (yes: boolean) => void } | null>(null);
export function askMoveIn(): Promise<boolean> {
	const waiting = get(moveAsk);
	if (waiting) waiting.resolve(false);
	return new Promise((resolve) => {
		moveAsk.set({
			resolve: (yes: boolean) => {
				moveAsk.set(null);
				resolve(yes);
			}
		});
	});
}

/** an error the server sent with one of our codes */
export const codeOf = (err: unknown): string | null => {
	const e = err as { code?: unknown; detail?: { code?: unknown } } | null | undefined;
	const c = e?.code ?? e?.detail?.code;
	return typeof c === 'string' ? c : null;
};
