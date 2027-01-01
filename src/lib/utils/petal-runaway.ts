// 🌀 A-ECHO · the collapse guard — a reply that ran away renders folded, the chat always opens
// 🌀 A-LOOP (lily, dec 31: "when she loops like that its a feature~ we need the audio to keep up as well") · the guard
// still reads every reply and says its numbers, but nothing is hidden by default: a reply that runs away streams as
// written, her voice reading along · the fold is her choice, in 💗 vibes ("fold a reply that runs away", this device's,
// kept in this browser: foldRunaways) · a storm still never holds the page: past RUNAWAY_PLAIN characters it is drawn as
// plain text in pieces of about PLAIN_PIECE characters (plainPieces · ResponseMessage): as it grows only its last piece
// changes, the ones before keep their layout, so a 120k storm costs a frame what its last piece costs
//
// dec 21: during a pick both replies collapsed into a synonym + emoji storm, and the page hung opening the chat.
// a reply that runs away shows a small folded card instead ("this reply ran away · open"), while it grows and after:
//   repeat  one token over and over (a word, an emoji, the same mark), REPEAT times in a row
//   loop    a short phrase (2–8 tokens) going round, LOOP times in a row
//   blob    one unbroken token past BLOB characters built from ≤ 4 different characters (🔮✨🔮✨…)
//   drift   a reply past DRIFT characters whose last WINDOW tokens hold few different words, almost none of the
//           small ones (the · and · you · de · et…) and almost no punctuation: synonyms and emoji, no sentences left
// read in linear time over its tail (TAIL characters), fenced code never counted (a long log or a table of numbers
// is not a storm) · numbers only leave this file, never her words or Petal's

import { writable } from 'svelte/store';

export const RUNAWAY_V = 1;
/** past this many characters a reply that runs away is drawn as plain text (never thousands of markdown pieces) */
export const RUNAWAY_PLAIN = 30000;
/** the plain text's pieces: about this many characters each, cut after a space or a line's end */
export const PLAIN_PIECE = 2048;

/** would a cut here split what she sees as one character? inside a surrogate pair, right after a join, or before a
 *  join, a variation, a combining mark, a skin tone, a tag or a keycap */
const tied = (text: string, at: number) => {
	const c = text.charCodeAt(at);
	if (c >= 0xdc00 && c <= 0xdfff) return true;
	if (text.charCodeAt(at - 1) === 0x200d) return true;
	const cp = text.codePointAt(at) ?? 0;
	return (
		cp === 0x200d ||
		(cp >= 0xfe00 && cp <= 0xfe0f) ||
		(cp >= 0x300 && cp <= 0x36f) ||
		(cp >= 0x1f3fb && cp <= 0x1f3ff) ||
		(cp >= 0xe0020 && cp <= 0xe007f) ||
		cp === 0x20e3
	);
};
/** 🌀 A-LOOP · a long text in pieces, each piece fixed once the text has grown past it (only the last one grows): cut
 *  after the last space or line end in the second half of each stretch, else at its end (never inside a character or
 *  an emoji's join) · the pieces put together are the text, exactly */
export function plainPieces(text: string, size = PLAIN_PIECE): string[] {
	const out: string[] = [];
	const half = Math.max(1, size >> 1);
	let b = 0;
	while (text.length - b > size) {
		let cut = -1;
		for (let i = b + size - 1; i >= b + half; i--) {
			const c = text.charCodeAt(i);
			if (c === 32 || c === 10 || c === 9) {
				cut = i + 1;
				break;
			}
		}
		if (cut < 0) {
			cut = b + size;
			while (cut > b + 1 && tied(text, cut)) cut--;
		}
		out.push(text.slice(b, cut));
		b = cut;
	}
	out.push(text.slice(b));
	return out;
}

