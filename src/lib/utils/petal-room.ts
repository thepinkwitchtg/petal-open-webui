// ☁️ A-CLOUD-b · a coding room on the page (lily dec 26: swap a cloud brain and do real coding)
//
//  · a room reads its files one of two ways (`data.petal_cloud.files`): in chunks (retrieval, the default) or whole
//    (every room file and attachment in full under its path, up to the room's budget: what didn't fit is named)
//  · a zip dropped into a room's files (or a room's chat) is unpacked by the server into files that keep their paths:
//    the room shows them as a tree, her message as one chip
//  · the server decides everything that reaches a cloud: these are only the page's words for it
//
// the pure pieces are tested in petal-regression/unit/petal-room.test.ts

import { WEBUI_API_BASE_URL } from '$lib/constants';

export type FilesMode = 'chunks' | 'whole';
export const BUDGET_DEFAULT = 96_000;
export const BUDGET_MIN = 1_000;
export const BUDGET_MAX = 1_000_000;

export type ZipItem = {
	type?: string;
	id?: string | null;
	name?: string;
	size?: number;
	petal_path?: string;
	petal_zip?: string;
	petal_zip_id?: string;
	[key: string]: any;
};

export type ZipGroup = { id: string; name: string; items: ZipItem[]; bytes: number };

export type BudgetRow = { path: string; kind?: string; tokens?: number; why?: string };
export type BudgetView = {
	mode: FilesMode;
	budget: number;
	used: number;
	count: number;
	room_count?: number;
	bytes: number;
	over: BudgetRow[];
	waiting: BudgetRow[];
	files?: BudgetRow[];
};

/** how the room's files reach a cloud (anything but `whole` reads as chunks) */
export const filesModeOf = (folder: unknown): FilesMode => {
	const f = folder as { data?: { petal_cloud?: { files?: unknown } }; petal_cloud?: { files?: unknown } } | null;
	return (f?.data?.petal_cloud?.files ?? f?.petal_cloud?.files) === 'whole' ? 'whole' : 'chunks';
};

export const clampBudget = (value: unknown): number => {
	const n = Math.round(Number(value));
	if (!Number.isFinite(n) || n <= 0) return BUDGET_DEFAULT;
	return Math.min(BUDGET_MAX, Math.max(BUDGET_MIN, n));
};

export const isZip = (file: { name?: string; type?: string } | null | undefined): boolean =>
	!!file &&
	(/\.zip$/i.test(file.name ?? '') ||
		['application/zip', 'application/x-zip-compressed', 'application/x-zip'].includes(file.type ?? ''));

export const zipIdOf = (item: unknown): string | null => {
	const id = (item as ZipItem | null | undefined)?.petal_zip_id;
	return typeof id === 'string' && id ? id : null;
};

/** a list split into its zips (first seen first) and the rest, in their order */
export function zipGroups<T extends ZipItem>(items: T[] | null | undefined): { groups: ZipGroup[]; rest: T[] } {
	const groups = new Map<string, ZipGroup>();
	const rest: T[] = [];
	for (const item of items ?? []) {
		const id = zipIdOf(item);
		if (!id) {
			rest.push(item);
			continue;
		}
		const g = groups.get(id) ?? { id, name: item.petal_zip || 'files.zip', items: [], bytes: 0 };
		g.items.push(item);
		g.bytes += Number(item.size) || 0;
		groups.set(id, g);
	}
	return { groups: [...groups.values()], rest };
}

/** how many attachments a list counts as (a zip is one, however many files it gave) */
export const attachmentCount = (items: ZipItem[] | null | undefined): number => {
	const { groups, rest } = zipGroups(items ?? []);
	return groups.length + rest.length;
};

export type TreeRow = { key: string; name: string; depth: number; dir: boolean; item?: ZipItem; path: string };

const pathOf = (item: ZipItem): string => (item.petal_path || item.name || '').replace(/^\/+/, '');

