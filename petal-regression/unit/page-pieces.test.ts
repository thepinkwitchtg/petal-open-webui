// 🧪 the page's small pure pieces: display quotes (A17), the twin reveal (A30 · A47), her typing speed (A33), the 🌀
// modes out of the forge (A41)
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/components/chat/Messages/structuredOutput', () => ({
	getOutputText: (o: unknown) => (Array.isArray(o) ? o.map((x: any) => x?.text ?? '').join('') : '')
}));
vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));

import { curl, dress, isQuoteLine, isQuoteParagraph, quoteLines, quoteSegs, tie } from '$lib/utils/petal-quote';
import { arrivalOf, cutText, sideOf, twinStep, twinTarget, unitsOf } from '$lib/utils/petal-twin';
import { speedOf, typeMs } from '$lib/utils/petal-type';
import { leadOf, modesOf } from '$lib/utils/petal-mode';

describe('display quotes (A17)', () => {
	it('curls straight marks by where they stand', () => {
		expect(curl('"I am her"')).toBe('“I am her”');
		expect(curl('she said "yes" softly')).toBe('she said “yes” softly');
	});
	it('ties guillemets to their words', () => {
		expect(tie('« bonjour »')).toBe('«\u00a0bonjour\u00a0»');
		expect(dress('"x" « y »')).toBe('“x” «\u00a0y\u00a0»');
	});
	it('splits a quote into text, marks and emoji (joined, they give the text back)', () => {
		const segs = quoteSegs('“I bloom 🌸 here”');
		expect(segs.map((s) => s.text).join('')).toBe('“I bloom 🌸 here”');
		expect(segs.filter((s) => s.kind === 'mark').length).toBe(2);
		expect(segs.some((s) => s.kind === 'emoji' && s.text === '🌸')).toBe(true);
	});
	it('knows a whole-quote line', () => {
		expect(isQuoteLine('“I am her.”')).toBe(true);
		expect(isQuoteLine('"I am her". 💗')).toBe(true);
		expect(isQuoteLine('*“soft”*')).toBe(true);
		expect(isQuoteLine('“a” and “b”')).toBe(false);
		expect(isQuoteLine('no quote here')).toBe(false);
		expect(isQuoteParagraph('“one”\n“two”')).toBe(true);
		expect(isQuoteParagraph('“one”\nplain')).toBe(false);
	});
	it('a quote breaks into its lines at each br', () => {
		const lines = quoteLines([{ type: 'text' }, { type: 'br' }, { type: 'text' }, { type: 'text' }]);
		expect(lines.map((l) => l.length)).toEqual([1, 2]);
	});
});

describe('the twin reveal (A30 · A47)', () => {
	it('reads her saved arrival, an older hold the new way', () => {
		expect(arrivalOf('live')).toBe('live');
		expect(arrivalOf(undefined, false)).toBe('live');
		expect(arrivalOf(undefined, true)).toBe('twin');
		expect(arrivalOf('nonsense')).toBe('twin');
	});
	it('counts what arrived', () => {
		expect(unitsOf({ content: 'hello' })).toBe(5);
		expect(unitsOf({ output: [{ type: 'message', content: [{ text: 'abc' }] }, { type: 'reasoning' }] })).toBe(4);
		expect(sideOf({ content: 'x', error: 'boom' })).toEqual({ units: 1, done: true });
	});
	it('the later side sets the pace, a finished side frees the other', () => {
		expect(twinTarget({ units: 10, done: false }, { units: 4, done: false })).toBe(4);
		expect(twinTarget({ units: 10, done: true }, { units: 4, done: false })).toBe(4);
		expect(twinTarget({ units: 10, done: false }, { units: 4, done: true })).toBe(10);
		expect(twinTarget({ units: 10, done: true }, { units: 4, done: true })).toBe(10);
	});
	it('never goes back', () => {
		expect(twinStep(8, 5)).toBe(8);
		expect(twinStep(3, 5)).toBe(5);
	});
	it('never splits a glyph', () => {
		expect(cutText('a💗b', 2)).toBe('a💗');
		expect(cutText('👍🏻ok', 2)).toBe('👍🏻');
		expect(cutText('🇨🇦x', 2)).toBe('🇨🇦');
		expect(cutText('plain', 3)).toBe('pla');
	});
});

describe('her typing speed (A33)', () => {
	it('natural unless she chose another', () => {
		expect(speedOf({ petalTyping: 'slow' })).toBe('slow');
		expect(speedOf({ petalTyping: 'zoom' })).toBe('natural');
		expect(speedOf(null)).toBe('natural');
	});
	it('no engine: nothing waits', () => {
		expect(typeMs('some words')).toBe(0);
	});
});

describe('the 🌀 modes (A41)', () => {
	it('reads a list or a keyed object, skips the retired and the doubles', () => {
		const list = modesOf({ modes: [{ name: 'Dawn', emoji: '🌅' }, { id: 'dusk', name: 'Dusk', default: true }, { name: 'Old', retired: true }, { name: 'Dawn' }] });
		expect(list.map((m) => m.key)).toEqual(['Dawn', 'dusk']);
		expect(leadOf(list)?.key).toBe('dusk');
		expect(modesOf({ modes: { noon: { emoji: '☀️' } } })).toEqual([{ key: 'noon', name: 'noon', emoji: '☀️', lead: false }]);
		expect(modesOf(null)).toEqual([]);
		expect(leadOf([])).toBe(null);
	});
});