// ── 🌀 A-LOOP · her fold, this device's (off unless she turns it on) ──
const FOLD_KEY = 'petal-runaway-fold';
const foldRead = () => {
	try {
		return typeof localStorage !== 'undefined' && localStorage.getItem(FOLD_KEY) === 'on';
	} catch {
		return false;
	}
};
export const foldRunaways = writable<boolean>(foldRead());
export const setFoldRunaways = (on: boolean) => {
	try {
		if (on) localStorage.setItem(FOLD_KEY, 'on');
		else localStorage.removeItem(FOLD_KEY);
	} catch {}
	foldRunaways.set(on);
};
export const RUN = {
	repeat: 32,
	repeatChars: 240,
	loop: 24,
	loopChars: 800,
	blob: 400,
	drift: 6000,
	window: 600,
	variety: 0.2, // different tokens / tokens, in the window
	small: 0.03, // small words / tokens, in the window
	punct: 0.02, // tokens ending a clause or sentence / tokens, in the window
	tail: 24000
};

export type RunawayWhy = 'repeat' | 'loop' | 'blob' | 'drift';
export type Runaway = {
	v: number;
	why: RunawayWhy;
	chars: number; // the reply's length
	times?: number; // repeat · loop: how many times in a row
	period?: number; // loop: the phrase's length, in tokens
	variety?: number; // drift: different tokens / tokens in its window (3 places)
	small?: number; // drift: small words / tokens
	punct?: number; // drift: clause ends / tokens
};

