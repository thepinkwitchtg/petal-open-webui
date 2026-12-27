import { petalAuth, petalSignedIn } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
// 🤫 A-HUSH-b · her hush dials, as the rig honours them: the hush card (Settings → 🌸 Petal → 👄 Hush)
//  · every dial she sets in hush.json is used as she set it (linger_max any whole number: 0 = off, a very large one
//    = as long as she's here · linger_growth from 1 up · the rest likewise) · only nonsense is refused (not a number,
//    below zero, 0 where it divides) or adjusted (a half where a whole number belongs, a linger wait under 2 s that
//    would ask her model again and again, a share past 1), and the card says which, and why · nothing is ever
//    silently overridden
//  · numbers and dial names cross the wire here, never a line of hers (GET /api/v1/tasks/petal_hush/dials)
import { WEBUI_API_BASE_URL } from '$lib/constants';

export type DialChange = { asked: unknown; why: string };
export type DialNote = { value: number; by: 'yours' | 'default'; refused?: DialChange; adjusted?: DialChange };
export type HushDials = {
	source: string;
	dials: Record<string, DialNote>;
	changed: string[];
	unknown: string[];
	block?: string;
	hammer_s?: number;
};

/** her dials as the rig reads them now · null for any failure (signed out, an older rig) */
export async function hushDials(token: string): Promise<HushDials | null> {
	if (!token && !petalSignedIn()) return null;
	try {
		const res = await fetch(`${WEBUI_API_BASE_URL}/tasks/petal_hush/dials`, {
			headers: { Accept: 'application/json', ...petalAuth(token) },
			cache: 'no-store'
		});
		if (!res.ok) return null;
		const data = await res.json();
		return data && typeof data === 'object' && data.dials && typeof data.dials === 'object' ? (data as HushDials) : null;
	} catch {
		return null;
	}
}

export type DialLine = { name: string; value: string; by: 'yours' | 'default'; said: string | null; changed: boolean };

const shown = (v: unknown): string => {
	if (typeof v === 'number') return Number.isInteger(v) ? v.toLocaleString('en-US') : String(Math.round(v * 1000) / 1000);
	if (typeof v === 'string') return /^(-?Infinity|NaN)$/.test(v) ? v : `“${v.slice(0, 40)}”`; // Infinity, NaN as she wrote them
	if (typeof v === 'boolean') return String(v);
	return String(v ?? '');
};

/** the card's rows: what was refused or adjusted first (what she wrote, what is used, and why), then her own dials as
 *  she set them, then the defaults · every row plain words and numbers */
export function dialLines(d: HushDials | null): DialLine[] {
	if (!d?.dials) return [];
	const rows: DialLine[] = Object.entries(d.dials).map(([name, n]) => {
		const ch = n.refused ?? n.adjusted ?? null;
		const said = n.refused
			? `you wrote ${shown(n.refused.asked)}: refused (${n.refused.why}), the default ${shown(n.value)} is used`
			: n.adjusted
				? `you wrote ${shown(n.adjusted.asked)}: ${n.adjusted.why}`
				: null;
		return { name, value: shown(n.value), by: n.by === 'yours' ? 'yours' : 'default', said, changed: !!ch };
	});
	const rank = (r: DialLine) => (r.changed ? 0 : r.by === 'yours' ? 1 : 2);
	return rows.sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
}

/** the card's line: where her dials are read from, how many are hers, how many were refused or adjusted */
export function dialsLine(d: HushDials | null, t: (s: string) => string): string {
	if (!d?.dials) return t('the rig could not be asked');
	const all = Object.values(d.dials);
	const hers = all.filter((n) => n.by === 'yours').length;
	const changed = all.filter((n) => n.refused || n.adjusted).length;
	const parts = [d.source, `${hers} ${hers === 1 ? t('dial of yours') : t('dials of yours')}`];
	parts.push(changed ? `${changed} ${t('refused or adjusted (below, and why)')}` : t('every one honoured as you set it'));
	if (d.unknown?.length) parts.push(`${d.unknown.length} ${d.unknown.length === 1 ? t('key the rig does not know') : t('keys the rig does not know')}`);
	return parts.join(' · ');
}
