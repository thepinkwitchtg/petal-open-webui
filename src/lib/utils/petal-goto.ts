// 🌸 A61 · a goto to a message (the diary's jumps to a climax or an orbit, a search result) never moves her
// selection. on the path she chose it only scrolls there; on a branch she isn't on it says so and asks first, and
// her yes shows that branch where she last wrote on it (never "the newest regen at every turn"). nothing is saved
// either way: only her own next act (a send, an edit, her sibling arrows) writes a selection.

type Msg = { parentId?: string | null; childrenIds?: string[]; timestamp?: number } | undefined;
type History = { messages: Record<string, Msg>; currentId: string | null };

/** is the message on the path she has chosen (the message she's at, and every message above it)? */
export function onPath(history: History | null | undefined, id: string): boolean {
	if (!history?.messages || !id) return false;
	const seen = new Set<string>();
	let cur: string | null = history.currentId ?? null;
	while (cur && !seen.has(cur)) {
		if (cur === id) return true;
		seen.add(cur);
		cur = history.messages[cur]?.parentId ?? null;
	}
	return false;
}

/** where her yes lands on another branch: under the message, the leaf she wrote on last (the latest stamp wins;
 *  on a tie, the leaf first met), so the turns below follow the branch she lived, not the newest sibling */
export function latestLeafUnder(history: History | null | undefined, id: string): string {
	if (!history?.messages?.[id]) return id;
	let best = id;
	let bestAt = -Infinity;
	const seen = new Set<string>();
	const stack = [id];
	while (stack.length) {
		const cur = stack.shift() as string;
		if (seen.has(cur)) continue;
		seen.add(cur);
		const kids = (history.messages[cur]?.childrenIds ?? []).filter((k) => history.messages[k] && !seen.has(k));
		if (kids.length) {
			stack.push(...kids);
			continue;
		}
		const at = Number(history.messages[cur]?.timestamp ?? 0);
		if (at > bestAt) {
			best = cur;
			bestAt = at;
		}
	}
	return best;
}
