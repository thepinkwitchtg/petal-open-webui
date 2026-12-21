// 🧪 a line spoken on its last chance, on the page: the rig's `fallback: "loose"` is read on a `saying` and on a
// `sentence` (never guessed from anything else), and the small line a reply wears says it in plain words
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ AUDIO_API_BASE_URL: '/api/v1/audio', WEBUI_API_BASE_URL: '/api/v1' }));
vi.mock('$lib/utils/petal-ring', () => ({ ringContext: vi.fn(), ringNote: vi.fn(), ringSnapshot: vi.fn(), ringTap: vi.fn() }));
vi.mock('$lib/utils/petal-trail-log', () => ({ trailSnapshot: vi.fn() }));
vi.mock('$lib/utils/petal-floor-mark', () => ({ markFloor: vi.fn() }));

import { looseKey, looseWords, voiceEvent } from '$lib/utils/petalStream';

describe('a line on its last chance', () => {
	it('read from the rig on a saying and on a sentence', () => {
		const saying = voiceEvent({ type: 'saying', message_id: 'm1', idx: 3, text: 'She walks the path barefoot', start: 4.2, fallback: 'loose' });
		const sentence = voiceEvent({ message_id: 'm1', idx: 3, text: 'x', start: 4.2, duration: 3.1, fallback: 'loose' }, 'sentence');
		expect(saying && 'loose' in saying && saying.loose).toBe(true);
		expect(sentence && 'loose' in sentence && sentence.loose).toBe(true);
	});
	it('never guessed: no fallback, or another one, is no mark', () => {
		for (const fallback of [undefined, 'silence', 'LOOSE', true, 1]) {
			const e = voiceEvent({ type: 'saying', message_id: 'm1', idx: 0, text: 'x', start: 0, fallback });
			expect(e && 'loose' in e).toBe(false);
		}
	});
	it('the small line a reply wears, in plain words', () => {
		expect(looseWords(0)).toBe('');
		expect(looseWords(undefined)).toBe('');
		expect(looseWords(1)).toBe('one line nearly got skipped: her voice said it on its last chance');
		expect(looseWords(3)).toBe('3 lines nearly got skipped: her voice said them on their last chance');
		expect(looseKey('m1', 3)).toBe('m1#3');
	});
});
