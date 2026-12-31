// 🧪 A-NOEMOJI (dec 27) · a calm interface: no emoji in the page's own words. every string the page's code can show
// (svelte text and attributes, script strings and templates, a style's content, the skin's scripts) is read through
// the real parsers (svelte's, TypeScript's), an emoji told by its Unicode properties, never a hand list · what stays
// is named below, each with its reason, and every allowance must still be needed · the outline pictures that took the
// emoji's places come from OWUI's own icon set, one name each, and every name the page asks for exists
// 🎀 A-KEEP (dec 28) · after living with the calm house, Lily picked what still serves: her keep list below, every
// entry "Lily's choice", so no later cleanup takes them again · the guard stays on for everything else (a kept file
// holds exactly its emoji: one more, anywhere, fails)
// 🎀 A-DIARY (dec 31) · the marks of her diary and her trip markers came back, from one home (petal-marks.ts); where each
// one is worn is held by unit/marks.test.ts
// 💅🏻 A-VIBES-e (dec 31) · and the vibes section's own ("it was right with 💅🏻")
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

type Allowance = { file: string; texts: string[]; why: string; what?: string };

/** 🎀 A-KEEP · what she chose, by her choice (dec 28): the chat bar exactly as it was before A-NOEMOJI (its chips,
 *  her 💗 heart before her model's name and its sheet, the trip panel, the camera's note, the toasts those files say),
 *  her 💗 on a pick's "this one", the sleep card's 😴 (and its rare 😪), the fusion moons */
const LILY = "Lily's choice";
const KEEP: Allowance[] = [
	{ file: 'src/lib/components/chat/MessageInput.svelte', texts: ['📦 ', '📦 '], why: LILY, what: 'the chat bar as it was: a zip in its toasts' },
	{ file: 'src/lib/components/chat/MessageInput/PetalCamera.svelte', texts: ['📷 '], why: LILY, what: "the chat bar as it was: the camera's note" },
	{ file: 'src/lib/components/chat/MessageInput/PetalEarChip.svelte', texts: ['🎧', '🛰️'], why: LILY, what: 'the chat bar as it was: the ear and the trail' },
	{
		file: 'src/lib/components/chat/MessageInput/PetalHeart.svelte',
		texts: ['💗', '🌊 ', '🛰️ ', '💅🏻'],
		why: LILY,
		what: 'the chat bar as it was: her 💗 heart before her model’s name, and its hover words · of the rows inside (calm again since A-SKIN) only the vibes section wears an emoji, 💅🏻 (A-VIBES-e)'
	},
	{ file: 'src/lib/components/chat/MessageInput/PetalPickArm.svelte', texts: ['🍒'], why: LILY, what: 'the chat bar as it was: the pick-arm' },
	{
		file: 'src/lib/components/chat/MessageInput/PetalStatusChip.svelte',
		texts: [
			'🌙', '🔥', '👽', '👽', '👽 monsters', '🌙', '👽 still deep', '🔥',
			'🌙 open integration', '🔥 a vow', '🔥 a vow · sacred and deliberate', '🔥 ', ' ⚠ ', '🔥 a vow', '🔥 ',
			'🌙', '🔥 your vow is alive', '🔥 released · your reason rides beside it',
			'🌙 amended — the first line stays, the correction rides beside it', '🌙 ', '🌙 ', '🌙 ', '🌙 integration closed',
			'🌙 integration open · it closes itself after the window in settings.json', '👽 the monsters are declared'
		],
		why: LILY,
		what: 'the chat bar as it was: the status chip and its trip panel'
	},
	{ file: 'src/lib/components/chat/MessageInput/PetalVoiceBubble.svelte', texts: ['🎙️ '], why: LILY, what: "the chat bar as it was: her voice's note" },
	{ file: 'src/lib/components/chat/MessageInput/PetalZipChip.svelte', texts: ['📦'], why: LILY, what: 'the chat bar as it was: the zip chip' },
	{ file: 'src/lib/components/chat/Messages/PetalPick.svelte', texts: ['💗', '💗', '💗'], why: LILY, what: 'her 💗 on "this one" (and on its keep chips)' },
	{
		file: 'src/lib/utils/petal-marks.ts',
		texts: ['🦋', '🔥', '👽', '🔮', '💗', '🕳️', '📔', '🌸', '🌿', '🌷'],
		why: LILY,
		what: 'the marks of her diary and her trip markers, one home (A-DIARY, dec 31: "they are hers, not strays") · a trip wears her table’s own'
	},
	{ file: 'src/lib/utils/petal-fusion.ts', texts: ['🌕', '🌗', '🌑'], why: LILY, what: 'the fusion moons: flowing · ignore · off' },
	{ file: 'src/lib/utils/petal-sleep.ts', texts: ['😴', '😪'], why: LILY, what: "the sleep card's face, and its rare tease" }
];

