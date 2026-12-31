// 🧪 A-VIBES-e (dec 31) · the dusk at the edges, hers to tune: three dials for each device (how far from the top and from
// the foot, 0–160 px by 4 · how strong at the very edge, 0–100% by 5), made whole from anything saved · where they start is
// what the skin draws, and at that nothing is written, on the page or in her account · the small sheet that carries them
// aims at the very pieces the skin draws the dusk on, and at nothing else · the page's part: once a frame while she drags,
// saved once for a run of taps, let go whole · what it looks like is page/dusk.py's
import { readFileSync } from 'node:fs';
import postcss, { type Rule } from 'postcss';
import { writable } from 'svelte/store';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const saves: unknown[] = [];
vi.mock('$lib/stores', () => ({ settings: writable({}) }));
vi.mock('$lib/apis/users', () => ({ updateUserSettings: vi.fn(async (_t: string, body: unknown) => void saves.push(body)) }));
vi.mock('$lib/utils/petal-auth', () => ({ petalToken: () => 'stand-in' }));

const D = await import('$lib/utils/petal-dusk');
const { settings } = await import('$lib/stores');
const { get } = await import('svelte/store');

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');
const skin = postcss.parse(read('static/static/petal/surface.css'));
const FIRST = { top: 56, foot: 80, strength: 100 };
const both = (pc: Partial<typeof FIRST> = {}, phone: Partial<typeof FIRST> = {}) => ({ pc: { ...FIRST, ...pc }, phone: { ...FIRST, ...phone } });

describe('her dials', () => {
	it('start where the skin draws: 56 px, 80 px, all of it · on each device apart', () => {
		expect(D.dusksOf({})).toEqual(both());
		expect(D.dusksOf(null)).toEqual(both());
		expect(D.DUSK).toEqual(FIRST);
		const at = skin.nodes.filter((n) => n.type === 'rule' && (n as Rule).selectors[0] === 'html.petal #chat-pane::before').flatMap((r) => (r as Rule).nodes).filter((n) => n.type === 'decl') as postcss.Declaration[];
		const said = Object.fromEntries(at.filter((d) => /^--dusk-/.test(d.prop)).map((d) => [d.prop, d.value]));
		expect(said).toEqual({ '--dusk-top': '3.5rem', '--dusk-foot': '5rem', '--dusk-k': '1' });
		expect(D.duskVars(D.DUSK)).toEqual(said);
	});
	it('made whole from anything saved: on a step, inside its range, a missing one the skin’s own', () => {
		const one = (x: unknown) => D.dusksOf({ petalDusk: { v: 1, pc: x } }).pc;
		expect(one({ top: 40 })).toEqual({ ...FIRST, top: 40 });
		expect(one({ top: 41.9, foot: 999, strength: 63 })).toEqual({ top: 40, foot: 160, strength: 65 });
		expect(one({ top: -5, foot: 0, strength: 0 })).toEqual({ top: 0, foot: 0, strength: 0 });
		for (const odd of [undefined, null, 'dark', 3, [], { top: 'far', foot: Number.NaN, strength: null }, { top: Infinity }]) expect(one(odd), JSON.stringify(odd)).toEqual(FIRST);
		for (const odd of [undefined, null, 'x', 7, []]) expect(D.dusksOf({ petalDusk: odd })).toEqual(both());
	});
	it('a step goes by 4 px or 5%, never past an end · moving one device leaves the other', () => {
		expect([D.stepDial('top', 56, -1), D.stepDial('foot', 80, 1), D.stepDial('strength', 100, -1)]).toEqual([52, 84, 95]);
		expect([D.stepDial('top', 0, -1), D.stepDial('foot', 160, 1), D.stepDial('strength', 100, 1)]).toEqual([0, 160, 100]);
		const v = D.withDusk(both({}, { strength: 40 }), 'pc', { foot: 48 });
		expect(v).toEqual(both({ foot: 48 }, { strength: 40 }));
		expect(D.withDusk(v, 'phone', D.DUSK)).toEqual(both({ foot: 48 })); // as it began
	});
	it('no strength is no dusk: nothing makes room for one, and her two numbers are kept for later', () => {
		expect(D.duskVars({ top: 100, foot: 120, strength: 0 })).toEqual({ '--dusk-top': '0rem', '--dusk-foot': '0rem', '--dusk-k': '0' });
		expect(D.duskVars({ top: 100, foot: 120, strength: 5 })).toEqual({ '--dusk-top': '6.25rem', '--dusk-foot': '7.5rem', '--dusk-k': '0.05' });
		expect(D.savedDusk(both({ top: 100, strength: 0 }))).toEqual({ v: 1, pc: { top: 100, foot: 80, strength: 0 } });
	});
	it('her account keeps only a device she moved, and nothing at all once both are as they began', () => {
		expect(D.savedDusk(both())).toBeNull();
		expect(D.savedDusk(both({ strength: 60 }))).toEqual({ v: 1, pc: { ...FIRST, strength: 60 } });
		const v = both({ strength: 60 }, { top: 24 });
		expect(D.dusksOf({ petalDusk: JSON.parse(JSON.stringify(D.savedDusk(v))) })).toEqual(v); // a reload reads the same
	});
});

