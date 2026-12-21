// 🧪 A62c · fair comparisons, the page's side: texts split into words that keep their spacing · the opening every
// text shares counted once and where they part · each text's numbers in plain words (and a body's mean over its seeds)
// · how the quiet gate stood around a run, told plainly (an early opening said, and whether it reached a replay) · the
// same bytes again, the gate closed vs open · a replay's label with its seed and temperature
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));

import {
	gateWords,
	jobGateWords,
	meanOf,
	metricsWords,
	partAt,
	runLabel,
	sharedCount,
	tallyWords,
	tokens,
	type ReplayRun
} from '$lib/utils/petal-replay';

const run = (over: Partial<ReplayRun>): ReplayRun => ({
	id: 'r1',
	served: 'base',
	state: 'done',
	at: 0,
	content: '',
	alone: true,
	verdict: null,
	against: 'raw',
	...over
});

describe('A62c · the shared opening and where they part', () => {
	it('words keep the spacing after them, so a split never changes how it reads', () => {
		expect(tokens('She walks  the path.\nThen rain')).toEqual(['She ', 'walks  ', 'the ', 'path.\n', 'Then ', 'rain']);
		expect(tokens('').length).toBe(0);
		expect(tokens('  lead').join('')).toBe('lead');
	});
	it('counts the words every text opens with alike', () => {
		const a = 'She walks the path barefoot, counting stones.';
		expect(sharedCount([a, 'She walks the path slowly today.', 'She walks the path barefoot again.'])).toBe(4);
		expect(sharedCount([a, a])).toBe(tokens(a).length);
		expect(sharedCount([a, 'Another opening entirely.'])).toBe(0);
		expect(sharedCount([a])).toBe(0);
		expect(sharedCount([a, ''])).toBe(0);
		expect(sharedCount(['one two', 'one two three'])).toBe(2);
		expect(sharedCount(['one  two three', 'one two four'])).toBe(2); // the spacing alone never parts them
	});
	it('splits a text at the parting word', () => {
		expect(partAt('She walks the path slowly today.', 4)).toEqual({
			opening: 'She walks the path ',
			parting: 'slowly ',
			rest: 'today.'
		});
		expect(partAt('one two', 2)).toEqual({ opening: 'one two', parting: '', rest: '' });
		expect(partAt('one two', 0)).toEqual({ opening: '', parting: 'one ', rest: 'two' });
	});
});

describe('A62c · each text\'s numbers', () => {
	it('length · how many of its words the reply before used · the template score, a near copy said', () => {
		expect(metricsWords({ words: 42, chars: 230, overlap_prev: 0.127, template: 0.24 })).toBe(
			'42 words · shares 13 % of its words with the reply before · template 0.24'
		);
		expect(metricsWords({ words: 1, chars: 4, overlap_prev: 0, template: 0 })).toBe(
			'1 word · shares 0 % of its words with the reply before · template 0.00'
		);
		expect(metricsWords({ words: 80, chars: 400, overlap_prev: 0.91, template: 0.622, near_copy: true })).toBe(
			'80 words · shares 91 % of its words with the reply before · template 0.62 · a near copy of it'
		);
		expect(metricsWords({ words: 9, chars: 40, overlap_prev: null, template: null }, false)).toBe('9 words · no reply before it');
		expect(metricsWords({ words: 9, chars: 40, overlap_prev: null, template: null })).toBe('9 words');
		expect(metricsWords(null)).toBe('');
	});
	it("a body's mean over its seeds", () => {
		const m = meanOf([
			{ words: 10, chars: 50, overlap_prev: 0.2, template: null },
			{ words: 21, chars: 100, overlap_prev: 0.4, template: null },
			undefined
		]);
		expect(m?.words).toBe(16);
		expect(m?.chars).toBe(75);
		expect(m?.overlap_prev).toBeCloseTo(0.3);
		expect(m?.template).toBeNull();
		expect(meanOf([undefined])).toBeNull();
	});
});

