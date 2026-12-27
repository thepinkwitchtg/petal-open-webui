// 🎀 ROW-TIDY (dec 17) · the reply's action row: the everyday actions stay on it, the rarely used ones wait in its
// ⋯ menu (at the row's end, the only thing it adds)
//  · which is which is hers, from the 💗 sheet (the reply's row), kept per device (this browser's own storage, never
//    synced: the phone and the rig differ) · defaults: thumbs, copy, regenerate, read aloud, edit and continue on the
//    row, the rest in ⋯ (replay, what Petal received, fork, set aside, orbit, flag her voice, info, delete, her
//    model's actions, insert into note)
//  · nothing new lands on the row by itself (A57: the heart first, the bar only when she pins): an action this list
//    doesn't know yet waits in ⋯ until she moves it
//  · an action in ⋯ stays in the page (hidden), so its keys keep working (Settings → Shortcuts' copy, her `e`) and
//    the ⋯ menu presses the very same button
//  · a mark on a reply stays in sight: an orbit or a climax on it, or the reply set aside, shows its button on the
//    row whatever her choice (one tap undoes it, as before)
//  · her phone's row never wraps and never hides an action past its edge: what doesn't fit waits in ⋯ too, the
//    least used first (SPILL)
//  · ✂️ A-MEND (dec 22): the mend is drawn only on a reply whose marks are broken, and lives on the row (one tap)
//    until she moves it to ⋯ like any other
//  · ☁️ A-CLOUD-b (dec 26): 📦 her reply's code as one zip, drawn only on a reply with code, in ⋯ until she moves it
import { writable, get } from 'svelte/store';

export type RowPlace = 'row' | 'more';
export type RowAct = { id: string; emoji: string; name: string; row: boolean };

/** every action the row knows, in its own order · `row`: where it lives until she moves it */
export const ROW_ACTS: readonly RowAct[] = [
	{ id: 'note', emoji: '📝', name: 'insert into a note', row: false },
	{ id: 'edit', emoji: '✏️', name: 'edit', row: true },
	{ id: 'mend', emoji: '✂️', name: 'mend the marks', row: true },
	{ id: 'copy', emoji: '📋', name: 'copy', row: true },
	{ id: 'code', emoji: '📦', name: 'code as a zip', row: false }, // ☁️ A-CLOUD-b · only on a reply with code
	{ id: 'aside', emoji: '🖐🏻', name: 'set it aside', row: false },
	{ id: 'read', emoji: '🔈', name: 'read aloud', row: true },
	{ id: 'flag', emoji: '🚩', name: 'flag her voice', row: false },
	{ id: 'orbit', emoji: '✧', name: 'orbit · climax', row: false },
	{ id: 'eyes', emoji: '👁', name: 'what Petal received', row: false },
	{ id: 'replay', emoji: '🔁', name: 'replay on…', row: false },
	{ id: 'info', emoji: 'ℹ️', name: 'generation info', row: false },
	{ id: 'fork', emoji: '🌿', name: 'fork the chat', row: false },
	{ id: 'thumbs', emoji: '👍🏻', name: 'thumbs', row: true },
	{ id: 'continue', emoji: '⏩', name: 'continue', row: true },
	{ id: 'regenerate', emoji: '🔄', name: 'regenerate', row: true },
	{ id: 'actions', emoji: '✨', name: "her model's actions", row: false },
	{ id: 'delete', emoji: '🗑️', name: 'delete', row: false }
];

/** when her phone's row can't hold all she keeps on it: the first of these waits in ⋯ first (thumbs go last) */
export const SPILL: readonly string[] = [
	'note', 'code', 'flag', 'actions', 'delete', 'info', 'fork', 'replay', 'eyes', 'aside', 'orbit', 'continue', 'edit', 'mend',
	'read', 'regenerate', 'copy', 'thumbs'
];

const KEY = 'petal-row-places';
const known = new Set(ROW_ACTS.map((a) => a.id));

/** her places as kept on this device: only the actions the row knows, only `row` or `more` (anything else is let go) */
export function placesOf(raw: string | null): Record<string, RowPlace> {
	if (!raw) return {};
	try {
		const v = JSON.parse(raw);
		if (!v || typeof v !== 'object' || Array.isArray(v)) return {};
		const out: Record<string, RowPlace> = {};
		for (const [k, p] of Object.entries(v)) if (known.has(k) && (p === 'row' || p === 'more')) out[k] = p;
		return out;
	} catch {
		return {};
	}
}

/** where an action lives: her choice, else its default · an action the row doesn't know waits in ⋯ (A57) */
export const placeOf = (id: string, places: Record<string, RowPlace>): RowPlace =>
	places[id] ?? (ROW_ACTS.find((a) => a.id === id)?.row ? 'row' : 'more');

const stored = (): string | null => {
	try {
		return localStorage.getItem(KEY);
	} catch {
		return null;
	}
};

export const rowPlaces = writable<Record<string, RowPlace>>(typeof window === 'undefined' ? {} : placesOf(stored()));

const keep = (next: Record<string, RowPlace>) => {
	rowPlaces.set(next);
	try {
		if (Object.keys(next).length) localStorage.setItem(KEY, JSON.stringify(next));
		else localStorage.removeItem(KEY);
	} catch {}
};

/** move one action to the row or into ⋯ (her default for it is kept as no entry at all) */
export function setPlace(id: string, place: RowPlace): void {
	if (!known.has(id)) return;
	const now = { ...get(rowPlaces) };
	const def: RowPlace = ROW_ACTS.find((a) => a.id === id)?.row ? 'row' : 'more';
	if (place === def) delete now[id];
	else now[id] = place;
	keep(now);
}

/** on the row ↔ in ⋯ · returns where it lives now */
export function togglePlace(id: string): RowPlace {
	const next: RowPlace = placeOf(id, get(rowPlaces)) === 'row' ? 'more' : 'row';
	setPlace(id, next);
	return next;
}

/** every action back where it began */
export function resetPlaces(): void {
	keep({});
}

/** how many live on the row and in ⋯, by her choice (numbers only, for the heart's row) */
export function tallyOf(places: Record<string, RowPlace>): { row: number; more: number } {
	let row = 0;
	for (const a of ROW_ACTS) if (placeOf(a.id, places) === 'row') row++;
	return { row, more: ROW_ACTS.length - row };
}
