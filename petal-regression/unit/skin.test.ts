// 🧪 A-SKIN (dec 30) · the skin's own laws, read from its files: every rule lives under her theme, no blend, no blur, no
// loop, the seam is one variable (her browser's bar may change it), a highlight never touches the words, both dialects
// covered where the page speaks two, the fonts at home with their licences, and each mark the skin reads is one the page
// really sets · what it looks like is page/skin.py's
import { readdirSync, readFileSync } from 'node:fs';
import postcss, { type Rule } from 'postcss';
import { describe, expect, it } from 'vitest';

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');
const DIR = 'static/static/petal/';
const theme = read(`${DIR}theme.css`);
const imported = [...theme.matchAll(/@import url\('\/static\/petal\/([\w-]+\.css)'\)/g)].map((m) => m[1]);
const sheets = Object.fromEntries(imported.map((f) => [f, postcss.parse(read(DIR + f))]));
const rules = (f: string): Rule[] => {
	const out: Rule[] = [];
	sheets[f].walkRules((r) => {
		if (!(r.parent && r.parent.type === 'atrule' && /keyframes$/.test((r.parent as postcss.AtRule).name))) out.push(r);
	});
	return out;
};
const decls = (f: string): [string, string, string][] => {
	const out: [string, string, string][] = [];
	sheets[f].walkDecls((d) => void out.push([(d.parent as Rule).selector ?? '', d.prop, d.value]));
	return out;
};

