// 🧪 A-VIBES-d (dec 25) · her long messages fold: her rules made whole (on, 8 lines, 4–40, each chat's own word), the
// rows her text takes counted from the text alone (her own lines, a long one by the rows it wraps into at her size on
// this device), open/folded remembered for the session, her rules saved once for a run of taps · and the page's
// pieces: a CSS clamp of 3 lines, one button, Petal's replies never folded, copy/edit/voice reading the whole text,
// a jump or an edit opening it, the chat's ⋯ word · nothing that measures or runs at rest
import { readFileSync } from 'node:fs';
import { writable } from 'svelte/store';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const kept = new Map<string, string>();
vi.stubGlobal('sessionStorage', {
	getItem: (k: string) => (kept.has(k) ? (kept.get(k) as string) : null),
	setItem: (k: string, v: string) => void kept.set(k, String(v)),
	removeItem: (k: string) => void kept.delete(k)
});
const saves: unknown[] = [];
vi.mock('$lib/stores', () => ({ settings: writable({}) }));
vi.mock('$lib/apis/users', () => ({ updateUserSettings: vi.fn(async (_t: string, body: unknown) => void saves.push(body)) }));
vi.mock('$lib/utils/petal-auth', () => ({ petalToken: () => 'stand-in' }));

const F = await import('$lib/utils/petal-fold');
const { settings } = await import('$lib/stores');
const { get } = await import('svelte/store');

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');
const lines = (n: number, word = 'a petal of hers') => Array.from({ length: n }, (_, i) => `${word} ${i + 1}`).join('\n');

describe('her fold rules', () => {
	it('start: on, past 8 lines a message folds to its first 3 · 4–40 by 1', () => {
		expect(F.foldRulesOf({})).toEqual({ on: true, lines: 8, chats: {} });
		expect(F.FOLD_DEFAULTS).toEqual({ on: true, lines: 8, chats: {} });
		expect([F.FOLD_SHOW, F.LINES_MIN, F.LINES_MAX, F.LINES_DEFAULT]).toEqual([3, 4, 40, 8]);
		expect(F.stepLines(8, 1)).toBe(9);
		expect(F.stepLines(4, -1)).toBe(4);
		expect(F.stepLines(40, 1)).toBe(40);
	});
	it('made whole from anything saved: off only when she said so, lines kept inside 4–40, chats only on/off', () => {
		expect(F.foldRulesOf({ petalFold: { on: false, lines: 12 } })).toEqual({ on: false, lines: 12, chats: {} });
		expect(F.foldRulesOf({ petalFold: { on: 0, lines: 2 } }).lines).toBe(4);
		expect(F.foldRulesOf({ petalFold: { on: 0 } }).on).toBe(true); // only false turns it off
		expect(F.foldRulesOf({ petalFold: { lines: 99 } }).lines).toBe(40);
		expect(F.foldRulesOf({ petalFold: { lines: 'many' } }).lines).toBe(8);
		expect(F.foldRulesOf({ petalFold: { lines: Number.NaN } }).lines).toBe(8);
		expect(F.foldRulesOf({ petalFold: { lines: 12.4 } }).lines).toBe(12);
		expect(F.foldRulesOf({ petalFold: [] })).toEqual(F.FOLD_DEFAULTS);
		const r = F.foldRulesOf({ petalFold: { chats: { a: 'on', b: 'off', c: 'maybe', ['x'.repeat(81)]: 'on', '': 'off' } } });
		expect(r.chats).toEqual({ a: 'on', b: 'off' });
	});
	it('each chat’s own word wins, none is as the heart says', () => {
		const heartOn = F.withChatFold(F.withChatFold(F.FOLD_DEFAULTS, 'c1', 'off'), 'c2', 'on');
		expect([F.foldsIn(heartOn, 'c1'), F.foldsIn(heartOn, 'c2'), F.foldsIn(heartOn, 'c3'), F.foldsIn(heartOn, null)]).toEqual([false, true, true, true]);
		const heartOff = F.withFoldOn(heartOn, false);
		expect([F.foldsIn(heartOff, 'c1'), F.foldsIn(heartOff, 'c2'), F.foldsIn(heartOff, 'c3')]).toEqual([false, true, false]);
		expect(F.chatFoldOf(heartOff, 'c2')).toBe('on');
		expect(F.chatFoldOf(heartOff, 'c3')).toBeNull();
		const back = F.withChatFold(heartOff, 'c2', null); // as the heart says again
		expect(back.chats).toEqual({ c1: 'off' });
		expect(F.foldsIn(back, 'c2')).toBe(false);
	});
	it('the newest 500 chats’ words kept (a word said again moves to the newest)', () => {
		let r = F.FOLD_DEFAULTS;
		for (let i = 0; i < 505; i++) r = F.withChatFold(r, `chat-${i}`, i % 2 ? 'on' : 'off');
		expect(Object.keys(r.chats).length).toBe(500);
		expect(r.chats['chat-0']).toBeUndefined();
		expect(r.chats['chat-504']).toBe('off');
		r = F.withChatFold(r, 'chat-5', 'off');
		expect(Object.keys(r.chats).at(-1)).toBe('chat-5');
		expect(F.foldRulesOf({ petalFold: r }).chats).toEqual(r.chats);
	});
	it('a step of her threshold folds again (a number is a yes) · the switch keeps her number', () => {
		const off = F.withFoldOn(F.FOLD_DEFAULTS, false);
		expect(off).toEqual({ on: false, lines: 8, chats: {} });
		expect(F.withFoldLines(off, 9)).toEqual({ on: true, lines: 9, chats: {} });
		expect(F.withFoldLines(off, 1).lines).toBe(4);
		expect(F.withFoldOn(F.withFoldLines(off, 15), false).lines).toBe(15);
	});
});

