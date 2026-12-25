// 🧪 A-MEND (dec 22) · A-MEND-b (dec 24) · the page's mender against the law: the 62 shared cases of MEND_V 2 (written
// here this time, the ledger adopts them byte for byte, sha12 789c553bc91d · v1's 44 inside, one changed), the 240 parity
// texts the ledger's v1 mender wrote (still passed by mend(text, 1)), voice tags never touched, the strict proof, what a
// reply's ✂️ reads and writes (message items one by one, <details> blocks untouched, the stamp's rules), and what the
// ✂️ by a mended reply's name tells (its count, what was there and what is now: linear, timed on a 30k-character reply)
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const M = await import('$lib/utils/petal-mend');
const T = await import('$lib/utils/petal-voice-tags');
const here = (f: string) => new URL(`../fixtures/${f}`, import.meta.url);
const raw = readFileSync(here('mend-cases.json'));
const shared = JSON.parse(raw.toString('utf8')) as {
	v: number;
	law: string;
	voice_tags: { from: string; outside: string; tag: string; partial: string; how: string };
	cases: { name: string; in: string; out: string; why?: string }[];
};
const parity = JSON.parse(readFileSync(here('mend-parity.json'), 'utf8')) as {
	from: string;
	texts: { in: string; out: string; broken: boolean; marks_only: boolean; again: string }[];
};
const tagsOf = (s: string) => T.voiceTagSpans(s).map(([a, b]) => s.slice(a, b));

describe('the shared cases (MEND_V 2)', () => {
	it('are the file the ledger adopts, byte for byte', () => {
		expect(createHash('sha256').update(raw).digest('hex').slice(0, 12)).toBe('789c553bc91d');
		expect(shared.v).toBe(2);
		expect(shared.cases).toHaveLength(62);
		expect(new Set(shared.cases.map((c) => c.name)).size).toBe(62);
		expect(shared.law.startsWith('only * _')).toBe(true);
		expect(M.MEND_V).toBe(2);
		// the tag grammar the ledger reads them with is the page's own, written out
		expect(shared.voice_tags.tag.startsWith('<(/')).toBe(true);
		expect(shared.voice_tags.outside).toBe('(```[\\s\\S]*?```|`[\\s\\S]*?`)');
	});

	for (const c of shared.cases)
		it(`mends ${c.name}`, () => {
			const got = M.mend(c.in);
			expect(got).toBe(c.out);
			expect(M.mend(got)).toBe(got); // mending twice changes nothing
			expect(M.broken(c.in)).toBe(c.in !== c.out);
			expect(tagsOf(got)).toEqual(tagsOf(c.in)); // every voice tag kept as written, in its order
			if (c.in !== c.out) {
				expect(M.marksOnly(c.in, got)).toBe(true); // only marks moved
				const a = new Set([...c.in]);
				const b = new Set([...got]);
				const changed = [...a].filter((ch) => !b.has(ch)).concat([...b].filter((ch) => !a.has(ch)));
				expect(changed.every((ch) => ch === '*' || ch === '_')).toBe(true);
			}
		});

	it('keeps v1 whole in all 44 of its cases but the one v2 changed (a lone ** mid-line)', () => {
		const v1only = shared.cases.slice(0, 44);
		const off = v1only.filter((c) => M.mend(c.in, 1) !== c.out).map((c) => c.name);
		expect(off).toEqual(['spaced_double_dropped']);
		expect(M.mend('a ** b', 1)).toBe('a ** b');
	});
});

describe('parity with the ledger’s v1 mender', () => {
	// (random texts are not all mended in one pass: `again` is what the ledger's mender makes of its own mend)
	it('mend(text, 1) agrees on all 240 texts (the mend, broken, the proof, mending again)', () => {
		expect(parity.from).toContain('7da220a79c43');
		expect(parity.texts).toHaveLength(240);
		const off = parity.texts.filter((t) => {
			const m = M.mend(t.in, 1);
			return (
				m !== t.out ||
				(M.mend(t.in, 1) !== t.in) !== t.broken ||
				M.marksOnly(t.in, m) !== t.marks_only ||
				M.mend(m, 1) !== t.again
			);
		});
		expect(off.map((t) => t.in)).toEqual([]);
	});

	it('v2 parts from v1 only by dropping a lone run of two or three', () => {
		let parted = 0;
		for (const t of parity.texts) {
			const one = M.mend(t.in, 1);
			const two = M.mend(t.in);
			if (one === two) continue;
			parted++;
			const d = M.mendDiff(one, two);
			expect(d.whole).toBe(true);
			for (const ch of d.changes) {
				expect(ch.now.some((p) => p.k)).toBe(false); // nothing put in
				for (const p of ch.was.filter((x) => x.k)) expect(p.t).toMatch(/^(\*{2,3}|_{2,3})$/);
			}
		}
		expect(parted).toBeGreaterThan(0);
	});
});

