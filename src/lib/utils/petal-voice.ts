import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🎙️ her voice on the page (slices A19 · A19b · A20 · A21 · A22 · A31 · 🧵 A46): the way in, where she is, and what she lights on the way.
//  · the registry: every reply on screen says how to speak it (ResponseMessage registers itself)
//  · one control, Lily's choice (Settings → Interface → Voice control): the bubble (PetalVoiceBubble, left
//    of the chat bar: plays the reply most in view, pause while she speaks, fades once that reply is heard)
//    or OWUI's speaker by her name (PetalPlayButton). one reply per tap: she never reads on by herself
//  · her eyes (A31): the reply most in view, followed by one IntersectionObserver (never a scroll listener):
//    the largest share of itself in view, by tenths, a tie to the one nearest the view's middle · inside an
//    open pick, the reply she swiped to (phone) or last pointed at (desktop)
//  · 🧵 A46 · one thread (petalStream.ts) owns what's playing: every way in here asks it (speakReply, speakQuote,
//    playReply, voiceTap), and every control reads its mirror (voiceUI), so the ✕, the play button, the bubble and
//    the trail can never disagree. the voice she speaks in has one answer too (chosenVoice: the reply's model's own,
//    else her pick in Settings → Audio, else her Petal voice), and a pick made while she speaks applies from the
//    next sentence
//  · the trail (petal-trail.ts): where she is, as a small run of soft pink under the words she's saying. 🧵 A46 · it
//    follows the sentence whose audio is sounding (the thread says, on the audio's own clock) and finds it in its own
//    reply by its place there (the reply's sentences walked in order, each after the one before), so it moves forward
//    only: a phrase that repeats an earlier one, a sentence told again, a rebuffer never send it back. it pauses with
//    her, and nothing of it moves off-screen, in a hidden tab or with reduced motion (a still dot marks her sentence
//    then); on a low battery (auto quotes) only the leading mark travels. a line the voice gave up wears a dotted
//    pink underline (said, never a silent stop)
//  · quotes: when her voice reaches a display quote, its reveal plays again; a click on a quote reveals it
//    and has her say only that line (the speaker path, under B's ceiling), if she isn't already speaking
//  · A35 · her voice paused, the lead holds where she is and what it left finishes falling; only off her screen or
//    in a hidden tab does everything hold (and carry on from there). her reply drawn again under her (a pick
//    closing, the list keyed again, its words re-rendered) is found again where it is now, by its place; gone from
//    the page (the chat changed), nothing of the trail stays
//  · 🪟 A49 · one screen alive: a reply drawn in two chat screens at once (the phone's tabs drawer over the page's chat,
//    a tab showing the same chat) registers twice; the voice acts on the copy she can see. the trail is drawn only
//    there (one renderer per reply, the trail's door takes one consumer), her eyes look only inside screens that are
//    alive (each in its own chat box), and a screen coming alive or going inert moves the trail to where she can see
//    it, at the place her voice is now (never from a sentence's start, never back)
//  · 🛰️ A50 · the trail's flight recorder (petal-trail-log.ts): every move kept in memory with why it moved, odd moves
//    (a step back, a jump past a sentence) found by themselves; her voice's panel (Ctrl+Alt+V) shows them, copies or
//    sends them, and every 🚩 carries them. a road laid again under the same sentence keeps the lead where it was
//  · 🎙️ A51 · her voice by tag (utils/petal-voice-tags.ts): each passage she wraps in <voice name="…"> is read in that
//    voice; her trace shows, per reply, which voice said how much and how her tags fared; one tap reads a reply all in
//    her voice (once); an optional soft underline marks each passage in a hue of its voice (Settings → 🌸 Petal → Voice)
import { get, writable } from 'svelte/store';
import { config, settings } from '$lib/stores';
import { getMessageContentParts } from '$lib/utils';
import { AUDIO_API_BASE_URL } from '$lib/constants';
import { countIn, inertAt, onScreens, screenIdOf } from '$lib/utils/petal-screen';
import {
	onSounding,
	soundingDoor,
	onVoiceStep,
	petalStreamAudio,
	petalStreamEnabled,
	petalStreamParts,
	revoice,
	speakVoice,
	stopVoice,
	letVoiceGo, // 🌀 A-LOOP · at a word's edge
	takeResume, // 🧵 A54 · where a reply picks up when every try failed
	voiceResumes,
	toggleVoice,
	voiceRows,
	voiceSpeaking,
	voiceSteps,
	voiceThread,
	voiceUI,
	type Sounding,
	type VoiceRow,
	type VoiceSkip
} from '$lib/utils/petalStream';
import { fxMode, voiceReveal } from '$lib/utils/petal-quote-fx';
import { batteryLow } from '$lib/utils/petal-battery';
import { textsIn, Trail } from '$lib/utils/petal-trail';
import {
	onTrailMove,
	trailCounts,
	trailMove,
	trailMoves,
	trailOdd,
	trailSnapshot,
	type TrailWhat,
	type TrailWhy
} from '$lib/utils/petal-trail-log';
import { autoFlags, flagPetalVoice, type AutoFiled } from '$lib/utils/petalStream';
import { plainTaps, replyVoices, type ReplyVoices } from '$lib/utils/petalStream'; // 🎙️ A51 · her voices, per reply
import { mayHoldVoiceTags, voiceKey, voiceTagCounts } from '$lib/utils/petal-voice-tags'; // 🎙️ A51 · her voice tags

export { voiceUI };
export type { VoiceUI, VoiceKind } from '$lib/utils/petalStream';

// ── the registry ─────────────────────────────────────────────────────────────────────────────────────
export type VoiceReply = {
	id: string; // its message id
	root: () => HTMLElement | null; // the whole reply (#message-<id>): how much of it is in view
	words: () => HTMLElement | null; // where its words live (positioned: the trail travels inside it)
	done: () => boolean;
	speak: () => unknown; // her voice from its first sentence (petal stream, or its fallback)
	voice: () => string | undefined; // the voice it speaks in
	content: () => string; // its words as written (a quote said alone finds its part here)
	// 🌱 A37 · what a growing stream needs to speak it while she writes (its chat, its model's name and picture)
	meta?: () => { chat_id?: string; model?: string; title?: string; artwork?: string; playbackRate?: number };
	pick?: () => boolean; // 🍒 one of a pair: her voice waits for the pick (contract 11.6)
	pair?: () => [string, string] | null; // 🍒 A38 · shown inside an open pick: both replies, in the order they show
	mendOf?: () => string | null; // ✂️ A-MEND-b · a mended copy: the reply it mends (her voice treats the two as one)
};
// 🪟 A49 · every copy of a reply on the page registers (two chat screens can draw the same one): the voice reads the
// copy she can see (two in sight, a split view: the one in the chat her voice speaks for, else the newest), and with
// none in sight the newest copy still speaks (the trail rests: it is drawn only where she can see it)
const regs = new Map<string, VoiceReply[]>();
const inSight = (r: VoiceReply) => {
	const el = r.root();
	return !!el && el.isConnected !== false && !inertAt(el);
};
function copyOf(id: string, seenOnly: boolean): VoiceReply | undefined {
	const list = regs.get(id);
	if (!list?.length) return undefined;
	const seen = list.filter(inSight);
	if (seen.length > 1) {
		const chat = get(voiceThread).chat_id;
		return seen.find((r) => !!chat && r.meta?.()?.chat_id === chat) ?? seen[seen.length - 1];
	}
	if (seen.length === 1) return seen[0];
	return seenOnly ? undefined : list[list.length - 1];
}
/** the registry as this file reads it: one reply per id (the copy she can see first) · `seen` / `inSight`: only a copy
 *  she can see (the trail and her eyes) */
const replies = {
	get: (id: string) => copyOf(id, false),
	seen: (id: string) => copyOf(id, true),
	*values(): Generator<VoiceReply> {
		for (const id of regs.keys()) {
			const r = copyOf(id, false);
			if (r) yield r;
		}
	},
	*inSight(): Generator<VoiceReply> {
		for (const id of regs.keys()) {
			const r = copyOf(id, true);
			if (r) yield r;
		}
	}
};
// Lily's own messages only lend their words (a quote of hers said alone finds its part here)
const lent = new Map<string, () => string>();
export function lendWords(id: string, content: () => string): () => void {
	lent.set(id, content);
	return () => {
		if (lent.get(id) === content) lent.delete(id);
	};
}
// it moves whenever a reply comes, goes or finishes arriving: the bubble looks again
export const voiceReplies = writable(0);
const bump = () => {
	voiceReplies.update((n) => n + 1);
	watchSoon(); // her eyes follow the replies on screen (and their speaker buttons, once there)
};

export function registerReply(r: VoiceReply): () => void {
	wire();
	const list = regs.get(r.id) ?? [];
	list.push(r);
	regs.set(r.id, list);
	bump();
	if (shown && r.id === shown.row.mid) relocateSoon(); // A35 · the reply she's hearing, drawn again: the trail follows
	return () => {
		const now = regs.get(r.id);
		const i = now ? now.indexOf(r) : -1;
		if (now && i >= 0) now.splice(i, 1);
		if (now && !now.length) regs.delete(r.id);
		bump();
		if (shown && r.id === shown.row.mid) relocateSoon(); // gone, or about to be drawn again: decided on the next frame
	};
}

/** a reply finished arriving (ResponseMessage tells, also for replies that were done from the start): it
 *  can be played now, and its speaker button is there */
const doneOnce = new Set<string>();
export const replyDone = (id: string) => {
	if (doneOnce.has(id)) return;
	doneOnce.add(id);
	bump();
};

/** 🌱 A37 · a reply on the page, as it registered itself (autoplay speaks it from here) */
export const replyOf = (id: string): VoiceReply | undefined => replies.get(id);

/** ⏹ A37 · her voice stops, whatever was speaking (🧵 A46 · one thread: the stream, a quote's line, sentence clips, the
 *  browser's own voice all live there) */
export function stopAllVoice(cause: string) {
	stopVoice(cause);
	try {
		if (typeof speechSynthesis !== 'undefined' && speechSynthesis.speaking) speechSynthesis.cancel();
	} catch {}
}
/** 🌀 A-LOOP · her voice lets go at a word's edge (her new message): her stream at the next gap between two words, a
 *  short fade, any other voice at once */
export function letAllVoiceGo(cause: string) {
	letVoiceGo(cause);
	try {
		if (typeof speechSynthesis !== 'undefined' && speechSynthesis.speaking) speechSynthesis.cancel();
	} catch {}
}