describe('the rows her text takes (counted, never measured)', () => {
	it('her own lines, blank ones too · trailing space or lines don’t count', () => {
		expect(F.rowsOf('', 100)).toBe(0);
		expect(F.rowsOf('   \n\n', 100)).toBe(0);
		expect(F.rowsOf('one', 100)).toBe(1);
		expect(F.rowsOf('one\ntwo\nthree', 100)).toBe(3);
		expect(F.rowsOf('one\n\nthree', 100)).toBe(3);
		expect(F.rowsOf('one\r\ntwo\r\n', 100)).toBe(2);
		expect(F.rowsOf(lines(9) + '\n\n\n  ', 100)).toBe(9);
	});
	it('a long line counts the rows it wraps into', () => {
		expect(F.rowsOf('x'.repeat(100), 100)).toBe(1);
		expect(F.rowsOf('x'.repeat(101), 100)).toBe(2);
		expect(F.rowsOf('x'.repeat(250) + '\nshort', 100)).toBe(4);
	});
	it('letters a row on each device at her size: 111 on a computer at 15, 39 on a phone at 16', () => {
		expect(F.ROW_PX).toEqual({ pc: 772, phone: 291 }); // beside their strand (A-SKIN)
		expect(F.perRowOf('pc', 15)).toBe(111);
		expect(F.perRowOf('phone', 16)).toBe(39);
		expect(F.perRowOf('pc', 18)).toBe(93); // a bigger size, fewer letters a row
		expect(F.perRowOf('phone', Number.NaN)).toBe(37); // her size unknown: the device's own (17)
		expect(F.perRowOf('phone', 400)).toBe(12); // never fewer than 12
	});
	it('long: more rows than her threshold · the same paragraph folds on her phone, not on her computer', () => {
		expect(F.isLong(lines(8), 112, 8)).toBe(false);
		expect(F.isLong(lines(9), 112, 8)).toBe(true);
		const para = 'w'.repeat(320); // one line: 3 rows on a computer, 9 on a phone
		expect(F.isLong(para, F.perRowOf('pc', 15), 8)).toBe(false);
		expect(F.isLong(para, F.perRowOf('phone', 16), 8)).toBe(true);
		expect(F.isLong(lines(30), 112, 40)).toBe(false);
	});
	it('a huge paste is never read to its end to say it is long', () => {
		const huge = lines(200000); // ~3.6 MB of her lines
		const t0 = performance.now();
		expect(F.rowsOf(huge, 112, 8)).toBe(9); // stops just past her threshold
		expect(performance.now() - t0).toBeLessThan(50);
		expect(F.isLong(huge, 112, 8)).toBe(true);
	});
	it('her bubbles’ size from the look she wears (the skin’s own when none is saved)', () => {
		expect(F.herSizeOf({}, 'pc')).toBe(17); // the first look: the pairing (A-SKIN)
		expect(F.herSizeOf({}, 'phone')).toBe(17);
		const s = { petalVibes: { v: 2, on: 'a', looks: [{ id: 'a', sizes: { pc: { her: { size: 18 } }, phone: { her: { size: 20 } } } }] } };
		expect([F.herSizeOf(s, 'pc'), F.herSizeOf(s, 'phone')]).toEqual([18, 20]);
	});
});

