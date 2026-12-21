import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
import { WEBUI_API_BASE_URL } from '$lib/constants';
import type { After, Outcome, Quality } from '$lib/apis/petal-markers';

// 📔 her diary (slice A11) — admin-only router at /api/v1/petal/diary

export type DiaryNote = {
	type: 'note';
	id: string;
	at: number;
	text: string;
	petal_sees: boolean;
	via: string;
	amended: boolean;
};
type Base = { id: string; at: number; amended: boolean; temp: boolean };
export type DiaryOrbit = Base & {
	type: 'orbit';
	outcome: Outcome;
	note: string | null;
	chat_id: string | null;
	message_id: string | null;
};
export type DiaryClimax = Base & {
	type: 'climax';
	quality: Quality;
	after: After;
	note: string | null;
	chat_id: string | null;
	message_id: string | null;
};
export type DiaryTrip = Base & {
	type: 'trip';
	emoji: string;
	label: string;
	substance: string;
	dose: string | null;
	dose_unit: string | null;
	strain: string | null;
	tier: string | null;
	note: string | null;
	end: number | null;
	ended_by: 'manual' | 'auto' | null;
	integration: { opens_at: number; closes_at: number } | null;
	mutated: boolean;
	purged: boolean;
};
// 8b · 🔥 a vow (its start, carrying how it stands) and its end (released or fulfilled)
export type DiaryVow = Base & {
	type: 'vow';
	vow: string;
	words: string;
	until: number;
	total_days: number;
	ended_by: 'release' | 'fulfilled' | null;
	reason: string | null;
	alive: boolean;
	day: number | null;
};
export type DiaryVowEnd = Base & {
	type: 'vow_end';
	vow: string;
	how: 'released' | 'fulfilled';
	reason: string | null;
	days_kept: number;
	total_days: number;
	ref: string;
};
export type DiaryItem = DiaryNote | DiaryOrbit | DiaryClimax | DiaryTrip | DiaryVow | DiaryVowEnd;

const BASE = `${WEBUI_API_BASE_URL}/petal/diary`;

const call = async <T>(token: string, url: string, init: RequestInit = {}): Promise<T> => {
	const res = await fetch(url, {
		...init,
		headers: {
			Accept: 'application/json',
			...(init.body ? { 'Content-Type': 'application/json' } : {}),
			...petalAuth(token)
		}
	});
	const json = await res.json().catch(() => ({}));
	if (!res.ok) throw json?.detail ?? `the diary answered ${res.status}`;
	return json as T;
};

export const getDiaryStream = (
	token: string,
	q: { q?: string; before?: number; limit?: number } = {}
) =>
	call<{ items: DiaryItem[]; more: boolean }>(
		token,
		`${BASE}/stream?${new URLSearchParams(
			Object.entries(q)
				.filter(([, v]) => v !== undefined && v !== null && v !== '')
				.map(([k, v]) => [k, String(v)])
		)}`
	);

export const postDiary = (token: string, body: Record<string, unknown>) =>
	call<{ id: string }>(token, BASE, { method: 'POST', body: JSON.stringify(body) });

// 🌿 A61c · her review of moved paths (utils/petal_path_review.py): cards, put back (dry by default), undo, keep
export type PathSide = { id: string; role: 'user' | 'assistant' | null; preview: string; at: number | null };
export type PathCard = {
	chat_id: string;
	title: string;
	now: PathSide;
	newest: PathSide;
	siblings: boolean;
	parent_id: string | null;
	why: string[];
};
// item 3 (dec 16) · each kept pick as the ledger last said it (its own record read back): held · withdrawn (a later
// no) · sent (heard, its record not read yet) · refused · waiting
export type PathPairState = 'sent' | 'held' | 'withdrawn' | 'refused' | 'waiting';
export type PathLedgerWord = {
	pair_sha12?: string;
	how?: 'hand' | 'already' | 'confirmed' | 'replayed';
	already?: string;
	from?: string;
	at?: string;
	replay?: 'refused';
	why?: string;
};
export type PathPick = {
	chat_id: string;
	title: string | null; // null: the chat is gone
	at: number | null;
	state: PathPairState;
	pair_sha12: string;
	why?: string;
	was?: PathPairState;
	ledger?: PathLedgerWord;
	answer?: { pair_sha12?: string; hand?: true; already?: string };
};
export type PathReview = {
	cards: PathCard[];
	recent: { chat_id: string; title: string; from_id: string; to_id: string; at: number }[];
	totals: Record<string, number>;
	picks?: PathPick[];
	picks_totals?: Record<string, number>;
	ledger?: { record: boolean };
};
export type PathPair = {
	state: PathPairState;
	why?: string;
	pair_sha12: string;
	ledger?: PathLedgerWord;
	answer?: PathPick['answer'];
} | null;

export const getPathReview = (token: string) => call<PathReview>(token, `${BASE}/paths/review`);

export const restorePaths = (token: string, chatIds: string[], dryRun = true) =>
	call<{ results: { chat_id: string; ok: boolean; why?: string }[]; dry_run: boolean }>(token, `${BASE}/paths/restore`, {
		method: 'POST',
		body: JSON.stringify({ chat_ids: chatIds, dry_run: dryRun })
	});

export const undoPath = (token: string, chatId: string) =>
	call<{ ok: boolean; current: string }>(token, `${BASE}/paths/undo`, {
		method: 'POST',
		body: JSON.stringify({ chat_id: chatId })
	});

export const keepPath = (token: string, chatId: string) =>
	call<{ ok: boolean; pair: PathPair }>(token, `${BASE}/paths/keep`, {
		method: 'POST',
		body: JSON.stringify({ chat_id: chatId })
	});