// ── her eyes (A31): the reply most in view ──────────────────────────────────────────────────────────
// one IntersectionObserver on the chat's own scroll box watches every reply on screen and its speaker button,
// at steps of a tenth. a reply's share is how much of itself is in view (one taller than the view counts whole
// when it fills it); shares compare by those tenths, and a tie goes to the reply nearest the view's middle. it
// decides again only when a share crosses a step, a reply comes, goes or finishes, or her eyes move inside an
// open pick: nothing runs while she's idle, and nothing is decided while the page is hidden (once back, it
// looks once). still-arriving replies wait (nothing to play yet); with none in view, the newest one
export const voiceTarget = writable<string | null>(null); // the reply a tap plays now
export const speakersInView = writable<Set<string>>(new Set()); // replies whose own speaker is half in view
/** inside an open pick (PetalPick tells): the reply she swiped to (phone) or last pointed at (desktop) */
export const pickFocus = writable<{ ids: string[]; id: string } | null>(null);
// A33 · a tap never trusts a focus that may be a step behind (her swipe still settling, an observer not yet
// heard from): each open pick lends its own live reading, asked at the moment of the tap
type PickNow = () => { ids: string[]; id: string } | null;
const pickReaders = new Set<PickNow>();
/** an open pick lends its live focus (PetalPick) · the returned function takes it back */
export function lendPickFocus(read: PickNow): () => void {
	pickReaders.add(read);
	return () => pickReaders.delete(read);
}
/** her console, ids and numbers only (`petalVoice.eyes`): the reply a tap plays, decisions, batches, watched */
export const eyesStats = { looks: 0, batches: 0, watched: 0 };

const STEPS = Array.from({ length: 11 }, (_, i) => i / 10);
type Watch = { id: string; kind: 'reply' | 'speaker'; io: IntersectionObserver };
const watching = new Map<Element, Watch>();
const shares = new Map<string, number>(); // reply id → how much of it is in view (0 … 1)
// 🪟 A49 · one observer per chat box: a reply is seen against its own screen's box (a tab's chat has its own), and only
// replies in a screen she can see are watched at all
const ios = new Map<Element | null, IntersectionObserver>();
let pending = false; // a change came while the page was hidden: look once she's back
let queued = false;

const pageHidden = () => typeof document !== 'undefined' && document.visibilityState === 'hidden';
/** the chat box a reply lives in (the page's chat or a tab's), null: the window · (a page without closest(): the
 *  page's own chat box, as before tabs) */
const boxOf = (el: Element | null | undefined): Element | null =>
	typeof el?.closest === 'function'
		? el.closest('#messages-container, [id^="note-messages-"]')
		: (document.getElementById?.('messages-container') ?? null);

function observerFor(el: Element): IntersectionObserver | null {
	if (typeof IntersectionObserver === 'undefined' || typeof document === 'undefined') return null;
	const box = boxOf(el);
	let o = ios.get(box);
	if (!o) {
		o = new IntersectionObserver(seen, { root: box, threshold: STEPS });
		ios.set(box, o);
	}
	return o;
}

/** a reply's own speaker button (inside its own copy: two screens can draw the same reply) */
const speakerOf = (r: VoiceReply) => {
	const root = r.root();
	return typeof root?.querySelector === 'function'
		? root.querySelector<HTMLElement>(`[id="speak-button-${r.id}"]`)
		: (document.getElementById?.(`speak-button-${r.id}`) ?? null);
};

/** watch what's on screen now: each reply she can see, and its speaker button once it's there (stale ones let go) */
function watchAll() {
	if (typeof IntersectionObserver === 'undefined' || typeof document === 'undefined') return;
	const want = new Map<Element, Omit<Watch, 'io'>>();
	for (const r of replies.inSight()) {
		const el = r.root();
		if (el) want.set(el, { id: r.id, kind: 'reply' });
		const sp = speakerOf(r);
		if (sp) want.set(sp, { id: r.id, kind: 'speaker' });
	}
	let gone = false;
	for (const [el, w] of watching)
		if (!want.has(el)) {
			w.io.unobserve(el);
			watching.delete(el);
			if (w.kind === 'reply') shares.delete(w.id);
			else gone = true;
		}
	if (gone) {
		const kept = new Set([...watching.values()].filter((w) => w.kind === 'speaker').map((w) => w.id));
		speakersInView.update((v) => new Set([...v].filter((id) => kept.has(id))));
	}
	for (const [el, w] of want)
		if (!watching.has(el)) {
			const o = observerFor(el);
			if (!o) continue;
			o.observe(el); // its first sight arrives on its own
			watching.set(el, { ...w, io: o });
		}
	for (const [box, o] of ios) // a chat box that left the page takes its observer with it
		if (box && box.isConnected === false) {
			o.disconnect();
			ios.delete(box);
		}
	eyesStats.watched = watching.size;
	look();
}
// a microtask: the reply's buttons row is in the page by then
export function watchSoon() {
	if (queued || typeof window === 'undefined') return;
	queued = true;
	queueMicrotask(() => {
		queued = false;
		watchAll();
	});
}

function seen(entries: IntersectionObserverEntry[]) {
	eyesStats.batches += 1;
	let speakers: Set<string> | null = null;
	for (const e of entries) {
		const w = watching.get(e.target);
		if (!w) continue;
		if (w.kind === 'speaker') {
			const on = e.isIntersecting && e.intersectionRatio >= 0.5;
			speakers ??= new Set(get(speakersInView));
			if (on) speakers.add(w.id);
			else speakers.delete(w.id);
			continue;
		}
		// its height in view, of what could be (a reply taller than the view fills it whole), times its width in
		// view (a pick's card swiped aside on the phone only peeks in)
		const [view, part, box] = [e.rootBounds, e.intersectionRect, e.boundingClientRect];
		const tall = Math.min(box.height, view?.height ?? innerHeight);
		const share =
			e.isIntersecting && tall > 0 && box.width > 0
				? Math.min(1, part.height / tall) * Math.min(1, part.width / box.width)
				: 0;
		shares.set(w.id, share);
		if (share > 0 && markOn && !markRanges.has(w.id)) voiceMarkSoon(w.id); // 🎙️ A51 · drawn once she can see it
	}
	if (speakers) speakersInView.set(speakers);
	look();
}

/** an open pick's sibling her eyes are not on (A33): never the one a tap plays */
function aside(id: string): boolean {
	const f = get(pickFocus);
	return !!f && f.id !== id && f.ids.includes(id);
}

/** 🔈 A40 · a reply still being written, outside an open pick, that already shows words: the play button joins it */
const writingWithWords = (r: VoiceReply) => !r.done() && !r.pair?.() && !!r.content().trim();

/** the newest reply that can be played (with none in view), in a screen she can see */
function newest(): string | null {
	let last: { id: string; at: number } | null = null;
	for (const r of replies.inSight()) {
		const el = r.root();
		if (!el || !r.done() || aside(r.id)) continue;
		const at = el.getBoundingClientRect().top;
		if (!last || at > last.at) last = { id: r.id, at };
	}
	return last?.id ?? null;
}

/** of replies tied by their share, the one whose visible part sits nearest the view's middle (measured
 *  now, only when there is a tie to break) */
function nearestMiddle(ids: string[]): string | null {
	let [best, bestOff] = [ids[0] ?? null, Infinity];
	for (const id of ids) {
		const el = replies.seen(id)?.root();
		const r = el?.getBoundingClientRect();
		if (!r) continue;
		const view = boxOf(el)?.getBoundingClientRect() ?? { top: 0, bottom: innerHeight, height: innerHeight };
		const middle = view.top + view.height / 2;
		const [top, bottom] = [Math.max(r.top, view.top), Math.min(r.bottom, view.bottom)];
		const off = Math.abs((top + bottom) / 2 - middle);
		if (off < bestOff) [best, bestOff] = [id, off];
	}
	return best;
}

/** decide: the largest share by tenths, a tie to the nearest the middle · in an open pick, her focus */
function look() {
	if (pageHidden()) {
		pending = true;
		return;
	}
	pending = false;
	eyesStats.looks += 1;
	// A33 · an open pick counts once, through the reply her eyes are on, with the larger share of its two
	// (a swipe moves her eyes between them, never away from the pick); its other reply never competes
	const f = get(pickFocus);
	let pickShare = 0;
	if (f) for (const id of f.ids) pickShare = Math.max(pickShare, shares.get(id) ?? 0);
	let step = -1;
	let tied: string[] = [];
	let waiting = false; // the pick wins her eyes, but the reply she's on is still arriving
	for (const r of replies.inSight()) {
		const mine = !!f && f.ids.includes(r.id);
		if (mine && r.id !== f!.id) continue;
		const share = mine ? pickShare : (shares.get(r.id) ?? 0);
		if (share <= 0 || (!r.done() && !mine && !writingWithWords(r))) continue;
		const s = Math.floor(share * 10 + 1e-6); // by tenths, as the observer sees them
		if (s > step) [step, tied] = [s, [r.id]];
		else if (s === step) tied.push(r.id);
	}
	let best = tied.length > 1 ? nearestMiddle(tied) : (tied[0] ?? null);
	if (best && f && best === f.id && !replies.get(best)?.done()) [best, waiting] = [null, true];
	if (!waiting) best ??= newest(); // nothing to play yet where she looks: the bubble waits with her
	if (best !== get(voiceTarget)) voiceTarget.set(best);
}

/** A33 · the reply a tap plays, decided at the moment of the tap: an open pick's focus read live (the card
 *  centred in its scroller now, the card under her pointer now), then her eyes once more */
export function tapTarget(): string | null {
	for (const read of pickReaders) {
		let now: { ids: string[]; id: string } | null = null;
		try {
			now = read();
		} catch {
			now = null;
		}
		if (!now) continue;
		const f = get(pickFocus);
		if (!f || f.id !== now.id || f.ids[0] !== now.ids[0]) pickFocus.set(now); // looks again by itself
		break;
	}
	pending = false;
	look();
	return mostInView();
}

// replies heard to their end, this visit (the bubble fades on one, comes back on an unheard one)
export const heardReplies = writable<Set<string>>(new Set());


// ── what the page shows of her voice: the one thread's mirror (voiceUI, from petalStream.ts) ──────────────────
/** she's speaking now (on her way or sounding, or the browser's own voice elsewhere) · paused counts as quiet */
export function speakingNow(): boolean {
	if (voiceSpeaking()) return true;
	try {
		return typeof speechSynthesis !== 'undefined' && speechSynthesis.speaking;
	} catch {
		return false;
	}
}

