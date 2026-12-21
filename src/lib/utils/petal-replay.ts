import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🔁 replay a reply (A62) — the page's side. the rig keeps each reply's exact request (its seed drawn when she set
// none) and stamps the reply with `petal_replay {seed, model, params, wore, request_sha, drawn}`; here: reading the
// stamp, asking for replays on the served names she picks, and saying what came back in plain words. the replays live
// beside the request on the rig (backend/open_webui/utils/petal_replay.py).
// A62c · fair comparisons: a run is her bodies × 1–5 seeds (the same seeds for each) at her temperature or 0, the
// wellspring's quiet gate closed around it (said when it opened on its own); the compare shows the shared opening once
// and where each text parts; she can bring a replay into the chat, beside the reply (only her tap moves the path).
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
export type Temperature = 'hers' | 0;
export type GateWanted = 'closed' | 'open';
export type JobGate = 'closed' | 'open' | 'none' | 'reopened' | null;
/** a text's numbers: its words · the share of its words the reply before already used · her training audit's template
 * score (the share of its 4-word phrases already said in the reply before, on that audit's scale) · a near copy at 0.5 */
export type Metrics = {
	words: number;
	chars: number;
	overlap_prev: number | null;
	template: number | null;
	near_copy?: boolean;
};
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
	seed?: number | null; // A62c
	temperature?: Temperature;
	run?: string | null;
	exact?: boolean;
	gate?: JobGate;
	cut?: boolean | null;
	usage?: Record<string, unknown>;
	brought?: { message_id: string; at: number } | null;
	metrics?: Metrics;
};
export type ReplayOriginal = {
	content: string;
	against: 'raw' | 'saved';
	cut: boolean;
	finish?: string | null;
	chars?: number;
	metrics?: Metrics;
};
export type GateStory = {
	wanted: GateWanted;
	state?: 'closed' | 'held' | 'none' | 'open';
	by?: string;
	closed_at?: number;
	opened_at?: number;
	reopened_at?: number;
	after_s?: number;
	reopened_why?: 'limit' | 'opened';
	reopened_by?: string;
	max_s?: number;
	why?: string;
};
export type ReplaySet = {
	id: string;
	at: number;
	served: string[];
	seeds: number[];
	temperature: Temperature;
	gate: GateStory;
	state: 'queued' | 'running' | 'done';
	ended_at?: number | null;
	jobs: string[];
};
export type Tally = Record<'closed' | 'open' | 'reopened', { same: number; of: number }>;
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
	sets?: ReplaySet[];
	match?: Tally;
	previous?: boolean;
};
export type ServedName = { name: string; parent: string | null; adapter: boolean; here: boolean; unlisted?: boolean };
export type Served = { model: string | null; served: ServedName[]; why?: string };

const SHA = /^[0-9a-f]{64}$/;
export const KEEP_RANGE = [1, 36500] as const;
export const MAX_SEEDS = 5;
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
	[
		run.served,
		run.served === here ? 'the same model' : '',
		run.seed !== undefined && run.seed !== null ? `seed ${run.seed}` : '',
		run.temperature === 0 ? 'temperature 0' : '',
		clock(run.started_at ?? run.at)
	]
		.filter(Boolean)
		.join(' · ');

// ── A62c · the compare ────────────────────────────────────────────────────────────────────────────────────────────
/** a text as its words, each keeping the spaces after it (so a split never changes how it reads) */
export const tokens = (text: string): string[] => (text ?? '').match(/\S+\s*/g) ?? [];

/** how many words every text opens with alike (0 when one is empty or they part at once) */
export const sharedCount = (texts: string[]): number => {
	const all = texts.map(tokens);
	if (all.length < 2 || all.some((t) => !t.length)) return 0;
	let n = 0;
	const min = Math.min(...all.map((t) => t.length));
	while (n < min && all.every((t) => t[n].trim() === all[0][n].trim())) n++;
	return n;
};

/** a text split where the compare parts: the shared opening, the word where it parts, the rest */
export const partAt = (text: string, n: number): { opening: string; parting: string; rest: string } => {
	const t = tokens(text);
	return { opening: t.slice(0, n).join(''), parting: t[n] ?? '', rest: t.slice(n + 1).join('') };
};

const share = (x: number | null | undefined) => (x === null || x === undefined ? '' : `${Math.round(x * 100)} %`);

/** a text's numbers in plain words: its length · how many of its words the reply before already used · its template
 * score (and a near copy, said) */
export const metricsWords = (m: Metrics | null | undefined, previous = true): string => {
	if (!m) return '';
	return [
		`${m.words} word${m.words === 1 ? '' : 's'}`,
		m.overlap_prev === null
			? previous
				? ''
				: 'no reply before it'
			: `shares ${share(m.overlap_prev)} of its words with the reply before`,
		m.template === null || m.template === undefined ? '' : `template ${m.template.toFixed(2)}`,
		m.near_copy ? 'a near copy of it' : ''
	]
		.filter(Boolean)
		.join(' · ');
};

