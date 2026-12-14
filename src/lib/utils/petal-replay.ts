// 🔁 replay a reply (A62) — the page's side. the rig keeps each reply's exact request (its seed drawn when she set
// none) and stamps the reply with `petal_replay {seed, model, params, wore, request_sha, drawn}`; here: reading the
// stamp, asking for replays on the served names she picks, and saying what came back in plain words. nothing here
// ever writes to a chat: the replays live beside the request on the rig (backend/open_webui/utils/petal_replay.py).
import { WEBUI_API_BASE_URL } from '$lib/constants';

export type ReplayStamp = {
	seed: number | null;
	model: string | null;
	params: Record<string, unknown>;
	wore: unknown;
	request_sha: string;
	drawn?: boolean;
};
export type ReplayVerdict = {
	same: boolean;
	words?: number;
	same_words?: number;
	alike?: number;
	spacing_only?: boolean;
	original_cut?: boolean;
};
export type RunState = 'queued' | 'waiting' | 'running' | 'done' | 'error' | 'stopped';
export type ReplayRun = {
	id: string;
	served: string;
	state: RunState;
	at: number;
	started_at?: number | null;
	ended_at?: number | null;
	ms?: number | null;
	content: string;
	reasoning?: string;
	finish?: string | null;
	tool_calls?: number;
	alone: boolean | null;
	verdict: ReplayVerdict | null;
	against: 'raw' | 'saved' | null;
	why?: string;
};
export type ReplayOriginal = { content: string; against: 'raw' | 'saved'; cut: boolean; finish?: string | null; chars?: number };
export type ReplayView = {
	request_sha: string;
	at: number;
	model: string | null;
	seed: number | null;
	drawn?: boolean;
	params: Record<string, unknown>;
	wore: unknown;
	stream: boolean;
	chat_id: string;
	message_id: string | null;
	original: ReplayOriginal | null;
	runs: ReplayRun[];
};
export type ServedName = { name: string; parent: string | null; adapter: boolean; here: boolean; unlisted?: boolean };
export type Served = { model: string | null; served: ServedName[]; why?: string };

const SHA = /^[0-9a-f]{64}$/;
export const KEEP_RANGE = [1, 36500] as const;
export const PENDING: RunState[] = ['queued', 'waiting', 'running'];

/** the reply's stamp, when the rig wrote one (a 64-hex request sha) · null otherwise */
export const stampOf = (message: unknown): ReplayStamp | null => {
	const s = (message as { petal_replay?: unknown } | null | undefined)?.petal_replay as ReplayStamp | undefined;
	return s && typeof s === 'object' && typeof s.request_sha === 'string' && SHA.test(s.request_sha) ? s : null;
};

/** her keep in whole days (1 … 36500), or null: keep everything */
export const keepDaysOf = (settings: unknown): number | null => {
	const d = (settings as { petalReplay?: { keep_days?: unknown } } | null | undefined)?.petalReplay?.keep_days;
	if (typeof d !== 'number' || !Number.isFinite(d) || d < KEEP_RANGE[0]) return null;
	return Math.min(Math.round(d), KEEP_RANGE[1]);
};

export const pending = (runs: ReplayRun[] | null | undefined) => (runs ?? []).some((r) => PENDING.includes(r.state));

const pct = (x: number) => `${Math.round(x * 100)} %`;

/** a same-model replay against what came back the first time, in plain words · '' when there's nothing to say */
export const verdictWords = (run: Pick<ReplayRun, 'verdict' | 'against' | 'state'>): string => {
	const v = run.verdict;
	if (run.state !== 'done' || !v) return '';
	const tail = [
		run.against === 'saved' ? 'compared with the reply as saved' : '',
		v.original_cut ? 'the first one was cut short' : ''
	]
		.filter(Boolean)
		.join(' · ');
	let head: string;
	if (v.same) head = 'matched exactly';
	else if (v.spacing_only) head = 'the same words, only the spacing differs';
	else if (!v.same_words) head = `parted from the first word · ${pct(v.alike ?? 0)} alike`;
	else
		head = `the same for ${v.same_words} word${v.same_words === 1 ? '' : 's'}, then it parted · ${pct(v.alike ?? 0)} alike`;
	return tail ? `${head} · ${tail}` : head;
};

