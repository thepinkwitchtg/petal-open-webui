// 🧪 A60 · what a reply wore: its mark's words and its hover, read from its own stamp (never worked out again) · blind
// inside a pick until her 💗, then the sibling's value beside it
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/utils', () => ({ createMessagesList: () => [], removeAllDetails: (s: string) => s }));
vi.mock('$lib/components/chat/Messages/structuredOutput', () => ({ getOutputText: () => '' }));
vi.mock('$lib/utils/petal-sight', () => ({ watchSight: () => () => {} }));

import { besideOf, woreBy, woreName, woreOf, woreTip, woreValue } from '$lib/utils/petal-wore';

describe('A60 · the mark', () => {
	it('reads only the reply’s own stamp', () => {
		expect(woreOf({ petal_wore: { strength: 0.12, by: 'moment', string: 'rose-thread' } })).toEqual({
			strength: 0.12,
			by: 'moment',
			string: 'rose-thread'
		});
		expect(woreOf({ petal_pick: { baseline: { strength: 0.3 } } })).toBeNull(); // never guessed from anything else
		expect(woreOf({ petal_wore: 'x' })).toBeNull();
		expect(woreOf({ petal_wore: [1] })).toBeNull();
		expect(woreOf(null)).toBeNull();
	});

	it('says 0 too, up to four places, never a trailing zero', () => {
		expect(woreValue({ strength: 0 })).toBe('0');
		expect(woreValue({ strength: -0 })).toBe('0');
		expect(woreValue({ strength: 0.12 })).toBe('0.12');
		expect(woreValue({ strength: 0.0875 })).toBe('0.0875');
		expect(woreValue({ strength: 0.30000000004 })).toBe('0.3');
		expect(woreValue({ strength: null, unread: 'petal_steer' })).toBe('?');
		expect(woreValue(null)).toBe('?');
	});

	it('names what pulled and who chose it', () => {
		expect(woreName({ string: 'rose-thread', strength: 0.1 })).toBe('rose-thread');
		expect(woreName({ blend: 'dusk', strength: 0.2 })).toBe('dusk');
		expect(woreName({ strength: 0 })).toBe('no pull');
		expect(woreBy({ by: 'search' })).toBe('search');
		expect(woreBy({})).toBe('none');
		expect(woreTip({ string: 'rose-thread', strength: 0.12, by: 'moment' })).toBe('rose-thread · 0.12 · moment');
		expect(woreTip({ strength: 0, by: 'none' }, { string: 'rose-thread', strength: 0.12, by: 'moment' })).toBe(
			'no pull · 0 · none — beside it: rose-thread · 0.12 · moment'
		);
	});
});

describe('A60 · beside it, once she picked', () => {
	const pair = (picked: boolean) => ({
		messages: {
			a: {
				petal_pick: { pair: ['a', 'b'] },
				petal_wore: { string: 'rose-thread', strength: 0.12, by: 'moment' },
				...(picked ? { annotation: { petal_pick: true, rating: 1 } } : {})
			},
			b: {
				petal_pick: { pair: ['a', 'b'] },
				petal_wore: { strength: 0, by: 'none' },
				...(picked ? { annotation: { petal_pick: true, rating: -1 } } : {})
			},
			c: { petal_wore: { strength: 0, by: 'none' } }
		}
	});

	it('blind until her 💗', () => {
		expect(besideOf(pair(false), 'a')).toBeNull();
		expect(besideOf(pair(false), 'b')).toBeNull();
	});

	it('then each side names the other’s', () => {
		expect(besideOf(pair(true), 'a')).toEqual({ strength: 0, by: 'none' });
		expect(besideOf(pair(true), 'b')).toEqual({ string: 'rose-thread', strength: 0.12, by: 'moment' });
	});

	it('a reply that was never a pick has nothing beside it', () => {
		expect(besideOf(pair(true), 'c')).toBeNull();
		expect(besideOf(null, 'a')).toBeNull();
	});
});