describe('open or folded, remembered for the session', () => {
	beforeEach(() => {
		F.foldOpen.set(new Set());
		kept.clear();
	});
	it('a tap opens, one more folds · this tab’s session keeps the open ones', async () => {
		F.openFold('m1');
		F.openFold('m2');
		F.openFold('m1'); // once
		expect([...get(F.foldOpen)]).toEqual(['m1', 'm2']);
		expect(JSON.parse(kept.get(F.OPEN_KEY) as string)).toEqual(['m1', 'm2']);
		F.foldAgain('m1');
		expect([...get(F.foldOpen)]).toEqual(['m2']);
		expect(JSON.parse(kept.get(F.OPEN_KEY) as string)).toEqual(['m2']);
		F.openFold(null);
		F.foldAgain(undefined);
		expect([...get(F.foldOpen)]).toEqual(['m2']);
		// a page loaded again in the same tab reads them back
		vi.resetModules();
		const again = await import('$lib/utils/petal-fold');
		expect([...get(again.foldOpen)]).toEqual(['m2']);
	});
	it('the newest 2000 kept · a hand-broken session reads as none', async () => {
		for (let i = 0; i < 2005; i++) F.openFold(`m${i}`);
		const ids = [...get(F.foldOpen)];
		expect(ids.length).toBe(2000);
		expect(ids[0]).toBe('m5');
		kept.set(F.OPEN_KEY, '{not json');
		vi.resetModules();
		expect([...get((await import('$lib/utils/petal-fold')).foldOpen)]).toEqual([]);
	});
});

describe('her rules saved', () => {
	beforeEach(() => {
		vi.useFakeTimers();
		saves.length = 0;
	});
	afterEach(() => vi.useRealTimers());
	it('on the page at once, in her account once for a run of taps (the last one)', async () => {
		F.setFold(F.withFoldLines(F.FOLD_DEFAULTS, 9));
		F.setFold(F.withFoldLines(F.FOLD_DEFAULTS, 10));
		F.setFold(F.withFoldLines(F.FOLD_DEFAULTS, 11));
		expect(F.foldRulesOf(get(settings)).lines).toBe(11);
		expect(saves.length).toBe(0);
		await vi.advanceTimersByTimeAsync(F.FOLD_SAVE_MS + 10);
		expect(saves).toEqual([{ ui: { petalFold: { on: true, lines: 11, chats: {} } } }]);
		F.setFold(F.withChatFold(F.FOLD_DEFAULTS, 'c1', 'off'), true); // the chat's ⋯: at once
		await vi.advanceTimersByTimeAsync(1);
		expect(saves.at(-1)).toEqual({ ui: { petalFold: { on: true, lines: 8, chats: { c1: 'off' } } } });
	});
});

