import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
import { WEBUI_API_BASE_URL } from '$lib/constants';

// 📜 A53 · Petal names her chats (backend: utils/petal_titles.py · routers/petal_titles.py) · admin only (her rig)

export type TitleAsk = {
	by: 'yours' | 'shipped'; // her copy (Petal-App-Data/petal-open-webui/titles.md) or the fork's neutral words
	text: string; // the file she edits, comments included
	shipped: string; // the shipped words, for "start from the shipped words again"
	words_empty: boolean; // her copy says nothing: no titles at all
	identical: boolean; // her copy is still byte for byte the shipped words
	stale: boolean; // her copy came from shipped words that moved since
	from_sha: string | null;
	shipped_sha: string;
	path: string;
	moved?: string | null; // after letting go: where her copy went (let-go/…)
	slots: string[];
	max_chars: number;
};

export type TitleRow = {
	index: number; // its place in the chat's history (what restore takes)
	title: string;
	at: number;
	by: 'before' | 'petal' | 'renamed' | 'restored' | 'changed';
	why?: string;
	turns?: number;
	current?: boolean;
};

export type ChatTitles = {
	chat_id: string;
	title: string;
	on: boolean;
	turns_every: number;
	gap_h: number;
	older: boolean;
	legacy: boolean; // from before titles grew
	locked: { at: number; why: 'renamed' | 'restored' | 'changed' } | null;
	evolve: boolean;
	grows: boolean;
	next: string | null; // 'now' · 'N more replies' · why not
	turns: number;
	writing: boolean;
	last: { title: string; at: number; turns: number; why: string } | null;
	failed: { at: number; why: string } | null;
	history: TitleRow[]; // newest first
	ask: { by: 'yours' | 'shipped'; silent: boolean };
};

const call = async <T>(path: string, token: string, init: RequestInit = {}): Promise<T> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/titles${path}`, {
		...init,
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			...petalAuth(token),
			...(init.headers ?? {})
		}
	});
	if (!res.ok) {
		let why = `${res.status}`;
		try {
			why = (await res.json())?.detail ?? why;
		} catch {
			/* the status says enough */
		}
		throw new Error(why);
	}
	return res.json();
};

export const getTitleAsk = (token: string) => call<TitleAsk>('/ask', token);
export const putTitleAsk = (token: string, text: string) =>
	call<TitleAsk>('/ask', token, { method: 'PUT', body: JSON.stringify({ text }) });
export const letGoTitleAsk = (token: string) => call<TitleAsk>('/ask', token, { method: 'DELETE' });

export const getChatTitles = (token: string, chatId: string) =>
	call<ChatTitles>(`/chat/${encodeURIComponent(chatId)}`, token);
export const restoreChatTitle = (token: string, chatId: string, index: number) =>
	call<ChatTitles>(`/chat/${encodeURIComponent(chatId)}/restore`, token, {
		method: 'POST',
		body: JSON.stringify({ index })
	});
export const setChatTitleEvolve = (token: string, chatId: string, on: boolean) =>
	call<ChatTitles>(`/chat/${encodeURIComponent(chatId)}/evolve`, token, {
		method: 'POST',
		body: JSON.stringify({ on })
	});
export const askTitleNow = (token: string, chatId: string) =>
	call<{ state: string }>(`/chat/${encodeURIComponent(chatId)}/now`, token, { method: 'POST' });