// ── 🧵 A46 · the picker: one answer for the voice she speaks in ────────────────────────────────────────────────
type TTS = { voice?: string; defaultVoice?: string; engine?: string; playbackRate?: number };
const ttsOf = (s: unknown): TTS => ((s as { audio?: { tts?: TTS } } | null)?.audio?.tts ?? {}) as TTS;
/** the voice she picked in Settings → Audio: her own choice, never the copy of the default saved beside it (OWUI
 *  saves the default it saw as defaultVoice) · '' when she picked none */
export function pickedVoice(): string {
	const s = ttsOf(get(settings));
	const pick = typeof s.voice === 'string' ? s.voice.trim() : '';
	if (!pick) return '';
	return pick !== (typeof s.defaultVoice === 'string' ? s.defaultVoice.trim() : '') ? pick : '';
}
/** the voice she speaks in, the same answer for every way in (the speaker, autoplay, a pick, her stream, a quote): the
 *  reply's model's own voice (Workspace → Models) · else her pick (Settings → Audio) · else her Petal voice (the
 *  admin's voice; empty: the rig's own default, her Petal voice) */
export function chosenVoice(modelVoice?: string | null): string {
	if (typeof modelVoice === 'string' && modelVoice.trim()) return modelVoice.trim();
	const pick = pickedVoice();
	if (pick) return pick;
	const c = ttsOf(get(config));
	return typeof c.voice === 'string' ? c.voice.trim() : '';
}

// ── the way in: one reply per tap ─────────────────────────────────────────────────────────────────────
/** her voice from this reply's first sentence (whatever else was playing stops) */
// 🔈 A40 · a reply still being written plays live: autoplay's growing stream joins it and follows the typing
let livePlayer: ((id: string) => boolean) | null = null;
export const setLivePlayer = (f: ((id: string) => boolean) | null) => void (livePlayer = f);

// 🧵 A47 · the way in a reply's speak() was asked by (the speaker button names nothing: it's the default)
let asking: string | null = null;
export function playReply(id: string, origin = 'a reply asked to speak') {
	const r = replies.get(id);
	if (!r) return;
	if (!r.done() && livePlayer?.(id)) return;
	asking = origin;
	try {
		r.speak();
	} finally {
		asking = null;
	}
}

/** 🧵 A46 · a whole reply, spoken through the one thread (the speaker button, the bubble, a replay, after she
 *  finishes): her petal stream (its sentence clips if the stream can't open) · the in-browser engine's clips · the
 *  browser's own voice for OWUI's engine '' */
export type ReplyVoice = {
	id: string;
	chat_id?: string | null;
	content: string;
	modelVoice?: string | null;
	model?: string;
	title?: string;
	artwork?: string;
	playbackRate?: number;
	kokoro?: (text: string, voice: string) => Promise<string | null | undefined>; // the in-browser engine (its worker)
	onNatural?: () => void; // the browser's own voice reached her last word (OWUI's conversation mode listens again)
	plain?: boolean; // 🎙️ A51 · her one tap: this reading in her home voice, every voice tag ignored (once)
};
export function speakReply(r: ReplyVoice): Promise<boolean> {
	const c = ttsOf(get(config));
	const s = ttsOf(get(settings));
	const voice = chosenVoice(r.modelVoice);
	const base = {
		message_id: r.id,
		chat_id: r.chat_id ?? null,
		origin: asking ?? 'the speaker button', // 🧵 A47 · named in her trace
		title: r.title,
		artwork: r.artwork,
		playbackRate: r.playbackRate ?? s.playbackRate ?? 1,
		voice,
		revoice: () => chosenVoice(r.modelVoice)
	};
	if (!c.engine && s.engine !== 'browser-kokoro')
		return speakVoice({
			...base,
			kind: 'browser',
			text: r.content,
			voiceURI: voice,
			onEnded: () => {
				if (get(voiceThread).why === 'natural') r.onNatural?.();
			}
		});
	const all = petalStreamParts(r.content, getMessageContentParts);
	if (!all.length) return Promise.resolve(false);
	// 🧵 A54 · every try of a line failed last time: her play picks up from that same line (once), never the top
	const resume = takeResume(r.id);
	const first = resume && resume.idx > 0 && resume.idx < all.length ? resume.idx : 0;
	const parts = first ? all.slice(first) : all;
	if (first) base.origin = `${base.origin} · from the line every try failed at (${first + 1} of ${all.length})`;
	const text = (i: number) => parts[i]?.text ?? '';
	const at = (i: number) => first + i; // its place in the reply
	if (s.engine === 'browser-kokoro' && r.kokoro) {
		const make = r.kokoro;
		return speakVoice({
			...base,
			kind: 'clips',
			first,
			clips: {
				count: parts.length,
				idx: at,
				text,
				make: async (i) => {
					const url = await make(text(i), voice);
					return url ? { url, seg: null } : null;
				}
			}
		});
	}
	if (r.plain) plainTaps.update((n) => n + 1); // 🎙️ A51 · counted in her trace (numbers only)
	if (petalStreamEnabled())
		return speakVoice({
			...base,
			kind: 'stream',
			parts,
			...(first ? { first } : {}),
			fallback: true,
			...(r.plain ? { plain: true, origin: 'all in her voice' } : {}),
			meta: { chat_id: r.chat_id ?? undefined, message_id: r.id, model: r.model, source: r.content }
		});
	return speakVoice({ ...base, kind: 'clips', first, clips: { count: parts.length, idx: at, text } });
}

/** the reply the bubble plays: the one most in view (her eyes, above), or the newest with none in view */
export function mostInView(): string | null {
	return get(voiceTarget) ?? newest();
}

/** a few of a reply's first words: the bubble's tooltip names the reply a tap plays */
export function firstWords(id: string | null, n = 5): string {
	const text = (id ? (replies.get(id)?.content() ?? '') : '')
		.replace(/```[\s\S]*?```/g, ' ')
		.replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
		.replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
		.replace(/<[^>]+>/g, ' ')
		.replace(/[#>*_`~|[\]]/g, ' ')
		.replace(/\s+/g, ' ')
		.trim();
	const words = text ? text.split(' ') : [];
	return words.slice(0, n).join(' ') + (words.length > n ? '…' : '');
}

/** pause her while she speaks, resume her while she's paused (one thread: whatever kind she speaks in) */
export function togglePause() {
	toggleVoice();
}

/** what one tap does, for the bubble and the hotkey: pause her while she speaks; while she's paused,
 *  resume her, unless an unheard reply is the one in view now (then that one plays); in the quiet, play
 *  the reply most in view */
export function voiceTap(target: string | null = mostInView()) {
	const ui = get(voiceUI);
	if (ui.state === 'playing' || ui.state === 'loading') return togglePause();
	if (ui.state === 'paused') {
		// A33 · inside an open pick, the reply her eyes moved to plays, heard or not (she's comparing them)
		const f = get(pickFocus);
		const turned = !!target && !!f && f.ids.includes(target) && f.ids.includes(ui.message_id ?? '');
		const unheard = target && target !== ui.message_id && (turned || !get(heardReplies).has(target));
		return unheard ? playReply(target, 'her tap (the bubble, the hotkey): the reply in view') : togglePause();
	}
	if (target) playReply(target, 'her tap (the bubble, the hotkey)');
}

// ── following her: the sentence sounding now (the thread says, on the audio's own clock) ─────────────────────
type Shown = {
	seq: number;
	row: VoiceRow;
	range: Range | null;
	host: HTMLElement | null;
	block: Element | null;
	running: boolean;
	pos: number; // where its words end in the reply's letters (forward only: her console reads it)
	ms: number; // 🧵 A47 · the length its road was laid for (an estimate until the take is over)
	take: number; // 🧵 A47 · the row's take this road belongs to (a take made again begins the road again)
	rewind: number; // 🧵 A47 · the player's rewinds this road knows of (back to a sentence's start: the road begins again)
};
let shown: Shown | null = null;
let followSeq = 0;
let hostRO: ResizeObserver | null = null;
let roHost: HTMLElement | null = null; // the words the ResizeObserver watches now (it follows her reply when it's drawn again)
let relocating = 0;

const LETTER = /[\p{L}\p{N}]/u;
// what never carries her words: code blocks, buttons, icons, layers that only echo the words
const SKIP =
	'pre, button, svg, script, style, textarea, input, [aria-hidden="true"], [inert], .katex-mathml';

/** the letters only, lowercased (spaces, punctuation, quote marks and emoji fall away on both sides) */
export function letters(text: string): string {
	let out = '';
	for (const ch of text) for (const c of ch.normalize('NFKC').toLowerCase()) if (LETTER.test(c)) out += c;
	return out;
}

type Index = { norm: string; at: { node: Text; start: number; end: number }[]; host: HTMLElement };

/** the text pieces of her reply that carry her words (never a code block, a button, an echo layer…) */
const wordWalker = (host: HTMLElement, root: Node = host) =>
	document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
		acceptNode(n) {
			const skip = n.parentElement?.closest(SKIP);
			return skip && host.contains(skip) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
		}
	});

/** each letter of a piece of text (as the index reads them), from `from` to `to` */
function eachLetter(s: string, from: number, to: number, fn: (c: string, start: number, end: number) => void) {
	for (let i = from; i < to; ) {
		const ch = String.fromCodePoint(s.codePointAt(i) ?? 32);
		for (const c of ch.normalize('NFKC').toLowerCase()) if (LETTER.test(c)) fn(c, i, i + ch.length);
		i += ch.length;
	}
}

/** the reply's words as letters, each one tied back to its place in the page */
function indexWords(host: HTMLElement): Index {
	const at: Index['at'] = [];
	let norm = '';
	const walker = wordWalker(host);
	for (let n = walker.nextNode() as Text | null; n; n = walker.nextNode() as Text | null)
		eachLetter(n.data, 0, n.data.length, (c, start, end) => {
			norm += c;
			at.push({ node: n as Text, start, end });
		});
	return { norm, at, host };
}

/** 🛰️ A59b · what each range was found on: her reply, and the letters it held then. a range is live: when the page
 *  draws the words under it again (her reply finishing, each word's fade-in span giving way to plain text, a **bold**
 *  closing as she writes), the browser moves its ends to where the old pieces were, and it quietly holds other words
 *  (the line before, half her sentence) while it still looks whole */
const meant = new WeakMap<Range, { host: HTMLElement; letters: string }>();

/** the letters a range holds now, read as the index reads her words · ends moved out of her reply: none */
function lettersIn(r: Range, host: HTMLElement): string {
	let out = '';
	const root = r.commonAncestorContainer;
	if (!host.contains(root)) return out;
	// 🐌 A-PERF · only the pieces inside the range, found from its own start (textsIn): a loop's one paragraph was
	// walked whole for every look, many times a second while her voice read along
	const texts = textsIn(r, (t) => {
		const skip = t.parentElement?.closest(SKIP);
		return !(skip && host.contains(skip));
	});
	for (const t of texts) {
		const from = t === r.startContainer ? r.startOffset : 0;
		const to = t === r.endContainer ? r.endOffset : t.data.length;
		eachLetter(t.data, from, to, (c) => (out += c));
	}
	return out;
}

