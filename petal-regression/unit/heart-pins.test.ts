// 🧪 A39 · A57 · the heart's pins: the bar holds only what she pinned. the 🛰️ trail's send pins like any row,
// nothing new is pinned by default (the phone keeps only its 🎧), two at most (a third lets the oldest go)
import { get } from 'svelte/store';
import { describe, expect, it } from 'vitest';

import { heartPins, pinDefaults, pinsOf, PIN_MAX, togglePin } from '$lib/utils/petal-heart';

describe('the heart · her pins', () => {
	it('defaults: the 🎧 on the phone, nothing on the desktop · the trail never pinned by default', () => {
		expect(pinDefaults(true)).toEqual(['ear']);
		expect(pinDefaults(false)).toEqual([]);
		expect(pinsOf(null, true)).not.toContain('trail');
		expect(pinsOf(null, false)).not.toContain('trail');
	});
	it('reads the trail as a pin of hers', () => {
		expect(pinsOf(JSON.stringify(['trail']), false)).toEqual(['trail']);
		expect(pinsOf(JSON.stringify(['ear', 'trail']), true)).toEqual(['ear', 'trail']);
	});
	it('an empty list is hers (nothing on the bar), a broken one takes the defaults', () => {
		expect(pinsOf('[]', true)).toEqual([]);
		expect(pinsOf('{oops', true)).toEqual(['ear']);
		expect(pinsOf(JSON.stringify('trail'), false)).toEqual([]);
	});
	it('unknown names and doubles fall away, two at most (the newest kept)', () => {
		expect(pinsOf(JSON.stringify(['trail', 'trail', 'bell', 'mode', 'pick']), false)).toEqual(['mode', 'pick']);
		expect(PIN_MAX).toBe(2);
	});
	it('her 📌 brings the trail to the bar, a second tap lets it go, a third pin lets the oldest go', () => {
		heartPins.set([]);
		expect(togglePin('trail')).toEqual(['trail']);
		expect(togglePin('mode')).toEqual(['trail', 'mode']);
		expect(togglePin('pick')).toEqual(['mode', 'pick']);
		expect(togglePin('trail')).toEqual(['pick', 'trail']);
		expect(togglePin('trail')).toEqual(['pick']);
		expect(get(heartPins)).toEqual(['pick']);
	});
});