// ── voice tags are invisible ────────────────────────────────────────────────────────────────────────────────────
const VOICES = ['<voice name="nova">', '</voice>', '<VOICE quick>', '</VOICE>', "<voice name='a_b'>", '<voice name="x"/>'];
const BITS = ['soft', 'hold', ' ', ' ', '\n', '\n\n', '*', '**', '_', '__', '***', 'é', '💗', '. ', '`c*d`', '- ', '2 * 3'];
function fuzz(seed: number, n: number): string {
	let s = seed >>> 0;
	const next = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32);
	let out = '';
	for (let k = 0; k < n; k++) out += next() < 0.18 ? VOICES[Math.floor(next() * VOICES.length)] : BITS[Math.floor(next() * BITS.length)];
	return next() < 0.2 ? out + '<voi' : out;
}

describe('voice tags, invisible to the mender', () => {
	it('the dec 24 shapes: no ****, no literal ** left', () => {
		const reply =
			'<voice name="nova">She hums the low line **</voice>\n\n' +
			'<voice name="quick">Then a stray ** in the middle, and **_hold me close</voice>\n\nand a stray ** </voice>';
		const got = M.mend(reply);
		expect(got).toBe(
			'<voice name="nova">She hums the low line </voice>\n\n' +
				'<voice name="quick">Then a stray  in the middle, and **_hold me close_**</voice>\n\nand a stray  </voice>'
		);
		expect(T.voiceShown(got)).not.toMatch(/\*\*\*\*|\*\* /);
		// v1, for the record: the stray closed around the tag (shown as ****) and the spaced ones left as words
		expect(T.voiceShown(M.mend('she hums low **</voice>', 1))).toBe('she hums low ****');
	});

	it('marks are judged as if the tags weren’t there, and every tag stays where it was (fuzz)', () => {
		for (let seed = 1; seed <= 400; seed++) {
			const t = fuzz(seed, 24);
			const got = M.mend(t);
			expect(tagsOf(got)).toEqual(tagsOf(t));
			expect(T.voiceShown(got)).toBe(M.mend(T.voiceShown(t))); // the page shows the mend of what it shows
			expect(got.replace(/[*_]/g, '')).toBe(t.replace(/[*_]/g, '')); // only * and _ ever change
		}
	});

	it('a mark closed where a tag sits goes before it: never one put right after a tag (fuzz)', () => {
		// a tag with no mark right after it never gets one: a mark put in lands right after the character it follows in
		// her words as shown, so before any tag there (marks after an author's own mark there may grow: that's her mark's)
		const after = (s: string) => T.voiceTagSpans(s).map(([, b]) => /^[*_]*/.exec(s.slice(b))![0].length);
		let bare = 0;
		for (let seed = 1; seed <= 400; seed++) {
			const t = fuzz(seed, 24);
			const was = after(t);
			const now = after(M.mend(t));
			expect(now.length).toBe(was.length);
			now.forEach((n, k) => {
				if (was[k] === 0) {
					bare++;
					expect(n).toBe(0);
				}
			});
		}
		expect(bare).toBeGreaterThan(500);
		expect(M.mend('<voice name="nova">**_hold me close</voice>')).toBe('<voice name="nova">**_hold me close_**</voice>');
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
		expect(M.stampOf({ petal_mend: { of: 'a1', v: 2, marks: 3 } })).toEqual({ of: 'a1', v: 2, marks: 3 });
	});
});

// ── ✂️ A-MEND-b · what the ✂️ by a mended reply's name tells ──────────────────────────────────────────────────────
const text = (pieces: { t: string; k?: string }[]) => pieces.map((p) => p.t).join('');
const lit = (pieces: { t: string; k?: string }[]) => pieces.filter((p) => p.k).map((p) => `${p.k}:${p.t}`);

