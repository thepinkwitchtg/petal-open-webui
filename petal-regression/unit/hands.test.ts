// 🧪 A59 · A-PICS-b · her hands on the page: what she holds said in plain words, the mark on every picture (what Petal
// receives right now: whole · her note · nothing) and what a tap on it tells (the note itself, or why there is none:
// shared, not used · no note of its own · not yet), the eye's taps (forget now · bring back · set aside, no confirm,
// the same tap undoes it) and the key `e` on a focused message · the rig is a stand-in fetch here: only numbers, ids
// and her own notes ever cross it
import { get } from 'svelte/store';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
// 0.14 · a browser is signed in by its session cookie (no token in localStorage any more): a stand-in session
vi.mock('$lib/stores/session', () => ({ getAccessToken: () => '', hasSession: () => true, sessionRevision: () => 1 }));

import {
	asideOf,
	hands,
	holdsLine,
	markWord,
	pictureOf,
	petalHand,
	tapHand,
	tellOf,
	toggleAside,
	togglePicture,
	togglePictures,
	type HandPicture,
	type HandsState
} from '$lib/utils/petal-hands';

const t = (s: string) => s;
const pic = (n: number, as: HandPicture['as'], why = 'faded', note: string | null = 'a pink lotus'): HandPicture => ({
	pic: `p${n}`,
	n,
	as,
	why,
	note
});
const st = (o: Partial<HandsState> = {}): HandsState => ({
	keep: false,
	expire: true,
	after: 1,
	pictures: 2,
	noted: 2,
	fading: 1,
	waiting: 0,
	messages: { u1: { aside: false, pictures: [pic(1, 'note'), pic(2, 'whole', 'newest')] }, u2: { aside: true, pictures: [] } },
	holds: { messages: 14, pictures: 1, notes: 1, aside: 1, tokens: 1234 },
	events: 3,
	...o
});

// the rig, as a stand-in: every tap answers with the state it would now hold
const sent: { url: string; body: any }[] = [];
let next: HandsState = st();
beforeEach(() => {
	sent.length = 0;
	next = st();
	hands.set({});
	vi.stubGlobal(
		'fetch',
		vi.fn(async (url: string, init?: any) => {
			if (init?.method === 'POST') sent.push({ url, body: JSON.parse(init.body) });
			return { ok: true, json: async () => next } as any;
		})
	);
});

describe('her hands · what she holds, in plain words', () => {
	it('nothing read yet: this chat', () => expect(holdsLine(null, t)).toBe('this chat'));
	it('messages · pictures · her notes · set aside · rough tokens', () =>
		expect(holdsLine(st(), t)).toBe('14 messages · 1 picture · 1 as her note · 1 set aside · ~1.2k tokens'));
	it('nothing resting, nothing aside: those stay unsaid', () =>
		expect(holdsLine(st({ holds: { messages: 1, pictures: 0, notes: 0, aside: 0, tokens: 320 } }), t)).toBe(
			'1 message · 0 pictures · ~320 tokens'
		));
	it('a long chat in round thousands', () =>
		expect(holdsLine(st({ holds: { messages: 90, pictures: 3, notes: 4, aside: 0, tokens: 23456 } }), t)).toBe(
			'90 messages · 3 pictures · 4 as her notes · ~23k tokens'
		));
});

describe('her hands · the mark on every picture: what Petal receives right now', () => {
	it('whole · her note · nothing', () => {
		expect(markWord(pic(1, 'whole', 'newest'), t)).toBe('whole');
		expect(markWord(pic(1, 'note'), t)).toBe('her note');
		expect(markWord(pic(1, 'none', 'forgot'), t)).toBe('nothing');
		expect(markWord(pic(1, 'none', 'faded', null), t)).toBe('nothing');
	});
	it('a picture on a message set aside: nothing of it reaches her', () => expect(markWord(pic(1, 'note'), t, true)).toBe('nothing'));
	it('no picture known yet: no mark', () => expect(markWord(null, t)).toBe(''));
});

