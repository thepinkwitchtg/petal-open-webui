import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🖐️ her hands (A59 · A-PICS-b) · what Petal holds, seen and chosen by her, reply by reply
//  · a picture rides until Petal has replied to the message that carried it, then it fades into what she chose: her
//    own note in its place, or nothing (her setting, fading on by default; a pinned chat keeps every picture whole) ·
//    on her message, an eye per picture: forget it now (nothing reaches her: no note, no line), or bring it back ·
//    every picture wears a small mark of what Petal receives right now (whole · her note · nothing), and a tap on it
//    shows the note itself (a note is a picture's own: an older one shared by every picture shows as "shared, not
//    used") · the eye on any message sets it aside from what Petal receives (drafts forgotten, focus kept), the same
//    tap brings it back · no confirm, nothing deleted: only what Petal receives changes
//  · the key `e` on a focused message (click it, then e): its pictures if it holds any, else the message itself ·
//    shift+e: the whole message, always
//  · the rig keeps every tap as a dated event on the chat and stamps what each reply held (utils/petal_pictures.py)
//  · her notes reach her own page only (this chat is hers): nothing here is logged
import { writable, get } from 'svelte/store';
import { WEBUI_API_BASE_URL } from '$lib/constants';
import { isSavedChatId } from '$lib/utils/chatId';

export type HandForm = 'whole' | 'note' | 'none';
/** where a picture's note stands: hers (a note of its own) · shared (only an older answer given to every picture of
 * the message: kept, never used) · missing (she looked, and kept no note of it) · pending (not written yet) */
export type HandSeen = 'hers' | 'shared' | 'missing' | 'pending';
export type HandPicture = {
	pic: string;
	n: number;
	as: HandForm; // what Petal receives right now (the very rules the send runs)
	why: string;
	note: string | null; // her own note of it
	seen?: HandSeen;
	shared?: string | null; // an older answer given to every picture (never used)
};
export type HandMessage = { aside: boolean; pictures: HandPicture[] };
export type Holds = { messages: number; pictures: number; notes: number; aside: number; tokens: number };
export type HandsState = {
	keep: boolean;
	expire: boolean;
	after: number;
	becomes?: 'note' | 'nothing';
	pictures: number;
	noted: number;
	fading: number;
	nothing?: number;
	waiting: number;
	unnoted?: number;
	messages: Record<string, HandMessage>;
	holds: Holds;
	events: number;
};

/** every chat's hands she has opened, by chat id */
export const hands = writable<Record<string, HandsState>>({});

const door = (chatId: string) => `${WEBUI_API_BASE_URL}/petal/hands/chat/${encodeURIComponent(chatId)}`;
const token = () => petalToken() || '';
const inflight = new Map<string, Promise<HandsState | null>>();
const asked = new Map<string, number>(); // when each chat was last read
const timers = new Map<string, ReturnType<typeof setTimeout>>();
const patience = new Map<string, number>(); // re-reads spent on a picture still waiting for her note
const WAITS = [12000, 30000, 75000]; // her notes are written after a reply: a few patient looks, then the next tap or turn

function keep(chatId: string, st: HandsState | null): HandsState | null {
	if (st && typeof st === 'object' && st.messages) {
		hands.update((all) => ({ ...all, [chatId]: st }));
		return st;
	}
	return null;
}

/** this chat's hands from the rig (one read in flight per chat) · null for a temporary chat or any failure */
export async function loadHands(chatId: string | null): Promise<HandsState | null> {
	if (!chatId || !isSavedChatId(chatId) || (!token() && !petalSignedIn())) return null;
	const running = inflight.get(chatId);
	if (running) return running;
	const go = (async () => {
		try {
			const res = await fetch(door(chatId), {
				headers: { Accept: 'application/json', ...petalAuth(token()) }
			});
			return keep(chatId, res.ok ? await res.json() : null);
		} catch {
			return null;
		} finally {
			asked.set(chatId, Date.now());
			inflight.delete(chatId);
		}
	})();
	inflight.set(chatId, go);
	return go;
}

