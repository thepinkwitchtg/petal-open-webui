// 🧪 A-SKIN (dec 30) · the skin's own laws, read from its files: every rule lives under her theme, no blend, no blur, no
// loop, the seam is one variable (her browser's bar may change it), a highlight never touches the words, both dialects
// covered where the page speaks two, the fonts at home with their licences, and each mark the skin reads is one the page
// really sets · what it looks like is page/skin.py's
// A-SKIN-b (dec 30) · no line beside Petal's words, words dissolve at an edge under a still sheet of the room itself, a
// shape in the skin for each name in her look, the open chat a dark tile, the tab's icon the app's own
// A-VIBES-e (dec 31) · each shape of her entries dresses her field too (one set of tokens a shape, the sample in vibes drawn
// by the same rule), the strand's exactly the bar as it was · the dusk's ramp the same at any strength (unit/dusk.test.ts
// has her dials)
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

describe('where words leave the screen (A-SKIN-b)', () => {
	const block = read(`${DIR}surface.css`).split('/* ── where words leave the screen')[1].split('/* the first frame, before the app is here')[0];
	const sheet = postcss.parse(`/* ${block}`);
	const all: [string, string, string][] = [];
	sheet.walkDecls((d) => void all.push([(d.parent as Rule).selector ?? '', d.prop, d.value]));
	const of = (sel: RegExp, prop: string) => all.filter(([s, p]) => sel.test(s) && p === prop).map(([, , v]) => v);

	it('still: a mask that never moves, no motion of any kind, no click taken', () => {
		expect(all.filter(([, p]) => /^(?:animation|transition|will-change|transform|opacity|filter|backdrop-filter)/.test(p))).toEqual([]);
		expect(of(/#chat-pane:has\(.*::before[\s\S]*\+ div:not\(\.absolute\)::before/, 'pointer-events')).toEqual(['none']);
		expect(all.filter(([, p, v]) => /^mask/.test(p) && !/var\(--dusk(?:-in)?\)/.test(v))).toEqual([]);
	});
	it('the sheet is the room’s own ground: the same seam, the same two lights, laid on the window as the room lays them', () => {
		const room = rules('surface.css').find((r) => r.selector === 'html.petal :is([data-petal-room], .petal-room)')!;
		const lights = room.nodes.filter((n) => (n as postcss.Declaration).prop === 'background-image').map((n) => (n as postcss.Declaration).value)[0];
		const base = (room.nodes.find((n) => (n as postcss.Declaration).prop === 'background-color') as postcss.Declaration).value;
		for (const sel of [/^html\.petal #chat-pane:has\(> :is/, /^html\.petal #navbar-bg-gradient-to-b$/]) {
			expect(of(sel, 'background')).toEqual([`${lights}, ${base}`]);
			expect(of(sel, 'background-attachment')).toEqual(['fixed']);
		}
		// the list wears one more, its own deepening: the sheet at its foot wears it too
		expect(decls('surface.css').filter(([, p, v]) => p === 'background-image' && v === 'var(--room-list)').length).toBe(1);
		expect(of(/^html\.petal #sidebar \.sidebar-bg-gradient-to-t$/, 'background')[0]).toBe('var(--room-list), var(--room-seam), var(--room-glow-iris), var(--obsidian)');
	});
	it('the ramp is eased and ends at nothing, whole where the words are cut', () => {
		// each stop as the browser reads it at a strength (k): [where, how much of a letter goes]
		const read = (v: string, k: number) =>
			[...v.matchAll(/(#000|transparent|rgb\(0 0 0 \/ (var\(--dusk-k\)|calc\([^)]*\)\)|calc\([^()]*var\(--dusk-k\)\))\)) (\d+)/g)].map((m) => {
				const a = m[1] === '#000' ? 1 : m[1] === 'transparent' ? 0 : Number(new Function(`return ${m[2].replace(/calc/g, '').replace(/var\(--dusk-k\)/g, String(k))}`)());
				return [Number(m[3]), Math.round(a * 10000) / 10000];
			});
		const ramp = of(/#navbar-bg-gradient-to-b/, '--dusk')[0];
		const stops = read(ramp, 1);
		expect(stops.length).toBe(8);
		expect([stops[0], stops.at(-1)]).toEqual([[0, 1], [100, 0]]);
		for (const k of [0, 0.35, 0.6]) expect(read(ramp, k), `at ${k}`).toEqual(stops.map(([at, a]) => [at, Math.round(a * k * 10000) / 10000])); // her strength thins it, never bends it
		for (let i = 1; i < stops.length; i++) {
			expect(stops[i][0]).toBeGreaterThan(stops[i - 1][0]);
			expect(stops[i][1]).toBeLessThan(stops[i - 1][1]);
		}
		const step = (i: number) => (stops[i - 1][1] - stops[i][1]) / (stops[i][0] - stops[i - 1][0]);
		expect(Math.max(step(1), step(stops.length - 1))).toBeLessThan(0.4 * Math.max(...stops.slice(1).map((_, i) => step(i + 1)))); // soft at both ends
		// over a picture of hers the words thin out themselves: the same ramp turned over, stop for stop
		const turned = of(/\.pointer-events-none\.bg-cover\.bg-no-repeat ~ \*/, '--dusk-in')[0];
		for (const k of [1, 0.6, 0]) expect(read(turned, k).map(([at, a]) => [at, Math.round((1 - a) * 10000) / 10000]), `at ${k}`).toEqual(read(ramp, k));
	});
	it('a picture behind the chat: no sheet over it, and the page still draws it where the skin looks', () => {
		const gone = all.filter(([s, p, v]) => s.includes('.pointer-events-none.bg-cover.bg-no-repeat ~ *') && p === 'content' && v === 'none');
		expect(gone.length).toBe(1);
		expect(read('src/lib/components/chat/Chat.svelte')).toMatch(/\{#if backgroundImage\}\s*<div\s+class="pointer-events-none absolute top-0 start-0 w-full h-full bg-cover bg-center bg-no-repeat"\s+style="background-image: url\(\{backgroundImage\}\)"/);
	});
	it('🐌 A-PERF · no rule asks an inline style and then looks further: every style change anywhere would re-style the page', () => {
		// (a tooltip following its button, her voice's sparkles: an inline style changes every frame) · asked of the element
		// itself it's fine (its own style changed anyway), never followed by a combinator (~ + > or a descendant)
		const fans: string[] = [];
		for (const [f, root] of Object.entries(sheets)) // every sheet her skin wears
			root.walkRules((r: Rule) => {
				for (const one of r.selectors) if (/\[style[^\]]*\][^,]*?[\s>+~]\s*\S/.test(one.trim())) fans.push(`${f}: ${one}`);
			});
		expect(Object.keys(sheets).length).toBeGreaterThan(5);
		expect(fans).toEqual([]);
		expect(block).not.toContain("[style*='background-image']");
	});
	it('code thins out under its header only while the header is stuck: at rest its first line keeps every letter', () => {
		const at: string[] = [];
		sheet.walkAtRules('container', (r) => void at.push(r.params));
		expect(at).toEqual(['scroll-state(stuck: top)']);
		expect(of(/\[data-petal-code\] > \.sticky::before$/, 'bottom')).toEqual(['0', '-0.875rem']);
	});
	it('clear air is counted once: the pane’s padding, and a message’s own old margin let go', () => {
		expect(of(/> :is\(\[id='messages-container'\], \[id\^='note-messages-'\]\)$/, 'scroll-padding-block')).toEqual(['calc(var(--dusk-top) + 0.25rem) var(--dusk-foot)']);
		for (const f of ['UserMessage', 'ResponseMessage']) expect(read(`src/lib/components/chat/Messages/${f}.svelte`)).toContain('style="scroll-margin-top: 3rem;"');
		expect(block).toContain("[id^='message-'][style*='scroll-margin-top']");
	});
	it('the pieces of upstream it leans on are there (a rebase that moves one is told here)', () => {
		const chat = read('src/lib/components/chat/Chat.svelte');
		expect(chat).toMatch(/embedded \? `note-messages-\$\{instanceId\}` : 'messages-container'/);
		expect(chat).toMatch(/id="chat-pane"\s+class="flex min-h-0 flex-col flex-auto z-10/);
		expect(chat).toMatch(/class:hidden=\{embeddedCollapsed\}\s+class:px-2=\{embeddedInset\}\s+id=\{messagesContainerId\}/);
		expect(chat).toMatch(/pointer-events-none absolute inset-x-0 bottom-0 z-10/); // a shared chat's own foot, left alone
		expect(read('src/lib/components/chat/Navbar.svelte')).toMatch(/<div class:hidden=\{tabbed\}[^>]*>\s*<div\s+id="navbar-bg-gradient-to-b"/);
		const side = read('src/lib/components/layout/Sidebar.svelte');
		for (const c of ['sidebar-bg-gradient-to-b', 'sidebar-bg-gradient-to-t']) expect(side).toContain(`${c} `);
		const code = read('src/lib/components/chat/Messages/CodeBlock.svelte');
		expect(code).toMatch(/overflow-clip"[\s\S]*data-petal-code/); // it clips its header's reach
		expect(code).toMatch(/class="sticky \{stickyButtonsClassName\}/);
		// A-VIBES-e: the first and last words rest clear of the dusk by the messages' own section
		expect(read('src/lib/components/chat/Messages.svelte')).toMatch(/<section class="w-full" aria-labelledby="chat-conversation">/);
	});
});

describe('her entries (A-SKIN-b)', () => {
	const woven = read(`${DIR}woven.css`);
	it('a shape in the skin for each name in her look, and the dial’s sample drawn by the same rule', async () => {
		const { ENTRIES, ENTRY } = await import('$lib/utils/petal-vibes');
		const drawn = new Set([...woven.matchAll(/html\[data-petal-entry='(\w+)'\] \[data-petal-her\]/g)].map((m) => m[1]));
		expect([...drawn].sort()).toEqual(ENTRIES.filter((e: string) => e !== ENTRY).sort());
		for (const r of rules('woven.css').filter((x) => x.selector.includes('html[data-petal-entry=')))
			expect(r.selector).toMatch(/^html\.petal :is\(html\[data-petal-entry='(\w+)'\] \[data-petal-her\], \[data-petal-entry-sample='\1'\]\)(?:::after)?$/);
		expect(rules('woven.css').filter((r) => /^html\.petal :is\(\[data-petal-her\], \[data-petal-entry-sample\]\)/.test(r.selector)).length).toBe(2); // the strand, under every name
	});
	it('light and line only: no ink, no solid ground, no motion · her words keep their colour', () => {
		for (const [sel, prop, value] of decls('woven.css').filter(([s]) => s.includes('data-petal-entry'))) {
			expect(prop, sel).not.toMatch(/^(?:color|opacity|filter|animation|transition|mix-blend-mode)/);
			if (prop === 'background-color') expect(value, sel).toBe('transparent');
		}
	});
	it('fine and contour (A-DIARY) wear her desktop’s own quiet violet, one colour, over the strand’s light softened', () => {
		for (const name of ['fine', 'contour']) {
			const own = decls('woven.css').filter(([s]) => s.includes(`html[data-petal-entry='${name}'] [data-petal-her]`));
			expect(own.find(([s, p]) => !s.endsWith('::after') && p === 'background-image')?.[2]).toBe('var(--her-soft)');
			const line = own.find(([s, p]) => s.endsWith('::after') && p === 'background')?.[2] ?? '';
			expect([...line.matchAll(/var\((--(?!her-turn)[\w-]+)\)/g)].every((m) => m[1] === '--petal-fine') && line.includes('--petal-fine'), line).toBe(true);
			expect(line).not.toMatch(/candy|iris|oklch|rgb/);
		}
	});
	it('cold pink is three tokens, turned by her dials like every colour here', () => {
		for (const t of ['--frost', '--cold', '--cold-deep']) {
			const v = decls('tokens.css').find(([, p]) => p === t)?.[2] ?? '';
			expect(v, t).toMatch(/^oklch\([\d.]+ calc\([\d.]+ \* var\(--p-chroma\)\) calc\(var\(--p-h-accent\) - \d+\)\)$/);
			expect(woven).toContain(`var(${t})`);
		}
	});
});

describe('where she writes wears her entries’ shape (A-VIBES-e)', () => {
	const bar = rules('chat.css').filter((r) => /data-petal-bar|data-petal-edit|data-petal-entry/.test(r.selector) || (r.selector.startsWith('html.petal,') && /--bar-/.test(r.toString())));
	const sets = bar.filter((r) => r.nodes.some((n) => n.type === 'decl' && n.prop === '--bar-edge'));
	const props = (r: Rule) => Object.fromEntries(r.nodes.filter((n) => n.type === 'decl').map((n) => [(n as postcss.Declaration).prop, (n as postcss.Declaration).value.replace(/\s+/g, ' ')]));
	it('one set of tokens for each name, hers and the sample’s by the same rule · the first set is the strand’s', async () => {
		const { ENTRIES, ENTRY } = await import('$lib/utils/petal-vibes');
		const named = sets.map((r) => r.selectors);
		expect(named[0]).toEqual(['html.petal', 'html.petal [data-petal-bar-sample]']);
		expect(named.slice(1)).toEqual(ENTRIES.filter((e: string) => e !== ENTRY).map((e: string) => [`html.petal[data-petal-entry='${e}']`, `html.petal [data-petal-bar-sample='${e}']`]));
	});
	it('the strand keeps the bar exactly as A-SKIN drew it, corners and all', () => {
		const s = props(sets[0]);
		expect([s['--bar-light'], s['--bar-base'], s['--bar-edge'], s['--bar-edge-near']]).toEqual([
			'var(--bar-tint) padding-box', 'linear-gradient(var(--bar-ground), var(--bar-ground)) padding-box', 'var(--grad-hairline-rest) border-box', 'var(--grad-hairline-near) border-box'
		]);
		expect(s['--bar-light-near']).toBe('var(--bar-light)');
		expect(s['--bar-glow']).toBe('0 0 30px -12px oklch(0.711 calc(0.214 * var(--p-chroma)) var(--p-h-accent) / 0.5)');
		const round = bar.filter((r) => r.nodes.some((n) => n.type === 'decl' && n.prop === 'border-radius'));
		expect(round.map((r) => r.selectors)).toEqual([['html.petal[data-petal-entry] :is([data-petal-bar], [data-petal-edit])', 'html.petal [data-petal-bar-sample]']]); // no shape worn: upstream's own corners
	});
	it('each shape says its light, its frame, its corners, and what wakes when she comes near; nothing else', () => {
		for (const r of sets.slice(1)) {
			const s = props(r);
			for (const t of ['--bar-round', '--bar-light', '--bar-light-near', '--bar-edge', '--bar-edge-near', '--bar-glow', '--bar-dash', '--bar-dash-near']) expect(s[t], `${r.selector} ${t}`).toBeTruthy();
			expect(Object.keys(s).filter((p) => !p.startsWith('--bar-')), r.selector).toEqual([]); // tokens only: no ink, no size, no motion
			expect(s['--bar-edge'] === s['--bar-edge-near'], r.selector).toBe(false);
		}
		// blush has no line: its edge is its own light carried under the border, never a colour of its own
		const blush = props(sets.at(-1)!);
		expect(blush['--bar-edge']).toMatch(/var\(--bar-haze\) border-box, linear-gradient\(var\(--bar-ground\), var\(--bar-ground\)\) border-box$/);
	});
	it('no colour outside the skin’s tokens, no motion, and her words are never touched', () => {
		for (const r of bar) {
			for (const [p] of Object.entries(props(r))) expect(p, r.selector).not.toMatch(/^(?:color|opacity|filter|animation|transition|transform|will-change|mix-blend-mode|font)/);
			expect(r.toString().replace(/0 14px 34px -20px #000/g, ''), r.selector).not.toMatch(/#[0-9a-f]{3,8}\b|rgb\(/i);
		}
	});
	it('the edge of her entries and the edge of her field stand as one line under a shape she picks; the strand stays', () => {
		expect(decls('woven.css').filter(([, p]) => p === 'inset-inline-end').map(([s, , v]) => [s, v])).toEqual([
			['html.petal[data-petal-entry] [data-petal-her]', '-0.375rem'],
			["html.petal [id^='chat-preview-'] [data-petal-her]", '0']
		]);
	});
});

describe('Petal’s words, the open chat, the tab (A-SKIN-b)', () => {
	it('no line of the skin’s own beside Petal’s words, and no mark left in the page for one', () => {
		for (const f of imported)
			for (const r of rules(f)) for (const s of r.selectors) expect(/\[data-petal-say\][^,]*::(?:before|after)/.test(s) && !/petal-quote|marker|-tok|honey/.test(s), `${f}: ${s}`).toBe(false);
		for (const f of ['src/lib/components/chat/Messages/ResponseMessage.svelte', `${DIR}woven.css`, `${DIR}look.css`, `${DIR}chat.css`]) expect(read(f)).not.toMatch(/data-petal-writing|--thread-x/);
	});
	it('the open chat is the open tab’s tile: the seam under upstream’s own thin white', () => {
		const tile = decls('woven.css').filter(([s]) => s === "html.petal #sidebar-chat-item[class~='selected']");
		expect(tile.map(([, p, v]) => [p, v])).toEqual([['background', 'linear-gradient(rgb(255 255 255 / 0.045) 0 0), var(--petal-seam)'], ['box-shadow', 'inset 0 0 0 1px rgb(255 255 255 / 0.05)']]);
		expect(read('src/lib/components/chat/Tabs.svelte')).toContain('dark:bg-base-0/[0.045]'); // the open tab's own
		expect(decls('woven.css').some(([s]) => /sidebar-chat-item[^,]*:hover/.test(s))).toBe(false); // the hover stays upstream's
	});
	it('the tab’s icon is the app’s own: the skin’s script never touches a link', () => {
		const loader = read('static/static/loader.js');
		expect(loader).not.toMatch(/rel~|relList|'LINK'|tab\.png/);
		expect(readdirSync(new URL(DIR, FORK))).not.toContain('tab.png');
		expect(read('src/app.html')).toContain('href="/static/favicon.png"');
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
		const bar = rules('chat.css').find((r) => r.selector === 'html.petal :is([data-petal-bar], [data-petal-edit], [data-petal-bar-sample])');
		expect(bar?.toString()).toMatch(/background: var\(--bar-light\), var\(--bar-base\), var\(--bar-edge\);/); // light, ground, hairline: the tokens above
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
		'data-petal-entry-sample': ['src/lib/components/chat/MessageInput/PetalVibes.svelte'],
		'data-petal-bar-sample': ['src/lib/components/chat/MessageInput/PetalVibes.svelte'],
		'data-petal-dusk-sample': ['src/lib/components/chat/MessageInput/PetalVibes.svelte'],
		'data-petal-entry': ['src/lib/utils/petal-vibes-live.ts'],
		'data-petal-bar': ['src/lib/components/chat/MessageInput.svelte']
	};
	it.each(Object.entries(where))('%s', (mark, files) => {
		const skin = imported.map((f) => read(DIR + f)).join('\n');
		expect(skin).toContain(mark);
		for (const f of files) expect(read(f), f).toContain(mark);
	});
});
