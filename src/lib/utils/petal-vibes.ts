// 💅🏻 A-VIBES · her look, made Petal's own (lily, dec 24: the 0.14.3 update moved her titles, her greys and her
// picture; she fitted them back live in the console that night)
//
// a look is the face Petal writes in (her whole message, her name line too, and Lily's field), its two weights (thin
// normal, strong bold: the contrast is part of her identity work), her picture's size, the whisper's ink in the empty
// field, and the voice it may carry. her saved looks live in her account (ui.petalVibes), so the phone follows the PC.
// the first look is the theme's own defaults (tokens.css: Josefin Sans 300/700, her picture at 32, the whisper in white
// at 0.7): with nothing saved, nothing changes until she opens 💗 → vibes.
//
//  · fonts are a drop-in list (static/petal/fonts/fonts.json): name, file, its real weight range, where a new look
//    starts · her weights stop at the font's own range (Josefin Sans is 100–700: a "900" draws as 700)
//  · a look whose font isn't in the list falls back to Inter, and says so quietly
//  · the whisper must always read apart from her typing: its strength stops at 0.7 when its ink is as light as her
//    typing (true white), higher only for an ink that is darker
//  · a look's voice is her own voice pick (Settings → Audio), written the way that tab writes it: every way her voice
//    speaks reads it there (chosenVoice), nothing new between the page and the voice
//  · v2 (A-VIBES-b, lily dec 24: 15 px strained her eye while she typed; she fitted her PC field live at 18): sizes
//    per device inside each look, {pc, phone} (a phone is a coarse pointer, as hush and the keyboard decide) · her
//    field its own face, size and weight · Petal's replies and her bubbles their own sizes · 13–24 px by 1, lines
//    at 1.625 of each size · the inks of Petal's replies and of her bubbles (true white first), never one too dark to
//    read on her ground · a v1 look reads whole and gains the defaults
//  · A-VIBES-c (lily dec 24: she took her field's font row for the look's): Petal's replies and her bubbles each have
//    a face of their own too, per device, like her field: null is the look's (where every one of them starts), so a
//    look saved before reads whole, each part still in the look's face · v stays 2 (the new fields are additive)
//  · A-VIBES-d (lily dec 25: her bubbles were drawn at a fixed 400 while Petal wore the look's 300, so her words read
//    thicker than Petal's at every size, and nothing could tune it): Petal's replies and her bubbles each have a
//    weight of their own too, per device · null is the look's normal (so one change of the look's normal moves every
//    part that follows it) · a number is the part's own, inside its face's range · bold stays at the look's bold ·
//    read without loss: Petal starts as the look's (as she always was), her bubbles at 400 (their old fixed weight),
//    so nothing changes until she taps · v stays 2 (additive again)
//  · A-SKIN (lily dec 29: "Petal Josefin for her words, Inter for Petal's", the pairing she wears on claude.ai): the
//    first look is that pairing now (hers at 17, Petal's in Inter at 16 and 400) · a look saved before it meets it once,
//    the one she wears: a part of Petal's that only followed the look's Josefin takes Inter at its normal weight; every
//    size of hers, every face she chose, her other looks and a look in another face stay exactly as she left them ·
//    `pair` in her account says it was met, so a tap back to the look's own face holds
//  · A-SKIN-b (lily dec 30, of her entries: "not decided yet"): a look says how her entries are drawn too (`entry`): the
//    strand she has, or one of three to try, square · glass · blush · none is chosen for her: a look that says nothing
//    wears the strand, as every look saved before does · v stays 2 (additive again) · the shapes themselves live in the
//    skin (static/petal/woven.css), told by one word on <html> (data-petal-entry)
//  · A-DIARY (lily dec 31: the gradient "mybe too much for the calmer vibe of long discussions", with the quiet violet
//    line of her desktop beside it): two more to try, fine · contour
//  · A-VIBES-e (lily dec 31: the other shapes "cute", but only the strand went with her chat bar): the same word dresses
//    her field and the edit box too (chat.css), so her entries and where she writes read as one whichever she picks ·
//    nothing new is saved for it
//
// this file holds the pure pieces (tested in petal-regression/unit/vibes.test.ts) · petal-vibes-live.ts wears them

export const VIBES_V = 2;

