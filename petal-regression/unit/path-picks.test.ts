// 🧪 item 3 (dec 16) · her picks in plain words, as the ledger last said them: held by her hand, held already (its
// source in her words), confirmed, taken back, heard, refused (and refused again at its replay, the replay's word
// first), waiting · the word before the ledger's record spoke, told as a story · the tally, only what's there
import { describe, expect, it } from 'vitest';

import { pickTally, pickWords, wasWords } from '$lib/utils/petal-path-picks';

describe('her picks as the ledger holds them', () => {
	it('says how the ledger holds a pick', () => {
		expect(pickWords({ state: 'held', ledger: { how: 'hand' } })).toBe('the ledger holds it · a pair by your hand');
		expect(pickWords({ state: 'held', ledger: { how: 'already', already: 'thumbs' } })).toBe(
			'the ledger holds it · it held this pair already (your thumbs)'
		);
		expect(pickWords({ state: 'held', ledger: { how: 'already', already: 'a-new-source' } })).toBe(
			'the ledger holds it · it held this pair already (a-new-source)'
		);
		expect(pickWords({ state: 'held', ledger: { how: 'confirmed' } })).toBe('the ledger holds it · your word confirmed it');
		expect(pickWords({ state: 'held' })).toBe('the ledger holds it · your word confirmed it');
		expect(pickWords({ state: 'withdrawn' })).toBe('taken back later · the ledger keeps your no');
		expect(pickWords({ state: 'sent' })).toBe('the ledger heard your pick');
	});

	it('says a refusal with its why, and a refusal again at the replay with the replay’s why', () => {
		expect(pickWords({ state: 'refused', why: 'the two replies don’t share the parent' })).toBe(
			'the ledger didn’t take it · the two replies don’t share the parent'
		);
		expect(pickWords({ state: 'refused', why: 'first why', ledger: { replay: 'refused', why: 'its replay’s why' } })).toBe(
			'the ledger didn’t take it · its replay’s why · nor when it tried again'
		);
		expect(pickWords({ state: 'refused' })).toBe('the ledger didn’t take it');
		expect(pickWords({ state: 'waiting', why: 'the ledger is away' })).toBe('waits for the ledger · the ledger is away');
	});

	it('tells the word before as a story, only once the ledger has spoken', () => {
		expect(wasWords({ state: 'held', was: 'refused' })).toBe('once refused');
		expect(wasWords({ state: 'withdrawn', was: 'waiting' })).toBe('once waiting');
		expect(wasWords({ state: 'held', was: 'sent' })).toBe('');
		expect(wasWords({ state: 'refused', was: 'waiting' })).toBe('');
		expect(wasWords({ state: 'held' })).toBe('');
	});

	it('tallies only what is there', () => {
		expect(pickTally({ held: 3, sent: 0, waiting: 1, refused: 2, withdrawn: 1, all: 7 })).toBe(
			'the ledger holds 3 · 1 waits · 2 not taken · 1 taken back'
		);
		expect(pickTally({ waiting: 2 })).toBe('2 wait');
		expect(pickTally({})).toBe('');
		expect(pickTally(undefined)).toBe('');
	});
});