/** read this chat again soon (a new message, a note being written): one read per pause */
export function refreshSoon(chatId: string | null, ms = 1500): void {
	if (!chatId || !isSavedChatId(chatId)) return;
	clearTimeout(timers.get(chatId));
	timers.set(
		chatId,
		setTimeout(() => {
			timers.delete(chatId);
			void loadHands(chatId).then((st) => {
				// a picture still waiting for her note: a few patient looks (her notes are written after a reply)
				const spent = patience.get(chatId) ?? 0;
				if (st && st.waiting > 0 && spent < WAITS.length) {
					patience.set(chatId, spent + 1);
					refreshSoon(chatId, WAITS[spent]);
				} else if (st && st.waiting === 0) patience.delete(chatId);
			});
		}, ms)
	);
}

/** her tap: forget or bring back a picture (`pic`) or a whole message → the new state, or null */
export async function tapHand(
	chatId: string,
	msg: string,
	pic: string | null,
	did: 'forget' | 'bring_back'
): Promise<HandsState | null> {
	if (!isSavedChatId(chatId) || (!token() && !petalSignedIn())) return null;
	try {
		const res = await fetch(door(chatId), {
			method: 'POST',
			headers: { 'Content-Type': 'application/json', Accept: 'application/json', ...petalAuth(token()) },
			body: JSON.stringify({ msg, did, ...(pic ? { pic } : {}) })
		});
		return keep(chatId, res.ok ? await res.json() : null);
	} catch {
		return null;
	}
}

export function messageOf(st: HandsState | null | undefined, msgId: string): HandMessage | null {
	return st?.messages?.[msgId] ?? null;
}

export function pictureOf(st: HandsState | null | undefined, msgId: string, n: number): HandPicture | null {
	return messageOf(st, msgId)?.pictures?.find((p) => p.n === n) ?? null;
}

export function asideOf(st: HandsState | null | undefined, msgId: string): boolean {
	return !!messageOf(st, msgId)?.aside;
}

/** the eye on a message: set it aside, or bring it back */
export async function toggleAside(chatId: string, msgId: string): Promise<HandsState | null> {
	const st = get(hands)[chatId] ?? (await loadHands(chatId));
	return tapHand(chatId, msgId, null, asideOf(st, msgId) ? 'bring_back' : 'forget');
}

/** the eye on a picture: whole → forget it now · resting (her note, or forgotten) → bring it back */
export async function togglePicture(chatId: string, msgId: string, pic: HandPicture): Promise<HandsState | null> {
	return tapHand(chatId, msgId, pic.pic, pic.as === 'whole' ? 'forget' : 'bring_back');
}

/** every picture of one message at once (her key): forget the whole ones, or bring them all back */
export async function togglePictures(chatId: string, msgId: string): Promise<HandsState | null> {
	const st = get(hands)[chatId] ?? (await loadHands(chatId));
	const pics = messageOf(st, msgId)?.pictures ?? [];
	if (!pics.length) return null;
	const anyWhole = pics.some((p) => p.as === 'whole');
	let out: HandsState | null = null;
	for (const p of pics) {
		if (anyWhole ? p.as === 'whole' : p.as !== 'whole') {
			out = (await tapHand(chatId, msgId, p.pic, anyWhole ? 'forget' : 'bring_back')) ?? out;
		}
	}
	return out;
}

/** what Petal holds now, in plain words (the line under the heart's 🖐️ row, whose own name says "what she holds") */
export function holdsLine(st: HandsState | null | undefined, t: (s: string) => string): string {
	const h = st?.holds;
	if (!h) return t('this chat');
	const k = h.tokens >= 1000 ? `${(h.tokens / 1000).toFixed(h.tokens >= 10000 ? 0 : 1)}k` : `${h.tokens}`;
	const parts = [
		`${h.messages} ${h.messages === 1 ? t('message') : t('messages')}`,
		`${h.pictures} ${h.pictures === 1 ? t('picture') : t('pictures')}`
	];
	if (h.notes) parts.push(`${h.notes} ${h.notes === 1 ? t('as her note') : t('as her notes')}`);
	if (h.aside) parts.push(`${h.aside} ${t('set aside')}`);
	parts.push(`~${k} ${t('tokens')}`);
	return parts.join(' · ');
}

