// 🧪 A-DIARY (dec 31) · her diary's and her trip markers' own marks: A-NOEMOJI's sweep took them for strays ("they are hers,
// not strays", lily) · one home (utils/petal-marks.ts), and every place that wears one named here, so no later cleanup takes
// one again without this list saying so · what stays calm is named too: the heart's rows (dec 29), the repair view of her
// moved paths, her voice's own diary, a part's name in her eyes that is neither her climax trail nor her vow
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

import { MARKS, partName, qualityText } from '$lib/utils/petal-marks';

// @ts-expect-error · a plain module of the regression tree (no types)
const N = await import('../lib/noemoji.mjs');

const FORK = new URL('../../', import.meta.url);
const ROOT = decodeURIComponent(FORK.pathname);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');

/** every mark a file wears: <PetalMark name="…">, <PetalMark emoji={…}> (a trip's own), MARKS.… in its words */
const worn = (rel: string): Record<string, number> => {
	const src = read(rel);
	const out: Record<string, number> = {};
	const put = (k: string) => (out[k] = (out[k] ?? 0) + 1);
	for (const m of src.matchAll(/<PetalMark\s+(?:name="(\w+)"|emoji=\{)/g)) put(m[1] ?? 'trip');
	for (const m of src.matchAll(/\bMARKS\.(\w+)/g)) put(m[1]);
	if (src.includes('{qualityText(') || src.includes('[qualityText(')) put('quality');
	if (src.includes('{partName(')) put('part');
	return out;
};

const WORN: Record<string, Record<string, number>> = {
	// 📔 the title · 🌿 moved paths · 🔥 her vow (its card, the two steps of the ritual, the button, both rows, its toast) · 🌸 petal
	// may read (the toggle, a note's tag, its button) · 🦋 the button, a climax's row, the brake's words, a refused "climax now"'s
	// quiet line (✧ A-FLUID) · 👽 on a trip's line · a trip's own emoji on its row and on the strains' chip
	'src/lib/components/diary/PetalDiary.svelte': { diary: 2, paths: 1, vow: 7, petal: 3, climax: 4, monsters: 1, trip: 2, quality: 1 },
	'src/lib/components/diary/PetalQuickNote.svelte': { diary: 3, petal: 1 },
	// the ✧ menu: its head, its button, the vow's note and what it holds
	'src/lib/components/chat/Messages/PetalOrbitMenu.svelte': { climax: 4, vow: 1, quality: 1 },
	// a climax kept on a reply: its mark on the row, its words there and in her eyes · her vow's brake
	'src/lib/components/chat/Messages/ResponseMessage.svelte': { climax: 4, vow: 1 },
	'src/lib/components/chat/Messages/PetalEyes.svelte': { part: 1 },
	// what her vow holds, on its chip and its card (its other marks: noemoji.test.ts, the chat bar as it was)
	'src/lib/components/chat/MessageInput/PetalStatusChip.svelte': { climax: 2 },
	// 🌷 gathered · 🦋 a refused climax's one quiet line (✧ A-FLUID: a climax amended, kept, turned from an orbit, unflagged)
	'src/lib/utils/petal-markers.ts': { gathered: 3, climax: 4 }
};

describe('her marks', () => {
	it('are these: 🦋 the climax · 🔥 her vow · 👽 the monsters · 🔮 💗 🕳️ how a climax was · 📔 the diary · 🌸 petal may read · 🌿 · 🌷', () => {
		expect(MARKS).toEqual({ climax: '🦋', vow: '🔥', monsters: '👽', owned: '🔮', received: '💗', hollow: '🕳️', diary: '📔', petal: '🌸', paths: '🌿', gathered: '🌷' });
	});

	for (const [file, marks] of Object.entries(WORN))
		it(`are worn where they were: ${file.split('/').pop()} (${Object.keys(marks).join(' · ')})`, () => {
			expect(worn(file)).toEqual(marks);
		});

	it('are worn nowhere else: the heart’s rows, the moved paths’ own view and her voice’s diary stay calm', () => {
		const files = (N.pageFiles(ROOT) as string[]).filter((f) => /petal-marks'|PetalMark\.svelte'/.test(read(f)));
		// (the mark itself, and her strains, which wear only her table's own emoji)
		const own = ['src/lib/components/petal/PetalMark.svelte', 'src/lib/components/diary/PetalStrains.svelte', 'src/lib/components/petal/PetalStrainSheet.svelte'];
		expect(files.filter((f) => !own.includes(f)).sort()).toEqual(Object.keys(WORN).sort());
		for (const f of own.slice(1)) expect(Object.keys(worn(f)), f).toEqual(['trip']);
		for (const calm of ['chat/MessageInput/PetalHeart.svelte', 'diary/PetalPathReview.svelte', 'petal/PetalVoiceDiary.svelte'])
			expect(Object.keys(worn(`src/lib/components/${calm}`)), calm).toEqual([]);
	});

	it('are drawn in her emoji font, in their own colours even inside a gradient’s words, and never read aloud twice', () => {
		const mark = read('src/lib/components/petal/PetalMark.svelte');
		expect(mark).toMatch(/aria-hidden="true">\{name \? MARKS\[name\] : emoji\}<\/span>/);
		expect(mark).toMatch(/font-family: var\(--font-emoji, 'SamsungColorEmoji'\), sans-serif;/);
		expect(mark).toMatch(/-webkit-text-fill-color: initial;\s*-webkit-text-fill-color: rgb\(from currentcolor r g b \/ 1\);/); // whole on a quiet row too
		expect(mark).not.toMatch(/animation|transition|filter|blend/);
	});

	it('say how a climax was: 🔮 owned · 💗 received · 🕳️ hollow · nothing when it isn’t known, a new word as it is', () => {
		expect(['owned', 'received', 'hollow', null, undefined, '', 'soft', 'toString'].map(qualityText)).toEqual(
			['🔮 owned', '💗 received', '🕳️ hollow', '', '', '', 'soft', 'toString']);
	});

	it('stay on her climax trail and her vow in her eyes; any other part shows its words alone', () => {
		expect(['🦋 climax trail', '🔥 vow', '🌸 petal-state', '👍🏻 thumbs', '🖼️ seen', '🦋', 'a 🦋 in the middle', null].map(partName)).toEqual(
			['🦋 climax trail', '🔥 vow', 'petal-state', 'thumbs', 'seen', '·', 'a in the middle', '']);
	});

	it('a trip wears her table’s own emoji in the diary, never a picture of ours', () => {
		const diary = read('src/lib/components/diary/PetalDiary.svelte');
		expect(diary).toContain('<PetalMark emoji={it.emoji} /> {it.label}');
		expect(diary).not.toContain('PetalIcon');
	});
});