describe('the page’s pieces', () => {
	const um = read('src/lib/components/chat/Messages/UserMessage.svelte');
	const msgs = read('src/lib/components/chat/Messages.svelte');
	const menu = read('src/lib/components/layout/Navbar/Menu.svelte');
	const fold = read('src/lib/utils/petal-fold.ts');
	it('her words: a CSS clamp, 3 lines to read and a fourth dissolving, one small word to open them (A-SKIN)', () => {
		expect(um).toMatch(/\.petal-folded \{\s*max-height: 4lh;\s*overflow: hidden;/);
		const fade = um.slice(um.indexOf('--petal-fade:'), um.indexOf('mask-image: var(--petal-fade)'));
		expect(fade.match(/rgb\(0 0 0 \/ 0\.\d+\)/g)?.length).toBeGreaterThanOrEqual(3); // eased, never one hard ramp
		expect(fade).toMatch(/#000 2\.35lh/); // the first lines whole
		expect(fade).toMatch(/transparent 4lh/); // and gone before the edge: nothing is cut
		expect(F.FOLD_SHOW).toBe(3);
		const toggle = um.slice(um.indexOf('.petal-fold-toggle {'), um.indexOf('</style>'));
		expect(toggle).toMatch(/background: none;/);
		expect(toggle).not.toMatch(/border-radius|width: 100%|min-height/); // a word, not a button's shape
		expect(toggle).toMatch(/::after \{\s*content: '';\s*position: absolute;\s*inset: -0\.\d+rem/); // its reach is unseen
		expect(um).toContain("on:click={toggleFold}>{folded ? $i18n.t('unfold') : $i18n.t('fold')}</button");
		expect(um).not.toContain('petal-fold-chevron');
		expect(um.match(/class:petal-folded=\{folded\}/g)?.length).toBe(2); // markdown and plain text alike
		expect(um.match(/data-petal-fold-toggle/g)?.length).toBe(1);
		expect(um).toContain("data-petal-fold={foldable ? (folded ? 'folded' : 'open') : undefined}");
		expect(um).toContain("!exporting && !compactPreview && message.role === 'user'");
		expect(um).not.toMatch(/transition:[^;]*max-height|animation:/); // nothing moves
	});
	it('copy, edit and the voice read her whole text · editing opens it', () => {
		expect(um).toContain('copyToClipboard(message.content)');
		expect(um).toContain('editedContent = message?.content ?? \'\'');
		expect(um).toContain("lendWords(id, () => (message?.id === id ? (message.content ?? '') : ''))");
		expect(um).toMatch(/const editMessageHandler = async \(\) => \{\s*openFold\(message\.id\);/);
	});
	it('a jump opens it · an edit she sends folds again, the one she sent and the one she edited (A-SKIN)', () => {
		expect(msgs).toMatch(/export const scrollToMessage = async \(id: string\) => \{\s*openFold\(id\);/);
		expect(msgs).toMatch(/let userMessageId = uuidv4\(\);\s*foldAgain\(messageId\);/);
		expect(msgs).not.toMatch(/openFold\(userMessageId\)/);
	});
	it('Petal’s replies never fold', () => {
		const rm = read('src/lib/components/chat/Messages/ResponseMessage.svelte');
		expect(rm).not.toMatch(/petal-fold|foldOpen|petal-folded/);
	});
	it('the chat’s ⋯: fold my long messages here · on · off · as the heart says, three chips (a tap on her phone)', () => {
		const at = menu.indexOf('data-petal-fold-chat-row');
		const row = menu.slice(at, menu.indexOf('{/each}', at));
		expect(row).toContain("{$foldI18n.t('fold my long messages here')}");
		expect(row).toContain('data-petal-fold-chat={c.key}');
		expect(row).toContain('role="radio"');
		expect(row).toContain('aria-checked={foldMode === c.key}');
		expect(row).not.toContain('DropdownSub'); // a submenu doesn't open by a tap on her phone
		expect(menu.indexOf("key: 'on'")).toBeLessThan(menu.indexOf("key: 'off'"));
		expect(menu.indexOf("key: 'off'")).toBeLessThan(menu.indexOf("key: 'heart'"));
	});
	it('nothing measures or runs at rest', () => {
		for (const src of [fold, um.slice(um.indexOf('// 🪭 A-VIBES-d · her long messages fold'), um.indexOf('</script>'))])
			expect(src).not.toMatch(/getBoundingClientRect|ResizeObserver|IntersectionObserver|requestAnimationFrame|setInterval|offsetHeight|scrollHeight/);
	});
});
