// 🧪 A-KEEP (dec 28) · what she chose stays: after living with the calm house (A-NOEMOJI), Lily picked what still
// serves · the sleep card's face (😴, and rarely 😪 to tease, never twice in a row, each card keeping the face it was
// first shown with) · the fusion moons on the ask and folded on the reply · the pick with nothing above its two
// replies (its words kept as its name for screen readers) and her 💗 on "this one" · the chat bar as it was, its
// words to the rig still calm (other lanes match on them) · the keep list itself lives in noemoji.test.ts
import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
vi.mock('$lib/utils/petal-auth', () => ({ petalToken: () => 'stand-in', petalSignedIn: () => true, petalAuth: () => ({}) }));

import { FACES_KEY, faceFor, SLEEPY, sleepFace, TEASE, TEASE_CHANCE, type Faces } from '$lib/utils/petal-sleep';
import { MOONS, moonOf } from '$lib/utils/petal-fusion';

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');

/** a small seeded roll (mulberry32): the same cards every run */
const rolls = (seed: number) => () => {
	seed = (seed + 0x6d2b79f5) | 0;
	let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
	t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
	return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

describe("the sleep card's face", () => {
	const fresh = (): Faces => ({ last: null, by: {} });

	it('is 😴, or 😪 when the roll is small · never 😪 right after a 😪', () => {
		expect(SLEEPY).toBe('😴');
		expect(TEASE).toBe('😪');
		expect(faceFor('a', fresh(), 0.9).face).toBe('😴');
		const teased = faceFor('a', fresh(), TEASE_CHANCE / 2);
		expect(teased.face).toBe('😪');
		expect(teased.faces.last).toBe('😪');
		expect(faceFor('b', teased.faces, 0).face).toBe('😴'); // the smallest roll, and still not twice
	});

	it('over many nights: rare (about one card in nine), and never twice in a row', () => {
		const roll = rolls(28);
		let faces = fresh();
		const seen: string[] = [];
		for (let i = 0; i < 20000; i++) {
			const got = faceFor(`card-${i}`, faces, roll());
			faces = got.faces;
			seen.push(got.face);
		}
		const teases = seen.filter((f) => f === TEASE).length / seen.length;
		expect(teases).toBeGreaterThan(0.08);
		expect(teases).toBeLessThan(0.14); // ⅛ asked, a little less once a tease can't follow a tease
		expect(seen.some((f, i) => f === TEASE && seen[i + 1] === TEASE)).toBe(false);
		expect(seen.every((f) => f === SLEEPY || f === TEASE)).toBe(true);
	});

	it('stays the face a card was first shown with (a chat opened again), and the memory stays small', () => {
		let faces = faceFor('kept', fresh(), 0).faces;
		for (let i = 0; i < 10; i++) faces = faceFor(`n-${i}`, faces, 0.9).faces;
		expect(faceFor('kept', faces, 0.9).face).toBe('😪'); // drawn once, kept
		const again = faceFor('kept', faces, 0.9);
		expect(again.faces).toBe(faces); // a card shown again draws nothing, the last face stays the last card's
		for (let i = 0; i < 200; i++) faces = faceFor(`m-${i}`, faces, 0.9).faces;
		expect(Object.keys(faces.by).length).toBe(64);
		expect(faces.by['kept']).toBeUndefined(); // far back: it would simply draw again
	});

	describe('on her device', () => {
		const had = (globalThis as { localStorage?: unknown }).localStorage;
		afterEach(() => {
			(globalThis as { localStorage?: unknown }).localStorage = had;
		});
		const store = (seed: Record<string, string> = {}) => {
			const m = new Map(Object.entries(seed));
			(globalThis as { localStorage?: unknown }).localStorage = {
				getItem: (k: string) => m.get(k) ?? null,
				setItem: (k: string, v: string) => void m.set(k, v)
			};
			return m;
		};

		it('remembered there: the next card after a 😪 is a 😴, and a card keeps its face', () => {
			const m = store({ [FACES_KEY]: JSON.stringify({ last: '😪', by: { old: '😪' } }) });
			expect(sleepFace('new', 0)).toBe('😴');
			const kept = JSON.parse(m.get(FACES_KEY) as string);
			expect(kept).toEqual({ last: '😴', by: { old: '😪', new: '😴' } });
			expect(sleepFace('old', 0.9)).toBe('😪');
			expect(JSON.parse(m.get(FACES_KEY) as string).last).toBe('😴');
		});

		it('a broken memory is mended quietly (from what the page remembers), a device that keeps nothing remembers for the page', () => {
			const m = store({ [FACES_KEY]: '{not json' });
			expect(sleepFace('x', 0.9)).toBe('😴');
			const mended = JSON.parse(m.get(FACES_KEY) as string);
			expect([mended.last, mended.by.x]).toEqual(['😴', '😴']);
			(globalThis as { localStorage?: unknown }).localStorage = {
				getItem: () => {
					throw new Error('private window');
				},
				setItem: () => {
					throw new Error('private window');
				}
			};
			expect(sleepFace('p1', 0)).toBe('😪');
			expect(sleepFace('p2', 0)).toBe('😴'); // still never twice, from the page's own memory
			expect(sleepFace('p1', 0.9)).toBe('😪');
		});
	});

	it('wears it in the emoji font, the same card as before A-NOEMOJI', () => {
		const card = read('src/lib/components/chat/Messages/PetalSleepCheck.svelte');
		expect(card).toContain('const face = sleepFace(message.id);');
		expect(card.match(/<span class="ps-ico" aria-hidden="true" data-sleep-face=\{face\}>\{face\}<\/span>/g)?.length).toBe(2);
		expect(card).toMatch(/\.ps-ico \{\s*font-family: var\(--font-emoji, 'Noto Color Emoji', 'Segoe UI Emoji', sans-serif\);/);
		expect(card).not.toContain('PetalIcon');
	});
});

describe('the fusion moons', () => {
	it('come back on the ask: 🌕 flowing · 🌗 ignore · 🌑 off, in that order', () => {
		expect(MOONS.map((m) => [m.moon, m.label, m.score])).toEqual([
			['🌕', 'flowing', 'flowing'],
			['🌗', 'ignore', 'mixed'],
			['🌑', 'off', 'off']
		]);
		expect(moonOf('mixed')?.moon).toBe('🌗');
		expect(moonOf('nope')).toBeNull();
	});

	it('the small moon folds onto the reply after her tap, and each ask wears its moon', () => {
		const card = read('src/lib/components/chat/Messages/PetalFusion.svelte');
		expect(card).toContain('<span aria-hidden="true">{chosen?.moon ?? \'\'}</span>');
		expect(card).toContain('<span class="pf-glyph" aria-hidden="true">{m.moon}</span>');
		expect(card).not.toContain('PetalIcon');
	});
});

describe('the pick', () => {
	const pick = read('src/lib/components/chat/Messages/PetalPick.svelte');

	it('shows nothing above its two replies (PC and phone): no head, no label, no dots', () => {
		expect(pick).not.toContain('pp-head');
		expect(pick).not.toContain('pp-dot');
		expect(pick).not.toMatch(/\{\$i18n\.t\('swipe between them[^']*'\)\}/); // never drawn as text again
	});

	it('keeps a name for screen readers: its words, as the head said them', () => {
		expect(pick).toMatch(/role="group"\s+aria-label=\{pickName\}/);
		for (const words of ["neither reply finished", "one reply didn't finish", 'two replies, typing together',
			'two replies on their way · they show together', 'two replies on their way',
			'swipe between them · tap the one that feels right', 'two replies · tap the one that feels right'])
			expect(pick, words).toContain(words);
	});

	it('swipes on the phone exactly as before: the browser’s own scroll, one card at a time', () => {
		expect(pick).toMatch(/\.pp-phone \.pp-cols \{[^}]*overflow-x: auto;[^}]*scroll-snap-type: x mandatory;/s);
		expect(pick).toMatch(/\.pp-phone \.pp-col \{[^}]*scroll-snap-align: center;\s*scroll-snap-stop: always;/s);
	});

	it('wears her 💗 on "this one" and its keep chips', () => {
		expect(pick.match(/<span aria-hidden="true">💗<\/span>/g)?.length).toBe(3);
	});
});

describe('the chat bar as it was', () => {
	const heart = read('src/lib/components/chat/MessageInput/PetalHeart.svelte');
	const ear = read('src/lib/components/chat/MessageInput/PetalEarChip.svelte');

	it('her 💗 heart before her model’s name, in her emoji font', () => {
		expect(heart).toContain('<span class="phh-glyph" aria-hidden="true">💗</span>');
		expect(heart).toMatch(/\.phh-glyph \{\s*font-family: var\(--font-emoji, 'SamsungColorEmoji'\), sans-serif;/);
	});

	it('its words to the rig stay calm (other lanes match on them since A-NOEMOJI)', () => {
		expect(heart).toContain("stopAllVoice('her stop (the heart)')");
		expect(ear).toContain("stopAllVoice('her stop (the ear chip)')");
		expect(heart + ear).not.toContain('her ⏹');
	});

	it("the heart's view of the reply row wears the row's own pictures (the row stays calm)", () => {
		expect(heart).toContain('<PetalActIcon id={a.id} />');
		expect(heart).not.toContain('{a.emoji}');
	});
});

// 🧪 A-KEEP-b (dec 29, in A-SKIN) · she asked for the chat bar back, not the heart: its rows wear A-NOEMOJI's calm
// pictures again, and the cherry is gone for good · A-VIBES-e (dec 31) · one row wears its emoji again, by her word: 💅🏻
// for vibes, drawn in the very face her 💗 on the bar is
describe("the heart's rows", () => {
	const heart = read('src/lib/components/chat/MessageInput/PetalHeart.svelte');
	const markup = heart.slice(heart.lastIndexOf('</script>'), heart.indexOf('<style>'));

	it('each wears an outline picture, or a quiet sign where a list has none of its own (·, ↻)', () => {
		const icons = [...markup.matchAll(/<span class="phh-ico[^"]*" aria-hidden="true">(.*?)<\/span>/gs)].map((m) => m[1].trim());
		expect(icons.length).toBeGreaterThanOrEqual(20);
		for (const i of icons.filter((x) => x !== '💅🏻')) expect(i, i).toMatch(/^(?:<PetalIcon name=(?:"\w+"|\{[^}]+\})[^>]*\/>|<PetalActIcon id=\{a\.id\} \/>|[·↻])$/);
		for (const word of ['mode', 'pick', 'bare', 'voice', 'trail', 'stream', 'trip', 'vow', 'fusion', 'sleep', 'holds', 'pictures', 'mend', 'row'])
			expect(icons.some((i) => i.includes(`name="${word}"`)), word).toBe(true);
	});

	it('vibes alone wears an emoji: 💅🏻, porcelain, on its own row, in the emoji face of her 💗', () => {
		expect(markup).toMatch(/data-petal-heart-row="vibes">\s*<button[^\n]*data-petal-vibes-open[^\n]*>\s*<span class="phh-ico phh-glyph" aria-hidden="true">💅🏻<\/span>/);
		expect(markup.match(/<span class="phh-ico[^"]*" aria-hidden="true">💅🏻<\/span>/g)?.length).toBe(1);
	});

	it('its pins are pins, never 📌, and no filter, mode or stream brings an emoji of its own into the list', () => {
		const pins = [...markup.matchAll(/<button type="button" class="phh-pin"[\s\S]*?<\/button>/g)].map((m) => m[0]);
		expect(pins.length).toBeGreaterThanOrEqual(6);
		for (const b of pins) expect(b).toContain('<PetalIcon name="pin"');
		expect(markup).not.toMatch(/\{(?:f|m|p|trip|current|stream\??)\.emoji/);
	});

	it('no cherry anywhere in it, and only her 💗 and the 💅🏻 of vibes are emoji on the page', () => {
		expect(markup).not.toContain('🍒');
		expect(markup.replace(/<!--[\s\S]*?-->/g, '').match(/\p{Extended_Pictographic}/gu)).toEqual(['💗', '💅']);
	});

	it('what is on reads in true white, its picture in her pink (words stay white)', () => {
		expect(heart).toMatch(/\.phh-go\[aria-pressed='true'\] \.phh-name \{\s*color: var\(--petal-white, #fff\);/);
		expect(heart).toMatch(/\.phh-go\[aria-pressed='true'\] \.phh-ico \{\s*color: oklch\(0\.8 0\.14 var\(--p-h-accent, 352\)\);/);
	});
});
