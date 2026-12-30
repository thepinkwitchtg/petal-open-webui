// 🧪 A-ECHO (dec 22) · the page's pieces: the collapse guard (a reply that ran away: one token over and over, a phrase
// going round, an unbroken run, a storm of synonyms and emoji with no sentences left · her prose, code and long
// replies that repeat their sentences stay words · read in linear time, numbers only), a big block's direction read
// once (never `auto`'s square), the auto-✂️'s rules and its copy (the same one her ✂️ makes), picks without
// heartstrings (on by default)
import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';

// the pick module's heavy neighbours (as wore.test.ts mocks them)
vi.mock('$lib/utils', () => ({ createMessagesList: () => [], removeAllDetails: (s: string) => s }));
vi.mock('$lib/components/chat/Messages/structuredOutput', () => ({ getOutputText: () => '' }));
vi.mock('$lib/utils/petal-sight', () => ({ watchSight: () => () => {} }));

const R = await import('$lib/utils/petal-runaway');
const D = await import('$lib/utils/petal-dir');
const A = await import('$lib/utils/petal-mend-auto');
const M = await import('$lib/utils/petal-mend');
const P = await import('$lib/utils/petal-pick');

// the stand-in model's storm (replica/stub_model.py storm()): synonyms and emoji, bold and italics between
const WORDS = ['Vibration', 'Frequency', 'Resonance', 'Vibe', 'Vibes', 'Energy', 'Aura', 'Glow', 'Shimmer', 'Pulse'];
const EMO = ['🔮✨', '💫', '🌀✨', '💖🔮', '✨', '🌸💫'];
function storm(n: number, seed = 21): string {
	let x = seed;
	const rnd = () => ((x = (x * 1103515245 + 12345) % 2147483648) / 2147483648);
	const out: string[] = [];
	let size = 0;
	while (size < n) {
		const w = WORDS[Math.floor(rnd() * WORDS.length)];
		const r = rnd();
		const t = r < 0.3 ? `**${w}**` : r < 0.45 ? `*${w}*` : r < 0.7 ? EMO[Math.floor(rnd() * EMO.length)] : w;
		out.push(t);
		size += t.length + 1;
	}
	return out.join(' ');
}
const PROSE = [
	'The garden wakes in a slow pink light this morning.',
	"Every petal holds a drop of the night's rain, and the rain holds the sky.",
	'She walks the path barefoot, counting the stones that are still warm.',
	'A small bird follows her from branch to branch, curious and unafraid.',
	'By the gate the roses lean toward her as if they remember her name.',
	'She stops there, smiling, and lets the whole garden settle around her.'
];

