// 🧪 A-NOEMOJI (dec 27) · a calm interface: no emoji in the page's own words. every string the page's code can show
// (svelte text and attributes, script strings and templates, a style's content, the skin's scripts) is read through
// the real parsers (svelte's, TypeScript's), an emoji told by its Unicode properties, never a hand list · what stays
// is named below, each with its reason, and every allowance must still be needed · the outline pictures that took the
// emoji's places come from OWUI's own icon set, one name each, and every name the page asks for exists
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

// @ts-expect-error · a plain module of the regression tree (no types)
const N = await import('../lib/noemoji.mjs');
const C = await import('$lib/utils/petal-calm');
const R = await import('$lib/utils/petal-row');

const FORK = new URL('../../', import.meta.url);
const ROOT = decodeURIComponent(FORK.pathname);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');

type Finding = { file: string; line: number; kind: string; call: string; text: string; emoji: string[] };

/** what stays, and why · a finding stays when its file matches and its words are exactly these */
const ALLOWED: { file: string; texts: string[]; why: string }[] = [
	// upstream's own, untouched (never the fork's words)
	{ file: 'src/lib/components/admin/Settings/Models.svelte', texts: ['😕'], why: "upstream's own (its empty models list)" },
	{ file: 'src/lib/components/chat/FileNav/JsonTreeView.svelte', texts: ['▶'], why: "upstream's own (its tree's fold)" },
	{ file: 'src/lib/components/chat/Settings/General.svelte', texts: ['⚙️ ', '🌑 ', '☀️ '], why: "upstream's own theme names" },
	{ file: 'src/lib/components/layout/Sidebar/UserMenu.svelte', texts: [' ✨'], why: "upstream's own tooltip" },
	{ file: 'src/lib/utils/index.ts', texts: ['😀'], why: "upstream's own (it measures an emoji's width, never shows it)" },
	// a preview of her and Petal's words: how a chosen face draws a line, emoji included (messages are untouched)
	{ file: 'src/lib/components/chat/MessageInput/PetalVibes.svelte', texts: [' 🌸 ', ' 🌸 ', ' 🌸 '], why: "a face's sample line, as her messages wear it" },
	// her data, never the page's words
	{ file: 'src/lib/components/chat/Settings/PetalHarvest.svelte', texts: ['🌷 harvests'], why: 'her harvest folder, found by its own name' },
	{ file: 'src/lib/utils/petal-heart.ts', texts: ['💗'], why: "her heart filter's mark in its function's icon (data it is told by)" },
	// the garden's export format (md files planted on her rig, read by her tools, never shown by the page)
	{ file: 'src/lib/utils/petal-harvest.ts', texts: ['👍🏻', '👎🏻', '🌸 ', '🦋 ', '# 🌷 '], why: "the harvest's md format, its readers' to keep" }
];

const isLog = (f: Finding) => f.call.startsWith('console.');

let all: Finding[] | null = null;
const scan = (): Finding[] => (all ??= N.scanPage(ROOT) as Finding[]);

describe('the rule', () => {
	it('tells an emoji by its properties: pictographs, skin tones, flags, keycaps, a pictograph asking to be one', () => {
		for (const s of ['💗', '🌸', '☁️', '✂️', '⏹', '▶', '⚠', '🚩', '👍🏻', '🇫🇷', '1️⃣', 'ℹ️', '♥', '🛰️', '🫗', '🪶'])
			expect(N.hasEmoji(`a ${s} b`), s).toBe(true);
	});
	it('leaves the calm interface its letters: ✧ · → ✓ ★ ✦ ✎ ✕ ↻ ⋯ ▾ ▸ ＋ ↺ ≈ ™ ↩ and text asking to stay text', () => {
		for (const s of ['✧', '·', '→', '✓', '★', '✦', '✎', '✕', '↻', '⋯', '▾', '▸', '＋', '↺', '≈', '™', '↩', '©', '‼', '☁\uFE0E'])
			expect(N.hasEmoji(`a ${s} b`), s).toBe(false);
	});
	it('reads the page through its parsers: words, attributes, calls, templates and styles · never comments or regexes', () => {
		const svelte = N.scanSvelte(
			[
				'<script>',
				"\t// 🌸 a comment stays a comment",
				"\tconst seen = /💗/u.test(x);",
				"\ttoast.success(`✂️ ${n} mended`);",
				"\tconst t = $i18n.t('🍒 a pick');",
				'</script>',
				'<!-- 🌙 nor this -->',
				'<button title="🔁 replay" aria-label="calm">📌</button>',
				'<style>.a::before { content: "☁️"; } /* 🦋 */</style>'
			].join('\n'),
			'x.svelte'
		) as Finding[];
		const inOrder = [...svelte].sort((x, y) => x.line - y.line || x.kind.localeCompare(y.kind));
		expect(inOrder.map((f) => [f.kind, f.call, f.text])).toEqual([
			['template', 'toast.success', '✂️ '],
			['string', '$i18n.t', '🍒 a pick'],
			['attr:title', '', '🔁 replay'],
			['text', '', '📌'],
			['css', '', '"☁️"']
		]);
		expect(svelte.map((f) => f.line).sort((x, y) => x - y)).toEqual([4, 5, 8, 8, 9]);
		const ts = N.scanScript("// 💗\nconst r = /🌸/g;\nexport const a = 'calm';\nlog(`🎧 ${x}`);\n", 'x.ts') as Finding[];
		expect(ts.map((f) => [f.kind, f.call, f.text])).toEqual([['template', 'log', '🎧 ']]);
	});
});