export type FontEntry = {
	name: string;
	file: string;
	italic?: string;
	min: number;
	max: number;
	normal: number;
	bold: number;
	licence?: string;
};
export type Whisper = { ink: string; strength: number };
export type Device = 'pc' | 'phone';
/** her field: its face (null: the look's own), its size and weight · Petal's replies and her bubbles: their faces
 *  (null: the look's own, A-VIBES-c), sizes and weights (null: the look's normal, A-VIBES-d) */
export type DeviceSizes = {
	field: { font: string | null; size: number; weight: number };
	say: { font: string | null; size: number; weight: number | null };
	her: { font: string | null; size: number; weight: number | null };
};
/** the parts of her chat a device sizes: her field, Petal's replies, her bubbles */
export type Part = 'field' | 'say' | 'her';
export const PARTS: Part[] = ['field', 'say', 'her'];
export type Sizes = Record<Device, DeviceSizes>;
export type Inks = { say: string; her: string };
/** how her entries are drawn (A-SKIN-b · A-DIARY), and her field with them (A-VIBES-e): the strand she has, and five to
 *  choose from (woven.css draws the entries, chat.css the field) */
export const ENTRIES = ['strand', 'fine', 'contour', 'square', 'glass', 'blush'] as const;
export type Entry = (typeof ENTRIES)[number];
export const ENTRY: Entry = 'strand'; // worn until she chooses one
export const entryOf = (x: unknown): Entry => (ENTRIES.includes(x as Entry) ? (x as Entry) : ENTRY);
export type Look = {
	id: string;
	name: string;
	font: string;
	normal: number;
	bold: number;
	pic: number;
	whisper: Whisper;
	voice: string | null;
	sizes: Sizes;
	inks: Inks;
	entry: Entry;
};
export type Vibes = { v: typeof VIBES_V; on: string; looks: Look[]; pair?: number };

export const FALLBACK_FONT = 'Inter';
/** the pairing (A-SKIN): the face of her words, the face of Petal's · `pair` in her saved looks: she has met it */
export const PAIR = 1;
export const PAIR_HER = 'Petal Josefin';
export const PAIR_SAY = 'Inter';
export const PIC_MIN = 24;
export const PIC_MAX = 40;
export const PIC_STEP = 2;
export const WEIGHT_STEP = 50;
export const STRENGTH_STEP = 0.05;
export const STRENGTH_MIN = 0.2;
export const TYPING_INK = '#ffffff'; // her typing, in true white (tokens.css --petal-white)
export const FIELD_L = 0.17; // the field's dark ground, its lightness (oklab), so a darker ink may come closer
export const LOOKS_MAX = 12;
export const NAME_MAX = 40;
export const DEVICES: Device[] = ['pc', 'phone'];
export const SIZE_MIN = 13;
export const SIZE_MAX = 24;
export const SIZE_STEP = 1;
export const LINE = 1.625; // each size's line (leading-relaxed): her bubbles', her field's, Petal's replies'
/** the lightest ground her words sit on (her bubbles, the glass): an ink must read on it */
export const GROUND = '#1d1726';
/** an ink reads on her ground at 7:1 at least (the enhanced line for reading, kind to her eyes) */
export const INK_MIN_CONTRAST = 7;

/** the manifest's own lines, used whenever the manifest can't be read (they must agree with fonts.json) */
export const SHIPPED_FONTS: FontEntry[] = [
	{
		name: 'Josefin Sans',
		file: 'JosefinSans-Variable.ttf',
		italic: 'JosefinSans-Italic-Variable.ttf',
		min: 100,
		max: 700,
		normal: 300,
		bold: 700,
		licence: 'JosefinSans-OFL.txt'
	},
	{ name: 'Inter', file: '/assets/fonts/Inter-Variable.ttf', min: 100, max: 900, normal: 400, bold: 700 },
	// 🌙 Orchestrator stitch (dec 24): Josefin with her ~ lowered to the line of + and = (OFL: renamed, never "Josefin Sans")
	{
		name: 'Petal Josefin',
		file: 'PetalJosefin-Variable.ttf',
		italic: 'PetalJosefin-Italic-Variable.ttf',
		min: 100,
		max: 700,
		normal: 300,
		bold: 700,
		licence: 'PetalJosefin-OFL.txt'
	}
];

