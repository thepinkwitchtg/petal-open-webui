// 🧪 the page's small pure pieces: display quotes (A17), the twin reveal (A30 · A47), her typing speed (A33), the 🌀
// modes out of the forge (A41)
import { readFileSync } from 'node:fs';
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
	// 🧪 A-SKIN (dec 30) · an emoji comes out whole, or it isn't one: a bare ❤ (the gradient cut it to a blob), the flags
	// written with tag letters, joined ones, keycaps · one that asks to be text, and a mark that is no emoji, stay in the ink
	it('takes each emoji whole, a bare heart and a subdivision flag too', () => {
		const scotland = '\u{1F3F4}\u{E0067}\u{E0062}\u{E0073}\u{E0063}\u{E0074}\u{E007F}';
		const wales = '\u{1F3F4}\u{E0067}\u{E0062}\u{E0077}\u{E006C}\u{E0073}\u{E007F}';
		const heart = '\u2764'; // no variation selector, as many a keyboard and a model write it
		for (const e of [heart, `${heart}\uFE0F`, `${heart}\uFE0F\u200D\u{1F525}`, `${heart}\u200D\u{1F525}`, scotland, wales, '\u{1F3F4}\u200D\u2620\uFE0F', '🇨🇦', '1\uFE0F\u20E3', '👍🏻', '💅🏻',
			'👩🏻\u200D❤\uFE0F\u200D💋\u200D👩🏻', '🧜🏻\u200D♀\uFE0F', '\u2600', '\u2601', '\u2702', '\u{1F56F}', '⭐'])
			expect(quoteSegs(`“soft ${e} words”`).filter((s) => s.kind === 'emoji').map((s) => s.text), [...e].map((c) => c.codePointAt(0)?.toString(16)).join(' ')).toEqual([e]);
		expect(quoteSegs(`${scotland}${wales}`).map((s) => s.text)).toEqual([scotland, wales]); // two flags are two
		expect(quoteSegs(`a ${heart}${heart} b`).map((s) => s.text)).toEqual(['a ', heart, heart, ' b']);
		for (const t of [`${heart}\uFE0E`, '✧', '©', '®', '™', '‼', '→', '#', '7'])
			expect(quoteSegs(`soft ${t} words`).some((s) => s.kind === 'emoji'), t).toBe(false);
		// hush draws her quotes in the field with the same rule
		const rule = (src: string) => src.match(/const EMOJI =\s*(\/.+\/gu);/)?.[1];
		const [a, b] = ['src/lib/utils/petal-quote.ts', 'static/static/petal/hush.js'].map((f) => rule(readFileSync(new URL(`../../${f}`, import.meta.url), 'utf8')));
		expect(a).toBeTruthy();
		expect(b).toBe(a);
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
