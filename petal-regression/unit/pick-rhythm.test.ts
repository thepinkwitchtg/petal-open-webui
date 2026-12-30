// 🧪 A-SKIN (dec 30) · the random pick still fires: her share over many sends (22 in 100, never two in a row), every Nth
// turn since the last one, each thing that holds a pick back and the words her console says it in, and the tally that
// keeps the count on her page (reasons and numbers only)
import { beforeEach, describe, expect, it, vi } from 'vitest';

// the pick module's heavy neighbours (as echo.test.ts mocks them)
vi.mock('$lib/utils', () => ({ createMessagesList: () => [], removeAllDetails: (s: string) => s }));
vi.mock('$lib/components/chat/Messages/structuredOutput', () => ({ getOutputText: () => '' }));
vi.mock('$lib/utils/petal-sight', () => ({ watchSight: () => () => {} }));

const P = await import('$lib/utils/petal-pick');

/** a small seeded roll (mulberry32): the same sends every run */
const rolls = (seed: number) => () => {
	seed = (seed + 0x6d2b79f5) | 0;
	let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
	t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
	return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const reply = (id: string, pick = false) => ({
	id,
	role: 'assistant',
	content: 'a reply of hers',
	done: true,
	...(pick ? { petal_pick: { pair: [id, `${id}-b`], slot: 0 } } : {})
});
const base = { asked: false, temp: false, voice: false, call: false, models: 1, acting: false, mode: null, branch: [] };
const share = P.rulesOf({ petalPick: { on: true, rhythm: 'share', share: 22 } });

describe('her share', () => {
	it('fires on 22 in 100 of the sends that may ask (never right after a pick, so about 18 in 100 of all)', () => {
		const roll = rolls(22);
		let last = false;
		let picks = 0;
		let could = 0;
		let twice = 0;
		const n = 40000;
		for (let i = 0; i < n; i++) {
			const d = P.decidePick(share, { ...base, branch: [reply(`m${i}`, last)] as never, rng: roll });
			if (!last) could += 1;
			if (last && d.pick) twice += 1;
			if (d.pick) picks += 1;
			last = d.pick;
		}
		expect(twice).toBe(0);
		expect(picks / could).toBeGreaterThan(0.21);
		expect(picks / could).toBeLessThan(0.23);
		expect(picks / n).toBeGreaterThan(0.17);
		expect(picks / n).toBeLessThan(0.19);
	});
	it('rolls the page’s own dice when none are handed in, and 22 itself is over the line', () => {
		const dice = vi.spyOn(Math, 'random');
		dice.mockReturnValue(0.2199);
		expect(P.decidePick(share, base as never)).toEqual({ pick: true, why: 'her share (22%)' });
		dice.mockReturnValue(0.22);
		expect(P.decidePick(share, base as never)).toEqual({ pick: false, why: 'not this time (22%)' });
		dice.mockRestore();
	});
	it('a first message may be a pick too (nothing before it)', () => {
		expect(P.decidePick(share, { ...base, rng: () => 0 } as never).pick).toBe(true);
	});
});

describe('every Nth turn', () => {
	const every = P.rulesOf({ petalPick: { on: true, rhythm: 'every', every: 3 } });
	it('counts her turns since the last pick on this branch', () => {
		const branch = [] as unknown[];
		const got: boolean[] = [];
		for (let i = 0; i < 9; i++) {
			const d = P.decidePick(every, { ...base, branch: branch as never });
			got.push(d.pick);
			branch.push(reply(`m${i}`, d.pick));
		}
		expect(got).toEqual([false, false, true, false, false, true, false, false, true]);
	});
});

describe('what holds a pick back, in words', () => {
	const always = P.rulesOf({ petalPick: { on: true, rhythm: 'share', share: 100 } });
	it('each reason, and her own ask goes past her rhythm but never past a turn that could act', () => {
		const why = (over: Record<string, unknown>, rules = always) => P.decidePick(rules, { ...base, ...over } as never);
		expect(why({}).pick).toBe(true);
		expect(why({ temp: true }).why).toBe('a temporary chat never picks');
		expect(why({ call: true }).why).toBe('a call never picks');
		expect(why({ voice: true }).why).toBe('her voice is speaking');
		expect(why({ models: 2 }).why).toBe('more than one model answers');
		expect(why({ acting: true }).why).toContain('this turn could act');
		expect(why({}, P.rulesOf({})).why).toBe('her rhythm is off');
		expect(why({ mode: 'deep' }, P.rulesOf({ petalPick: { on: true, rhythm: 'share', share: 100, modes: { deep: false } } })).why).toBe('not in deep');
		expect(why({ branch: [reply('a', true)] }).why).toBe('never two picks in a row');
		expect(why({ asked: true }, P.rulesOf({}))).toEqual({ pick: true, why: 'she asked' });
		expect(why({ asked: true, branch: [reply('a', true)] }, P.rulesOf({})).pick).toBe(true);
		expect(why({ asked: true, acting: true }).pick).toBe(false);
	});
});

describe('the count her console keeps', () => {
	beforeEach(() => P.clearTally());
	it('one line a reason, numbers only, this page alone', () => {
		P.noteDecision({ pick: true, why: 'her share (22%)' });
		P.noteDecision({ pick: false, why: 'not this time (22%)' });
		P.noteDecision({ pick: false, why: 'not this time (22%)' });
		P.noteDecision({ pick: false, why: 'the reply should be short (~310 characters)' });
		P.noteDecision({ pick: false, why: 'the reply should be short (~95 characters)' });
		P.noteDecision({ pick: false, why: 'turn 1 of 5' });
		P.noteDecision({ pick: false, why: 'turn 2 of 5' });
		expect(P.pickTally()).toEqual({
			'her share (22%)': 1,
			'not this time (22%)': 2,
			'the reply should be short': 2,
			'not her turn yet (every 5)': 2
		});
	});
});
