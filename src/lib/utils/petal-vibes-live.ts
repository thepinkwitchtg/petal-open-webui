// 💅🏻 A-VIBES · her look, worn on the page (the pure pieces live in petal-vibes.ts)
//
//  · the look she wears writes its custom properties on <html> (--petal-look-*); the 🌸 skin maps them (tokens.css),
//    so outside the skin nothing moves · with no look saved nothing is written: the skin's defaults are the first look
//  · its face comes from the drop-in list (static/petal/fonts/fonts.json): a font the skin already declares is only
//    loaded, any other is added from its file beside the list · a face that can't be found falls back to Inter (the
//    skin's stack) and the heart says so quietly
//  · her widescreen is mirrored on <html> (data-petal-wide): the skin's picture margin needs her centred column
//  · a look worn says so once (window `petal:look`), so hush places its glass again in the new face (or size: her
//    field's own face and size per device, A-VIBES-b) · Petal's replies and her bubbles wear their own faces too
//    when she chose them (A-VIBES-c), each loaded once like the look's
//  · and their own weights (A-VIBES-d): every part writes the weight it is drawn at (one that follows the look writes
//    the look's normal, inside its own face's range)
//  · and how her entries are drawn (A-SKIN-b), her field with them (A-VIBES-e): one word on <html> (data-petal-entry),
//    nothing for the strand she has
//  · the heart's writes land on this page at once (a live preview) and reach her account a breath later (one save
//    for a run of taps), so the phone follows the PC
//  · nothing here runs at rest: it answers her settings, the list arriving, a face loading

import { get, writable } from 'svelte/store';

import { updateUserSettings } from '$lib/apis/users';
import { config, settings } from '$lib/stores';
import { petalToken } from '$lib/utils/petal-auth';
import {
	currentLook,
	ENTRY,
	facesOf,
	fontOf,
	fontUrl,
	lookVars,
	parseManifest,
	saved,
	SHIPPED_FONTS,
	switchLook,
	vibesOf,
	voicePatch,
	type FontEntry,
	type Vibes
} from '$lib/utils/petal-vibes';

export const MANIFEST_URL = '/static/petal/fonts/fonts.json';
export const LOOK_VARS = [
	'--petal-look-font',
	'--petal-look-w-normal',
	'--petal-look-w-bold',
	'--petal-look-pic',
	'--petal-look-whisper-ink',
	'--petal-look-whisper',
	'--petal-look-say-ink',
	'--petal-look-her-ink',
	...(['pc', 'phone'] as const).flatMap((d) =>
		['field-face', 'field-size', 'field-weight', 'say-face', 'say-size', 'say-weight', 'her-face', 'her-size', 'her-weight'].map(
			(k) => `--petal-look-${d}-${k}`
		)
	)
];

export type FontState = 'ok' | 'missing' | 'loading';
export const vibeFonts = writable<FontEntry[]>(SHIPPED_FONTS);
export const fontState = writable<Record<string, FontState>>({});
export const manifestDropped = writable<string[]>([]);

