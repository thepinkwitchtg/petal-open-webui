import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 💗 A54 · the slider comes home by itself (backend: utils/petal_homecoming.py)
//  · after `away_min` minutes (90 by default) with nothing of her in OWUI (no send, no pick, no typing), her 💗
//    slider (the number valve named for its strength or pull, on every filter pinned to the heart) goes back to 0.
//    the rig does it at the next sign of her (the turn's inlet, a pick, a thumb, this page's typing ping), so a
//    closed tab or a sleeping phone still counts as away, and the turn's own filters already read 0
//  · her setting `petalHomecoming {on, away_min}` (synced with every device she signs in on), Settings → 🌸 Petal
//  · typing pings the rig at most once a minute, real keystrokes only. when a ping brought the slider home, its
//    quiet note shows here and then (one line), and the next reply doesn't say it again; any other homecoming
//    says it as a quiet status on the next reply
import { toast } from 'svelte-sonner';

import { seenTyping, type Seen } from '$lib/apis/petal-homecoming';

export type HomecomingRules = { on: boolean; away_min: number };
export const HOMECOMING_DEFAULTS: HomecomingRules = { on: true, away_min: 90 };
export const AWAY_RANGE = [5, 1440] as const; // minutes · the rig keeps the same range
export const AWAY_CHOICES = [30, 60, 90, 120, 180, 360, 720, 1440];
export const PING_MS = 60_000; // one typing ping a minute at most
const RETRY_MS = 15_000; // a ping that failed may try again sooner

/** her rules over the defaults, kept inside the rig's range */
export const homecomingOf = (settings: unknown): HomecomingRules => {
	const raw = ((settings as Record<string, unknown> | null)?.petalHomecoming ?? {}) as Record<string, unknown>;
	const m = typeof raw.away_min === 'number' ? raw.away_min : Number.NaN;
	return {
		on: typeof raw.on === 'boolean' ? raw.on : HOMECOMING_DEFAULTS.on,
		away_min: Number.isFinite(m)
			? Math.round(Math.min(Math.max(m, AWAY_RANGE[0]), AWAY_RANGE[1]))
			: HOMECOMING_DEFAULTS.away_min
	};
};

/** "90 min", "2 h", "1 day" */
export const awayLabel = (min: number, t: (s: string) => string = (s) => s) =>
	min >= 1440 && min % 1440 === 0
		? `${min / 1440} ${min === 1440 ? t('day') : t('days')}`
		: min >= 120 && min % 60 === 0
			? `${min / 60} ${t('h')}`
			: `${min} ${t('min')}`;

let lastPing = 0;
let inFlight = false;

/** the quiet note, once, as the fork's small toast (one tap or a sideways flick sends it away) */
export const sayHome = (note: string | null | undefined) => {
	if (note) toast.message(note, { id: 'petal-homecoming' });
};

/** she typed in a chat field: at most once a minute, the rig hears she's here (and, after a pause, brings her 💗
 * slider home first) · resolves to what the rig said, or null when no ping went */
export const typed = async (event?: Event | null, token?: string): Promise<Seen | null> => {
	if (event && event.isTrusted === false) return null; // a script's input event is not her
	const now = Date.now();
	if (inFlight || now - lastPing < PING_MS) return null;
	const tok = token ?? petalToken();
	if (!tok && !petalSignedIn()) return null;
	lastPing = now;
	inFlight = true;
	try {
		const got = await seenTyping(tok);
		sayHome(got?.note);
		return got;
	} catch {
		lastPing = now - PING_MS + RETRY_MS;
		return null;
	} finally {
		inFlight = false;
	}
};

/** tests only: forget the last ping */
export const _forgetPing = () => {
	lastPing = 0;
	inFlight = false;
};