/** what stays, and why · a finding stays when its file matches and its words are exactly these (each as often as
 *  named; runs of spaces read as one) */
const ALLOWED: Allowance[] = [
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
	{ file: 'src/lib/utils/petal-harvest.ts', texts: ['👍🏻', '👎🏻', '🌸 ', '🦋 ', '# 🌷 '], why: "the harvest's md format, its readers' to keep" },
	// 🎀 A-KEEP · hers
	...KEEP
];

const norm = (t: string) => t.replace(/\s+/g, ' ');
const said = (f: Finding) => `${f.file}:${f.line} ${f.kind}${f.call ? `/${f.call}` : ''} ${JSON.stringify(f.text).slice(0, 120)}`;

/** the page's findings against the allowances, each word as often as named: what's left over (stray) and what an
 *  allowance names that the page no longer holds (missing) */
function judge(found: Finding[], allowed: Allowance[] = ALLOWED): { stray: string[]; missing: string[] } {
	const stray: string[] = [];
	const missing: string[] = [];
	const left = new Map<string, string[]>();
	for (const a of allowed) left.set(a.file, [...(left.get(a.file) ?? []), ...a.texts.map(norm)]);
	for (const f of found) {
		const pool = left.get(f.file);
		const i = pool ? pool.indexOf(norm(f.text)) : -1;
		if (pool && i >= 0) pool.splice(i, 1);
		else stray.push(said(f));
	}
	for (const a of allowed) {
		const pool = left.get(a.file) ?? [];
		if (pool.length) missing.push(`${a.file} · ${a.why}${a.what ? ` (${a.what})` : ''}: ${JSON.stringify(pool)}`);
		left.set(a.file, []);
	}
	return { stray, missing };
}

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
		expect(judge(left).stray).toEqual([]);
	}, 180_000);

	it('need every allowance still (each named place holds exactly what it says, no more, no less)', () => {
		expect(judge(scan().filter((f) => !isLog(f))).missing).toEqual([]);
	}, 180_000);
});

describe('🎀 her keep list (A-KEEP)', () => {
	it('names every place she chose, each "Lily\'s choice": the bar as it was, her 💗 on "this one", the sleep face, the moons', () => {
		expect(KEEP.every((k) => k.why === "Lily's choice" && !!k.what)).toBe(true);
		const bar = KEEP.filter((k) => k.file.startsWith('src/lib/components/chat/MessageInput')).map((k) => k.file.split('/').pop());
		expect(bar.sort()).toEqual(
			['MessageInput.svelte', 'PetalCamera.svelte', 'PetalEarChip.svelte', 'PetalHeart.svelte', 'PetalPickArm.svelte',
				'PetalStatusChip.svelte', 'PetalVoiceBubble.svelte', 'PetalZipChip.svelte'].sort()
		);
		const at = (file: string) => KEEP.find((k) => k.file.endsWith(file))?.texts ?? [];
		expect(at('PetalHeart.svelte')[0]).toBe('💗'); // her heart before her model's name
		expect(at('Messages/PetalPick.svelte')).toEqual(['💗', '💗', '💗']);
		expect(at('petal-fusion.ts')).toEqual(['🌕', '🌗', '🌑']);
		expect(at('petal-sleep.ts')).toEqual(['😴', '😪']);
	});

	it('keeps the guard on: one emoji more in a kept file, or any outside one, is stray · one gone is missing', () => {
		const found = scan().filter((f) => !isLog(f));
		const base = judge(found);
		const pick = found.find((f) => f.file.endsWith('Messages/PetalPick.svelte'));
		expect(pick).toBeTruthy();
		const more = judge([...found, { ...(pick as Finding), line: 1, text: '💗' }]);
		expect(more.stray.length - base.stray.length).toBe(1); // a fourth heart on the pick
		const cherry = judge([...found, { ...(pick as Finding), line: 2, text: '🍒' }]);
		expect(cherry.stray.some((s) => s.includes('🍒'))).toBe(true); // the pick's cherry stays gone
		const elsewhere = judge([...found, { file: 'src/lib/components/chat/Messages/Message.svelte', line: 3, kind: 'text', call: '', text: '💗 ', emoji: ['💗'] }]);
		expect(elsewhere.stray.some((s) => s.startsWith('src/lib/components/chat/Messages/Message.svelte:3'))).toBe(true);
		const fewer = judge(found.filter((f) => !(f.file.endsWith('petal-sleep.ts') && f.text === '😪')));
		expect(fewer.missing.some((m) => m.includes('petal-sleep.ts') && m.includes('😪'))).toBe(true);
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
		expect(asked.size).toBeGreaterThan(15); // 🎀 A-KEEP · fewer since the bar wears its own emoji again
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