/** a sentence's letters, found at or after `from` (never before): near (within a little of `from`) for the
 *  sentences walked on the way, anywhere ahead for the one she's saying · its first words when it reads a
 *  little differently on the page (a table read aloud, a word the cleaner changed) */
function findIn(ix: Index, needle: string, from: number, near: boolean): { pos: number; len: number } | null {
	if (!needle) return null;
	const slack = near ? Math.max(160, needle.length * 2) : Infinity;
	let pos = ix.norm.indexOf(needle, from);
	let len = needle.length;
	if (pos < 0 && needle.length > 30) {
		pos = ix.norm.indexOf(needle.slice(0, 24), from);
		len = Math.min(needle.length, ix.norm.length - pos);
	}
	if (pos < 0 || !len || pos - from > slack) return null;
	return { pos, len };
}
function rangeOf(ix: Index, pos: number, len: number): Range {
	const a = ix.at[pos];
	const b = ix.at[pos + len - 1];
	const range = document.createRange();
	range.setStart(a.node, a.start);
	range.setEnd(b.node, b.end);
	meant.set(range, { host: ix.host, letters: lettersIn(range, ix.host) }); // 🛰️ A59b · read as it will be checked
	return range;
}

/** find the sentence in the reply after `from` (forward only: a repeated phrase earlier in the reply is never it) */
export function locate(host: HTMLElement, text: string, from = 0): { range: Range; end: number } | null {
	const ix = indexWords(host);
	const f = findIn(ix, letters(text), from, false);
	return f ? { range: rangeOf(ix, f.pos, f.len), end: f.pos + f.len } : null;
}

/** 🧵 A46 · a sentence in its own reply, by its place there (idx): the reply's sentences (the page's own cut, the
 *  rig's too) are walked in order from its start, each found after the one before, so the sentence she's saying is
 *  found where it truly is · a sentence that can't be found leaves the walk where it was (the next ones still are) */
export function place(host: HTMLElement, content: string, idx: number, text: string): { range: Range; end: number } | null {
	const ix = indexWords(host);
	const parts = petalStreamParts(content, getMessageContentParts);
	let from = 0;
	for (let j = 0; j < Math.min(idx, parts.length); j++) {
		const f = findIn(ix, letters(parts[j].text), from, true);
		if (f) from = f.pos + f.len;
	}
	const needle = letters(text);
	const f = findIn(ix, needle, from, true) ?? findIn(ix, needle, from, false);
	return f ? { range: rangeOf(ix, f.pos, f.len), end: f.pos + f.len } : null;
}

const BLOCKS = 'p, li, h1, h2, h3, h4, h5, h6, blockquote, td, th, dd, dt, figcaption';
function blockOf(range: Range): Element | null {
	const n = range.startContainer;
	const el = n.nodeType === Node.ELEMENT_NODE ? (n as Element) : n.parentElement;
	return el?.closest(BLOCKS) ?? el;
}

// ── the trail (petal-trail.ts): a leading sparkle under the words, sparkles and a rare petal behind ─────
const trail = new Trail({
	back: () => (pend.add('visibility'), resync()), // her block came back on screen: meet her again
	lost: () => relocateSoon(), // her block left the page: find her words where they are now
	simple: () => fxMode() === 'auto' && batteryLow() // auto quotes on a low battery: the lead alone (her setting)
});

// ── 🛰️ A50 · the trail's flight recorder (petal-trail-log.ts): every move, where her voice was, and why it moved ──
const pend = new Set<TrailWhy>(); // what happened since the last move (a seek, a heal, a skip, her reply drawn again…)
const RANK: TrailWhy[] = ['skip', 'seek', 'heal', 'redrawn', 'remount', 'visibility'];
let counted = { seq: -1, seeks: 0, heals: 0 };
// where the lead was on its road before that road was laid again (a re-lay starts it at 0, hidden until pinned)
let prior: { seq: number; mid: string | null; row: number; take: number; p: number; t: number } | null = null;
const clockMs = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());
/** the thread's counters, read on each sounding: a seek, a heal, a line given up since the last look */
function heard(s: Sounding) {
	if (s.seq !== counted.seq) counted = { seq: s.seq, seeks: s.seeks ?? 0, heals: s.heals ?? 0 };
	if ((s.seeks ?? 0) !== counted.seeks) pend.add('seek');
	if ((s.heals ?? 0) !== counted.heals) pend.add('heal');
	if (s.skip) pend.add('skip');
	counted.seeks = s.seeks ?? 0;
	counted.heals = s.heals ?? 0;
}
/** why this move: what happened since the last one (the most telling), else what moves a trail by itself */
function whyNow(fallback: TrailWhy): TrailWhy {
	const w = RANK.find((x) => pend.has(x)) ?? fallback;
	pend.clear();
	return w;
}
/** before a road is laid again: where the lead was on it (only when it showed) */
function keepPrior() {
	const w = trail.where?.();
	if (shown && w?.on && w.p !== null)
		prior = { seq: shown.seq, mid: shown.row.mid, row: shown.row.idx, take: shown.take, p: w.p, t: clockMs() };
}
/** one move of the trail, for the recorder (numbers and ids only) */
function rec(s: Sounding | null, what: TrailWhat, why: TrailWhy, from: number | null = null) {
	try {
		const a = petalStreamAudio();
		const row = shown?.row ?? null;
		const w = trail.where?.() ?? { at: null, p: null, on: false, ms: 0 };
		const drawn = what === 'place' || what === 'catch' || what === 'slip' || what === 'time'; // 🛰️ A55 · time too
		const seq = s?.seq ?? shown?.seq ?? 0;
		const same = !!row && !!prior && prior.seq === seq && prior.mid === row.mid && prior.row === row.idx && prior.take === (row.take ?? 1);
		trailMove({
			seq,
			kind: s?.kind ?? (lineQuote ? 'line' : 'stream'),
			mid: row?.mid ?? s?.message_id ?? null,
			cur: a && Number.isFinite(a.currentTime) ? a.currentTime : null,
			part: get(voiceThread).part ?? null,
			start: row?.start ?? null,
			duration: row && Number.isFinite(row.duration) ? row.duration : null,
			estimated: !!row?.estimated,
			order: row?.order ?? null,
			row: what === 'rest' || what === 'clear' || !row ? null : row.idx,
			lead: drawn ? w.at : null,
			road: w.ms || null,
			p: drawn ? w.p : null,
			from: drawn ? (from ?? (same ? prior!.p : null)) : null,
			take: row?.take ?? 1,
			screen: shown?.host ? screenIdOf(shown.host) : null,
			why,
			what,
			voice: row?.voice ?? null // 🎙️ A51
		});
		if (drawn) {
			prior = null;
			if (row && w.p !== null) highWater = { seq, row: row.idx, take: row.take ?? 1, p: w.p }; // our own move: seen from here
		}
	} catch {}
}
const leadP = () => trail.where?.().p ?? null;
/** 🛰️ A50 · where the lead was on this very sentence just before its road was laid again (the page moved under it,
 *  her reply drawn again: within a second) · null: a new road, or the lead left a while ago (her chat out of sight:
 *  back, it meets her voice where it is, as A49 has it) */
const keptFor = (seq: number, row: VoiceRow) =>
	prior && prior.seq === seq && prior.mid === row.mid && prior.row === row.idx && prior.take === (row.take ?? 1) &&
	clockMs() - prior.t < 1000
		? prior.p
		: null;
// the furthest the lead was seen on its road, at each look: found behind it with no move of ours, it slipped (the
// page's engine moved it): that's recorded, and the recorder holds it against where it was
let highWater: { seq: number; row: number; take: number; p: number } | null = null;
function slipped(s: Sounding) {
	const sh = shown;
	const w = trail.where?.();
	if (!sh?.range || !w?.on || w.p === null) return;
	const key = { seq: sh.seq, row: sh.row.idx, take: sh.take };
	if (highWater && highWater.seq === key.seq && highWater.row === key.row && highWater.take === key.take) {
		const slack = w.ms > 0 ? Math.max(0.004, 15 / w.ms) : 1;
		if (w.p < highWater.p - slack && !pend.has('seek')) return rec(s, 'slip', whyNow('clock'), highWater.p);
		if (w.p > highWater.p) highWater.p = w.p;
	} else highWater = { ...key, p: w.p };
}

function unobserveHost() {
	hostRO?.disconnect();
	hostRO = null;
	roHost = null;
}