/** a zip's files as rows of a tree: each folder once, before what it holds (folders first, then files, by name) */
export function treeRows(items: ZipItem[] | null | undefined): TreeRow[] {
	type Node = { dirs: Map<string, Node>; files: ZipItem[] };
	const root: Node = { dirs: new Map(), files: [] };
	for (const item of items ?? []) {
		const parts = pathOf(item).split('/').filter(Boolean);
		let node = root;
		for (const part of parts.slice(0, -1)) {
			if (!node.dirs.has(part)) node.dirs.set(part, { dirs: new Map(), files: [] });
			node = node.dirs.get(part)!;
		}
		node.files.push(item);
	}
	const byName = (a: string, b: string) => a.localeCompare(b, undefined, { sensitivity: 'base', numeric: true });
	const rows: TreeRow[] = [];
	const walk = (node: Node, depth: number, prefix: string) => {
		for (const name of [...node.dirs.keys()].sort(byName)) {
			const path = prefix ? `${prefix}/${name}` : name;
			rows.push({ key: `dir:${path}`, name, depth, dir: true, path });
			walk(node.dirs.get(name)!, depth + 1, path);
		}
		const files = [...node.files].sort((a, b) => byName(pathOf(a), pathOf(b)));
		for (const item of files) {
			const path = pathOf(item);
			rows.push({ key: `file:${item.id ?? path}`, name: path.split('/').at(-1) || path, depth, dir: false, item, path });
		}
	};
	walk(root, 0, '');
	return rows;
}

/** rows under a folded folder are hidden (a folder's own row stays) */
export const visibleRows = (rows: TreeRow[], folded: Set<string>): TreeRow[] =>
	rows.filter((row) => ![...folded].some((dir) => row.path.startsWith(`${dir}/`)));

export const fmtNumber = (n: number): string => Math.round(n || 0).toLocaleString('en-US');

const fmtSize = (bytes: number): string =>
	bytes >= 1024 * 1024
		? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
		: bytes >= 1024
			? `${Math.round(bytes / 1024)} KB`
			: `${bytes} B`;

/** the room's line in whole mode: what a cloud reply takes of its files, what didn't fit */
export function budgetLine(view: BudgetView | null | undefined): string {
	if (!view) return '';
	const files = `${view.count} file${view.count === 1 ? '' : 's'}`;
	let line = `whole · ${files} · ${fmtSize(view.bytes || 0)} · ≈${fmtNumber(view.used)} of ${fmtNumber(view.budget)} tokens`; // 🧹 A-NOEMOJI
	if (view.over?.length) line += ` · ${view.over.length} didn't fit`;
	const waiting = (view.waiting ?? []).filter((w) => w.why === 'waiting').length;
	if (waiting) line += ` · ${waiting} still being read`;
	return line;
}

export const zipLine = (group: ZipGroup): string =>
	`${group.items.length} file${group.items.length === 1 ? '' : 's'} · ${fmtSize(group.bytes)}`;

const auth = (token: string): Record<string, string> => (token ? { authorization: `Bearer ${token}` } : {});

async function detailOf(res: Response): Promise<string> {
	try {
		const json = await res.json();
		const d = json?.detail;
		return typeof d === 'string' ? d : d?.message ?? `${res.status}`;
	} catch {
		return `${res.status}`;
	}
}

export type ZipAnswer = {
	zip: { id: string; name: string; files: number; bytes: number };
	items: ZipItem[];
	skipped: Record<string, number>;
	skipped_line: string;
	files?: ZipItem[];
};

/** a zip to the room's door: unpacked by the server (its plain refusal thrown as words) */
export async function sendZip(token: string, file: File, folderId: string, to: 'room' | 'chat'): Promise<ZipAnswer> {
	const form = new FormData();
	form.append('file', file);
	form.append('folder_id', folderId);
	form.append('to', to);
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/cloud/zip`, { method: 'POST', headers: auth(token), body: form });
	if (!res.ok) throw new Error(await detailOf(res));
	return res.json();
}

/** what a whole send would take of the room's own files */
export async function roomBudget(token: string, folderId: string): Promise<BudgetView | null> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/petal/cloud/room/${encodeURIComponent(folderId)}/budget`, {
		headers: auth(token)
	});
	return res.ok ? res.json() : null;
}

/** the toast after an unpack: what came in, what stayed in the zip */
export const unpackedLine = (answer: ZipAnswer): string =>
	`${answer.zip.name} · ${answer.zip.files} file${answer.zip.files === 1 ? '' : 's'}${
		answer.skipped_line ? ` · set aside: ${answer.skipped_line}` : ''
	}`;
