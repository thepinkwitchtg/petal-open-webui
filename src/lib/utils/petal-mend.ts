// ✂️ A-MEND (dec 22) · the mender: one law for every lane (ch12 · dec 20), the ledger's own (ledger_mend · MEND_V 1)
// carried over line for line, so the page and the ledger always agree on what is broken and what the mend is
//  · it only touches emphasis marks (`*` `_` `**` `__` `***`): what's left open closes at its paragraph's end, in the
//    right nesting order; a stray lone mark is dropped; code (fenced or inline), list bullets, rules, URLs, escaped
//    marks and snake_case are never touched, nor any other character · on every shared case mending twice changes
//    nothing (an odd text can still offer a second pass something: the ✂️ never runs on a mend, nor does the ledger)
//  · marksOnly(a, b): the proof a mend carries (a and b differ, and only in those marks) · the ledger proves it again
//  · the shared cases live in petal-regression/fixtures/mend-cases.json, a byte-for-byte copy of the ledger's
//    (sha12 7da220a79c43): this file passes all of them
//  · port notes: the ledger counts characters as code points and this file counts UTF-16 units; every mark is one
//    unit, so the only place that reads a neighbour (flanking) reads it whole. whitespace is Python's own set,
//    letters, digits and punctuation come from the browser's Unicode tables (the same law, its own Unicode version)
export const MEND_V = 1;

// str.isspace() (and re's \s) in the ledger's Python
const WS = '\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000';
const IS_WS = new RegExp(`^[${WS}]$`);
const NOT_WS = `[^${WS}`;
// str.splitlines() breaks a line on these
const BREAKS = new Set(['\n', '\r', '\x0b', '\x0c', '\x1c', '\x1d', '\x1e', '\x85', '\u2028', '\u2029']);

const FENCE = /^[ ]{0,3}(`{3,}|~{3,})/;
const BULLET = /^([ \t]*)([*+-])[ \t]+/;
const HEADING = /^[ ]{0,3}#{1,6}(?:[ \t]|$)/;
const QUOTE = /^[ ]{0,3}>/;
const RULE = /^[ \t]*([*_-])(?:[ \t]*\1){2,}[ \t]*$/;
const URL_RE = new RegExp(
	`(?:https?|ftp)://${NOT_WS}<>()]+|www\\.${NOT_WS}<>()]+|<[^<>${WS}]+>|\\]\\([^)${WS}]*\\)`,
	'g'
);
const LIST_NUM = /^[ \t]*\p{Nd}{1,9}[.)][ \t]+/u;
const PUNCT = /^[\p{P}\p{S}]$/u;
const ALNUM = /^[\p{L}\p{N}]$/u;

const isSpace = (ch: string) => !ch || IS_WS.test(ch);
const isPunct = (ch: string) => !!ch && PUNCT.test(ch);
const isAlnum = (ch: string) => !!ch && ALNUM.test(ch);
const rstripWs = (s: string) => {
	let e = s.length;
	while (e > 0 && IS_WS.test(s[e - 1])) e--;
	return s.slice(0, e);
};
const stripWs = (s: string) => {
	let b = 0;
	while (b < s.length && IS_WS.test(s[b])) b++;
	return rstripWs(s.slice(b));
};

type Line = [start: number, end: number, body: string];

/** (start, end without its line break, the line) for every line, as the ledger's splitlines() reads them */
function linesOf(text: string): Line[] {
	const out: Line[] = [];
	let i = 0;
	let start = 0;
	const push = (end: number) => {
		const ln = text.slice(start, end);
		let b = ln.length;
		while (b > 0 && (ln[b - 1] === '\r' || ln[b - 1] === '\n')) b--;
		out.push([start, start + b, ln.slice(0, b)]);
		start = end;
	};
	while (i < text.length) {
		const ch = text[i];
		if (BREAKS.has(ch)) {
			const end = ch === '\r' && text[i + 1] === '\n' ? i + 2 : i + 1;
			push(end);
			i = end;
			continue;
		}
		i++;
	}
	if (start < text.length) push(text.length);
	if (!out.length) out.push([0, 0, '']);
	return out;
}

