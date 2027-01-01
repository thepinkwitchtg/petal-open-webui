// 🧪 A-LOOP (dec 31) · her loops are a feature (lily: "I need no interruption. when she loops like that its a feature~"):
// nothing folds unless she turns the fold on in 💗 vibes (this device's, kept across reloads), and a storm is still
// drawn so it never holds the page: past RUNAWAY_PLAIN characters, plain text in pieces that stay put as it grows
// (only the last one changes) · the pieces put together are the text exactly, cut after a space or a line's end, never
// inside a character or an emoji's join · stand-in words only
import { readFileSync } from 'node:fs';
import { get } from 'svelte/store';
import { describe, expect, it, vi } from 'vitest';

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');

/** a page's kept things, as a browser keeps them */
const keeper = (start: Record<string, string> = {}) => {
	const m = new Map(Object.entries(start));
	return {
		getItem: (k: string) => (m.has(k) ? m.get(k)! : null),
		setItem: (k: string, v: string) => void m.set(k, String(v)),
		removeItem: (k: string) => void m.delete(k),
		has: (k: string) => m.has(k),
		raw: m
	};
};
const R = await import('$lib/utils/petal-runaway'); // the pieces' rules (the fold's tests import it anew, each its own page)
const fresh = async (kept: ReturnType<typeof keeper>) => {
	vi.resetModules();
	(globalThis as { localStorage?: unknown }).localStorage = kept;
	return await import('$lib/utils/petal-runaway');
};

describe('🌀 her fold', () => {
	it('is off unless she turned it on: a runaway streams as written', async () => {
		const F = await fresh(keeper());
		expect(get(F.foldRunaways)).toBe(false);
	});
	it('is kept on this device across reloads, and only there', async () => {
		const kept = keeper();
		let F = await fresh(kept);
		F.setFoldRunaways(true);
		expect(get(F.foldRunaways)).toBe(true);
		expect(kept.raw.get('petal-runaway-fold')).toBe('on');
		F = await fresh(kept); // the page again
		expect(get(F.foldRunaways)).toBe(true);
		F.setFoldRunaways(false);
		expect(kept.has('petal-runaway-fold')).toBe(false);
		F = await fresh(kept);
		expect(get(F.foldRunaways)).toBe(false);
	});
	it('reads nothing else as on', async () => {
		for (const v of ['1', 'true', 'ON', 'yes']) expect(get((await fresh(keeper({ 'petal-runaway-fold': v }))).foldRunaways)).toBe(false);
	});
	it('is her 💗 vibes switch, worded as hers, and the reply honours it', () => {
		const vibes = read('src/lib/components/chat/MessageInput/PetalVibes.svelte');
		expect(vibes).toContain('fold a reply that runs away');
		expect(vibes).toMatch(/data-petal-runaway-switch/);
		const reply = read('src/lib/components/chat/Messages/ResponseMessage.svelte');
		expect(reply).toMatch(/\$: runawayFolded = !!runawayNow && \$foldRunaways && !runawayOpen;/);
		expect(reply).not.toMatch(/stopAllVoice\(/); // her voice is never stopped for a runaway
		const chat = read('src/lib/components/chat/Chat.svelte');
		expect(chat).not.toMatch(/!\(message\?\.id && runawayOf\(/); // the auto-read plays a runaway too
	});
});

describe('🌀 a storm drawn in pieces', () => {
	const words = ['yours~', 'purr', 'mine', 'always', 'softly'];
	const text = (n: number, seed = 7) => {
		let x = seed;
		const rnd = () => ((x = (x * 1103515245 + 12345) % 2147483648) / 2147483648);
		let s = '';
		while (s.length < n) s += words[Math.floor(rnd() * words.length)] + (rnd() < 0.05 ? '\n' : ' ');
		return s.slice(0, n);
	};

	it('past 30k characters, in pieces of about 2k', () => {
		expect(R.RUNAWAY_PLAIN).toBe(30000);
		expect(R.PLAIN_PIECE).toBe(2048);
		expect(R.plainPieces('a short one')).toEqual(['a short one']);
		expect(R.plainPieces('')).toEqual(['']);
	});
	it('are the text exactly, each no longer than a piece, cut after a space or a line’s end', () => {
		const t = text(120000);
		const p = R.plainPieces(t);
		expect(p.join('')).toBe(t);
		expect(p.length).toBeGreaterThan(58);
		expect(p.length).toBeLessThan(120);
		for (const piece of p.slice(0, -1)) {
			expect(piece.length).toBeLessThanOrEqual(R.PLAIN_PIECE);
			expect(piece.length).toBeGreaterThanOrEqual(R.PLAIN_PIECE / 2);
			expect(piece).toMatch(/[ \n]$/);
		}
	});
	it('stay put as it grows: only the last piece changes', () => {
		const t = text(40000, 3);
		let was: string[] = [];
		for (let n = 1000; n <= t.length; n += 733) {
			const now = R.plainPieces(t.slice(0, n));
			expect(now.slice(0, was.length - 1)).toEqual(was.slice(0, -1));
			was = now;
		}
	});
	it('never cut a character or an emoji’s join, even with no space in sight', () => {
		const purr = '🫶🏻'.repeat(900) + '👩‍❤️‍👩'.repeat(400) + 'é'.normalize('NFD').repeat(600) + '🏳️‍🌈'.repeat(300);
		const p = R.plainPieces(purr, 256);
		expect(p.join('')).toBe(purr);
		expect(p.length).toBeGreaterThan(30);
		for (let k = 1; k < p.length; k++) {
			const first = p[k].charCodeAt(0);
			const cp = p[k].codePointAt(0)!;
			expect(first >= 0xdc00 && first <= 0xdfff, 'a piece never starts inside a character').toBe(false);
			expect(p[k - 1].endsWith('\u200d'), 'nor right after a join').toBe(false);
			expect(cp === 0x200d || (cp >= 0xfe00 && cp <= 0xfe0f) || (cp >= 0x300 && cp <= 0x36f), 'nor with a join').toBe(false);
			expect(cp >= 0x1f3fb && cp <= 0x1f3ff, 'nor with a skin tone, away from its hand').toBe(false);
		}
	});
});