describe('A62c · the quiet gate, told plainly', () => {
	it('closed around the run: holding while it runs, held after', () => {
		const g = { wanted: 'closed' as const, state: 'closed' as const, by: 'a62c', closed_at: 1, opened_at: 9 };
		expect(gateWords(g, ['closed', 'closed'], true)).toBe(
			'the quiet gate is holding every other ask while it runs, your own turns too'
		);
		expect(gateWords(g, ['closed', 'closed'])).toBe(
			'the quiet gate held every other ask while it ran (your own turns too), then opened'
		);
	});
	it('an early opening is said, and whether it reached a replay', () => {
		const g = { wanted: 'closed' as const, state: 'closed' as const, closed_at: 1, reopened_at: 3.4, after_s: 2.4,
			reopened_why: 'limit' as const };
		expect(gateWords(g, ['reopened', 'reopened'])).toBe(
			'the gate opened early after 2 s (its time limit ran out): 2 replays were not held alone'
		);
		expect(gateWords(g, ['closed', 'reopened'])).toBe(
			'the gate opened early after 2 s (its time limit ran out): one replay was not held alone'
		);
		expect(gateWords({ ...g, reopened_why: 'opened' }, ['closed'])).toBe(
			'the gate opened after 2 s (someone opened it) as the run ended: every replay was held alone'
		);
		expect(gateWords({ ...g, reopened_why: undefined, reopened_by: 'bench' }, ['reopened'])).toBe(
			'the gate opened early after 2 s (bench closed it next): one replay was not held alone'
		);
	});
	it("someone else's close, the gate left open, no gate at all", () => {
		expect(gateWords({ wanted: 'closed', state: 'held', by: 'bench' })).toBe('the gate was already closed by bench: kept as it was');
		expect(gateWords({ wanted: 'open', state: 'open' })).toBe('the gate left open: her day ran beside it');
		expect(gateWords({ wanted: 'closed', state: 'none', why: 'no quiet gate here' })).toBe('no quiet gate here');
		expect(gateWords({ wanted: 'closed' })).toBe('the gate closes when it begins');
		expect(gateWords(null)).toBe('');
	});
	it("a replay's own card", () => {
		expect(jobGateWords('closed')).toBe('held alone by the gate');
		expect(jobGateWords('reopened')).toBe('the gate had opened: not held alone');
		expect(jobGateWords('open')).toBe('the gate open');
		expect(jobGateWords('none')).toBe('');
		expect(jobGateWords(undefined)).toBe('');
	});
});

describe('A62c · the same bytes again', () => {
	it('matched, the gate closed vs open (reopened apart)', () => {
		expect(
			tallyWords({ closed: { same: 3, of: 3 }, open: { same: 1, of: 4 }, reopened: { same: 0, of: 0 } })
		).toBe('gate closed: 3 of 3 matched · gate open: 1 of 4 matched');
		expect(
			tallyWords({ closed: { same: 0, of: 0 }, open: { same: 0, of: 0 }, reopened: { same: 1, of: 2 } })
		).toBe('gate reopened mid-run: 1 of 2 matched');
		expect(tallyWords({ closed: { same: 0, of: 0 }, open: { same: 0, of: 0 }, reopened: { same: 0, of: 0 } })).toBe('');
		expect(tallyWords(null)).toBe('');
	});
	it("a replay's label says its seed, and temperature 0 when asked", () => {
		expect(runLabel(run({ served: 'base', seed: 42 }), 'base')).toBe('base · the same model · seed 42');
		expect(runLabel(run({ served: 'lora', seed: 7, temperature: 0 }), 'base')).toBe('lora · seed 7 · temperature 0');
		expect(runLabel(run({ served: 'lora', seed: 0, temperature: 'hers' }), 'base')).toBe('lora · seed 0');
	});
});