function clearFollower() {
	if (shown) rec(null, 'clear', whyNow('sounding')); // 🛰️ A50
	prior = null;
	if (relocating && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(relocating);
	relocating = 0;
	trail.clear();
	unobserveHost();
	shown = null;
	lineFollowed = false;
}

/** a range still standing on the page (its words weren't drawn again under it) · 🛰️ A59b · and still holding the
 *  very letters it was found on: drawn again under it, its ends moved and it holds other words (it's found again) */
const alive = (r: Range | null) => {
	if (!r || !r.startContainer.isConnected || !r.endContainer.isConnected || r.collapsed) return false;
	const m = meant.get(r);
	return !m || lettersIn(r, m.host) === m.letters;
};

/** A35 · her reply was drawn again (a pick closing, the list keyed again) or its words re-rendered under her, or it
 *  left the page: looked at on the next frame, once the page has settled */
function relocateSoon() {
	if (relocating || typeof requestAnimationFrame === 'undefined') return;
	relocating = requestAnimationFrame(relocate);
}

/** the sentence she's on, found again in the page as it is now, by its place · her reply not on the page (the chat
 *  changed): nothing of the trail stays, and it's found again if her reply comes back */
function relocate() {
	relocating = 0;
	if (lineQuote) return lineLost();
	const s = shown;
	if (!s) return;
	const host = replies.seen(s.row.mid ?? '')?.words() ?? null; // 🪟 A49 · only a copy she can see
	if (host?.isConnected && host === s.host && (!s.range || alive(s.range))) return; // nothing moved
	if (!host?.isConnected) {
		trail.clear();
		unobserveHost();
		shown = { ...s, range: null, host: null, block: null, running: false, pos: -1 };
		return;
	}
	keepPrior(); // 🛰️ A50 · where the lead was, before it's found again
	// 🛰️ A59b · the same reply, its words drawn again under her sentence (the range holds other words now): redrawn
	pend.add(host === s.host && s.range?.startContainer.isConnected ? 'redrawn' : 'remount');
	shown = null;
	resync();
}

/** watch the words her voice is in for a change of size (one observer, following her reply when it's drawn again) */
function observeHost(host: HTMLElement) {
	if (typeof ResizeObserver === 'undefined' || roHost === host) return;
	hostRO ??= new ResizeObserver(() => {
		// the page moved under her (a resize, an image arriving): the road is laid again · drawn again: found again
		const s = shown;
		if (!s?.range || !s.host) return;
		if (!s.host.isConnected || !alive(s.range)) return relocateSoon();
		if (trail.fits(s.range, s.host)) return; // 🐌 A-PERF · her reply grew below her sentence: its road lies as it was
		keepPrior(); // 🛰️ A50 · where the lead was on the road laid again
		pend.add('remount');
		trail.lay(s.range, s.host, s.row.duration * 1000, keptFor(s.seq, s.row)); // 🛰️ A50 · it stays where it was
		rec(null, 'lay', whyNow('remount'));
		s.running = false;
		resync();
	});
	if (roHost) hostRO.unobserve(roHost);
	hostRO.observe(host);
	roHost = host;
}

/** her next sentence: its road under its words, in its own reply, and the quotes it reaches */
function show(seq: number, row: VoiceRow, rewind = 0) {
	const r = replies.seen(row.mid ?? ''); // 🪟 A49 · drawn only in a copy she can see (none: the lead rests)
	const live = r?.words() ?? null;
	const host = live?.isConnected ? live : null;
	const found = host && r && !row.cue ? place(host, r.content(), row.idx, row.text) : null;
	const ms = (Number.isFinite(row.duration) ? row.duration : 2) * 1000;
	shown = {
		seq, row, range: found?.range ?? null, host, block: found ? blockOf(found.range) : null, running: false,
		pos: found?.end ?? -1, ms, take: row.take ?? 1, rewind
	};
	if (!found || !host) return trail.rest(); // her cue, or words the page doesn't show: the lead rests
	trail.lay(found.range, host, ms, keptFor(seq, row)); // 🛰️ A50 · the same sentence found again: where it was
	trail.watch(shown.block);
	for (const q of host.querySelectorAll<HTMLElement>('.petal-quote'))
		if (found.range.intersectsNode(q)) voiceReveal(q); // her voice reached it: the reveal plays again
	observeHost(host);
}

/** 🪟 A49 · where her voice is on the trail's own clock: the page's animations take their time from the frame they're
 *  in (it holds still through a long frame), her clock from the moment it was read. the lead is set where her voice
 *  was at the frame's time, so the next frame finds them together (a long task on a phone never turns into a hop
 *  forward that overshoots her, then a slow crawl back to her) · paused or waiting: where she is, as it is */
export function onTrailClock(s: Sounding): number {
	if (s.paused || s.waiting || !s.now || typeof document === 'undefined') return s.at;
	const raw = document.timeline?.currentTime; // null: the page's animation clock isn't running
	const tl = raw === null || raw === undefined ? NaN : Number(raw);
	if (!Number.isFinite(tl)) return s.at;
	const d = ((tl - s.now) / 1000) * (s.rate || 1);
	return Math.max(0, s.at + Math.max(-0.5, Math.min(0.5, d)));
}

/** 🧵 A46 · the thread looked at her clock: the trail follows what it says is sounding, never a clock of its own */
function follow(s: Sounding) {
	heard(s); // 🛰️ A50 · a seek, a heal, a line given up since the last look
	if (s.seq !== followSeq) {
		clearFollower();
		clearSkips();
		followSeq = s.seq;
	}
	if (s.ended) return clearFollower();
	if (s.kind === 'line') return lineFollow(s);
	slipped(s); // 🛰️ A50 · the lead behind where it was last seen on its road, with no move of ours: recorded
	if (s.skip) markSkip(s.skip);
	skipsMoved(); // 🛰️ A59b
	const row = s.row;
	if (!row) {
		// between two sentences (or a line the voice gave up): the lead fades, what it left finishes falling
		if (shown?.range && shown.running) rec(s, 'rest', whyNow('sounding')); // 🛰️ A50
		if (shown?.range) trail.rest();
		if (shown) shown.running = false;
		return;
	}
	if (shown?.host && (!shown.host.isConnected || inertAt(shown.host) || (shown.range && !alive(shown.range))))
		return relocateSoon(); // A35 · drawn again, or (🪟 A49) its screen went inert: found again where she can see it
	// 🧵 A47 · a new sentence, a take made again, or the player back at a sentence's start: the road begins (again)
	if (!shown || shown.row !== row || shown.seq !== s.seq || shown.take !== (row.take ?? 1) || shown.rewind !== (s.rewind ?? 0)) {
		// 🛰️ A50 · why the road begins: a new sentence, a take made again (heal), the player back at its start (seek)
		if (shown && shown.row === row && shown.take !== (row.take ?? 1)) pend.add('heal');
		if (shown && shown.rewind !== (s.rewind ?? 0)) pend.add('seek');
		show(s.seq, row, s.rewind ?? 0);
		rec(s, shown?.range ? 'lay' : 'rest', whyNow('sounding'));
	}
	if (!shown?.range) return;
	const ms = (Number.isFinite(row.duration) ? row.duration : 2) * 1000;
	if (Math.abs(ms - shown.ms) > 20) {
		// 🧵 A47 · the take is over: its true length times the road again, the lead staying where it is (never back)
		trail.retime(ms);
		shown.ms = ms;
		// 🛰️ A55 · where the lead stood on the true length, against her voice: a drift is recorded (and why)
		if (!row.estimated) rec(s, 'time', pend.has('seek') ? 'seek' : 'sounding'); // (what moved it stays for the next move)
	}
	if (s.paused || s.waiting) {
		const b = leadP();
		trail.pin(s.at, s.rate); // 🧵 A47 · where her voice is, never the sentence's first word while she's elsewhere
		trail.hold(); // paused, or the stream is waiting for words: the lead holds where she is
		if (moved(b)) rec(s, 'catch', whyNow('clock'), b); // 🛰️ A50
		shown.running = false;
		return;
	}
	if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return trail.freeze();
	const at = onTrailClock(s); // 🪟 A49 · read on the trail's clock (laying the road took time since her clock was read)
	if (!shown.running) {
		const b = trail.where?.().on ? leadP() : null;
		trail.time(at, s.rate, false);
		shown.running = true;
		rec(s, 'place', whyNow('clock'), b); // 🛰️ A50 · the lead set on her clock
	} else {
		const b = leadP();
		trail.pin(at, s.rate); // A33 · on her clock: never ahead of her voice, never stepping back
		if (moved(b)) rec(s, 'catch', whyNow('clock'), b); // 🛰️ A50 · a pin that moved the lead (a catch-up)
	}
}

/** 🛰️ A50 · a pin moved the lead more than a smooth run would (40 ms of its road) */
function moved(b: number | null) {
	const w = trail.where?.();
	return !!w && b !== null && w.p !== null && w.ms > 0 && Math.abs(w.p - b) * w.ms > 40;
}

/** meet her where she is now (her block back on screen, the tab visible again, her reply drawn again) */
function resync() {
	const a = petalStreamAudio();
	const now = get(voiceThread);
	if (!a || (now.state !== 'playing' && now.state !== 'paused')) return;
	if (shown) shown.running = false;
	if (lineQuote) lineFollowed = false;
	a.dispatchEvent?.(new Event('timeupdate')); // the thread looks at her clock and tells the trail
}

// ── 🧵 A47 · why did she stop: Ctrl+Alt+V opens her voice's last transitions (hidden, drawn only while open) ────
let tracePanel: HTMLElement | null = null;
let traceOff: (() => void) | null = null;
const clock = (ms: number) => {
	const d = new Date(ms);
	const p = (n: number, w = 2) => String(n).padStart(w, '0');
	return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}.${p(d.getMilliseconds(), 3)}`;
};
function traceDraw() {
	const box = tracePanel?.querySelector('[data-pvt-rows]');
	if (!box) return;
	const rows = voiceSteps();
	box.replaceChildren(
		...(rows.length ? rows : [null]).map((s) => {
			const li = document.createElement('li');
			if (!s) {
				li.textContent = 'nothing yet: her voice has not moved since this page opened';
				return li;
			}
			const ends = s.state === 'ended' || s.state === 'error';
			li.dataset.state = s.state;
			const cells: [string, string][] = [
				[clock(s.at), 'pvt-at'],
				[`#${s.seq}`, 'pvt-seq'],
				[s.state + (ends && s.why ? ` · ${s.why}` : ''), 'pvt-state'],
				[s.cause, 'pvt-cause'],
				[[s.kind, s.message_id ? `…${s.message_id.slice(-6)}` : null, s.idx !== null ? `s${s.idx}` : null, s.t !== null ? `${s.t.toFixed(1)}s` : null, s.voice ? `voice ${s.voice}` : null].filter(Boolean).join(' · '), 'pvt-where'],
				[s.note ?? '', 'pvt-note']
			];
			for (const [text, cls] of cells) {
				const span = document.createElement('span');
				span.className = cls;
				span.textContent = text;
				li.append(span);
			}
			return li;
		})
	);
}
// ── 🛰️ A50 · the trail's flight recorder in the same panel: its odd moves, copied or sent (drawn only while open) ──
let trailOff: (() => void) | null = null;
let trailShownOdd = -1;
function trailSection(): HTMLElement {
	const sec = document.createElement('section');
	sec.dataset.pvtTrail = '';
	const head = document.createElement('header');
	const title = document.createElement('b');
	title.textContent = 'the trail · its flight recorder';
	const count = document.createElement('span');
	count.dataset.pvtTrailCount = '';
	const said = document.createElement('span');
	said.dataset.pvtTrailSaid = '';
	const copy = document.createElement('button');
	copy.type = 'button';
	copy.textContent = 'copy the trail';
	copy.onclick = () => {
		void navigator.clipboard
			?.writeText(JSON.stringify(trailSnapshot()))
			.then(() => (said.textContent = 'copied'))
			.catch(() => (said.textContent = 'copy failed'));
	};
	const send = document.createElement('button');
	send.type = 'button';
	send.dataset.pvtTrailSend = '';
	send.textContent = 'send the trail';
	send.onclick = async () => {
		send.disabled = true;
		said.textContent = 'sending…';
		// 🛰️ A55 · kept on the rig whether or not her playback ring could ride · A57: the heart's send, shared (one at a
		// time, and a sent trail starts the pink from zero)
		const r = await sendTrailNow();
		said.textContent = !r
			? 'a send is already on its way'
			: r.ok
				? `sent ${r.name ?? ''}${r.incident ? ` · flag ${r.incident}` : ''}`.trim()
				: (r.error ?? 'the trail stayed here');
		send.disabled = false;
	};
	head.append(title, count, copy, send, said);
	// its rows are their own list (never the transitions' li: the panel's last li stays her voice's newest step)
	const list = document.createElement('div');
	list.dataset.pvtOdd = '';
	list.setAttribute('role', 'list');
	// 🛰️ A50 · part 3 · a broken stop that flagged itself (or couldn't: why)
	const autos = document.createElement('div');
	autos.dataset.pvtAuto = '';
	autos.setAttribute('role', 'list');
	sec.append(head, list, autos);
	return sec;
}
// ── 🛰️ A55 · "send the trail" in one tap, wherever she is (A57: the 💗 heart's row, the 🛰️ she may pin beside her ⏹, the panel's button)
// the recorder, her voice's last steps and the rows it ran on go to the rig at once and stay in her app data (numbers and
// ids only), whether or not her playback ring could ride; a 🚩 goes beside it when her voice can be flagged (her
// playback and the gate's takes join that incident, as A50's send did)
export type TrailSent = { ok: boolean; name?: string | null; incident?: string | null; error?: string };
const TRAIL_CHIP_KEY = 'petal-trail-chip';
/** 🛰️ "send the trail" while she speaks (this device's choice: on until she turns it off) · A57: a row under the 💗
 *  heart, and on the bar beside her ⏹ only where she pins it */
