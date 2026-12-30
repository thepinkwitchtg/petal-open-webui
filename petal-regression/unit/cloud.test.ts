// 🧪 A-CLOUD (dec 26) · cloud rooms on the page: the server's word on each model (local only when it says so), a room
// by its folder's tick, the pickers (every model in a room, the local ones elsewhere, nothing taken away before the
// folder is known), a cloud reply by its stamp, the pair (her summons and Petal's reply, folded once Petal is done,
// open for the tab), her voice's mark in a room (on every ask of the page), the move-in question asked once · and the page's pieces: every
// picker reads the room, a cloud reply loses its thumbs, mends and voice, the move door asks, hush keeps no pin there
import { readFileSync } from 'node:fs';
import { get } from 'svelte/store';
import { describe, expect, it, vi } from 'vitest';

const kept = new Map<string, string>();
vi.stubGlobal('sessionStorage', {
	getItem: (k: string) => (kept.has(k) ? (kept.get(k) as string) : null),
	setItem: (k: string, v: string) => void kept.set(k, String(v)),
	removeItem: (k: string) => void kept.delete(k)
});
vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1', AUDIO_API_BASE_URL: '/api/v1/audio' }));
const C = await import('$lib/utils/petal-cloud');

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');

const local = { id: 'petal', petal_side: 'local' };
const cloud = { id: 'cloudy', petal_side: 'cloud' };
const unplaced = { id: 'odd' };
const here = (room: boolean, known = true): import('$lib/utils/petal-cloud').CloudHere => ({
	room,
	touched: false,
	folderId: room ? 'f1' : null,
	known
});

describe('the server says each model\'s side', () => {
	it('local only when it says so (a model it never placed reads as cloud)', () => {
		expect([C.sideOf(local), C.sideOf(cloud), C.sideOf(unplaced), C.sideOf(null)]).toEqual(['local', 'cloud', 'cloud', 'cloud']);
		expect(C.isLocal(local) && !C.isLocal(unplaced)).toBe(true);
	});
});

describe('a room', () => {
	it('is a folder whose tick is on (a list item or the folder itself)', () => {
		expect([
			C.isRoom({ petal_cloud: { on: true } }),
			C.isRoom({ data: { petal_cloud: { on: true } } }),
			C.isRoom({ petal_cloud: { on: false } }),
			C.isRoom({}),
			C.isRoom(null)
		]).toEqual([true, true, false, false, false]);
		const folders = [{ id: 'f1', petal_cloud: { on: true } }, { id: 'f2', petal_cloud: null }];
		expect([C.roomIn(folders, 'f1'), C.roomIn(folders, 'f2'), C.roomIn(folders, null), C.roomIn(null, 'f1')]).toEqual([
			true,
			false,
			false,
			false
		]);
		expect([C.folderKnown(folders, 'f2'), C.folderKnown(folders, 'f9'), C.folderKnown([], null)]).toEqual([true, false, true]);
	});
});

describe('the pickers', () => {
	it('every model in a room, the local ones anywhere else', () => {
		expect(C.pickable([local, cloud, unplaced], here(true)).map((m) => m.id)).toEqual(['petal', 'cloudy', 'odd']);
		expect(C.pickable([local, cloud, unplaced], here(false)).map((m) => m.id)).toEqual(['petal']);
		expect(C.pickable(null, here(true))).toEqual([]);
	});
	it('chosen models may stand: a cloud one (or a machine\'s agent) only in a room', () => {
		const models = [local, cloud];
		expect(C.allPickable(['petal'], models, here(false))).toBe(true);
		expect(C.allPickable(['cloudy'], models, here(false))).toBe(false);
		expect(C.allPickable(['cloudy', ''], models, here(true))).toBe(true);
		expect([C.allPickable(['agent:m:x:y'], models, here(false)), C.allPickable(['agent:m:x:y'], models, here(true))]).toEqual([false, true]);
	});
	it('a chat\'s place, compared whole (nothing set twice)', () => {
		expect(C.sameHere(here(true), here(true))).toBe(true);
		expect(C.sameHere(here(true), here(true, false))).toBe(false);
		expect(C.sameHere(C.NOWHERE, here(false))).toBe(true);
	});
});

describe('stamps', () => {
	it('a chat that ever held a cloud turn · a reply the cloud wrote', () => {
		expect([C.chatTouched({ chat: { petal_cloud_touched: true } }), C.chatTouched({ petal_cloud_touched: true }), C.chatTouched({ chat: {} })]).toEqual([
			true,
			true,
			false
		]);
		expect([
			C.cloudTurn({ role: 'assistant', petal_cloud: { turn: true } }),
			C.cloudTurn({ role: 'assistant', petal_cloud: { room: 'f1' } }),
			C.cloudTurn({ role: 'user', petal_cloud: { turn: true } })
		]).toEqual([true, false, false]);
	});
	it('a pair\'s half, its peek', () => {
		expect([C.pairOf({ petal_cloud_pair: { of: 'u', shown: false } }), C.pairOf({ petal_cloud_pair: null }), C.pairOf({})]).toEqual([
			{ of: 'u', shown: false },
			null,
			null
		]);
		expect(C.pairPeek('  petal\n\nhere   now ')).toBe('petal here now');
		expect(C.pairPeek('x'.repeat(100), 10)).toBe('xxxxxxxxx…');
	});
});

