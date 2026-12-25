// ✂️ A-ECHO · auto-✂️ — a broken reply never stays in the history Petal reads
//
// her echo study (dec 21): 42 of 50 broken replies sat in 3 chats, each one read back by the next turn, so a broken
// mark echoes on. now, when Petal's reply ends with its marks left open (`broken()` by petal-mend), the mended copy is
// made at once, the same copy her ✂️ makes (petal_mend {of, v: 1} on the copy, {copy, v: 1} on the original, proven
// marks-only before anything is written), and it becomes the reply her next message answers. the original stays one
// tap away (← beside it). code is never touched (the mender protects it). her setting `petalMend {auto, off}`:
// on by default · a chat she turns off in the 💗 keeps its replies as they came (`off`: its ids, newest last)
//
//  · only a leaf: a reply she already went on from is history (its children stay where they are)
//  · never a pick's side (her pick decides), a reply that failed, words Petal spoke on her own (🌊), a mend itself,
//    a reply that already has its copy, a reply that ran away (🌀 folded: a copy of a storm is a storm), or a reply
//    past ~120k characters (one collapsed reply must never hold the page)
//  · temporary and shared chats keep their replies as they came (nothing can be saved beside them)

//  · ✂️ A-MEND-b · the copy's stamp also says how many marks it mended (`marks`, petal-mend's mendDiff): the ✂️ by its
//    name tells it, even once the original is gone · copies made now carry v: 2 (MEND_V 2)
//  · ✂️ A-MEND-c · a mend is kept like the rest of a reply's data: its line waits in the reply's ⋯ ("✂️ mended · N",
//    one tap shows what changed) · her 💗 switch `petalMend.show` (off by default) brings back the quiet ✂️ by its name
//    line for watching mends live · stamps, pairs and counts are the same either way

import { isSavedChatId } from '$lib/utils/chatId';
import { marksOnly, mendDiff, mendReply, stampOf, wordsOf, MEND_V } from '$lib/utils/petal-mend';

export type MendRules = { auto: boolean; off: string[]; show: boolean };
export const MEND_DEFAULTS: MendRules = { auto: true, off: [], show: false };
export const MEND_KEEP = 400; // the oldest chats' switches fall away past this many
export const MEND_MAX = 120000; // characters (content + output): past this a reply is never read

export function mendRulesOf(settings: unknown): MendRules {
	const raw = (settings as Record<string, unknown> | null | undefined)?.petalMend;
	const s = raw && typeof raw === 'object' && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {};
	const off = Array.isArray(s.off)
		? [...new Set(s.off.filter((x): x is string => typeof x === 'string' && x.length > 0 && x.length <= 80))]
		: [];
	return { auto: s.auto !== false, off: off.slice(-MEND_KEEP), show: s.show === true };
}

/** her rules with the ✂️ by a mended reply's name shown or kept in its ⋯ (A-MEND-c) */
export const withShow = (rules: MendRules, show: boolean): MendRules => ({ ...rules, show });

/** does this chat mend at once? (her setting on, this chat not switched off) */
export const autoMendOn = (rules: MendRules, chatId: string | null | undefined): boolean =>
	rules.auto && !!chatId && !rules.off.includes(chatId);

/** her rules with one chat switched on or off (newest last, the oldest fall away) */
export function withChat(rules: MendRules, chatId: string, on: boolean): MendRules {
	const off = rules.off.filter((id) => id !== chatId);
	if (!on) off.push(chatId);
	return { ...rules, off: off.slice(-MEND_KEEP) };
}

type Msg = Record<string, any>;
type History = { messages: Record<string, Msg>; currentId?: string | null };

/** ✂️ the copy beside the original (her ✂️ and the auto-✂️ make the same one): the copy carries
 *  petal_mend {of, v: 1}, the original {copy, v: 1} (a new object), and the copy leaves a pick, a fusion, a sleep
 *  check and an in-place edit's first words with the reply it copies · the copy is selected · → the copy
 *  (`textOf`: the page's own reading of message items, getOutputText, for a copy kept in `output`) */
export function mendCopy(
	history: History,
	messageId: string,
	made: { content?: string; output?: unknown[] },
	copyId: string,
	now: number,
	textOf: (output: any) => string
): Msg {
	const message = history.messages[messageId];
	const parentId = message.parentId ?? null;
	const told = mendDiff(wordsOf(message), wordsOf(made), 0); // only its count: what it changed is read again when asked
	const copy: Msg = {
		...message,
		id: copyId,
		parentId,
		childrenIds: [],
		files: undefined,
		annotation: undefined,
		feedbackId: undefined,
		content: made.output !== undefined ? textOf(made.output) : made.content,
		...(made.output !== undefined ? { output: made.output } : {}),
		timestamp: now,
		petal_mend: { of: messageId, v: MEND_V, ...(told.whole ? { marks: told.marks } : {}) },
		petal_pick: undefined,
		petal_pick_end: undefined,
		petal_fusion: undefined,
		petal_sleep: undefined,
		originalContent: undefined
	};
	history.messages[copyId] = copy;
	history.messages[messageId] = { ...message, petal_mend: { copy: copyId, v: MEND_V } };
	history.currentId = copyId;
	if (parentId !== null && history.messages[parentId]) {
		const parent = history.messages[parentId];
		parent.childrenIds = [...(parent.childrenIds ?? []).filter((id: string) => id !== copyId), copyId];
	}
	return copy;
}

export type AutoMendWhy =
	| 'off'
	| 'not a saved chat'
	| 'not a reply'
	| 'not finished'
	| 'failed'
	| 'not a leaf'
	| 'a pick'
	| 'her stream'
	| 'a mend'
	| 'mended already'
	| 'ran away'
	| 'too long'
	| 'whole'
	| 'more than marks';

/** should this reply be mended at once? → {made} (the copy's words, proven marks-only) or {why} (numbers and words
 *  of the rule only: never the reply's own) */
export function autoMendPlan(
	history: History,
	messageId: string,
	opts: { rules: MendRules; chatId: string | null | undefined; runaway?: boolean; writable?: boolean }
): { made: { content?: string; output?: unknown[] } } | { why: AutoMendWhy } {
	if (!autoMendOn(opts.rules, opts.chatId)) return { why: 'off' };
	if (!isSavedChatId(opts.chatId ?? '') || opts.writable === false) return { why: 'not a saved chat' };
	const m = history.messages?.[messageId];
	if (!m || m.role !== 'assistant') return { why: 'not a reply' };
	if (m.done !== true) return { why: 'not finished' };
	if (m.error) return { why: 'failed' };
	if ((m.childrenIds ?? []).length) return { why: 'not a leaf' };
	if (m.petal_pick || m.petal_pick_end) return { why: 'a pick' };
	if (m.petal_stream) return { why: 'her stream' };
	const st = stampOf(m);
	if (st.of) return { why: 'a mend' };
	if (st.copy && history.messages[String(st.copy)]) return { why: 'mended already' };
	if (opts.runaway) return { why: 'ran away' };
	const size = (typeof m.content === 'string' ? m.content.length : 0) + JSON.stringify(m.output ?? '').length;
	if (size >= MEND_MAX) return { why: 'too long' };
	const made = mendReply(m);
	if (!made) return { why: 'whole' };
	const proven =
		marksOnly(wordsOf(m), wordsOf(made)) && (made.content === undefined || marksOnly(m.content, made.content));
	return proven ? { made } : { why: 'more than marks' };
}
