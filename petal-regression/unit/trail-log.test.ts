// 🧪 A55 · the trail: each voice in its own pace (petalStream.paceOf / learnPace) · the flight recorder's drift
import { beforeEach, describe, expect, it, vi } from 'vitest';

Object.assign(globalThis, { window: globalThis });
vi.mock('$lib/constants', () => ({ AUDIO_API_BASE_URL: '/api/v1/audio' }));
vi.mock('$lib/utils/petal-ring', () => ({ ringContext: () => {}, ringNote: () => {}, ringSnapshot: async () => null, ringTap: () => {} }));
vi.mock('$lib/utils/petal-floor-mark', () => ({ markFloor: () => {} }));

import { learnPace, paceOf, type Pace } from '$lib/utils/petalStream';
import { DRIFT_S, trailCounts, trailLogReset, trailMove, trailOdd, trailSnapshot } from '$lib/utils/petal-trail-log';

const ask = () => ({ pace: { chars: 0, secs: 0 }, paces: new Map<string, Pace>() });

describe('A55 · each voice in its own pace', () => {
	it('a voice never heard: her usual pace (14 letters a second), never another voice’s', () => {
		const a = ask();
		const seen = new Map<string, Pace>();
		learnPace(a.paces, 'petal', 150, 10); // her home voice: 15 a second
		expect(paceOf(a, 'petal', null, seen)).toBeCloseTo(15, 5);
		expect(paceOf(a, 'nova', null, seen)).toBe(14); // not 15: a tag's voice is never guessed in hers
	});

	it('a voice tag speaks in its own pace once heard (this ask, then this visit)', () => {
		const a = ask();
		const seen = new Map<string, Pace>();
		learnPace(a.paces, 'nova', 90, 10);
		expect(paceOf(a, 'nova', null, seen)).toBeCloseTo(9, 5);
		const b = ask(); // the next reply: this visit still knows her
		learnPace(seen, 'nova', 90, 10);
		expect(paceOf(b, 'Nova', null, seen)).toBeCloseTo(9, 5); // names in one form
	});

	it('this reply’s own takes lead, then the rig’s measure (its saying carries it), then this visit’s', () => {
		const a = ask();
		const seen = new Map<string, Pace>();
		learnPace(seen, 'nova', 120, 10); // an older visit's nova: 12 a second
		expect(paceOf(a, 'nova', 9.6, seen)).toBe(9.6); // the rig knows her better than an older visit
		learnPace(a.paces, 'nova', 50, 10); // today, in this reply, she runs 5 a second
		expect(paceOf(a, 'nova', 9.6, seen)).toBeCloseTo(5, 5);
	});

	it('a take cut short (or a stray number) never guides a guess', () => {
		const a = ask();
		learnPace(a.paces, 'petal', 60, 0.5); // 120 letters a second: a broken take's seconds
		learnPace(a.paces, 'petal', 10, 0.2); // too short to say
		expect(a.paces.size).toBe(0);
		expect(paceOf(a, 'petal', 400, new Map())).toBe(14); // the rig's number out of reach: ignored
	});

	it('the newest minute weighs most (older seconds halve away)', () => {
		const m = new Map<string, Pace>();
		learnPace(m, 'petal', 900, 60); // 15 a second for a minute
		learnPace(m, 'petal', 100, 10); // then 10 a second
		const p = m.get('petal')!;
		expect(p.secs).toBeLessThanOrEqual(60);
		expect(p.chars / p.secs).toBeCloseTo(1000 / 70, 5);
	});

	it('a voice never named (an older rig): the ask’s own pace, as A47 had it', () => {
		const a = ask();
		a.pace = { chars: 160, secs: 10 };
		expect(paceOf(a, null, null, new Map())).toBe(16);
		expect(paceOf(a, '', null, new Map())).toBe(16);
	});
});

const base = {
	seq: 1, kind: 'stream', mid: 'm1', part: 1, order: 2, take: 1, screen: 's1', voice: 'nova', from: null
} as const;
const lay = (over: Record<string, unknown> = {}) =>
	trailMove({ ...base, cur: 4.1, start: 4.0, duration: 4.0, estimated: true, row: 1, lead: null, road: 4000, p: null, why: 'sounding', what: 'lay', ...over } as never);
const place = (over: Record<string, unknown> = {}) =>
	trailMove({ ...base, cur: 4.1, start: 4.0, duration: 4.0, estimated: true, row: 1, lead: 100, road: 4000, p: 0.025, why: 'clock', what: 'place', ...over } as never);
const time = (over: Record<string, unknown>) =>
	trailMove({ ...base, estimated: false, row: 1, why: 'sounding', what: 'time', ...over } as never);

describe('A55 · the flight recorder sees a drift', () => {
	beforeEach(() => trailLogReset());

	it('a guess too short: the lead ran ahead and waited (drift, with the guessed and true lengths)', () => {
		lay();
		place();
		// the take is over: 6.8 s true; the lead stood at the end of its 4 s road (all of it), her voice 4.1 s in
		const m = time({ cur: 8.1, start: 4.0, duration: 6.8, road: 6800, lead: 6800, p: 1 });
		expect(m.odd).toBe('drift');
		expect(m.cause).toMatch(/guessed while she heard it in nova \(4\.00 s guessed, 6\.80 s true\)/);
		expect(m.cause).toMatch(/ahead of her voice by 2\.70 s/);
		expect(trailCounts()).toMatchObject({ odd: 1, drift: 1, back: 0, jump: 0 });
		expect(trailOdd()[0].move.n).toBe(m.n);
		expect(trailSnapshot().counts.drift).toBe(1);
	});

	it('a guess too long: the lead lagged and hopped (drift behind)', () => {
		lay();
		place();
		const m = time({ cur: 6.0, start: 4.0, duration: 2.6, road: 2600, lead: 1300, p: 0.5 });
		expect(m.odd).toBe('drift');
		expect(m.cause).toMatch(/behind her voice by 0\.70 s/);
	});

	it(`within ${DRIFT_S} s of her voice: no drift`, () => {
		lay();
		place();
		const m = time({ cur: 6.0, start: 4.0, duration: 4.2, road: 4200, lead: 2100, p: 0.5 });
		expect(m.odd).toBeUndefined();
		expect(trailCounts().odd).toBe(0);
	});

	it('her seek on the way: never a drift (the next pin meets her)', () => {
		lay();
		place();
		const m = time({ cur: 9.0, start: 4.0, duration: 6.8, road: 6800, lead: 1000, p: 0.15, why: 'seek' });
		expect(m.odd).toBeUndefined();
	});

	it('a time move never changes where the lead was last drawn (back and jump hold as before)', () => {
		lay();
		place({ lead: 2000, p: 0.5, cur: 6.0 });
		time({ cur: 6.05, start: 4.0, duration: 4.0, road: 4000, lead: 2000, p: 0.5 });
		const back = trailMove({ ...base, cur: 6.1, start: 4.0, duration: 4.0, estimated: false, row: 1, lead: 1000, road: 4000, p: 0.25, from: 0.5, why: 'clock', what: 'catch' } as never);
		expect(back.odd).toBe('back');
	});
});