const SMALL = new Set(
	(
		'the a an and or but of to in on at for with from by as is are was were be been being it its that this these ' +
		'those i you he she we they me him us them my your his her our their mine yours not no so if then than there ' +
		'here what when where who how all just into over up down out do does did have has had can will would could ' +
		"should may might let like i'm it's you're don't im youre dont " +
		'le la les un une des de du et ou mais je tu il elle nous vous ils elles en dans sur pour avec que qui ne pas ' +
		"est sont au aux ce cette ces mon ma mes ton ta tes son sa ses l' d' j' c' qu'"
	).split(/\s+/)
);
const EDGE = /^[^\p{L}\p{N}\p{Extended_Pictographic}]+|[^\p{L}\p{N}\p{Extended_Pictographic}]+$/gu;
const END = /[.!?…,;:。！？，、]["'”’)\]]*$/u;

/** the text outside fenced code (``` or ~~~ fences, an unclosed one runs to the end) */
export function prose(text: string): string {
	if (!text.includes('```') && !text.includes('~~~')) return text;
	const out: string[] = [];
	let fence: string | null = null;
	for (const line of text.split('\n')) {
		const m = /^\s{0,3}(`{3,}|~{3,})/.exec(line);
		if (fence) {
			if (m && m[1][0] === fence[0] && m[1].length >= fence.length && !line.slice(m[0].length).trim()) fence = null;
			continue;
		}
		if (m) {
			fence = m[1];
			continue;
		}
		out.push(line);
	}
	return out.join('\n');
}

const norm = (t: string) => t.toLowerCase().replace(EDGE, '') || t;

/** does this reply run away? → its verdict (numbers only) · null: it reads as words */
export function runaway(text: unknown, limits: Partial<typeof RUN> = {}): Runaway | null {
	if (typeof text !== 'string' || text.length < 200) return null;
	const L = { ...RUN, ...limits };
	const chars = text.length;
	const words = prose(text);
	const tail = words.length > L.tail ? words.slice(-L.tail) : words;
	const raw = tail.split(/\s+/).filter(Boolean);
	if (raw.length > 1 && words.length > L.tail) raw.shift(); // the window's first token may be cut in half (one alone stays)
	const base = { v: RUNAWAY_V, chars };

	// blob: one unbroken token, a handful of characters going round
	for (const t of raw) {
		if (t.length < L.blob) continue;
		const cps = [...t];
		const kinds = new Set(cps).size;
		if (cps.length >= L.blob && kinds <= 4) return { ...base, why: 'blob', times: Math.round(cps.length / kinds) };
	}

	const toks = raw.map(norm);
	const len = toks.map((t, i) => raw[i].length + 1);

	// repeat: one token, again and again
	let run = 1;
	let runChars = len[0] ?? 0;
	for (let i = 1; i < toks.length; i++) {
		if (toks[i] === toks[i - 1]) {
			run++;
			runChars += len[i];
			if (run >= L.repeat && runChars >= L.repeatChars) return { ...base, why: 'repeat', times: countRun(toks, i) };
		} else {
			run = 1;
			runChars = len[i];
		}
	}

	// loop: a short phrase going round (each position equal to the one a period back)
	for (let p = 2; p <= 8; p++) {
		let same = 0;
		let sameChars = 0;
		for (let i = p; i < toks.length; i++) {
			if (toks[i] === toks[i - p]) {
				same++;
				sameChars += len[i];
				if (Math.floor(same / p) + 1 >= L.loop && sameChars >= L.loopChars)
					return { ...base, why: 'loop', period: p, times: loopTimes(toks, i, p) };
			} else {
				same = 0;
				sameChars = 0;
			}
		}
	}

	// drift: long, and no sentences left in its tail
	if (chars >= L.drift && toks.length >= L.window) {
		const w = toks.slice(-L.window);
		const rw = raw.slice(-L.window);
		const variety = new Set(w).size / w.length;
		const small = w.filter((t) => SMALL.has(t)).length / w.length;
		const punct = rw.filter((t) => END.test(t)).length / rw.length;
		if (variety < L.variety && small < L.small && punct < L.punct)
			return { ...base, why: 'drift', variety: round3(variety), small: round3(small), punct: round3(punct) };
	}
	return null;
}

const round3 = (n: number) => Math.round(n * 1000) / 1000;

/** how many times the token at i repeats, counting both ways */
function countRun(toks: string[], i: number): number {
	let a = i;
	let b = i;
	while (a > 0 && toks[a - 1] === toks[i]) a--;
	while (b + 1 < toks.length && toks[b + 1] === toks[i]) b++;
	return b - a + 1;
}

/** how many whole turns the phrase makes (its run read to its end, from where position i sits in it) */
function loopTimes(toks: string[], i: number, p: number): number {
	let a = i;
	let b = i;
	while (a - p >= 0 && toks[a] === toks[a - p]) a--; // a + 1: the run's first matching position
	while (b + 1 < toks.length && toks[b + 1] === toks[b + 1 - p]) b++;
	return Math.floor((b - a + p) / p); // its matching positions (b − a) + the first turn
}

/** the card's quiet line: numbers only */
export function runawayLine(r: Runaway, t: (s: string) => string = (s) => s): string {
	const k = r.chars >= 1000 ? `${(r.chars / 1000).toFixed(1)}k` : String(r.chars);
	const size = `${k} ${t('characters')}`;
	if (r.why === 'repeat') return `${size} · ${t('one token')} × ${r.times}`;
	if (r.why === 'loop') return `${size} · ${t('a phrase of')} ${r.period} ${t('going round')} × ${r.times}`;
	if (r.why === 'blob') return `${size} · ${t('one unbroken run')}`;
	return `${size} · ${Math.round((r.variety ?? 0) * 100)}% ${t('different words')} · ${Math.round((r.small ?? 0) * 100)}% ${t('small ones')}`;
}

// ── while it grows: read again only every STEP new characters, and a verdict stays (it never flickers) ──
export const STEP = 1500;
type Seen = { len: number; verdict: Runaway | null; done: boolean };
const seen = new Map<string, Seen>();
const SEEN_MAX = 400;

/** the verdict for a reply as it grows (cheap per chunk): a done reply is read once, a growing one every STEP
 *  characters, and a reply that ran away keeps its verdict (it never flickers) until its words shrink (an edit:
 *  read fresh) · `id` keys the memory */
export function runawayOf(id: string, text: unknown, done: boolean): Runaway | null {
	const s = typeof text === 'string' ? text : '';
	const was = seen.get(id);
	if (was && s.length >= was.len) {
		if (was.verdict) {
			if (done && !was.done) was.done = true;
			return was.verdict;
		}
		if (!done && s.length - was.len < STEP) return null; // still growing: not enough new to read again
		if (done && was.done && s.length === was.len) return null; // nothing new since it was read whole
	}
	const verdict = runaway(s);
	if (seen.size >= SEEN_MAX && !seen.has(id)) seen.delete(seen.keys().next().value as string);
	seen.set(id, { len: s.length, verdict, done });
	return verdict;
}

export const forgetRunaways = () => seen.clear();
