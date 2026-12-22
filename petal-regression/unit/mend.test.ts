// 🧪 A-MEND (dec 22) · the page's mender against the ledger's law: the 44 shared cases (a byte-for-byte copy of the
// ledger's, sha12 7da220a79c43), 240 parity texts whose expectations the ledger's own mender wrote, the strict proof,
// and what a reply's ✂️ reads and writes (message items one by one, <details> blocks untouched, the stamp's rules)
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const M = await import('$lib/utils/petal-mend');
const here = (f: string) => new URL(`../fixtures/${f}`, import.meta.url);
const raw = readFileSync(here('mend-cases.json'));
const shared = JSON.parse(raw.toString('utf8')) as {
	v: number;
	law: string;
	cases: { name: string; in: string; out: string; why?: string }[];
};
const parity = JSON.parse(readFileSync(here('mend-parity.json'), 'utf8')) as {
	from: string;
	texts: { in: string; out: string; broken: boolean; marks_only: boolean; again: string }[];
};

describe('the shared cases', () => {
	it('are the ledger’s own file, byte for byte', () => {
		expect(createHash('sha256').update(raw).digest('hex').slice(0, 12)).toBe('7da220a79c43');
		expect(shared.v).toBe(1);
		expect(shared.cases).toHaveLength(44);
		expect(new Set(shared.cases.map((c) => c.name)).size).toBe(44);
		expect(shared.law.startsWith('only * _')).toBe(true);
		expect(M.MEND_V).toBe(1);
	});

	for (const c of shared.cases)
		it(`mends ${c.name}`, () => {
			const got = M.mend(c.in);
			expect(got).toBe(c.out);
			expect(M.mend(got)).toBe(got); // mending twice changes nothing
			expect(M.broken(c.in)).toBe(c.in !== c.out);
			if (c.in !== c.out) {
				expect(M.marksOnly(c.in, got)).toBe(true); // only marks moved
				const a = new Set([...c.in]);
				const b = new Set([...got]);
				const changed = [...a].filter((ch) => !b.has(ch)).concat([...b].filter((ch) => !a.has(ch)));
				expect(changed.every((ch) => ch === '*' || ch === '_')).toBe(true);
			}
		});
});

describe('parity with the ledger’s mender', () => {
	// (random texts are not all mended in one pass: `again` is what the ledger's mender makes of its own mend)
	it('agrees on all 240 texts (the mend, broken, the proof, mending again)', () => {
		expect(parity.from).toContain('7da220a79c43');
		expect(parity.texts).toHaveLength(240);
		const off = parity.texts.filter((t) => {
			const m = M.mend(t.in);
			return (
				m !== t.out || M.broken(t.in) !== t.broken || M.marksOnly(t.in, m) !== t.marks_only || M.mend(m) !== t.again
			);
		});
		expect(off.map((t) => t.in)).toEqual([]);
	});
});

describe('the proof', () => {
	const BROKEN = '**_I keep you close_** and **_hold you through the night';
	const MENDED = '**_I keep you close_** and **_hold you through the night_**';
	it('is strict: only emphasis marks may differ', () => {
		expect(M.mend(BROKEN)).toBe(MENDED);
		expect(M.marksOnly(BROKEN, MENDED)).toBe(true);
		expect(M.marksOnly(BROKEN, BROKEN)).toBe(false); // no change is no mend
		expect(M.marksOnly(BROKEN, MENDED + ' ✨')).toBe(false); // a word added is taught too: not a mend
		expect(M.marksOnly('**hello**', '**hi**')).toBe(false);
		expect(M.marksOnly('* item', 'item')).toBe(false); // a bullet is not a mark
		expect(M.marksOnly('`a*b`', '`ab`')).toBe(false); // code is never touched
		expect(M.marksOnly('see https://x.com/a_b', 'see https://x.com/ab')).toBe(false);
		expect(M.marksOnly('she is **here', 'she is here')).toBe(true); // a hand may drop instead of close
		expect(M.marksOnly(null, 'x')).toBe(false);
	});

	it('reads an emoji beside a mark whole (no half of it taken for punctuation)', () => {
		expect(M.mend('🎀*soft')).toBe('🎀*soft*');
		expect(M.mend('**held 💗')).toBe('**held 💗**');
		expect(M.broken('*held* 💗')).toBe(false);
	});
});

describe('a reply’s ✂️', () => {
	const item = (text: string) => ({ type: 'message', role: 'assistant', content: [{ type: 'output_text', text }] });

	it('mends message items one by one and leaves the rest of the output as it was', () => {
		const thinking = { type: 'reasoning', content: [{ type: 'reasoning_text', text: 'a *stray' }] };
		const output = [thinking, item('she **holds you'), { type: 'function_call', name: 'x' }, item('*soft* and calm')];
		const made = M.mendReply({ content: 'she **holds you\n*soft* and calm', output });
		expect(made?.content).toBeUndefined();
		expect(made?.output?.[0]).toBe(thinking); // her thinking is not her words: untouched
		expect(made?.output?.[1]).toEqual(item('she **holds you**'));
		expect(made?.output?.[2]).toBe(output[2]);
		expect(made?.output?.[3]).toBe(output[3]); // nothing broken there: the very same item
		expect(M.wordsOf(made ?? {})).toBe('she **holds you**\n*soft* and calm');
		expect(M.marksOnly(M.wordsOf({ output }), M.wordsOf(made ?? {}))).toBe(true);
	});

	it('mends the content around its <details> blocks, which stay byte for byte', () => {
		const think = '<details type="reasoning" done="true">\n<summary>Thought</summary>\n> a **half\n</details>';
		const content = `${think}\nshe **holds you`;
		const made = M.mendReply({ content });
		expect(made).toEqual({ content: `${think}\nshe **holds you**` });
		expect(M.wordsOf({ content })).toBe('\nshe **holds you');
		expect(M.marksOnly(content, made?.content)).toBe(true);
	});

	it('has nothing to do on whole words', () => {
		expect(M.mendReply({ content: '**held** and _soft_' })).toBeNull();
		expect(M.mendReply({ content: 'no marks at all' })).toBeNull();
		expect(M.mendReply({ output: [item('*fine*')] })).toBeNull();
		expect(M.mendReply(null)).toBeNull();
	});

	it('is offered once: never on a mend, never while its copy is still beside it', () => {
		const broken = { content: 'she **holds you' };
		expect(M.mendable(broken)).toBe(true);
		expect(M.mendable({ content: '**whole**' })).toBe(false);
		expect(M.mendable({ ...broken, petal_mend: { of: 'a1', v: 1 } } as never)).toBe(false);
		const original = { ...broken, petal_mend: { copy: 'a1m', v: 1 } } as never;
		expect(M.mendable(original, (id) => id === 'a1m')).toBe(false);
		expect(M.mendable(original, () => false)).toBe(true); // she deleted the copy: the ✂️ comes back
		expect(M.stampOf({ petal_mend: [1] })).toEqual({});
		expect(M.stampOf(undefined)).toEqual({});
	});
});
