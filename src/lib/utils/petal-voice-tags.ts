// 🎙️ A51 · her voice by tag: Petal wraps a passage in <voice name="nova">…</voice> and that passage is read in that
// voice; outside any tag she speaks her home voice (the reply's model card, else her own)
//
// one grammar, written twice: this file for the page, backend/open_webui/utils/petal_voice_tags.py for the rig (the
// follower). the twin test runs both on a corpus and a fuzz and asks for the same runs, parts and counts, so keep
// them in step: no imports here, ASCII whitespace only, no case-insensitive flag (the classes spell both cases)
//
//   · forgiving: the name in any case, quotes optional (<voice name=nova>, <voice name='Nova'>, <voice="nova">,
//     <VOICE NAME="NOVA"/>), a bare word too (<voice nova>)
//   · never nested: a new opening tag closes the open one · an unclosed tag runs to the end of the reply · a closing
//     tag with nothing open is stray (counted, dropped)
//   · only outside code (``` blocks and `inline`): a tag written as code stays code
//   · a half-written tag at the very end (<voi…) is held back: never spoken, never shown
//   · a tag boundary is a hard sentence cut: no sentence spans two voices

export type VoiceRun = { voice: string | null; text: string }; // null: her home voice · '': a tag with no name
export type VoiceTagCounts = { tags: number; unclosed: number; stray: number; partial: number };