/** (protected positions, fenced line indexes): every char the mender may never touch or read as a mark */
function protectedOf(text: string, lines: Line[]): [Set<number>, Set<number>] {
	const prot = new Set<number>();
	const fenced = new Set<number>();
	const range = (a: number, b: number) => {
		for (let k = a; k < b; k++) prot.add(k);
	};
	let fence: string | null = null;
	lines.forEach(([s, e, ln], n) => {
		const m = FENCE.exec(ln);
		if (fence !== null) {
			fenced.add(n);
			range(s, e);
			if (m && m[1][0] === fence[0] && m[1].length >= fence.length && !stripWs(ln.slice(m[0].length))) fence = null;
			return;
		}
		if (m) {
			fence = m[1];
			fenced.add(n);
			range(s, e);
			return;
		}
		if (RULE.test(ln)) {
			range(s, e);
			return;
		}
		const b = BULLET.exec(ln);
		if (b) prot.add(s + b[1].length);
		for (const u of ln.matchAll(URL_RE)) range(s + (u.index ?? 0), s + (u.index ?? 0) + u[0].length);
		// escaped marks: a mark after an odd run of backslashes
		for (let k = 0; k < ln.length; k++) {
			if (ln[k] !== '*' && ln[k] !== '_') continue;
			let j = k - 1;
			let bs = 0;
			while (j >= 0 && ln[j] === '\\') {
				bs++;
				j--;
			}
			if (bs % 2) prot.add(s + k);
		}
	});
	// inline code spans: a run of N backticks to the next run of exactly N, inside one block of text
	let i = 0;
	const n = text.length;
	while (i < n) {
		if (text[i] === '`' && !prot.has(i)) {
			let j = i;
			while (j < n && text[j] === '`') j++;
			const run = j - i;
			let k = j;
			let close = -1;
			while (k < n) {
				if (text[k] === '`') {
					let m = k;
					while (m < n && text[m] === '`') m++;
					if (m - k === run) {
						close = m;
						break;
					}
					k = m;
					continue;
				}
				if (text.startsWith('\n\n', k) || text.startsWith('\n\r\n', k)) break;
				k++;
			}
			if (close > 0) {
				range(i, close);
				i = close;
				continue;
			}
			i = j;
			continue;
		}
		i++;
	}
	return [prot, fenced];
}

/** lists of line indexes: a blank line, a fence, a heading, a quote line or a list item starts a new block */
function blocksOf(lines: Line[], fenced: Set<number>): number[][] {
	const blocks: number[][] = [];
	let cur: number[] = [];
	let quoted = false;
	lines.forEach(([, , ln], n) => {
		if (fenced.has(n) || !stripWs(ln) || RULE.test(ln)) {
			if (cur.length) blocks.push(cur);
			cur = [];
			quoted = false;
			return;
		}
		const q = QUOTE.test(ln);
		const starts = HEADING.test(ln) || BULLET.test(ln) || LIST_NUM.test(ln) || q !== quoted;
		quoted = q;
		if (starts && cur.length) {
			blocks.push(cur);
			cur = [];
		}
		cur.push(n);
		if (HEADING.test(ln)) {
			blocks.push(cur);
			cur = [];
		}
	});
	if (cur.length) blocks.push(cur);
	return blocks;
}

/** delimiter runs of one mark inside [start, end): (pos, char, length) */
function runsOf(text: string, start: number, end: number, prot: Set<number>): [number, string, number][] {
	const out: [number, string, number][] = [];
	let i = start;
	while (i < end) {
		const ch = text[i];
		if ((ch === '*' || ch === '_') && !prot.has(i)) {
			let j = i;
			while (j < end && text[j] === ch && !prot.has(j)) j++;
			out.push([i, ch, j - i]);
			i = j;
			continue;
		}
		i++;
	}
	return out;
}

/** the whole character that ends right before `pos` (a pair of surrogates read as one) */
const charBefore = (text: string, pos: number, lo: number): string => {
	if (pos - 1 < lo) return '';
	const c = text.charCodeAt(pos - 1);
	if (c >= 0xdc00 && c <= 0xdfff && pos - 2 >= lo) {
		const h = text.charCodeAt(pos - 2);
		if (h >= 0xd800 && h <= 0xdbff) return text.slice(pos - 2, pos);
	}
	return text[pos - 1];
};
const charAt = (text: string, pos: number, hi: number): string =>
	pos < hi ? String.fromCodePoint(text.codePointAt(pos) as number) : '';