describe('her hands · a tap on the mark tells the note itself', () => {
	const seen = (p: HandPicture, s: HandPicture['seen'], shared?: string) => ({ ...p, seen: s, ...(shared ? { shared } : {}) });
	it('her note standing in its place: what she receives, word for word', () =>
		expect(tellOf(seen(pic(1, 'note'), 'hers'), t)).toEqual({ head: 'her note stands in its place', label: 'what she receives', note: 'a pink lotus' }));
	it('her eye off: nothing reaches her (her note shown, never sent)', () =>
		expect(tellOf(seen(pic(1, 'none', 'forgot'), 'hers'), t)).toEqual({
			head: 'nothing reaches her: its eye is off',
			label: 'her note of it',
			note: 'a pink lotus'
		}));
	it('faded into nothing, by her setting', () =>
		expect(tellOf(seen(pic(1, 'none', 'faded'), 'hers'), t)?.head).toBe('nothing reaches her: faded pictures become nothing (your setting)'));
	it('whole: why, and her note for when it fades', () => {
		expect(tellOf(seen(pic(1, 'whole', 'newest'), 'hers'), t)).toEqual({
			head: "she sees it whole: she hasn't replied to it yet",
			label: 'her note of it',
			note: 'a pink lotus'
		});
		expect(tellOf(seen(pic(1, 'whole', 'back'), 'hers'), t)?.head).toBe('she sees it whole: you brought it back');
		expect(tellOf(seen(pic(1, 'whole', 'pinned'), 'hers'), t)?.head).toBe('she sees it whole: this chat keeps every picture');
	});
	it('an older note shared by every picture: shown as shared, not used', () =>
		expect(tellOf(seen(pic(1, 'whole', 'waiting', null), 'shared', 'a lotus and a moon'), t)).toEqual({
			head: 'she sees it whole: it has no note of its own',
			label: 'shared, not used',
			note: 'a lotus and a moon'
		}));
	it('no note of its own · not written yet', () => {
		expect(tellOf(seen(pic(1, 'whole', 'waiting', null), 'missing'), t)).toEqual({
			head: 'she sees it whole: it has no note of its own',
			label: 'no note of its own',
			note: null
		});
		expect(tellOf(seen(pic(1, 'whole', 'waiting', null), 'pending'), t)).toEqual({
			head: 'she sees it whole until her note is written',
			label: 'no note yet',
			note: null
		});
	});
	it('a message set aside says so first', () =>
		expect(tellOf(seen(pic(1, 'note'), 'hers'), t, true)?.head).toBe('your message is set aside: nothing of it reaches her'));
	it('each picture found by its place on her message', () => {
		expect(pictureOf(st(), 'u1', 2)?.as).toBe('whole');
		expect(pictureOf(st(), 'u1', 3)).toBeNull();
		expect(asideOf(st(), 'u2')).toBe(true);
		expect(asideOf(st(), 'nobody')).toBe(false);
	});
});

describe('her hands · the eye, no confirm, the same tap undoes', () => {
	it('a whole picture: forget it now · a resting one: bring it back', async () => {
		await togglePicture('c1', 'u1', pic(2, 'whole', 'newest'));
		await togglePicture('c1', 'u1', pic(1, 'note'));
		expect(sent.map((x) => x.body)).toEqual([
			{ msg: 'u1', did: 'forget', pic: 'p2' },
			{ msg: 'u1', did: 'bring_back', pic: 'p1' }
		]);
		expect(sent[0].url).toBe('/api/v1/petal/hands/chat/c1');
	});
	it('a message: set aside, then brought back', async () => {
		hands.set({ c1: st() });
		await toggleAside('c1', 'u1');
		await toggleAside('c1', 'u2');
		expect(sent.map((x) => x.body)).toEqual([
			{ msg: 'u1', did: 'forget' },
			{ msg: 'u2', did: 'bring_back' }
		]);
	});
	it('all of a message at once: forget the whole ones, else bring them all back', async () => {
		hands.set({ c1: st() });
		await togglePictures('c1', 'u1');
		expect(sent.map((x) => x.body)).toEqual([{ msg: 'u1', did: 'forget', pic: 'p2' }]);
		sent.length = 0;
		hands.set({ c1: st({ messages: { u1: { aside: false, pictures: [pic(1, 'note'), pic(2, 'none', 'forgot', null)] } } }) });
		await togglePictures('c1', 'u1');
		expect(sent.map((x) => x.body.did)).toEqual(['bring_back', 'bring_back']);
	});
	it('the answer becomes what the page shows', async () => {
		next = st({ events: 9 });
		await tapHand('c1', 'u1', null, 'forget');
		expect(get(hands).c1.events).toBe(9);
	});
	it('a temporary chat keeps nothing: no tap leaves', async () => {
		expect(await tapHand('temporary:abc', 'u1', null, 'forget')).toBeNull();
		expect(sent).toEqual([]);
	});
});

