// 🧪 petal-regression · a tiny stand-in for her voice thread (petalStream + petal-voice), so autoplay's pick rules can be
// walked through every order without a browser. it mirrors the real order of the stores: the thread first, then the
// controls' mirror (voiceUI), then autoplay's view (voiceNow)
import { get, writable } from 'svelte/store';

type Now = { state: string; message_id: string | null; chat_id?: string | null; id: string | null; ended: string | null; replaced?: unknown };
export const voiceNow = writable<Now>({ state: 'idle', message_id: null, id: null, ended: null });
export const voiceThread = writable<Record<string, unknown>>({ state: 'idle', message_id: null, kind: null, why: null, seq: 0 });
export const voiceUI = writable<{ state: string; message_id: string | null; kind: string | null }>({ state: 'idle', message_id: null, kind: null });
export const config = writable<Record<string, unknown>>({ audio: { tts: { engine: 'openai' } } });
export const settings = writable<Record<string, unknown>>({});

export const calls = { play: [] as any[], cut: [] as any[], stop: [] as string[], playReply: [] as any[] };
type Active = { ticket: string; message_id: string; opts: any; seq: number };
export const world: { hearing: string | null; active: Active | null; n: number } = { hearing: null, active: null, n: 0 };

const replies = new Map<string, any>();
export function reply(
	id: string,
	text: string,
	opts: { pair?: [string, string] | null; finished?: boolean; mendOf?: string | null } = {}
) {
	const r = {
		id,
		text,
		finished: opts.finished ?? true,
		pairIds: opts.pair ?? null,
		content: () => r.text,
		done: () => r.finished,
		pair: () => r.pairIds,
		pick: () => !!r.pairIds,
		meta: () => ({ chat_id: 'c1', model: 'm' }),
		voice: () => 'v',
		mendOf: () => opts.mendOf ?? null // ✂️ A-MEND-b · a mended copy names the reply it mends
	};
	replies.set(id, r);
	return r;
}
export const replyOf = (id: string) => replies.get(id);

const thread = (patch: Record<string, unknown>) => voiceThread.update((t) => ({ ...t, ...patch }));

/** 🍒 A-MEND-b · hold.feed: a stream still opening (the stores say loading at once, the feed comes with `opens()`) */
export const hold = { feed: false };
let held: (() => void) | null = null;
export function playPetalStream(opts: any): Promise<boolean> {
	world.n += 1;
	const n = world.n;
	const ticket = `tk${n}`;
	calls.play.push({ ...opts, ticket });
	const mid = opts.meta?.message_id ?? null;
	world.active = { ticket, message_id: mid, opts, seq: n };
	const feed = () => opts.onFeed?.(`feed${n}`, ticket);
	if (!hold.feed) feed(); // like openStream: the feed (and its id) before the stores say it plays
	world.hearing = mid;
	thread({ state: 'loading', message_id: mid, kind: 'stream', seq: n, why: null });
	voiceUI.set({ state: 'loading', message_id: mid, kind: 'stream' });
	voiceNow.set({ state: 'loading', message_id: mid, chat_id: 'c1', id: ticket, ended: null });
	if (!hold.feed) return Promise.resolve(true);
	return new Promise((done) => {
		held = () => {
			feed();
			done(true);
		};
	});
}
/** 🍒 A-MEND-b · the stream that was opening is open now: its feed in hand */
export function opens() {
	const h = held;
	held = null;
	h?.();
}

/** her player's clock reaches `mid`'s words (its cue included): the thread names it as the reply she hears */
export function sounds(mid: string) {
	const a = world.active;
	if (!a) throw new Error('nothing plays');
	world.hearing = mid;
	thread({ state: 'playing', message_id: mid });
	voiceUI.set({ state: 'playing', message_id: mid, kind: 'stream' });
	voiceNow.set({ state: 'playing', message_id: mid, chat_id: 'c1', id: a.ticket, ended: null });
}

function ends(why: string) {
	const a = world.active;
	if (!a) return;
	const mid = world.hearing;
	world.active = null;
	world.hearing = null;
	thread({ state: 'ended', why, part: null });
	voiceUI.set({ state: 'idle', message_id: null, kind: null });
	voiceNow.set({ state: 'idle', message_id: mid, chat_id: 'c1', id: a.ticket, ended: why });
}
/** the rig said `end` and the player played all of it */
export const endsNatural = () => ends('natural');
/** 🧵 A54 · the stream broke after her first sound and picks up where it broke: a new stream (a new id) for the same ask */
export function heals() {
	const a = world.active;
	if (!a) throw new Error('nothing plays');
	world.n += 1;
	a.ticket = `tk${world.n}`;
	thread({ state: 'loading' });
	voiceUI.set({ state: 'loading', message_id: world.hearing, kind: 'stream' });
	voiceNow.set({ state: 'loading', message_id: world.hearing, chat_id: 'c1', id: get(voiceNow).id, ended: null }); // the heal's own say, on the old id
	a.opts.onFeed?.(`feed${world.n}`, a.ticket); // openStream: the new feed and id first
	voiceNow.set({ state: 'loading', message_id: world.hearing, chat_id: 'c1', id: a.ticket, ended: null });
}

export function stopVoice(cause: string) {
	calls.stop.push(cause);
	ends('stopped');
}
export const hearingReply = () => (world.active ? world.hearing : null);
export const cutPetalStream = async (_token: string, feed: string, message_id: string) => {
	calls.cut.push({ feed, message_id });
	return true;
};
export const playReply = (id: string, origin?: string) => {
	calls.playReply.push({ id, origin });
};