/** CommonMark left/right flanking, the block's edges read as whitespace */
function flank(text: string, pos: number, length: number, lo: number, hi: number) {
	const before = charBefore(text, pos, lo);
	const after = charAt(text, pos + length, hi);
	const left = !isSpace(after) && (!isPunct(after) || isSpace(before) || isPunct(before));
	const right = !isSpace(before) && (!isPunct(before) || isSpace(after) || isPunct(after));
	return { left, right, before, after };
}

/** → (inserts {pos: marks}, drops {pos}): every change is a mark, nothing else */
function planOf(text: string): [Map<number, string>, Set<number>] {
	const lines = linesOf(text);
	const [prot, fenced] = protectedOf(text, lines);
	const inserts = new Map<number, string>();
	const drops = new Set<number>();
	const put = (pos: number, s: string) => inserts.set(pos, (inserts.get(pos) ?? '') + s);
	const drop = (a: number, b: number) => {
		for (let k = a; k < b; k++) drops.add(k);
	};
	for (const blk of blocksOf(lines, fenced)) {
		const lo = lines[blk[0]][0];
		const hi = lines[blk[blk.length - 1]][1];
		let edge = -1; // where the block's words end (read once, the first time a stray needs it)
		const stack: [string, number, number][] = []; // [char, length, pos] from the outside in
		for (const [pos, ch, ln] of runsOf(text, lo, hi, prot)) {
			if (ln > 3) continue; // four or more is never emphasis: left as written
			const { left, right, before, after } = flank(text, pos, ln, lo, hi);
			let canOpen: boolean;
			let canClose: boolean;
			if (ch === '_') {
				if (isAlnum(before) && isAlnum(after)) continue; // snake_case
				canOpen = left && (!right || isPunct(before));
				canClose = right && (!left || isPunct(after));
			} else {
				if (left && right && isAlnum(before) && isAlnum(after)) continue; // a*b inside a word: left as written
				canOpen = left;
				canClose = right;
			}
			if (!canOpen && !canClose) {
				// against the block's edge it opens nothing: a stray · spaced on both sides mid-line (2 * 3): not a mark
				if (edge < 0 && pos !== lo) {
					edge = hi; // text[:hi].rstrip() in the ledger: walk back over the whitespace
					while (edge > 0 && IS_WS.test(text[edge - 1])) edge--;
				}
				if (pos === lo || pos + ln === edge || pos + ln >= hi) drop(pos, pos + ln);
				continue;
			}
			let remaining = ln;
			let cursor = pos;
			if (canClose && stack.length) {
				while (remaining > 0) {
					let idx = -1;
					for (let k = stack.length - 1; k >= 0; k--)
						if (stack[k][0] === ch && stack[k][1] <= remaining) {
							idx = k;
							break;
						}
					if (idx < 0) break;
					// openers inside the one being closed are closed first, right here, in nesting order
					for (const inner of stack.slice(idx + 1).reverse()) put(cursor, inner[0].repeat(inner[1]));
					stack.length = idx + 1;
					remaining -= (stack.pop() as [string, number, number])[1];
					cursor = pos + (ln - remaining);
				}
			}
			if (remaining === 0) continue;
			if (canOpen && remaining === ln) {
				if (ln === 3) {
					stack.push([ch, 1, pos]);
					stack.push([ch, 2, pos + 1]);
				} else stack.push([ch, ln, pos]);
				continue;
			}
			drop(pos + (ln - remaining), pos + ln); // a stray mark: nothing to open, nothing to close
		}
		if (stack.length) {
			const [s, , body] = lines[blk[blk.length - 1]];
			put(s + rstripWs(body).length, [...stack].reverse().map((o) => o[0].repeat(o[1])).join(''));
		}
	}
	return [inserts, drops];
}

/** the text with its emphasis marks mended (the text itself when nothing is broken) */
export function mend(text: string): string {
	if (typeof text !== 'string' || (!text.includes('*') && !text.includes('_'))) return text;
	const [inserts, drops] = planOf(text);
	if (!inserts.size && !drops.size) return text;
	let out = '';
	for (let i = 0; i < text.length; i++) {
		const add = inserts.get(i);
		if (add !== undefined) out += add;
		if (!drops.has(i)) out += text[i];
	}
	const tail = inserts.get(text.length);
	if (tail !== undefined) out += tail;
	return out;
}