/** the mark on every picture: what Petal receives right now, in a word (a message set aside: nothing of it) */
export function markWord(p: HandPicture | null, t: (s: string) => string, aside = false): string {
	if (!p) return '';
	if (aside || p.as === 'none') return t('nothing');
	return p.as === 'note' ? t('her note') : t('whole');
}

export type Tell = { head: string; label: string; note: string | null };

/** a tap on the mark: what Petal receives and why, then the note itself (or why there is none) · plain words */
export function tellOf(p: HandPicture | null, t: (s: string) => string, aside = false): Tell | null {
	if (!p) return null;
	let head: string;
	if (aside) head = t('your message is set aside: nothing of it reaches her');
	else if (p.as === 'note') head = t('her note stands in its place');
	else if (p.as === 'none')
		head = p.why === 'faded' ? t('nothing reaches her: faded pictures become nothing (your setting)') : t('nothing reaches her: its eye is off');
	else
		head =
			({
				newest: t("she sees it whole: she hasn't replied to it yet"),
				riding: t('she sees it whole for a few more of her replies'),
				off: t('she sees it whole: pictures never fade (your setting)'),
				pinned: t('she sees it whole: this chat keeps every picture'),
				back: t('she sees it whole: you brought it back'),
				silent: t('she sees it whole: your in-place words are empty (seen.md)')
			} as Record<string, string>)[p.why] ??
			(p.seen === 'pending' ? t('she sees it whole until her note is written') : t('she sees it whole: it has no note of its own'));
	const seen = p.seen ?? (p.note ? 'hers' : 'pending');
	if (p.note) return { head, label: p.as === 'note' ? t('what she receives') : t('her note of it'), note: p.note };
	if (seen === 'shared') return { head, label: t('shared, not used'), note: p.shared ?? null };
	return { head, label: seen === 'missing' ? t('no note of its own') : t('no note yet'), note: null };
}

type HandArgs = { chatId: string | null; messageId: string; enabled?: boolean; label?: string };

const typing = (el: EventTarget | null) => {
	const n = el as HTMLElement | null;
	return !!n && (n.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(n.tagName) || !!n.closest?.('[contenteditable="true"]'));
};

/** svelte action on a message's own box: focusable by a click, the key `e` (shift+e: the whole message), the aside
 * mark (`data-petal-aside`, worded by `data-petal-aside-label`), and a read when the chat shows a message it doesn't
 * know yet (a new reply, her new message) */
export function petalHand(node: HTMLElement, args: HandArgs) {
	let a = args;
	if (!node.hasAttribute('tabindex')) node.tabIndex = -1;
	const onKey = (e: KeyboardEvent) => {
		if (!a.enabled || !a.chatId || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
		if ((e.key !== 'e' && e.key !== 'E') || typing(e.target)) return;
		e.preventDefault();
		e.stopPropagation();
		const st = get(hands)[a.chatId];
		const pics = messageOf(st, a.messageId)?.pictures ?? [];
		void (e.shiftKey || !pics.length ? toggleAside(a.chatId, a.messageId) : togglePictures(a.chatId, a.messageId));
	};
	const paint = (all: Record<string, HandsState>) => {
		const st = a.enabled && a.chatId ? all[a.chatId] : null;
		if (a.enabled && a.chatId && isSavedChatId(a.chatId) && (!st || !(a.messageId in (st.messages ?? {})))) {
			// unknown here: a fresh message (or a chat not read yet) → read soon; known ones cost nothing
			if (!st) void loadHands(a.chatId);
			else if (!seen.has(a.messageId)) {
				patience.delete(a.chatId); // a new message: her notes get their patient looks again
				refreshSoon(a.chatId);
			}
		}
		seen.add(a.messageId);
		if (asideOf(st, a.messageId)) {
			node.setAttribute('data-petal-aside', 'true');
			node.setAttribute('data-petal-aside-label', a.label ?? 'set aside');
		} else {
			node.removeAttribute('data-petal-aside');
			node.removeAttribute('data-petal-aside-label');
		}
	};
	const seen = new Set<string>();
	node.addEventListener('keydown', onKey);
	const unsub = hands.subscribe(paint);
	return {
		update(next: HandArgs) {
			a = next;
			paint(get(hands));
		},
		destroy() {
			node.removeEventListener('keydown', onKey);
			unsub();
		}
	};
}