// ── the drop-in list ──
let manifest: Promise<FontEntry[]> | null = null;
export function loadManifest(again = false): Promise<FontEntry[]> {
	if (manifest && !again) return manifest;
	manifest = fetch(MANIFEST_URL, { cache: 'no-cache' })
		.then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${r.status}`))))
		.then((raw) => {
			const { fonts, dropped } = parseManifest(raw);
			manifestDropped.set(dropped);
			if (fonts.length) vibeFonts.set(fonts);
			return get(vibeFonts);
		})
		.catch(() => get(vibeFonts)); // the shipped lines stand in (the list unreachable: an older skin, a hiccup)
	return manifest;
}

// ── a face, ready to wear ──
const strip = (family: string) => family.replace(/^["']|["']$/g, '').trim().toLowerCase();
const declared = (name: string): boolean => {
	if (typeof document === 'undefined' || !document.fonts) return false;
	const want = name.toLowerCase();
	for (const face of document.fonts) if (strip(face.family) === want) return true;
	return false;
};
const formatOf = (file: string) =>
	/\.woff2$/i.test(file) ? 'woff2' : /\.woff$/i.test(file) ? 'woff' : /\.otf$/i.test(file) ? 'opentype' : 'truetype';
const ready = new Map<string, Promise<boolean>>();

/** the face loaded (declared by the skin, or added from its file) · false when it can't be found */
export function ensureFont(f: FontEntry): Promise<boolean> {
	const key = f.name.toLowerCase();
	const had = ready.get(key);
	if (had) return had;
	if (typeof document === 'undefined' || !document.fonts || typeof FontFace === 'undefined') return Promise.resolve(false);
	fontState.update((s) => ({ ...s, [f.name]: s[f.name] === 'ok' ? 'ok' : 'loading' }));
	const go = (async () => {
		try {
			if (!declared(f.name)) {
				const faces = [new FontFace(f.name, `url("${fontUrl(f.file)}") format("${formatOf(f.file)}")`, { weight: `${f.min} ${f.max}`, style: 'normal', display: 'swap' })];
				if (f.italic)
					faces.push(new FontFace(f.name, `url("${fontUrl(f.italic)}") format("${formatOf(f.italic)}")`, { weight: `${f.min} ${f.max}`, style: 'italic', display: 'swap' }));
				for (const face of faces) document.fonts.add(face);
				await faces[0].load().catch((e) => {
					for (const face of faces) document.fonts.delete(face); // a file that isn't there: the stack falls back clean
					throw e;
				});
				void faces[1]?.load().catch(() => null);
			}
			const got = await document.fonts.load(`${f.normal} 1em "${f.name}"`);
			const ok = got.length > 0;
			fontState.update((s) => ({ ...s, [f.name]: ok ? 'ok' : 'missing' }));
			return ok;
		} catch {
			fontState.update((s) => ({ ...s, [f.name]: 'missing' }));
			ready.delete(key); // asked again next time (her file may arrive with the next --skin)
			return false;
		}
	})();
	ready.set(key, go);
	return go;
}

// ── her look on the page ──
let worn = '';
/** the look her settings hold, worn (her widescreen mirrored too) · cheap when nothing changed */
export function wear(s: unknown): void {
	if (typeof document === 'undefined') return;
	const root = document.documentElement;
	root.toggleAttribute('data-petal-wide', !!(s as Record<string, unknown> | null)?.widescreenMode);
	const fonts = get(vibeFonts);
	if (!saved(s)) {
		if (worn) for (const k of LOOK_VARS) root.style.removeProperty(k);
		root.removeAttribute('data-petal-entry');
		if (worn) window.dispatchEvent(new CustomEvent('petal:look', { detail: { id: null } }));
		worn = '';
		return;
	}
	const look = currentLook(vibesOf(s, fonts));
	const vars = lookVars(look, fonts);
	const key = JSON.stringify([vars, look.entry]);
	if (key === worn) return;
	worn = key;
	if (look.entry === ENTRY) root.removeAttribute('data-petal-entry');
	else root.setAttribute('data-petal-entry', look.entry);
	for (const [k, v] of Object.entries(vars)) {
		if (v) root.style.setProperty(k, v);
		else root.style.removeProperty(k); // not set: the skin's own (a field that follows the look's face)
	}
	// every face this look wears (its own, and each device's own faces: her field, Petal's replies, her bubbles), loaded once
	for (const name of facesOf(look)) {
		const f = fontOf(fonts, name);
		if (f) void ensureFont(f).then(() => window.dispatchEvent(new CustomEvent('petal:look', { detail: { id: look.id } })));
		else fontState.update((st) => ({ ...st, [name]: 'missing' }));
	}
	window.dispatchEvent(new CustomEvent('petal:look', { detail: { id: look.id } }));
}

let started: (() => void) | null = null;
/** once per page (the app's layout): her settings worn as they change, the list read once */
export function startVibes(): () => void {
	if (started) return started;
	const a = settings.subscribe(wear);
	const b = vibeFonts.subscribe(() => {
		worn = '';
		wear(get(settings));
	});
	void loadManifest();
	started = () => {
		a();
		b();
		started = null;
	};
	return started;
}

// ── the heart's writes ──
let pending: Record<string, unknown> = {};
let timer: ReturnType<typeof setTimeout> | null = null;
let saving: Promise<unknown> = Promise.resolve();
export const SAVE_MS = 700;

// one save at a time, in her order: a tap's save never lands under an older one
const flush = () => {
	timer = null;
	saving = saving.then(async () => {
		const ui = pending;
		pending = {};
		if (!Object.keys(ui).length) return;
		await updateUserSettings(petalToken(), { ui }).catch(() => null);
	});
	return saving;
};

/** her looks changed: on this page at once, in her account a breath later (now: at once) */
export function setVibes(v: Vibes, extra: Record<string, unknown> = {}, now = false): void {
	const s = (get(settings) ?? {}) as Record<string, unknown>;
	settings.set({ ...s, petalVibes: v, ...extra } as unknown as Parameters<typeof settings.set>[0]);
	pending = { ...pending, petalVibes: v, ...extra };
	if (timer) clearTimeout(timer);
	timer = setTimeout(flush, now ? 0 : SAVE_MS);
}

/** one tap: the look worn, and the voice it carries becomes her voice pick (as Settings → Audio saves it) */
export function wearLook(v: Vibes, id: string): void {
	const next = switchLook(v, id);
	const look = currentLook(next);
	const cfg = get(config) as { audio?: { tts?: { voice?: string } } } | undefined;
	setVibes(next, look.voice ? voicePatch(get(settings), look.voice, cfg?.audio?.tts?.voice) : {}, true);
}

/** the voice this look carries (null: it leaves her voice as it is) · worn now, so it's her pick at once */
export function carryVoice(v: Vibes, voice: string | null, patch: (v: Vibes) => Vibes): void {
	const next = patch(v);
	const cfg = get(config) as { audio?: { tts?: { voice?: string } } } | undefined;
	setVibes(next, voice ? voicePatch(get(settings), voice, cfg?.audio?.tts?.voice) : {}, true);
}