export const broken = (text: unknown): boolean => typeof text === 'string' && mend(text) !== text;

/** the text with every emphasis-capable mark taken out (code, bullets, rules, URLs and escapes kept) */
function bare(text: string): string {
	const [prot] = protectedOf(text, linesOf(text));
	let out = '';
	for (let i = 0; i < text.length; i++) if ((text[i] !== '*' && text[i] !== '_') || prot.has(i)) out += text[i];
	return out;
}

/** the proof a mend pair carries: a and b differ, and only in emphasis marks */
export const marksOnly = (a: unknown, b: unknown): boolean =>
	typeof a === 'string' && typeof b === 'string' && a !== b && bare(a) === bare(b);

// ── a reply's words, as she sees them ───────────────────────────────────────────────────────────────────────────
// a reply keeps its words in `output` (0.14's message items) or in `content` (older replies, with any <details>
// block of thinking or tools inside it). the mend reads only what she reads: each message item on its own, or the
// content around its <details> blocks (kept byte for byte)
type Part = { type?: string; text?: unknown; [k: string]: unknown };
type Item = { type?: string; content?: Part[]; [k: string]: unknown };
type Reply = { content?: unknown; output?: unknown };

const DETAILS = /<details[^>]*>[\s\S]*?<\/details>/gi; // OWUI's own (removeAllDetails)
const partsText = (parts: Part[] = []) =>
	parts.map((p) => (p?.text === undefined || p?.text === null ? '' : String(p.text))).join('');

/** the content with its words mended, its <details> blocks untouched */
export function mendContent(content: string): string {
	if (typeof content !== 'string' || (!content.includes('*') && !content.includes('_'))) return content;
	let out = '';
	let at = 0;
	for (const d of content.matchAll(DETAILS)) {
		const i = d.index ?? 0;
		out += mend(content.slice(at, i)) + d[0];
		at = i + d[0].length;
	}
	return out + mend(content.slice(at));
}

/** the reply's mended words: {content} or {output}, or null when nothing is broken */
export function mendReply(reply: Reply | null | undefined): { content?: string; output?: Item[] } | null {
	if (!reply) return null;
	const output = Array.isArray(reply.output) ? (reply.output as Item[]) : null;
	if (output?.some((it) => it?.type === 'message')) {
		let changed = false;
		const next = output.map((it) => {
			if (it?.type !== 'message') return it;
			const text = partsText(it.content ?? []);
			const m = mend(text);
			if (m === text) return it;
			changed = true;
			return { ...it, content: [{ type: 'output_text', text: m }] };
		});
		return changed ? { output: next } : null;
	}
	const content = typeof reply.content === 'string' ? reply.content : '';
	const m = mendContent(content);
	return m === content ? null : { content: m };
}

/** the words she reads in a reply (its message items joined, else its content without <details>) */
export function wordsOf(reply: Reply | null | undefined): string {
	const output = Array.isArray(reply?.output) ? (reply?.output as Item[]) : [];
	const items = output.filter((it) => it?.type === 'message').map((it) => partsText(it.content ?? []));
	const joined = items.filter((t) => t.trim()).join('\n');
	if (joined) return joined;
	return typeof reply?.content === 'string' ? reply.content.replace(DETAILS, '') : '';
}

export type MendStamp = { of?: string; copy?: string; v?: number };
export const stampOf = (reply: unknown): MendStamp => {
	const st = (reply as { petal_mend?: unknown } | null | undefined)?.petal_mend;
	return st && typeof st === 'object' && !Array.isArray(st) ? (st as MendStamp) : {};
};

/** a reply her ✂️ can mend: broken words, not a mend itself, and no mended copy of it still beside it
 *  (`alive(id)`: is that copy still in the chat · a copy she deleted gives the ✂️ back) */
export function mendable(reply: Reply | null | undefined, alive: (id: string) => boolean = () => true): boolean {
	if (!reply) return false;
	const st = stampOf(reply);
	if (st.of) return false;
	if (st.copy && alive(String(st.copy))) return false;
	return mendReply(reply) !== null;
}