describe('what a mend changed', () => {
	it('counts a mark as a run put in or taken out at one place (** is one, _** two)', () => {
		expect(M.mendDiff('**_hold you', '**_hold you_**').marks).toBe(2);
		expect(M.mendDiff('softly* she said', 'softly she said').marks).toBe(1);
		expect(M.mendDiff('***both', '***both***').marks).toBe(1);
		expect(M.mendDiff('**_a**_', '**_a_**').marks).toBe(2); // crossed: one put in, one taken out
		expect(M.mendDiff('stray ** in the middle', 'stray  in the middle').marks).toBe(1);
		const broken = '**_I keep you close_** and **_hold you through the night\n\nand then *the garden sleeps.';
		expect(M.mendDiff(broken, M.mend(broken)).marks).toBe(3);
		for (const c of shared.cases) {
			const d = M.mendDiff(c.in, c.out);
			expect(d.whole).toBe(true);
			expect(d.marks > 0).toBe(c.in !== c.out);
		}
	});

	it('shows what was there and what is now, a little of her words around each place', () => {
		const d = M.mendDiff('she said **_hold you', 'she said **_hold you_**');
		expect(d.changes).toHaveLength(1);
		expect(text(d.changes[0].was)).toBe('she said **_hold you');
		expect(text(d.changes[0].now)).toBe('she said **_hold you_**');
		expect(lit(d.changes[0].now)).toEqual(['new:_**']);
		expect(lit(d.changes[0].was)).toEqual([]);
		const x = M.mendDiff('**_a**_', '**_a_**').changes[0];
		expect(lit(x.was)).toEqual(['gone:_']);
		expect(lit(x.now)).toEqual(['new:_']);
		const gone = M.mendDiff('softly* she said', 'softly she said').changes[0];
		expect(lit(gone.was)).toEqual(['gone:*']);
		expect(text(gone.now)).toBe('softly she said');
	});

	it('keeps to a line and to its own little window, never half an emoji', () => {
		const long = 'first line stays out\n' + '💗'.repeat(40) + ' then **open';
		const d = M.mendDiff(long, M.mend(long));
		const was = text(d.changes[0].was);
		expect(was.includes('first line')).toBe(false);
		expect(was.startsWith('…')).toBe(true);
		expect(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/.test(was)).toBe(false);
	});

	it('reads her words as the page shows them (voice tags out)', () => {
		const a = '<voice name="nova">She hums the low line **</voice>';
		const d = M.mendDiff(a, M.mend(a));
		expect(d.marks).toBe(1);
		expect(text(d.changes[0].was)).toBe('She hums the low line **');
		expect(text(d.changes[0].was).includes('voice')).toBe(false);
	});

	it('tells nothing when more than marks differ (an edit since), and counts every place past those shown', () => {
		expect(M.mendDiff('she **holds you', 'he **holds you**').whole).toBe(false);
		expect(M.mendDiff('a', 'ab').whole).toBe(false);
		expect(M.mendDiff(null, 'x').whole).toBe(false);
		const many = Array.from({ length: 30 }, (_, k) => `**p${k}`).join('\n\n');
		const d = M.mendDiff(many, M.mend(many));
		expect(d.marks).toBe(30);
		expect(d.changes).toHaveLength(24);
		expect(d.more).toBe(6);
		expect(M.mendDiff(many, M.mend(many), 0).changes).toHaveLength(0); // only its count (the copy's stamp)
	});

	it('is linear: a 30k-character reply is told in a blink, mended or not', () => {
		const para = 'She walks the garden path, **_counting the warm stones* and the bird follows her.\n\n';
		const big = para.repeat(Math.ceil(30000 / para.length)).slice(0, 30000);
		const mended = M.mend(big);
		const t0 = performance.now();
		const d = M.mendDiff(big, mended);
		const ms = performance.now() - t0;
		expect(d.whole).toBe(true);
		expect(d.marks).toBeGreaterThan(300);
		expect(ms).toBeLessThan(150);
		const t1 = performance.now();
		M.mendDiff(mended, mended);
		expect(performance.now() - t1).toBeLessThan(150);
	});
});
