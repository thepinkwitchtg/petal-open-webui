// 🧪 ROW-TIDY (dec 17) · the reply's row and its ⋯: her places read back (only actions the row knows, only row or
// more), the defaults (thumbs, copy, regenerate, read aloud, edit, continue on the row; the rest in ⋯), an action the
// row doesn't know waits in ⋯ (A57), a move kept per device and her default kept as no entry at all, back to how it
// began, the tally, and the spill order (every action in it, thumbs last)
import { beforeEach, describe, expect, it, vi } from 'vitest';

const store = new Map<string, string>();
vi.stubGlobal('window', {});
vi.stubGlobal('localStorage', {
	getItem: (k: string) => (store.has(k) ? (store.get(k) as string) : null),
	setItem: (k: string, v: string) => void store.set(k, String(v)),
	removeItem: (k: string) => void store.delete(k)
});

const row = await import('$lib/utils/petal-row');
const { get } = await import('svelte/store');

describe('the reply’s row', () => {
	beforeEach(() => {
		store.clear();
		row.resetPlaces();
	});

	it('keeps the everyday ones on the row and the rest in ⋯ until she moves them', () => {
		const on = row.ROW_ACTS.filter((a) => row.placeOf(a.id, {}) === 'row').map((a) => a.id);
		expect(on).toEqual(['edit', 'mend', 'copy', 'read', 'thumbs', 'continue', 'regenerate']); // ✂️ only on a broken reply
		for (const id of ['replay', 'eyes', 'fork', 'aside', 'orbit', 'flag', 'info', 'delete', 'actions', 'note', 'code'])
			expect(row.placeOf(id, {})).toBe('more');
	});

	it('lets an action it doesn’t know wait in ⋯ (nothing new lands on the row by itself)', () => {
		expect(row.placeOf('something-new', {})).toBe('more');
		expect(row.placeOf('something-new', { 'something-new': 'row' })).toBe('row'); // only her own word puts it there
	});

	it('reads her places back, keeping only what the row knows', () => {
		expect(row.placesOf(null)).toEqual({});
		expect(row.placesOf('not json')).toEqual({});
		expect(row.placesOf('["eyes"]')).toEqual({});
		expect(row.placesOf(JSON.stringify({ eyes: 'row', copy: 'more', stranger: 'row', fork: 'sideways' }))).toEqual({
			eyes: 'row',
			copy: 'more'
		});
	});

	it('moves an action, keeps it on this device, and keeps her default as no entry at all', () => {
		expect(row.togglePlace('eyes')).toBe('row');
		expect(get(row.rowPlaces)).toEqual({ eyes: 'row' });
		expect(JSON.parse(store.get('petal-row-places') as string)).toEqual({ eyes: 'row' });
		expect(row.togglePlace('copy')).toBe('more');
		expect(row.togglePlace('eyes')).toBe('more'); // back to its default: its entry goes
		expect(get(row.rowPlaces)).toEqual({ copy: 'more' });
		row.setPlace('stranger', 'row'); // an action the row doesn't know is never kept
		expect(get(row.rowPlaces)).toEqual({ copy: 'more' });
	});

	it('goes back to how it began', () => {
		row.togglePlace('replay');
		row.togglePlace('thumbs');
		row.resetPlaces();
		expect(get(row.rowPlaces)).toEqual({});
		expect(store.has('petal-row-places')).toBe(false);
	});

	it('counts the row and the ⋯', () => {
		expect(row.tallyOf({})).toEqual({ row: 7, more: 11 }); // ☁️ A-CLOUD-b · 📦 the code zip waits in ⋯ too
		expect(row.tallyOf({ eyes: 'row', copy: 'more' })).toEqual({ row: 7, more: 11 });
		expect(row.tallyOf({ eyes: 'row' })).toEqual({ row: 8, more: 10 });
		expect(row.tallyOf({ mend: 'more' })).toEqual({ row: 6, more: 12 }); // ✂️ moves to ⋯ like any other
	});

	it('spills every action in its order when her phone’s row is full, her thumbs last', () => {
		expect([...row.SPILL].sort()).toEqual(row.ROW_ACTS.map((a) => a.id).sort());
		expect(row.SPILL[row.SPILL.length - 1]).toBe('thumbs');
		expect(row.SPILL.indexOf('replay')).toBeLessThan(row.SPILL.indexOf('copy'));
	});
});