/** a body's numbers over its seeds (mean words, mean overlap, mean template) */
export const meanOf = (ms: (Metrics | undefined)[]): Metrics | null => {
	const got = ms.filter(Boolean) as Metrics[];
	if (!got.length) return null;
	const mean = (xs: (number | null)[]) => {
		const v = xs.filter((x): x is number => typeof x === 'number');
		return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
	};
	return {
		words: Math.round(mean(got.map((m) => m.words)) ?? 0),
		chars: Math.round(mean(got.map((m) => m.chars)) ?? 0),
		overlap_prev: mean(got.map((m) => m.overlap_prev)),
		template: mean(got.map((m) => m.template)) // a body's mean over its seeds: no near-copy flag (that's one text's)
	};
};

/** how the gate stood around a run, in plain words · `jobs`: how it stood around each of its replays (an early opening
 * is said either way, and whether it reached any replay) */
export const gateWords = (g: GateStory | null | undefined, jobs: (JobGate | undefined)[] = [], live = false): string => {
	if (!g) return '';
	let opened = '';
	if (g.reopened_at !== undefined) {
		const after = g.after_s ? ` after ${Math.round(g.after_s)} s` : '';
		const why =
			g.reopened_why === 'limit'
				? ' (its time limit ran out)'
				: g.reopened_by
					? ` (${g.reopened_by} closed it next)`
					: g.reopened_why === 'opened'
						? ' (someone opened it)'
						: '';
		const reached = jobs.filter((j) => j === 'reopened').length;
		opened = reached
			? `the gate opened early${after}${why}: ${reached === 1 ? 'one replay was' : `${reached} replays were`} not held alone`
			: `the gate opened${after}${why} as the run ended: every replay was held alone`;
	}
	switch (g.state) {
		case 'closed':
			return (
				opened ||
				(live
					? 'the quiet gate is holding every other ask while it runs, your own turns too'
					: 'the quiet gate held every other ask while it ran (your own turns too), then opened')
			);
		case 'held':
			return opened || `the gate was already closed${g.by ? ` by ${g.by}` : ''}: kept as it was`;
		case 'open':
			return 'the gate left open: her day ran beside it';
		case 'none':
			return g.why ?? 'no quiet gate here: each waited for quiet';
		default:
			return g.wanted === 'closed' ? 'the gate closes when it begins' : '';
	}
};

/** a replay's gate, on its own card */
export const jobGateWords = (g: JobGate | undefined): string =>
	g === 'closed' ? 'held alone by the gate' : g === 'reopened' ? 'the gate had opened: not held alone' : g === 'open' ? 'the gate open' : '';

/** the reply's own bytes again on its own model: matched, the gate closed vs open */
export const tallyWords = (t: Tally | null | undefined): string => {
	if (!t) return '';
	const part = (k: keyof Tally, label: string) => (t[k].of ? `${label} ${t[k].same} of ${t[k].of} matched` : '');
	return [part('closed', 'gate closed:'), part('open', 'gate open:'), part('reopened', 'gate reopened mid-run:')]
		.filter(Boolean)
		.join(' · ');
};

// ── the doors (admin) ─────────────────────────────────────────────────────────────────────────────────────────────
const H = (token: string) => ({ Accept: 'application/json', 'Content-Type': 'application/json', ...petalAuth(token) });
async function call<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/replay${path}`, { ...init, headers: H(token) });
	const body = await res.json().catch(() => ({}));
	if (!res.ok) throw new Error((body as { detail?: string })?.detail ?? `${res.status}`);
	return body as T;
}

export const getReplay = (token: string, sha: string, messageId?: string | null) =>
	call<ReplayView>(token, `/${sha}${messageId ? `?message_id=${encodeURIComponent(messageId)}` : ''}`);
export const replayServed = (token: string, sha: string) => call<Served>(token, `/${sha}/served`);
export type RunOptions = { seeds?: number; temperature?: Temperature; gate?: GateWanted };
export const runReplay = (token: string, sha: string, served: string[], messageId?: string | null, opts: RunOptions = {}) =>
	call<{ run: ReplaySet; queued: { id: string; served: string; seed: number }[] }>(token, `/${sha}/run`, {
		method: 'POST',
		body: JSON.stringify({ served, ...(messageId ? { message_id: messageId } : {}), ...opts })
	});
export const bringReplay = (token: string, sha: string, runId: string, messageId?: string | null) =>
	call<{ message_id: string; of: string; already?: boolean }>(token, `/${sha}/bring`, {
		method: 'POST',
		body: JSON.stringify({ run_id: runId, ...(messageId ? { message_id: messageId } : {}) })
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
	match?: Tally;
	on: boolean;
};
export const replayStatus = (token: string, keepDays?: number | null) =>
	call<ReplayStatus>(token, `/status${keepDays ? `?keep_days=${keepDays}` : ''}`);
export const pruneReplay = (token: string) =>
	call<{ keep_days: number | null; let_go: number; bytes: number }>(token, '/prune', { method: 'POST', body: '{}' });

export const sizeWords = (bytes: number) =>
	bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : bytes >= 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1e3))} KB`;
