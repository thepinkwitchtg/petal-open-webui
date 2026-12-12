// 🧪 A58 · A58b · the page's pieces of pictures in long chats (her setting, the heart row's line) and the fusion check's
// read line (her read's hits in plain words) · numbers only ever reach these
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));

import { picturesPrefs, pictureLine, PICTURES_DEFAULTS, type PictureState } from '$lib/utils/petal-pictures';
import { readLine } from '$lib/utils/petal-fusion';

const t = (s: string) => s;
const st = (o: Partial<PictureState>): PictureState => ({
	keep: false, expire: true, after: 3, pictures: 3, noted: 3, fading: 2, waiting: 0, ...o
});

describe('pictures · her setting', () => {
	it('fading off, after 3 by default (no steady start any more)', () => {
		expect(picturesPrefs(null)).toEqual({ expire: false, after: 3 });
		expect(PICTURES_DEFAULTS.after).toBe(3);
	});
	it('hers, kept inside its range', () => {
		expect(picturesPrefs({ petalPictures: { expire: true, after: 99 } })).toEqual({ expire: true, after: 50 });
		expect(picturesPrefs({ petalPictures: { after: 0 } }).after).toBe(1);
		expect(picturesPrefs({ petalPictures: { expire: 'yes', after: 'x' } })).toEqual(PICTURES_DEFAULTS);
	});
	it('an old steady key is let go', () => {
		expect(picturesPrefs({ petalPictures: { steady: true, expire: true } })).toEqual({ expire: true, after: 3 });
	});
});

describe('pictures · the heart row says', () => {
	it('nothing known yet: this chat', () => expect(pictureLine(null, t)).toBe('this chat'));
	it('pinned: every one stays', () => expect(pictureLine(st({ keep: true }), t)).toBe('3 pictures · every one stays'));
	it('fading off: never fade', () => expect(pictureLine(st({ expire: false, pictures: 1 }), t)).toBe('1 picture · pictures never fade (your setting)'));
	it('fading on: how many reach her as notes, and when', () =>
		expect(pictureLine(st({ waiting: 1 }), t)).toBe('3 pictures · 2 reach her as her notes · fade after 3 replies · 1 waiting for her note'));
	it('after one reply, said once', () => expect(pictureLine(st({ fading: 0, after: 1 }), t)).toBe('3 pictures · fade after 1 reply'));
	it('one note, said once', () => expect(pictureLine(st({ fading: 1 }), t)).toBe('3 pictures · 1 reaches her as her note · fade after 3 replies'));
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
