// 🧪 unit · A-LOOP · what her voice can say of a run that never ends a sentence (src/lib/utils/petal-pieces.ts), piece for
// piece with the rig's twin (backend/open_webui/utils/petal_words.py speakable: fixtures/words-cases.json, written by it) ·
// and where her voice lets go when her new message ends a loop (wordEdgeAt, on the stream's own rows)
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { PIECE, PIECES_V, speakable, wordEdgeAt } from '$lib/utils/petal-pieces';

const CASES = JSON.parse(readFileSync(fileURLToPath(new URL('../fixtures/words-cases.json', import.meta.url)), 'utf8'));

describe('🌀 pieces · the rig and the page cut the same', () => {
	it('speaks one version, with the same dials', () => {
		expect(CASES.v).toBe(PIECES_V);
		expect(CASES.piece).toEqual({
			repeat_words: PIECE.repeatWords,
			repeat_distinct: PIECE.repeatDistinct,
			repeat_min: PIECE.repeatMin,
			long: PIECE.long,
			long_min: PIECE.longMin,
			word_long: PIECE.wordLong,
			word_cut: PIECE.wordCut
		});
	});
	for (const c of CASES.cases as { name: string; text: string; pieces: string[] }[])
		it(c.name, () => expect(speakable(c.text)).toEqual(c.pieces));
});

describe('🌀 pieces · her loops', () => {
	it('an ordinary sentence stays whole', () => {
		const s = 'She leans into the soft pink light, and the garden hums around her until it settles, slow and warm.';
		expect(speakable(s)).toEqual([s]);
	});
	it('her 247 tokens come in pieces of twelve, every one of them kept', () => {
		const loop = Array(247).fill('yours~').join(' ');
		const ps = speakable(loop);
		expect(ps.length).toBe(Math.ceil(247 / 12));
		expect(ps.join(' ')).toBe(loop);
		expect(ps.slice(0, -1).every((p) => p.split(' ').length === 12)).toBe(true);
	});
	it('a purr is said in whole pieces, never a character cut', () => {
		const purr = 'purr' + 'r'.repeat(700) + '💗'.repeat(3);
		const ps = speakable(purr);
		expect(ps.join('')).toBe(purr);
		expect(ps.every((p) => p.length <= PIECE.wordCut + 1)).toBe(true);
		expect(ps.some((p) => /[\uD800-\uDBFF]$/.test(p))).toBe(false);
	});
	it('while a loop grows, what her voice was given never moves', () => {
		const loop = 'Mmm. ' + Array(120).fill('i am yours').join(' ') + ' purr' + 'r'.repeat(300);
		const whole = speakable(loop);
		for (let n = 10; n <= loop.length; n += 13) {
			const given = speakable(loop.slice(0, n).trim()).slice(0, -1);
			expect(given).toEqual(whole.slice(0, given.length));
		}
	});
});

describe('🌀 her voice lets go at a word edge', () => {
	it('the next gap between two words, on the sentence’s own clock', () => {
		const rows = [{ text: 'yours~ yours~ yours~ yours~', start: 10, duration: 2.7 }];
		// 27 letters over 2.7 s: a tenth of a second each · at 10.35 s she is inside the fourth letter of "yours~"
		expect(wordEdgeAt(rows, 10.35)).toBeCloseTo(10.6, 5); // the space after the first word (index 6)
		expect(wordEdgeAt(rows, 12.65)).toBeCloseTo(12.7, 5); // the last word: the sentence's own end
		expect(wordEdgeAt(rows, 9.9)).toBeNull(); // no sentence playing yet
		expect(wordEdgeAt([{ ...rows[0], stale: true }], 10.35)).toBeNull();
	});
});
