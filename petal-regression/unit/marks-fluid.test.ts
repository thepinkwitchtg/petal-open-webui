// 🧪 A-FLUID (dec 31) · her ✧ marks are drawn first and saved after (lily: "the orbits/climax reporting slowly … this needs
// to be restored for fluidity"): a mark shows in her tap's own task, under a pending id until the rig names it, its
// writes leave one after another in the order she tapped, a write that fails takes the mark back with one quiet line,
// and no pending id ever reaches the rig · the chip lets go of a window at once, and keeps a status she ends until the
// rig's read brings the window its end opens · stand-ins only: the rig's api is mocked here, nothing leaves
import { get } from 'svelte/store';
import { beforeEach, describe, expect, it, vi } from 'vitest';

type Body = Record<string, unknown>;
type Call = { body: Body; resolve: (v: { id: string }) => void; reject: (e: unknown) => void };
const calls: Call[] = [];
let nextId = 0;

vi.mock('$lib/utils/petal-auth', () => ({ petalAuth: {}, petalSignedIn: () => true, petalToken: () => 'stand-in' }));
vi.mock('svelte-sonner', () => ({ toast: { message: vi.fn(), error: vi.fn(), success: vi.fn() } }));
vi.mock('$lib/apis/chats', () => ({
	getChatById: vi.fn(),
	getChatPinnedStatusById: vi.fn(),
	toggleChatPinnedStatusById: vi.fn(),
	updateChatFolderIdById: vi.fn()
}));
vi.mock('$lib/stores/chatList', () => ({ refreshSidebar: vi.fn() }));
vi.mock('$lib/utils/chatId', () => ({ isSavedChatId: () => false })); // a temp chat: no read of the rig's marks
vi.mock('$lib/apis/petal-markers', () => ({
	getMarkers: vi.fn(async () => []),
	getMarkersNow: vi.fn(async () => null),
	postMarker: vi.fn(
		(_token: string, body: Body) =>
			new Promise((resolve, reject) => {
				calls.push({ body, resolve, reject });
			})
	),
	postStrain: vi.fn(),
	postTrip: vi.fn(),
	undoStrain: vi.fn()
}));

const K = await import('$lib/utils/petal-markers');
const { toast } = await import('svelte-sonner');

const settle = () => new Promise((r) => setTimeout(r, 0));
/** the rig answers the oldest write still waiting */
const answer = async (id = `ev-${++nextId}`) => {
	await settle();
	const c = calls.shift();
	expect(c, 'a write was waiting').toBeTruthy();
	c!.resolve({ id });
	await settle();
	return c!.body;
};
const refuse = async (why = 'the rig is away') => {
	await settle();
	const c = calls.shift();
	expect(c, 'a write was waiting').toBeTruthy();
	c!.reject(new Error(why));
	await settle();
	return c!.body;
};
const marks = (chat: string) => get(K.marksFor(chat));
let chat = 0;
const newChat = () => `local:stand-in-${++chat}`;

beforeEach(async () => {
	while (calls.length) await answer();
	vi.mocked(toast.message).mockClear();
	K.marksFailed.set(null);
});

