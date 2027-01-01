// 🌀 A-LOOP · what her voice can say of a run that never ends a sentence (lily, dec 31: "when she loops like that its a
// feature~ we need the audio to keep up as well")
//
// her voice is fed whole sentences as they are written: the last one waits for its end. a loop has none (one token
// going round, a purr that never closes, a storm of words with no full stop), so her voice would wait for a full stop
// that never comes. a sentence is cut here into pieces she can say as they come, and every other sentence stays whole:
//   a loop going round  a piece ends once its last REPEAT_WORDS words hold REPEAT_DISTINCT different ones or fewer (and
//                       it holds REPEAT_MIN characters)
//   a long run          a piece ends once it reaches LONG characters, at its last clause mark (, ; : — –) when that
//                       leaves at least LONG_MIN, else at the word it reached
//   one unbroken word   past WORD_LONG characters, cut every WORD_CUT (a purr, a blob), never inside a character
// each piece is decided by the words already in it, from the sentence's start, so what was given to her voice never
// moves as the reply grows (her voice is fed all but the last piece while it grows) · the rig cuts the very same pieces
// (backend/open_webui/utils/petal_words.py speakable: lengths in UTF-16 units, JavaScript's whitespace), and both read
// petal-regression/fixtures/words-cases.json

export const PIECES_V = 1;
export const PIECE = {
	repeatWords: 12,
	repeatDistinct: 4,
	repeatMin: 40,
	long: 300,
	longMin: 150,
	wordLong: 160,
	wordCut: 80
};

const EDGE = /^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu;
const CLAUSE = /[,;:—–]["'”’)\]]*$/u;
const norm = (w: string) => w.replace(EDGE, '') || w;

/** one unbroken word cut every WORD_CUT units, a whole character at a time */
function cutWord(w: string): string[] {
	const out: string[] = [];
	let cur = '';
	for (const ch of w) {
		cur += ch;
		if (cur.length >= PIECE.wordCut) {
			out.push(cur);
			cur = '';
		}
	}
	if (cur) out.push(cur);
	return out;
}

/** a sentence (already trimmed) as the pieces her voice says · one piece, itself, for every ordinary sentence */
export function speakable(s: string): string[] {
	if (s.length <= PIECE.repeatMin) return [s];
	const words = [...s.matchAll(/\S+/g)].map((m) => ({ a: m.index as number, b: (m.index as number) + m[0].length, w: m[0] }));
	if (words.length < PIECE.repeatWords && s.length <= PIECE.long && !words.some((x) => x.w.length > PIECE.wordLong))
		return [s];
	const out: string[] = [];
	let start = -1; // where the piece in hand begins (an index into s)
	let first = 0; // its first word
	let lastClause = -1; // the last word in it ending on a clause mark
	const close = (end: number) => {
		if (start >= 0 && end > start) out.push(s.slice(start, end));
		start = -1;
		lastClause = -1;
	};
	for (let i = 0; i < words.length; i++) {
		const x = words[i];
		if (x.w.length > PIECE.wordLong) {
			// a purr, a blob: what came before it is a piece of its own, then the word in whole pieces, its tail begins the next
			if (start >= 0) close(words[i - 1].b);
			const chunks = cutWord(x.w);
			let at = x.a;
			for (const c of chunks.slice(0, -1)) {
				out.push(c);
				at += c.length;
			}
			start = at;
			first = i;
			continue;
		}
		if (start < 0) {
			start = x.a;
			first = i;
		}
		const n = i - first + 1;
		const len = x.b - start;
		if (n >= PIECE.repeatWords && len >= PIECE.repeatMin) {
			const last = new Set(words.slice(i - PIECE.repeatWords + 1, i + 1).map((y) => norm(y.w)));
			if (last.size <= PIECE.repeatDistinct) {
				close(x.b);
				continue;
			}
		}
		if (len >= PIECE.long) {
			if (lastClause >= first && words[lastClause].b - start >= PIECE.longMin) {
				const j = lastClause;
				close(words[j].b);
				// the words after the clause mark, up to this one, begin the next piece
				start = words[j + 1].a;
				first = j + 1;
				if (CLAUSE.test(x.w) && i > j) lastClause = i;
				continue;
			}
			close(x.b);
			continue;
		}
		if (CLAUSE.test(x.w)) lastClause = i;
	}
	if (start >= 0) close(s.length);
	return out.length ? out : [s];
}

/** 🌀 A-LOOP · where the next word ends, on the player's clock: the sentence playing at t (its row: text, start,
 *  duration) laid over its length letter by letter · null when no sentence is known at that moment */
export function wordEdgeAt(
	rows: Iterable<{ text?: string; start: number; duration: number; stale?: boolean }>,
	t: number
): number | null {
	for (const r of rows) {
		if (r.stale || !r.text || !(r.duration > 0) || t < r.start || t >= r.start + r.duration) continue;
		const n = r.text.length;
		const at = Math.min(n, Math.max(0, Math.floor(((t - r.start) / r.duration) * n)));
		const gap = r.text.slice(at).search(/\s/);
		const i = gap < 0 ? n : at + gap;
		return r.start + r.duration * (i / n);
	}
	return null;
}
