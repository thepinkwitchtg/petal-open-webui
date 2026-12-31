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
/** a look saved before, that has met the pairing (A-SKIN): Josefin Sans, every part of it following the look */
const kept = () =>
	V.vibesOf(
		{ petalVibes: { v: 2, pair: 1, on: 'petal', looks: [{ id: 'petal', name: 'Petal', font: 'Josefin Sans', normal: 300, bold: 700, pic: 32, whisper: { ink: '#ffffff', strength: 0.7 }, voice: null }] } },
		fonts
	);
const JOSEFIN: [number, number] = [100, 700];
const INTER: [number, number] = [100, 900];

describe('the drop-in font list', () => {
	it('ships Josefin Sans (100–700, normal 300, bold 700) and Inter, and agrees with the shipped lines', () => {
		expect(fonts.map((f) => f.name)).toEqual(['Josefin Sans', 'Inter', 'Petal Josefin']);
		const j = V.fontOf(fonts, 'josefin sans');
		expect(j).toMatchObject({ min: 100, max: 700, normal: 300, bold: 700, file: 'JosefinSans-Variable.ttf' });
		expect(fonts).toEqual(V.SHIPPED_FONTS); // the shipped lines stand in for the list exactly
	});
	it('its files and licence are in the fork, beside the list', () => {
		for (const f of ['JosefinSans-Variable.ttf', 'JosefinSans-Italic-Variable.ttf', 'JosefinSans-OFL.txt'])
			expect(readFileSync(new URL(`static/static/petal/fonts/${f}`, FORK)).length).toBeGreaterThan(1000);
		expect(read('static/static/petal/fonts/JosefinSans-OFL.txt')).toContain('SIL Open Font License');
		// Petal Josefin: her ~ lowered, renamed as the OFL asks (its family names say Petal Josefin; credit kept)
		for (const f of ['PetalJosefin-Variable.ttf', 'PetalJosefin-Italic-Variable.ttf'])
			expect(readFileSync(new URL(`static/static/petal/fonts/${f}`, FORK)).length).toBeGreaterThan(1000);
		expect(read('static/static/petal/fonts/PetalJosefin-OFL.txt')).toContain('Modified Version');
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
		for (const f of ['look.css', 'tokens.css', 'surface.css', 'theme.css', 'woven.css', 'chat.css'])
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
		expect(tokens).toContain("--petal-face: var(--petal-look-font, 'Petal Josefin')");
		expect(V.DEFAULT_LOOK.font).toBe('Petal Josefin');
		for (const f of ['Petal Josefin', 'Josefin Sans']) expect(read('static/static/petal/look.css')).toContain(`font-family: '${f}';`); // the skin draws it with nothing saved
		expect(tokens).toContain('--petal-w-normal: var(--petal-look-w-normal, 300)');
		expect(tokens).toContain('--petal-w-bold: var(--petal-look-w-bold, 700)');
		expect(tokens).toContain(`--petal-pic: var(--petal-look-pic, ${V.DEFAULT_LOOK.pic / 16}rem)`);
		expect(tokens).toContain('--petal-whisper-ink: var(--petal-look-whisper-ink, #fff)');
		expect(tokens).toContain(`--petal-whisper: var(--petal-look-whisper, ${V.DEFAULT_LOOK.whisper.strength})`);
	});
	it('a saved look is made whole and kept inside its face (a hand edit can’t break the page)', () => {
		const v = V.vibesOf(
			{ petalVibes: { v: 1, pair: 1, on: 'prod', looks: [{ id: 'prod', name: '  production  ', font: 'Josefin Sans', normal: 50, bold: 900, pic: 99, whisper: { ink: '#FFF', strength: 0.95 }, voice: ' lantern ' }, { id: 'prod', name: 'twin' }, 'junk'] } },
			fonts
		);
		expect(v.looks[0]).toEqual({ id: 'prod', name: 'production', font: 'Josefin Sans', normal: 100, bold: 700, pic: 40, whisper: { ink: '#ffffff', strength: 0.7 }, voice: 'lantern', sizes: V.SAVED_SIZES, inks: V.DEFAULT_INKS, entry: V.ENTRY });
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
			'--petal-look-font': '"Petal Josefin"',
			'--petal-look-w-normal': '250',
			'--petal-look-w-bold': '700',
			'--petal-look-pic': '2.25rem',
			'--petal-look-whisper-ink': '#d9b8ff',
			'--petal-look-whisper': '0.8',
			'--petal-look-say-ink': '#ffffff',
			'--petal-look-her-ink': '#ffffff',
			'--petal-look-pc-field-face': '',
			'--petal-look-pc-field-size': '1.125rem',
			'--petal-look-pc-field-weight': '400',
			'--petal-look-pc-say-face': '"Inter"', // A-SKIN · the pairing: Petal's words in Inter, hers in the look's face
			'--petal-look-pc-say-size': '1rem',
			'--petal-look-pc-say-weight': '400',
			'--petal-look-pc-her-face': '',
			'--petal-look-pc-her-size': '1.0625rem',
			'--petal-look-pc-her-weight': '400', // her bubbles' old 400
			'--petal-look-phone-field-face': '',
			'--petal-look-phone-field-size': '1.25rem',
			'--petal-look-phone-field-weight': '400',
			'--petal-look-phone-say-face': '"Inter"',
			'--petal-look-phone-say-size': '1rem',
			'--petal-look-phone-say-weight': '400',
			'--petal-look-phone-her-face': '',
			'--petal-look-phone-her-size': '1.0625rem',
			'--petal-look-phone-her-weight': '400'
		});
		expect(V.lookLine(V.DEFAULT_LOOK)).toBe('Petal Josefin 300/700 · 32');
		expect(V.lookLine(V.DEFAULT_LOOK, 'phone')).toBe('Petal Josefin 300/700 · 32 · field 20');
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

// 🧪 A-VIBES-b (dec 24) · her sizes per device (her field 18 on a computer, 20 on a phone: 15 strained her eye), each
// part its own (her field · Petal's replies · her bubbles), 13–24 by 1, lines at 1.625 · her field its own face and
// weight · the inks of Petal's words and hers, a dark one refused · a v1 look read whole, gaining the defaults
describe('her sizes, per device', () => {
	it('the defaults: her field 18 (a phone 20), Petal in Inter at 16 · 400, hers at 17 · a saved look’s gaps read as they were drawn', () => {
		expect(V.VIBES_V).toBe(2);
		expect(V.DEFAULT_SIZES).toEqual({
			pc: { field: { font: null, size: 18, weight: 400 }, say: { font: 'Inter', size: 16, weight: 400 }, her: { font: null, size: 17, weight: 400 } },
			phone: { field: { font: null, size: 20, weight: 400 }, say: { font: 'Inter', size: 16, weight: 400 }, her: { font: null, size: 17, weight: 400 } }
		});
		expect(V.SAVED_SIZES).toEqual({
			pc: { field: { font: null, size: 18, weight: 400 }, say: { font: null, size: 15, weight: null }, her: { font: null, size: 15, weight: 400 } },
			phone: { field: { font: null, size: 20, weight: 400 }, say: { font: null, size: 16, weight: null }, her: { font: null, size: 16, weight: 400 } }
		});
		expect(V.LINE).toBe(1.625);
		expect([V.SIZE_MIN, V.SIZE_MAX, V.SIZE_STEP]).toEqual([13, 24, 1]);
		// the skin carries the same numbers: a computer's in html.petal, a phone's under a coarse pointer
		const tokens = read('static/static/petal/tokens.css');
		expect(tokens).toContain('--petal-field-size: var(--petal-look-pc-field-size, 1.125rem)');
		expect(tokens).toContain('--petal-say-size: var(--petal-look-pc-say-size, 1rem)');
		expect(tokens).toContain('--petal-her-size: var(--petal-look-pc-her-size, 1.0625rem)');
		expect(tokens).toContain('--petal-field-weight: var(--petal-look-pc-field-weight, 400)');
		const phone = tokens.slice(tokens.indexOf('@media (pointer: coarse)'));
		expect(phone).toContain('--petal-field-size: var(--petal-look-phone-field-size, 1.25rem)');
		expect(phone).toContain('--petal-say-size: var(--petal-look-phone-say-size, 1rem)');
		expect(phone).toContain('--petal-her-size: var(--petal-look-phone-her-size, 1.0625rem)');
		expect(tokens).toContain('--petal-her-line: 1.625');
		// her bubbles and her field no longer share one size token
		const look = read('static/static/petal/look.css');
		const field = look.slice(look.indexOf("html.petal :is(#chat-input, [id^='chat-tab-input-']) {"));
		expect(field.slice(0, 200)).toContain('font-size: var(--petal-field-size)');
		expect(look).toContain('font-size: var(--petal-her-size) !important');
		expect(look).toContain('font-size: var(--petal-say-size) !important');
	});
	it('this device by her pointer, as hush and the keyboard decide', () => {
		expect(V.deviceOf(true)).toBe('phone');
		expect(V.deviceOf(false)).toBe('pc');
		for (const f of ['static/static/petal/hush.js', 'src/lib/utils/petal-keyboard.ts'])
			expect(read(f)).toContain('(pointer: coarse)');
	});
	it('steps of 1 px between 13 and 24', () => {
		expect(V.stepSize(18, 1)).toBe(19);
		expect(V.stepSize(24, 1)).toBe(24);
		expect(V.stepSize(13, -1)).toBe(13);
		expect(V.clampSize(30)).toBe(24);
		expect(V.clampSize(Number.NaN, 18)).toBe(18);
	});
	it('one device changed, the other kept · her field’s weight stays inside its own face’s range', () => {
		let v = kept();
		v = V.patchSizes(v, 'pc', { field: { size: 19 } }, fonts);
		v = V.patchSizes(v, 'phone', { say: { size: 17 }, her: { size: 18 } }, fonts);
		let look = V.currentLook(v);
		expect(look.sizes.pc).toEqual({ field: { font: null, size: 19, weight: 400 }, say: { font: null, size: 15, weight: null }, her: { font: null, size: 15, weight: 400 } });
		expect(look.sizes.phone).toEqual({ field: { font: null, size: 20, weight: 400 }, say: { font: null, size: 17, weight: null }, her: { font: null, size: 18, weight: 400 } });
		v = V.patchSizes(v, 'pc', { field: { font: 'Inter', weight: 900 } }, fonts);
		look = V.currentLook(v);
		expect(look.sizes.pc.field).toEqual({ font: 'Inter', size: 19, weight: 900 }); // Inter's range reaches 900
		v = V.patchSizes(v, 'pc', { field: { font: 'Josefin Sans' } }, fonts);
		expect(V.currentLook(v).sizes.pc.field.weight).toBe(700); // back in Josefin: its top is 700
		v = V.patchSizes(v, 'pc', { field: { size: 99 } }, fonts);
		expect(V.currentLook(v).sizes.pc.field.size).toBe(24);
		expect(V.fieldFaceOf(V.currentLook(v), V.currentLook(v).sizes.pc)).toBe('Josefin Sans');
		expect(V.fieldFaceOf(V.currentLook(v), V.currentLook(v).sizes.phone)).toBe(V.currentLook(v).font); // follows the look
	});
	it('a look’s field face writes its own property, a field that follows the look writes none', () => {
		let v = V.patchSizes(V.vibesOf({}, fonts), 'phone', { field: { font: 'Inter', size: 22 } }, fonts);
		const vars = V.lookVars(V.currentLook(v), fonts);
		expect(vars['--petal-look-phone-field-face']).toBe('"Inter"');
		expect(vars['--petal-look-phone-field-size']).toBe('1.375rem');
		expect(vars['--petal-look-pc-field-face']).toBe('');
		v = V.patchSizes(v, 'phone', { field: { font: 'Jost' } }, fonts); // a face that isn't here: Inter in its place
		expect(V.lookVars(V.currentLook(v), fonts)['--petal-look-phone-field-face']).toBe('"Inter"');
	});
	it('a new look copies her sizes and inks (nothing shared with the one before)', () => {
		let v = V.patchSizes(V.vibesOf({}, fonts), 'pc', { say: { size: 17 } }, fonts);
		v = V.addLook(v);
		v = V.patchSizes(v, 'pc', { say: { size: 21 } }, fonts);
		expect(v.looks.map((l) => l.sizes.pc.say.size)).toEqual([17, 21]);
		expect(V.DEFAULT_SIZES.pc.say.size).toBe(16);
		expect(V.DEFAULT_LOOK.sizes.pc.say.size).toBe(16);
	});
});

describe('the inks of her words and Petal’s', () => {
	it('true white first, every offered ink readable on her ground', () => {
		expect(V.DEFAULT_INKS).toEqual({ say: '#ffffff', her: '#ffffff' });
		for (const ink of V.WORD_INKS) expect(V.readableInk(ink)).toBe(true);
		expect(V.contrastOf('#ffffff')).toBeGreaterThan(15);
		const tokens = read('static/static/petal/tokens.css');
		expect(tokens).toContain('--petal-say-ink: var(--petal-look-say-ink, var(--petal-white))');
		expect(tokens).toContain('--petal-her-ink: var(--petal-look-her-ink, var(--petal-white))');
	});
	it('a dark ink is refused, so her words stay readable (her looks stay as they were)', () => {
		const v = V.vibesOf({}, fonts);
		for (const dark of ['#7c3aed', '#8a7a99', '#3b2a4a', '#000000', 'not-a-colour']) {
			const out = V.patchInk(v, 'her', dark, fonts);
			expect(out.refused).toBe(true);
			expect(out.v).toBe(v);
		}
		expect(V.contrastOf('#8a7a99')).toBeLessThan(V.INK_MIN_CONTRAST);
		const ok = V.patchInk(v, 'say', '#FFD1E8', fonts);
		expect(ok.refused).toBe(false);
		expect(V.currentLook(ok.v).inks).toEqual({ say: '#ffd1e8', her: '#ffffff' });
		expect(V.lookVars(V.currentLook(ok.v), fonts)['--petal-look-say-ink']).toBe('#ffd1e8');
	});
	it('a dark ink saved by hand reads as true white', () => {
		const v = V.vibesOf({ petalVibes: { v: 2, on: 'a', looks: [{ id: 'a', inks: { say: '#101010', her: '#e9d5ff' } }] } }, fonts);
		expect(V.currentLook(v).inks).toEqual({ say: '#ffffff', her: '#e9d5ff' });
	});
});

describe('ui.petalVibes v1 → v2', () => {
	it('a v1 look reads whole and gains the defaults (nothing of hers lost)', () => {
		const v1 = {
			v: 1,
			on: 'prod',
			looks: [
				{ id: 'petal', name: 'Petal', font: 'Josefin Sans', normal: 300, bold: 700, pic: 32, whisper: { ink: '#ffffff', strength: 0.7 }, voice: null },
				{ id: 'prod', name: 'production days', font: 'Inter', normal: 450, bold: 800, pic: 36, whisper: { ink: '#b8a7c9', strength: 0.95 }, voice: 'lantern' }
			]
		};
		const v = V.vibesOf({ petalVibes: v1 }, fonts);
		expect(v.v).toBe(2);
		expect(v.on).toBe('prod');
		const prod = V.currentLook(v);
		expect(prod).toEqual({ ...v1.looks[1], sizes: V.SAVED_SIZES, inks: V.DEFAULT_INKS, entry: V.ENTRY });
		expect(v.looks[0]).toEqual({ ...v1.looks[0], sizes: V.SAVED_SIZES, inks: V.DEFAULT_INKS, entry: V.ENTRY });
		// a change written back is v2, her v1 fields as she had them
		const next = V.patchSizes(v, 'pc', { her: { size: 16 } }, fonts);
		expect(next.v).toBe(2);
		expect({ ...V.currentLook(next), sizes: undefined }).toEqual({ ...prod, sizes: undefined });
	});
});

// 🧪 A-VIBES-c (dec 24) · a font row inside Petal and inside her bubbles (me), each starting as the look's, like her
// field: their faces per device, the properties they write (none while they follow the look), the skin mapping them
// (each part its own face, its stack unchanged), every face a look wears loaded · her saved looks read whole
describe('Petal’s face and her bubbles’ face, per device', () => {
	it('each starts as the look’s (null), and the skin maps each part’s own face, the look’s face behind it', () => {
		for (const d of V.DEVICES) {
			expect(V.SAVED_SIZES[d].say.font).toBeNull();
			expect(V.SAVED_SIZES[d].her.font).toBeNull();
			expect([V.DEFAULT_SIZES[d].say.font, V.DEFAULT_SIZES[d].her.font]).toEqual(['Inter', null]); // the first look: the pairing
		}
		expect(V.PARTS).toEqual(['field', 'say', 'her']);
		const tokens = read('static/static/petal/tokens.css');
		expect(tokens).toContain("--petal-say-face: var(--petal-look-pc-say-face, var(--petal-look-font, 'Inter'))"); // no look worn: Inter
		expect(tokens).toContain('--petal-her-face: var(--petal-look-pc-her-face, var(--petal-face))');
		const phone = tokens.slice(tokens.indexOf('@media (pointer: coarse)'));
		expect(phone).toContain("--petal-say-face: var(--petal-look-phone-say-face, var(--petal-look-font, 'Inter'))");
		expect(phone).toContain('--petal-her-face: var(--petal-look-phone-her-face, var(--petal-face))');
		const look = read('static/static/petal/look.css');
		const say = look.slice(look.indexOf('html.petal [data-petal-say],'));
		expect(say.slice(0, 600)).toContain('font-family: var(--petal-say-face, var(--petal-face))');
		const her = look.slice(look.indexOf('html.petal :is(.chat-user .markdown-prose, [data-petal-her-words]),'));
		expect(her.slice(0, 600)).toContain('font-family: var(--petal-her-face, var(--petal-face))');
		// each keeps the stack (Inter, then emoji): a face not here falls back clean, an emoji stays an emoji
		expect(say.slice(0, 600)).toContain("'Inter', var(--font-emoji), sans-serif !important");
		expect(her.slice(0, 600)).toContain("'Inter', var(--font-emoji), sans-serif !important");
	});
	it('a face of its own for Petal on one device, for her bubbles on the other · back to the look’s in one tap', () => {
		let v = kept();
		v = V.patchSizes(v, 'pc', { say: { font: 'Inter' } }, fonts);
		v = V.patchSizes(v, 'phone', { her: { font: 'Petal Josefin' } }, fonts);
		let look = V.currentLook(v);
		expect(look.sizes.pc.say).toEqual({ font: 'Inter', size: 15, weight: null });
		expect(look.sizes.pc.her).toEqual({ font: null, size: 15, weight: 400 });
		expect(look.sizes.phone.her).toEqual({ font: 'Petal Josefin', size: 16, weight: 400 });
		expect(look.sizes.phone.say).toEqual({ font: null, size: 16, weight: null });
		expect(V.faceOf(look, look.sizes.pc, 'say')).toBe('Inter');
		expect(V.faceOf(look, look.sizes.pc, 'her')).toBe('Josefin Sans'); // the look's
		expect(V.faceOf(look, look.sizes.phone, 'her')).toBe('Petal Josefin');
		expect(V.faceOf(look, look.sizes.phone, 'field')).toBe('Josefin Sans');
		const vars = V.lookVars(look, fonts);
		expect(vars['--petal-look-pc-say-face']).toBe('"Inter"');
		expect(vars['--petal-look-pc-her-face']).toBe('');
		expect(vars['--petal-look-phone-her-face']).toBe('"Petal Josefin"');
		expect(vars['--petal-look-phone-say-face']).toBe('');
		expect(V.facesOf(look).sort()).toEqual(['Inter', 'Josefin Sans', 'Petal Josefin']);
		// sizes and faces move apart: a size step keeps the face, a face keeps the size
		v = V.patchSizes(v, 'pc', { say: { size: 17 } }, fonts);
		expect(V.currentLook(v).sizes.pc.say).toEqual({ font: 'Inter', size: 17, weight: null });
		v = V.patchSizes(v, 'pc', { say: { font: null } }, fonts);
		look = V.currentLook(v);
		expect(look.sizes.pc.say).toEqual({ font: null, size: 17, weight: null });
		expect(V.lookVars(look, fonts)['--petal-look-pc-say-face']).toBe('');
		// the look's own face moves every part that follows it, never one that wears its own
		v = V.patchLook(v, { font: 'Inter' }, fonts);
		look = V.currentLook(v);
		expect(V.faceOf(look, look.sizes.pc, 'say')).toBe('Inter');
		expect(V.faceOf(look, look.sizes.phone, 'her')).toBe('Petal Josefin');
	});
	it('a face that isn’t here keeps its name and wears Inter · a hand edit can’t break the page', () => {
		const v = V.vibesOf({ petalVibes: { v: 2, on: 'a', looks: [{ id: 'a', sizes: { pc: { say: { font: 'Jost', size: 16 }, her: { font: 42, size: 'big' } } } }] } }, fonts);
		const look = V.currentLook(v);
		expect(look.sizes.pc.say).toEqual({ font: 'Jost', size: 16, weight: null });
		expect(look.sizes.pc.her).toEqual({ font: null, size: 15, weight: 400 });
		expect(V.lookVars(look, fonts)['--petal-look-pc-say-face']).toBe('"Inter"');
	});
	it('every face a look wears is loaded on the page, and every property it writes is one the page can clear', () => {
		const live = read('src/lib/utils/petal-vibes-live.ts');
		expect(live).toContain('for (const name of facesOf(look))');
		for (const k of ['say-face', 'her-face', 'say-weight', 'her-weight']) expect(live).toContain(`'${k}'`);
		const keys = Object.keys(V.lookVars(V.DEFAULT_LOOK, fonts));
		const listed = [
			'--petal-look-font', '--petal-look-w-normal', '--petal-look-w-bold', '--petal-look-pic', '--petal-look-whisper-ink',
			'--petal-look-whisper', '--petal-look-say-ink', '--petal-look-her-ink',
			...V.DEVICES.flatMap((d) =>
				['field-face', 'field-size', 'field-weight', 'say-face', 'say-size', 'say-weight', 'her-face', 'her-size', 'her-weight'].map(
					(k) => `--petal-look-${d}-${k}`
				)
			)
		];
		expect(keys.sort()).toEqual([...listed].sort());
	});
	it('her saved looks read whole: one saved before (v2 without these fields) keeps every part in the look’s face', () => {
		const before = {
			v: 2,
			pair: 1, // the pairing met (its own tests below): what is read here is what she saved
			on: 'b',
			looks: [
				{
					id: 'b', name: 'before', font: 'Petal Josefin', normal: 300, bold: 700, pic: 34, whisper: { ink: '#ffffff', strength: 0.7 }, voice: null,
					sizes: {
						pc: { field: { font: 'Inter', size: 19, weight: 500 }, say: { size: 16 }, her: { size: 17 } },
						phone: { field: { font: null, size: 21, weight: 400 }, say: { size: 16 }, her: { size: 16 } }
					},
					inks: { say: '#ffd1e8', her: '#ffffff' }
				}
			]
		};
		const v = V.vibesOf({ petalVibes: before }, fonts);
		const look = V.currentLook(v);
		expect(v.v).toBe(2);
		expect(look.sizes).toEqual({
			pc: { field: { font: 'Inter', size: 19, weight: 500 }, say: { font: null, size: 16, weight: null }, her: { font: null, size: 17, weight: 400 } },
			phone: { field: { font: null, size: 21, weight: 400 }, say: { font: null, size: 16, weight: null }, her: { font: null, size: 16, weight: 400 } }
		});
		expect({ ...look, sizes: undefined }).toEqual({ ...before.looks[0], sizes: undefined, entry: V.ENTRY });
		const vars = V.lookVars(look, fonts);
		for (const d of V.DEVICES) for (const k of ['say-face', 'her-face']) expect(vars[`--petal-look-${d}-${k}`]).toBe('');
		expect(vars['--petal-look-font']).toBe('"Petal Josefin"');
	});
});

// 🧪 A-VIBES-d (dec 25) · a weight for each voice: Petal's replies and her bubbles each their own weight per device
// (her bubbles were drawn at a fixed 400 while Petal wore the look's 300, so her words read thicker at every size) ·
// null is the look's normal (one step of it moves every part that follows it), a number the part's own, inside its
// face's range · Petal starts as the look's, her bubbles at their old 400 · bold stays the look's · read without loss
describe('a weight for each voice, per device', () => {
	const look0 = (v: ReturnType<typeof V.vibesOf>) => V.currentLook(v);
	it('starts: Petal the look’s normal (null), her bubbles their old 400 · the skin maps both, bold the look’s', () => {
		expect(V.HER_WEIGHT).toBe(400);
		for (const d of V.DEVICES) {
			expect(V.SAVED_SIZES[d].say.weight).toBeNull();
			expect(V.SAVED_SIZES[d].her.weight).toBe(400);
			expect(V.followsNormal(V.SAVED_SIZES[d], 'say')).toBe(true);
			expect(V.followsNormal(V.SAVED_SIZES[d], 'her')).toBe(false);
			expect(V.followsNormal(V.SAVED_SIZES[d], 'field')).toBe(false); // her field always holds its own number
			expect(V.weightOf(V.DEFAULT_LOOK, V.SAVED_SIZES[d], 'say', fonts)).toBe(300);
			expect(V.weightOf(V.DEFAULT_LOOK, V.SAVED_SIZES[d], 'her', fonts)).toBe(400);
			expect(V.weightOf(V.DEFAULT_LOOK, V.DEFAULT_SIZES[d], 'say', fonts)).toBe(400); // the first look: Inter's own normal
		}
		const tokens = read('static/static/petal/tokens.css');
		expect(tokens).toContain('--petal-say-weight: var(--petal-look-pc-say-weight, 400)');
		expect(tokens).toContain('--petal-her-weight: var(--petal-look-pc-her-weight, 400)');
		expect(tokens).not.toMatch(/--petal-her-weight:\s*400;/); // no fixed weight left for her bubbles
		const phone = tokens.slice(tokens.indexOf('@media (pointer: coarse)'));
		expect(phone).toContain('--petal-say-weight: var(--petal-look-phone-say-weight, 400)');
		expect(phone).toContain('--petal-her-weight: var(--petal-look-phone-her-weight, 400)');
		const look = read('static/static/petal/look.css');
		const say = look.slice(look.indexOf('html.petal [data-petal-say] [data-petal-name-line],'));
		expect(say.slice(0, 500)).toContain('font-weight: var(--petal-say-weight, var(--petal-w-normal))');
		expect(say.slice(0, 900)).toMatch(/:where\(strong, b, h1, h2, h3, h4, h5, h6, th, dt\)[\s\S]*?font-weight: var\(--petal-w-bold\)/);
		const her = look.slice(look.indexOf('html.petal :is(.chat-user .markdown-prose, [data-petal-her-words]) {'));
		expect(her.slice(0, 900)).toContain('font-weight: var(--petal-her-weight);');
		expect(her.slice(0, 1200)).toMatch(/\.chat-user \.markdown-prose :where\(strong, b, h1, h2, h3, h4, h5, h6\) \{\s*font-weight: var\(--petal-w-bold\)/);
	});
	it('her saved looks read without loss: today’s look unchanged (Petal 300 · hers 400), every other field kept', () => {
		const before = {
			v: 2,
			pair: 1,
			on: 'b',
			looks: [
				{
					id: 'b', name: 'before', font: 'Petal Josefin', normal: 300, bold: 700, pic: 34, whisper: { ink: '#ffffff', strength: 0.7 }, voice: null,
					sizes: {
						pc: { field: { font: null, size: 18, weight: 400 }, say: { font: null, size: 15 }, her: { font: 'Inter', size: 15 } },
						phone: { field: { font: null, size: 20, weight: 400 }, say: { font: 'Inter', size: 16 }, her: { font: null, size: 16 } }
					},
					inks: { say: '#ffffff', her: '#ffffff' }
				}
			]
		};
		const look = look0(V.vibesOf({ petalVibes: before }, fonts));
		for (const d of V.DEVICES) {
			expect(look.sizes[d].say.weight).toBeNull();
			expect(look.sizes[d].her.weight).toBe(400);
			const b = before.looks[0].sizes[d];
			expect(look.sizes[d].field).toEqual(b.field);
			expect([look.sizes[d].say.font, look.sizes[d].say.size, look.sizes[d].her.font, look.sizes[d].her.size]).toEqual([
				b.say.font, b.say.size, b.her.font, b.her.size
			]);
		}
		expect({ ...look, sizes: undefined }).toEqual({ ...before.looks[0], sizes: undefined, entry: V.ENTRY });
		const vars = V.lookVars(look, fonts);
		for (const d of V.DEVICES) {
			expect(vars[`--petal-look-${d}-say-weight`]).toBe('300'); // the look's normal, as the skin drew it before
			expect(vars[`--petal-look-${d}-her-weight`]).toBe('400'); // her bubbles' old fixed weight
		}
		// a v1 look too (no sizes at all)
		const v1 = look0(V.vibesOf({ petalVibes: { v: 1, on: 'a', looks: [{ id: 'a', font: 'Inter', normal: 450, bold: 800 }] } }, fonts));
		expect(V.lookVars(v1, fonts)['--petal-look-pc-say-weight']).toBe('450');
		expect(V.lookVars(v1, fonts)['--petal-look-phone-her-weight']).toBe('400');
	});
	it('each part’s weight on one device, the other device kept · a step from the look’s gives the part its own', () => {
		let v = kept();
		let look = look0(v);
		// a step from the look's normal (300): the part's own 350, the way the heart's + writes it
		const up = V.stepWeight(V.weightOf(look, look.sizes.pc, 'say', fonts), 1, V.rangeOf(fonts, V.faceOf(look, look.sizes.pc, 'say')));
		expect(up).toBe(350);
		v = V.patchSizes(v, 'pc', { say: { weight: up } }, fonts);
		v = V.patchSizes(v, 'phone', { her: { weight: 350 } }, fonts);
		look = look0(v);
		expect(look.sizes.pc.say).toEqual({ font: null, size: 15, weight: 350 });
		expect(look.sizes.phone.say).toEqual({ font: null, size: 16, weight: null });
		expect(look.sizes.phone.her).toEqual({ font: null, size: 16, weight: 350 });
		expect(look.sizes.pc.her).toEqual({ font: null, size: 15, weight: 400 });
		const vars = V.lookVars(look, fonts);
		expect([vars['--petal-look-pc-say-weight'], vars['--petal-look-phone-say-weight']]).toEqual(['350', '300']);
		expect([vars['--petal-look-pc-her-weight'], vars['--petal-look-phone-her-weight']]).toEqual(['400', '350']);
		// sizes, faces and weights move apart
		v = V.patchSizes(v, 'pc', { say: { size: 18, font: 'Inter' } }, fonts);
		expect(look0(v).sizes.pc.say).toEqual({ font: 'Inter', size: 18, weight: 350 });
		// a step landing on the look's normal stays her number: only the chip follows the look again
		v = V.patchSizes(v, 'pc', { say: { weight: 300 } }, fonts);
		expect(look0(v).sizes.pc.say.weight).toBe(300);
		expect(V.followsNormal(look0(v).sizes.pc, 'say')).toBe(false);
		v = V.patchSizes(v, 'pc', { say: { weight: null } }, fonts);
		expect(look0(v).sizes.pc.say.weight).toBeNull();
		expect(V.followsNormal(look0(v).sizes.pc, 'say')).toBe(true);
	});
	it('the look’s normal moves every part that follows it, never one with its own number', () => {
		let v = V.patchSizes(kept(), 'pc', { her: { weight: null } }, fonts); // her bubbles follow the look on the computer
		v = V.patchSizes(v, 'phone', { say: { weight: 450 } }, fonts); // Petal her own on the phone
		v = V.patchLook(v, { normal: 350 }, fonts);
		const look = look0(v);
		expect(look.normal).toBe(350);
		const vars = V.lookVars(look, fonts);
		expect(vars['--petal-look-pc-say-weight']).toBe('350'); // follows
		expect(vars['--petal-look-pc-her-weight']).toBe('350'); // follows (her chip)
		expect(vars['--petal-look-phone-say-weight']).toBe('450'); // her own
		expect(vars['--petal-look-phone-her-weight']).toBe('400'); // her own (the old 400)
		expect(look.sizes.pc.say.weight).toBeNull();
		expect(look.sizes.pc.her.weight).toBeNull();
	});
	it('clamped to the part’s face range (Josefin 100–700, Inter 100–900), bold untouched', () => {
		let v = kept();
		v = V.patchSizes(v, 'pc', { say: { weight: 900 }, her: { weight: 20 } }, fonts);
		let look = look0(v);
		expect([look.sizes.pc.say.weight, look.sizes.pc.her.weight]).toEqual([700, 100]);
		expect(V.stepWeight(700, 1, V.rangeOf(fonts, V.faceOf(look, look.sizes.pc, 'say')))).toBe(700); // its top
		expect(V.stepWeight(100, -1, V.rangeOf(fonts, V.faceOf(look, look.sizes.pc, 'her')))).toBe(100); // its floor
		// Petal in Inter: up to 900 · back in the look's face (Josefin): 700 again
		v = V.patchSizes(v, 'pc', { say: { font: 'Inter', weight: 900 } }, fonts);
		expect(look0(v).sizes.pc.say).toEqual({ font: 'Inter', size: 15, weight: 900 });
		expect(V.lookVars(look0(v), fonts)['--petal-look-pc-say-weight']).toBe('900');
		v = V.patchSizes(v, 'pc', { say: { font: null } }, fonts);
		expect(look0(v).sizes.pc.say.weight).toBe(700);
		// a part that follows the look reads the look's normal inside its own face: the look in Inter at 800, Petal
		// wearing Josefin reads 700 there, her bubbles in the look's Inter 800
		v = V.patchLook(kept(), { font: 'Inter', normal: 800 }, fonts);
		v = V.patchSizes(v, 'pc', { say: { font: 'Josefin Sans' }, her: { weight: null } }, fonts);
		look = look0(v);
		expect(V.weightOf(look, look.sizes.pc, 'say', fonts)).toBe(700);
		expect(V.weightOf(look, look.sizes.pc, 'her', fonts)).toBe(800);
		expect(V.lookVars(look, fonts)['--petal-look-pc-say-weight']).toBe('700');
		expect(V.lookVars(look, fonts)['--petal-look-w-bold']).toBe('700'); // bold stays the look's (Inter's list bold)
		expect(look.bold).toBe(700);
	});
	it('a hand edit can’t break the page: her null kept (the look’s), anything else reads as the part’s start', () => {
		const v = V.vibesOf({ petalVibes: { v: 2, pair: 1, on: 'a', looks: [{ id: 'a', sizes: {
			pc: { say: { weight: 'heavy' }, her: { weight: null } },
			phone: { say: { weight: Number.NaN }, her: { weight: '500' } }
		} }] } }, fonts);
		const look = look0(v);
		expect(look.sizes.pc.say.weight).toBeNull();
		expect(look.sizes.pc.her.weight).toBeNull(); // she chose the look's for her bubbles: kept
		expect(look.sizes.phone.say.weight).toBeNull();
		expect(look.sizes.phone.her.weight).toBe(400);
		expect(V.weightOf(look, look.sizes.pc, 'her', fonts)).toBe(300);
	});
	it('a new look copies her weights (nothing shared) · the heart writes them where they’re seen', () => {
		let v = V.patchSizes(V.vibesOf({}, fonts), 'pc', { her: { weight: 350 } }, fonts);
		v = V.addLook(v);
		v = V.patchSizes(v, 'pc', { her: { weight: 250 } }, fonts);
		expect(v.looks.map((l) => l.sizes.pc.her.weight)).toEqual([350, 250]);
		expect(V.DEFAULT_SIZES.pc.her.weight).toBe(400);
		const heart = read('src/lib/components/chat/MessageInput/PetalVibes.svelte');
		expect(heart).toContain('data-petal-weight-follow={w.key}');
		expect(heart).toContain('data-petal-step-up={`${w.key}-weight`}');
		expect(heart).toContain('--s-weight: ${sayWeight}');
		expect(heart).toContain('--s-weight: ${herWeight}');
		expect(heart).not.toMatch(/--s-weight: 400/); // no fixed sample weight left
	});
});

// 🧪 A-SKIN (dec 30) · the pairing she wears on claude.ai (dec 29: "Petal Josefin for her words, Inter for Petal's"): the
// first look is that pairing · a look saved before meets it once, the one she wears, and only where it followed the
// look's Josefin: every size, every face she chose, her other looks and a look in another face are left as she left them
describe('the pairing', () => {
	const look = (id: string, font: string, sizes: unknown = undefined) => ({
		id, name: id, font, normal: 300, bold: 700, pic: 34, whisper: { ink: '#ffffff', strength: 0.7 }, voice: null, ...(sizes ? { sizes } : {}), inks: { say: '#ffffff', her: '#ffffff' }
	});
	const hers = {
		pc: { field: { font: null, size: 18, weight: 400 }, say: { font: null, size: 15, weight: null }, her: { font: null, size: 18, weight: 350 } },
		phone: { field: { font: null, size: 20, weight: 400 }, say: { font: null, size: 17, weight: 350 }, her: { font: null, size: 18, weight: 400 } }
	};
	it('the look she wears meets it once: Petal’s words in Inter at 400, everything else as it was', () => {
		const v = V.vibesOf({ petalVibes: { v: 2, on: 'a', looks: [look('a', 'Petal Josefin', hers), look('b', 'Josefin Sans', hers)] } }, fonts);
		const a = V.currentLook(v);
		expect(a.sizes).toEqual({
			pc: { ...hers.pc, say: { font: 'Inter', size: 15, weight: 400 } },
			phone: { ...hers.phone, say: { font: 'Inter', size: 17, weight: 400 } }
		});
		expect({ ...a, sizes: undefined }).toEqual({ ...look('a', 'Petal Josefin'), sizes: undefined, entry: V.ENTRY });
		expect(v.looks[1]).toEqual({ ...look('b', 'Josefin Sans'), sizes: hers, entry: V.ENTRY }); // a look she isn't wearing: untouched
		expect(v.pair).toBe(V.PAIR);
		const vars = V.lookVars(a, fonts);
		expect([vars['--petal-look-pc-say-face'], vars['--petal-look-pc-say-weight'], vars['--petal-look-pc-say-size']]).toEqual(['"Inter"', '400', '0.9375rem']);
		expect([vars['--petal-look-font'], vars['--petal-look-pc-her-face'], vars['--petal-look-pc-her-size']]).toEqual(['"Petal Josefin"', '', '1.125rem']);
	});
	it('a look in Josefin Sans takes the same drawing with her ~ lowered, her sizes and weights kept', () => {
		const a = V.currentLook(V.vibesOf({ petalVibes: { v: 2, on: 'a', looks: [look('a', 'Josefin Sans', hers)] } }, fonts));
		expect([a.font, a.normal, a.bold]).toEqual(['Petal Josefin', 300, 700]);
		expect([a.sizes.pc.her, a.sizes.pc.field]).toEqual([hers.pc.her, hers.pc.field]);
	});
	it('a face she chose stays, on each device by itself · a look in another face keeps itself whole', () => {
		const chose = { pc: { ...hers.pc, say: { font: 'Josefin Sans', size: 16, weight: 350 } }, phone: hers.phone };
		const a = V.currentLook(V.vibesOf({ petalVibes: { v: 2, on: 'a', looks: [look('a', 'Petal Josefin', chose)] } }, fonts));
		expect(a.sizes.pc.say).toEqual({ font: 'Josefin Sans', size: 16, weight: 350 });
		expect(a.sizes.phone.say).toEqual({ font: 'Inter', size: 17, weight: 400 });
		const other = V.currentLook(V.vibesOf({ petalVibes: { v: 2, on: 'c', looks: [look('c', 'Jost', hers)] } }, fonts));
		expect(other).toEqual({ ...look('c', 'Jost'), sizes: hers, entry: V.ENTRY });
	});
	it('met once: a tap back to the look’s own face holds after a reload, and another look she wears later is never touched', () => {
		let v = V.vibesOf({ petalVibes: { v: 2, on: 'a', looks: [look('a', 'Petal Josefin', hers), look('b', 'Petal Josefin', hers)] } }, fonts);
		v = V.patchSizes(v, 'pc', { say: { font: null, weight: null } }, fonts);
		const again = V.vibesOf({ petalVibes: JSON.parse(JSON.stringify(v)) }, fonts);
		expect(V.currentLook(again).sizes.pc.say).toEqual({ font: null, size: 15, weight: null });
		expect(V.currentLook(V.switchLook(again, 'b')).sizes).toEqual(hers);
		expect(V.addLook(v).pair).toBe(V.PAIR); // every change of hers carries it on
	});
	it('nothing saved: the first look is the pairing itself', () => {
		const a = V.currentLook(V.vibesOf({}, fonts));
		expect([V.faceOf(a, a.sizes.pc, 'her'), V.faceOf(a, a.sizes.pc, 'field'), V.faceOf(a, a.sizes.pc, 'say')]).toEqual(['Petal Josefin', 'Petal Josefin', 'Inter']);
		expect(V.facesOf(a).sort()).toEqual(['Inter', 'Petal Josefin']);
	});
});

// 🧪 A-SKIN-b (dec 30) · how her entries are drawn (`entry`): the strand she has, and three to try, none chosen for her ·
// part of a look, so each look keeps its own · a look that says nothing, or something unknown, wears the strand · the
// shapes themselves live in the skin, one for each name here (unit/skin.test.ts)
describe('how her entries are drawn', () => {
	const worn = (v: ReturnType<typeof V.vibesOf>) => V.currentLook(v).entry;
	it('six names, the strand first and the two quiet ones beside it (A-DIARY), and nothing is chosen for her', () => {
		expect([...V.ENTRIES]).toEqual(['strand', 'fine', 'contour', 'square', 'glass', 'blush']);
		expect([V.ENTRY, V.DEFAULT_LOOK.entry, worn(V.vibesOf({}, fonts)), worn(kept())]).toEqual(['strand', 'strand', 'strand', 'strand']);
	});
	it('an unknown one (a hand edit, a shape let go one day) reads as the strand', () => {
		for (const odd of [undefined, null, '', 'neon', 3, {}, 'Square', '__proto__', 'constructor']) expect(V.entryOf(odd), String(odd)).toBe('strand');
		for (const e of V.ENTRIES) expect(V.entryOf(e)).toBe(e);
	});
	it('a tap changes that and nothing else, in the look she wears alone; it survives a reload', () => {
		let v = V.addLook(kept(), 'code');
		v = V.patchLook(v, { entry: 'square' }, fonts);
		expect(v.looks.map((l) => l.entry)).toEqual(['strand', 'square']);
		expect({ ...v.looks[1], entry: 'strand', id: 'petal', name: 'Petal' }).toEqual(v.looks[0]);
		const again = V.vibesOf({ petalVibes: JSON.parse(JSON.stringify(v)) }, fonts);
		expect(again).toEqual(v);
		expect([worn(again), worn(V.switchLook(again, 'petal'))]).toEqual(['square', 'strand']);
		expect(worn(V.patchLook(again, { entry: 'strand' }, fonts))).toBe('strand'); // and back
	});
	it('it goes with the look: a copy keeps it, another part changed leaves it, the pairing leaves it', () => {
		const glass = V.patchLook(kept(), { entry: 'glass' }, fonts);
		expect(worn(V.addLook(glass))).toBe('glass');
		expect(worn(V.patchSizes(glass, 'phone', { her: { size: 19 } }, fonts))).toBe('glass');
		expect(worn(V.patchInk(glass, 'her', '#ffd1e8', fonts).v)).toBe('glass');
		expect(worn(V.vibesOf({ petalVibes: { ...glass, pair: undefined } }, fonts))).toBe('glass');
	});
	it('no property carries it: it is one word on the page, taken off for the strand', () => {
		const vars = V.lookVars({ ...V.DEFAULT_LOOK, entry: 'blush' }, fonts);
		expect(vars).toEqual(V.lookVars(V.DEFAULT_LOOK, fonts));
		const live = read('src/lib/utils/petal-vibes-live.ts');
		expect(live).toContain("if (look.entry === ENTRY) root.removeAttribute('data-petal-entry');");
		expect(live).toContain("else root.setAttribute('data-petal-entry', look.entry);");
		expect(live).toContain('JSON.stringify([vars, look.entry])'); // so a tap on it alone is worn at once
	});
	it('the dial: big chips inside me, each one wearing the shape it names, its words beside it', () => {
		const heart = read('src/lib/components/chat/MessageInput/PetalVibes.svelte');
		expect(heart).toMatch(/\{#if w\.key === 'her'\}[\s\S]*\{#each ENTRIES as shape \(shape\)\}[\s\S]*data-petal-entry-pick=\{shape\}[\s\S]*data-petal-entry-sample=\{shape\}/);
		for (const e of V.ENTRIES) expect(heart).toMatch(new RegExp(`\\b${e}: \\$i18n\\.t\\(`));
		expect(heart).toMatch(/\.pv-phone \.pv-entry-sample \{\s*min-height: 2\.75rem;/); // a thumb's reach
	});
	it('A-VIBES-e: the shape dresses her field too, and a small entry over a small field show the pair, each in her own faces', () => {
		const heart = read('src/lib/components/chat/MessageInput/PetalVibes.svelte');
		expect(heart).toMatch(/data-petal-entry-scene=\{look\.entry\} aria-hidden="true">\s*<p class="pv-scene-her petal-size-sample" style=\{herSample\} data-petal-entry-sample=\{look\.entry\}>[\s\S]*?<p class="pv-scene-field petal-size-sample" style=\{fieldSample\} data-petal-bar-sample=\{look\.entry\}>/);
		for (const label of ["aria-label={$i18n.t('my entries and my field')}", "{$i18n.t('my entries and my field')}</div>"]) expect(heart).toContain(label);
	});
});
