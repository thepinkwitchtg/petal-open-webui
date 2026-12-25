// 🧪 A51 · her voice tags on the page (petal-voice-tags.ts) and its python twin (utils/petal_voice_tags.py) read
// every reply the same: the same runs, the same counts, the same names, on one corpus
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

import {
	mayHoldVoiceTags,
	tagName,
	voiceKey,
	voiceRuns,
	voiceShown,
	voiceTagCounts,
	voiceTagSpans
} from '$lib/utils/petal-voice-tags';

const utils = fileURLToPath(new URL('../../backend/open_webui/utils', import.meta.url));

const CORPUS = [
	'',
	'no tags at all, only her words.',
	'Hi. <voice name="nova">Deep.</voice> Back.',
	"<voice name='rose'>single quotes</voice>",
	'<voice name=quick>bare name</voice> after',
	'<voice="petal">a short form</voice>',
	'<voice>no name</voice>',
	'a stray </voice> close',
	'Hi. <voice name="nova">never closed',
	'Hi <voi',
	'`<voice name="x">` code stays words',
	'```\n<voice name="x">fenced</voice>\n```\nafter the fence',
	'<VOICE NAME="Nova">loud tag</VOICE>',
	'<voice name="nova">one</voice><voice name="rose">two</voice>',
	'a <voice name="Rose Quartz">spaced name</voice> here',
	'emoji 💗 <voice name="nova">and 🌸 inside</voice> ✧',
	'<voice name="nova">\nnew line inside\n</voice>\n\nnew paragraph'
];

function python(contents: string[]) {
	const src = [
		'import json, sys',
		`sys.path.insert(0, ${JSON.stringify(utils)})`,
		'import petal_voice_tags as t',
		'out = []',
		'for c in json.load(sys.stdin):',
		'    runs, counts = t.runs(c)',
		"    spans = [c[a:b] for a, b in t.tag_spans(c)]",
		"    out.append({'runs': runs, 'counts': counts, 'done': t.tag_counts(c, True), 'growing': t.tag_counts(c, False), 'spans': spans})",
		'print(json.dumps(out))'
	].join('\n');
	const raw = execFileSync('python3', ['-I', '-c', src], { input: JSON.stringify(contents) }).toString();
	return JSON.parse(raw) as {
		runs: { voice: string | null; text: string }[];
		counts: Record<string, number>;
		done: Record<string, number>;
		growing: Record<string, number>;
		spans: string[];
	}[];
}

describe('voice tags · the page', () => {
	it('cuts a reply into its voices (null is her home voice)', () => {
		const { runs, counts } = voiceRuns('Hi. <voice name="nova">Deep.</voice> Back.');
		expect(runs.map((r) => r.voice)).toEqual([null, 'nova', null]);
		expect(runs.map((r) => r.text).join('')).toBe('Hi. Deep. Back.');
		expect(counts).toEqual({ tags: 1, unclosed: 0, stray: 0, partial: 0 });
	});
	it('reads a name every way she writes it', () => {
		for (const [attrs, want] of [
			[' name="nova"', 'nova'],
			[" name='nova'", 'nova'],
			[' name=nova', 'nova'],
			['="nova"', 'nova'],
			['', '']
		])
			expect(tagName(attrs)).toBe(want);
	});
	it('matches a voice by one form of its name', () => {
		expect(['Rose Quartz', 'rose-quartz', 'rose_quartz', 'RoseQuartz'].map(voiceKey)).toEqual(Array(4).fill('rosequartz'));
	});
	it('a half-written tag waits while she writes, and is stray once she is done', () => {
		expect(voiceTagCounts('Hi <voi', false).stray).toBe(0);
		expect(voiceTagCounts('Hi <voi', true).stray).toBe(1);
	});
	it('knows cheaply when a reply may hold tags', () => {
		expect(mayHoldVoiceTags('plain words')).toBe(false);
		expect(mayHoldVoiceTags('a <voice name="x">')).toBe(true);
		expect(mayHoldVoiceTags('a </VOICE>')).toBe(true);
	});
	it('shows her words without the tags', () => {
		expect(voiceShown('Hi. <voice name="nova">Deep.</voice> Back.')).toBe('Hi. Deep. Back.');
	});
});

describe('voice tags · the python twin reads the same', () => {
	const twin = python(CORPUS);
	CORPUS.forEach((content, i) => {
		it(`#${i} ${JSON.stringify(content).slice(0, 48)}`, () => {
			const page = voiceRuns(content);
			expect(page.runs).toEqual(twin[i].runs);
			expect(page.counts).toEqual(twin[i].counts);
			expect(voiceTagCounts(content, true)).toEqual(twin[i].done);
			expect(voiceTagCounts(content, false)).toEqual(twin[i].growing);
			// ✂️ A-MEND-b · the tags the page never shows, the same ones on both sides (by what they hold: python counts
			// code points, the page UTF-16 units)
			expect(voiceTagSpans(content).map(([a, b]) => content.slice(a, b))).toEqual(twin[i].spans);
		});
	});
});

describe('voice tags · ✂️ A-MEND-b · the spans the mender steps over', () => {
	const without = (c: string) => {
		let out = '';
		let at = 0;
		for (const [a, b] of voiceTagSpans(c)) {
			out += c.slice(at, a);
			at = b;
		}
		return out + c.slice(at);
	};
	it('are exactly what the page never shows, in order', () => {
		for (const c of [...CORPUS, 'a **</voice>', '`<voice>` **x <voi', 'x <voice nova>y</voice> z <VOICE', '<<voice name="a">>'])
			expect(without(c)).toBe(voiceShown(c, true));
		const spans = voiceTagSpans('Hi. <voice name="nova">Deep.</voice> Back.');
		expect(spans).toEqual([
			[4, 23],
			[28, 36]
		]);
		expect(voiceTagSpans('no tags')).toEqual([]);
		expect(voiceTagSpans('Hi <voi')).toEqual([[3, 7]]); // a half-written one at the very end
		expect(voiceTagSpans('`<voice name="x">` code')).toEqual([]); // a tag written as code is code
	});
});
