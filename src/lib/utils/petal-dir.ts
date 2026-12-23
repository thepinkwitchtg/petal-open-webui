// 🌀 A-ECHO · a big block's direction, read once
//
// the browser reads `dir="auto"` again each time a node lands inside it, walking the block's text: a paragraph of a
// few thousand pieces (bold words, line breaks, emoji between them) costs it a moment for every piece, so the cost
// grows with the square of the block (dec 21: one collapsed reply, ~40k pieces in one paragraph, held the page for
// minutes). a block past `BIG` characters gets its direction read here instead, once, by the same rule `auto` follows
// (its first strong letter: right-to-left scripts → rtl, any other letter → ltr, none → ltr), so it looks the same
// and lands in linear time · smaller blocks keep `auto`, exactly as upstream renders them

export const BIG = 2000;

// the right-to-left scripts' letters (Hebrew, Arabic, Syriac, Thaana, NKo, Samaritan, Mandaic, their presentation
// forms, and the supplementary right-to-left blocks)
const RTL = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFC]|[\u{10800}-\u{10FFF}\u{1E800}-\u{1EFFF}]/u;
const LETTER = /\p{L}/u;

/** the direction `auto` would choose for this text: its first strong letter decides */
export function firstStrong(text: string): 'ltr' | 'rtl' {
	const m = LETTER.exec(text);
	return m && RTL.test(m[0]) ? 'rtl' : 'ltr';
}

/** `auto` for an ordinary block, the direction read once for a big one */
export function blockDir(raw: unknown): 'auto' | 'ltr' | 'rtl' {
	return typeof raw === 'string' && raw.length >= BIG ? firstStrong(raw) : 'auto';
}