/** her bubbles' weight before they had one of their own (tokens.css --petal-her-weight): where a saved look starts */
export const HER_WEIGHT = 400;

/** her sizes on first boot (tokens.css carries the same numbers) · the pairing she wears on claude.ai (A-SKIN): her
 *  words in the look's face at 17, Petal's in Inter at 16 and its own 400 · her field bigger than her words: her eye */
export const DEFAULT_SIZES: Sizes = {
	pc: {
		field: { font: null, size: 18, weight: 400 },
		say: { font: PAIR_SAY, size: 16, weight: 400 },
		her: { font: null, size: 17, weight: HER_WEIGHT }
	},
	phone: {
		field: { font: null, size: 20, weight: 400 },
		say: { font: PAIR_SAY, size: 16, weight: 400 },
		her: { font: null, size: 17, weight: HER_WEIGHT }
	}
};
/** where a saved look's missing parts read (one saved before A-VIBES-b, -c or -d): what the page drew then, so nothing
 *  she saved moves because a first look did · Petal's weight the look's normal (null), her bubbles' their old 400 */
export const SAVED_SIZES: Sizes = {
	pc: {
		field: { font: null, size: 18, weight: 400 },
		say: { font: null, size: 15, weight: null },
		her: { font: null, size: 15, weight: HER_WEIGHT }
	},
	phone: {
		field: { font: null, size: 20, weight: 400 },
		say: { font: null, size: 16, weight: null },
		her: { font: null, size: 16, weight: HER_WEIGHT }
	}
};
export const SAVED_FONT = 'Josefin Sans'; // and the face a saved look that names none was drawn in
export const DEFAULT_INKS: Inks = { say: '#ffffff', her: '#ffffff' };
const copySizes = (from: Sizes): Sizes => JSON.parse(JSON.stringify(from));
const freshSizes = (): Sizes => copySizes(DEFAULT_SIZES);

/** the first look: the theme's own defaults (tokens.css) */
export const DEFAULT_LOOK: Look = {
	id: 'petal',
	name: 'Petal',
	font: PAIR_HER,
	normal: 300,
	bold: 700,
	pic: 32,
	whisper: { ink: '#ffffff', strength: 0.7 },
	voice: null,
	sizes: freshSizes(),
	inks: { ...DEFAULT_INKS },
	entry: ENTRY
};

/** a few inks for the whisper, one tap each (any colour is welcome too) */
export const WHISPER_INKS = ['#ffffff', '#f3dcec', '#d9b8ff', '#ff9fd2', '#b8a7c9'];
/** a few inks for her words and Petal's, one tap each, every one readable on her ground (any colour is welcome too) */
export const WORD_INKS = ['#ffffff', '#ffeef7', '#f3dcec', '#e9d5ff', '#ffd1e8', '#d9b8ff'];

const num = (x: unknown): number | null => (typeof x === 'number' && Number.isFinite(x) ? x : null);
const str = (x: unknown, max = 200): string | null =>
	typeof x === 'string' && x.trim() && x.trim().length <= max ? x.trim() : null;

/** the manifest read whole: a bad line is dropped (named in `dropped`), the first line of a name wins */
export function parseManifest(raw: unknown): { fonts: FontEntry[]; dropped: string[] } {
	const list = (raw as { fonts?: unknown } | null)?.fonts;
	const fonts: FontEntry[] = [];
	const dropped: string[] = [];
	if (!Array.isArray(list)) return { fonts, dropped: ['no fonts list'] };
	for (const [i, it] of list.entries()) {
		const o = (it && typeof it === 'object' ? it : {}) as Record<string, unknown>;
		const name = str(o.name, 80);
		const file = str(o.file, 300);
		const min = num(o.min);
		const max = num(o.max);
		if (!name || !file || min === null || max === null || min < 1 || max > 1000 || min > max) {
			dropped.push(name ?? `line ${i + 1}`);
			continue;
		}
		if (/^(?:[a-z]+:)?\/\//i.test(file) || /^(?:[a-z]+:)?\/\//i.test(String(o.italic ?? ''))) {
			dropped.push(`${name} (self-hosted only)`); // never a font service: a file beside the list, or a path from the root
			continue;
		}
		if (fonts.some((f) => f.name.toLowerCase() === name.toLowerCase())) {
			dropped.push(`${name} (twice)`);
			continue;
		}
		const inRange = (w: number | null, d: number) => Math.min(max, Math.max(min, Math.round(w ?? d)));
		fonts.push({
			name,
			file,
			...(str(o.italic, 300) ? { italic: str(o.italic, 300) as string } : {}),
			min,
			max,
			normal: inRange(num(o.normal), 400),
			bold: inRange(num(o.bold), max),
			...(str(o.licence, 300) ? { licence: str(o.licence, 300) as string } : {})
		});
	}
	return { fonts, dropped };
}

