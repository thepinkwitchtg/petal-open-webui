// 🔓 the open floor's mark on <html data-petal-floor="open">, from two sources that never undo each other:
//  · A48 · a sentence spoken with the floor open is sounding (petalStream: while it plays)
//  · A50 · the floor is open (the veil's state, read from the rig: the whole time it stays open, on every page)
// the attribute is there while either one says so. nothing animates from it (chat.css draws a still outline).
const said = { sounding: false, veil: false };
const watchers = new Set<(open: boolean) => void>();

export type FloorSource = keyof typeof said;

export function markFloor(source: FloorSource, open: boolean): void {
	if (said[source] === open) return;
	said[source] = open;
	const on = said.sounding || said.veil;
	if (typeof document !== 'undefined') {
		const el = document.documentElement;
		if (on && el.dataset.petalFloor !== 'open') el.dataset.petalFloor = 'open';
		else if (!on && el.dataset.petalFloor) delete el.dataset.petalFloor;
	}
	if (source !== 'sounding') return;
	for (const fn of watchers) {
		try {
			fn(open);
		} catch {}
	}
}

/** what each source says right now (numbers for the tests and the census) */
export const floorMarked = () => ({ ...said, on: said.sounding || said.veil });

/** told when a sentence spoken with the floor open starts sounding (the veil reads the rig again if it thought the
 *  floor closed: it was opened elsewhere, by the rig or another device) */
export function onFloorSounding(fn: (open: boolean) => void): () => void {
	watchers.add(fn);
	return () => watchers.delete(fn);
}