/** where a replay stands, in plain words */
export const stateWords = (run: Pick<ReplayRun, 'state' | 'why'>): string => {
	switch (run.state) {
		case 'queued':
			return 'waiting its turn';
		case 'waiting':
			return run.why ? `waiting · ${run.why}` : 'waiting for quiet';
		case 'running':
			return 'replaying…';
		case 'done':
			return '';
		default:
			return run.why ?? run.state;
	}
};

export const aloneWords = (alone: boolean | null | undefined): string =>
	alone === true ? 'alone' : alone === false ? 'not alone: something else ran beside it' : '';

const SHORT: Record<string, string> = { max_tokens: 'max', max_completion_tokens: 'max', temperature: 'temp' };

/** the seed and the sampling params as one short line */
export const paramsLine = (v: Pick<ReplayView, 'seed' | 'drawn' | 'params'> | null | undefined): string => {
	if (!v) return '';
	const parts = [v.seed === null || v.seed === undefined ? 'no seed' : `seed ${v.seed}${v.drawn ? ' (drawn)' : ''}`];
	for (const [k, val] of Object.entries(v.params ?? {})) {
		if (val === null || typeof val === 'object') continue;
		parts.push(`${SHORT[k] ?? k} ${val}`);
	}
	return parts.join(' · ');
};

const clock = (t: number | null | undefined) =>
	t ? new Date(t * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '';
export const runLabel = (run: ReplayRun, here: string | null): string =>
	[run.served, run.served === here ? 'the same model' : '', clock(run.started_at ?? run.at)].filter(Boolean).join(' · ');

// ── the doors (admin) ─────────────────────────────────────────────────────────────────────────────────────────────
const H = (token: string) => ({ Accept: 'application/json', 'Content-Type': 'application/json', authorization: `Bearer ${token}` });
async function call<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/replay${path}`, { ...init, headers: H(token) });
	const body = await res.json().catch(() => ({}));
	if (!res.ok) throw new Error((body as { detail?: string })?.detail ?? `${res.status}`);
	return body as T;
}

export const getReplay = (token: string, sha: string, messageId?: string | null) =>
	call<ReplayView>(token, `/${sha}${messageId ? `?message_id=${encodeURIComponent(messageId)}` : ''}`);
export const replayServed = (token: string, sha: string) => call<Served>(token, `/${sha}/served`);
export const runReplay = (token: string, sha: string, served: string[], messageId?: string | null) =>
	call<{ queued: { id: string; served: string }[] }>(token, `/${sha}/run`, {
		method: 'POST',
		body: JSON.stringify({ served, ...(messageId ? { message_id: messageId } : {}) })
	});
export const stopReplay = (token: string, sha: string) =>
	call<{ stopped: number }>(token, `/${sha}/stop`, { method: 'POST', body: '{}' });
export type ReplayStatus = {
	kept: number;
	bytes: number;
	oldest_at: number | null;
	keep_days: number | null;
	would_let_go?: { let_go: number; bytes: number };
	queue: { queued: number; waiting: number; running: number };
	since_boot: Record<string, number>;
	on: boolean;
};
export const replayStatus = (token: string, keepDays?: number | null) =>
	call<ReplayStatus>(token, `/status${keepDays ? `?keep_days=${keepDays}` : ''}`);
export const pruneReplay = (token: string) =>
	call<{ keep_days: number | null; let_go: number; bytes: number }>(token, '/prune', { method: 'POST', body: '{}' });

export const sizeWords = (bytes: number) =>
	bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : bytes >= 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1e3))} KB`;