describe('her hands · the key e on a focused message', () => {
	const node = () => {
		const attrs = new Map<string, string>();
		const on: Record<string, ((e: any) => void)[]> = {};
		return {
			tabIndex: 0,
			attrs,
			hasAttribute: (k: string) => attrs.has(k),
			setAttribute: (k: string, v: string) => void attrs.set(k, String(v)),
			removeAttribute: (k: string) => void attrs.delete(k),
			addEventListener: (k: string, f: (e: any) => void) => void (on[k] ??= []).push(f),
			removeEventListener: (k: string, f: (e: any) => void) => void (on[k] = (on[k] ?? []).filter((x) => x !== f)),
			fire: (k: string, e: any) => (on[k] ?? []).forEach((f) => f(e))
		};
	};
	const key = (k: string, o: Record<string, unknown> = {}) => ({
		key: k,
		shiftKey: false,
		ctrlKey: false,
		metaKey: false,
		altKey: false,
		repeat: false,
		target: { tagName: 'DIV', isContentEditable: false, closest: () => null },
		preventDefault: vi.fn(),
		stopPropagation: vi.fn(),
		...o
	});
	const settle = () => new Promise((r) => setTimeout(r, 0));

	it('focusable by a click, never in the tab order', () => {
		hands.set({ c1: st() });
		const n = node();
		const act = petalHand(n as any, { chatId: 'c1', messageId: 'u1', enabled: true });
		expect(n.tabIndex).toBe(-1);
		act.destroy();
	});
	it('e: her pictures if the message holds some · shift+e: the whole message', async () => {
		hands.set({ c1: st() });
		const n = node();
		const act = petalHand(n as any, { chatId: 'c1', messageId: 'u1', enabled: true });
		const e = key('e');
		n.fire('keydown', e);
		await settle();
		n.fire('keydown', key('E', { shiftKey: true }));
		await settle();
		expect(sent.map((x) => x.body)).toEqual([{ msg: 'u1', did: 'forget', pic: 'p2' }, { msg: 'u1', did: 'forget' }]);
		expect(e.preventDefault).toHaveBeenCalled();
		act.destroy();
	});
	it('never while she types, never with a modifier, never held down', async () => {
		hands.set({ c1: st() });
		const n = node();
		const act = petalHand(n as any, { chatId: 'c1', messageId: 'u1', enabled: true });
		n.fire('keydown', key('e', { target: { tagName: 'TEXTAREA', isContentEditable: false, closest: () => null } }));
		n.fire('keydown', key('e', { target: { tagName: 'DIV', isContentEditable: true, closest: () => null } }));
		n.fire('keydown', key('e', { ctrlKey: true }));
		n.fire('keydown', key('e', { repeat: true }));
		n.fire('keydown', key('x'));
		await settle();
		expect(sent).toEqual([]);
		act.destroy();
	});
	it('the aside mark follows the rig: set, then gone', () => {
		hands.set({ c1: st() });
		const n = node();
		const act = petalHand(n as any, { chatId: 'c1', messageId: 'u2', enabled: true, label: 'set aside' });
		expect(n.attrs.get('data-petal-aside')).toBe('true');
		expect(n.attrs.get('data-petal-aside-label')).toBe('set aside');
		hands.set({ c1: st({ messages: { u2: { aside: false, pictures: [] } } }) });
		expect(n.attrs.has('data-petal-aside')).toBe(false);
		act.destroy();
	});
	it('a read-only view never answers the key', async () => {
		hands.set({ c1: st() });
		const n = node();
		const act = petalHand(n as any, { chatId: 'c1', messageId: 'u2', enabled: false });
		n.fire('keydown', key('e'));
		await settle();
		expect(sent).toEqual([]);
		expect(n.attrs.has('data-petal-aside')).toBe(false);
		act.destroy();
	});
});