describe('the small sheet', () => {
	it('nothing while both are as they began · then a rule for that device alone, by her pointer', () => {
		expect(D.duskCss(both())).toBe('');
		const pc = D.duskCss(both({ strength: 60 }));
		expect(pc.split('\n').length).toBe(1);
		expect(pc).toMatch(/^@media not all and \(pointer: coarse\) \{ html\.petal\.petal /);
		expect(pc).toMatch(/\{ --dusk-top: 3\.5rem; --dusk-foot: 5rem; --dusk-k: 0\.6 \} \}$/);
		expect(D.duskCss(both({}, { top: 24 }))).toMatch(/^@media \(pointer: coarse\) \{/);
		expect(D.duskCss(both({ top: 24 }, { top: 24 })).split('\n').length).toBe(2);
	});
	it('it aims at the very pieces the skin gives its own numbers to, one for one, and a piece more specific than them', () => {
		const own = skin.nodes.find((n) => n.type === 'rule' && (n as Rule).nodes.some((d) => d.type === 'decl' && d.prop === '--dusk-top' && d.value === '3.5rem')) as Rule;
		expect(own.selectors).toEqual(D.DUSK_AT.map((s) => `html.petal ${s}`));
		const css = postcss.parse(D.duskCss(both({ top: 0 })));
		const at = (css.first as postcss.AtRule).first as Rule;
		expect(at.selectors).toEqual(D.DUSK_AT.map((s) => `html.petal.petal ${s}`));
	});
	it('none of the numbers is handed down the page (a dial asks these few pieces again, never a whole long chat), and every rule that reads one sits on such a piece', () => {
		const said: Record<string, string> = {};
		skin.walkAtRules('property', (a) => {
			if (/^--dusk/.test(a.params)) said[a.params] = (a.nodes ?? []).filter((n) => n.type === 'decl' && n.prop === 'inherits').map((n) => (n as postcss.Declaration).value)[0];
		});
		expect(said).toEqual({ '--dusk-top': 'false', '--dusk-foot': 'false', '--dusk-k': 'false', '--dusk': 'false', '--dusk-in': 'false', '--dusk-list': 'false', '--dusk-over': 'false' });
		skin.walkDecls((d) => {
			if (!/var\(--dusk-(?:top|foot|k)\)/.test(d.value)) return;
			for (const s of (d.parent as Rule).selectors) {
				const ok =
					/#chat-pane(?::has\(.*\))?::before$|#chat-pane > (?:\*|:is\(.*\)|\[id\].*|#messages-container)(?: \+ div:not\(\.absolute\))?(?:::before)?$|section\[aria-labelledby='chat-conversation'\]$|\[data-petal-code\] > \.sticky(?:::before)?$|#navbar-bg-gradient-to-b$|#sidebar (?:\.sidebar-bg-gradient-to-[bt]|:is\(\.sidebar-bg-gradient-to-t, \.sidebar ~ \.overflow-y-auto\)|\.sidebar ~ \.overflow-y-auto)$|\[data-petal-dusk-sample(?:='\w+')?\]::before$/.test(s);
				expect(ok, s).toBe(true);
			}
		});
	});
});

describe('on the page', () => {
	let head: { id: string; textContent: string; gone: boolean }[] = [];
	let writes = 0;
	let frames: (() => void)[] = [];
	beforeEach(() => {
		vi.useFakeTimers();
		saves.length = 0;
		head = [];
		writes = 0;
		frames = [];
		settings.set({ petalVibes: { on: 'x' } } as never);
		const style = () => {
			let text = '';
			const el = { id: '', gone: false, remove: () => void ((el.gone = true), (head = head.filter((x) => x !== el))), get textContent() { return text; }, set textContent(t: string) { text = t; writes++; } };
			return el;
		};
		vi.stubGlobal('document', { createElement: style, head: { append: (el: never) => void head.push(el) }, querySelectorAll: () => [] });
		vi.stubGlobal('requestAnimationFrame', (fn: () => void) => frames.push(fn));
		vi.stubGlobal('cancelAnimationFrame', (id: number) => void (frames[id - 1] = () => {}));
	});
	afterEach(() => {
		vi.useRealTimers();
		vi.unstubAllGlobals();
	});

	it('nothing in the page until she moves one · a tap is on the page at once, in her account once, a moment later', async () => {
		const stop = D.startDusk();
		expect(head).toEqual([]);
		D.setDusk(D.withDusk(D.dusksOf(get(settings)), 'pc', { strength: 95 }));
		D.setDusk(D.withDusk(D.dusksOf(get(settings)), 'pc', { strength: 90 }));
		expect(head.length).toBe(1);
		expect(head[0].id).toBe('petal-dusk');
		expect(head[0].textContent).toBe(D.duskCss(both({ strength: 90 })));
		expect(get(settings)).toEqual({ petalVibes: { on: 'x' }, petalDusk: { v: 1, pc: { ...FIRST, strength: 90 } } });
		expect(saves).toEqual([]);
		await vi.advanceTimersByTimeAsync(D.DUSK_SAVE_MS + 10);
		expect(saves).toEqual([{ ui: { petalDusk: { v: 1, pc: { ...FIRST, strength: 90 } } } }]);
		stop();
		expect(head).toEqual([]);
	});
	it('as it began: the sheet leaves the page, and the key her account', async () => {
		settings.set({ petalDusk: { v: 1, phone: { ...FIRST, top: 24 } } } as never);
		const stop = D.startDusk();
		expect(head[0].textContent).toBe(D.duskCss(both({}, { top: 24 })));
		D.setDusk(both());
		expect(head).toEqual([]);
		expect(get(settings)).toEqual({});
		await vi.advanceTimersByTimeAsync(D.DUSK_SAVE_MS + 10);
		expect(saves).toEqual([{ ui: { petalDusk: null } }]); // null: the key let go (the server's own way)
		stop();
	});
	it('while she drags: one write a frame however fast her finger, nothing saved · another setting of hers changing leaves it', async () => {
		const stop = D.startDusk();
		for (const foot of [84, 88, 92, 96]) D.previewDusk(both({ foot }));
		expect(writes).toBe(0);
		expect(frames.length).toBe(1);
		frames[0]();
		expect([writes, head[0].textContent]).toEqual([1, D.duskCss(both({ foot: 96 }))]);
		settings.set({ ...get(settings), petalFold: { on: false } } as never);
		expect(head[0].textContent).toBe(D.duskCss(both({ foot: 96 })));
		await vi.advanceTimersByTimeAsync(2000);
		expect(saves).toEqual([]);
		D.previewDusk(both({ foot: 100 })); // and lets go before that frame: what she chose stands, the late frame is let go
		D.setDusk(both({ foot: 104 }));
		frames.at(-1)!();
		expect(head[0].textContent).toBe(D.duskCss(both({ foot: 104 })));
		stop();
	});
	it('let go right where it began: nothing left on the page', () => {
		const stop = D.startDusk();
		D.previewDusk(both({ top: 100 }));
		frames[0]();
		expect(head.length).toBe(1);
		D.setDusk(both());
		expect(head).toEqual([]);
		stop();
	});
});

describe('the pieces', () => {
	const vibes = read('src/lib/components/chat/MessageInput/PetalVibes.svelte');
	it('worn with the app, once, beside her look', () => {
		const layout = read('src/routes/(app)/+layout.svelte');
		expect(layout.match(/\bstartDusk\(\)/g)?.length).toBe(1);
	});
	it('each dial has a slide and two big steps, its number told as she moves it, and the windows are the skin’s own dusk', () => {
		expect(vibes).toMatch(/\{#each DIALS as k \(k\)\}[\s\S]*data-petal-step-down=\{`dusk-\$\{k\}`\}[\s\S]*type="range"[\s\S]*step=\{DIAL_STEP\[k\]\}[\s\S]*data-petal-dusk-slide=\{k\}[\s\S]*data-petal-step-up=\{`dusk-\$\{k\}`\}/);
		expect(vibes).toMatch(/on:input=\{\(e\) => slideDusk\([\s\S]*?on:change=\{\(e\) => keepDusk\(/);
		expect(vibes).toMatch(/<div class="pv-pane" style=\{duskSample\} data-petal-dusk-sample=\{edge\}>/);
		expect(vibes).toMatch(/\.pv-phone \.pv-slide \{[^}]*height: 2\.75rem;/); // a thumb's reach
		expect(vibes).toMatch(/touch-action: pan-y;/); // her sheet still scrolls under her thumb
		expect(Number(vibes.match(/\.pv-pane \{[^}]*height: ([\d.]+)rem/)?.[1]) * 16).toBeGreaterThan(D.DIAL_MAX.top); // some of every window in clear air
	});
	it('nothing of it moves on its own', () => {
		const css = vibes.slice(vibes.indexOf('<style>'));
		for (const c of ['pv-pane', 'pv-panes', 'pv-dial', 'pv-slide', 'pv-scene']) for (const m of css.matchAll(new RegExp(`\\.${c}[^{]*\\{([^}]*)\\}`, 'g'))) expect(m[1], c).not.toMatch(/animation|transition|will-change|blur|blend/);
	});
});
