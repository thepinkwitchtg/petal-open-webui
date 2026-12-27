// 🧪 A-HUSH-b · her dials are hers, on the page: the hush card reads the rig's own account of her hush.json (GET
// /api/v1/tasks/petal_hush/dials) and says it plainly · what was refused or adjusted comes first, with what she wrote,
// what is used, and why · then her own dials as she set them, then the defaults · a very large linger_max is shown as
// the number it is (never cut to 10) · any failure (signed out, an older rig, a strange answer) shows nothing made up
import { afterEach, describe, expect, it, vi } from 'vitest';

let signedIn = true;
vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
vi.mock('$lib/utils/petal-auth', () => ({
	petalAuth: (t: string) => (t ? { Authorization: `Bearer ${t}` } : {}),
	petalSignedIn: () => signedIn
}));

import { dialLines, dialsLine, hushDials, type HushDials } from '$lib/utils/petal-hush-dials';

const t = (s: string) => s;

const answer = (over: Partial<HushDials> = {}): HushDials => ({
	source: 'petal-lenses/hush.json',
	dials: {
		linger_max: { value: 1_000_000_000, by: 'yours', adjusted: { asked: 'Infinity', why: 'Infinity kept as 1,000,000,000 (as long as you are here)' } },
		linger_after: { value: 2, by: 'yours', adjusted: { asked: 0.5, why: 'a wait under 2 s would ask her model again and again: kept at 2 s' } },
		presence_fade: { value: 60, by: 'default', refused: { asked: 0, why: '0 cannot be a pace or a fade (it divides)' } },
		linger_growth: { value: 1.5, by: 'yours' },
		queue: { value: 12, by: 'yours' },
		linger_floor_s: { value: 30, by: 'default' },
		presence_min_phone: { value: 0, by: 'default' }
	},
	changed: ['linger_after', 'linger_max', 'presence_fade'],
	unknown: ['linger_maxx'],
	block: 'v0.28',
	hammer_s: 2,
	...over
});

const g = globalThis as unknown as { fetch?: unknown };
const realFetch = g.fetch;

afterEach(() => {
	g.fetch = realFetch;
	signedIn = true;
});

describe('A-HUSH-b · the card asks the rig', () => {
	it('her dials, from the dials door, with her session', async () => {
		const seen: { url: string; init: RequestInit }[] = [];
		g.fetch = vi.fn(async (url: string, init: RequestInit) => {
			seen.push({ url, init });
			return { ok: true, json: async () => answer() };
		});
		const d = await hushDials('stand-in');
		expect(d?.dials.linger_max.value).toBe(1_000_000_000);
		expect(seen[0].url).toBe('/api/v1/tasks/petal_hush/dials');
		expect((seen[0].init.headers as Record<string, string>).Authorization).toBe('Bearer stand-in');
		expect(seen[0].init.cache).toBe('no-store');
	});
	it('any failure shows nothing made up: a refused door, a strange answer, a thrown fetch, signed out', async () => {
		g.fetch = vi.fn(async () => ({ ok: false, json: async () => ({}) }));
		expect(await hushDials('stand-in')).toBeNull();
		g.fetch = vi.fn(async () => ({ ok: true, json: async () => ({ source: 'x' }) }));
		expect(await hushDials('stand-in')).toBeNull();
		g.fetch = vi.fn(async () => {
			throw new Error('offline');
		});
		expect(await hushDials('stand-in')).toBeNull();
		signedIn = false;
		const f = vi.fn();
		g.fetch = f;
		expect(await hushDials('')).toBeNull();
		expect(f).not.toHaveBeenCalled();
	});
});

describe('A-HUSH-b · the card says which, and why', () => {
	it('refused or adjusted first, then hers, then the defaults (each by name)', () => {
		const rows = dialLines(answer());
		expect(rows.map((r) => r.name)).toEqual([
			'linger_after', 'linger_max', 'presence_fade', // changed
			'linger_growth', 'queue', // hers
			'linger_floor_s', 'presence_min_phone' // defaults
		]);
		expect(rows.filter((r) => r.changed).length).toBe(3);
	});
	it('a refused dial: what she wrote, refused and why, and the default that is used', () => {
		const fade = dialLines(answer()).find((r) => r.name === 'presence_fade');
		expect(fade?.said).toBe('you wrote 0: refused (0 cannot be a pace or a fade (it divides)), the default 60 is used');
		expect(fade?.by).toBe('default');
	});
	it('an adjusted dial: what she wrote and why it was kept as it is', () => {
		const rows = dialLines(answer());
		expect(rows.find((r) => r.name === 'linger_after')?.said).toBe(
			'you wrote 0.5: a wait under 2 s would ask her model again and again: kept at 2 s'
		);
		expect(rows.find((r) => r.name === 'linger_max')?.said).toBe(
			'you wrote Infinity: Infinity kept as 1,000,000,000 (as long as you are here)'
		);
	});
	it('her very large linger_max is the number it is (never cut to 10)', () => {
		expect(dialLines(answer()).find((r) => r.name === 'linger_max')?.value).toBe('1,000,000,000');
	});
	it('her own dials as she set them say nothing more (no note where nothing changed)', () => {
		const rows = dialLines(answer());
		expect(rows.find((r) => r.name === 'linger_growth')).toEqual({ name: 'linger_growth', value: '1.5', by: 'yours', said: null, changed: false });
		expect(rows.find((r) => r.name === 'queue')?.said).toBeNull();
	});
	it('what she wrote is shown as she wrote it: a word in quotes, true/false and Infinity as such', () => {
		const d = answer({
			dials: {
				queue: { value: 2, by: 'default', refused: { asked: 'lots', why: 'not a number' } },
				grow_rows: { value: 6, by: 'default', refused: { asked: true, why: 'not a number' } }
			}
		});
		const rows = dialLines(d);
		expect(rows.find((r) => r.name === 'queue')?.said).toBe('you wrote “lots”: refused (not a number), the default 2 is used');
		expect(rows.find((r) => r.name === 'grow_rows')?.said).toBe('you wrote true: refused (not a number), the default 6 is used');
	});
	it('nothing at all when the rig could not be asked', () => {
		expect(dialLines(null)).toEqual([]);
	});
});

describe("A-HUSH-b · the card's line", () => {
	it('where her dials come from, how many are hers, how many were refused or adjusted, the keys the rig does not know', () => {
		expect(dialsLine(answer(), t)).toBe(
			'petal-lenses/hush.json · 4 dials of yours · 3 refused or adjusted (below, and why) · 1 key the rig does not know'
		);
	});
	it('every one honoured when nothing changed', () => {
		const d = answer({ dials: { queue: { value: 12, by: 'yours' } }, changed: [], unknown: [] });
		expect(dialsLine(d, t)).toBe('petal-lenses/hush.json · 1 dial of yours · every one honoured as you set it');
	});
	it('the rig could not be asked', () => {
		expect(dialsLine(null, t)).toBe('the rig could not be asked');
	});
});
