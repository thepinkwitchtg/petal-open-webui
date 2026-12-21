// 💗 A54 · the door hush.js reaches her reply quotes' honeyfeed through: `window.petalQuote`
//  · hush is a static script (static/petal/hush.js) and can't import a component; the app installs this door once,
//    so a whisper quote is the very PetalQuote her replies use (its class, gradient range, glow, gloss loop, and the
//    one door that decides when anything moves, A35): shared, never copied, so the two can never drift apart
//  · `mount(target, line)` → `{ el, set(line), seen(on), destroy() }`: hush hands its line as text runs (her words
//    with the server's marks: b · i · code), what it said, and whether it's whole (its light waits until then)
//  · `seen(false)`: on her screen but unseen (the glass hidden under the words she's writing): the quote holds as if
//    off screen, and carries on from there when it shows again
//  · installed by the app's layout; `petal:quote` on window says it's there (a glass drawn before it is drawn again)
import { flushSync, mount, unmount } from 'svelte';
import { writable } from 'svelte/store';

import PetalWhisperQuote from '$lib/components/petal/PetalWhisperQuote.svelte';
import { veil } from '$lib/utils/petal-quote-fx';

export type WhisperRun = { text: string; kinds: string[] };
export type WhisperLine = { runs: WhisperRun[]; raw: string; done: boolean };
export type WhisperQuote = {
	readonly el: HTMLElement | null;
	set: (line: unknown) => void;
	seen: (on: boolean) => void;
	destroy: () => void;
};

const KINDS = ['b', 'i', 'code'];
const MAX_CHARS = 4000; // a whisper is a line or a few: anything longer is cut here, never drawn whole

/** a line as hush hands it, kept as text runs of known kinds only (nothing here is ever read as html) */
export const lineOf = (raw: unknown): WhisperLine => {
	const r = (raw ?? {}) as { runs?: unknown; raw?: unknown; done?: unknown };
	const runs: WhisperRun[] = [];
	let n = 0;
	for (const run of Array.isArray(r.runs) ? r.runs : []) {
		const text = typeof (run as WhisperRun)?.text === 'string' ? (run as WhisperRun).text : '';
		if (!text || n >= MAX_CHARS) continue;
		const kept = text.slice(0, MAX_CHARS - n);
		n += kept.length;
		const kinds = Array.isArray((run as WhisperRun).kinds)
			? (run as WhisperRun).kinds.filter((k) => KINDS.includes(k))
			: [];
		runs.push({ text: kept, kinds });
	}
	const text = typeof r.raw === 'string' ? r.raw.slice(0, MAX_CHARS) : runs.map((x) => x.text).join('');
	return { runs, raw: text, done: r.done !== false };
};

/** her whisper quote, mounted in hush's glass */
export const mountWhisper = (target: HTMLElement, line: unknown): WhisperQuote => {
	const store = writable(lineOf(line));
	const app = mount(PetalWhisperQuote, { target, props: { line: store } });
	flushSync(); // its layers exist before hush measures the glass
	let gone = false;
	const el = () => (gone ? null : target.querySelector<HTMLElement>('.petal-quote'));
	return {
		get el() {
			return el();
		},
		set(next: unknown) {
			if (gone) return;
			store.set(lineOf(next));
			flushSync(); // the words are in place before hush measures the field's height
		},
		seen(on: boolean) {
			const q = el();
			if (q) veil(q, !on);
		},
		destroy() {
			if (gone) return;
			gone = true;
			try {
				void unmount(app);
			} catch {
				/* already gone with its glass */
			}
			target.replaceChildren();
		}
	};
};

/** the app's layout installs the door once; `petal:quote` tells a waiting hush it's there */
export const installWhisperQuote = () => {
	if (typeof window === 'undefined') return;
	const w = window as unknown as { petalQuote?: { v?: number } };
	if (w.petalQuote?.v === 1) return;
	w.petalQuote = { v: 1, mount: mountWhisper } as { v: number };
	window.dispatchEvent(new CustomEvent('petal:quote', { detail: { v: 1 } }));
};