describe('the pair', () => {
	const history = (doneReply: boolean, herPair = true) => ({
		currentId: 'p2',
		messages: {
			u1: { id: 'u1', parentId: null, role: 'user', content: 'hi', childrenIds: ['c1'] },
			c1: { id: 'c1', parentId: 'u1', role: 'assistant', content: 'cloud', petal_cloud: { turn: true }, childrenIds: ['u2'], done: true },
			u2: {
				id: 'u2',
				parentId: 'c1',
				role: 'user',
				content: 'petal, come',
				childrenIds: ['p2'],
				...(herPair ? { petal_cloud_pair: { reply: 'p2', shown: false } } : {})
			},
			p2: { id: 'p2', parentId: 'u2', role: 'assistant', content: 'petal here', done: doneReply, petal_cloud_pair: { of: 'u2', shown: false } }
		}
	});
	it('her message heads it, Petal\'s reply folds into it once she\'s done', () => {
		const h = history(true);
		expect(C.pairState(h, 'u2', new Set())).toMatchObject({ key: 'u2', head: true, folded: true, hide: false, herId: 'u2', replyId: 'p2' });
		expect(C.pairState(h, 'p2', new Set())).toMatchObject({ key: 'u2', head: false, folded: true, hide: true });
		expect([C.pairState(h, 'u1', new Set()), C.pairState(h, 'c1', new Set())]).toEqual([null, null]);
	});
	it('still writing: open · opened for the tab: open', () => {
		expect(C.pairState(history(false), 'u2', new Set())?.folded).toBe(false);
		expect(C.pairState(history(true), 'p2', new Set(['u2']))?.hide).toBe(false);
	});
	it('a reply of Petal\'s beside a cloud\'s answer folds alone', () => {
		expect(C.pairState(history(true, false), 'p2', new Set())).toMatchObject({ key: 'p2', head: true, folded: true, herId: null });
	});
	it('the reply shown on the branch now', () => {
		expect(C.replyOnBranch(history(true), 'u2')?.id).toBe('p2');
		expect(C.replyOnBranch({ currentId: 'u2', messages: history(true).messages }, 'u2')).toBe(null);
	});
	it('her tap opens it for the tab, one more folds it again', () => {
		C.togglePair('u2');
		expect(get(C.pairOpen).has('u2')).toBe(true);
		expect(JSON.parse(kept.get(C.PAIR_OPEN_KEY) ?? '[]')).toContain('u2');
		C.togglePair('u2');
		expect(get(C.pairOpen).has('u2')).toBe(false);
	});
});

describe('her voice in a room', () => {
	it('marks its requests (the voice service keeps no pairs of them)', () => {
		C.petalCloudHere.set({ ...C.NOWHERE });
		expect(C.cloudVoiceHeader()).toEqual({});
		C.petalCloudHere.set({ ...C.NOWHERE, room: true, folderId: 'f1' });
		expect(C.cloudVoiceHeader()).toEqual({ 'X-Petal-Cloud': 'touched' });
		C.petalCloudHere.set({ ...C.NOWHERE, touched: true });
		expect(C.cloudVoiceHeader()).toEqual({ 'X-Petal-Cloud': 'touched' });
		C.petalCloudHere.set({ ...C.NOWHERE });
	});
});

