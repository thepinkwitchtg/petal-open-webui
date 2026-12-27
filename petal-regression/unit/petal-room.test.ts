// 🧪 A-CLOUD-b (dec 26) · a coding room on the page: its files mode (whole only when it says so), the budget clamped,
// a zip known by its name or type, a list split into its zips (first seen first) and the rest, a zip counted as one
// attachment, its files as a tree (each folder once, before what it holds; a folded folder hides what it holds), the
// room's line (count, size, tokens, what didn't fit, what is still being read) · and the page's pieces: the room's
// files panel sends zips to the zip door in the save queue, her composer does in a room's chat, a zip wears one chip
// in her composer and her sent message, the tick carries files and budget
import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
const R = await import('$lib/utils/petal-room');

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');
const z = (id: string, path: string, size = 10, zip = 'proj.zip') => ({
	type: 'file',
	id,
	name: path,
	size,
	petal_path: path,
	petal_zip: zip,
	petal_zip_id: 'z1'
});

describe('a coding room', () => {
	it('reads whole only when the room says so, and clamps its budget', () => {
		expect(R.filesModeOf({ data: { petal_cloud: { on: true, files: 'whole' } } })).toBe('whole');
		expect(R.filesModeOf({ data: { petal_cloud: { on: true, files: 'everything' } } })).toBe('chunks');
		expect(R.filesModeOf(null)).toBe('chunks');
		expect([R.clampBudget('50000'), R.clampBudget(12), R.clampBudget(5e7), R.clampBudget('x'), R.clampBudget(-3)]).toEqual([
			50000, R.BUDGET_MIN, R.BUDGET_MAX, R.BUDGET_DEFAULT, R.BUDGET_DEFAULT
		]);
	});

	it('knows a zip by its name or its type', () => {
		expect([
			R.isZip({ name: 'proj.ZIP' }),
			R.isZip({ name: 'x', type: 'application/zip' }),
			R.isZip({ name: 'x', type: 'application/x-zip-compressed' }),
			R.isZip({ name: 'notes.zipper' }),
			R.isZip(null)
		]).toEqual([true, true, true, false, false]);
	});

	it('splits a list into its zips (first seen first) and the rest, and counts a zip as one attachment', () => {
		const items = [
			{ type: 'file', id: 'a', name: 'alone.md' },
			z('b', 'proj/src/main.py', 100),
			{ ...z('c', 'other/x.ts', 5, 'other.zip'), petal_zip_id: 'z2' },
			z('d', 'proj/README.md', 20)
		];
		const { groups, rest } = R.zipGroups(items);
		expect(groups.map((g) => [g.id, g.name, g.items.map((i) => i.id), g.bytes])).toEqual([
			['z1', 'proj.zip', ['b', 'd'], 120],
			['z2', 'other.zip', ['c'], 5]
		]);
		expect(rest.map((i) => i.id)).toEqual(['a']);
		expect(R.attachmentCount(items)).toBe(3);
		expect(R.zipLine(groups[0])).toBe('2 files · 120 B');
	});

	it('draws a zip as a tree: each folder once before what it holds, folders first, then files by name', () => {
		const rows = R.treeRows([z('1', 'proj/src/b.py'), z('2', 'proj/src/a.py'), z('3', 'proj/README.md'), z('4', 'proj/src/util/x.py')]);
		expect(rows.map((r) => `${'  '.repeat(r.depth)}${r.dir ? r.name + '/' : r.name}`)).toEqual([
			'proj/',
			'  src/',
			'    util/',
			'      x.py',
			'    a.py',
			'    b.py',
			'  README.md'
		]);
		const folded = R.visibleRows(rows, new Set(['proj/src']));
		expect(folded.map((r) => r.path)).toEqual(['proj', 'proj/src', 'proj/README.md']);
	});

	it('says what a whole room takes, and never hides what didn’t fit', () => {
		const view = {
			mode: 'whole' as const,
			budget: 96000,
			used: 61234,
			count: 42,
			bytes: 3 * 1024 * 1024,
			over: [{ path: 'big.json', tokens: 50000 }],
			waiting: [{ path: 'new.pdf', why: 'waiting' }, { path: 'blank.txt', why: 'empty' }]
		};
		expect(R.budgetLine(view)).toBe('whole · 42 files · 3.0 MB · ≈61,234 of 96,000 tokens · 1 didn\'t fit · 1 still being read'); // 🧹 A-NOEMOJI
		expect(R.budgetLine(null)).toBe('');
		expect(
			R.unpackedLine({
				zip: { id: 'z', name: 'proj.zip', files: 3, bytes: 9 },
				items: [],
				skipped: { junk: 4 },
				skipped_line: '4 caches, packages and version folders'
			})
		).toBe('proj.zip · 3 files · set aside: 4 caches, packages and version folders'); // 🧹 A-NOEMOJI
	});
});

describe('the page’s pieces', () => {
	const panel = read('src/lib/components/chat/Placeholder/FolderKnowledge.svelte');
	const composer = read('src/lib/components/chat/MessageInput.svelte');
	const sent = read('src/lib/components/chat/Messages/UserMessage.svelte');
	const modal = read('src/lib/components/layout/Sidebar/Folders/FolderModal.svelte');
	const tree = read('src/lib/components/chat/Placeholder/PetalZipTree.svelte');
	const chip = read('src/lib/components/chat/MessageInput/PetalZipChip.svelte');

	it('the room’s panel: a zip goes to the door in the save queue, its files gather as a tree, the line in whole mode', () => {
		expect(panel).toContain("room && isZip(file) ? uploadZip(file) : uploadOne(file)");
		expect(panel).toMatch(/const run = queue\s*\.then\(async \(\) => \{\s*const answer = await sendZip\(getAccessToken\(\), file, folderId, 'room'\)/);
		expect(panel).toContain('<PetalZipTree');
		expect(panel).toMatch(/\{#if whole && budget\}[\s\S]*?data-petal-room-budget/);
		expect(tree).toContain('data-petal-zip-tree');
	});

	it('her composer: in a room a zip opens into its files, one chip for them (here and in her sent message)', () => {
		expect(composer).toMatch(/if \(\$petalCloudHereOfChat\?\.room && \$petalCloudHereOfChat\?\.folderId\) \{\s*const zips = inputFiles\.filter/);
		expect(composer).toContain("sendZip(getAccessToken(), file, folderId, 'chat')");
		expect(composer).toMatch(/\{#if zipIdOf\(file\)\}[\s\S]*?\{#each zipGroups\(files\)\.groups as group \(group\.id\)\}\s*<PetalZipChip/);
		expect(sent).toMatch(/\{#each zipGroups\(message\.files\)\.groups as group \(group\.id\)\}[\s\S]*?<PetalZipChip \{group\} \/>/);
		expect(chip).toContain('data-petal-zip-chip');
	});

	it('the tick carries how its files reach a cloud and the budget (hers alone, the admin’s)', () => {
		expect(modal).toContain("files: raw.files === 'whole' ? 'whole' : 'chunks'");
		expect(modal).toContain('data-petal-cloud-files-mode={mode}');
		expect(modal).toContain('data-petal-cloud-budget');
	});

	it('nothing moves on its own: no animation, a budget asked again only while a file is still being read', () => {
		for (const src of [tree, chip]) expect(src).not.toMatch(/animate-|setInterval|requestAnimationFrame/);
		expect(panel).toMatch(/view\?\.waiting\?\.some\(\(w\) => w\.why === 'waiting'\) && budgetTries < 24/);
	});
});
