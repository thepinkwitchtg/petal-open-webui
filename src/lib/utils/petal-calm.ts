// 🧹 A-NOEMOJI (dec 27) · a calm interface: a name the rig hands the page as a code (her eyes' parts, a trip's
// folder) is shown without its emoji, by the same Unicode rule as the page's own scan (petal-regression/lib/noemoji.mjs:
// properties, never a hand list) · the code itself stays as it is everywhere it is matched or kept · her own words
// (messages, notes, names she typed) never pass through here

/** an emoji: a pictograph that is an emoji from U+2300 up unless it asks to be text · any pictograph that asks to be
 *  an emoji · whatever shows as emoji by default (skin tones, flags' letters) · a keycap */
const EMOJI =
	/(?:(?=[\u2300-\u{10FFFF}])(?=\p{Emoji})\p{Extended_Pictographic}(?!\uFE0E))|\p{Extended_Pictographic}\uFE0F|\p{Emoji_Presentation}|\u20E3/gu;
/** what holds an emoji together once its pictures are gone: the joiner, the presentation selectors, tag letters */
const GLUE = /[\u200D\uFE0E\uFE0F\u{E0020}-\u{E007F}]/gu;

/** the words of a code, without its emoji ('🦋 climax trail' → 'climax trail') · one that was only emoji: '·' */
export function calm(s: string | null | undefined): string {
	const raw = String(s ?? '');
	const out = raw.replace(EMOJI, '').replace(GLUE, '').replace(/\s{2,}/g, ' ').trim();
	return out || (raw.trim() ? '·' : '');
}

/** whether a page string still holds an emoji (the same rule) */
export const hasEmoji = (s: string | null | undefined): boolean => {
	EMOJI.lastIndex = 0;
	return EMOJI.test(String(s ?? ''));
};
