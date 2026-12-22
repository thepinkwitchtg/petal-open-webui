// 🧪 A-BLOOM · her same thumb again takes it back, in the thumbs queue: the verdict leaves with rating null and which
// thumb it was, wakes no whisper (a whisper still on its way for it lets go), asks no tags, ends the feedback, and is
// owed its own little word ("👍🏻 undone" · "👎🏻 undone", said once it lands; a thanks still owed by the thumb it takes
// back is let go) · a thumb that never left the page is taken back right there (nothing sent) · a reload keeps which
// thumb it was · the rig's `nothing` (no row ever held it) lands like a row
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
const toast = Object.assign(vi.fn(), { message: vi.fn(), success: vi.fn(), error: vi.fn(), dismiss: vi.fn() });
vi.mock('svelte-sonner', () => ({ toast }));
vi.mock('$lib/utils/petal-toast-touch', () => ({ PETAL_TOAST_MS: { action: 8000 } }));
vi.mock('$lib/utils/petal-type', () => ({ typeMs: () => 0 }));
vi.mock('$lib/utils/petal-auth', () => ({ petalToken: () => 'stand-in', petalSignedIn: () => true, petalAuth: () => ({}) }));

const store = new Map<string, string>();
vi.stubGlobal('localStorage', {
	getItem: (k: string) => (store.has(k) ? (store.get(k) as string) : null),
	setItem: (k: string, v: string) => void store.set(k, String(v)),
	removeItem: (k: string) => void store.delete(k)
});

const T = await import('$lib/utils/petal-thumbs');
const { get } = await import('svelte/store');

const g = globalThis as unknown as { window?: unknown };
type Sent = { url: string; body: Record<string, any> };
let sent: Sent[] = [];
let answer: (body: Record<string, any>) => Record<string, unknown> = (b) => ({ feedback_id: 'f-1', annotation: b.annotation });
const hush = { thumb: vi.fn(() => true), unthumb: vi.fn(() => true) };

const verdict = (over: Partial<import('$lib/utils/petal-thumbs').Verdict> = {}) => ({
	chat_id: 'c-1',
	message_id: 'm-1',
	feedback_id: null,
	annotation: { rating: 1 },
	model_id: 'petal-card',
	sibling_model_ids: null,
	meta: {},
	...over
});
const settle = async () => {
	for (let i = 0; i < 6; i++) await new Promise((r) => setTimeout(r, 0));
};
const said = () => toast.success.mock.calls.map((c) => c[0]);

beforeEach(() => {
	sent = [];
	store.clear();
	toast.success.mockClear();
	toast.message.mockClear();
	hush.thumb.mockClear();
	hush.unthumb.mockClear();
	answer = (b) => ({ feedback_id: 'f-1', annotation: b.annotation });
	g.window = { petalHush: hush };
	vi.stubGlobal(
		'fetch',
		vi.fn(async (url: string, init: { body: string }) => {
			const body = JSON.parse(init.body);
			sent.push({ url, body });
			return { ok: true, status: 200, json: async () => answer(body) };
		})
	);
});

describe('her thumb taken back', () => {
	it('leaves as no verdict, wakes nothing, asks no tags, says "👍🏻 undone" once it lands', async () => {
		T.thumbVerdict(verdict({ message_id: 'm-up', thumb: true, note: true, askTags: true }));
		await settle();
		expect(hush.thumb).toHaveBeenCalledTimes(1); // her 👍🏻 woke its whisper
		expect(said()).toEqual([T.THANKS]);
		T.thumbVerdict(
			verdict({ message_id: 'm-up', feedback_id: 'f-1', annotation: { rating: null, reason: null, details: null, comment: 'kept' }, clear: 1 })
		);
		expect(hush.thumb).toHaveBeenCalledTimes(1); // no whisper for taking it back
		expect(hush.unthumb).toHaveBeenCalledWith({ chatId: 'c-1', messageId: 'm-up' });
		await settle();
		const last = sent[sent.length - 1].body;
		expect(last.annotation).toEqual({ rating: null, reason: null, details: null, comment: 'kept' });
		expect(last.feedback_id).toBe('f-1');
		expect(sent.filter((s) => s.url.endsWith('/petal/thumbs/tags'))).toHaveLength(1); // only her first thumb's tag step
		await new Promise((r) => setTimeout(r, 1900)); // the thanks keeps its ~1.8 s, then her undo
		expect(said()).toEqual([T.THANKS, T.UNDONE_UP]);
		expect(get(T.thumbMarks)['m-up']?.rating ?? null).toBeNull();
	});

	it('a 👎🏻 taken back says "👎🏻 undone", and a thanks still owed is let go with it', async () => {
		answer = () => ({ feedback_id: 'f-2', annotation: { rating: null } });
		T.thumbVerdict(verdict({ message_id: 'm-down', feedback_id: 'f-2', annotation: { rating: -1 }, thumb: true }));
		T.thumbVerdict(verdict({ message_id: 'm-down', feedback_id: 'f-2', annotation: { rating: null }, clear: -1 }));
		await settle();
		expect(said()).toEqual([T.UNDONE_DOWN]); // never a thanks for a verdict that's gone
	});

	it('a thumb that never left the page is taken back right there: nothing sent', async () => {
		g.window = undefined; // the queue holds it: nothing flies
		T.thumbVerdict(verdict({ message_id: 'm-local', thumb: true }));
		g.window = { petalHush: hush };
		T.thumbVerdict(verdict({ message_id: 'm-local', annotation: { rating: null }, clear: 1 }));
		await settle();
		expect(sent.filter((s) => s.body.message_id === 'm-local')).toHaveLength(0);
		expect(said()).toEqual([T.UNDONE_UP]);
		expect(get(T.thumbMarks)['m-local']).toBeUndefined();
		expect(store.get('petal-thumbs') ?? '').not.toContain('m-local');
	});

	it('the rig’s `nothing` (no row ever held it) lands like a row', async () => {
		answer = () => ({ feedback_id: null, annotation: { rating: null }, nothing: true });
		T.thumbVerdict(verdict({ message_id: 'm-none', feedback_id: 'f-9', annotation: { rating: null }, clear: 1 }));
		await settle();
		expect(sent.filter((s) => s.body.message_id === 'm-none')).toHaveLength(1); // landed once, never tried again
		expect(said()).toEqual([T.UNDONE_UP]);
		expect(get(T.thumbMarks)['m-none']?.state).toBe('saved');
	});

	it('a reload keeps which thumb she took back (its word, never words of hers)', () => {
		g.window = undefined;
		T.thumbVerdict(verdict({ message_id: 'm-kept', feedback_id: 'f-3', annotation: { rating: null, comment: 'mine' }, clear: -1 }));
		const kept = JSON.parse(store.get('petal-thumbs') as string);
		const item = kept.items.find((x: { m: string }) => x.m === 'm-kept');
		expect(item.cl).toBe(-1);
		expect(item.v).toEqual({ rating: null });
		expect(JSON.stringify(kept)).not.toContain('mine');
	});

	it('a pick or a thumb never wears the undo', () => {
		expect(T.whisperFor(verdict({ clear: 1 }))).toBe(false);
		expect(T.unwhisperFor(verdict({ thumb: true }))).toBe(false);
		expect(T.unwhisperFor(verdict({ clear: -1 }))).toBe(true);
	});
});