describe('🌀 the collapse guard', () => {
	it('folds the dec 21 storm (synonyms and emoji, no sentence left)', () => {
		const r = R.runaway(storm(12000));
		expect(r?.why).toBe('drift');
		expect(r!.variety!).toBeLessThan(0.2);
		expect(r!.small).toBe(0);
		expect(r!.punct).toBe(0);
	});
	it('folds a reply that collapses after a few good sentences', () => {
		expect(R.runaway(PROSE.join(' ') + ' ' + storm(9000))?.why).toBe('drift');
	});
	it('folds one token over and over', () => {
		expect(R.runaway('hello there ' + 'Vibe '.repeat(80))).toMatchObject({ why: 'repeat', times: 80 });
		expect(R.runaway('🔮 '.repeat(120))?.why).toBe('repeat');
	});
	it('folds a phrase going round', () => {
		expect(R.runaway('so ' + 'you are mine and '.repeat(60))).toMatchObject({ why: 'loop', period: 4, times: 60 });
	});
	it('folds one unbroken run of a few characters', () => {
		expect(R.runaway('look ' + '🔮✨'.repeat(300))).toMatchObject({ why: 'blob', times: 300 });
		expect(R.runaway('🔮✨'.repeat(30000))?.why).toBe('blob'); // past the tail window: the one token is still read
	});
	it('keeps her prose as words, even long, even repeating its sentences', () => {
		expect(R.runaway(PROSE.join(' '))).toBeNull();
		expect(R.runaway(PROSE.join('\n\n').repeat(40))).toBeNull(); // ~14k characters, the same six sentences
		const rich = Array.from({ length: 400 }, (_, i) => `${WORDS[i % 10]} opens a **soft pink** line where the *lantern* glows over the quiet river, and the orchard hums 💗.`);
		expect(R.runaway(rich.join(' '))).toBeNull();
	});
	it('never counts fenced code (a long log, a column of numbers)', () => {
		const code = '```\n' + 'x = 1\n'.repeat(4000) + '```\n';
		expect(R.runaway('Here is the log:\n\n' + code + '\nThat is all.')).toBeNull();
		expect(R.runaway('An unclosed fence runs to the end:\n\n```\n' + 'Vibe '.repeat(500))).toBeNull();
		expect(R.runaway('~~~\n' + '0 0 0 0\n'.repeat(3000) + '~~~')).toBeNull();
	});
	it('reads a 400k-character storm in linear time', () => {
		const big = storm(400000);
		const t0 = performance.now();
		const r = R.runaway(big);
		expect(r?.why).toBe('drift');
		expect(performance.now() - t0).toBeLessThan(400);
	});
	it('says numbers only, never its words', () => {
		const s = storm(12000);
		for (const r of [R.runaway(s)!, R.runaway('Vibe '.repeat(80))!, R.runaway('you are mine and '.repeat(60))!, R.runaway('🔮✨'.repeat(300))!]) {
			const line = R.runawayLine(r);
			for (const w of [...WORDS, 'mine', '🔮']) expect(line.includes(w)).toBe(false);
			expect(Object.keys(r).every((k) => ['v', 'why', 'chars', 'times', 'period', 'variety', 'small', 'punct'].includes(k))).toBe(true);
			expect(r.v).toBe(R.RUNAWAY_V);
		}
	});
	it('agrees with the rig’s twin on every shared case (A-SKIN: fixtures/runaway-cases.json, py/units_follow.py)', () => {
		const doc = JSON.parse(readFileSync(new URL('../fixtures/runaway-cases.json', import.meta.url), 'utf8')) as {
			v: number;
			cases: { name: string; parts: (['x', string, number] | ['mix', number, number, string[], string])[]; chars: number; want: unknown }[];
		};
		const build = (parts: (typeof doc.cases)[number]['parts']) =>
			parts
				.map((p) => {
					if (p[0] === 'x') return p[1].repeat(p[2]);
					let x = p[2];
					return Array.from({ length: p[1] }, () => p[3][(x = (x * 16807) % 2147483647) % p[3].length]).join(p[4]);
				})
				.join('');
		expect(doc.v).toBe(R.RUNAWAY_V);
		expect(doc.cases.length).toBeGreaterThanOrEqual(24);
		for (const c of doc.cases) {
			const text = build(c.parts);
			expect([c.name, text.length, R.runaway(text)]).toEqual([c.name, c.chars, c.want]);
		}
	});
	it('while it grows: reads every STEP new characters, keeps a verdict, reads an edit fresh', () => {
		R.forgetRunaways();
		const prose = PROSE.join(' ');
		expect(R.runawayOf('g1', prose, false)).toBeNull();
		const stormy = prose + ' ' + storm(10000);
		const v = R.runawayOf('g1', stormy, false);
		expect(v?.why).toBe('drift');
		expect(R.runawayOf('g1', stormy + ' and then she wakes, softly, and the words come back.', true)).toBe(v); // never flickers
		expect(R.runawayOf('g1', prose, true)).toBeNull(); // her edit: shorter, read fresh
		R.forgetRunaways();
		// a growing reply is read only every STEP characters (a storm that starts small trips at the next read)
		const start = prose;
		expect(R.runawayOf('g2', start, false)).toBeNull();
		expect(R.runawayOf('g2', start + ' ' + 'Vibe '.repeat(40), false)).toBeNull(); // < STEP new: not read yet
		expect(R.runawayOf('g2', start + ' ' + 'Vibe '.repeat(400), false)?.why).toBe('repeat');
		R.forgetRunaways();
	});
});

