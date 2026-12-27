// 🧪 A-CLOUD-b (dec 26) · a reply's code out as one zip: the path a block names (the fence's info in its four shapes,
// or a first line that is only a comment holding a path) is its path, kept inside the zip (no root, no `..`, no
// drive) · the rest numbered by their language · its thinking left out · the same path twice: the later wins, said ·
// fences nested under list items, inside longer fences, unclosed at the end · the zip read back holds exactly them
import { readFileSync } from 'node:fs';
import JSZip from 'jszip';
import { describe, expect, it } from 'vitest';

const O = await import('$lib/utils/petal-code-out');

const FORK = new URL('../../', import.meta.url);
const read = (rel: string) => readFileSync(new URL(rel, FORK), 'utf8');
const fence = (info: string, code: string, ticks = '```') => `${ticks}${info}\n${code}\n${ticks}`;
const paths = (text: string) => O.codeFiles(text).files.map((f) => f.path);

describe('a block’s path', () => {
	it('reads the fence’s info in its shapes: lang path · lang:path · title= · the info alone', () => {
		expect(paths(fence('ts src/app.ts', 'let a = 1;'))).toEqual(['src/app.ts']);
		expect(paths(fence('python:tools/run.py', 'print(1)'))).toEqual(['tools/run.py']);
		expect(paths(fence('python title="lib/a.py"', 'x = 1'))).toEqual(['lib/a.py']);
		expect(paths(fence("js filename='web/b.js'", 'b()'))).toEqual(['web/b.js']);
		expect(paths(fence('src/main.rs', 'fn main() {}'))).toEqual(['src/main.rs']);
		expect(paths(fence('bash scripts/serve', 'echo hi'))).toEqual(['scripts/serve']); // a folder: no extension needed
	});

	it('reads a first line that is only a comment holding a path, in each comment shape', () => {
		expect(paths(fence('python', '# app/main.py\nprint(1)'))).toEqual(['app/main.py']);
		expect(paths(fence('ts', '// file: src/x.ts\nexport {};'))).toEqual(['src/x.ts']);
		expect(paths(fence('html', '<!-- site/index.html -->\n<p>hi</p>'))).toEqual(['site/index.html']);
		expect(paths(fence('css', '/* style.css */\nbody {}'))).toEqual(['style.css']);
		expect(paths(fence('sql', '-- db/schema.sql\nselect 1;'))).toEqual(['db/schema.sql']);
		expect(paths(fence('jsx', '{/* ui/App.jsx */}\n<App />'))).toEqual(['ui/App.jsx']);
	});

	it('never takes a shebang, a remark, a version or a language for a path', () => {
		expect(paths(fence('python', '#!/usr/bin/env python3\nprint(1)'))).toEqual(['snippet-01.py']);
		expect(paths(fence('python', '# TODO tidy this\nx = 1'))).toEqual(['snippet-01.py']);
		expect(paths(fence('python', '# input/output\nx = 1'))).toEqual(['snippet-01.py']); // a comment needs a file
		expect(paths(fence('python 3.11', 'x = 1'))).toEqual(['snippet-01.py']);
		expect(paths(fence('json', '{}'))).toEqual(['snippet-01.json']);
		expect(O.looksLikePath('python')).toBe(false);
		expect(O.looksLikePath('.env')).toBe(true);
		expect(O.looksLikePath('Dockerfile')).toBe(true);
	});

	it('keeps every path inside the zip: no root, no `..`, no drive, forward slashes', () => {
		expect(paths(fence('txt ../../etc/hosts.txt', 'x'))).toEqual(['etc/hosts.txt']);
		expect(paths(fence('python', '# /abs/tool.py\nx'))).toEqual(['abs/tool.py']);
		expect(O.safePath('C:\\work\\a\\b.py')).toBe('work/a/b.py');
		expect(O.safePath('./a/./b/../c.py')).toBe('a/b/c.py');
		expect(O.safePath('../..')).toBe(null);
	});
});