export const trailChip = writable<boolean>(
	(() => {
		try {
			return localStorage.getItem(TRAIL_CHIP_KEY) !== 'off';
		} catch {
			return true;
		}
	})()
);
export const setTrailChip = (on: boolean) => {
	trailChip.set(on);
	try {
		localStorage.setItem(TRAIL_CHIP_KEY, on ? 'on' : 'off');
	} catch {}
};
// 🛰️ A57 · one send, two places (the heart's row, the chip she may pin): they share what the recorder caught and
// whether a send is on its way · drifted: an odd move (back · jump · drift) since her voice began (a new voice starts
// from zero, a sent trail too) · listened to from the first heart or chip that mounts, never at rest
export const trailDrifted = writable(false);
export const trailSending = writable(false);
let trailFrom = 0;
let trailWatching = false;
export function watchTrail() {
	if (trailWatching || typeof window === 'undefined') return;
	trailWatching = true;
	trailFrom = trailCounts().odd;
	voiceUI.subscribe((ui) => {
		if (ui.state !== 'idle') return;
		trailFrom = trailCounts().odd;
		if (get(trailDrifted)) trailDrifted.set(false);
	});
	onTrailMove(() => {
		const odd = trailCounts().odd;
		if (odd < trailFrom) trailFrom = 0; // the log started over (only the tests do): count from its start
		if (get(voiceUI).state !== 'idle' && !get(trailDrifted) && odd > trailFrom) trailDrifted.set(true);
	});
}
/** one send at a time (null: one is already on its way) · a trail that reached the rig starts the pink from zero */
export async function sendTrailNow(): Promise<TrailSent | null> {
	if (get(trailSending)) return null;
	trailSending.set(true);
	try {
		const r = await sendTrail();
		if (r.ok) {
			trailFrom = trailCounts().odd;
			trailDrifted.set(false);
		}
		return r;
	} finally {
		trailSending.set(false);
	}
}
/** what a send says, in her words (the toast the heart and the chip both show) */
export const trailSaid = (r: TrailSent, t: (s: string) => string): { ok: boolean; text: string } =>
	r.ok
		? { ok: true, text: `${t('the trail is on the rig')} · ${r.name ?? ''}${r.incident ? ` · flag ${r.incident}` : ''}` }
		: { ok: false, text: r.error ? `${t('the trail')} · ${r.error}` : t('the trail stayed here') };
export async function sendTrail(): Promise<TrailSent> {
	const c = trailCounts();
	const note = `the trail · ${c.odd} odd moves (${c.back} back · ${c.jump} jumps · ${c.drift} drifts)`;
	let token = '';
	try {
		token = petalToken();
	} catch {}
	const flagged = await flagPetalVoice({ via: 'trail', note, ...(token ? { token } : {}) }).catch(() => null);
	const incident = flagged?.ok ? (flagged.incident ?? null) : null;
	const th = get(voiceThread);
	let phone = false;
	try {
		phone = matchMedia('(pointer: coarse)').matches && !matchMedia('(hover: hover)').matches;
	} catch {}
	const body = {
		trail: trailSnapshot(),
		thread: voiceSteps(),
		rows: voiceRows().map((r) => ({
			mid: r.mid, idx: r.idx, start: r.start, duration: r.duration, cue: r.cue, order: r.order,
			estimated: !!r.estimated, take: r.take ?? 1, ...(r.voice ? { voice: r.voice } : {})
		})),
		page: {
			phone,
			visible: typeof document !== 'undefined' ? document.visibilityState : null,
			w: typeof innerWidth === 'number' ? innerWidth : null,
			h: typeof innerHeight === 'number' ? innerHeight : null,
			fx: fxMode(),
			low: batteryLow(),
			state: th.state,
			seq: th.seq,
			trail: trail.state
		},
		note,
		...(incident ? { incident } : {})
	};
	try {
		const r = await fetch(`${AUDIO_API_BASE_URL}/petal-stream/trail`, {
			method: 'POST',
			headers: { ...petalAuth(token), 'Content-Type': 'application/json' },
			body: JSON.stringify(body)
		});
		const j = await r.json().catch(() => ({}));
		if (!r.ok) return { ok: false, incident, error: j?.detail ?? `the rig refused the trail (${r.status})` };
		return { ok: true, name: j?.name ?? null, incident };
	} catch {
		return { ok: false, incident, error: 'the rig is out of reach (the trail stays here: copy it from Ctrl+Alt+V)' };
	}
}

function autoDraw(rows: AutoFiled[]) {
	const box = tracePanel?.querySelector('[data-pvt-auto]');
	if (!box) return;
	box.replaceChildren(
		...rows
			.slice()
			.reverse()
			.map((r) => {
				const li = row();
				li.dataset.autoFiled = r.filed ? 'yes' : 'no';
				const cells: [string, string][] = [
					[clock(r.at), 'pvt-at'],
					[r.filed ? 'auto · filed' : 'auto · not filed', 'pvt-state'],
					[r.message_id ? `…${r.message_id.slice(-6)}` : '', 'pvt-where'],
					[r.why, 'pvt-cause'],
					[r.said + (r.incident ? ` · ${r.incident}` : ''), 'pvt-note']
				];
				for (const [text, cls] of cells) {
					const span = document.createElement('span');
					span.className = cls;
					span.textContent = text;
					li.append(span);
				}
				return li;
			})
	);
}
/** one row of the trail's section (a list item of its own list) */
function row(): HTMLElement {
	const el = document.createElement('div');
	el.className = 'pvt-row';
	el.setAttribute('role', 'listitem');
	return el;
}
function trailDraw() {
	const sec = tracePanel?.querySelector('[data-pvt-trail]');
	if (!sec) return;
	const c = trailCounts();
	const count = sec.querySelector('[data-pvt-trail-count]');
	if (count)
		count.textContent = `${c.kept} moves kept · ${c.odd ? `${c.odd} odd (${c.back} back · ${c.jump} jumps · ${c.drift} drifts)` : 'no odd move'}`;
	if (c.odd === trailShownOdd) return;
	trailShownOdd = c.odd;
	const list = sec.querySelector('[data-pvt-odd]');
	if (!list) return;
	const base = Date.now() - (typeof performance !== 'undefined' ? performance.now() : 0);
	const eps = trailOdd().reverse();
	list.replaceChildren(
		...(eps.length ? eps : [null]).map((e) => {
			const li = row();
			if (!e) {
				li.textContent = 'no odd move yet: the trail has only gone forward';
				return li;
			}
			const prev = [...e.before].reverse().find((m) => (m.what === 'place' || m.what === 'catch') && m.row !== null);
			li.dataset.odd = e.move.odd ?? '';
			const cells: [string, string][] = [
				[clock(base + e.move.t), 'pvt-at'],
				[e.move.odd === 'back' ? '↩ back' : e.move.odd === 'drift' ? '↔ drift' : '⤳ jump', 'pvt-state'],
				[`s${prev?.row ?? '?'} → s${e.move.row}`, 'pvt-where'],
				[e.move.why, 'pvt-cause'],
				[e.move.cause ?? '', 'pvt-note']
			];
			for (const [text, cls] of cells) {
				const span = document.createElement('span');
				span.className = cls;
				span.textContent = text;
				li.append(span);
			}
			return li;
		})
	);
}

// ── 🎙️ A51 · her voices in her trace: per reply, which voice said how much, and how her tags fared (numbers only) ──
let voicesOff: (() => void) | null = null;
function voicesSection(): HTMLElement {
	const sec = document.createElement('section');
	sec.dataset.pvtVoices = '';
	const head = document.createElement('header');
	const title = document.createElement('b');
	title.textContent = 'her voices · per reply';
	const taps = document.createElement('span');
	taps.dataset.pvtPlain = '';
	head.append(title, taps);
	const list = document.createElement('div');
	list.dataset.pvtVoicesRows = '';
	list.setAttribute('role', 'list');
	sec.append(head, list);
	return sec;
}
const secs = (s: number) => (s >= 60 ? `${Math.floor(s / 60)} min ${Math.round(s % 60)} s` : `${s.toFixed(1)} s`);
/** a reply's tag counts: the rig's own once they came, else read from its words here (used · unclosed · stray) */
function tagCounts(r: ReplyVoices) {
	if (r.final) return r;
	const text = replies.get(r.message_id)?.content() ?? '';
	const c = voiceTagCounts(text, true);
	const by = (why: string) => Object.entries(r.notes).filter(([k]) => k.endsWith(` · ${why}`)).length;
	return { ...r, ...c, unknown: by('unknown'), noop: by('noop'), not_hers: by('not-hers'), held: by('held'), refused: by('refused') };
}
function voicesDraw() {
	const sec = tracePanel?.querySelector('[data-pvt-voices]');
	if (!sec) return;
	const taps = get(plainTaps);
	const tapped = sec.querySelector('[data-pvt-plain]');
	if (tapped) tapped.textContent = `all in her voice · ${taps} ${taps === 1 ? 'tap' : 'taps'}`;
	const list = sec.querySelector('[data-pvt-voices-rows]');
	if (!list) return;
	const rows = get(replyVoices).slice(-6).reverse();
	list.replaceChildren(
		...(rows.length ? rows : [null]).map((r) => {
			const li = row();
			if (!r) {
				li.textContent = 'no reply spoken yet on this page';
				return li;
			}
			const c = tagCounts(r);
			li.dataset.voicesFinal = r.final ? 'yes' : 'live';
			const said = Object.entries(r.voices)
				.sort((a, b) => b[1].seconds - a[1].seconds)
				.map(([v, n]) => `${v || 'her voice'} ${n.sentences} · ${secs(n.seconds)}`)
				.join(' · ');
			const more = (['noop', 'not_hers', 'held', 'refused'] as const)
				.filter((k) => c[k])
				.map((k) => `${c[k]} ${k.replace('_', '-')}`);
			const cells: [string, string][] = [
				[`…${r.message_id.slice(-6)}`, 'pvt-where'],
				[r.plain ? `all in her voice · ${said}` : said || 'nothing heard yet', 'pvt-state'],
				[[`tags ${c.tags} used · ${c.unclosed} unclosed · ${c.unknown} unknown · ${c.stray} stray`, ...more].join(' · '), 'pvt-cause'],
				[r.final ? '' : 'live', 'pvt-note']
			];
			for (const [text, cls] of cells) {
				const span = document.createElement('span');
				span.className = cls;
				span.textContent = text;
				li.append(span);
			}
			return li;
		})
	);
}