// 🧪 A-SKIN (dec 30) · every ask for her voice on the page says where it is: the call's sentences and the previews
// (synthesizeOpenAISpeech) wear the room's mark as her stream and her clips do, and name the chat they belong to, so a
// cloud room's words are kept nowhere even if one of the two is missing
describe('every ask for her voice', () => {
	const asked: { url: string; headers: Record<string, string>; body: Record<string, unknown> }[] = [];
	const hear = async (...args: unknown[]) => {
		const { synthesizeOpenAISpeech } = await import('$lib/apis/audio');
		asked.length = 0;
		vi.stubGlobal('fetch', async (url: string, init: { headers: Record<string, string>; body: string }) => {
			asked.push({ url: String(url), headers: init.headers, body: JSON.parse(init.body) });
			return { ok: true, json: async () => ({}) };
		});
		await (synthesizeOpenAISpeech as (...a: unknown[]) => Promise<unknown>)(...args);
		return asked[0];
	};
	it('in a room: the mark and the chat, beside the words', async () => {
		C.petalCloudHere.set({ ...C.NOWHERE, room: true, folderId: 'f1' });
		const a = await hear('stand-in', 'lantern', 'hello there', undefined, 'chat-1');
		expect(a.headers['X-Petal-Cloud']).toBe('touched');
		expect(a.body).toEqual({ input: 'hello there', voice: 'lantern', petal: { chat_id: 'chat-1' } });
		C.petalCloudHere.set({ ...C.NOWHERE });
	});
	it('anywhere else: no mark · no chat known (a preview in Settings), nothing said of one', async () => {
		const a = await hear('stand-in', 'lantern', 'hello there', 'tts-1');
		expect('X-Petal-Cloud' in a.headers).toBe(false);
		expect(a.body).toEqual({ input: 'hello there', voice: 'lantern', model: 'tts-1' });
	});
	it('the call hands its chat over, a clip names its chat, a tapped line too · each beside the mark', () => {
		expect(read('src/lib/components/chat/MessageInput/CallOverlay.svelte')).toMatch(
			/synthesizeOpenAISpeech\(\s*getAccessToken\(\),\s*getVoiceId\(\),\s*content,\s*undefined,\s*chatId\s*\)/
		);
		const stream = read('src/lib/utils/petalStream.ts');
		const clip = stream.slice(stream.indexOf('async function speechClip('), stream.indexOf('async function speechClip(') + 1200);
		expect(clip).toMatch(/\.\.\.cloudVoiceHeader\(\)/);
		expect(clip).toMatch(/a\.chat_id \? \{ chat_id: a\.chat_id \} : \{\}/);
		expect(read('src/lib/utils/petal-voice.ts')).toMatch(/chat_id: \(mid && replies\.get\(mid\)\?\.meta\?\.\(\)\?\.chat_id\) \|\| null/);
		// no ask for her voice leaves the page without the mark
		for (const f of ['src/lib/apis/audio/index.ts', 'src/lib/utils/petalStream.ts'])
			for (const [, near] of read(f).matchAll(/\/speech(?:\/petal)?`, \{([\s\S]{0,420}?)body:/g)) expect(near, f).toContain('cloudVoiceHeader()');
	});
});

describe('the move-in question', () => {
	it('asked once, answered once (a second ask ends the first as a no)', async () => {
		const first = C.askMoveIn();
		const second = C.askMoveIn();
		expect(await first).toBe(false);
		get(C.moveAsk)?.resolve(true);
		expect(await second).toBe(true);
		expect(get(C.moveAsk)).toBe(null);
	});
	it('reads our codes off an error', () => {
		expect([C.codeOf({ detail: { code: 'cloud_room_ask' } }), C.codeOf({ code: 'cloud_outside_room' }), C.codeOf({ detail: 'x' })]).toEqual([
			'cloud_room_ask',
			'cloud_outside_room',
			null
		]);
	});
});

describe('the page', () => {
	it('every picker reads the room: the chat\'s, her @ list, the pinned list, a folder\'s defaults, a new chat\'s defaults', () => {
		expect(read('src/lib/components/chat/ModelSelector.svelte')).toMatch(/offered = pickable\(\$models \?\? \[\], pickHere\)/);
		expect(read('src/lib/components/chat/ModelSelector.svelte')).toMatch(/pickHere\?\.known === false/);
		expect(read('src/lib/components/chat/MessageInput/Commands/AtCommands.svelte')).toMatch(/pickable\(\$models \?\? \[\], \$cloudHere\)/);
		expect(read('src/lib/components/chat/MessageInput/Commands/Models.svelte')).toMatch(/pickable\(\$m \?\? \[\], \$here\)/);
		expect(read('src/lib/components/layout/Sidebar/PinnedModelList.svelte')).toMatch(/isLocal\(/);
		expect(read('src/lib/components/layout/Sidebar/Folders/FolderModal.svelte')).toMatch(/cloud\.on \|\| isLocal\(m\)/);
		expect(read('src/lib/components/chat/Chat.svelte')).toMatch(/pickable\(\$models \?\? \[\], get\(petalCloud\)\)/);
	});
	it('a cloud reply: no thumbs, no mends, no voice, no marks · never picked, never auto-mended', () => {
		const r = read('src/lib/components/chat/Messages/ResponseMessage.svelte');
		expect(r).toMatch(/\$: cloudReply = cloudTurn\(message\)/);
		for (const guard of ['!cloudReply && !isTemporaryChatId', '!readOnly && !cloudReply && !speakerByName', 'canMend =\n\t\t!cloudReply'])
			expect(r).toContain(guard);
		const c = read('src/lib/components/chat/Chat.svelte');
		expect(c).toMatch(/if \(!reply \|\| cloudTurn\(reply\)\) return null/);
		expect(c).toMatch(/turnModels\.some\(\(id\) => !isLocal/);
	});
	it('the move door asks (every move path goes through it) · hush keeps no pin in a room', () => {
		expect(read('src/lib/apis/chats/index.ts')).toMatch(/codeOf\(err\) === MOVE_ASK_CODE/);
		expect(read('static/static/petal/hush.js')).toMatch(/window\.__petalCloudRoom === true\) return rawFetch/);
	});
});