export const fontOf = (fonts: FontEntry[], name: string | null | undefined): FontEntry | null =>
	(name && fonts.find((f) => f.name.toLowerCase() === name.toLowerCase())) || null;

/** where a font is served from: a file beside the list, or a path from the site's root */
export const fontUrl = (file: string, base = '/static/petal/fonts/'): string =>
	file.startsWith('/') ? file : base + file.replace(/^\.?\//, '');

/** the range her weights may move in: the font's own, or Inter's when her font isn't here */
export const rangeOf = (fonts: FontEntry[], name: string | null | undefined): [number, number] => {
	const f = fontOf(fonts, name) ?? fontOf(fonts, FALLBACK_FONT) ?? SHIPPED_FONTS[1];
	return [f.min, f.max];
};

export const clampWeight = (w: number, [min, max]: [number, number]): number =>
	Math.min(max, Math.max(min, Math.round(Number.isFinite(w) ? w : 400)));

export const clampPic = (n: number): number => {
	const v = Number.isFinite(n) ? n : DEFAULT_LOOK.pic;
	return Math.min(PIC_MAX, Math.max(PIC_MIN, Math.round(v)));
};

const HEX = /^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i;
export const inkOf = (x: unknown): string | null => {
	const s = typeof x === 'string' ? x.trim().toLowerCase() : '';
	if (!HEX.test(s)) return null;
	return s.length === 4 ? `#${s[1]}${s[1]}${s[2]}${s[2]}${s[3]}${s[3]}` : s;
};

/** an ink's lightness, oklab L (0 black … 1 white) */
export function lightnessOf(hex: string): number {
	const h = inkOf(hex) ?? '#ffffff';
	const lin = (i: number) => {
		const c = parseInt(h.slice(i, i + 2), 16) / 255;
		return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
	};
	const [r, g, b] = [lin(1), lin(3), lin(5)];
	const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
	const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
	const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
	return 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s;
}

/** how strong the whisper may be: it keeps the distance white at 0.7 keeps from her typing, so an ink as light as
 *  her typing stops at 0.7 and a darker ink may come closer to full (never past 1) */
export function whisperCap(ink: string, typing = TYPING_INK): number {
	const li = lightnessOf(ink);
	const lt = lightnessOf(typing);
	if (li <= FIELD_L + 0.02) return 1;
	const cap = (0.7 * (lt - FIELD_L)) / (li - FIELD_L);
	return Math.round(Math.min(1, Math.max(STRENGTH_MIN, cap)) * 100) / 100;
}

export const clampStrength = (s: number, ink: string): number => {
	const v = Number.isFinite(s) ? s : DEFAULT_LOOK.whisper.strength;
	return Math.round(Math.min(whisperCap(ink), Math.max(STRENGTH_MIN, v)) * 100) / 100;
};

/** how an ink reads on her ground: the contrast of the two (1 … 21) */
export function contrastOf(ink: string, ground = GROUND): number {
	const lum = (hex: string) => {
		const h = inkOf(hex) ?? '#ffffff';
		const lin = (i: number) => {
			const c = parseInt(h.slice(i, i + 2), 16) / 255;
			return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
		};
		return 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
	};
	const [a, b] = [lum(ink), lum(ground)].sort((x, y) => y - x);
	return Math.round(((a + 0.05) / (b + 0.05)) * 100) / 100;
}

/** an ink her words can wear: light enough to read on her dark ground (a dark one is refused) */
export const readableInk = (ink: unknown): boolean => {
	const h = inkOf(ink);
	return !!h && contrastOf(h) >= INK_MIN_CONTRAST;
};

export const clampSize = (n: number, fallback = 15): number => {
	const v = Number.isFinite(n) ? n : fallback;
	return Math.min(SIZE_MAX, Math.max(SIZE_MIN, Math.round(v)));
};
export const stepSize = (n: number, dir: 1 | -1): number => clampSize(n + dir * SIZE_STEP);

/** this device by her pointer: a coarse one is the phone (as hush and petal-keyboard decide) */
export const deviceOf = (coarse: boolean): Device => (coarse ? 'phone' : 'pc');

/** her field's face: its own, or the look's when it follows the look */
export const fieldFaceOf = (look: Pick<Look, 'font'>, d: Pick<DeviceSizes, 'field'>): string => d.field.font ?? look.font;
/** any part's face on a device (her field, Petal's replies, her bubbles): its own, or the look's when it follows it */
export const faceOf = (look: Pick<Look, 'font'>, d: Partial<DeviceSizes>, part: Part): string => d[part]?.font ?? look.font;

/** Petal's replies or her bubbles follow the look's normal on this device (their weight is null) · her field always
 *  holds a number of its own */
export const followsNormal = (d: Partial<DeviceSizes>, part: Part): boolean =>
	part !== 'field' && (d[part] as { weight?: number | null } | undefined)?.weight == null;

/** any part's weight on a device, as the page draws it: its own number, or the look's normal when it follows it,
 *  always inside that part's face's range (a look's 800 in Inter reads 700 where a part wears Josefin) */
export const weightOf = (look: Pick<Look, 'font' | 'normal'>, d: Partial<DeviceSizes>, part: Part, fonts: FontEntry[]): number => {
	const own = (d[part] as { weight?: number | null } | undefined)?.weight;
	return clampWeight(typeof own === 'number' ? own : look.normal, rangeOf(fonts, faceOf(look, d, part)));
};

/** her sizes as she saved them, made whole (each device, each part): a v1 look gains the defaults · a part's weight
 *  (A-VIBES-d): a number is kept inside its face's range, null is the look's normal, none saved is the part's start
 *  (Petal the look's, her bubbles 400) */
export function sanitizeSizes(raw: unknown, fonts: FontEntry[], lookFont: string): Sizes {
	const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
	const out = copySizes(SAVED_SIZES);
	const obj = (x: unknown) => (x && typeof x === 'object' ? x : {}) as Record<string, unknown>;
	for (const d of DEVICES) {
		const def = SAVED_SIZES[d];
		const dv = obj(o[d]);
		const f = obj(dv.field);
		const font = str(f.font, 80);
		const range = rangeOf(fonts, font ?? lookFont);
		const part = (p: 'say' | 'her') => {
			const r = obj(dv[p]);
			const face = str(r.font, 80);
			const w = r.weight === null ? null : num(r.weight) ?? def[p].weight;
			return {
				font: face,
				size: clampSize(num(r.size) ?? def[p].size, def[p].size),
				weight: w === null ? null : clampWeight(w, rangeOf(fonts, face ?? lookFont))
			};
		};
		out[d] = {
			field: { font, size: clampSize(num(f.size) ?? def.field.size, def.field.size), weight: clampWeight(num(f.weight) ?? def.field.weight, range) },
			say: part('say'),
			her: part('her')
		};
	}
	return out;
}

/** her two inks, readable or the true white they started as */
export function sanitizeInks(raw: unknown): Inks {
	const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
	const ink = (x: unknown, d: string) => (readableInk(x) ? (inkOf(x) as string) : d);
	return { say: ink(o.say, DEFAULT_INKS.say), her: ink(o.her, DEFAULT_INKS.her) };
}

const idOf = (x: unknown): string | null => {
	const s = typeof x === 'string' ? x.trim() : '';
	return /^[a-z0-9-]{1,40}$/i.test(s) ? s : null;
};

/** one look as she saved it, made whole and kept inside its font's range */
export function sanitizeLook(raw: unknown, fonts: FontEntry[], fallbackId = 'look'): Look {
	const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
	const font = str(o.font, 80) ?? SAVED_FONT;
	const range = rangeOf(fonts, font);
	const w = (o.whisper && typeof o.whisper === 'object' ? o.whisper : {}) as Record<string, unknown>;
	const ink = inkOf(w.ink) ?? DEFAULT_LOOK.whisper.ink;
	return {
		id: idOf(o.id) ?? fallbackId,
		name: (str(o.name, NAME_MAX) ?? DEFAULT_LOOK.name).slice(0, NAME_MAX),
		font,
		normal: clampWeight(num(o.normal) ?? DEFAULT_LOOK.normal, range),
		bold: clampWeight(num(o.bold) ?? range[1], range),
		pic: clampPic(num(o.pic) ?? DEFAULT_LOOK.pic),
		whisper: { ink, strength: clampStrength(num(w.strength) ?? DEFAULT_LOOK.whisper.strength, ink) },
		voice: str(o.voice, 200),
		sizes: sanitizeSizes(o.sizes, fonts, font),
		inks: sanitizeInks(o.inks),
		entry: entryOf(o.entry)
	};
}

const JOSEFINS = ['josefin sans', PAIR_HER.toLowerCase()];
/** a look saved before the pairing, meeting it (A-SKIN): only a look in Josefin, and only what followed it. Petal's part
 *  on each device takes Inter at its normal weight, its size kept; the look's own face becomes Petal Josefin (the same
 *  drawing, her ~ lowered), so her words and her field, which follow it, keep their size and weight */
export function pairLook(look: Look, fonts: FontEntry[]): Look {
	if (!JOSEFINS.includes(look.font.toLowerCase())) return look; // a look in a face of its own keeps it whole
	const inter = fontOf(fonts, PAIR_SAY) ?? SHIPPED_FONTS[1];
	const sizes = copySizes(look.sizes);
	for (const d of DEVICES)
		if (sizes[d].say.font === null) sizes[d].say = { ...sizes[d].say, font: inter.name, weight: inter.normal };
	return { ...look, font: fontOf(fonts, PAIR_HER)?.name ?? look.font, sizes };
}

/** her saved looks (ui.petalVibes), or the first look alone when she saved none */
export function vibesOf(settings: unknown, fonts: FontEntry[] = SHIPPED_FONTS): Vibes {
	const raw = (settings as Record<string, unknown> | null | undefined)?.petalVibes as Record<string, unknown> | undefined;
	const list = Array.isArray(raw?.looks) ? raw.looks : [];
	const looks: Look[] = [];
	for (const [i, it] of list.slice(0, LOOKS_MAX).entries()) {
		const look = sanitizeLook(it, fonts, `look-${i + 1}`);
		if (looks.some((l) => l.id === look.id)) look.id = `${look.id}-${i + 1}`;
		looks.push(look);
	}
	const mine = looks.length > 0;
	if (!mine) looks.push(firstLook());
	const said = idOf(raw?.on);
	const on = said && looks.some((l) => l.id === said) ? said : looks[0].id;
	if (mine && raw?.pair !== PAIR) {
		const i = looks.findIndex((l) => l.id === on);
		looks[i] = pairLook(looks[i], fonts); // the look she wears meets the pairing, once (her next save says so)
	}
	return { v: VIBES_V, on, looks, pair: PAIR };
}

/** a fresh copy of the first look (nothing shared with the constant) */
export const firstLook = (): Look => ({ ...DEFAULT_LOOK, whisper: { ...DEFAULT_LOOK.whisper }, sizes: freshSizes(), inks: { ...DEFAULT_INKS } });

export const saved = (settings: unknown): boolean => {
	const raw = (settings as Record<string, unknown> | null | undefined)?.petalVibes as Record<string, unknown> | undefined;
	return Array.isArray(raw?.looks) && raw.looks.length > 0;
};

export const currentLook = (v: Vibes): Look => v.looks.find((l) => l.id === v.on) ?? v.looks[0];

const freshId = (v: Vibes): string => {
	for (let i = v.looks.length + 1; ; i++) if (!v.looks.some((l) => l.id === `look-${i}`)) return `look-${i}`;
};
const freshName = (v: Vibes): string => {
	for (let i = v.looks.length + 1; ; i++) if (!v.looks.some((l) => l.name === `look ${i}`)) return `look ${i}`;
};

/** a new look: a copy of the one she wears, worn at once (one tap) */
export function addLook(v: Vibes, name?: string): Vibes {
	if (v.looks.length >= LOOKS_MAX) return v;
	const from = currentLook(v);
	const look: Look = {
		...from,
		whisper: { ...from.whisper },
		sizes: JSON.parse(JSON.stringify(from.sizes)),
		inks: { ...from.inks },
		id: freshId(v),
		name: (str(name, NAME_MAX) ?? freshName(v)).slice(0, NAME_MAX)
	};
	return { ...v, on: look.id, looks: [...v.looks, look] };
}

export const switchLook = (v: Vibes, id: string): Vibes => (v.looks.some((l) => l.id === id) ? { ...v, on: id } : v);

export function renameLook(v: Vibes, id: string, name: string): Vibes {
	const n = str(name, NAME_MAX);
	if (!n) return v;
	return { ...v, looks: v.looks.map((l) => (l.id === id ? { ...l, name: n } : l)) };
}

/** a look let go (never the last one) · the one before it is worn if it was the one she wore */
export function removeLook(v: Vibes, id: string): Vibes {
	if (v.looks.length <= 1 || !v.looks.some((l) => l.id === id)) return v;
	const i = v.looks.findIndex((l) => l.id === id);
	const looks = v.looks.filter((l) => l.id !== id);
	return { ...v, looks, on: v.on === id ? looks[Math.max(0, i - 1)].id : v.on };
}

/** the look she wears, changed (and kept inside its font's range, its whisper inside its cap) */
export function patchLook(v: Vibes, patch: Partial<Omit<Look, 'id' | 'whisper'>> & { whisper?: Partial<Whisper> }, fonts: FontEntry[]): Vibes {
	const cur = currentLook(v);
	const next: Record<string, unknown> = { ...cur, ...patch, whisper: { ...cur.whisper, ...(patch.whisper ?? {}) } };
	if (patch.font && patch.font !== cur.font) {
		// a new face starts where the list says a look in it starts (her weights were tuned to the old one's eye)
		const f = fontOf(fonts, patch.font);
		if (f && patch.normal === undefined) next.normal = f.normal;
		if (f && patch.bold === undefined) next.bold = f.bold;
	}
	const look = sanitizeLook(next, fonts, cur.id);
	return { ...v, looks: v.looks.map((l) => (l.id === cur.id ? look : l)) };
}

/** her sizes on one device changed (her field's face, size, weight · Petal's face, size and weight · hers), kept
 *  inside their ranges · a face of null follows the look's again, a weight of null the look's normal */
export function patchSizes(
	v: Vibes,
	d: Device,
	patch: { field?: Partial<DeviceSizes['field']>; say?: Partial<DeviceSizes['say']>; her?: Partial<DeviceSizes['her']> },
	fonts: FontEntry[]
): Vibes {
	const cur = currentLook(v);
	const sizes: Sizes = JSON.parse(JSON.stringify(cur.sizes));
	sizes[d] = {
		field: { ...sizes[d].field, ...(patch.field ?? {}) },
		say: { ...sizes[d].say, ...(patch.say ?? {}) },
		her: { ...sizes[d].her, ...(patch.her ?? {}) }
	};
	return patchLook(v, { sizes }, fonts);
}

/** an ink for Petal's words or hers · one too dark to read on her ground is refused (her looks stay as they were) */
export function patchInk(v: Vibes, which: keyof Inks, ink: string, fonts: FontEntry[]): { v: Vibes; refused: boolean } {
	const h = inkOf(ink);
	if (!h || !readableInk(h)) return { v, refused: true };
	return { v: patchLook(v, { inks: { ...currentLook(v).inks, [which]: h } }, fonts), refused: false };
}

/** one step of a stepper: weights by 50, her picture by 2, the whisper by 0.05 · always inside the range */
export const stepWeight = (w: number, dir: 1 | -1, range: [number, number]): number =>
	clampWeight(dir > 0 ? Math.floor(w / WEIGHT_STEP) * WEIGHT_STEP + WEIGHT_STEP : Math.ceil(w / WEIGHT_STEP) * WEIGHT_STEP - WEIGHT_STEP, range);
export const stepPic = (n: number, dir: 1 | -1): number => clampPic(n + dir * PIC_STEP);
export const stepStrength = (s: number, dir: 1 | -1, ink: string): number =>
	clampStrength(Math.round((s + dir * STRENGTH_STEP) * 100) / 100, ink);

/** her voice pick, written the way Settings → Audio writes it (the rest of her audio settings kept) */
export function voicePatch(settings: unknown, voice: string, defaultVoice: string | null | undefined): { audio: Record<string, unknown> } {
	const audio = ((settings as Record<string, unknown> | null)?.audio ?? {}) as Record<string, unknown>;
	const tts = (audio.tts && typeof audio.tts === 'object' ? audio.tts : {}) as Record<string, unknown>;
	return { audio: { ...audio, tts: { ...tts, voice, defaultVoice: defaultVoice ?? '' } } };
}

/** the custom properties a look writes on <html> (tokens.css maps them under the 🌸 skin) */
export function lookVars(look: Look, fonts: FontEntry[]): Record<string, string> {
	const here = fontOf(fonts, look.font);
	const range = rangeOf(fonts, look.font);
	const face = (here?.name ?? FALLBACK_FONT).replace(/["\\]/g, '');
	return {
		'--petal-look-font': `"${face}"`,
		'--petal-look-w-normal': String(clampWeight(look.normal, range)),
		'--petal-look-w-bold': String(clampWeight(look.bold, range)),
		'--petal-look-pic': `${clampPic(look.pic) / 16}rem`,
		'--petal-look-whisper-ink': inkOf(look.whisper.ink) ?? DEFAULT_LOOK.whisper.ink,
		'--petal-look-whisper': String(clampStrength(look.whisper.strength, look.whisper.ink)),
		'--petal-look-say-ink': readableInk(look.inks?.say) ? (inkOf(look.inks.say) as string) : DEFAULT_INKS.say,
		'--petal-look-her-ink': readableInk(look.inks?.her) ? (inkOf(look.inks.her) as string) : DEFAULT_INKS.her,
		...sizeVars(look, fonts)
	};
}

const rem = (px: number) => `${px / 16}rem`;
/** each device's sizes, as the skin reads them (tokens.css picks this device's by her pointer) · a part that follows
 *  the look writes no face of its own ('' = not set: the look's face) · every part writes the weight it is drawn at
 *  (A-VIBES-d: one that follows the look's normal writes that normal, inside its own face's range, so a step of the
 *  look's normal moves it at once) · her field, Petal's replies, her bubbles */
export function sizeVars(look: Look, fonts: FontEntry[]): Record<string, string> {
	const out: Record<string, string> = {};
	const sizes = look.sizes ?? DEFAULT_SIZES;
	const own = (font: string | null | undefined) =>
		font ? `"${(fontOf(fonts, font)?.name ?? FALLBACK_FONT).replace(/["\\]/g, '')}"` : '';
	for (const d of DEVICES) {
		const ds = sizes[d] ?? DEFAULT_SIZES[d];
		out[`--petal-look-${d}-field-face`] = own(ds.field.font);
		out[`--petal-look-${d}-field-size`] = rem(clampSize(ds.field.size));
		out[`--petal-look-${d}-field-weight`] = String(weightOf(look, ds, 'field', fonts));
		out[`--petal-look-${d}-say-face`] = own(ds.say?.font);
		out[`--petal-look-${d}-say-size`] = rem(clampSize(ds.say.size));
		out[`--petal-look-${d}-say-weight`] = String(weightOf(look, ds, 'say', fonts));
		out[`--petal-look-${d}-her-face`] = own(ds.her?.font);
		out[`--petal-look-${d}-her-size`] = rem(clampSize(ds.her.size));
		out[`--petal-look-${d}-her-weight`] = String(weightOf(look, ds, 'her', fonts));
	}
	return out;
}

/** every face a look wears: its own, and each device's own faces (her field, Petal's replies, her bubbles) */
export const facesOf = (look: Look): string[] => {
	const out = new Set([look.font]);
	for (const d of DEVICES) for (const part of PARTS) {
		const f = look.sizes?.[d]?.[part]?.font;
		if (f) out.add(f);
	}
	return [...out];
};

/** a look's one line in the heart: its name, its face and weights */
export const lookLine = (look: Look, d?: Device): string =>
	`${look.font} ${look.normal}/${look.bold} · ${look.pic}` + (d ? ` · field ${look.sizes?.[d]?.field.size ?? DEFAULT_SIZES[d].field.size}` : '');
