// 🧪 A58 · A58b · A59 · A-PICS-b · the page's pieces of pictures in long chats (her setting: what a faded picture
// becomes, the heart row's line) and the fusion check's read line (her read's hits in plain words) · numbers only ever
// reach these
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));

import { picturesPrefs, pictureLine, PICTURES_DEFAULTS, type PictureState } from '$lib/utils/petal-pictures';
import { readLine } from '$lib/utils/petal-fusion';

const t = (s: string) => s;
const st = (o: Partial<PictureState>): PictureState => ({
	keep: false, expire: true, after: 3, pictures: 3, noted: 3, fading: 2, waiting: 0, ...o
});

describe('pictures · her setting', () => {
	const DEF = { v: 2, expire: true, after: 1, becomes: 'note', pin_art: false, art_cards: [], art_modes: [] };
	it('A59: pictures fade after her reply by default, art chats never pinned unless she says', () => {
		expect(picturesPrefs(null)).toEqual(DEF);
		expect(PICTURES_DEFAULTS).toEqual(DEF);
	});
	it('hers (v2), kept inside its range · fading off kept off', () => {
		expect(picturesPrefs({ petalPictures: { v: 2, expire: true, after: 99 } })).toEqual({ ...DEF, after: 50 });
		expect(picturesPrefs({ petalPictures: { v: 2, after: 0 } }).after).toBe(1);
		expect(picturesPrefs({ petalPictures: { v: 2, expire: false, after: 3 } })).toEqual({ ...DEF, expire: false, after: 3 });
		expect(picturesPrefs({ petalPictures: { v: 2, expire: 'yes', after: 'x' } })).toEqual(PICTURES_DEFAULTS);
	});
	it("an A58-era save: fading off reads as today's default, fading on keeps her count", () => {
		expect(picturesPrefs({ petalPictures: { expire: false, after: 3 } })).toEqual(DEF);
		expect(picturesPrefs({ petalPictures: { expire: true, after: 4 } })).toEqual({ ...DEF, after: 4 });
	});
	it('an old steady key is let go', () => {
		expect(picturesPrefs({ petalPictures: { steady: true, expire: true } })).toEqual(DEF);
	});
	it('A-PICS-b: a faded picture becomes her note by default (as before), or nothing when she says so', () => {
		expect(picturesPrefs(null).becomes).toBe('note');
		expect(picturesPrefs({ petalPictures: { v: 2, becomes: 'nothing' } }).becomes).toBe('nothing');
		expect(picturesPrefs({ petalPictures: { becomes: 'nothing' } }).becomes).toBe('nothing');
		for (const b of ['none', 'Nothing', null, 3, '']) expect(picturesPrefs({ petalPictures: { v: 2, becomes: b } }).becomes).toBe('note');
	});
	it('her art cards and modes: words only, trimmed, capped', () => {
		const got = picturesPrefs({ petalPictures: { v: 2, pin_art: true, art_cards: [' petal-art ', '', 3], art_modes: ['canvas', null] } });
		expect(got).toEqual({ ...DEF, pin_art: true, art_cards: ['petal-art'], art_modes: ['canvas'] });
		expect(picturesPrefs({ petalPictures: { art_modes: Array.from({ length: 30 }, (_, i) => `m${i}`) } }).art_modes.length).toBe(20);
	});
});

describe('pictures · the heart row says', () => {
	it('nothing known yet: this chat', () => expect(pictureLine(null, t)).toBe('this chat'));
	it('pinned: every one stays', () => expect(pictureLine(st({ keep: true }), t)).toBe('3 pictures · every one stays'));
	it('fading off: never fade', () => expect(pictureLine(st({ expire: false, pictures: 1 }), t)).toBe('1 picture · pictures never fade (your setting)'));
	it('fading on: how many reach her as notes, and when', () =>
		expect(pictureLine(st({ waiting: 1 }), t)).toBe('3 pictures · 2 reach her as her notes · fade after 3 replies · 1 waiting for her note'));
	it('after her reply, said so', () => expect(pictureLine(st({ fading: 0, after: 1 }), t)).toBe('3 pictures · fade after her reply'));
	it('one note, said once', () => expect(pictureLine(st({ fading: 1 }), t)).toBe('3 pictures · 1 reaches her as her note · fade after 3 replies'));
	it('pictures with no note of their own stay whole, said so (never "waiting" for a note that will not come)', () => {
		expect(pictureLine(st({ fading: 1, unnoted: 2 }), t)).toBe(
			'3 pictures · 1 reaches her as her note · fade after 3 replies · 2 stay whole (no note of their own)'
		);
		expect(pictureLine(st({ fading: 0, after: 1, unnoted: 1 }), t)).toBe('3 pictures · fade after her reply · 1 stays whole (no note of its own)');
	});
	it('a faded picture becomes nothing: how many reach her as nothing, and when', () => {
		expect(pictureLine(st({ becomes: 'nothing', fading: 0, nothing: 2 }), t)).toBe('3 pictures · 2 reach her as nothing · fade into nothing after 3 replies');
		expect(pictureLine(st({ becomes: 'nothing', fading: 0, nothing: 1, after: 1 }), t)).toBe(
			'3 pictures · 1 reaches her as nothing · fade into nothing after her reply'
		);
		expect(pictureLine(st({ becomes: 'nothing', fading: 0, nothing: 0, after: 1 }), t)).toBe('3 pictures · fade into nothing after her reply');
	});
});

describe('the fusion check · her read', () => {
	it('nothing proven yet: no line', () => {
		expect(readLine(null)).toBe('');
		expect(readLine({ hits: 0, misses: 0, hit_rate: null, weighted: null, trust: 0 })).toBe('');
	});
	it('her hits in plain words, old results fading', () => {
		expect(readLine({ hits: 7, misses: 2, hit_rate: 0.7778, weighted: 0.8123, trust: 0.6 })).toBe('her read 7 of 9 right (81 %)');
		expect(readLine({ hits: 1, misses: 1, hit_rate: 0.5, weighted: null, trust: 0.2 })).toBe('her read 1 of 2 right (50 %)');
	});
});