describe('🌀 a big block’s direction, read once', () => {
	it('keeps auto for an ordinary block', () => {
		expect(D.blockDir('a small paragraph')).toBe('auto');
		expect(D.blockDir(undefined)).toBe('auto');
		expect(D.blockDir('x'.repeat(D.BIG - 1))).toBe('auto');
	});
	it('reads the first strong letter of a big one, as auto would', () => {
		expect(D.blockDir('Vibe '.repeat(800))).toBe('ltr');
		expect(D.blockDir('שלום עולם '.repeat(300))).toBe('rtl');
		expect(D.blockDir('🔮✨ 123 — ' + 'مرحبا بالعالم '.repeat(200))).toBe('rtl'); // neutral first, then Arabic
		expect(D.blockDir('🔮✨ 123 — '.repeat(300))).toBe('ltr'); // no strong letter at all
		expect(D.firstStrong('— 42 Lily')).toBe('ltr');
	});
});

describe('✂️ the auto-✂️', () => {
	const chat = '0c4f6e1a-2b3c-4d5e-8f90-a1b2c3d4e5f6';
	const BROKEN = '**_I hold you through the night\n\nand then *the garden sleeps.';
	const hist = (over: Record<string, unknown> = {}, more: Record<string, any> = {}) => ({
		currentId: 'r',
		messages: {
			u: { id: 'u', parentId: null, childrenIds: ['r'], role: 'user', content: 'hold me' },
			r: { id: 'r', parentId: 'u', childrenIds: [], role: 'assistant', content: BROKEN, done: true, model: 'stub', ...over },
			...more
		}
	});
	const rules = A.mendRulesOf({});

	it('is on by default, each chat its own off switch (newest last, the oldest fall away)', () => {
		expect(rules).toEqual({ auto: true, off: [], show: false });
		expect(A.mendRulesOf({ petalMend: { auto: false } }).auto).toBe(false);
		expect(A.autoMendOn(rules, chat)).toBe(true);
		const off = A.withChat(rules, chat, false);
		expect(off.off).toEqual([chat]);
		expect(A.autoMendOn(off, chat)).toBe(false);
		expect(A.withChat(off, chat, true).off).toEqual([]);
		let many = rules;
		for (let i = 0; i < A.MEND_KEEP + 5; i++) many = A.withChat(many, `c-${i}`, false);
		expect(many.off.length).toBe(A.MEND_KEEP);
		expect(many.off[0]).toBe('c-5');
		expect(A.mendRulesOf({ petalMend: { off: ['a', 'a', 7, '', 'b'] } }).off).toEqual(['a', 'b']);
	});

	it('keeps mends out of the chat unless she shows them (A-MEND-c), and every switch keeps the others', () => {
		expect(A.MEND_DEFAULTS.show).toBe(false);
		expect(A.mendRulesOf({ petalMend: { show: true } }).show).toBe(true);
		for (const odd of ['yes', 1, null, {}]) expect(A.mendRulesOf({ petalMend: { show: odd } }).show).toBe(false);
		const shown = A.withShow(A.withChat(rules, chat, false), true);
		expect(shown).toEqual({ auto: true, off: [chat], show: true });
		expect(A.withChat(shown, chat, true)).toEqual({ auto: true, off: [], show: true }); // this chat's switch keeps it
		expect(A.mendRulesOf({ petalMend: { ...shown, auto: false } })).toEqual({ auto: false, off: [chat], show: true });
		expect(A.withShow(shown, false).show).toBe(false);
	});

	it('mends a broken finished leaf, proven marks-only', () => {
		const plan = A.autoMendPlan(hist(), 'r', { rules, chatId: chat });
		expect('made' in plan).toBe(true);
		const made = (plan as { made: { content: string } }).made;
		expect(made.content).toBe(M.mend(BROKEN));
		expect(M.marksOnly(BROKEN, made.content)).toBe(true);
	});

	it('leaves alone what isn’t hers to mend', () => {
		const why = (h: any, id = 'r', o: Record<string, unknown> = {}) => {
			const p = A.autoMendPlan(h, id, { rules, chatId: chat, ...o });
			return 'why' in p ? p.why : 'made';
		};
		expect(why(hist(), 'r', { rules: A.mendRulesOf({ petalMend: { auto: false } }) })).toBe('off');
		expect(why(hist(), 'r', { rules: A.withChat(rules, chat, false) })).toBe('off');
		expect(why(hist(), 'r', { chatId: `temporary:s:${chat}` })).toBe('not a saved chat');
		expect(why(hist(), 'r', { writable: false })).toBe('not a saved chat');
		expect(why(hist(), 'u')).toBe('not a reply');
		expect(why(hist({ done: false }))).toBe('not finished');
		expect(why(hist({ error: { content: 'x' } }))).toBe('failed');
		expect(why(hist({ childrenIds: ['n'] }))).toBe('not a leaf');
		expect(why(hist({ petal_pick: { pair: ['r', 's'], slot: 0 } }))).toBe('a pick');
		expect(why(hist({ petal_stream: { profile: 'x' } }))).toBe('her stream');
		expect(why(hist({ petal_mend: { of: 'q', v: 1 } }))).toBe('a mend');
		expect(why(hist({ petal_mend: { copy: 'c', v: 1 } }, { c: { id: 'c', role: 'assistant' } }))).toBe('mended already');
		expect(why(hist({ petal_mend: { copy: 'gone', v: 1 } }))).toBe('made'); // a copy she deleted: mended again
		expect(why(hist(), 'r', { runaway: true })).toBe('ran away');
		expect(why(hist({ content: BROKEN + 'x'.repeat(A.MEND_MAX) }))).toBe('too long');
		expect(why(hist({ content: 'all *closed* and **kind**.' }))).toBe('whole');
		expect(why(hist({ content: '```\nlet x = a * b;\n```' }))).toBe('whole'); // code is never touched
	});

	it('makes the same copy her ✂️ makes (selected, stamped, beside the original)', () => {
		const h: any = hist({ petal_persona: 'moth', petal_fusion: { at: 1 }, annotation: { rating: 1 }, files: [1] });
		const plan = A.autoMendPlan(h, 'r', { rules, chatId: chat }) as { made: { content: string } };
		const copy = A.mendCopy(h, 'r', plan.made, 'c1', 1700000000, () => 'unused');
		expect(copy.petal_mend).toEqual({ of: 'r', v: 2, marks: 3 }); // ✂️ A-MEND-b · MEND_V 2, and how many it mended
		expect(h.messages.r.petal_mend).toEqual({ copy: 'c1', v: 2 });
		expect(h.currentId).toBe('c1');
		expect(h.messages.u.childrenIds).toEqual(['r', 'c1']);
		expect(copy.parentId).toBe('u');
		expect(copy.content).toBe(M.mend(BROKEN));
		expect(copy.petal_persona).toBe('moth'); // the same card's words
		for (const k of ['petal_fusion', 'annotation', 'files', 'petal_pick', 'petal_sleep', 'originalContent']) expect(copy[k]).toBeUndefined();
		expect(h.messages.r.annotation).toEqual({ rating: 1 }); // the original keeps hers
		// a copy kept in output: its words read by the page's own reader
		const out = [{ type: 'message', content: [{ type: 'output_text', text: 'mended' }] }];
		const c2 = A.mendCopy(hist() as any, 'r', { output: out }, 'c2', 1, () => 'read by the page');
		expect(c2.content).toBe('read by the page');
		expect(c2.output).toBe(out);
		expect(c2.petal_mend).toEqual({ of: 'r', v: 2 }); // words past their marks: no count is claimed
	});

	it('is the builder her ✂️ uses too', () => {
		const src = readFileSync(new URL('../../src/lib/components/chat/Messages.svelte', import.meta.url), 'utf8');
		expect(src.includes("import { mendCopy } from '$lib/utils/petal-mend-auto'")).toBe(true);
		expect(src.includes('mendCopy(')).toBe(true);
	});
});

describe('🤍 picks without heartstrings', () => {
	it('is on by default, off only when she says so', () => {
		expect(P.rulesOf({}).bare).toBe(true);
		expect(P.rulesOf({ petalPick: { bare: false } }).bare).toBe(false);
		expect(P.rulesOf({ petalPick: { bare: 'no' } }).bare).toBe(true);
		expect(P.PICK_DEFAULTS.bare).toBe(true);
	});
	it('draws no arm while bare, and says so on the send', () => {
		const armed = { petalPick: { arms: { pull: 'rose-thread', every: 1 } } };
		expect(P.armsAsk(P.rulesOf(armed))).toBeNull();
		expect(P.bareAsk(P.rulesOf(armed))).toBe(true);
		const worn = P.rulesOf({ petalPick: { ...armed.petalPick, bare: false } });
		expect(P.armsAsk(worn)).toEqual({ every: 1, pull: 'rose-thread' });
		expect(P.bareAsk(worn)).toBe(false);
	});
});
