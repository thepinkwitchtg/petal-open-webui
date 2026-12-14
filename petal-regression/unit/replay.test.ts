// 🧪 A62 · replay a reply, the page's side: the stamp read only when the rig wrote one · her keep in whole days ·
// what a replay says in plain words (matched exactly, how far it went the same, where it stands, alone or not) · the
// seed and params in one short line
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));

import {
	aloneWords,
	keepDaysOf,
	paramsLine,
	pending,
	runLabel,
	stampOf,
	stateWords,
	verdictWords,
	type ReplayRun
} from '$lib/utils/petal-replay';

const SHA = 'a'.repeat(64);
const run = (over: Partial<ReplayRun>): ReplayRun => ({
	id: 'r1',
	served: 'base',
	state: 'done',
	at: 1,
	content: '',
	alone: true,
	verdict: null,
	against: 'raw',
	...over
});

describe('A62 · the stamp', () => {
	it('reads only a stamp the rig wrote (a 64-hex request sha)', () => {
		expect(stampOf({ petal_replay: { seed: 3, model: 'base', params: {}, wore: null, request_sha: SHA } })?.seed).toBe(3);
		expect(stampOf({ petal_replay: { request_sha: 'abc' } })).toBeNull();
		expect(stampOf({ petal_replay: 'x' })).toBeNull();
		expect(stampOf({})).toBeNull();
		expect(stampOf(null)).toBeNull();
	});
});

describe('A62 · her keep', () => {
	it('whole days from 1, or everything', () => {
		expect(keepDaysOf({})).toBeNull();
		expect(keepDaysOf({ petalReplay: { keep_days: null } })).toBeNull();
		expect(keepDaysOf({ petalReplay: { keep_days: 7 } })).toBe(7);
		expect(keepDaysOf({ petalReplay: { keep_days: 7.6 } })).toBe(8);
		expect(keepDaysOf({ petalReplay: { keep_days: 0 } })).toBeNull();
		expect(keepDaysOf({ petalReplay: { keep_days: '7' } })).toBeNull();
		expect(keepDaysOf({ petalReplay: { keep_days: 1e9 } })).toBe(36500);
	});
});

describe('A62 · in plain words', () => {
	it('the same, or how far it went', () => {
		expect(verdictWords(run({ verdict: { same: true, words: 40 } }))).toBe('matched exactly');
		expect(verdictWords(run({ verdict: { same: false, same_words: 41, alike: 0.864 } }))).toBe(
			'the same for 41 words, then it parted · 86 % alike'
		);
		expect(verdictWords(run({ verdict: { same: false, same_words: 1, alike: 0.5 } }))).toBe(
			'the same for 1 word, then it parted · 50 % alike'
		);
		expect(verdictWords(run({ verdict: { same: false, same_words: 0, alike: 0.1 } }))).toBe(
			'parted from the first word · 10 % alike'
		);
		expect(verdictWords(run({ verdict: { same: false, same_words: 3, spacing_only: true, alike: 1 } }))).toBe(
			'the same words, only the spacing differs'
		);
		expect(verdictWords(run({ verdict: { same: true }, against: 'saved' }))).toBe(
			'matched exactly · compared with the reply as saved'
		);
		expect(verdictWords(run({ verdict: { same: false, same_words: 2, alike: 0.4, original_cut: true } }))).toBe(
			'the same for 2 words, then it parted · 40 % alike · the first one was cut short'
		);
	});
	it('another model, or not yet done: nothing to compare', () => {
		expect(verdictWords(run({ verdict: null }))).toBe('');
		expect(verdictWords(run({ state: 'running', verdict: { same: true } }))).toBe('');
	});
	it('where it stands', () => {
		expect(stateWords(run({ state: 'queued' }))).toBe('waiting its turn');
		expect(stateWords(run({ state: 'waiting', why: 'vLLM is busy' }))).toBe('waiting · vLLM is busy');
		expect(stateWords(run({ state: 'running' }))).toBe('replaying…');
		expect(stateWords(run({ state: 'done' }))).toBe('');
		expect(stateWords(run({ state: 'error', why: 'the model answered 404' }))).toBe('the model answered 404');
		expect(aloneWords(true)).toBe('alone');
		expect(aloneWords(false)).toBe('not alone: something else ran beside it');
		expect(aloneWords(null)).toBe('');
		expect(pending([run({ state: 'done' }), run({ state: 'waiting' })])).toBe(true);
		expect(pending([run({ state: 'done' }), run({ state: 'stopped' })])).toBe(false);
	});
	it('its seed and params in one line, objects left out', () => {
		expect(
			paramsLine({ seed: 12, drawn: true, params: { temperature: 0.8, top_p: 0.95, max_tokens: 4096, chat_template_kwargs: {} } })
		).toBe('seed 12 (drawn) · temp 0.8 · top_p 0.95 · max 4096');
		expect(paramsLine({ seed: null, params: {} })).toBe('no seed');
	});
	it('labels say the name, and when it is the same model', () => {
		expect(runLabel(run({ served: 'base', started_at: null, at: 0 }), 'base')).toBe('base · the same model');
		expect(runLabel(run({ served: 'lora', started_at: null, at: 0 }), 'base')).toBe('lora');
	});
});
