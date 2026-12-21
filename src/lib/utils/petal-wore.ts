// 🍒 A60 · what each reply wore: the pull at its send and who chose it, read from the reply's own stamp
// (`petal_wore`, written once by the rig: utils/petal_pick.py `wore`), never worked out again on the page.
//
// a quiet mark under her name on every reply that carries the stamp (0 included) · its hover says what pulled, how
// much and who chose it (the moment's word · search · filter · none). inside an open pick nothing shows: picks stay
// blind until her 💗, then each side shows its own value and, in its hover, its sibling's.

import { pairOf, wasPicked } from '$lib/utils/petal-pick';

export type Wore = {
	strength?: number | null;
	by?: string;
	string?: string;
	blend?: string;
	strings?: Record<string, number>;
	unread?: string;
};

type Msg = { petal_wore?: unknown; petal_pick?: { pair?: unknown }; annotation?: { petal_pick?: unknown } };
type History = { messages: Record<string, Msg | undefined> };

/** a reply's stamp, as the rig wrote it · null: none (an older reply, a task) */
export function woreOf(m: unknown): Wore | null {
	const w = (m as Msg | null | undefined)?.petal_wore;
	return w && typeof w === 'object' && !Array.isArray(w) ? (w as Wore) : null;
}

/** the strength as she reads it: up to 4 places, no trailing zeros · '?' when the rig couldn't read it */
export function woreValue(w: Wore | null): string {
	const s = w?.strength;
	if (typeof s !== 'number' || !Number.isFinite(s)) return '?';
	return String(Number(s.toFixed(4)) + 0);
}

/** what pulled: the string or blend it wore · 'no pull' when nothing did */
export function woreName(w: Wore | null): string {
	const name = w?.string || w?.blend;
	return typeof name === 'string' && name ? name : 'no pull';
}

/** who chose it, one word as stamped (the moment's word · search · filter · none) */
export const woreBy = (w: Wore | null): string => (typeof w?.by === 'string' && w.by ? w.by : 'none');

const line = (w: Wore) => `${woreName(w)} · ${woreValue(w)} · ${woreBy(w)}`;

/** the hover: what it wore and who chose it · beside it, the other side of her pick (once she picked) */
export function woreTip(w: Wore, beside: Wore | null = null): string {
	return beside ? `${line(w)} — beside it: ${line(beside)}` : line(w);
}

/** the other side's stamp, for a reply of a pick she already chose between (null before her 💗: blind) */
export function besideOf(history: History | null | undefined, id: string): Wore | null {
	if (!history?.messages) return null;
	const pair = pairOf(history as never, id);
	if (!pair) return null;
	const other = history.messages[pair[0] === id ? pair[1] : pair[0]];
	if (!wasPicked(history.messages[id] as never) && !wasPicked(other as never)) return null;
	return woreOf(other);
}