const WS = '[ \\t\\n\\r\\f\\v]';
const OUTSIDE = /(```[\s\S]*?```|`[\s\S]*?`)/; // the page's own code split (utils/index.ts replaceOutsideCode)
const TAG = /<(\/[ \t\n\r\f\v]*)?[Vv][Oo][Ii][Cc][Ee](?=[ \t\r\f\v=\/>])([^<>\n]*)>/g;
const PARTIAL = /<(?:\/[ \t\n\r\f\v]*)?[Vv](?:[Oo](?:[Ii](?:[Cc](?:[Ee](?:[ \t\r\f\v=\/][^<>\n]*)?)?)?)?)?$/;
const LONE = /<(?:\/[ \t\n\r\f\v]*)?$/; // the page only: "<" or "</" as the last thing written, while she writes
const VALUE = `(?:"([^"]*)"|'([^']*)'|“([^”]*)”|‘([^’]*)’|([^ \\t\\n\\r\\f\\v"'“”‘’/]+))`;
const NAME_EQ = new RegExp(`^${WS}*=${WS}*${VALUE}`);
const NAME_ATTR = new RegExp(`(?:^|${WS})[Nn][Aa][Mm][Ee]${WS}*=${WS}*${VALUE}`);
const NAME_BARE = /^[ \t\n\r\f\v]+([^ \t\n\r\f\v"'“”‘’=\/]+)[ \t\n\r\f\v]*\/?[ \t\n\r\f\v]*$/;
const EDGES = /^[ \t\n\r\f\v]+|[ \t\n\r\f\v]+$/g;
const LEAD = /^[ \t\n\r\f\v]*/;
const SPACE = ' \t\n\r\f\v';
/** a text's last whitespace (read backwards: a long run of spaces costs no regex retries) */
const trailing = (s: string) => {
	let i = s.length;
	while (i > 0 && SPACE.includes(s[i - 1])) i--;
	return s.slice(i);
};

const valueOf = (m: RegExpExecArray | null): string | null => {
	if (!m) return null;
	for (let i = 1; i < m.length; i++) if (m[i] !== undefined) return m[i];
	return null;
};

/** the name a tag gives (its attributes, as written) · '' when it gives none */
export function tagName(attrs: string): string {
	const v = valueOf(NAME_EQ.exec(attrs)) ?? valueOf(NAME_ATTR.exec(attrs)) ?? valueOf(NAME_BARE.exec(attrs));
	return (v ?? '').replace(EDGES, '');
}

/** the reply cut into its voices: each run's words as written (code kept whole), tags taken out */
export function voiceRuns(content: string): { runs: VoiceRun[]; counts: VoiceTagCounts } {
	const counts: VoiceTagCounts = { tags: 0, unclosed: 0, stray: 0, partial: 0 };
	const runs: VoiceRun[] = [];
	let cur: VoiceRun = { voice: null, text: '' };
	let open = false;
	const segs = (content ?? '').split(OUTSIDE);
	for (let s = 0; s < segs.length; s++) {
		let seg = segs[s];
		if (s % 2 === 1) {
			cur.text += seg; // code: words as they are, whatever voice they sit in
			continue;
		}
		if (s === segs.length - 1) {
			const p = PARTIAL.exec(seg);
			if (p) {
				seg = seg.slice(0, p.index);
				counts.partial = 1;
			}
		}
		let at = 0;
		TAG.lastIndex = 0;
		for (let m = TAG.exec(seg); m; m = TAG.exec(seg)) {
			cur.text += seg.slice(at, m.index);
			at = m.index + m[0].length;
			if (m[1] !== undefined) {
				if (open) {
					runs.push(cur);
					cur = { voice: null, text: '' };
					open = false;
				} else counts.stray += 1;
			} else {
				counts.tags += 1;
				runs.push(cur);
				cur = { voice: tagName(m[2]), text: '' };
				open = true;
			}
		}
		cur.text += seg.slice(at);
	}
	runs.push(cur);
	if (open) counts.unclosed = 1;
	return { runs, counts };
}

/** a finished (or growing) reply's tag counts · a half-written tag left at the end of a finished reply is stray */
export function voiceTagCounts(content: string, finished = true): { tags: number; unclosed: number; stray: number } {
	const { counts } = voiceRuns(content);
	return {
		tags: counts.tags,
		unclosed: finished ? counts.unclosed : 0,
		stray: counts.stray + (finished ? counts.partial : 0)
	};
}

/** quick: does this reply hold a voice tag at all (outside code or in it: the runs say which) */
export const mayHoldVoiceTags = (content: string) => !!content && /<\/?[ \t]*[Vv][Oo][Ii][Cc][Ee]/.test(content);

/** a voice's name as the rig matches it: case, spaces, dashes and underscores fall away ("Rose Quartz" =
 *  "rose-quartz" = "rose_quartz" = "RoseQuartz") */
export const voiceKey = (name: string) => (name ?? '').toLowerCase().replace(/[ \t\n\r\f\v_\-]+/g, '');

type Part = { text: string; para_end: boolean; voice?: string; chained?: boolean };
/** each run through the page's own sentence chain (cut), its parts carrying their voice (home runs carry none) ·
 *  a run's last sentence ends a paragraph only when a newline sits at its edge (a voice change inside a paragraph
 *  is a short pause, never a paragraph's) · chained: its tag closed the one open before it (a name that can't take
 *  keeps that voice; otherwise the passage before it was home) · a reply with no tags is cut exactly as before */
export function voicedParts<P extends Part>(content: string, cut: (text: string) => P[]): P[] {
	const { runs } = voiceRuns(content);
	if (runs.length === 1) return cut(runs[0].text);
	const out: P[] = [];
	let gap = '';
	runs.forEach((run, k) => {
		const ps = cut(run.text);
		if (!ps.length) {
			gap += run.text;
			return;
		}
		if (out.length) out[out.length - 1].para_end = (gap + (LEAD.exec(run.text)?.[0] ?? '')).includes('\n');
		const chained = run.voice !== null && k > 0 && runs[k - 1].voice !== null;
		for (const p of ps)
			out.push(run.voice === null ? p : chained ? { ...p, voice: run.voice, chained: true } : { ...p, voice: run.voice });
		gap = trailing(run.text);
	});
	return out;
}

/** ✂️ A-MEND-b · where the tags sit that a finished reply never shows: [start, end) spans in order, the very ones
 *  voiceShown(content) takes out (outside code; a half-written tag at the very end too) · the mender reads her words
 *  without them (MEND_V 2) and never touches a character inside them */
export function voiceTagSpans(content: string): [number, number][] {
	const out: [number, number][] = [];
	if (!content || content.indexOf('<') < 0) return out;
	const segs = content.split(OUTSIDE);
	let base = 0;
	for (let s = 0; s < segs.length; s++) {
		const seg = segs[s];
		if (s % 2 === 0) {
			let body = seg;
			let partial = -1;
			if (s === segs.length - 1) {
				const p = PARTIAL.exec(seg);
				if (p) {
					partial = p.index;
					body = seg.slice(0, p.index);
				}
			}
			TAG.lastIndex = 0;
			for (let m = TAG.exec(body); m; m = TAG.exec(body)) out.push([base + m.index, base + m.index + m[0].length]);
			TAG.lastIndex = 0;
			if (partial >= 0) out.push([base + partial, base + seg.length]);
		}
		base += seg.length;
	}
	return out;
}

/** 🎙️ the reply as the page shows it: tags never render (the passage reads as normal text), and a half-written tag
 *  never flashes while she writes · code keeps every character */
export function voiceShown(content: string, done = true): string {
	if (!content || content.indexOf('<') < 0) return content;
	const segs = content.split(OUTSIDE);
	let out = '';
	for (let s = 0; s < segs.length; s++) {
		let seg = segs[s];
		if (s % 2 === 1) {
			out += seg;
			continue;
		}
		if (s === segs.length - 1) {
			seg = seg.replace(PARTIAL, '');
			if (!done) seg = seg.replace(LONE, '');
		}
		out += seg.replace(TAG, '');
	}
	return out;
}