describe('the reply’s files', () => {
	it('numbers the blocks that name no path, by their language (an unknown one is text)', () => {
		const text = [fence('python', 'a = 1'), fence('bash', 'ls'), fence('', 'plain'), fence('dockerfile', 'FROM x')].join('\n\n');
		expect(paths(text)).toEqual(['snippet-01.py', 'snippet-02.sh', 'snippet-03.txt', 'snippet-04/Dockerfile']);
	});

	it('leaves its thinking out, and empty blocks', () => {
		const text = `<details type="reasoning" done="true">\n${fence('python', '# think.py\nx')}\n</details>\n\n${fence('python', '   ')}\n${fence('ts', '// real.ts\nlet y')}`;
		expect(paths(text)).toEqual(['real.ts']);
	});

	it('keeps the later block when a path comes twice, and says so', () => {
		const out = O.codeFiles([fence('py a.py', 'v = 1'), fence('py b.py', 'w'), fence('py a.py', 'v = 2')].join('\n'));
		expect(out.files.map((f) => [f.path, f.code])).toEqual([
			['b.py', 'w\n'],
			['a.py', 'v = 2\n']
		]);
		expect([out.named, out.numbered, out.replaced]).toEqual([2, 0, 1]);
		expect(O.codeLine(out)).toBe('2 files in the zip · 2 named by the reply · 1 path named twice: the later kept'); // 🧹 A-NOEMOJI
	});

	it('finds fences under list items, inside longer fences, and one left open at the end', () => {
		const nested = '1. first\n\n    ```js web/a.js\n    a();\n      b();\n    ```\n';
		expect(O.codeFiles(nested).files).toEqual([{ path: 'web/a.js', code: 'a();\n  b();\n', named: true }]);
		const outer = fence('md docs/how.md', '# how\n\n```bash\nls\n```\nend', '````');
		expect(O.codeFiles(outer).files.map((f) => f.path)).toEqual(['docs/how.md']);
		expect(O.codeFiles(outer).files[0].code).toContain('```bash\nls\n```');
		expect(paths('text before\n```python cut.py\nprint("cut off')).toEqual(['cut.py']);
		expect(paths('no code here')).toEqual([]);
	});

	it('names the zip from the chat (her words, plain), or "reply"', () => {
		expect(O.zipNameOf('Fix the Löader — v2!')).toBe('fix-the-loader-v2-code.zip');
		expect(O.zipNameOf('')).toBe('reply-code.zip');
	});

	it('zips exactly those files, at their paths', async () => {
		const out = O.codeFiles([fence('ts src/a.ts', 'export const a = 1;'), fence('python', 'print("hi")')].join('\n'));
		const blob = await O.codeZip(out);
		const zip = await JSZip.loadAsync(await blob.arrayBuffer());
		const names = Object.keys(zip.files).filter((n) => !zip.files[n].dir).sort();
		expect(names).toEqual(['snippet-01.py', 'src/a.ts']);
		expect(await zip.file('src/a.ts')!.async('string')).toBe('export const a = 1;\n');
		expect(await zip.file('snippet-01.py')!.async('string')).toBe('print("hi")\n');
	});
});

describe('the page’s pieces', () => {
	const row = read('src/lib/utils/petal-row.ts');
	const reply = read('src/lib/components/chat/Messages/ResponseMessage.svelte');

	it('one tap from the reply’s ⋯ (its row act waits there until she moves it), only on a reply with code', () => {
		expect(row).toContain("{ id: 'code', name: 'code as a zip', row: false }"); // 🧹 A-NOEMOJI · its picture is the row's own
		expect(reply).toMatch(/\{#if replyCode\.files\.length\}[\s\S]*?data-row-act="code" data-row-in=\{rowIn\('code'\)\}/);
		expect(reply).toContain('downloadCode(visibleResponseContent, $petalChatTitle)');
	});
});
