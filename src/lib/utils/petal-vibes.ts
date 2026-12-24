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
//
// this file holds the pure pieces (tested in petal-regression/unit/vibes.test.ts) · petal-vibes-live.ts wears them

export const VIBES_V = 1;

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
export type Look = {
	id: string;
	name: string;
	font: string;
	normal: number;
	bold: number;
	pic: number;
	whisper: Whisper;
	voice: string | null;
};
export type Vibes = { v: typeof VIBES_V; on: string; looks: Look[] };

export const FALLBACK_FONT = 'Inter';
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
	{ name: 'Inter', file: '/assets/fonts/Inter-Variable.ttf', min: 100, max: 900, normal: 400, bold: 700 }
];

/** the first look: the theme's own defaults (tokens.css) */
export const DEFAULT_LOOK: Look = {
	id: 'petal',
	name: 'Petal',
	font: 'Josefin Sans',
	normal: 300,
	bold: 700,
	pic: 32,
	whisper: { ink: '#ffffff', strength: 0.7 },
	voice: null
};

/** a few inks for the whisper, one tap each (any colour is welcome too) */
export const WHISPER_INKS = ['#ffffff', '#f3dcec', '#d9b8ff', '#ff9fd2', '#b8a7c9'];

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

const idOf = (x: unknown): string | null => {
	const s = typeof x === 'string' ? x.trim() : '';
	return /^[a-z0-9-]{1,40}$/i.test(s) ? s : null;
};

/** one look as she saved it, made whole and kept inside its font's range */
export function sanitizeLook(raw: unknown, fonts: FontEntry[], fallbackId = 'look'): Look {
	const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
	const font = str(o.font, 80) ?? DEFAULT_LOOK.font;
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
		voice: str(o.voice, 200)
	};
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
	if (!looks.length) looks.push({ ...DEFAULT_LOOK, whisper: { ...DEFAULT_LOOK.whisper } });
	const on = idOf(raw?.on);
	return { v: VIBES_V, on: on && looks.some((l) => l.id === on) ? on : looks[0].id, looks };
}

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
		'--petal-look-whisper': String(clampStrength(look.whisper.strength, look.whisper.ink))
	};
}

/** a look's one line in the heart: its name, its face and weights */
export const lookLine = (look: Look): string => `${look.font} ${look.normal}/${look.bold} · ${look.pic}`;
