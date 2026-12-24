// 🧪 A-VIBES (dec 24) · her look, Petal's own: the drop-in font list (a bad line dropped, never a font service), her
// weights inside the face's real range, her picture 24–40, the whisper's strength stopping at 0.7 while its ink is as
// light as her typing, saved looks made whole (switch · add · rename · let go in one tap), a look's voice written the
// way Settings → Audio writes it, the custom properties a look writes, and the first look = the skin's own defaults
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const V = await import('$lib/utils/petal-vibes');

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');
const manifest = JSON.parse(read('static/static/petal/fonts/fonts.json'));
const fonts = V.parseManifest(manifest).fonts;
const JOSEFIN: [number, number] = [100, 700];
const INTER: [number, number] = [100, 900];

describe('the drop-in font list', () => {
	it('ships Josefin Sans (100–700, normal 300, bold 700) and Inter, and agrees with the shipped lines', () => {
		expect(fonts.map((f) => f.name)).toEqual(['Josefin Sans', 'Inter']);
		const j = V.fontOf(fonts, 'josefin sans');
		expect(j).toMatchObject({ min: 100, max: 700, normal: 300, bold: 700, file: 'JosefinSans-Variable.ttf' });
		expect(fonts).toEqual(V.SHIPPED_FONTS); // the shipped lines stand in for the list exactly
	});
	it('its files and licence are in the fork, beside the list', () => {
		for (const f of ['JosefinSans-Variable.ttf', 'JosefinSans-Italic-Variable.ttf', 'JosefinSans-OFL.txt'])
			expect(readFileSync(new URL(`static/static/petal/fonts/${f}`, FORK)).length).toBeGreaterThan(1000);
		expect(read('static/static/petal/fonts/JosefinSans-OFL.txt')).toContain('SIL Open Font License');
		expect(read('static/assets/fonts/Inter-Variable.ttf').length).toBeGreaterThan(1000);
	});
	it('a new font is one line: a bad line is dropped and named, the rest kept in order', () => {
		const got = V.parseManifest({
			fonts: [
				{ name: 'Jost', file: 'Jost-Variable.ttf', min: 100, max: 900 },
				{ name: 'Broken', file: 'x.ttf', min: 700, max: 100 },
				{ name: 'Far', file: 'https://fonts.example/far.woff2', min: 100, max: 900 },
				{ name: 'jost', file: 'again.ttf', min: 100, max: 900 },
				{ name: 'Nunito', file: 'Nunito.ttf', min: 200, max: 1000, normal: 50, bold: 2000 },
				'nonsense'
			]
		});
		expect(got.fonts.map((f) => f.name)).toEqual(['Jost', 'Nunito']);
		expect(got.fonts[0]).toMatchObject({ normal: 400, bold: 900 }); // where a look in it starts: 400 · its top
		expect(got.fonts[1]).toMatchObject({ normal: 200, bold: 1000 }); // kept inside its own range
		expect(got.dropped).toEqual(['Broken', 'Far (self-hosted only)', 'jost (twice)', 'line 6']);
		expect(V.parseManifest(null).fonts).toEqual([]);
	});
	it('files beside the list, or a path from the root', () => {
		expect(V.fontUrl('JosefinSans-Variable.ttf')).toBe('/static/petal/fonts/JosefinSans-Variable.ttf');
		expect(V.fontUrl('/assets/fonts/Inter-Variable.ttf')).toBe('/assets/fonts/Inter-Variable.ttf');
	});
	it('the skin never fetches a face from a font service', () => {
		for (const f of ['look.css', 'tokens.css', 'surface.css', 'theme.css'])
			expect(read(`static/static/petal/${f}`)).not.toMatch(/(?:url\(|@import)\s*['"]?\s*(?:https?:)?\/\//i);
		expect(read('static/static/petal/fonts/fonts.json')).not.toMatch(/"(?:file|italic)"\s*:\s*"(?:https?:)?\/\//i);
		expect(read('src/lib/utils/petal-vibes-live.ts')).not.toMatch(/https?:\/\//);
	});
});

describe('her weights, her picture, the whisper', () => {
	it('weights stop at the face’s real range (her "900" in Josefin is its 700)', () => {
		expect(V.clampWeight(900, JOSEFIN)).toBe(700);
		expect(V.clampWeight(50, JOSEFIN)).toBe(100);
		expect(V.clampWeight(900, INTER)).toBe(900);
		expect(V.stepWeight(700, 1, JOSEFIN)).toBe(700);
		expect(V.stepWeight(300, 1, JOSEFIN)).toBe(350);
		expect(V.stepWeight(300, -1, JOSEFIN)).toBe(250);
		expect(V.stepWeight(325, -1, JOSEFIN)).toBe(300); // a hand-set weight steps onto the grid
		expect(V.stepWeight(100, -1, JOSEFIN)).toBe(100);
		expect(V.rangeOf(fonts, 'Jost')).toEqual(INTER); // a face that isn't here: Inter's range
	});
	it('her picture 24–40, by 2', () => {
		expect(V.stepPic(32, 1)).toBe(34);
		expect(V.stepPic(40, 1)).toBe(40);
		expect(V.stepPic(24, -1)).toBe(24);
		expect(V.clampPic(99)).toBe(40);
		expect(V.clampPic(Number.NaN)).toBe(32);
	});
	it('the whisper stops at 0.7 while its ink is as light as her typing; a darker ink may come closer', () => {
		expect(V.whisperCap('#ffffff')).toBe(0.7);
		expect(V.whisperCap('#fff')).toBe(0.7);
		expect(V.whisperCap('#f3dcec')).toBeGreaterThan(0.7);
		expect(V.whisperCap('#f3dcec')).toBeLessThan(0.8);
		expect(V.whisperCap('#7a6a86')).toBe(1);
		expect(V.whisperCap('#000000')).toBe(1);
		expect(V.clampStrength(0.85, '#ffffff')).toBe(0.7); // 0.14.3's 0.85 in white reads too close to her typing
		expect(V.stepStrength(0.7, 1, '#ffffff')).toBe(0.7);
		expect(V.stepStrength(0.7, -1, '#ffffff')).toBe(0.65);
		expect(V.stepStrength(0.95, 1, '#7a6a86')).toBe(1);
		expect(V.stepStrength(0.2, -1, '#ffffff')).toBe(0.2);
		expect(V.lightnessOf('#ffffff')).toBeCloseTo(1, 3);
		expect(V.lightnessOf('#000000')).toBeCloseTo(0, 3);
		expect(V.inkOf('#ABC')).toBe('#aabbcc');
		expect(V.inkOf('red')).toBeNull();
	});
});

describe('her saved looks', () => {
	it('nothing saved: the first look alone, the skin’s own defaults', () => {
		const v = V.vibesOf({}, fonts);
		expect(v.looks).toEqual([V.DEFAULT_LOOK]);
		expect(v.on).toBe('petal');
		expect(V.saved({})).toBe(false);
		// the skin's defaults are the first look: tokens.css carries the same numbers after each comma
		const tokens = read('static/static/petal/tokens.css');
		expect(tokens).toContain("--petal-face: var(--petal-look-font, 'Josefin Sans')");
		expect(tokens).toContain('--petal-w-normal: var(--petal-look-w-normal, 300)');
		expect(tokens).toContain('--petal-w-bold: var(--petal-look-w-bold, 700)');
		expect(tokens).toContain(`--petal-pic: var(--petal-look-pic, ${V.DEFAULT_LOOK.pic / 16}rem)`);
		expect(tokens).toContain('--petal-whisper-ink: var(--petal-look-whisper-ink, #fff)');
		expect(tokens).toContain(`--petal-whisper: var(--petal-look-whisper, ${V.DEFAULT_LOOK.whisper.strength})`);
	});
	it('a saved look is made whole and kept inside its face (a hand edit can’t break the page)', () => {
		const v = V.vibesOf(
			{ petalVibes: { v: 1, on: 'prod', looks: [{ id: 'prod', name: '  production  ', font: 'Josefin Sans', normal: 50, bold: 900, pic: 99, whisper: { ink: '#FFF', strength: 0.95 }, voice: ' lantern ' }, { id: 'prod', name: 'twin' }, 'junk'] } },
			fonts
		);
		expect(v.looks[0]).toEqual({ id: 'prod', name: 'production', font: 'Josefin Sans', normal: 100, bold: 700, pic: 40, whisper: { ink: '#ffffff', strength: 0.7 }, voice: 'lantern' });
		expect(v.looks.map((l) => l.id)).toEqual(['prod', 'prod-2', 'look-3']);
		expect(V.currentLook(v).id).toBe('prod');
		expect(V.vibesOf({ petalVibes: { on: 'gone', looks: [{ id: 'a' }] } }, fonts).on).toBe('a');
	});
	it('one tap each: add (a copy, worn at once) · switch · rename · let go (never the last)', () => {
		let v = V.vibesOf({}, fonts);
		v = V.patchLook(v, { normal: 250 }, fonts);
		v = V.addLook(v);
		expect(v.looks).toHaveLength(2);
		expect(V.currentLook(v)).toMatchObject({ id: 'look-2', name: 'look 2', normal: 250 });
		v = V.renameLook(v, 'look-2', 'production days');
		expect(V.currentLook(v).name).toBe('production days');
		expect(V.renameLook(v, 'look-2', '   ')).toBe(v);
		v = V.switchLook(v, 'petal');
		expect(V.currentLook(v).id).toBe('petal');
		expect(V.switchLook(v, 'nope')).toBe(v);
		v = V.switchLook(v, 'look-2');
		v = V.removeLook(v, 'look-2');
		expect(v.looks.map((l) => l.id)).toEqual(['petal']);
		expect(v.on).toBe('petal');
		expect(V.removeLook(v, 'petal')).toBe(v);
	});
	it('a new face starts where the list says (Inter: 400/700), and her weights stay inside it', () => {
		let v = V.vibesOf({}, fonts);
		v = V.patchLook(v, { font: 'Inter' }, fonts);
		expect(V.currentLook(v)).toMatchObject({ font: 'Inter', normal: 400, bold: 700 });
		v = V.patchLook(v, { bold: 900 }, fonts);
		expect(V.currentLook(v).bold).toBe(900);
		v = V.patchLook(v, { font: 'Josefin Sans' }, fonts);
		expect(V.currentLook(v)).toMatchObject({ normal: 300, bold: 700 });
		v = V.patchLook(v, { whisper: { ink: '#7a6a86' } }, fonts);
		v = V.patchLook(v, { whisper: { strength: 1 } }, fonts);
		expect(V.currentLook(v).whisper).toEqual({ ink: '#7a6a86', strength: 1 });
		v = V.patchLook(v, { whisper: { ink: '#ffffff' } }, fonts); // white again: its strength comes back to 0.7
		expect(V.currentLook(v).whisper).toEqual({ ink: '#ffffff', strength: 0.7 });
	});
	it('a look whose face isn’t here keeps its name and wears Inter', () => {
		const v = V.vibesOf({ petalVibes: { on: 'j', looks: [{ id: 'j', name: 'jost day', font: 'Jost', normal: 300, bold: 800 }] } }, fonts);
		const look = V.currentLook(v);
		expect(look.font).toBe('Jost');
		expect(look.bold).toBe(800); // Inter's range holds it
		expect(V.lookVars(look, fonts)['--petal-look-font']).toBe('"Inter"');
	});
});

describe('what a look writes', () => {
	it('its custom properties (the skin maps them), clamped once more on the way out', () => {
		const look = { ...V.DEFAULT_LOOK, normal: 250, bold: 900, pic: 36, whisper: { ink: '#d9b8ff', strength: 0.8 } };
		expect(V.lookVars(look, fonts)).toEqual({
			'--petal-look-font': '"Josefin Sans"',
			'--petal-look-w-normal': '250',
			'--petal-look-w-bold': '700',
			'--petal-look-pic': '2.25rem',
			'--petal-look-whisper-ink': '#d9b8ff',
			'--petal-look-whisper': '0.8'
		});
		expect(V.lookLine(V.DEFAULT_LOOK)).toBe('Josefin Sans 300/700 · 32');
	});
	it('a look’s voice is her voice pick, written the way Settings → Audio writes it (the rest kept)', () => {
		const s = { audio: { stt: { engine: 'web' }, tts: { engine: '', voice: 'old', playbackRate: 1.1 } }, other: 1 };
		expect(V.voicePatch(s, 'lantern', 'moth')).toEqual({
			audio: { stt: { engine: 'web' }, tts: { engine: '', voice: 'lantern', playbackRate: 1.1, defaultVoice: 'moth' } }
		});
		expect(V.voicePatch({}, 'lantern', undefined)).toEqual({ audio: { tts: { voice: 'lantern', defaultVoice: '' } } });
	});
	it('the voice it carries reaches her the one way every voice does (chosenVoice reads her pick)', () => {
		const voice = read('src/lib/utils/petal-voice.ts');
		expect(voice).toMatch(/export function pickedVoice\(\)/);
		expect(voice).toMatch(/audio\?\.tts/);
		const live = read('src/lib/utils/petal-vibes-live.ts');
		expect(live).toContain('voicePatch(get(settings), look.voice');
		expect(live).not.toMatch(/audio\/speech|X-Petal-Voice/); // no second path to the voice
	});
});
