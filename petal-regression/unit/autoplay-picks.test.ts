// 🧪 A55 · picks read aloud never replay what she just heard: every order of her 💗, desktop and phone (petal-regression)
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { get } from 'svelte/store';

// ── a page-shaped world for a node test ────────────────────────────────────────────────────────────────────────
const mem = new Map<string, string>();
let phone = false;
Object.assign(globalThis, {
	window: globalThis,
	document: { addEventListener() {}, removeEventListener() {}, visibilityState: 'visible' },
	localStorage: {
		getItem: (k: string) => (mem.has(k) ? mem.get(k)! : null),
		setItem: (k: string, v: string) => void mem.set(k, String(v)),
		removeItem: (k: string) => void mem.delete(k)
	},
	matchMedia: (q: string) => ({ matches: q.includes('coarse') ? phone : q.includes('hover: hover') ? !phone : false }),
	BroadcastChannel: class {
		onmessage: unknown = null;
		postMessage() {}
		close() {}
	}
});

vi.mock('$lib/constants', () => ({ AUDIO_API_BASE_URL: '/api/v1/audio' }));
vi.mock('$lib/utils', () => ({ getMessageContentParts: (s: string) => [s] }));
const tick = (ms = 5) => new Promise((r) => setTimeout(r, ms));
type World = typeof import('./world');
type Auto = typeof import('$lib/utils/petal-autoplay');
let w: World;
let ap: Auto;

async function fresh(device: 'desktop' | 'phone', ear = true) {
	vi.resetModules();
	mem.clear();
	mem.set('petal-autoplay', 'writing');
	if (ear) mem.set('petal-earphones', 'on');
	phone = device === 'phone';
	const world = (w = await import('./world')); // a fresh world for each test (its stores, its calls)
	vi.doMock('$lib/stores', () => ({ config: world.config, settings: world.settings }));
	vi.doMock('$lib/utils/petalStream', () => ({
		cutPetalStream: world.cutPetalStream,
		hearingReply: world.hearingReply,
		petalStreamAudio: () => null,
		petalStreamEnabled: () => true,
		petalStreamParts: (c: string) =>
			c
				.split(/(?<=[.!?])\s+/)
				.filter(Boolean)
				.map((text) => ({ text, para_end: false })),
		playPetalStream: world.playPetalStream,
		stopPetalStream: (c: string) => world.stopVoice(c),
		unlockPetalStream: () => {},
		voiceNow: world.voiceNow,
		voiceThread: world.voiceThread
	}));
	vi.doMock('$lib/utils/petal-voice', () => ({
		playReply: world.playReply,
		replyOf: world.replyOf,
		setLivePlayer: () => {},
		stopAllVoice: world.stopVoice,
		voiceUI: world.voiceUI
	}));
	ap = (await import('$lib/utils/petal-autoplay')) as Auto;
	ap.installAutoplay();
}

const LEFT = 'Left one. Left two.';
const RIGHT = 'Right one. Right two.';
/** a pick read aloud (A38 · A45): one stream reads the left side, then the right, each after its cue */
async function pickReadAloud() {
	w.reply('A', LEFT, { pair: ['A', 'B'] });
	w.reply('B', RIGHT, { pair: ['A', 'B'] });
	ap.bornHere('A');
	ap.bornHere('B');
	ap.grew('A', LEFT, true, 'P');
	ap.grew('B', RIGHT, true, 'P');
	await tick();
	expect(w.calls.play).toHaveLength(1);
	expect(w.calls.play[0].follow.map((s: { message_id: string }) => s.message_id)).toEqual(['A', 'B']);
	expect(ap.readingNow()).toMatchObject({ a: 'A', b: 'B', chosen: null });
}
/** her 💗, as Chat does it: picked() first, then after-she-finishes is asked */
function keep(id: string) {
	const took = ap.picked(id);
	const after = ap.autoAfter(id, 'P');
	return { took, after };
}
const lastStop = () => w.calls.stop.at(-1) ?? '';
const nowPlays = () => get(w.voiceUI).state !== 'idle';

