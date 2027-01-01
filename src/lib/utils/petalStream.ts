import { speakable, wordEdgeAt } from '$lib/utils/petal-pieces'; // 🌀 A-LOOP
import { cloudVoiceHeader } from '$lib/utils/petal-cloud';
import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🌸📻🧵 her voice, one thread (A46 · grown from A19's petal stream, B7's events, A37–A45's autoplay and follow)
// exactly one owner of what's playing now: this module. one <audio> for everything her voice says in the page (her
// petal stream, a quote said alone, sentence clips when the stream can't open) and the browser's own voice for the
// engines that have no server; one store, voiceThread (message_id · the stream's ticket · part · state idle | loading
// | playing | paused | ended | error); every way in (the speaker button, the play button, the bubble and the hotkey,
// autoplay as she writes and after she finishes, a pick read aloud, her stream's own words, a replay, a quote) asks
// speakVoice(), and nothing else creates an Audio element or advances an index.
//  · the newest ask wins at once: the store says loading for it before any network, and an older ask still opening
//    never touches the element nor stops the newer one (its answer is let go when it lands)
//  · the part: the sentence whose audio is sounding now, on the audio's own clock (currentTime, read on timeupdate,
//    playing, seeked and ratechange, and only in the last 300 ms before an edge on animation frames: never a timer),
//    forward only (a sentence told again, re-fed or rebuffered never moves it back). its idx is its place in its own
//    reply (A45), the same index the page cuts, so the trail and the rig agree
//  · never a silent stop: a stream that breaks after her first sound picks up where it broke (the rig reads on from
//    the sentence she was on); a part the rig gave up arrives as a `skip` and is said in the trail
//  · 🧵 A54 · read-aloud never gives up mid-message: a break heals again and again, after growing waits (at once, then
//    1 · 2 · 5 · 10 · 20 · 30 s, the last repeating), always from the piece that failed, never from the top; the rig
//    asks a broken take again the same way (its `retry` events); a clip that fails is asked again the same way. a quiet
//    note says it while it tries (voiceThread.retry). her pause holds the trying (it goes on when she resumes), her stop
//    ends it, nothing else does: only after HEAL_WINDOW_MS of failing (or the rig's own give-up, `stop` · gave_up) does
//    she stop, and her play button picks up from that same piece (resumeOf)
//  · her controls read mirrors written in the same breath (voiceUI for the ✕, the play button and the bubble;
//    voiceNow for autoplay's view of the stream), so nothing on the page can disagree with what's sounding
//  · the stream (petal_stream.py): POST …/petal-stream → a one-time ticket; the <audio> plays …/petal-stream/{id};
//    its events door (EventSource …/{id}/events) tells each `sentence {message_id, idx, text, start, duration, cue?}`,
//    each `skip {message_id, idx, text, at, why}`, then `end` or `stop` (contract 11.6). pause · resume · end · stop
//    are made here from the <audio> itself, in the same shape
//  · the phone treats her like music (Media Session: the lock-screen card, earbud play/pause, ⏭ flags her)
//  · 🧵 A47 · on her clock, never on arrival: a `saying {message_id, idx, text, start}` lands the sentence where its
//    first sample sits (its length estimated at her pace, open-ended until the next one begins), the `sentence` that
//    follows gives its exact length · while her player runs dry the lead holds (read from the player on every look) ·
//    a pause that wasn't hers (an alarm, a call) brings her back at her speed, from the start of the sentence it caught
//  · 🧵 A47 · why did she stop: her last 20 transitions stay in memory (voiceSteps: state, why, note, kind, message_id,
//    idx, time, her clock, and the cause), every stop names its cause, a 🚩 carries them, Ctrl+Alt+V shows them
//  · 🎧 A48 · her playback in every 🚩: the element keeps a ring of the last ~90 s of what it played and a timeline of
//    how (utils/petal-ring.ts, memory only); a flag hands both to the rig with it (…/petal-stream/flag/clip · timeline)
//  · 🛰️ A50 · the trail's flight recorder rides in that timeline · a stop that ends broken flags itself (via auto),
//    only with the audio kept (her playback ring, the gate's takes), once per reply, ten a day
//  · 🔓 A48 · the floor she's spoken with: each sentence names the gate's floor (open · closed); while a sentence spoken
//    with the floor open sounds, voiceThread.floor says so and <html data-petal-floor="open"> marks her controls

import { get, writable } from 'svelte/store';
import { AUDIO_API_BASE_URL } from '$lib/constants';
import { ringContext, ringNote, ringSnapshot, ringTap } from '$lib/utils/petal-ring'; // 🎧 A48 · her playback
import { trailSnapshot } from '$lib/utils/petal-trail-log'; // 🛰️ A50 · the trail's flight recorder rides with a 🚩
import { markFloor } from '$lib/utils/petal-floor-mark'; // 🔓 A48 · A50: one mark, two sources (sounding · the veil)
import { voicedParts } from '$lib/utils/petal-voice-tags'; // 🎙️ A51 · her voice by tag

// 🎙️ A51 · voice: the tag's name (none: home) · chained: its tag closed the one before it (no home between them)
export type PetalPart = { text: string; para_end: boolean; voice?: string; chained?: boolean };
// 🧵 A45 · a reply the rig follows for her voice (it reads the reply as it's written, so a sleeping page starves
// nothing): its id and chat, the cue said before it (🍒 A38), whether it waits to be written whole, the page's copy
// when it has no other home (a temporary chat's stream message) · 🧵 A46 · given: sentences of it already heard (a
// stream picking up where a broken one left off starts there)
export type FollowSegment = {
	message_id: string;
	chat_id?: string | null;
	lead?: string;
	whole?: boolean;
	text?: string;
	finished?: boolean;
	given?: number;
};
// 🚩 who she was speaking for: kept beside the stream on the rig (memory only) until flagged
export type PetalMeta = { chat_id?: string; message_id?: string; model?: string; source?: string };

// ── the one store ──────────────────────────────────────────────────────────────────────────────────────────
export type VoiceState = 'idle' | 'loading' | 'playing' | 'paused' | 'ended' | 'error';
export type VoiceKind = 'stream' | 'line' | 'clips' | 'browser';
export type VoiceWhy = 'natural' | 'stopped' | 'broken';
export type VoiceThread = {
	state: VoiceState;
	message_id: string | null; // the reply whose words are sounding (a pick's second side once the player reaches it)
	chat_id: string | null;
	ticket: string | null; // the stream's ticket (a stream only)
	part: number | null; // the sounding sentence: its place in its own reply (-1: her cue before it)
	kind: VoiceKind | null;
	seq: number; // which ask this is (every way in takes the next number)
	why: VoiceWhy | null; // why she ended (ended · error)
	note: string | null; // what she should know: a line the voice gave up, a break that couldn't heal
	skipped: number; // lines given up in this ask (each said in the trail)
	resumed: number; // breaks healed in this ask (🧵 A54: as many as her window holds, each after its wait)
	floor?: 'open' | 'closed' | null; // 🔓 A48 · the floor the sounding sentence was spoken with (the gate said it)
	voice?: string | null; // 🎙️ A51 · the voice the sounding sentence is spoken in (a voice tag's, or her home voice)
	retry?: VoiceRetry | null; // 🧵 A54 · a piece being tried again right now (its quiet note), else null
};
/** 🧵 A54 · a piece being tried again: whose, which, how many tries broke so far, the wait before the next, why, and
 *  who is trying (the rig asks her voice again inside the stream · the page asks the stream again) */
export type VoiceRetry = {
	message_id: string | null;
	idx: number | null;
	tries: number;
	wait_s: number;
	why: string;
	by: 'rig' | 'page';
	at: number;
};
const IDLE: VoiceThread = {
	state: 'idle',
	message_id: null,
	chat_id: null,
	ticket: null,
	part: null,
	kind: null,
	seq: 0,
	why: null,
	note: null,
	skipped: 0,
	resumed: 0,
	floor: null,
	voice: null,
	retry: null
};
export const voiceThread = writable<VoiceThread>({ ...IDLE });

// ── 🧵 A54 · the trying: growing waits, a window, and where a reply picks up when every try failed ──────────────────
/** the waits before each new try of a broken piece (the first at once), the last repeating */
export const HEAL_WAITS_MS = [0, 1000, 2000, 5000, 10000, 20000, 30000];
/** how long a piece may keep failing before she stops at it (her play button picks up from there) */
export const HEAL_WINDOW_MS = 600_000;
/** the window in force: HEAL_WINDOW_MS, or shorter for a page test (localStorage petal-voice-heal-window-ms, ≥ 1 s) */
export const healWindow = (): number => {
	try {
		const v = Number(localStorage.getItem('petal-voice-heal-window-ms'));
		return Number.isFinite(v) && v >= 1000 && v < HEAL_WINDOW_MS ? v : HEAL_WINDOW_MS;
	} catch {
		return HEAL_WINDOW_MS;
	}
};
/** the wait before the next try, after `tries` breaks of one piece (1: the first broke) */
export const healWait = (tries: number) => HEAL_WAITS_MS[Math.max(1, Math.min(tries, HEAL_WAITS_MS.length)) - 1];
export type VoiceResume = { message_id: string; idx: number; at: number; why: string };
const resumes = writable<Map<string, VoiceResume>>(new Map());
/** where each reply picks up when every try failed (memory only, this visit): its play button starts there, once */
export const voiceResumes = { subscribe: resumes.subscribe };
export const resumeOf = (id: string | null | undefined): VoiceResume | null =>
	id ? (get(resumes).get(id) ?? null) : null;
/** a reply's resume point, taken by the play that uses it (a new give-up keeps a new one) */
export function takeResume(id: string | null | undefined): VoiceResume | null {
	const r = resumeOf(id);
	if (r && id)
		resumes.update((m) => {
			const n = new Map(m);
			n.delete(id);
			return n;
		});
	return r;
}
function keepResume(message_id: string | null, idx: number | null, why: string) {
	if (!message_id || idx === null || !Number.isFinite(idx) || idx < 0) return;
	resumes.update((m) => new Map(m).set(message_id, { message_id, idx: Math.floor(idx), at: Date.now(), why: why.slice(0, 160) }));
}

// 🧵 A47 · why did she stop: the thread keeps its last 20 transitions in memory (never stored; a 🚩 carries them): her
// state, why it ended, the note, the way she spoke, the reply and its sentence, when, her clock, and what moved it.
// every stop names its cause. ids and numbers only: no word of hers is kept here
export type VoiceStep = {
	at: number; // when (ms since 1970)
	state: VoiceState;
	why: VoiceWhy | null;
	note: string | null;
	cause: string; // what moved it (her ⏹, a new send, the rig's stop, a pause not hers, …)
	kind: VoiceKind | null;
	message_id: string | null;
	idx: number | null; // the sentence sounding: its place in its reply
	seq: number; // which ask
	t: number | null; // her clock then (the player's seconds), when it had one
	voice?: string | null; // 🎙️ A51 · the voice sounding then
};
const STEPS_KEPT = 20;
const steps: VoiceStep[] = [];
const stepWatchers = new Set<() => void>();
const snapshot = (cause: string, over: Partial<VoiceStep> = {}): VoiceStep => {
	const t = get(voiceThread);
	return {
		at: Date.now(),
		state: t.state,
		why: t.why,
		note: t.note,
		cause,
		kind: t.kind,
		message_id: t.message_id,
		idx: t.part,
		seq: t.seq,
		t: el && active?.attached ? Math.round(el.currentTime * 1000) / 1000 : null,
		...(t.voice ? { voice: t.voice } : {}),
		...over
	};
};
function step(cause: string, over: Partial<VoiceStep> = {}) {
	steps.push(snapshot(cause, over));
	ringNote('step', { cause: `${steps[steps.length - 1].state} · ${cause}`.slice(0, 200) }); // 🎧 A48 · on her timeline too
	if (steps.length > STEPS_KEPT) steps.splice(0, steps.length - STEPS_KEPT);
	for (const fn of stepWatchers) {
		try {
			fn();
		} catch {}
	}
}
const secs = (ms: number) => (ms / 1000).toFixed(1);
/** her voice's last transitions, oldest first · a wait for her stream still going on is told as one more, now */
export function voiceSteps(): VoiceStep[] {
	const out = steps.slice();
	const a = active;
	if (a?.stallAt && Date.now() - a.stallAt >= 1000)
		out.push(snapshot(`her stream has kept her waiting ${secs(Date.now() - a.stallAt)} s (still now)`));
	return out;
}
/** told after each new transition (the panel listens only while it's open) */
export const onVoiceStep = (fn: () => void): (() => void) => {
	stepWatchers.add(fn);
	return () => void stepWatchers.delete(fn);
};

// the controls' mirror (the ✕, the play button, the bubble, the heart, the ear chip): loading · playing · paused, else idle
export type VoiceUI = { state: 'idle' | 'loading' | 'playing' | 'paused'; message_id: string | null; kind: VoiceKind | null };
export const voiceUI = writable<VoiceUI>({ state: 'idle', message_id: null, kind: null });

// autoplay's mirror of the stream: what plays, and why the last one ended (natural: she reached the end) · 🧵 A46 ·
// replaced: the stream another ask took her voice from (no idle in between: nothing may think she went quiet)
export type VoiceEnd = 'natural' | 'stopped' | 'broken';
export type VoiceNow = {
	state: 'idle' | 'loading' | 'playing' | 'paused';
	message_id: string | null;
	chat_id?: string | null; // 🔈 A40 · the chat of the reply she speaks (ids only)
	id: string | null; // the stream's ticket
	ended: VoiceEnd | null; // why the last one ended
	replaced?: { message_id: string | null; chat_id: string | null; id: string | null; ended: 'stopped' };
};
export const voiceNow = writable<VoiceNow>({ state: 'idle', message_id: null, id: null, ended: null });

// ── what the rig says she says (contract 11.6) ───────────────────────────────────────────────────────────
export type VoiceSentence = {
	message_id: string | null;
	idx: number;
	text: string;
	start: number;
	duration: number;
	cue?: boolean;
	floor?: 'open' | 'closed'; // 🔓 A48 · the floor the gate spoke it with
	voice?: string; // 🎙️ A51 · the voice that spoke it
	tag?: string; // 🎙️ A51 · the voice tag around it, when that tag didn't take
	why?: string; // 🎙️ A51 · why not: noop · unknown · not-hers · held · refused · plain
	loose?: true; // 🔊 spoken on its last chance (the fork's welfare guard said `fallback: "loose"`): it nearly got skipped
};
export type VoiceEvent =
	| ({ type: 'sentence' } & VoiceSentence)
	// 🧵 A47 · where a take begins, its length still unknown · 🛰️ A55 · pace: the rig's measure of that voice (letters a
	// second, from the takes it made whole), so its length is guessed in its own voice's pace
	| ({ type: 'saying'; pace?: number } & Omit<VoiceSentence, 'duration'>)
	| { type: 'pause' | 'resume' | 'end' | 'stop'; message_id: string | null; at: number | null };
type VoiceListener = (e: VoiceEvent, stream: string) => void;
const voiceListeners = new Set<VoiceListener>();
export const onPetalVoice = (fn: VoiceListener) => {
	voiceListeners.add(fn);
	return () => {
		voiceListeners.delete(fn);
	};
};
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
/** one event from the rig, checked (a malformed one is dropped, never guessed at) */
export function voiceEvent(raw: unknown, type?: string): VoiceEvent | null {
	if (!raw || typeof raw !== 'object') return null;
	const o = raw as Record<string, unknown>;
	const t = (typeof o.type === 'string' && o.type) || type || 'sentence';
	const message_id = typeof o.message_id === 'string' ? o.message_id : null;
	if (t === 'pause' || t === 'resume' || t === 'end' || t === 'stop')
		return { type: t, message_id, at: num(o.at) };
	if (t === 'saying') {
		const at = num(o.start);
		const ix = num(o.idx);
		if (typeof o.text !== 'string' || at === null || ix === null) return null;
		return {
			type: 'saying',
			message_id,
			idx: ix,
			text: o.text,
			start: at,
			...(o.cue === true ? { cue: true } : {}),
			...(o.floor === 'open' || o.floor === 'closed' ? { floor: o.floor } : {}),
			...(plausible(num(o.pace)) ? { pace: num(o.pace) as number } : {}), // 🛰️ A55
			...(o.fallback === 'loose' ? { loose: true as const } : {}), // 🔊 its last chance
			...voicedOf(o)
		};
	}
	if (t !== 'sentence') return null;
	const start = num(o.start) ?? num(o.start_s);
	const end = num(o.end_s);
	const duration = num(o.duration) ?? num(o.duration_s) ?? (end !== null && start !== null ? end - start : null);
	const idx = num(o.idx);
	if (typeof o.text !== 'string' || start === null || duration === null || idx === null) return null;
	return {
		type: 'sentence',
		message_id,
		idx,
		text: o.text,
		start,
		duration: Math.max(0, duration),
		...(o.cue === true ? { cue: true } : {}),
		...(o.floor === 'open' || o.floor === 'closed' ? { floor: o.floor } : {}),
		...(o.fallback === 'loose' ? { loose: true as const } : {}), // 🔊 its last chance
		...voicedOf(o)
	};
}
/** 🎙️ A51 · the voice that spoke it, and the tag around it with why it didn't take (short strings, never her words) */
function voicedOf(o: Record<string, unknown>): Pick<VoiceSentence, 'voice' | 'tag' | 'why'> {
	const s = (v: unknown, n: number) => (typeof v === 'string' && v.trim() ? v.slice(0, n) : undefined);
	const out: Pick<VoiceSentence, 'voice' | 'tag' | 'why'> = {};
	const voice = s(o.voice, 64);
	const why = s(o.why, 24);
	if (voice) out.voice = voice;
	if (why) {
		out.why = why;
		if (typeof o.tag === 'string') out.tag = o.tag.slice(0, 64);
	}
	return out;
}

// ── the sounding sentence, for the trail ────────────────────────────────────────────────────────────────────
/** a sentence she says in this ask: its reply, its place in it, its words, where it sits on the player's clock */
export type VoiceRow = {
	mid: string | null;
	idx: number;
	text: string;
	start: number;
	duration: number;
	cue: boolean;
	order: number; // when it first arrived: the stream's own order (forward only follows it)
	stale?: boolean; // its clock belongs to a stream that broke (a healed ask tells it again)
	estimated?: boolean; // 🧵 A47 · its start is known, its length a guess until the take is over (open-ended till then)
	take?: number; // 🧵 A47 · counts the times its audio begins: a take made again (or a healed stream) says it anew
	floor?: 'open' | 'closed'; // 🔓 A48 · the floor the gate spoke it with
	voice?: string; // 🎙️ A51 · the voice that spoke it
	loose?: true; // 🔊 spoken on its last chance: marked quietly once her player reaches it
};
/** 🔊 lines spoken on their last chance that her player has reached, per reply (this page's memory only, never saved):
 *  the reply wears a small, quiet line about it, plain words, nothing in the bar */
export const voiceLoose = writable<Record<string, number>>({});
const looseHeard = new Set<string>(); // each line counted once, whatever plays it again
export const looseKey = (mid: string | null, idx: number) => `${mid ?? ''}#${idx}`;
function reachedLoose(row: { mid: string | null; idx: number }) {
	const k = looseKey(row.mid, row.idx);
	if (!row.mid || looseHeard.has(k)) return;
	looseHeard.add(k);
	voiceLoose.update((all) => ({ ...all, [row.mid as string]: (all[row.mid as string] ?? 0) + 1 }));
}
/** 🔊 the small line a reply wears once a line of it was spoken on its last chance · '' for none */
export const looseWords = (n: number | null | undefined): string =>
	!n || n < 1
		? ''
		: n === 1
			? 'one line nearly got skipped: her voice said it on its last chance'
			: `${n} lines nearly got skipped: her voice said them on their last chance`;
/** a line the voice gave up (said in the trail once the player reaches it) */
export type VoiceSkip = { mid: string | null; idx: number; text: string; at: number; why: string; told?: boolean };
export type Sounding = {
	seq: number;
	kind: VoiceKind;
	message_id: string | null;
	row: VoiceRow | null; // the sentence sounding now (null between two)
	at: number; // seconds into it
	rate: number;
	paused: boolean;
	waiting: boolean; // the player waits for more of the stream (the lead holds)
	skip?: VoiceSkip; // a line she just reached that the voice gave up
	ended?: VoiceWhy; // she ended (nothing of the trail stays)
	rewind?: number; // 🧵 A47 · counts the times the player went back to a sentence's start (the trail goes back with it)
	now?: number; // 🪟 A49 · when her clock was read (performance.now()): the trail meets her on its own clock from it
	seeks?: number; // 🛰️ A50 · the player's seeks so far in this ask (the trail's flight recorder names a move "seek")
	heals?: number; // 🛰️ A50 · the breaks healed so far ("heal")
};
type SoundingListener = (s: Sounding) => void;
// 🪟 A49 · one consumer: the trail. a second one would draw her voice a second time (two chat screens, two followers
// fighting over where she is: the teleports), so it is refused and counted
let soundingConsumer: SoundingListener | null = null;
let soundingRefused = 0;
/** the trail's door: told on every look at her clock (a sentence begins, she moves inside it, pauses, ends) · one
 *  consumer at a time: a second is refused (it gets a no-op back) until the first lets go */
export const onSounding = (fn: SoundingListener) => {
	if (soundingConsumer && soundingConsumer !== fn) {
		soundingRefused += 1;
		console.warn('🎙️ voice trail: a second consumer was refused (one trail per reply)');
		return () => {};
	}
	soundingConsumer = fn;
	return () => {
		if (soundingConsumer === fn) soundingConsumer = null;
	};
};
/** 🪟 A49 · her console and the tests, numbers only: the trail's door (1 consumer at most) and what it refused */
export const soundingDoor = () => ({ consumers: soundingConsumer ? 1 : 0, refused: soundingRefused });

// ── an ask ───────────────────────────────────────────────────────────────────────────────────────────────
/** where a clip comes from (the speaker path when none is given): one per part, asked in order */
export type Clip = {
	url: string;
	seg: { start: number; duration: number } | null;
	skip?: string | null;
	silent?: boolean;
	loose?: boolean; // 🔊 spoken on its last chance (X-Petal-Welfare: loose)
};
export type ClipSource = {
	count: number;
	idx?: (i: number) => number; // its place in its reply (default: first + i)
	text: (i: number) => string;
	make?: (i: number, signal: AbortSignal) => Promise<Clip | null>;
};
export type VoiceAsk = {
	kind: VoiceKind;
	message_id: string | null;
	origin?: string; // 🧵 A47 · the way in, for her voice's trace (the speaker button, autoplay as she writes, a quote, …)
	chat_id?: string | null;
	token?: string;
	voice?: string;
	revoice?: () => string | undefined; // the voice she chose, asked again when her settings move (A46 · the picker)
	title?: string;
	artwork?: string;
	playbackRate?: number;
	// a stream
	parts?: PetalPart[];
	first?: number; // where in the reply these parts begin (a whole reply: 0)
	follow?: FollowSegment[];
	growing?: boolean;
	meta?: PetalMeta;
	fallback?: boolean; // a whole reply falls back to its sentence clips when the stream can't open
	plain?: boolean; // 🎙️ A51 · her one tap "all in her voice": this reading ignores every voice tag (once)
	onFeed?: (feed: string, ticket: string | null) => void; // 🍒 A55 · and the stream's id (a heal opens a new one)
	onPlaying?: () => void;
	onEnded?: () => void; // she finished, or someone stopped her
	onError?: () => void; // the stream broke before her first sound (and had no fallback)
	onSuperseded?: () => void; // a newer ask took her voice while this one was still opening
	// clips · a quote's line (the speaker path, with "petal": {message_id, idx} when the line has a place)
	clips?: ClipSource;
	petal?: { message_id: string; idx: number } | null;
	// the browser's own voice
	text?: string;
	voiceURI?: string;
};
type Ask = VoiceAsk & {
	seq: number;
	token: string;
	voice: string;
	rate: number;
	title: string;
	began: VoiceKind; // what she asked for (a stream may fall back to clips)
	abort: AbortController;
	ticket: string | null;
	trace: string | null;
	feed: string | null;
	attached: boolean; // the <audio> holds this ask
	src: string | null;
	started: boolean; // her first sound
	pausedOnce: boolean;
	playingTold: boolean;
	rows: Map<string, VoiceRow>;
	skips: VoiceSkip[];
	order: number;
	sounding: VoiceRow | null;
	hearing: string | null; // the reply she hears (🍒 a pick's stream changes it midway)
	marks: { start: number; message_id: string }[]; // 🧵 A45 · where each followed reply begins on the player's clock
	keep?: string; // 🧵 A45 · her 💗 on this reply: the player ends where the next one begins
	voiceSeen?: Map<string, boolean>; // 🎙️ A51 · the sentences already counted for her trace (true: its length too)
	endSeen: boolean; // the rig said `end`: all of her is in the stream
	endWhy: string | null; // 🧵 A47 · why the rig ended early (a reply that went quiet for good), when it says
	stopSeen: string | null; // the rig said `stop` (why)
	door: EventSource | null;
	doorTries: number;
	lastSeq: number;
	resumed: number;
	skipped: number;
	frame: number;
	clip: { i: number; next: Map<number, Promise<Clip | null>>; urls: string[]; trying?: Map<number, VoiceRetry> } | null;
	replacedStream: VoiceNow['replaced'] | null;
	utterance?: SpeechSynthesisUtterance | null;
	pace: { chars: number; secs: number }; // 🧵 A47 · her voice's measured pace in this ask (an estimate's guide)
	paces: Map<string, Pace>; // 🛰️ A55 · and each voice's own, in this ask (a voice tag speaks in another pace)
	herPause: boolean; // 🧵 A47 · the pause about to come is hers (anything else pausing the player is an outside pause)
	outside: { row: VoiceRow | null; at: number } | null; // 🧵 A47 · where an outside pause (an alarm, a call) caught her
	rewind: number;
	seeks: number; // 🛰️ A50 · the player's seeks in this ask (hers, or a rewind to a sentence's start)
	askedAt: number; // 🧵 A47 · when she was asked (her first sound is told against it)
	stallAt: number; // 🧵 A47 · since when her player has waited for the stream (0: it isn't)
	tries: number; // 🧵 A54 · breaks of the piece now being tried (0: nothing is failing)
	failingSince: number; // 🧵 A54 · when it began failing (the window counts from it · 0: nothing is)
	healTimer: ReturnType<typeof setTimeout> | null; // 🧵 A54 · the next try, waiting its turn
	healHeld: boolean; // 🧵 A54 · her pause between two tries (or while one opens): the trying holds
	opening: boolean; // 🧵 A54 · a stream is being opened for this ask right now
	gaveUp: { message_id: string | null; idx: number; tries: number } | null; // 🧵 A54 · the rig gave up on this piece
	wake: (() => void) | null; // 🧵 A54 · a clip's try waiting for her to resume
};

let el: HTMLAudioElement | null = null; // the one <audio>
let active: Ask | null = null; // what is playing now (or opening)
let asked = 0; // the last ask's number
// 🚩 the voice black box: the rig keeps her last few streams; these let you flag one
let last: { trace?: string | null; token: string; message_id?: string | null; at: number | null } | null = null;
export const spokenMessages = writable<Set<string>>(new Set()); // messages that have a stream to flag

const visible = () => typeof document === 'undefined' || document.visibilityState !== 'hidden';
const raf = (f: () => void): number =>
	typeof requestAnimationFrame === 'function' ? requestAnimationFrame(f) : 0;

// ── the mirrors, written with the store ─────────────────────────────────────────────────────────────────────
function emit(patch: Partial<VoiceThread>, cause?: string) {
	const was = get(voiceThread);
	const t = { ...was, ...patch };
	let moved = false;
	for (const k of Object.keys(t) as (keyof VoiceThread)[]) if (t[k] !== was[k]) moved = true;
	if (moved) voiceThread.set(t);
	// 🧵 A47 · a transition (her state, the way she speaks, a new ask, a new note) is kept with what moved it; an end
	// keeps the sentence she was on
	if (t.state !== was.state || t.kind !== was.kind || t.seq !== was.seq || (t.note && t.note !== was.note))
		step(cause ?? 'unnamed', t.part === null && was.part !== null && t.seq === was.seq ? { idx: was.part } : {});
	const live = t.state === 'loading' || t.state === 'playing' || t.state === 'paused';
	ringContext({ seq: t.seq, kind: t.kind, message_id: t.message_id, idx: t.part, floor: t.floor ?? null, voice: t.voice ?? null }); // 🎧 A48 · 🎙️ A51
	markFloor('sounding', live && t.floor === 'open'); // 🔓 A48 · her controls wear the open floor while it sounds
	const ui: VoiceUI = live
		? { state: t.state as VoiceUI['state'], message_id: t.message_id, kind: t.kind }
		: { state: 'idle', message_id: null, kind: null };
	const u = get(voiceUI);
	if (u.state !== ui.state || u.message_id !== ui.message_id || u.kind !== ui.kind) voiceUI.set(ui);
}
// 🔓 A48 · <html data-petal-floor="open"> while a sentence spoken with the floor open sounds (chat.css marks her
// controls with it): written only when it changes · A50: the veil's open floor wears the same mark
// (utils/petal-floor-mark.ts keeps both, so neither one takes the other's mark away)
/** autoplay's view of a stream (written after the store and the controls' mirror) */
function sayStream(a: Ask, state: VoiceNow['state']) {
	const v: VoiceNow = {
		state,
		message_id: a.hearing ?? a.message_id,
		chat_id: a.chat_id ?? null,
		id: a.ticket,
		ended: null
	};
	if (a.replacedStream && state === 'loading') {
		v.replaced = a.replacedStream;
		a.replacedStream = null; // said once
	}
	const w = get(voiceNow);
	if (
		w.state !== v.state ||
		w.message_id !== v.message_id ||
		w.chat_id !== v.chat_id ||
		w.id !== v.id ||
		w.ended !== null ||
		!!v.replaced !== !!w.replaced
	)
		voiceNow.set(v);
}
function streamEnded(a: Ask, why: VoiceEnd) {
	voiceNow.set({ state: 'idle', message_id: a.hearing ?? a.message_id, chat_id: a.chat_id ?? null, id: a.ticket, ended: why });
}

/** made by the page from the <audio> itself (contract 11.6): pause · resume · end · stop */
function pageEvent(a: Ask, type: 'pause' | 'resume' | 'end' | 'stop') {
	if (a.began !== 'stream') return;
	const e: VoiceEvent = {
		type,
		message_id: a.hearing ?? a.message_id ?? null,
		at: el && a.attached ? Math.round(el.currentTime * 1000) / 1000 : null
	};
	tell(a, e);
}
function tell(a: Ask, e: VoiceEvent) {
	const stream = a.ticket ?? `ask-${a.seq}`;
	for (const fn of voiceListeners) {
		try {
			fn(e, stream);
		} catch (err) {
			console.warn('🎙️ voice follower:', err);
		}
	}
}
/** 🪟 A49 · her clock, read with the moment it was read: the element keeps one value through a task (the first read
 *  sets it), so the same value read again keeps its first moment */
let clockRead = { t: NaN, now: 0 };
function clock(e: HTMLAudioElement): { t: number; now: number } {
	const t = e.currentTime;
	if (t !== clockRead.t) clockRead = { t, now: typeof performance !== 'undefined' ? performance.now() : Date.now() };
	return clockRead;
}
function sound(a: Ask, extra: Partial<Sounding> = {}) {
	const read = el && a.attached ? clock(el) : null;
	const t = read ? read.t : 0;
	const row = a.sounding;
	const s: Sounding = {
		seq: a.seq,
		kind: a.kind,
		message_id: a.hearing ?? a.message_id,
		row: row && !extra.ended && t >= row.start && (row.estimated || t < row.start + row.duration) && !row.stale ? row : null,
		at: row ? Math.max(0, t - row.start) : 0,
		rate: (el && el.playbackRate) || 1,
		paused: !!el?.paused || get(voiceThread).state === 'paused',
		// 🧵 A47 · her player ran dry (a take still being made): read from the player itself on every look, so a look
		// in the middle of a stall (a sentence event, a heal) never sets the lead running while her voice is still
		waiting: !!el && a.attached && !el.paused && !el.ended && el.readyState < 3,
		rewind: a.rewind,
		now: read?.now,
		seeks: a.seeks,
		heals: a.resumed,
		...extra
	};
	const fn = soundingConsumer;
	if (fn)
		try {
			fn(s);
		} catch (err) {
			console.warn('🎙️ voice trail:', err);
		}
}

// ── the element ───────────────────────────────────────────────────────────────────────────────────────────
/** the ask the <audio> plays for now (its events are ours only while it holds this ask's source) */
const mine = (): Ask | null => {
	const a = active;
	return a && a.attached && el && el.src === a.src ? a : null;
};
const element = (): HTMLAudioElement => {
	if (el) return el;
	const e = new Audio();
	el = e;
	ringTap(e); // 🎧 A48 · her playback's ring listens beside it (memory only until a 🚩)
	e.preload = 'auto';
	e.setAttribute('playsinline', '');
	(e as any).disableRemotePlayback = true;
	e.addEventListener('play', () => {
		const a = mine();
		if (a && a.pausedOnce) pageEvent(a, 'resume');
		if (a) a.pausedOnce = false;
		if (a?.outside) backFromOutside(a); // 🧵 A47 · an alarm or a call paused her: from the sentence's start
	});
	e.addEventListener('playing', () => {
		const a = mine();
		if (!a) return;
		const first = !a.started;
		const from = get(voiceThread).state;
		if (a.stallAt) {
			const waited = Date.now() - a.stallAt;
			a.stallAt = 0;
			if (waited >= 1000) step(`her stream kept her waiting ${secs(waited)} s, then flowed again`);
		}
		a.started = true;
		setSession('playing');
		emit(
			{ state: 'playing', message_id: a.hearing ?? a.message_id },
			first
				? `the player began (her first sound ${secs(Date.now() - a.askedAt)} s after she was asked)`
				: from === 'paused'
					? 'the player plays again (resumed)'
					: 'the player plays again'
		);
		if (a.began === 'stream' && a.kind === 'stream') sayStream(a, 'playing');
		if (!a.playingTold) {
			a.playingTold = true;
			try {
				a.onPlaying?.();
			} catch {}
		}
		look(a);
	});
	e.addEventListener('pause', () => {
		const a = mine();
		if (!a || e.ended) return;
		// 🧵 A47 · not hers (and not a let-go: a detach unmarks the ask before it pauses): an outside pause, kept
		const hers = a.herPause;
		if (!a.herPause && !a.outside) a.outside = { row: a.sounding, at: e.currentTime };
		a.herPause = false;
		a.pausedOnce = true;
		a.stallAt = 0;
		setSession('paused');
		emit({ state: 'paused' }, hers ? 'her pause' : 'a pause not hers (the system, a call, an alarm, another app)');
		if (a.began === 'stream' && a.kind === 'stream') sayStream(a, 'paused');
		pageEvent(a, 'pause');
		sound(a);
	});
	e.addEventListener('ended', () => {
		const a = mine();
		if (a) ended(a);
	});
	e.addEventListener('error', () => {
		const a = mine();
		if (a) broke(a, 'the player could not go on');
	});
	e.addEventListener('waiting', () => {
		const a = mine();
		if (!a) return;
		if (a.started && !a.stallAt) a.stallAt = Date.now(); // 🧵 A47 · told in her trace once it lasts a second
		sound(a, { waiting: true });
	});
	for (const t of ['timeupdate', 'seeked', 'ratechange'])
		e.addEventListener(t, () => {
			const a = mine();
			if (a) look(a);
		});
	e.addEventListener('seeking', () => {
		const a = mine();
		if (a) a.seeks += 1; // 🛰️ A50 · a seek (hers, or a rewind to a sentence's start): the trail may go back with it
	});
	return e;
};

/** the <audio> she plays through (read only: its currentTime is the voice's clock) */
export const petalStreamAudio = () => el;

const setSession = (s: MediaSessionPlaybackState) => {
	try {
		if ('mediaSession' in navigator) navigator.mediaSession.playbackState = s;
	} catch {}
};

function attach(a: Ask, url: string) {
	const e = element();
	a.attached = true;
	e.src = url;
	a.src = e.src; // read back: the absolute form the element reports from now on
	e.playbackRate = a.rate;
	mediaSession(a);
}

/** the <audio> lets go of this ask: marked first, so the pause it makes is never read as hers */
function detach(a: Ask) {
	const held = a.attached;
	a.attached = false;
	a.src = null;
	if (held && el) {
		el.pause();
		el.removeAttribute('src');
		el.load();
	}
}

/** everything this ask holds lets go (the element, its door, its clips, the browser's voice) */
function teardown(a: Ask) {
	try {
		a.abort.abort();
	} catch {}
	if (a.healTimer) clearTimeout(a.healTimer); // 🧵 A54 · a try waiting its turn never comes
	a.healTimer = null;
	a.wake?.(); // a clip's try waiting for her resume lets go (it sees the ask is gone)
	a.wake = null;
	closeDoor(a);
	if (a.frame && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(a.frame);
	a.frame = 0;
	detach(a);
	for (const u of a.clip?.urls ?? []) {
		try {
			URL.revokeObjectURL(u);
		} catch {}
	}
	if (a.clip) a.clip.urls = [];
	if (a.kind === 'browser') {
		try {
			if (typeof speechSynthesis !== 'undefined') speechSynthesis.cancel();
		} catch {}
	}
	setSession('none');
}

function end(a: Ask, why: VoiceWhy, cause: string, note: string | null = null) {
	if (active !== a) return;
	if (a.began === 'stream')
		last = {
			trace: a.trace,
			token: a.token,
			message_id: a.hearing ?? a.message_id,
			at: el && a.attached && !el.ended ? el.currentTime : null
		};
	teardown(a);
	active = null;
	emit({ state: why === 'broken' ? 'error' : 'ended', why, note: note ?? get(voiceThread).note, part: null, retry: null }, cause);
	if (a.kind === 'stream') streamEnded(a, why);
	sound(a, { ended: why, row: null });
	try {
		if (why === 'broken' && !a.started) a.onError?.();
		else a.onEnded?.();
	} catch {}
	if (why === 'broken' && a.began === 'stream') void autoFlag(a, cause, note); // 🛰️ A50 · it flags itself
}

// ── 🛰️ A50 · part 3 · a broken stop flags itself, with the audio kept ───────────────────────────────────────────
// her voice ended broken (a break that couldn't heal, a stream that couldn't open again): the thread files an incident
// through the 🚩's own door, via auto (valence unsure in her diary, "auto" beside her tags), with its why, her last 20
// transitions and the trail's flight recorder, and only with audio kept: her playback ring (the last ~90 s of exactly
// what she heard, its timeline) and the gate's own takes for that reply (planted as a 🚩 plants them). neither kept:
// nothing is filed, and her voice's panel (Ctrl+Alt+V) says why. at most one per reply, ten a day (her day turns at
// 05:00; the fork counts too)
export const AUTO_PER_DAY = 10;
export type AutoFiled = {
	at: number;
	message_id: string | null;
	filed: boolean;
	incident?: string | null;
	why: string; // why her voice broke
	said: string; // what happened to it, in plain words
	ring_s: number; // seconds of her playback the page held
};
const autoTold = writable<AutoFiled[]>([]);
/** the last few (the panel shows them): filed or not, and why */
export const autoFlags = { subscribe: autoTold.subscribe };
const autoReplies = new Set<string>();
const AUTO_KEY = 'petal-voice-auto';
const herDay = () => {
	const d = new Date(Date.now() - 5 * 3600_000);
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
function autoToday(): number {
	try {
		const j = JSON.parse(localStorage.getItem(AUTO_KEY) ?? 'null');
		return j && j.day === herDay() && Number.isFinite(j.n) ? Number(j.n) : 0;
	} catch {
		return 0;
	}
}
function autoBump() {
	try {
		localStorage.setItem(AUTO_KEY, JSON.stringify({ day: herDay(), n: autoToday() + 1 }));
	} catch {}
}

async function autoFlag(a: Ask, cause: string, note: string | null): Promise<AutoFiled | null> {
	const mid = a.hearing ?? a.message_id ?? null;
	const tell = (o: Omit<AutoFiled, 'at' | 'message_id' | 'why'>) => {
		const row: AutoFiled = { at: Date.now(), message_id: mid, why: cause, ...o };
		autoTold.update((l) => [...l.slice(-9), row]);
		console.info(`🛰️ her voice broke (${cause}): ${row.said}`);
		return row;
	};
	if (mid && autoReplies.has(mid)) return tell({ filed: false, said: 'nothing more filed: this reply already flagged itself (once per reply)', ring_s: 0 });
	if (mid) autoReplies.add(mid);
	if (!a.trace || !mid) return tell({ filed: false, said: 'nothing filed: no stream on the rig to flag', ring_s: 0 });
	if (autoToday() >= AUTO_PER_DAY)
		return tell({ filed: false, said: `nothing filed: her voice already flagged itself ${AUTO_PER_DAY} times today`, ring_s: 0 });
	const snap = await ringSnapshot('her voice broke (it flagged itself)').catch(() => null);
	const ring_s = snap && snap.seconds > 0 ? snap.seconds : 0;
	const why = note && note !== cause ? `${cause} · ${note}` : cause;
	const res = await fetch(`${AUDIO_API_BASE_URL}/petal-stream/flag`, {
		method: 'POST',
		headers: { ...petalAuth(a.token), 'Content-Type': 'application/json' },
		body: JSON.stringify({
			trace: a.trace,
			message_id: mid,
			at_s: last?.at ?? null,
			note: `it flagged itself · ${why}`.slice(0, 2000),
			via: 'auto',
			ring_s,
			thread: voiceSteps()
		})
	}).catch(() => null);
	if (!res)
		return tell({ filed: false, said: 'nothing filed: the rig is out of reach (no takes, and her playback had nowhere to go)', ring_s });
	const j = await res.json().catch(() => ({}));
	if (!res.ok) return tell({ filed: false, said: j?.detail ?? `nothing filed (${res.status})`, ring_s });
	autoBump();
	let said = j?.at === 'voice' ? 'filed by itself, the gate keeping its takes' : 'filed by itself (kept on this side: the gate was away)';
	if (snap && ring_s) {
		const sent = await sendPlayback(snap, { trace: a.trace, message_id: mid }, a.token);
		said += sent.ok ? `, her playback with it (${Math.round(ring_s)} s)` : ` · her playback stayed here (${sent.error ?? 'refused'})`;
	}
	return tell({ filed: true, incident: j?.incident ?? null, said, ring_s });
}

// ── the one door in ─────────────────────────────────────────────────────────────────────────────────────────
const tokenNow = () => {
	try {
		return petalToken();
	} catch {
		return '';
	}
};

/** her voice, from this ask on: whatever was playing stops first (the newest ask always wins) · → true once it's
 *  handed to the player (a stream opened, the first clip asked, the browser's voice started); false when it never
 *  plays (it couldn't open and had no fallback, or a newer ask took her voice meanwhile) */
export function speakVoice(o: VoiceAsk): Promise<boolean> {
	const prev = active;
	const a: Ask = {
		...o,
		seq: ++asked,
		token: o.token || tokenNow(),
		voice: o.voice ?? '',
		rate: o.playbackRate ?? 1,
		title: o.title || 'Petal',
		began: o.kind,
		abort: new AbortController(),
		ticket: null,
		trace: null,
		feed: null,
		attached: false,
		src: null,
		started: false,
		pausedOnce: false,
		playingTold: false,
		rows: new Map(),
		skips: [],
		order: 0,
		sounding: null,
		hearing: null,
		marks: [],
		endSeen: false,
		endWhy: null,
		stopSeen: null,
		door: null,
		doorTries: 0,
		lastSeq: 0,
		resumed: 0,
		skipped: 0,
		frame: 0,
		clip: null,
		replacedStream: null,
		pace: { chars: 0, secs: 0 },
		paces: new Map(),
		herPause: false,
		outside: null,
		rewind: 0,
		seeks: 0,
		askedAt: Date.now(),
		stallAt: 0,
		tries: 0,
		failingSince: 0,
		healTimer: null,
		healHeld: false,
		opening: false,
		gaveUp: null,
		wake: null
	};
	const origin = wayIn(o);
	if (prev) {
		// 🧵 A47 · her voice moves to a newer ask: the one it leaves is told as stopped, by that ask
		step(`a newer ask took her voice (#${a.seq} · ${origin})`, {
			state: 'ended',
			why: 'stopped',
			note: null,
			kind: prev.kind,
			message_id: prev.hearing ?? prev.message_id,
			idx: prev.sounding ? prev.sounding.idx : null,
			seq: prev.seq
		});
		if (prev.attached) pageEvent(prev, 'stop');
		if (prev.began === 'stream')
			last = { trace: prev.trace, token: prev.token, message_id: prev.hearing ?? prev.message_id, at: el && prev.attached ? el.currentTime : null };
		teardown(prev);
		if (prev.kind === 'stream' && a.kind === 'stream')
			a.replacedStream = { message_id: prev.hearing ?? prev.message_id, chat_id: prev.chat_id ?? null, id: prev.ticket, ended: 'stopped' };
	}
	active = a;
	emit({
		state: 'loading',
		message_id: a.message_id,
		chat_id: a.chat_id ?? null,
		ticket: null,
		part: null,
		kind: a.kind,
		seq: a.seq,
		why: null,
		note: null,
		skipped: 0,
		resumed: 0,
		retry: null
	}, `asked: ${origin}`);
	if (a.kind === 'stream') sayStream(a, 'loading');
	else if (prev?.kind === 'stream') streamEnded(prev, 'stopped');
	if (prev) {
		sound(prev, { ended: 'stopped', row: null });
		try {
			if (prev.attached || prev.started || prev.playingTold) prev.onEnded?.();
			else prev.onSuperseded?.();
		} catch {}
	}
	if (a.kind === 'stream') return openStream(a);
	if (a.kind === 'browser') return Promise.resolve(startBrowser(a));
	return startClips(a, 0);
}

/** the way in, for her trace (an ask that didn't name itself is named by its kind) */
const wayIn = (o: VoiceAsk): string =>
	o.origin ??
	(o.kind === 'stream'
		? o.follow
			? 'a stream following the reply'
			: o.growing
				? 'a growing stream, as she writes'
				: 'a whole reply'
		: o.kind === 'line'
			? 'a quote'
			: o.kind === 'clips'
				? 'sentence clips'
				: "the browser's own voice");

/** her voice stops, whatever it was saying · 🧵 A47 · always with its cause (her ⏹, the lock screen's stop, a new
 *  send, another tab speaking, …): it's what her trace tells */
export function stopVoice(cause: string) {
	const a = active;
	if (!a) return;
	if (letting?.a === a) letting.cancel();
	if (a.attached) pageEvent(a, 'stop');
	end(a, 'stopped', cause);
}

// ── 🌀 A-LOOP · her voice lets go at a word's edge (lily, dec 31: her new message ends a loop) ───────────────────────
// the sentence playing is laid over its own length, letter by letter (its row: its text, where it starts on the player's
// clock and how long it lasts), and her voice stops at the next gap between two words, at most LET_GO_MAX_MS away, in a
// fade of LET_GO_FADE_MS · anything else that stops her meanwhile (her ⏹, a new reply's voice taking over) stops her at
// once · numbers only in the console
export const LET_GO_MAX_MS = 700; // at most this long to the next word's edge
export const LET_GO_FADE_MS = 90;
let letting: { a: Ask; timer: ReturnType<typeof setTimeout> | null; fade: ReturnType<typeof setInterval> | null; volume: number; cancel: () => void } | null = null;

export function letVoiceGo(cause: string, maxMs = LET_GO_MAX_MS): void {
	const a = active;
	if (!a) return;
	if (letting?.a === a) return; // already letting go
	const player = el;
	if (a.kind !== 'stream' || !a.attached || !player || player.paused || player.ended) return stopVoice(cause);
	const t = player.currentTime;
	const rate = player.playbackRate || 1;
	const edge = wordEdgeAt(a.rows.values(), t);
	const waitMs = edge === null ? 0 : Math.min(maxMs, Math.max(0, ((edge - t) / rate) * 1000 - LET_GO_FADE_MS));
	const volume = player.volume;
	const mine: NonNullable<typeof letting> = {
		a,
		timer: null,
		fade: null,
		volume,
		cancel: () => {
			if (mine.timer) clearTimeout(mine.timer);
			if (mine.fade) clearInterval(mine.fade);
			mine.timer = mine.fade = null;
			try {
				player.volume = volume;
			} catch {}
			if (letting === mine) letting = null;
		}
	};
	letting = mine;
	console.info('🌀 petal voice: lets go at a word edge', { wait_ms: Math.round(waitMs), found: edge !== null });
	mine.timer = setTimeout(() => {
		mine.timer = null;
		if (active !== a) return mine.cancel();
		const t0 = performance.now();
		mine.fade = setInterval(() => {
			const k = Math.min(1, (performance.now() - t0) / LET_GO_FADE_MS);
			try {
				player.volume = volume * (1 - k);
			} catch {}
			if (k < 1) return;
			if (mine.fade) clearInterval(mine.fade);
			mine.fade = null;
			if (letting === mine) letting = null;
			if (active === a) stopVoice(cause); // silent by now: it stops, then its volume comes back for the next stream
			try {
				player.volume = volume;
			} catch {}
		}, 15);
	}, waitMs);
}
export const pauseVoice = () => {
	const a = active;
	if (!a) return;
	if (a.kind === 'browser') {
		try {
			speechSynthesis.pause();
		} catch {}
		emit({ state: 'paused' }, 'her pause');
		return;
	}
	if (!a.attached && (a.healTimer || a.opening || a.tries || a.wake || a.kind === 'clips')) {
		// 🧵 A54 · between two tries (or while one opens, or a clip is fetched again): her pause holds the trying, and it
		// goes on from the same piece when she resumes
		if (a.healTimer) clearTimeout(a.healTimer);
		a.healTimer = null;
		a.healHeld = true;
		emit({ state: 'paused' }, 'her pause (the trying holds)');
		if (a.began === 'stream' && a.kind === 'stream') sayStream(a, 'paused');
		return;
	}
	if (a.attached && el && !el.paused) {
		a.herPause = true; // 🧵 A47 · hers: she resumes where she left off
		el.pause();
	}
};
export const resumeVoice = () => {
	const a = active;
	if (!a) return;
	if (a.kind === 'browser') {
		try {
			speechSynthesis.resume();
		} catch {}
		emit({ state: 'playing' }, 'she resumed');
		return;
	}
	if (a.healHeld) {
		// 🧵 A54 · her pause held the trying: it goes on now, from the same piece
		a.healHeld = false;
		emit({ state: 'loading' }, 'she resumed: the trying goes on');
		if (a.began === 'stream' && a.kind === 'stream') sayStream(a, 'loading');
		if (a.wake) {
			const go = a.wake;
			a.wake = null;
			return go();
		}
		if (a.attached && el?.paused) {
			el.play().catch(() => {
				if (active === a) broke(a, 'she could not be resumed');
			});
			return;
		}
		if (a.kind === 'stream' && !a.opening && !a.attached) void openStream(a);
		return;
	}
	if (a.attached && el?.paused)
		el.play().catch(() => {
			if (active === a) broke(a, 'she could not be resumed');
		});
};
/** one tap: pause her while she speaks, resume her while she's paused */
export const toggleVoice = () => {
	const s = get(voiceThread).state;
	if (s === 'paused') resumeVoice();
	else if (s === 'playing' || s === 'loading') pauseVoice();
};
export const pausePetalStream = pauseVoice;
export const resumePetalStream = resumeVoice;

/** she's speaking (on her way, or sounding) · paused counts as quiet */
export const voiceSpeaking = () => {
	const s = get(voiceThread).state;
	return s === 'loading' || s === 'playing';
};

/** 🧵 A46 · the picker: the voice she chose moved (her settings) · the stream speaks in it from its next sentence (the
 *  one she's hearing finishes as it began), clips from their next clip */
export function revoice() {
	const a = active;
	if (!a?.revoice) return;
	let v: string | undefined;
	try {
		v = a.revoice();
	} catch {
		return;
	}
	if (typeof v !== 'string' || v === a.voice) return;
	a.voice = v;
	if (a.kind === 'stream' && a.ticket)
		fetch(`${AUDIO_API_BASE_URL}/petal-stream/${encodeURIComponent(a.ticket)}/voice`, {
			method: 'POST',
			headers: { ...petalAuth(a.token), 'Content-Type': 'application/json' },
			body: JSON.stringify({ voice: v })
		}).catch(() => null);
}

// ── a stream ───────────────────────────────────────────────────────────────────────────────────────────────
async function openStream(a: Ask): Promise<boolean> {
	const body = {
		voice: a.voice,
		parts: a.parts ?? [],
		meta: a.meta,
		...(a.growing || a.follow ? { growing: true } : {}),
		...(a.follow?.length ? { follow: a.follow } : {}),
		...(a.first ? { first: a.first } : {}),
		...(a.plain ? { plain: true } : {}) // 🎙️ A51 · all in her voice (a heal keeps it: the same ask)
	};
	let res: Response | null = null;
	a.opening = true; // 🧵 A54 · her pause while it opens holds it (it opens, and waits for her)
	try {
		res = await fetch(`${AUDIO_API_BASE_URL}/petal-stream`, {
			method: 'POST',
			headers: { ...petalAuth(a.token), 'Content-Type': 'application/json', ...cloudVoiceHeader() }, // ☁️ A-CLOUD
			body: JSON.stringify(body),
			signal: a.abort.signal
		});
	} catch {
		res = null;
	}
	if (active !== a) return false; // a newer ask took her voice meanwhile: this one never plays
	const opened = res && res.ok ? await res.json().catch(() => null) : null;
	a.opening = false;
	if (active !== a) return false;
	if (!opened?.id) return cantOpen(a);
	a.ticket = opened.id;
	a.trace = opened.trace ?? null;
	a.feed = opened.feed ?? null;
	a.endSeen = false;
	a.endWhy = null;
	a.stopSeen = null;
	a.gaveUp = null; // 🧵 A54 · a fresh stream: the rig hasn't given up on anything in it
	a.doorTries = 0; // its own door, its own few tries
	if (a.message_id && a.trace) {
		const mid = a.message_id;
		spokenMessages.update((s) => (s.has(mid) ? s : new Set(s).add(mid)));
	}
	if ((a.growing || a.follow) && a.feed) a.onFeed?.(a.feed, a.ticket); // after a heal too: her 💗 reaches the stream that plays now
	emit({ ticket: a.ticket });
	sayStream(a, a.started ? 'playing' : 'loading');
	attach(a, `${AUDIO_API_BASE_URL}/petal-stream/${encodeURIComponent(a.ticket!)}`);
	openDoor(a); // 🎙️ right after the src (contract 11.6)
	if (a.healHeld) {
		// 🧵 A54 · she paused while it opened: it waits for her (her resume plays it)
		a.healHeld = false;
		a.herPause = true;
		a.pausedOnce = true;
		emit({ state: 'paused' }, 'her pause (it opened, and waits for her)');
		sayStream(a, 'paused');
		return true;
	}
	try {
		await el!.play();
	} catch (err) {
		const name = (err as { name?: string } | null)?.name ?? '';
		if (active === a && !a.started) broke(a, 'the stream could not start');
		// 🧵 A54 · a stream opened again that can't play its source is one more try (her pause, or a page not allowed to
		// play yet, is never a break)
		else if (active === a && a.tries && name !== 'AbortError' && name !== 'NotAllowedError')
			broke(a, 'the stream could not start again');
	}
	return true;
}

/** the stream couldn't open (the rig out of reach, lameenc missing): a whole reply speaks as sentence clips */
function cantOpen(a: Ask): boolean | Promise<boolean> {
	if (a.fallback && a.parts?.length && !a.resumed) return toClips(a, 0);
	if (a.resumed && a.started) {
		// 🧵 A54 · it couldn't be opened again: one more try after its wait (the window decides when she stops)
		heal(a, 'her stream could not be opened again');
		return false;
	}
	end(
		a,
		'broken',
		a.resumed ? 'her stream could not be opened again after a break' : 'her stream could not be opened (the rig out of reach)',
		a.resumed ? 'her voice broke off and could not come back' : null
	);
	return false;
}

/** a whole reply's stream falls back to its sentence clips (the same ask: nothing else may start meanwhile) */
function toClips(a: Ask, from: number): Promise<boolean> {
	const parts = a.parts ?? [];
	const first = a.first ?? 0;
	a.kind = 'clips';
	a.clips = { count: parts.length, idx: (i) => first + i, text: (i) => parts[i]?.text ?? '' };
	emit({ kind: 'clips', ticket: null }, 'her stream could not go on before her first sound: her sentence clips instead');
	// 🎙️ A51 · her clips speak in her home voice: a voice tag is a stream's (the trace says so, once)
	if (parts.some((p) => typeof p.voice === 'string'))
		step('her sentence clips read every voice tag in her home voice (voice tags live in her stream)');
	streamEnded(a, 'broken');
	return startClips(a, from);
}

/** the player can't go on: before her first sound, the fallback (or her error); after it, the stream heals once */
function broke(a: Ask, why: string) {
	if (active !== a) return;
	if (a.kind === 'clips' || a.kind === 'line') return clipBroke(a);
	if (a.kind !== 'stream') return end(a, 'broken', why);
	if (a.gaveUp) return rigGaveUp(a, why); // 🧵 A54 · the rig tried a piece for its whole window: she stops at it
	if (!a.started) {
		if (a.fallback && a.parts?.length && !a.resumed) {
			teardownStream(a);
			void toClips(a, 0);
			return;
		}
		return end(a, 'broken', `before her first sound: ${why}`);
	}
	heal(a, why);
}

/** the element and the door let go, the ask stays hers (a heal or a fallback follows at once) */
function teardownStream(a: Ask) {
	closeDoor(a);
	if (a.frame && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(a.frame);
	a.frame = 0;
	detach(a);
}

/** the element reached its end: the rig said `end` → she finished · otherwise the stream was cut short → it heals ·
 *  🧵 A47 · named, never guessed: a stream that ended before her first sound broke (it never said "finished"), and a
 *  stream whose events door told nothing ends as heard, saying so */
function ended(a: Ask) {
	if (a.kind === 'clips' || a.kind === 'line') return clipEnded(a);
	if (a.kind !== 'stream') return;
	if (a.endSeen) {
		pageEvent(a, 'end');
		return end(
			a,
			'natural',
			a.endWhy ? `she said all the rig had (${a.endWhy})` : 'she finished: the rig said end and the player played all of it'
		);
	}
	if (!a.started) return broke(a, a.stopSeen ? `the stream was cut (${a.stopSeen})` : 'the stream ended before her first sound');
	if (!a.rows.size && !a.lastSeq && !a.stopSeen) {
		pageEvent(a, 'end');
		return end(a, 'natural', 'the player played all it was given (her events door told nothing: no end, no cut)');
	}
	heal(a, a.stopSeen ? `the stream was cut (${a.stopSeen})` : 'the stream ended early (no end from the rig)');
}

/** 🧵 A46 · a stream that broke after her first sound picks up where it broke: from the sentence she was on (said
 *  again from its start) or, if she had heard it through, the next · 🧵 A54 · and again, as often as it breaks, after
 *  growing waits (healWait), while the message is still meant to play: her pause holds the trying, her stop ends it.
 *  only once the piece has failed for HEAL_WINDOW_MS (or the rig gave up on it) does she stop, at that piece */
function heal(a: Ask, why: string, counts = true) {
	if (active !== a) return;
	if (a.gaveUp) return rigGaveUp(a, why); // 🧵 A54 · the rig tried that piece for its whole window: she stops at it
	if (a.healTimer || a.opening) return; // 🧵 A54 · a try already waits its turn (or opens): the same failure
	// a stream that never sounded since the last try still holds the piece that failed (her clock can't say more)
	const from = !a.attached && a.tries ? slicesNow(a) : resumeFrom(a, counts);
	if (from === 'done') {
		pageEvent(a, 'end');
		return end(a, 'natural', `she had said all of it when the stream let go (${why})`);
	}
	if (!from) {
		pageEvent(a, 'stop');
		return end(a, 'broken', `a break with nowhere to pick up from (${why})`, `her voice broke off (${why}): it stopped here`);
	}
	let wait = 0;
	if (counts) {
		// 🧵 A47 · an outside pause asks again at once, never counted as a break
		a.resumed += 1;
		a.tries += 1;
		a.failingSince ||= Date.now();
		wait = healWait(a.tries);
		if (Date.now() - a.failingSince + wait > healWindow()) return giveUp(a, from, why);
	}
	console.info(`🧵 her voice broke (${why}): picking up where it broke${wait ? ` in ${secs(wait)} s` : ''}`);
	teardownStream(a);
	for (const r of a.rows.values()) r.stale = true; // their clock was the broken stream's
	a.skips = a.skips.filter((s) => s.told);
	a.marks = [];
	a.parts = from.parts ?? a.parts;
	a.first = from.first ?? a.first;
	a.follow = from.follow ?? a.follow;
	const at = pieceOf(a, from);
	const retry: VoiceRetry | null = counts
		? { message_id: at.message_id, idx: at.idx, tries: a.tries, wait_s: wait / 1000, why: why.slice(0, 160), by: 'page', at: Date.now() }
		: null;
	const held = a.healHeld;
	emit(
		{ state: held ? 'paused' : 'loading', resumed: a.resumed, ticket: null, ...(retry ? { retry } : {}) },
		counts
			? `picking up where it broke (${why})${wait ? `, in ${secs(wait)} s` : ''} · try ${a.tries + 1}`
			: `picking up where it broke (${why})`
	);
	sayStream(a, held ? 'paused' : 'loading');
	if (held) return; // her pause holds the trying: her resume opens it
	if (!wait) return void openStream(a);
	a.healTimer = setTimeout(() => {
		a.healTimer = null;
		if (active === a && !a.healHeld && !a.attached && !a.opening) void openStream(a);
	}, wait);
}

/** 🧵 A54 · the piece a break holds now: what the ask would ask the stream for, as it stands */
function slicesNow(a: Ask): { parts?: PetalPart[]; first?: number; follow?: FollowSegment[] } {
	return a.follow?.length ? { follow: a.follow } : { parts: a.parts ?? [], first: a.first ?? 0 };
}
/** 🧵 A54 · the piece a pick-up starts from: its reply, and its place in it */
function pieceOf(a: Ask, from: { parts?: PetalPart[]; first?: number; follow?: FollowSegment[] }): { message_id: string | null; idx: number | null } {
	if (from.follow?.length) return { message_id: from.follow[0].message_id, idx: from.follow[0].given ?? 0 };
	return { message_id: a.message_id, idx: from.first ?? a.first ?? 0 };
}
/** 🧵 A54 · every try failed for the whole window: she stops at the piece, and her play button picks up from it */
function giveUp(a: Ask, from: { parts?: PetalPart[]; first?: number; follow?: FollowSegment[] }, why: string) {
	const at = pieceOf(a, from);
	keepResume(at.message_id, at.idx, why);
	pageEvent(a, 'stop');
	const took = Date.now() - a.failingSince;
	const span = took >= 60000 ? `${Math.round(took / 60000)} min` : `${Math.round(took / 1000)} s`;
	end(
		a,
		'broken',
		`every try failed for ${span} (${a.tries} tries · ${why})`,
		`her voice couldn't reach that line after ${a.tries} tries: play picks up from it`
	);
}
/** 🧵 A54 · the rig tried one piece for its whole window and stopped her stream there (`stop` · gave_up) */
function rigGaveUp(a: Ask, why: string) {
	const g = a.gaveUp!;
	keepResume(g.message_id ?? a.message_id, g.idx, a.stopSeen ?? why);
	pageEvent(a, 'stop');
	end(
		a,
		'broken',
		`the rig tried a line until its window ran out (${a.stopSeen ?? why})`,
		`her voice couldn't reach that line after ${g.tries || 'many'} tries: play picks up from it`
	);
}
/** 🧵 A54 · audio for a piece flows again: nothing is failing any more (the next break starts its waits anew) */
function flowsAgain(a: Ask) {
	if (!a.tries && !get(voiceThread).retry) return;
	a.tries = 0;
	a.failingSince = 0;
	emit({ retry: null });
}

/** 🧵 A47 · an alarm, a call (anything but her) paused the player mid-sentence: she comes back from that sentence's
 *  start at her own speed. the player goes back itself when it can (the stream still holds it); else the stream is
 *  asked again from that sentence (a heal that never counts as a break) */
function backFromOutside(a: Ask) {
	const o = a.outside;
	a.outside = null;
	const e = el;
	if (!o || !e || active !== a || !a.attached) return;
	try {
		e.defaultPlaybackRate = a.rate;
		e.playbackRate = a.rate; // at her speed, whatever the pause did to the player
	} catch {}
	const row = o.row && !o.row.stale ? o.row : null;
	if (!row || o.at - row.start < 0.35) return; // caught at a sentence's very start (or between two): on from there
	let can = false;
	try {
		for (let i = 0; i < e.seekable.length; i++)
			if (e.seekable.start(i) <= row.start + 0.01 && e.seekable.end(i) >= row.start) can = true;
	} catch {}
	if (can) {
		a.rewind += 1; // the trail goes back with her, to the sentence's first word
		try {
			e.currentTime = row.start;
		} catch {}
		console.info('🧵 an outside pause: she picks up from the start of her sentence');
		step("back after a pause not hers: from her sentence's start, at her speed");
		return look(a);
	}
	if (a.kind !== 'stream' || !a.ticket) return;
	console.info('🧵 an outside pause: her stream is asked again from the start of her sentence');
	heal(a, 'an outside pause', false);
}

/** where a broken stream picks up: the parts (a whole reply) or the replies (followed) from the sentence she was on */
function resumeFrom(a: Ask, broken = true): 'done' | { parts?: PetalPart[]; first?: number; follow?: FollowSegment[] } | null {
	const t = el && a.attached ? el.currentTime : a.sounding ? a.sounding.start + a.sounding.duration : 0;
	// the last sentence she reached (sounding now, or begun before a quiet stretch), forward only
	let s = a.sounding;
	for (const r of a.rows.values()) if (!r.stale && r.start <= t && (!s || r.order > s.order)) s = r;
	// heard to its end (🧵 A47 · an outside pause always says its sentence again: it caught her inside it)
	const through = broken && !!s && !s.estimated && t >= s.start + s.duration - 0.25;
	if (a.follow?.length) {
		const segs = a.follow;
		const at = s ? Math.max(0, segs.findIndex((g) => g.message_id === s.mid)) : 0;
		const g = segs[at];
		if (!g) return null;
		let given = s && s.mid === g.message_id ? (s.cue ? 0 : s.idx + (through ? 1 : 0)) : 0;
		given = Math.max(given, g.given ?? 0);
		const lead = !s || (s.cue && !through) || (s.mid !== g.message_id && given === 0) ? g.lead : '';
		let rest = segs.slice(at + 1);
		if (a.keep) {
			const k = segs.findIndex((x) => x.message_id === a.keep);
			rest = k >= 0 && k > at ? segs.slice(at + 1, k + 1) : [];
		}
		return { follow: [{ ...g, lead: lead ?? '', given }, ...rest] };
	}
	const parts = a.parts ?? [];
	const first = a.first ?? 0;
	const next = s ? s.idx + (through ? 1 : 0) : first;
	if (next - first >= parts.length) return 'done';
	return { parts: parts.slice(Math.max(0, next - first)), first: next };
}

// ── the events door (contract 11.6) ─────────────────────────────────────────────────────────────────────────
function openDoor(a: Ask, after = 0) {
	closeDoor(a);
	if (!a.ticket || typeof EventSource === 'undefined') return;
	const ticket = a.ticket;
	let es: EventSource;
	try {
		es = new EventSource(
			`${AUDIO_API_BASE_URL}/petal-stream/${encodeURIComponent(ticket)}/events${after ? `?after=${after}` : ''}`
		);
	} catch {
		return;
	}
	a.door = es;
	const take = (ev: Event, type?: string) => {
		if (a.door !== es || active !== a) return;
		const data = (ev as MessageEvent).data;
		let raw: Record<string, unknown> | null = null;
		try {
			raw = data ? JSON.parse(data) : {};
		} catch {
			return;
		}
		const t = type ?? (raw?.type as string | undefined) ?? 'sentence';
		if (typeof raw?.seq === 'number') a.lastSeq = Math.max(a.lastSeq, raw.seq);
		if (t === 'end') {
			a.endSeen = true;
			a.endWhy = typeof raw?.why === 'string' ? raw.why.slice(0, 160) : null;
			step(`the rig said end${a.endWhy ? ` (${a.endWhy})` : ''}: all of her is in the stream (the player plays on from what it holds)`);
			return closeDoor(a); // the rig is done saying what she'll say: the player plays on from what it holds
		}
		if (t === 'stop') {
			a.stopSeen = typeof raw?.reason === 'string' ? raw.reason : 'cut';
			if (raw?.gave_up === true && num(raw.idx) !== null) {
				// 🧵 A54 · the rig tried one piece for its whole window: she stops at it, her play picks up from it
				const mid = typeof raw.message_id === 'string' ? raw.message_id : a.message_id;
				a.gaveUp = { message_id: mid ?? null, idx: num(raw.idx)!, tries: num(raw.tries) ?? 0 };
			}
			step(`the rig stopped her stream (${a.stopSeen})`);
			return closeDoor(a);
		}
		if (t === 'retry') return addRetry(a, raw); // 🧵 A54 · the rig asks her voice for a piece again, after a wait
		if (t === 'skip') return addSkip(a, raw);
		if (t === 'saying') return addSaying(a, raw); // 🧵 A47 · where a take begins, ahead of its length
		if (t === 'voices') return tookVoices(raw); // 🎙️ A51 · a reply's voices, the rig's own numbers
		addRow(a, raw, t);
	};
	es.addEventListener('saying', (ev) => take(ev, 'saying'));
	es.addEventListener('sentence', (ev) => take(ev, 'sentence'));
	es.addEventListener('skip', (ev) => take(ev, 'skip'));
	es.addEventListener('retry', (ev) => take(ev, 'retry')); // 🧵 A54
	es.addEventListener('voices', (ev) => take(ev, 'voices'));
	es.addEventListener('end', (ev) => take(ev, 'end'));
	es.addEventListener('stop', (ev) => take(ev, 'stop'));
	es.onmessage = (ev) => take(ev);
	es.onerror = () => {
		if (a.door !== es || es.readyState !== (EventSource as any).CLOSED) return; // it comes back by itself (Last-Event-ID)
		a.door = null;
		// 🧵 A46 · a door shut while she still speaks: asked again from the last event it gave · 🧵 A54 · a few times,
		// each wait longer (1 · 2 · 5 s): her voice plays on meanwhile, the door only tells where she is
		const DOOR_WAITS = [1000, 2000, 5000];
		if (active === a && a.ticket === ticket && !a.endSeen && !a.stopSeen && a.doorTries < DOOR_WAITS.length) {
			const wait = DOOR_WAITS[a.doorTries];
			step(`her events door shut: asked again in ${secs(wait)} s`);
			a.doorTries += 1;
			setTimeout(() => {
				if (active === a && a.ticket === ticket && !a.door) openDoor(a, a.lastSeq);
			}, wait);
		}
	};
}
function closeDoor(a: Ask) {
	try {
		a.door?.close();
	} catch {}
	a.door = null;
}

/** 🧵 A45 · a followed stream may carry several replies (🍒 a pick, read in one stream): each one's first sentence
 *  marks where it begins, and the reply she's hearing changes when the player reaches it, never earlier */
function noteReply(a: Ask, message_id: string, start: number) {
	if (!a.marks.some((x) => x.message_id === message_id)) {
		a.marks.push({ start, message_id });
		a.marks.sort((x, y) => x.start - y.start);
		if (a.trace) spokenMessages.update((s) => (s.has(message_id) ? s : new Set(s).add(message_id)));
	}
}
/** 🧵 A45 · where her 💗 ends the stream on the player's clock: the first reply to begin after the one she kept */
function cutAt(a: Ask): number | null {
	if (!a.keep) return null;
	const kept = a.marks.find((x) => x.message_id === a.keep);
	const next = a.marks.find((x) => x.message_id !== a.keep && (!kept || x.start > kept.start));
	return next ? next.start : null;
}

const rowKey = (mid: string | null, idx: number) => `${mid ?? ''}\u0000${idx}`;

// ── 🎙️ A51 · her voices, per reply: which voice said how much, and how her tags fared (memory only, numbers and
// names only: never her words) · live from the sentences as they're told, then the rig's own numbers (its `voices`
// event, right before her end) · her trace panel draws them (Ctrl+Alt+V)
export type VoiceTally = { sentences: number; seconds: number; tags: number };
export type ReplyVoices = {
	message_id: string;
	home: string | null;
	voices: Record<string, VoiceTally>;
	tags: number;
	unclosed: number;
	stray: number;
	unknown: number;
	noop: number;
	not_hers: number;
	held: number;
	refused: number;
	plain: boolean;
	notes: Record<string, number>; // live: "tag · why" → sentences (a tag that didn't take)
	final: boolean; // the rig's own numbers arrived
	at: number;
};
const VOICES_KEPT = 12;
export const replyVoices = writable<ReplyVoices[]>([]);
export const plainTaps = writable(0); // 🎙️ "all in her voice", tapped on this page (each one-time)
const blankVoices = (mid: string): ReplyVoices => ({
	message_id: mid,
	home: null,
	voices: {},
	tags: 0,
	unclosed: 0,
	stray: 0,
	unknown: 0,
	noop: 0,
	not_hers: 0,
	held: 0,
	refused: 0,
	plain: false,
	notes: {},
	final: false,
	at: Date.now()
});
function touchVoices(mid: string, f: (r: ReplyVoices) => void) {
	replyVoices.update((list) => {
		const i = list.findIndex((r) => r.message_id === mid);
		const r = i >= 0 ? { ...list[i], voices: { ...list[i].voices }, notes: { ...list[i].notes } } : blankVoices(mid);
		f(r);
		r.at = Date.now();
		return [...list.filter((x) => x.message_id !== mid), r].slice(-VOICES_KEPT);
	});
}
const counted = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 0);
/** the rig's own numbers for one reply (its `voices` event) */
function tookVoices(raw: Record<string, unknown> | null) {
	const mid = typeof raw?.message_id === 'string' ? raw.message_id : null;
	if (!raw || !mid || !raw.voices || typeof raw.voices !== 'object') return;
	touchVoices(mid, (r) => {
		r.final = true;
		r.home = typeof raw.home === 'string' ? raw.home.slice(0, 64) : r.home;
		r.voices = {};
		for (const [name, n] of Object.entries(raw.voices as Record<string, Record<string, unknown>>).slice(0, 16))
			if (n && typeof n === 'object')
				r.voices[name.slice(0, 64)] = { sentences: counted(n.sentences), seconds: counted(n.seconds), tags: counted(n.tags) };
		for (const k of ['tags', 'unclosed', 'stray', 'unknown', 'noop', 'not_hers', 'held', 'refused'] as const)
			r[k] = counted(raw[k]);
		r.plain = raw.plain === true;
	});
}
/** a sentence told (live, until the rig's own numbers come): its voice's count, and the tag around it when that tag
 *  didn't take */
function voiceNote(a: Ask, e: VoiceEvent) {
	if (e.type !== 'sentence' && e.type !== 'saying') return;
	const mid = e.message_id ?? a.message_id;
	if (!mid || e.cue) return;
	const key = rowKey(mid, e.idx);
	const seen = (a.voiceSeen ??= new Map<string, boolean>());
	const was = seen.get(key); // undefined: new · false: only begun (saying) · true: its length is in
	if (was === true || (was === false && e.type === 'saying')) return;
	seen.set(key, e.type === 'sentence');
	touchVoices(mid, (r) => {
		if (r.final) return; // the rig's own numbers win
		if (a.plain) r.plain = true;
		const v = e.voice ?? a.voice ?? '';
		const t = (r.voices[v] ??= { sentences: 0, seconds: 0, tags: 0 });
		if (was === undefined) t.sentences += 1;
		if (e.type === 'sentence') t.seconds = Math.round((t.seconds + e.duration) * 1000) / 1000;
		if (was === undefined && e.why) {
			const k = `${e.tag ?? ''} · ${e.why}`;
			r.notes[k] = (r.notes[k] ?? 0) + 1;
		}
	});
}

function addRow(a: Ask, raw: unknown, type: string) {
	const e = voiceEvent(raw, type);
	if (!e || e.type !== 'sentence') return;
	if (e.message_id) noteReply(a, e.message_id, e.start);
	if (a.keep && e.message_id && e.message_id !== a.keep) return look(a); // past her 💗: never heard, never told
	const mid = e.message_id ?? a.message_id;
	const k = rowKey(mid, e.idx);
	const had = a.rows.get(k);
	if (had && had.estimated && !had.stale && Math.abs(e.start - had.start) < 0.05) {
		// 🧵 A47 · the take is over: its exact length now (the start was already known · the trail re-times, never back)
		had.duration = e.duration;
		had.text = e.text;
		had.estimated = false;
		if (e.floor) had.floor = e.floor;
		if (e.voice) had.voice = e.voice;
		if (e.loose) had.loose = true; // 🔊
	} else if (had) {
		// told again (a take made again, a healed stream telling it on its own clock): the later start wins, its order stays
		if (!had.stale && e.start <= had.start) return;
		had.start = e.start;
		had.duration = e.duration;
		had.text = e.text;
		had.stale = false;
		had.estimated = false;
		had.take = (had.take ?? 1) + 1; // its audio begins again from its start: the trail begins it again too
		if (e.floor) had.floor = e.floor;
		if (e.voice) had.voice = e.voice;
		if (e.loose) had.loose = true; // 🔊
	} else
		a.rows.set(k, {
			mid,
			idx: e.idx,
			text: e.text,
			start: e.start,
			duration: e.duration,
			cue: !!e.cue,
			order: ++a.order,
			take: 1,
			...(e.floor ? { floor: e.floor } : {}),
			...(e.voice ? { voice: e.voice } : {}),
			...(e.loose ? { loose: true as const } : {}) // 🔊
		});
	voiceNote(a, e); // 🎙️ A51 · a tag that didn't take, for her trace
	if (!e.cue && e.duration > 0.3 && e.text) {
		a.pace.chars += e.text.length; // her voice's own pace, for the next estimate
		a.pace.secs += e.duration;
		learnPace(a.paces, e.voice ?? a.voice, e.text.length, e.duration); // 🛰️ A55 · each voice its own
		learnPace(voicePaces, e.voice ?? a.voice, e.text.length, e.duration);
	}
	tell(a, e);
	look(a);
}

const PACE_GUESS = 14; // characters a second, until this ask has heard her (her voice runs about 13–16)
// 🛰️ A55 · each voice speaks in its own pace (a voice tag's voice may run far slower or quicker than hers): a sentence's
// length is guessed in the pace of the voice saying it. the trail followed one pace for every voice, so under a voice
// tag the lead raced to the end of its words and waited there (a slower voice) or lagged, then hopped (a quicker one)
export type Pace = { chars: number; secs: number };
const PACE_MIN_S = 1.5; // seconds of a voice heard before its pace guides a guess
const PACE_KEEP_S = 60; // the newest minute or so of each voice weighs most (older seconds halve away)
/** a pace a voice could speak in (letters a second): a take cut short, or a stray number, never guides a guess */
const plausible = (v: number | null | undefined): v is number => typeof v === 'number' && v >= 3 && v <= 60;
const voicePaces = new Map<string, Pace>(); // this visit, every ask: each voice's pace (names and numbers only, memory only)
const rigPaces = new Map<string, number>(); // the rig's last word on each voice's pace (its `saying` events)
const paceKey = (voice: string | null | undefined) => (voice ?? '').trim().toLowerCase();
/** a take heard whole: its letters and seconds join its voice's pace */
export function learnPace(map: Map<string, Pace>, voice: string | null | undefined, chars: number, secs: number) {
	if (!(secs > 0.3) || !plausible(chars / secs)) return;
	const k = paceKey(voice);
	const p = map.get(k) ?? { chars: 0, secs: 0 };
	p.chars += chars;
	p.secs += secs;
	if (p.secs > PACE_KEEP_S) {
		p.chars /= 2;
		p.secs /= 2;
	}
	map.set(k, p);
	if (map.size > 64) map.delete(map.keys().next().value as string);
}
/** 🛰️ A55 · the pace a sentence in `voice` is guessed in: this reply's own takes of that voice (the freshest) · the
 *  rig's measure of it (every stream, and the gate's own profile for a voice it hasn't heard) · this visit's · then her
 *  usual pace (a voice never heard yet) */
export function paceOf(
	ask: { pace: Pace; paces: Map<string, Pace> },
	voice: string | null | undefined,
	hint: number | null | undefined,
	seen: Map<string, Pace> = voicePaces
): number {
	const k = paceKey(voice);
	const own = ask.paces.get(k);
	if (own && own.secs >= PACE_MIN_S) return own.chars / own.secs;
	if (plausible(hint)) return hint;
	const rig = rigPaces.get(k);
	if (plausible(rig)) return rig;
	const was = seen.get(k);
	if (was && was.secs >= PACE_MIN_S) return was.chars / was.secs;
	if (!k && ask.pace.secs >= PACE_MIN_S) return ask.pace.chars / ask.pace.secs; // a voice never named (A47, as before)
	return PACE_GUESS;
}
/** how long a sentence will take, before its take is over: its letters at its voice's pace (an estimate, open-ended) */
const estimate = (a: Ask, text: string, voice?: string | null, hint?: number | null) =>
	Math.max(0.4, text.length / paceOf(a, voice, hint));

/** 🧵 A47 · a take's first sample is in the stream: the sentence begins here on her clock (its exact length follows) */
function addSaying(a: Ask, raw: unknown) {
	const e = voiceEvent(raw, 'saying');
	if (!e || e.type !== 'saying') return;
	if (e.message_id) noteReply(a, e.message_id, e.start);
	if (a.keep && e.message_id && e.message_id !== a.keep) return look(a);
	const mid = e.message_id ?? a.message_id;
	const k = rowKey(mid, e.idx);
	const had = a.rows.get(k);
	if (plausible(e.pace)) rigPaces.set(paceKey(e.voice ?? a.voice), e.pace); // 🛰️ A55 · the rig's word on this voice
	const duration = estimate(a, e.text, e.voice ?? a.voice, e.pace);
	if (had) {
		if (!had.stale && e.start <= had.start) return; // known already (its sentence came first, or this again)
		had.start = e.start;
		had.duration = duration;
		had.text = e.text;
		had.stale = false;
		had.estimated = true;
		had.take = (had.take ?? 1) + 1;
		if (e.floor) had.floor = e.floor;
		if (e.voice) had.voice = e.voice;
		if (e.loose) had.loose = true; // 🔊
	} else
		a.rows.set(k, {
			mid,
			idx: e.idx,
			text: e.text,
			start: e.start,
			duration,
			cue: !!e.cue,
			order: ++a.order,
			estimated: true,
			take: 1,
			...(e.floor ? { floor: e.floor } : {}),
			...(e.voice ? { voice: e.voice } : {}),
			...(e.loose ? { loose: true as const } : {}) // 🔊
		});
	voiceNote(a, e); // 🎙️ A51
	look(a);
}

/** 🧵 A54 · the rig asks her voice for a piece again (a take broke), after `wait_s`: its quiet note, while it tries */
function addRetry(a: Ask, raw: Record<string, unknown> | null) {
	if (!raw) return;
	const mid = typeof raw.message_id === 'string' ? raw.message_id : a.message_id;
	if (a.keep && mid && mid !== a.keep) return;
	const retry: VoiceRetry = {
		message_id: mid ?? null,
		idx: num(raw.idx),
		tries: num(raw.try) ?? 1,
		wait_s: num(raw.wait_s) ?? 0,
		why: typeof raw.why === 'string' ? raw.why.slice(0, 80) : 'broken',
		by: 'rig',
		at: Date.now()
	};
	emit({ retry });
	step(`the rig asks her voice for a line again in ${retry.wait_s} s (try ${retry.tries + 1} · ${retry.why})`);
}

function addSkip(a: Ask, raw: Record<string, unknown> | null) {
	if (!raw) return;
	const idx = num(raw.idx);
	const at = num(raw.at);
	if (idx === null || at === null) return;
	const mid = typeof raw.message_id === 'string' ? raw.message_id : a.message_id;
	if (a.keep && mid && mid !== a.keep) return;
	a.skips.push({ mid, idx, text: typeof raw.text === 'string' ? raw.text : '', at, why: typeof raw.why === 'string' ? raw.why : 'broken' });
	look(a);
}

/** her clock, looked at: the reply she hears, the sentence sounding (forward only), the lines given up she reached, and
 *  (only near an edge) one more look on the next frame */
function look(a: Ask) {
	if (active !== a || !a.attached || !el) return;
	const t = clock(el).t;
	if (a.kind === 'stream') {
		const cut = cutAt(a);
		if (cut !== null && t >= cut - 0.05) {
			// her 💗 kept this reply, and the voice had gone ahead into the next: she ends here, as at a natural end
			pageEvent(a, 'end');
			return end(a, 'natural', 'her heart kept this reply: she ends where the next one begins');
		}
		if (a.marks.length) {
			// 🍒 A55 · one mark is enough: a stream healed past the first side holds only the second (her ears are in it)
			let at = a.marks[0].message_id;
			for (const x of a.marks) if (x.start <= t + 0.05) at = x.message_id;
			a.hearing = at;
		}
	}
	let cur: VoiceRow | null = null;
	for (const r of a.rows.values())
		if (!r.stale && r.start <= t && (r.estimated || t < r.start + r.duration) && (!cur || r.order > cur.order)) cur = r;
	if (cur && a.sounding && cur.order < a.sounding.order) cur = null; // forward only: never back to an earlier sentence
	if (cur && cur !== a.sounding) a.sounding = cur;
	if (cur?.loose && !cur.cue) reachedLoose(cur); // 🔊 a line spoken on its last chance, now in her ears
	// 🧵 A54 · her player is inside a piece again (never only told of one): nothing is failing any more
	if (cur && !el.paused && (a.tries || get(voiceThread).retry)) flowsAgain(a);
	let reached: VoiceSkip | undefined;
	for (const s of a.skips)
		if (!s.told && t >= s.at - 0.02) {
			s.told = true;
			a.skipped += 1;
			reached = s;
		}
	const state = get(voiceThread).state;
	if (reached) ringNote('skip', { idx: reached.idx, cause: reached.why }); // 🎧 A48 · on her playback's timeline
	emit({
		message_id: a.hearing ?? a.message_id,
		part: a.sounding ? a.sounding.idx : null,
		floor: a.sounding?.floor ?? null, // 🔓 A48
		voice: a.sounding?.voice ?? null, // 🎙️ A51
		skipped: a.skipped,
		...(reached
			? { note: `her voice skipped a line it could not say (${reached.why})` }
			: {})
	}, reached ? 'her voice reached a line the rig gave up' : undefined);
	if (a.began === 'stream' && a.kind === 'stream' && state !== 'loading' && state !== 'idle')
		sayStream(a, el.paused ? 'paused' : 'playing');
	sound(a, reached ? { skip: reached } : {});
	// the next edge: only in its last 300 ms is her clock read again on the next frame (no timer ever decides)
	if (el.paused || !visible() || a.frame) return;
	const rate = el.playbackRate || 1;
	let edge = cur && !cur.estimated ? cur.start + cur.duration : Infinity;
	for (const r of a.rows.values()) if (!r.stale && r.start > t && r.start < edge) edge = r.start;
	for (const s of a.skips) if (!s.told && s.at > t && s.at < edge) edge = s.at;
	// 🍒 A-MEND-b · where her 💗 ends the stream is an edge too (the other side's rows never come in): she ends right
	// there, on her clock, never a breath of the other side's cue first
	const cut = a.kind === 'stream' ? cutAt(a) : null;
	if (cut !== null && cut - 0.05 > t && cut - 0.05 < edge) edge = cut - 0.05;
	if (edge < Infinity && (edge - t) / rate < 0.3)
		a.frame = raf(() => {
			a.frame = 0;
			look(a);
		});
}

/** the sentence sounding now in her voice (the trail's truth), with its ask · null when none */
export function soundingNow(): { seq: number; row: VoiceRow | null; message_id: string | null } | null {
	const a = active;
	if (!a) return null;
	return { seq: a.seq, row: a.sounding, message_id: a.hearing ?? a.message_id };
}
/** for her console and the tests: the rows the playing ask holds (ids, places, clocks) */
export function voiceRows(): VoiceRow[] {
	return active ? [...active.rows.values()].sort((x, y) => x.order - y.order) : [];
}

// ── clips: a quote's line, a reply's sentences when the stream can't open, the in-browser engine ─────────────────
async function speechClip(a: Ask, i: number, signal: AbortSignal): Promise<Clip | null> {
	const c = a.clips!;
	const text = c.text(i);
	const idx = c.idx ? c.idx(i) : (a.first ?? 0) + i;
	const known = a.kind === 'line' ? (a.petal ?? null) : a.message_id ? { message_id: a.message_id, idx } : null;
	// ☁️ A-SKIN · the clip says whose chat it is: a cloud room's is known to the server even without its header (B-CLOUD)
	const petal = known || a.chat_id ? { ...(known ?? {}), ...(a.chat_id ? { chat_id: a.chat_id } : {}) } : null;
	const res = await fetch(`${AUDIO_API_BASE_URL}/speech`, {
		method: 'POST',
		headers: { ...petalAuth(a.token), 'Content-Type': 'application/json', ...cloudVoiceHeader() }, // ☁️ A-CLOUD
		body: JSON.stringify({ input: text, ...(a.voice ? { voice: a.voice } : {}), ...(petal ? { petal } : {}) }),
		signal
	}).catch(() => null);
	if (!res?.ok) return null;
	let seg: Clip['seg'] = null;
	let looseClip = false; // 🔊 spoken on its last chance
	try {
		const h = res.headers.get('X-Petal-Voice');
		const told = h ? JSON.parse(decodeURIComponent(h)) : null;
		const events: { type?: string; start?: number; duration?: number; fallback?: string }[] = Array.isArray(told)
			? told
			: Array.isArray(told?.events)
				? told.events
				: [];
		const said = events.find((e) => e?.type === 'sentence') ?? (Array.isArray(told) ? told[0] : null);
		if (said && Number.isFinite(said.start) && Number.isFinite(said.duration))
			seg = { start: said.start as number, duration: Math.max(0, said.duration as number) };
		if (said?.fallback === 'loose') looseClip = true; // 🔊 its last chance, told in its events too
	} catch {}
	const silent = !!res.headers.get('X-Petal-Silenced');
	const skip = res.headers.get('X-Petal-Welfare') === 'skipped' ? 'welfare spent every take' : null;
	if (res.headers.get('X-Petal-Welfare') === 'loose') looseClip = true; // 🔊
	if (silent) return { url: '', seg: null, silent: true };
	const blob = await res.blob().catch(() => null);
	if (!blob) return null;
	return { url: URL.createObjectURL(blob), seg, skip, ...(looseClip ? { loose: true } : {}) };
}

/** 🧵 A54 · the wait before a clip's next try (never quicker than A46's 0.7 s) */
const clipWait = (tries: number) => Math.max(700, healWait(tries));
/** 🧵 A54 · her pause holds a clip's trying: on when she resumes (or as soon as the ask lets go) */
const heldFor = (a: Ask) =>
	a.healHeld && active === a ? new Promise<void>((r) => (a.wake = r)) : Promise.resolve();
/** one clip, asked again with growing waits while it fails (🧵 A54: A46 asked once more) · her pause holds the trying,
 *  her stop ends it · null: every try failed for HEAL_WINDOW_MS (or the ask let go) */
function clipFor(a: Ask, i: number): Promise<Clip | null> {
	const c = a.clip!;
	const had = c.next.get(i);
	if (had) return had;
	const make = a.clips?.make ?? ((j: number, s: AbortSignal) => speechClip(a, j, s));
	const once = () => make(i, a.abort.signal).catch(() => null);
	const p = (async () => {
		let got = await once();
		let tries = 0;
		const since = Date.now();
		while (!got && !a.abort.signal.aborted && active === a) {
			tries += 1;
			const wait = clipWait(tries);
			if (Date.now() - since + wait > healWindow()) return null;
			const idx = a.clips?.idx ? a.clips.idx(i) : (a.first ?? 0) + i;
			const retry: VoiceRetry = { message_id: a.message_id, idx, tries, wait_s: wait / 1000, why: 'the clip could not be made', by: 'page', at: Date.now() };
			(c.trying ??= new Map()).set(i, retry); // she reaches it while it's tried: playClip says so then
			if (c.i === i) emit({ retry }, `a sentence clip could not be made: asked again in ${secs(wait)} s (try ${tries + 1})`); // she waits on this one (not a clip fetched ahead): its quiet note
			await new Promise((r) => setTimeout(r, wait));
			await heldFor(a);
			if (a.abort.signal.aborted || active !== a) return null;
			got = await once();
		}
		c.trying?.delete(i);
		return got;
	})();
	c.next.set(i, p);
	return p;
}

function startClips(a: Ask, from: number): Promise<boolean> {
	a.clip = { i: from - 1, next: new Map(), urls: [] };
	return playClip(a, from);
}

async function playClip(a: Ask, i: number): Promise<boolean> {
	if (active !== a || !a.clip || !a.clips) return false;
	const count = a.clips.count;
	if (i >= count) {
		end(a, 'natural', 'she said every sentence clip');
		return true;
	}
	a.clip.i = i;
	const pending = clipFor(a, i);
	const trying = a.clip.trying?.get(i); // 🧵 A54 · she reached a line that's being tried again (fetched ahead): its note now
	if (trying) emit({ retry: trying }, 'she reached a sentence clip that is being made again');
	const got = await pending;
	if (active !== a) return false;
	await heldFor(a); // 🧵 A54 · paused between two clips: this one plays when she resumes
	if (active !== a || !a.clip || !a.clips) return false;
	if (i + 1 < count) void clipFor(a, i + 1); // the next one gets ready while this one plays
	const idx = a.clips.idx ? a.clips.idx(i) : (a.first ?? 0) + i;
	if (!got) {
		// 🧵 A54 · every try failed for the whole window: she stops at this line, and her play picks up from it
		const why = 'the clip could not be made';
		if (a.kind === 'line') {
			end(a, 'broken', `every try failed (${why})`, 'her voice could not say this line');
			return false;
		}
		keepResume(a.message_id, idx, why);
		end(a, 'broken', `every try of a sentence clip failed for ${Math.max(1, Math.round(healWindow() / 60000))} min (${why})`, "her voice couldn't reach that line after its tries: play picks up from it");
		return false;
	}
	if (got.skip) {
		// 🧵 A46 · given up (welfare spent every take): said in the trail, and on she goes
		const why = got.skip;
		a.skips.push({ mid: a.message_id, idx, text: a.clips.text(i), at: 0, why, told: true });
		a.skipped += 1;
		emit({ skipped: a.skipped, note: `her voice skipped a line it could not say (${why})` }, 'a sentence clip was given up');
		sound(a, { skip: { mid: a.message_id, idx, text: a.clips.text(i), at: 0, why, told: true }, row: null });
		if (got?.url) a.clip.urls.push(got.url);
		return playClip(a, i + 1);
	}
	if (got.silent) return playClip(a, i + 1); // the gate's floor: a wordless line is silence, nothing to say
	a.clip.urls.push(got.url);
	a.rows.clear();
	a.sounding = null;
	const row: VoiceRow = {
		mid: a.message_id,
		idx,
		text: a.clips.text(i),
		start: got.seg?.start ?? 0,
		duration: got.seg?.duration ?? Infinity,
		cue: false,
		order: ++a.order,
		...(got.loose ? { loose: true as const } : {}) // 🔊 its last chance: marked once her player reaches it
	};
	a.rows.set(rowKey(row.mid, row.idx), row);
	attach(a, got.url);
	try {
		await el!.play();
	} catch {
		if (active === a && el && el.src === a.src) {
			clipBroke(a);
		}
		return active === a;
	}
	return true;
}
function clipEnded(a: Ask) {
	if (!a.clip) return end(a, 'natural', 'the clip played to its end');
	const i = a.clip.i;
	teardownClip(a);
	void playClip(a, i + 1);
}
/** 🧵 A54 · a clip the player couldn't play is made and played again, after growing waits (A46 skipped it): from
 *  that very line, never the top · her pause holds the trying, her stop ends it · only after HEAL_WINDOW_MS of failing
 *  does she stop at it (her play picks up from it) */
function clipBroke(a: Ask) {
	if (!a.clip) return end(a, 'broken', 'the clip could not play');
	const i = a.clip.i;
	const idx = a.clips?.idx ? a.clips.idx(i) : (a.first ?? 0) + i;
	teardownClip(a);
	const url = a.clip.urls.pop(); // its audio is let go: the line is made again
	if (url)
		try {
			URL.revokeObjectURL(url);
		} catch {}
	a.clip.next.delete(i);
	a.tries += 1;
	a.failingSince ||= Date.now();
	const wait = clipWait(a.tries);
	if (Date.now() - a.failingSince + wait > healWindow()) {
		if (a.kind === 'line') return end(a, 'broken', 'every try of the line failed', 'her voice could not say this line');
		keepResume(a.message_id, idx, 'the clip would not play');
		return end(a, 'broken', `every try of a sentence clip failed (${a.tries} tries)`, "her voice couldn't reach that line after its tries: play picks up from it");
	}
	const retry: VoiceRetry = { message_id: a.message_id, idx, tries: a.tries, wait_s: wait / 1000, why: 'the clip would not play', by: 'page', at: Date.now() };
	emit({ retry }, `a sentence clip would not play: made again in ${secs(wait)} s (try ${a.tries + 1})`);
	a.healTimer = setTimeout(() => {
		a.healTimer = null;
		if (active !== a) return;
		if (a.healHeld) a.wake = () => void playClip(a, i);
		else void playClip(a, i);
	}, wait);
}
function teardownClip(a: Ask) {
	if (a.frame && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(a.frame);
	a.frame = 0;
	detach(a);
}

// ── the browser's own voice (OWUI's engine '' : no server) ─────────────────────────────────────────────────
function startBrowser(a: Ask): boolean {
	if (typeof speechSynthesis === 'undefined' || typeof SpeechSynthesisUtterance === 'undefined') {
		end(a, 'broken', 'no browser voice here', 'this browser has no voice of its own');
		return false;
	}
	const go = () => {
		if (active !== a) return;
		const u = new SpeechSynthesisUtterance(a.text ?? '');
		u.rate = a.rate;
		const v = speechSynthesis.getVoices().find((x) => x.voiceURI === a.voiceURI);
		if (v) u.voice = v;
		u.onstart = () => {
			if (active !== a) return;
			a.started = true;
			emit({ state: 'playing' }, "the browser's voice began");
		};
		u.onend = () => active === a && end(a, 'natural', "the browser's voice reached her last word");
		// 🧵 A47 · an error is never "she stopped it": interrupted by another speaker (stopped), or it failed (broken)
		u.onerror = (ev) => {
			if (active !== a) return;
			const err = (ev as SpeechSynthesisErrorEvent | undefined)?.error ?? 'error';
			if (a.started && (err === 'interrupted' || err === 'canceled'))
				return end(a, 'stopped', `the browser's voice was ${err} (not by her)`);
			end(a, 'broken', `the browser's voice failed (${err})`);
		};
		a.utterance = u;
		speechSynthesis.speak(u);
	};
	if (speechSynthesis.getVoices().length) go();
	else {
		let tries = 0;
		const wait = () => {
			if (active !== a) return;
			if (speechSynthesis.getVoices().length || ++tries > 30) return go();
			setTimeout(wait, 100);
		};
		wait();
	}
	return true;
}

// ── the lock screen, the earbuds ────────────────────────────────────────────────────────────────────────────
function mediaSession(a: Ask) {
	if (typeof navigator === 'undefined' || !('mediaSession' in navigator)) return;
	try {
		const art = a.artwork ? [{ src: new URL(a.artwork, location.href).href, sizes: '512x512' }] : [];
		navigator.mediaSession.metadata = new MediaMetadata({ title: a.title, artist: 'Petal', album: 'Petal Rig', artwork: art });
		navigator.mediaSession.setActionHandler('play', () => resumeVoice());
		navigator.mediaSession.setActionHandler('pause', () => pauseVoice());
		navigator.mediaSession.setActionHandler('stop', () => stopVoice("the lock screen's stop"));
		// 🚩 earbuds' "next track" (double press) / the lock screen's ⏭ = flag what she's saying right now
		navigator.mediaSession.setActionHandler('nexttrack', () => {
			flagPetalVoice({ via: 'earbud' }).catch(() => {});
		});
	} catch {}
}

const markLockScreen = (text: string) => {
	const a = active;
	if (!a || typeof navigator === 'undefined' || !('mediaSession' in navigator)) return;
	try {
		const m = navigator.mediaSession.metadata;
		navigator.mediaSession.metadata = new MediaMetadata({
			title: `${text} · ${a.title}`,
			artist: m?.artist ?? 'Petal',
			album: m?.album ?? 'Petal Rig',
			artwork: m?.artwork ? [...m.artwork] : []
		});
	} catch {}
	try {
		navigator.vibrate?.([40, 60, 40]);
	} catch {}
};

export type FlagResult = {
	ok: boolean;
	planted?: boolean;
	pending?: boolean;
	incident?: string;
	part?: number | null;
	error?: string;
	// 🎧 A48 · her playback riding with it: how long the clip is, and its way to the rig (resolves once the fork holds it)
	playback?: { seconds: number; sent: Promise<PlaybackSent> } | null;
};
export type PlaybackSent = { ok: boolean; held?: boolean; incident?: string | null; name?: string | null; error?: string };

/** 🛰️ A50 · the trail's flight recorder rides in her playback's timeline (its door keeps the json whole, ≤ 256 KB) */
const withTrail = (timeline: unknown) =>
	timeline && typeof timeline === 'object' ? { ...(timeline as Record<string, unknown>), trail: trailSnapshot() } : timeline;

/** 🎧 A48 · her playback (the ring, as it is right now) goes with the 🚩 she just made: the clip, then its timeline.
 *  the fork holds them in memory until the rig names the incident, then hands them to its clip door */
async function sendPlayback(
	snap: { wav: Blob; timeline: unknown },
	q: { trace?: string | null; message_id?: string | null },
	token: string
): Promise<PlaybackSent> {
	const params = new URLSearchParams();
	if (q.trace) params.set('trace', q.trace);
	if (q.message_id) params.set('message_id', q.message_id);
	const base = `${AUDIO_API_BASE_URL}/petal-stream/flag`;
	try {
		const r = await fetch(`${base}/clip?${params}`, {
			method: 'POST',
			headers: { ...petalAuth(token), 'Content-Type': 'audio/wav' },
			body: snap.wav
		});
		const j = await r.json().catch(() => ({}));
		if (!r.ok) return { ok: false, error: j?.detail ?? `her playback was refused (${r.status})` };
		const t = await fetch(`${base}/timeline?${params}`, {
			method: 'PUT',
			headers: { ...petalAuth(token), 'Content-Type': 'application/json' },
			body: JSON.stringify(withTrail(snap.timeline))
		});
		const tj = await t.json().catch(() => ({}));
		const out = t.ok ? tj : j;
		return { ok: true, held: !!out?.held, incident: out?.incident ?? null, name: out?.name ?? null, error: out?.error ?? undefined };
	} catch {
		return { ok: false, error: 'the rig is out of reach (her playback stays unsent)' };
	}
}

// 🚩 flag the stream that's playing, or the last one (for message_id when given). where you were
// listening goes with it, so the rig knows which sentence it was.
// 🚩 A-VOICE-REPORT · her 🚩 says what went wrong: kinds ['intrusion'] · ['cut_short'] · both · ['other'] (+ the take,
// when the page knows it: else the rig names the sentence playing at her 🚩) · the earbuds and the trail say none
export const flagPetalVoice = async (
	o: {
		token?: string;
		message_id?: string;
		note?: string;
		via?: string;
		kinds?: ('intrusion' | 'cut_short' | 'other')[];
		take?: number;
	} = {}
): Promise<FlagResult> => {
	let trace: string | null | undefined, at: number | null = null, token = o.token;
	const a = active && active.began === 'stream' ? active : null;
	// 🧵 A45 · a stream that carries several replies (🍒 one pick, both sides) flags for any of them
	const carries = (m: string) => a?.message_id === m || a?.hearing === m || !!a?.marks.some((x) => x.message_id === m);
	if (a && (!o.message_id || carries(o.message_id))) {
		trace = a.trace;
		at = el && a.attached ? el.currentTime : null;
		token = token ?? a.token;
	} else if (last && (!o.message_id || last.message_id === o.message_id)) {
		trace = last.trace;
		at = last.at;
		token = token ?? last.token;
	}
	token = token ?? tokenNow();
	const res = await fetch(`${AUDIO_API_BASE_URL}/petal-stream/flag`, {
		method: 'POST',
		headers: { ...petalAuth(token), 'Content-Type': 'application/json' },
		body: JSON.stringify({
			trace: trace ?? undefined,
			message_id: o.message_id,
			at_s: at,
			note: o.note,
			via: o.via ?? 'button',
			thread: voiceSteps(), // 🧵 A47 · her voice's last transitions ride along (ids and numbers only)
			...(o.kinds?.length ? { kinds: o.kinds } : {}),
			...(Number.isInteger(o.take) && (o.take as number) >= 0 ? { take: o.take } : {})
		})
	}).catch(() => null);
	if (!res) return { ok: false, error: 'the rig is out of reach' };
	const j = await res.json().catch(() => ({}));
	if (!res.ok) return { ok: false, error: j?.detail ?? `flag failed (${res.status})` };
	const mm = at != null ? `${Math.floor(at / 60)}:${String(Math.floor(at % 60)).padStart(2, '0')}` : '';
	markLockScreen(`flagged${mm ? ' at ' + mm : ''}`);
	// 🎧 A48 · her playback: the ring as it is this instant, sent after the flag landed (memory only until now)
	const snap = await ringSnapshot(o.via === 'earbud' ? 'her flag (earbuds)' : 'her flag').catch(() => null);
	const playback = snap
		? { seconds: snap.seconds, sent: sendPlayback(snap, { trace, message_id: o.message_id }, token as string) }
		: null;
	return { ...(j as FlagResult), playback };
};

// ── the stream's own words (A19 · A37 · A38 · A45), kept for every way in ───────────────────────────────────
// on unless she turns it off: localStorage.petalStream = 'off'
export const petalStreamEnabled = () => {
	try {
		return localStorage.getItem('petalStream') !== 'off';
	} catch {
		return true;
	}
};

// 🍒 A38 · a picture isn't words: she never reads one (a markdown image's alt text, an <img> tag), nor waits for it
const PICTURES = [/!\[[^\]]*\]\([^)]*\)/g, /<img\b[^>]*>/gi];
export const withoutPictures = (content: string) =>
	PICTURES.reduce((c, re) => c.replace(re, (m) => (m ? '\u0000' : m)), content).replace(/[ \t]*\u0000[ \t]*/g, ' ');

// paragraphs first (so the stream knows where the longer pauses go), then sentences, both cut
// by OWUI's own cleaner so markdown, code and details are handled exactly as before · 🎙️ A51 · first her voice tags:
// each tagged passage is cut on its own (a tag's edge is a hard sentence cut) and its parts carry its voice
export const petalStreamParts = (
	content: string,
	split: (content: string, splitOn: string) => string[]
): PetalPart[] =>
	voicedParts(content, (run) => {
		const parts: PetalPart[] = [];
		run = withoutPictures(run);
		const paras = split(run, 'paragraphs');
		for (const para of paras.length ? paras : [run]) {
			const sentences = split(para, 'punctuation')
				.filter((s) => s.trim())
				.map((s) => s.trim());
			sentences.forEach((text, i) => {
				const pieces = speakable(text); // 🌀 A-LOOP · a run that never ends a sentence, in pieces her voice can say
				pieces.forEach((piece, k) => parts.push({ text: piece, para_end: i === sentences.length - 1 && k === pieces.length - 1 }));
			});
		}
		return parts;
	});

type Play = {
	token: string;
	voice: string;
	parts: PetalPart[];
	meta?: PetalMeta;
	title?: string;
	artwork?: string;
	playbackRate?: number;
	onPlaying?: () => void;
	onEnded?: () => void;
	onError?: () => void;
	onSuperseded?: () => void;
	growing?: boolean; // 🌱 A37 · her voice as she writes
	onFeed?: (feed: string, ticket: string | null) => void; // 🌱 the growing stream's feed capability, once it's open (🍒 A55 · and its id)
	follow?: FollowSegment[]; // 🧵 A45 · the rig feeds it from these replies, the page never does
	revoice?: () => string | undefined;
	fallback?: boolean;
	first?: number;
	origin?: string; // 🧵 A47 · the way in, for her trace
};
/** a stream, through the one door (autoplay, her stream's words) → true when it was opened and handed to the player */
export const playPetalStream = (p: Play): Promise<boolean> =>
	speakVoice({
		kind: 'stream',
		origin: p.origin,
		message_id: p.meta?.message_id ?? null,
		chat_id: p.meta?.chat_id ?? null,
		token: p.token,
		voice: p.voice,
		revoice: p.revoice,
		parts: p.parts,
		first: p.first,
		meta: p.meta,
		title: p.title,
		artwork: p.artwork,
		playbackRate: p.playbackRate,
		growing: p.growing,
		follow: p.follow,
		fallback: p.fallback,
		onFeed: p.onFeed,
		onPlaying: p.onPlaying,
		onEnded: p.onEnded,
		onError: p.onError,
		onSuperseded: p.onSuperseded
	});

/** the stream stops (only a stream: a quote's line or clips asked on their own are left be) */
export const stopPetalStream = (cause: string) => {
	if (active?.began === 'stream') stopVoice(cause);
};

export const petalStreamActive = () => active?.began === 'stream';

// 🌱 A37 · more of a reply she's still writing, for a growing stream (POST .../petal-stream/feed/{feed})
// → the rig's {ok, parts, done}, or null when the stream is gone (cut short, played out, the rig asleep)
export const feedPetalStream = async (
	token: string,
	feed: string,
	parts: PetalPart[],
	done: boolean,
	source?: string
): Promise<{ ok: boolean; parts: number; done: boolean } | null> => {
	const res = await fetch(`${AUDIO_API_BASE_URL}/petal-stream/feed/${encodeURIComponent(feed)}`, {
		method: 'POST',
		headers: { ...petalAuth(token), 'Content-Type': 'application/json' },
		body: JSON.stringify({ parts, done, ...(source !== undefined ? { source } : {}) })
	}).catch(() => null);
	if (!res || !res.ok) return null;
	return res.json().catch(() => null);
};

// 🧵 A45 · her 💗 on the reply she's hearing: the rig reads nothing after it (a followed stream's later replies)
export const cutPetalStream = async (token: string, feed: string, message_id: string): Promise<boolean> => {
	const a = active;
	if (a && a.began === 'stream') {
		a.keep = message_id; // what the player already holds past it is never heard
		look(a);
	}
	const res = await fetch(`${AUDIO_API_BASE_URL}/petal-stream/feed/${encodeURIComponent(feed)}`, {
		method: 'POST',
		headers: { ...petalAuth(token), 'Content-Type': 'application/json' },
		body: JSON.stringify({ cut_after: message_id })
	}).catch(() => null);
	return !!res?.ok;
};

/** the reply she's hearing right now in the playing stream (a pick's second side once the player reaches it) */
export const hearingReply = () => (active && active.began === 'stream' ? (active.hearing ?? active.message_id) : null);

// 🔓 A37 · the phone lets an <audio> play by itself only once a tap has played it: inside her tap (her send),
// her voice's own <audio> plays a breath of silence, so a reply can be heard later without another tap. never while
// an ask is opening or playing (the silence would be no one's)
const SILENT = 'data:audio/wav;base64,UklGRsQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YaAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';
let unlocked = false;
export const petalStreamUnlocked = () => unlocked;
export const unlockPetalStream = () => {
	if (unlocked || active) return;
	const e = element();
	try {
		e.src = SILENT; // silence itself, unmuted: a muted play would unlock nothing
		const p = e.play();
		const done = () => {
			if (active || e.src !== SILENT) return; // an ask took the element meanwhile
			e.pause();
			e.removeAttribute('src');
			e.load();
			setSession('none');
		};
		if (p && typeof p.then === 'function')
			p.then(() => {
				unlocked = true;
				done();
			}).catch(() => done());
		else {
			unlocked = true;
			done();
		}
	} catch {}
};