function traceToggle() {
	if (tracePanel) {
		traceOff?.();
		traceOff = null;
		trailOff?.();
		trailOff = null;
		voicesOff?.();
		voicesOff = null;
		trailShownOdd = -1;
		tracePanel.remove();
		tracePanel = null;
		return;
	}
	const p = document.createElement('aside');
	p.dataset.petalVoiceTrace = '';
	p.setAttribute('role', 'log');
	p.setAttribute('aria-label', 'her voice, its last transitions');
	const head = document.createElement('header');
	const title = document.createElement('b');
	title.textContent = 'her voice · its last 20 transitions';
	const copy = document.createElement('button');
	copy.type = 'button';
	copy.textContent = 'copy';
	copy.onclick = () => {
		void navigator.clipboard
			?.writeText(JSON.stringify(voiceSteps(), null, 1))
			.then(() => (copy.textContent = 'copied'))
			.catch(() => (copy.textContent = 'copy failed'));
	};
	const close = document.createElement('button');
	close.type = 'button';
	close.textContent = '✕';
	close.setAttribute('aria-label', 'close (Ctrl+Alt+V)');
	close.onclick = traceToggle;
	head.append(title, copy, close);
	const rows = document.createElement('ol');
	rows.dataset.pvtRows = '';
	p.append(head, rows, trailSection(), voicesSection());
	document.body.append(p);
	tracePanel = p;
	traceOff = onVoiceStep(traceDraw); // drawn when she moves, never on a timer
	const offMove = onTrailMove(trailDraw); // 🛰️ A50 · the trail's numbers when it moves, its odd moves when one comes
	const offAuto = autoFlags.subscribe(autoDraw); // 🛰️ A50 · part 3 · what flagged itself
	trailOff = () => {
		offMove();
		offAuto();
	};
	// 🎙️ A51 · her voices, drawn when a reply's numbers move or she taps "all in her voice" (never on a timer)
	const offVoices = replyVoices.subscribe(() => voicesDraw());
	const offTaps = plainTaps.subscribe(() => voicesDraw());
	voicesOff = () => {
		offVoices();
		offTaps();
	};
	traceDraw();
	trailDraw();
}
function traceKey(e: KeyboardEvent) {
	if (!e.ctrlKey || !e.altKey || e.shiftKey || e.metaKey || e.repeat || e.code !== 'KeyV') return;
	e.preventDefault();
	e.stopPropagation();
	traceToggle();
}

// ── 🧵 A46 · a line the voice gave up: a dotted pink underline under its words (said, never a silent stop) ──────
const skipRanges: { k: VoiceSkip; range: Range | null }[] = [];
/** where a line the voice gave up stands in her reply now (only a copy she can see) */
function skipRange(k: VoiceSkip): Range | null {
	const r = replies.seen(k.mid ?? '');
	const host = r?.words();
	if (!r || !host?.isConnected) return null;
	return place(host, r.content(), k.idx, k.text)?.range ?? null;
}
function markSkip(k: VoiceSkip) {
	const range = skipRange(k);
	if (!range) return;
	skipRanges.push({ k, range });
	paintSkips();
}
/** 🛰️ A59b · her words drawn again under an underline: it's found again (never left under other words) */
function skipsMoved() {
	if (skipRanges.some((x) => !alive(x.range))) paintSkips();
}
function clearSkips() {
	if (!skipRanges.length) return;
	skipRanges.length = 0;
	paintSkips();
}
function paintSkips() {
	const H = (globalThis as { Highlight?: new (...r: Range[]) => unknown }).Highlight;
	const reg = (globalThis as { CSS?: { highlights?: Map<string, unknown> } }).CSS?.highlights;
	if (!H || !reg) return;
	if (!document.getElementById('petal-voice-skip-style')) {
		const st = document.createElement('style');
		st.id = 'petal-voice-skip-style';
		st.textContent =
			'::highlight(petal-voice-skip){text-decoration:underline dotted rgb(255 120 192 / 0.8);text-decoration-thickness:2px;text-underline-offset:4px}';
		document.head.appendChild(st);
	}
	// 🛰️ A59b · drawn again under it: found again · a line no longer on the page lets its underline go
	for (const x of skipRanges) if (!alive(x.range)) x.range = skipRange(x.k);
	for (let i = skipRanges.length - 1; i >= 0; i--) if (!skipRanges[i].range) skipRanges.splice(i, 1);
	const live = skipRanges.map((x) => x.range).filter((x): x is Range => alive(x));
	if (live.length) reg.set('petal-voice-skip', new H(...live));
	else reg.delete('petal-voice-skip');
}

// ── 🎙️ A51 · an optional subtle mark on each voice passage (Settings → 🌸 Petal → Voice, off by default): a soft
// underline in a hue of its voice, painted with the Highlight API over the words as they're drawn (never inside them:
// the markdown stays the reply's own) · only finished replies that hold a tag, batched on a frame
const MARK_HUES = ['178 150 255', '110 205 180', '120 180 255', '255 170 120', '255 130 185', '225 195 95'];
const markRanges = new Map<string, Range[][]>(); // reply id → its passages' ranges, by hue
const markWanted = new Set<string>();
let markFrame = 0;
let markOn: boolean | null = null;
const markSetting = () => !!((get(settings) as { petalVoice?: { mark?: boolean } } | null)?.petalVoice?.mark);
/** a voice's hue: the same name always wears the same one (case, spaces and dashes aside) */
export function voiceHue(name: string): number {
	let h = 0;
	for (const ch of voiceKey(name)) h = (h * 31 + (ch.codePointAt(0) ?? 0)) >>> 0;
	return h % MARK_HUES.length;
}
/** this reply's passages, found in its words as drawn (the reply's own sentences walked in order) */
function markReply(id: string) {
	const r = replies.seen(id);
	const host = r?.words();
	const content = r?.content() ?? '';
	if (!r || !host?.isConnected || !r.done() || !mayHoldVoiceTags(content)) return void markRanges.delete(id);
	const parts = petalStreamParts(content, getMessageContentParts);
	if (!parts.some((p) => typeof p.voice === 'string')) return void markRanges.delete(id);
	const ix = indexWords(host);
	const slots: Range[][] = MARK_HUES.map(() => []);
	let from = 0;
	let found = 0;
	for (const p of parts) {
		const f = findIn(ix, letters(p.text), from, true);
		if (!f) continue;
		from = f.pos + f.len;
		if (typeof p.voice === 'string') {
			slots[voiceHue(p.voice)].push(rangeOf(ix, f.pos, f.len));
			found += 1;
		}
	}
	if (found) markRanges.set(id, slots);
	else markRanges.delete(id);
	// her words not drawn yet (a reply off her screen parses once she reaches it): looked for again, a few times
	const tries = markTries.get(id) ?? 0;
	if (!found && tries < 3) {
		markTries.set(id, tries + 1);
		setTimeout(() => voiceMarkSoon(id), 300 * (tries + 1));
	} else markTries.delete(id);
}
const markTries = new Map<string, number>();
function paintMarks() {
	const H = (globalThis as { Highlight?: new (...r: Range[]) => unknown }).Highlight;
	const reg = (globalThis as { CSS?: { highlights?: Map<string, unknown> } }).CSS?.highlights;
	if (!H || !reg) return;
	if (!document.getElementById('petal-voice-mark-style')) {
		const st = document.createElement('style');
		st.id = 'petal-voice-mark-style';
		st.textContent = MARK_HUES.map(
			(rgb, i) =>
				`::highlight(petal-voice-mark-${i}){text-decoration:underline solid rgb(${rgb} / 0.55);text-decoration-thickness:1.5px;text-underline-offset:5px}`
		).join('');
		document.head.appendChild(st);
	}
	MARK_HUES.forEach((_, i) => {
		const live: Range[] = [];
		for (const slots of markRanges.values()) for (const rg of slots[i] ?? []) if (alive(rg)) live.push(rg);
		if (live.length) reg.set(`petal-voice-mark-${i}`, new H(...live));
		else reg.delete(`petal-voice-mark-${i}`);
	});
}
function markFlush() {
	markFrame = 0;
	const on = markSetting();
	if (!on) {
		markRanges.clear();
		markWanted.clear();
		return paintMarks();
	}
	for (const id of markWanted) markReply(id);
	markWanted.clear();
	for (const id of [...markRanges.keys()]) if (!regs.has(id)) markRanges.delete(id);
	paintMarks();
}
/** a finished reply was drawn (or drawn again): its marks are found again on the next frame (when she wants them) ·
 *  content: its words as the reply has them now (the same words, marks still alive: nothing to look for) */
const markFor = new Map<string, string>();
export function voiceMarkSoon(id: string, content?: string) {
	if (typeof document === 'undefined' || !id) return;
	if (content !== undefined) {
		const same = markFor.get(id) === content && (markRanges.get(id) ?? []).every((slot) => slot.every(alive));
		markFor.set(id, content);
		if (same && markRanges.has(id)) return;
	}
	if (markOn === null) {
		markOn = markSetting();
		settings.subscribe(() => {
			const on = markSetting();
			if (on === markOn) return;
			markOn = on;
			for (const rid of regs.keys()) markWanted.add(rid); // her switch moved: every reply on the page, once
			if (!markFrame) markFrame = requestAnimationFrame(markFlush);
		});
	}
	if (!markOn) return;
	markWanted.add(id);
	if (!markFrame) markFrame = requestAnimationFrame(markFlush);
}

