// 🧪 HUSH-THUMB · her thumb wakes Petal's whisper, on the page: every thumb's tap asks hush at once (no note), her
// note's save asks again with her note's words (never the reason, the 1–10 or the thumb), a note saved without words
// asks nothing, a pick wakes nothing, and no 🌸 hush on the page means no whisper (nothing written ahead of time)
import { afterEach, describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
vi.mock('svelte-sonner', () => ({ toast: Object.assign(vi.fn(), { message: vi.fn(), success: vi.fn(), error: vi.fn(), dismiss: vi.fn() }) }));
vi.mock('$lib/utils/petal-toast-touch', () => ({ PETAL_TOAST_MS: { action: 8000 } }));
vi.mock('$lib/utils/petal-type', () => ({ typeMs: () => 0 }));

import { NOTE_MAX, noteOf, whisperFor, type Verdict } from '$lib/utils/petal-thumbs';

const verdict = (over: Partial<Verdict> = {}): Verdict => ({
	chat_id: 'c-1',
	message_id: 'm-1',
	feedback_id: null,
	annotation: { rating: 1 },
	model_id: 'petal-card',
	sibling_model_ids: null,
	meta: {},
	...over
});

const g = globalThis as unknown as { window?: unknown };
const withHush = (answer: unknown = true) => {
	const thumb = vi.fn(() => answer);
	g.window = { petalHush: { thumb } };
	return thumb;
};

afterEach(() => {
	delete g.window;
});

describe('HUSH-THUMB · her note, as it goes along', () => {
	it('her words only, trimmed, at most NOTE_MAX characters', () => {
		expect(noteOf({ comment: '  the garden felt alive  ', reason: 'accurate', details: { rating: 9 } })).toBe(
			'the garden felt alive'
		);
		expect(noteOf({ comment: 'x'.repeat(NOTE_MAX + 50) }).length).toBe(NOTE_MAX);
		expect(noteOf({ rating: 1 })).toBe('');
		expect(noteOf({ comment: 3 })).toBe('');
		expect(noteOf(null)).toBe('');
	});
});

describe('HUSH-THUMB · her thumb wakes the whisper', () => {
	it('a thumb asks at once, with no note, on the reply she rated', () => {
		const thumb = withHush();
		expect(whisperFor(verdict({ thumb: true, annotation: { rating: -1, comment: 'old words' } }))).toBe(true);
		expect(thumb).toHaveBeenCalledWith({ chatId: 'c-1', messageId: 'm-1', model: 'petal-card' });
	});
	it("her note's save asks again with her words, never the verdict", () => {
		const thumb = withHush();
		const v = verdict({ annotation: { rating: 1, reason: 'accurate', details: { rating: 10 }, comment: ' so tender ' } });
		expect(whisperFor(v)).toBe(true);
		const sent = thumb.mock.calls[0][0] as Record<string, unknown>;
		expect(sent).toEqual({ chatId: 'c-1', messageId: 'm-1', model: 'petal-card', note: 'so tender' });
		expect(JSON.stringify(sent)).not.toMatch(/rating|accurate|reason|details/);
	});
	it('a note saved without words asks nothing · a pick wakes nothing', () => {
		const thumb = withHush();
		expect(whisperFor(verdict({ annotation: { rating: 1, reason: 'accurate' } }))).toBe(false);
		expect(whisperFor(verdict({ thumb: true, pick: true }))).toBe(false);
		expect(thumb).not.toHaveBeenCalled();
	});
	it('no 🌸 hush on the page, or hush that cannot show it: no whisper, nothing written ahead of time', () => {
		expect(whisperFor(verdict({ thumb: true }))).toBe(false);
		g.window = {};
		expect(whisperFor(verdict({ thumb: true }))).toBe(false);
		withHush(false);
		expect(whisperFor(verdict({ thumb: true }))).toBe(false);
		g.window = {
			petalHush: {
				thumb: () => {
					throw new Error('broken');
				}
			}
		};
		expect(whisperFor(verdict({ thumb: true }))).toBe(false);
	});
});