describe('✧ drawn first, saved after', () => {
	it('an orbit shows in her tap’s own task, under a pending id, then wears the rig’s', async () => {
		const c = newChat();
		const p = K.castOrbit(c, 'm1');
		const drawn = marks(c).m1?.orbit;
		expect(drawn?.id).toMatch(/^pending-orbit-/);
		expect(drawn?.outcome).toBeNull();
		const body = await answer('orbit-1');
		expect(body).toMatchObject({ kind: 'orbit', outcome: null, temp: true }); // a temp chat: kept without a link (contract 0)
		await expect(p).resolves.toBe('orbit-1');
		expect(marks(c).m1?.orbit?.id).toBe('orbit-1');
	});

	it('a write that fails takes the orbit back, with one quiet line', async () => {
		const c = newChat();
		const p = K.castOrbit(c, 'm1');
		expect(marks(c).m1?.orbit).toBeTruthy();
		const caught = p.catch((e) => e);
		await refuse();
		const e = await caught;
		expect(marks(c).m1).toBeUndefined();
		expect(K.toldAlready(e)).toBe(true);
		expect(get(K.marksFailed)?.line).toMatch(/^✧ orbit · not kept: .*the rig is away/);
		expect(vi.mocked(toast.message)).toHaveBeenCalledTimes(1);
	});

	it('held, then leaked, at once on the page, and in that order on the rig', async () => {
		const c = newChat();
		const cast = K.castOrbit(c, 'm1');
		await answer('orbit-2');
		await cast;
		const a = K.setOutcome('orbit-2', 'held');
		expect(marks(c).m1?.orbit?.outcome).toBe('held');
		const b = K.setOutcome('orbit-2', 'leaked');
		expect(marks(c).m1?.orbit?.outcome).toBe('leaked');
		await settle();
		expect(calls.length).toBe(1); // the second leaves once the first is answered
		expect((await answer()).fields).toEqual({ outcome: 'held' });
		expect((await answer()).fields).toEqual({ outcome: 'leaked' });
		await Promise.all([a, b]);
		expect(marks(c).m1?.orbit?.outcome).toBe('leaked');
	});

	it('an outcome the rig refuses goes back to what it was', async () => {
		const c = newChat();
		const cast = K.castOrbit(c, 'm1');
		await answer('orbit-3');
		await cast;
		const p = K.setOutcome('orbit-3', 'held').catch((e) => e);
		expect(marks(c).m1?.orbit?.outcome).toBe('held');
		await refuse();
		expect(K.toldAlready(await p)).toBe(true);
		expect(marks(c).m1?.orbit?.outcome).toBeNull();
		expect(vi.mocked(toast.message)).toHaveBeenCalledTimes(1);
	});

	it('a tap on a mark still pending waits for its real id: no pending id ever reaches the rig', async () => {
		const c = newChat();
		const cast = K.castOrbit(c, 'm1');
		const pendingId = marks(c).m1!.orbit!.id;
		const out = K.setOutcome(pendingId, 'held');
		expect(marks(c).m1?.orbit?.outcome).toBe('held');
		await answer('orbit-4');
		await cast;
		const amend = await answer();
		expect(amend).toMatchObject({ kind: 'amend', ref: 'orbit-4', fields: { outcome: 'held' } });
		await out;
		expect(marks(c).m1?.orbit).toMatchObject({ id: 'orbit-4', outcome: 'held' });
	});

	it('an orbit becomes a climax in the tap’s frame; the void names the orbit by its real id', async () => {
		const c = newChat();
		void K.castOrbit(c, 'm1');
		const cur = marks(c).m1!;
		const p = K.markAs(c, 'm1', cur, 'climax');
		expect(marks(c).m1?.orbit).toBeUndefined();
		expect(marks(c).m1?.climax?.id).toMatch(/^pending-climax-/);
		await answer('orbit-5');
		expect(await answer('climax-5')).toMatchObject({ kind: 'climax' });
		expect(await answer()).toMatchObject({ kind: 'void', ref: 'orbit-5', reason: 'it was a climax' });
		await p;
		expect(marks(c).m1?.climax?.id).toBe('climax-5');
	});

	it('a climax the rig refuses puts the orbit back as it was', async () => {
		const c = newChat();
		const cast = K.castOrbit(c, 'm1');
		await answer('orbit-6');
		await cast;
		const cur = marks(c).m1!;
		const p = K.markAs(c, 'm1', cur, 'climax').catch((e) => e);
		expect(marks(c).m1?.climax).toBeTruthy();
		await refuse();
		expect(K.toldAlready(await p)).toBe(true);
		expect(marks(c).m1).toEqual({ orbit: { id: 'orbit-6', at: cur.orbit!.at, outcome: null } });
	});

	it('unflag leaves the view at once, and comes back if the rig refuses', async () => {
		const c = newChat();
		const cast = K.castOrbit(c, 'm1');
		await answer('orbit-7');
		await cast;
		const p = K.unflagMark(c, 'm1', 'orbit', 'orbit-7').catch((e) => e);
		expect(marks(c).m1).toBeUndefined();
		expect(await refuse()).toMatchObject({ kind: 'void', ref: 'orbit-7' });
		expect(K.toldAlready(await p)).toBe(true);
		expect(marks(c).m1?.orbit?.id).toBe('orbit-7');
	});
});

describe('🌙 the chip lets go at once', () => {
	const win = (id: string, source: 'status' | 'manual' | 'orbit' = 'manual') => ({
		id, source, label: null, note: null, opens_at: 1, closes_at: 9e9, closed_by: 'auto' as const, temp: false, outcome: null
	});
	const status = { id: 'st-1', substance: 'stand-in', label: 'stand-in', emoji: '🌙', taken_at: 1, end: null } as never;
	const now = () => ({ now: 2, status, also: [], integration: win('w-1'), integrations: [win('w-1'), win('w-2')], last_dose: {}, table: [] });

	it('a window she closes leaves the chip in her tap’s frame; one the rig refuses comes back', async () => {
		K.markersNow.set(now() as never);
		const p = K.writeMarker({ kind: 'integration.end', ref: 'w-1' }).catch((e) => e);
		expect(get(K.markersNow)?.integration).toBeNull();
		expect(get(K.markersNow)?.integrations?.map((w) => w.id)).toEqual(['w-2']);
		await refuse();
		await p;
		expect(get(K.markersNow)?.integration?.id).toBe('w-1');
	});

	it('a status she ends stays until the rig’s read brings the window its end opens', async () => {
		K.markersNow.set(now() as never);
		const p = K.writeMarker({ kind: 'status.end', ref: 'st-1' });
		expect(get(K.markersNow)?.status?.id).toBe('st-1');
		await answer();
		await p;
	});

	it('an orbit’s window takes her outcome at once, and gives it back if the rig refuses', async () => {
		K.markersNow.set({ ...now(), integration: win('o-9', 'orbit'), integrations: [win('o-9', 'orbit')] } as never);
		const p = K.setOutcome('o-9', 'leaked').catch((e) => e);
		expect(get(K.markersNow)?.integration?.outcome).toBe('leaked');
		await refuse();
		await p;
		expect(get(K.markersNow)?.integration?.outcome).toBeNull();
	});
});