// ── a quote's line: a click has her say just that line ────────────────────────────────────────────────
let lineQuote: HTMLElement | null = null;
let lineSeq = 0;
let lineFollowed = false; // its road is laid

/** the words a quote says aloud: its own (never the layers that echo them), without emoji */
export function quoteText(quote: HTMLElement): string {
	const base = quote.querySelector<HTMLElement>('.pq-base') ?? quote;
	return (base.innerText || base.textContent || '')
		.replace(/\p{Extended_Pictographic}(?:\p{Emoji_Modifier}|️|‍\p{Extended_Pictographic})*/gu, '')
		.replace(/\s+/g, ' ')
		.trim();
}

function voiceFor(quote: HTMLElement): string {
	const id = quote.closest('[id^="message-"]')?.id.slice('message-'.length);
	const own = id ? replies.get(id)?.voice() : undefined;
	return own || chosenVoice();
}

/** which of the message's parts (as petal stream would cut them) holds this quote: its idx */
function partOf(message_id: string, text: string): number | null {
	const content = replies.get(message_id)?.content() ?? lent.get(message_id)?.();
	const target = letters(text);
	if (!content || !target) return null;
	const parts = petalStreamParts(content, getMessageContentParts);
	for (let i = 0; i < parts.length; i++) {
		const l = letters(parts[i].text);
		if (l && (l.includes(target) || target.includes(l))) return i;
	}
	return null;
}

/** the line, followed while she says it (by the rig's timing, or the whole clip without it) */
function lineFollow(s: Sounding) {
	const q = lineQuote;
	if (s.seq !== lineSeq || !q) return;
	const host = q.closest<HTMLElement>('#response-content-container') ?? q;
	if (!host.isConnected) return lineLost(); // A35 · her reply drawn again under the line: the trail lets go
	if (inertAt(host)) {
		// 🪟 A49 · its screen went inert (the drawer over it, its tab parked): nothing of the trail there, laid again
		// where her voice is once she can see it
		if (lineFollowed) trail.clear();
		lineFollowed = false;
		return;
	}
	if (!s.row) {
		if (lineFollowed) trail.rest();
		return;
	}
	if (!lineFollowed) {
		const range = document.createRange();
		range.selectNodeContents(q.querySelector<HTMLElement>('.pq-base') ?? q);
		const a = petalStreamAudio();
		const d = Number.isFinite(s.row.duration) ? s.row.duration : a && Number.isFinite(a.duration) ? a.duration : 3;
		trail.lay(range, host, d * 1000);
		trail.watch(q);
		lineFollowed = true;
		return s.paused ? trail.hold() : trail.time(onTrailClock(s), s.rate, false);
	}
	if (s.paused || s.waiting) trail.hold();
	else trail.pin(onTrailClock(s), s.rate);
}

/** A35 · the reply her line lives in left the page (drawn again, the chat changed): the line plays on, the trail
 *  lets go at once (its marks leave with it) */
function lineLost() {
	if (lineQuote?.isConnected) return;
	if (lineFollowed) trail.clear();
	lineFollowed = false;
}

/** a click on a display quote: she says just that line, unless she's already speaking (the reveal plays
 *  either way, from PetalQuote) · only through the speaker path (/audio/speech, under B's ceiling) */
export async function speakQuote(quote: HTMLElement) {
	if (speakingNow()) return;
	const c = ttsOf(get(config));
	const s = ttsOf(get(settings));
	if (!c.engine || s.engine === 'browser-kokoro') return;
	const text = quoteText(quote);
	if (!/[\p{L}\p{N}]/u.test(text)) return;
	wire();
	const mid = quote.closest('[id^="message-"]')?.id.slice('message-'.length) ?? null;
	const idx = mid ? partOf(mid, text) : null;
	lineQuote = quote;
	lineFollowed = false;
	const said = speakVoice({
		kind: 'line',
		origin: 'a quote she tapped',
		message_id: mid,
		chat_id: (mid && replies.get(mid)?.meta?.()?.chat_id) || null, // ☁️ whose chat the line belongs to
		voice: voiceFor(quote),
		revoice: () => voiceFor(quote),
		playbackRate: s.playbackRate ?? 1,
		petal: mid && idx !== null ? { message_id: mid, idx } : null,
		clips: { count: 1, idx: () => idx ?? 0, text: () => text }
	});
	lineSeq = get(voiceThread).seq;
	await said;
}

// ── wiring: the thread's look at her clock, the page ──────────────────────────────────────────────────────
let wired = false;
const notes = writable<{ seq: number; note: string } | null>(null);
/** 🧵 A46 · what her voice needs her to know (a break it couldn't heal): the bubble says it once */
export const voiceNotes = { subscribe: notes.subscribe };

function wire() {
	if (wired || typeof window === 'undefined') return;
	wired = true;
	onSounding(follow);
	// 🪟 A49 · a screen came alive or went inert: her eyes look again (only where she can see), and the trail moves to
	// the copy she can see, where her voice is now (none in sight: it rests)
	onScreens(() => {
		watchSoon();
		if (lineQuote) {
			if (inertAt(lineQuote)) {
				if (lineFollowed) trail.clear();
				lineFollowed = false;
			} else if (!lineFollowed) resync();
		} else if (shown) {
			if (shown.host && inertAt(shown.host)) {
				// its screen went inert: nothing of the trail stays there, not even for a frame; found again (next
				// frame, the page settled) in the copy she can see
				keepPrior(); // 🛰️ A50 · where the lead was, before it moves to the copy she can see
				trail.clear();
				unobserveHost();
				shown = { ...shown, range: null, host: null, block: null, running: false, pos: -1 };
			}
			pend.add('remount');
			relocateSoon();
		}
	});
	countIn('voice', () => {
		const out: Record<string, Record<string, number>> = {};
		const row = (id: string) => (out[id] ??= { copies: 0, eyes: 0, trail: 0 });
		for (const list of regs.values()) for (const r of list) row(screenIdOf(r.root())).copies += 1;
		for (const el of watching.keys()) row(screenIdOf(el)).eyes += 1;
		const host = shown?.host ?? (lineFollowed ? lineQuote : null);
		if (host?.isConnected) row(screenIdOf(host)).trail += 1;
		return out;
	});
	let noted = 0;
	let told: string | null = null; // 🤫 A-HUSH-b · the state hush was last told
	voiceThread.subscribe((t) => {
		if (t.state !== told) {
			// 🤫 A-HUSH-b · hush hears when her voice begins, pauses and ends (an event, never a poll): no whisper appears
			// in her field while she listens, nor until her voice has finished plus her speak offset
			told = t.state;
			const sounding = t.state === 'playing' || t.state === 'paused' || t.state === 'loading';
			window.dispatchEvent(new CustomEvent('petal:voice', { detail: { state: t.state, seq: t.seq, sounding } }));
		}
		if (t.state === 'ended' && t.why === 'natural' && t.message_id && t.kind !== 'line') {
			// heard to her last word (a whole reply, never a quote said alone): the bubble may rest on this one
			const id = t.message_id;
			heardReplies.update((h) => (h.has(id) ? h : new Set(h).add(id)));
		}
		if (t.state === 'error' && t.note && t.seq !== noted) {
			noted = t.seq;
			notes.set({ seq: t.seq, note: t.note });
		}
		if (t.state !== 'playing' && t.state !== 'paused' && t.state !== 'loading' && lineQuote && t.seq === lineSeq) {
			lineQuote = null;
			lineFollowed = false;
		}
	});
	// 🧵 A46 · a voice she picks while she speaks: the thread speaks in it from the next sentence
	settings.subscribe(() => revoice());
	document.addEventListener('visibilitychange', () => {
		if (document.visibilityState !== 'visible') return trail.freeze();
		if (pending) look(); // A31 · what changed while the page was hidden, decided once
		pend.add('visibility'); // 🛰️ A50
		resync();
	});
	pickFocus.subscribe(() => look()); // A31 · her eyes moved inside an open pick
	document.addEventListener('keydown', traceKey, true); // 🧵 A47 · Ctrl+Alt+V: her voice's trace
	(window as unknown as { petalVoice?: object }).petalVoice = {
		get eyes() {
			return { target: get(voiceTarget), ...eyesStats }; // ids and numbers only
		},
		/** A33 · the trail, numbers only: the lead's state, ms into its road, ms it last was ahead of her voice ·
		 *  🪟 A49 · and its door: one consumer, and how many it refused */
		get trail() {
			return { ...trail.state, door: soundingDoor() };
		},
		/** 🧵 A47 · why did she stop: her voice's last 20 transitions (ids and numbers only) */
		get steps() {
			return voiceSteps();
		},
		/** 🛰️ A50 · the trail's flight recorder: its counts and odd moves (numbers and ids only) · moves(): the ring */
		get trailLog() {
			return {
				...trailCounts(),
				odd: trailOdd().map((e) => ({ n: e.n, odd: e.move.odd, cause: e.move.cause, row: e.move.row, why: e.move.why, what: e.move.what }))
			};
		},
		trailMoves: () => trailMoves(),
		trailSnapshot: () => trailSnapshot(),
		/** 🎙️ A51 · her voices per reply (numbers and names), her "all in her voice" taps, the marks painted per reply */
		get voices() {
			return {
				replies: get(replyVoices),
				taps: get(plainTaps),
				marks: [...markRanges].map(([id, slots]) => ({ id, ranges: slots.reduce((n, s) => n + s.length, 0) }))
			};
		},
		/** 🧵 A54 · where each reply picks up when every try failed (ids and numbers only; a play takes its own) */
		get resumes() {
			return [...get(voiceResumes).values()].map((r) => ({ message_id: r.message_id, idx: r.idx, at: r.at }));
		},
		/** 🧵 A46 · the one thread, ids and numbers only: what plays, its part, why it last ended, and its rows */
		get thread() {
			const t = get(voiceThread);
			return {
				...t,
				shown: shown
					? { mid: shown.row.mid, idx: shown.row.idx, found: !!shown.range, pos: shown.pos, take: shown.take, ms: Math.round(shown.ms) }
					: null,
				rows: voiceRows().map((r) => ({
					mid: r.mid, idx: r.idx, start: r.start, duration: r.duration, cue: r.cue, order: r.order,
					estimated: !!r.estimated, take: r.take ?? 1, // 🧵 A47
					...(r.voice ? { voice: r.voice } : {}) // 🎙️ A51
				})),
				clock: (() => {
					const a = petalStreamAudio(); // 🧵 A47 · her clock, numbers only
					return a ? { t: Math.round(a.currentTime * 1000) / 1000, rate: a.playbackRate, paused: a.paused } : null;
				})()
			};
		}
	};
}
