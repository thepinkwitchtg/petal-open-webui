// 🧪 A-MEND-b · her voice and the ✂️: a mended copy of a reply her voice already took is never spoken again (heard as it
// was written, heard after she finished, or still playing), a copy that took the original's place before her voice did
// is heard once · and a pick read aloud: her 💗 on the side she hears while its stream is still opening drops
// everything queued for the other side once the stream's feed is in hand (desktop and phone)
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { get } from 'svelte/store';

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

async function fresh(device: 'desktop' | 'phone', mode: 'writing' | 'finished' = 'writing') {
	vi.resetModules();
	mem.clear();
	mem.set('petal-autoplay', mode);
	mem.set('petal-earphones', 'on');
	phone = device === 'phone';
	const world = (w = await import('./world'));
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

const WORDS = 'She keeps you close. **_She holds you through the night.';
const MENDED = 'She keeps you close. **_She holds you through the night._**';
const spoken = () => w.calls.play.length + w.calls.playReply.length;
/** her message P, sent from this tab, and Petal's reply R to it */
function asked() {
	ap.askedHere('P');
	w.reply('R', WORDS, { finished: false });
	ap.bornHere('R');
}
/** the ✂️ copy C beside R, as the page draws it (it arrives whole) */
function copy() {
	w.reply('C', MENDED, { mendOf: 'R' });
	ap.grew('C', MENDED, true, 'P');
}

for (const device of ['desktop', 'phone'] as const) {
	describe(`A-MEND-b · ${device} · a mended copy and her voice`, () => {
		it('heard as it was written: the auto-✂️ copy made once her voice lets go is never spoken again', async () => {
			await fresh(device, 'writing');
			asked();
			ap.grew('R', WORDS, false, 'P');
			await tick(400); // a growing reply is looked at every 280 ms
			expect(w.calls.play).toHaveLength(1); // her voice reads it as it is written
			w.sounds('R');
			w.replyOf('R').finished = true;
			ap.grew('R', WORDS, true, 'P');
			w.endsNatural(); // heard to its end
			await tick();
			copy(); // Chat's mendWhenHeard: the copy becomes the leaf
			await tick(30);
			expect(spoken()).toBe(1);
			expect(ap.autoAfter('C', 'P')).toBe(false);
			expect(spoken()).toBe(1);
			const why = (globalThis as any).petalAutoplay.why as string[];
			expect(why.some((x) => x.includes('a mended copy of a reply her voice took: never spoken again'))).toBe(true);
		});

		it('still playing when her ✂️ makes the copy: it plays on as it was, the copy never after', async () => {
			await fresh(device, 'writing');
			asked();
			ap.grew('R', WORDS, false, 'P');
			await tick(400);
			w.sounds('R');
			copy(); // her ✂️ while she hears it
			await tick();
			expect(get(w.voiceUI)).toMatchObject({ state: 'playing', message_id: 'R' }); // nothing stopped
			w.endsNatural();
			await tick(30);
			expect(ap.autoAfter('C', 'P')).toBe(false);
			expect(spoken()).toBe(1);
			expect(w.calls.stop).toHaveLength(0);
		});

		it('heard after she finished: a later copy stays quiet too', async () => {
			await fresh(device, 'finished');
			asked();
			w.replyOf('R').finished = true;
			ap.grew('R', WORDS, true, 'P');
			expect(ap.autoAfter('R', 'P')).toBe(true); // Chat's after-a-reply plays R
			copy(); // her ✂️ later on, in the same visit
			await tick(20);
			expect(ap.autoAfter('C', 'P')).toBe(false);
			expect(w.calls.playReply).toHaveLength(0); // (the world's playReply is only Chat's own ask)
		});

		it('mended before her voice ever took it (after she finishes): the copy is the one heard, once', async () => {
			await fresh(device, 'finished');
			asked();
			w.replyOf('R').finished = true;
			ap.grew('R', WORDS, true, 'P'); // finished: nothing speaks from here after she finishes
			copy(); // Chat mends at once, before its voice is decided
			await tick(20);
			expect(spoken()).toBe(0); // a copy never speaks by itself from the page
			expect(ap.autoAfter('C', 'P')).toBe(true); // Chat's after-a-reply asks for the copy: heard once
			expect(ap.autoAfter('C', 'P')).toBe(false);
		});

		it('a copy in a chat her voice never took here (a reload, another tab) never speaks', async () => {
			await fresh(device, 'writing');
			w.reply('R', WORDS);
			copy();
			await tick(20);
			expect(spoken()).toBe(0);
			expect(ap.autoAfter('C', 'P')).toBe(false);
		});
	});

	describe(`A-MEND-b · ${device} · her 💗 while the pick's stream still opens`, () => {
		const LEFT = 'Left one. Left two.';
		const RIGHT = 'Right one. Right two.';
		beforeEach(async () => {
			await fresh(device, 'writing');
			w.hold.feed = true; // the stream opens slowly: no feed yet
			w.reply('A', LEFT, { pair: ['A', 'B'] });
			w.reply('B', RIGHT, { pair: ['A', 'B'] });
			ap.bornHere('A');
			ap.bornHere('B');
			ap.grew('A', LEFT, true, 'P');
			ap.grew('B', RIGHT, true, 'P');
			await tick();
			expect(w.calls.play).toHaveLength(1);
			expect(w.calls.play[0].follow.map((s: { message_id: string }) => s.message_id)).toEqual(['A', 'B']);
		});

		it('keep LEFT as it opens: once its feed is in hand the rig is told nothing follows it', async () => {
			expect(ap.picked('A')).toBe(true);
			expect(w.calls.cut).toHaveLength(0); // nothing to tell yet
			w.opens();
			await tick();
			expect(w.calls.cut).toEqual([{ feed: 'feed1', message_id: 'A' }]);
			expect(ap.readingNow()).toMatchObject({ a: 'A', chosen: 'A' });
			expect(ap.autoAfter('A', 'P')).toBe(false); // nothing replays
		});

		it('keep LEFT once it opened: told at once, as before (and only once)', async () => {
			w.opens();
			await tick();
			expect(ap.picked('A')).toBe(true);
			await tick();
			expect(w.calls.cut).toEqual([{ feed: 'feed1', message_id: 'A' }]);
		});

		it('keep RIGHT as it opens: the left lets go, the right plays from its start, no cut is sent', async () => {
			expect(ap.picked('B')).toBe(true);
			w.opens();
			await tick();
			expect(w.calls.cut).toHaveLength(0);
		});
	});
}
