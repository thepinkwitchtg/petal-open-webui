import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
import { WEBUI_API_BASE_URL } from '$lib/constants';

// 💗 A54 · the slider comes home by itself (backend: utils/petal_homecoming.py · routers/petal_homecoming.py)
// her own record only: numbers, ids and valve names

// each filter pinned to the heart with 💗 (by id): its slider valves, from where they stood (now 0)
export type Moved = Record<string, Record<string, number>>;

export type Homecoming = {
	at: number; // when (seconds)
	after_s: number; // how long she was away
	by: 'send' | 'pick' | 'thumb' | 'typing'; // what of hers found the gap
	from: Moved;
};

export type HomecomingStatus = {
	on: boolean;
	away_min: number;
	seen_ago_s: number | null; // when she was last seen (a send, a pick, a thumb, typing)
	by: Homecoming['by'] | null;
	watches: { filter: string; name: string; sliders: Record<string, number | null> }[]; // every 💗 filter with a slider
	why: string | null; // nothing to watch, and why
	last_home: Homecoming | null;
	homes: number;
	note_waiting: boolean; // the last homecoming's note waits for the next reply
};

export type Seen = { away_s: number | null; home: boolean; moved: Moved; note: string | null };

const call = async <T>(path: string, token: string, init: RequestInit = {}): Promise<T> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/homecoming${path}`, {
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

/** she's typing: the rig notes it, and after a pause brings her 💗 slider home first */
export const seenTyping = (token: string) =>
	call<Seen>('/seen', token, { method: 'POST', body: JSON.stringify({ by: 'typing' }) });

export const getHomecoming = (token: string) => call<HomecomingStatus>('/status', token);