describe('the page’s own words', () => {
	it('hold no emoji: every string the fork can show, outside its console lines and the places named above', () => {
		const left = scan().filter((f) => !isLog(f));
		const unreadable = left.filter((f) => f.kind === 'unreadable');
		expect(unreadable, 'every file reads').toEqual([]);
		const stray = left.filter((f) => {
			const a = ALLOWED.find((x) => x.file === f.file);
			return !a || !a.texts.includes(f.text);
		});
		expect(stray.map((f) => `${f.file}:${f.line} ${f.kind}${f.call ? `/${f.call}` : ''} ${JSON.stringify(f.text).slice(0, 120)}`)).toEqual([]);
	}, 180_000);

	it('need every allowance still (each named place holds exactly what it says, no more, no less)', () => {
		const left = scan().filter((f) => !isLog(f));
		for (const a of ALLOWED) {
			const here = left.filter((f) => f.file === a.file).map((f) => f.text).sort();
			expect(here, `${a.file} · ${a.why}`).toEqual([...a.texts].sort());
		}
	}, 180_000);
});

describe('the outline pictures', () => {
	const icon = read('src/lib/components/petal/PetalIcon.svelte');
	const names = new Set([
		...[...icon.matchAll(/^\t\t(\w+): \w+,?(?: \/\/.*)?$/gm)].map((m) => m[1]),
		...[...(icon.match(/DRAWN: readonly PetalIconName\[\] = \[([^\]]*)\]/)?.[1] ?? '').matchAll(/'(\w+)'/g)].map((m) => m[1])
	]);

	it("come from OWUI's own icon set, each file there", () => {
		const imports = [...icon.matchAll(/import (\w+) from '([^']+)';/g)];
		expect(imports.length).toBeGreaterThan(20);
		for (const [, , from] of imports) {
			expect(from.startsWith('$lib/components/icons/'), from).toBe(true);
			expect(() => read(`src/lib/components/icons/${from.split('/').pop()}`), from).not.toThrow();
		}
		expect(names.has('heart') && names.has('pin') && names.has('flag') && names.has('replay')).toBe(true);
	});

	it('every name the page asks for is one PetalIcon draws (the voice diary’s kinds too)', () => {
		const asked = new Set<string>();
		for (const f of N.pageFiles(ROOT) as string[]) {
			if (!f.endsWith('.svelte')) continue;
			const src = read(f);
			for (const m of src.matchAll(/<PetalIcon\s+name=(?:"(\w+)"|\{([^}]*)\})/g)) {
				if (m[1]) asked.add(m[1]);
				else for (const q of m[2].matchAll(/'(\w+)'/g)) asked.add(q[1]);
			}
		}
		for (const m of read('src/lib/utils/petal-voice-diary.ts').matchAll(/icon: '(\w+)'/g)) asked.add(m[1]);
		expect(asked.size).toBeGreaterThan(25);
		expect([...asked].filter((n) => !names.has(n))).toEqual([]);
	}, 60_000);

	it('the reply row’s every action has its own picture in the heart’s list, as on the row', () => {
		const act = read('src/lib/components/petal/PetalActIcon.svelte');
		const drawn = new Set([...act.matchAll(/id === '(\w+)'/g)].map((m) => m[1]));
		expect(R.ROW_ACTS.map((a) => a.id).filter((id) => !drawn.has(id))).toEqual([]);
		expect(R.ROW_ACTS.every((a) => !('emoji' in a))).toBe(true);
	});

	it('a cloud room is marked by OWUI’s outline cloud, its words for whoever can’t see it', () => {
		const mark = read('src/lib/components/petal/PetalCloudMark.svelte');
		expect(mark).toContain("import Cloud from '$lib/components/icons/Cloud.svelte'");
		expect(mark).toMatch(/data-petal-cloud-room\s+role="img"\s+aria-label=\{\$i18n\.t\('cloud room'\)\}/);
	});
});

describe('calm · a code’s words without its emoji', () => {
	it('keeps the words, drops the pictures and what held them together', () => {
		expect(C.calm('🦋 climax trail')).toBe('climax trail');
		expect(C.calm('👍🏻 thumbs')).toBe('thumbs');
		expect(C.calm('🍄 mushies · 2026-12-20 21h30')).toBe('mushies · 2026-12-20 21h30');
		expect(C.calm('👩‍💻 her desk')).toBe('her desk');
		expect(C.calm('a 🇫🇷 b')).toBe('a b');
		expect(C.calm('1️⃣ one')).toBe('1 one');
		expect(C.calm('✧ orbit · held')).toBe('✧ orbit · held');
		expect(C.calm('💗')).toBe('·');
		expect(C.calm('')).toBe('');
		expect(C.calm(null)).toBe('');
		expect(C.hasEmoji('the garden 🌸')).toBe(true);
		expect(C.hasEmoji('the garden ✧')).toBe(false);
	});
});