describe('the sheets', () => {
	it('theme.css brings them all, woven among them, none forgotten in the folder', () => {
		expect(imported).toContain('woven.css');
		const here = readdirSync(new URL(DIR, FORK)).filter((f) => f.endsWith('.css') && f !== 'theme.css');
		expect([...imported].sort()).toEqual(here.sort());
	});

	it('every rule is under her theme (chat.css also dresses the fork’s own pieces, on every theme): another theme sees none of it', () => {
		for (const f of imported)
			for (const r of rules(f))
				for (const s of r.selectors) {
					const ours = f === 'chat.css' && /\[data-petal-|\.petal-|\.fade-in-token/.test(s); // a mark only the fork sets · upstream's typing fade, let go everywhere since A47
					if (!ours) expect(s, `${f}: ${s}`).toMatch(/^html\.petal(?:[\s.:[]|$)/);
				}
	});
});

describe('light on her 3080', () => {
	it('no blend layer, no blur behind anything', () => {
		for (const f of imported)
			for (const [sel, prop, value] of decls(f)) {
				if (/^mix-blend-mode$|^background-blend-mode$/.test(prop)) expect(value, `${f} ${sel}`).toBe('normal');
				if (/backdrop-filter$/.test(prop)) expect(value, `${f} ${sel}`).toBe('none');
				if (/^(?:-webkit-)?filter$/.test(prop)) expect(value, `${f} ${sel}`).not.toMatch(/blur/);
			}
	});

	it('no loop: what moves, moves once (the old .p-breath helper is the one exception, and nothing wears it)', () => {
		const loops = imported.flatMap((f) => decls(f).filter(([, p, v]) => /^animation/.test(p) && /infinite/.test(v)).map(([s]) => `${f} ${s}`));
		expect(loops).toEqual(['surface.css html.petal .p-breath']);
		expect(decls('woven.css').filter(([, p]) => /^(?:animation|transition|will-change)/.test(p))).toEqual([]);
	});

	it('the room is painted in its own ground: nothing laid over the page', () => {
		for (const f of imported) for (const r of rules(f)) expect(r.selector, f).not.toMatch(/body::(?:before|after)/);
		const room = rules('surface.css').find((r) => r.selector === 'html.petal :is([data-petal-room], .petal-room)');
		expect(room?.toString()).toContain('background-image: var(--room-seam), var(--room-glow-iris), var(--room-glow-rose)');
	});
});

describe('the seam', () => {
	it('her browser’s own numbers, one variable each: a menu’s row, a tooltip, a fine edge (petal-stylus 1.4.0)', () => {
		const of = (name: string) => decls('tokens.css').filter(([, p]) => p === name).map(([, , v]) => v);
		expect(of('--petal-menu-row')).toEqual(['rgb(46 27 66)']);
		expect(of('--petal-tip')).toEqual(['rgb(20 14 31)']);
		expect(of('--petal-fine')).toEqual(['rgb(74 52 92)']);
		for (const v of ['--petal-menu-row', '--petal-tip', '--petal-fine']) expect(decls('surface.css').some(([, , x]) => x.includes(`var(${v})`))).toBe(true);
	});
	it('is one variable, and the window frame wears the same colour', () => {
		const said = imported.flatMap((f) => decls(f).filter(([, , v]) => /rgb\(\s*9[ ,]+7[ ,]+15/.test(v)).map(([, p]) => `${f} ${p}`));
		expect(said).toEqual(['tokens.css --petal-seam', 'tokens.css --petal-menu']);
		expect(decls('surface.css').some(([, p, v]) => p === '--room-seam' && v.includes('var(--petal-seam) 0'))).toBe(true);
		const hex = read('static/static/loader.js').match(/META = '#([0-9a-f]{6})'/)?.[1] ?? '';
		expect([0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16))).toEqual([9, 7, 15]);
	});
});

describe('what she selects', () => {
	it('her best highlight tint, and no colour of its own: the words keep theirs', () => {
		expect(decls('tokens.css').find(([, p]) => p === '--petal-select')?.[2]).toBe('rgb(255 91 247 / 0.54)');
		const hit = rules('surface.css').filter((r) => r.selector.includes('::selection'));
		expect(hit.length).toBeGreaterThanOrEqual(2);
		for (const r of hit) {
			const props = r.nodes.filter((n) => n.type === 'decl').map((n) => [(n as postcss.Declaration).prop, (n as postcss.Declaration).value]);
			expect(props, r.selector).toEqual([['background', 'var(--petal-select)']]);
		}
	});
});

describe('what floats, code, the bar', () => {
	it('one frame for every menu (both dialects, gray and base), every dialog and the fork’s own small sheets', () => {
		const floats = rules('surface.css').find((r) => r.selector.includes('shadow-lg') && r.selector.includes('850'));
		for (const w of ["[class~='dark:bg-base-850']", "[class~='dark:bg-gray-850']", "[class~='shadow-lg']", "[class~='shadow-xl']", ".modal > [class~='shadow-3xl']:not(.petal-room)"])
			expect(floats?.selector).toContain(w);
		expect(floats?.toString()).toMatch(/linear-gradient\(var\(--petal-menu\), var\(--petal-menu\)\) padding-box,\s*var\(--grad-hairline-rest\) border-box/);
		// each of the fork's own is a class its component really draws
		const own: Record<string, string> = {
			prm: 'chat/Messages/PetalRowMore', pom: 'chat/Messages/PetalOrbitMenu', pvr: 'chat/Messages/PetalVoiceReport', pvs: 'petal/PetalVeilSheet',
			'pmk-panel': 'chat/MessageInput/PetalStatusChip', pqn: 'diary/PetalQuickNote'
		};
		for (const [c, f] of Object.entries(own)) {
			expect(floats?.selector.replace(/\s+/g, ' ')).toMatch(new RegExp(`[ (]\\.${c}(?:,| \\))`));
			expect(read(`src/lib/components/${f}.svelte`), f).toMatch(new RegExp(`class="${c}[ "]`));
		}
		expect(read('src/lib/components/common/Modal.svelte')).toMatch(/class="modal [\s\S]*shadow-3xl/);
		expect(read('src/lib/components/common/ConfirmDialog.svelte')).toMatch(/class="modal [\s\S]*shadow-3xl/);
		// the search said its own edge louder than any skin could: only on a light page now
		expect(read('src/lib/components/layout/SearchModal.svelte')).toContain('not-dark:!border-base-100 dark:border-base-850');
	});

	it('the bar, the edit box and a code block are the same frame: a ground, a hairline', () => {
		const bar = rules('chat.css').find((r) => r.selector === 'html.petal :is([data-petal-bar], [data-petal-edit])');
		expect(bar?.toString()).toMatch(/var\(--bar-tint\) padding-box,\s*linear-gradient\(var\(--bar-ground\), var\(--bar-ground\)\) padding-box,\s*var\(--grad-hairline-rest\) border-box/);
		const code = rules('surface.css').find((r) => r.selector === 'html.petal [data-petal-code]');
		expect(code?.toString()).toMatch(/linear-gradient\(var\(--abyss\), var\(--abyss\)\) padding-box,\s*var\(--grad-hairline-rest\) border-box/);
		expect(decls('tokens.css').find(([, p]) => p === '--app-base-1000')?.[2]).toBe('var(--abyss)'); // never pure black
	});

	it('pink is for light, lines and a list’s dots: no word takes it from the new sheet (a list’s numbers are words)', () => {
		const inks = decls('woven.css').filter(([, p]) => p === 'color');
		const dots = inks.filter(([s]) => s.split(',\n').every((x) => x.trim().endsWith('ul > li::marker')));
		expect(dots.map(([, , v]) => v)).toEqual(['var(--candy)', 'var(--whisper)']);
		for (const [s, , v] of inks.filter((x) => !dots.includes(x))) expect(v, s).toMatch(/^(?:inherit|var\(--petal-(?:say|her)-ink\))$/);
	});
});

describe('the fonts', () => {
	it('JetBrains Mono at home, its licence beside it, each letter asked for only when a page draws it', () => {
		const faces: string[] = [];
		sheets['surface.css'].walkAtRules('font-face', (a) => {
			if (/JetBrains Mono/.test(a.toString())) faces.push(a.toString());
		});
		expect(faces.length).toBe(3);
		for (const face of faces) {
			const file = face.match(/url\('\/static\/petal\/fonts\/([\w-]+\.woff2)'\)/)?.[1];
			expect(file).toBeTruthy();
			expect(readFileSync(new URL(`${DIR}fonts/${file}`, FORK)).length).toBeGreaterThan(5000);
			expect(face).toMatch(/unicode-range:/);
			expect(face).toMatch(/font-display: swap/);
		}
		expect(read(`${DIR}fonts/JetBrainsMono-OFL.txt`)).toContain('SIL OPEN FONT LICENSE');
	});
});

describe('every mark the skin reads is one the page sets', () => {
	const where: Record<string, string[]> = {
		'data-petal-room': ['src/routes/(app)/+layout.svelte', 'src/routes/s/[id]/+page.svelte', 'src/routes/auth/+page.svelte'],
		'petal-room': ['src/lib/components/chat/SettingsModal.svelte'],
		'settings-tabs-container': ['src/lib/components/chat/SettingsModal.svelte'],
		'navbar-bg-gradient-to-b': ['src/lib/components/chat/Navbar.svelte'],
		'data-petal-code': ['src/lib/components/chat/Messages/CodeBlock.svelte'],
		'data-petal-her': ['src/lib/components/chat/Messages/UserMessage.svelte'],
		'data-petal-her-words': ['src/lib/components/chat/Messages/UserMessage.svelte'],
		'data-petal-edit': ['src/lib/components/chat/Messages/UserMessage.svelte', 'src/lib/components/chat/Messages/ResponseMessage.svelte'],
		'data-petal-writing': ['src/lib/components/chat/Messages/ResponseMessage.svelte'],
		'data-petal-bar': ['src/lib/components/chat/MessageInput.svelte']
	};
	it.each(Object.entries(where))('%s', (mark, files) => {
		const skin = imported.map((f) => read(DIR + f)).join('\n');
		expect(skin).toContain(mark);
		for (const f of files) expect(read(f), f).toContain(mark);
	});
});