for (const device of ['desktop', 'phone'] as const) {
	describe(`A55 · ${device} · a pick read aloud`, () => {
		beforeEach(async () => {
			await fresh(device);
			await pickReadAloud();
		});

		it('left heard to its end, right playing → keep LEFT: the right stops, nothing replays', async () => {
			w.sounds('A');
			w.sounds('B'); // her player reached the right side (its cue): the left was carried to its last word
			const { took, after } = keep('A');
			expect(took).toBe(true);
			expect(after).toBe(false);
			expect(lastStop()).toMatch(/already heard to its end/);
			expect(nowPlays()).toBe(false);
			await tick(30);
			expect(w.calls.play).toHaveLength(1); // no new stream: the left is never read again
			expect(w.calls.playReply).toHaveLength(0);
			expect(ap.readingNow()).toBeNull();
		});

		it('left heard to its end, right playing → keep RIGHT: it plays on, the rig reads nothing after it', async () => {
			w.sounds('A');
			w.sounds('B');
			const { took, after } = keep('B');
			expect(took).toBe(true);
			expect(after).toBe(false);
			expect(w.calls.stop).toHaveLength(0);
			expect(w.calls.cut).toEqual([{ feed: 'feed1', message_id: 'B' }]);
			expect(nowPlays()).toBe(true);
			await tick(30);
			expect(w.calls.play).toHaveLength(1);
		});

		it('right mid-sentence → keep LEFT (heard): it stops mid-sentence, nothing more plays, ever', async () => {
			w.sounds('A');
			w.sounds('B');
			w.sounds('B'); // still inside her right side's first sentence
			expect(keep('A')).toEqual({ took: true, after: false });
			expect(nowPlays()).toBe(false);
			await tick(300); // past autoplay's look at a growing reply (THROTTLE_MS): nothing wakes
			expect(w.calls.play).toHaveLength(1);
			expect(w.calls.playReply).toHaveLength(0);
			expect(ap.writingNow()).toBeNull();
		});

		it('left just finished, the quiet before the right cue → keep LEFT: the one she hears, the stream ends where the right begins', async () => {
			w.sounds('A'); // her player is still in the left side (its last sample, or the quiet after it)
			const { took } = keep('A');
			expect(took).toBe(true);
			expect(w.calls.stop).toHaveLength(0);
			expect(w.calls.cut).toEqual([{ feed: 'feed1', message_id: 'A' }]);
			await tick(30);
			expect(w.calls.play).toHaveLength(1);
		});

		it('left mid-sentence (neither heard) → keep RIGHT: the left stops, the right plays from its start', async () => {
			w.sounds('A');
			const { took, after } = keep('B');
			expect(took).toBe(true);
			expect(after).toBe(false);
			expect(lastStop()).toMatch(/picked the other reply/);
			await tick(30);
			expect(w.calls.play).toHaveLength(2);
			expect(w.calls.play[1].meta.message_id).toBe('B');
			expect(w.calls.play[1].follow.map((s: { message_id: string }) => s.message_id)).toEqual(['B']);
		});

		it('left mid-sentence (neither heard) → keep LEFT: it plays on, nothing restarts', async () => {
			w.sounds('A');
			expect(keep('A').took).toBe(true);
			expect(w.calls.stop).toHaveLength(0);
			expect(w.calls.cut).toEqual([{ feed: 'feed1', message_id: 'A' }]);
			await tick(30);
			expect(w.calls.play).toHaveLength(1);
		});

		it('her cue one (neither heard) → keep RIGHT: from its start · keep LEFT: plays on', async () => {
			// the cue carries the left side's id (A46: idx -1, never in the reply's words)
			w.sounds('A');
			expect(keep('B').took).toBe(true);
			await tick(30);
			expect(w.calls.play).toHaveLength(2);
		});

		it('both heard to their end → keep either: nothing replays', async () => {
			w.sounds('A');
			w.sounds('B');
			w.endsNatural();
			expect(ap.readingNow()).toBeNull();
			for (const id of ['A', 'B']) {
				const { took, after } = keep(id);
				expect(took).toBe(true);
				expect(after).toBe(false);
			}
			await tick(30);
			expect(w.calls.play).toHaveLength(1);
			expect(w.calls.stop).toHaveLength(0);
		});

		it('🧵 a heal mid-read (A54: a new stream for the same reading) → the record follows it: keep LEFT after the right began stops it, nothing replays', async () => {
			w.sounds('A');
			w.heals(); // the stream broke in the left side and picked up where it broke, under a new id
			w.sounds('A');
			w.sounds('B');
			const { took, after } = keep('A');
			expect(took).toBe(true);
			expect(after).toBe(false);
			expect(lastStop()).toMatch(/already heard to its end/);
			await tick(30);
			expect(w.calls.play).toHaveLength(1);
		});

		it('🧵 a heal mid-read → her 💗 on the side she hears still reaches the stream that plays now', async () => {
			w.sounds('A');
			w.heals();
			w.sounds('B');
			expect(keep('B').took).toBe(true);
			expect(w.calls.cut).toEqual([{ feed: 'feed2', message_id: 'B' }]);
		});

		it('A53 unchanged · once nothing reads, a side heard to its end by itself is kept, never replayed', async () => {
			w.sounds('A');
			w.sounds('B');
			w.endsNatural();
			expect(keep('B')).toEqual({ took: true, after: false });
		});
	});
}

describe('A55 · phone without earphones', () => {
	it('autoplay is off there: nothing reads a pick, her 💗 plays nothing by itself', async () => {
		await fresh('phone', false);
		w.reply('A', LEFT, { pair: ['A', 'B'] });
		w.reply('B', RIGHT, { pair: ['A', 'B'] });
		ap.bornHere('A');
		ap.bornHere('B');
		ap.grew('A', LEFT, true, 'P');
		ap.grew('B', RIGHT, true, 'P');
		await tick();
		expect(w.calls.play).toHaveLength(0);
		expect(keep('A')).toEqual({ took: false, after: false });
	});
});

describe('A55 · after she finishes (autoplay "finished")', () => {
	it('the same rule: left heard, right playing, keep LEFT → stops, nothing replays', async () => {
		await fresh('desktop');
		mem.set('petal-autoplay', 'finished');
		ap.setAutoMode('finished');
		await pickReadAloud();
		w.sounds('A');
		w.sounds('B');
		expect(keep('A')).toEqual({ took: true, after: false });
		expect(nowPlays()).toBe(false);
		await tick(30);
		expect(w.calls.play).toHaveLength(1);
	});
});
