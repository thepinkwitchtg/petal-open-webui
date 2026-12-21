// 🌿 item 3 (dec 16) · her kept picks in plain words, as the ledger last said them. the server reads the ledger's own
// record back at every look (utils/petal_path_review.py), so a pick it once refused and has since taken says so
import type { PathPick } from '$lib/apis/petal-diary';

// where a pair the ledger held already came from (its own source names)
const SOURCE: Record<string, string> = {
	pick: 'your pick in the chat',
	thumbs: 'your thumbs',
	continued: 'a pair it found',
	path_review: 'your hand'
};

export const pickWords = (p: Pick<PathPick, 'state' | 'why' | 'ledger'>): string => {
	switch (p.state) {
		case 'held': {
			const how = p.ledger?.how;
			if (how === 'hand') return 'the ledger holds it · a pair by your hand';
			if (how === 'already') {
				const src = p.ledger?.already ?? '';
				return `the ledger holds it · it held this pair already (${SOURCE[src] ?? (src || 'from before')})`;
			}
			if (how === 'replayed') return 'the ledger holds it · taken when it tried your pick again';
			return 'the ledger holds it · your word confirmed it';
		}
		case 'withdrawn':
			return 'taken back later · the ledger keeps your no';
		case 'sent':
			return 'the ledger heard your pick';
		case 'refused': {
			const again = p.ledger?.replay === 'refused';
			const why = (again && p.ledger?.why) || p.why;
			return `the ledger didn’t take it${why ? ` · ${why}` : ''}${again ? ' · nor when it tried again' : ''}`;
		}
		default:
			return `waits for the ledger${p.why ? ` · ${p.why}` : ''}`;
	}
};

// the word it had before the ledger's own record spoke (so a change reads as a story, never a glitch)
export const wasWords = (p: Pick<PathPick, 'state' | 'was'>): string =>
	(p.state === 'held' || p.state === 'withdrawn') && p.was
		? p.was === 'refused'
			? 'once refused'
			: p.was === 'waiting'
				? 'once waiting'
				: ''
		: '';

export const pickTally = (t: Record<string, number> | undefined): string => {
	if (!t) return '';
	const parts = [
		t.held ? `the ledger holds ${t.held}` : '',
		t.sent ? `${t.sent} heard` : '',
		t.waiting ? `${t.waiting} ${t.waiting === 1 ? 'waits' : 'wait'}` : '',
		t.refused ? `${t.refused} not taken` : '',
		t.withdrawn ? `${t.withdrawn} taken back` : ''
	].filter(Boolean);
	return parts.join(' · ');
};
