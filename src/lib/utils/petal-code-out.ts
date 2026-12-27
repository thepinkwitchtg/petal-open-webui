// ☁️ A-CLOUD-b · a reply's code, out as one zip (lily dec 26: one tap from the reply's ⋯, for her arthritis)
//
//  · every fenced block of the reply (its thinking left out) is a file: the path it names is its path, from the
//    fence's info (`ts src/app.ts`, `ts:src/app.ts`, `title="src/app.ts"`, or the info alone, `src/app.ts`) or from
//    its first line, when that line is only a comment holding a path (`# src/app.py`, `// file: src/app.ts`,
//    `<!-- index.html -->`) · a block naming no path gets a numbered name (snippet-01.py)
//  · a path is kept inside the zip: no leading `/`, no `..`, no drive · the same path twice: the later block wins
//    (a reply often rewrites a file it showed earlier), and the summary says so
//  · nothing is written anywhere but the download itself
//
// the pure pieces are tested in petal-regression/unit/petal-code-out.test.ts

export type Block = { lang: string; info: string; code: string; path: string | null };
export type CodeFile = { path: string; code: string; named: boolean };
export type CodeOut = { files: CodeFile[]; named: number; numbered: number; replaced: number };

export const EXT: Record<string, string> = {
	python: 'py', py: 'py', python3: 'py', ipython: 'py', javascript: 'js', js: 'js', mjs: 'mjs', cjs: 'cjs',
	typescript: 'ts', ts: 'ts', tsx: 'tsx', jsx: 'jsx', svelte: 'svelte', vue: 'vue', html: 'html', xml: 'xml',
	svg: 'svg', css: 'css', scss: 'scss', sass: 'sass', less: 'less', json: 'json', jsonc: 'jsonc', json5: 'json5',
	yaml: 'yaml', yml: 'yml', toml: 'toml', ini: 'ini', bash: 'sh', sh: 'sh', shell: 'sh', zsh: 'zsh', fish: 'fish',
	console: 'sh', shellsession: 'sh', powershell: 'ps1', ps1: 'ps1', pwsh: 'ps1', bat: 'bat', cmd: 'bat', sql: 'sql',
	go: 'go', golang: 'go', rust: 'rs', rs: 'rs', java: 'java', kotlin: 'kt', kt: 'kt', swift: 'swift', c: 'c',
	h: 'h', cpp: 'cpp', 'c++': 'cpp', cc: 'cc', hpp: 'hpp', csharp: 'cs', cs: 'cs', 'c#': 'cs', ruby: 'rb', rb: 'rb',
	php: 'php', lua: 'lua', r: 'r', dart: 'dart', scala: 'scala', elixir: 'ex', ex: 'ex', haskell: 'hs', hs: 'hs',
	nix: 'nix', zig: 'zig', hcl: 'tf', terraform: 'tf', protobuf: 'proto', proto: 'proto', graphql: 'graphql',
	diff: 'diff', patch: 'patch', markdown: 'md', md: 'md', text: 'txt', txt: 'txt', plaintext: 'txt', csv: 'csv',
	tsv: 'tsv', dockerfile: 'Dockerfile', docker: 'Dockerfile', makefile: 'Makefile', make: 'Makefile', cmake: 'cmake',
	glsl: 'glsl', wgsl: 'wgsl', latex: 'tex', tex: 'tex', mermaid: 'mmd', env: 'env', dotenv: 'env', nginx: 'conf',
	apache: 'conf', conf: 'conf', perl: 'pl', pl: 'pl', julia: 'jl', jl: 'jl', ocaml: 'ml', fsharp: 'fs', clojure: 'clj',
	elm: 'elm', erlang: 'erl', groovy: 'groovy', gradle: 'gradle', solidity: 'sol', astro: 'astro', prisma: 'prisma'
};
const NAMED = new Set([
	'Makefile', 'Dockerfile', 'Containerfile', 'Justfile', 'Procfile', 'Gemfile', 'Rakefile', 'Vagrantfile', 'LICENSE',
	'README', 'CHANGELOG', 'Caddyfile', 'Brewfile', 'Pipfile', 'Jenkinsfile'
]);
const PATH_CHARS = /^[A-Za-z0-9._\-/@+~]+$/;

/** a reply without its folded parts (thinking, tool calls): `<details>…</details>`, the inner ones first */
export function withoutDetails(text: string): string {
	let out = text ?? '';
	for (let i = 0; i < 20; i++) {
		const next = out.replace(/<details\b[^>]*>(?:(?!<details\b)[\s\S])*?<\/details>/gi, '');
		if (next === out) break;
		out = next;
	}
	return out;
}

/** a word that reads as a file's path: a name with an extension, a dotfile, a well-known name (`loose`: a path
 *  with a folder in it may go without an extension, as `bin/serve`) */
export function looksLikePath(word: string | null | undefined, loose = false): boolean {
	const w = (word ?? '').trim();
	if (!w || w.length > 200 || !PATH_CHARS.test(w) || w.startsWith('-') || w.endsWith('/')) return false;
	const last = w.split('/').filter(Boolean).at(-1) ?? '';
	if (!last || /^\.+$/.test(last)) return false;
	if (NAMED.has(last)) return true;
	const dot = last.lastIndexOf('.');
	if (dot > 0 && /[A-Za-z]/.test(last.slice(dot + 1))) return true; // name.ext (a version like 3.11 is no path)
	if (dot === 0 && /^\.[A-Za-z][\w.-]*$/.test(last)) return true; // .env, .gitignore
	return loose && w.includes('/') && /[A-Za-z]/.test(last);
}

/** a path kept inside the zip: forward slashes, no root, no drive, no `.` or `..` */
export function safePath(raw: string): string | null {
	const parts = (raw ?? '')
		.replace(/\\/g, '/')
		.replace(/^[A-Za-z]:/, '')
		.split('/')
		.filter((p) => p && p !== '.' && p !== '..');
	const path = parts.join('/');
	return path && path.length <= 200 ? path : null;
}

const unquote = (s: string): string => s.replace(/^["'`]|["'`]$/g, '');
/** the info alone is a path (`src/app.ts`, `main.py`), never a language's own name */
const infoIsPath = (word: string): boolean => looksLikePath(word) && !(word.toLowerCase() in EXT);

/** the path a fence's info names, if any: `lang path` · `lang:path` · `title=… / filename=… / file=… / path=…` ·
 *  the info alone */
export function pathFromInfo(info: string): string | null {
	const text = (info ?? '').trim();
	if (!text) return null;
	const attr = text.match(/(?:^|\s|\{)(?:title|filename|file|path)\s*=\s*("[^"]*"|'[^']*'|[^\s}]+)/i);
	if (attr && looksLikePath(unquote(attr[1]), true)) return unquote(attr[1]);
	const words = text.split(/\s+/);
	const first = words[0] ?? '';
	const colon = first.indexOf(':');
	if (colon > 0 && looksLikePath(first.slice(colon + 1), true)) return first.slice(colon + 1);
	if (words.length > 1 && looksLikePath(unquote(words[1]), true)) return unquote(words[1]);
	if (infoIsPath(first)) return first;
	return null;
}

const COMMENT = [
	/^\s*(?:#|\/\/|--|;+|%|')\s*(?:(?:file(?:name)?|path)\s*:\s*)?(\S+)\s*$/i,
	/^\s*\/\*+\s*(?:(?:file(?:name)?|path)\s*:\s*)?(\S+)\s*\*+\/\s*$/i,
	/^\s*<!--\s*(?:(?:file(?:name)?|path)\s*:\s*)?(\S+)\s*-->\s*$/i,
	/^\s*\{\s*\/\*\s*(?:(?:file(?:name)?|path)\s*:\s*)?(\S+)\s*\*\/\s*\}\s*$/i
];

/** the path a block's first line names, when that line is only a comment holding one */
export function pathFromFirstLine(code: string): string | null {
	const first = (code ?? '').split('\n').find((line) => line.trim() !== '') ?? '';
	if (first.startsWith('#!')) return null;
	for (const re of COMMENT) {
		const m = first.match(re);
		if (m && looksLikePath(m[1])) return m[1];
	}
	return null;
}

/** every fenced block of a text (``` or ~~~, three or more; an unclosed one runs to the end) */
export function blocksOf(text: string): Block[] {
	const lines = withoutDetails(text ?? '').split('\n');
	const out: Block[] = [];
	let open: { char: string; len: number; indent: number; info: string; body: string[] } | null = null;
	for (const line of lines) {
		if (!open) {
			// a fence anywhere in the line's indentation (a reply nests them under its list items)
			const m = line.match(/^([ \t]*)(`{3,}|~{3,})(.*)$/);
			if (m && !(m[2][0] === '`' && m[3].includes('`'))) {
				open = { char: m[2][0], len: m[2].length, indent: m[1].length, info: m[3].trim(), body: [] };
			}
			continue;
		}
		const close = line.match(/^[ \t]*(`{3,}|~{3,})\s*$/);
		if (close && close[1][0] === open.char && close[1].length >= open.len) {
			out.push(block(open.info, open.body, open.indent));
			open = null;
			continue;
		}
		open.body.push(line);
	}
	if (open && open.body.length) out.push(block(open.info, open.body, open.indent));
	return out;
}

function block(info: string, body: string[], indent: number): Block {
	const code = body.map((l) => (indent ? l.replace(new RegExp(`^[ \\t]{0,${indent}}`), '') : l)).join('\n');
	const word = info.split(/[\s{]/)[0] ?? '';
	const head = word.includes(':') ? word.split(':')[0] : word;
	const lang = infoIsPath(head) ? '' : head.toLowerCase();
	const named = pathFromInfo(info) ?? pathFromFirstLine(code);
	return { lang, info, code, path: named ? safePath(named) : null };
}

const extOf = (lang: string): string => EXT[(lang ?? '').toLowerCase()] ?? 'txt';

/** the files of a reply: named ones keep their path, the rest numbered in their order */
export function codeFiles(text: string): CodeOut {
	const blocks = blocksOf(text).filter((b) => b.code.trim() !== '');
	const byPath = new Map<string, CodeFile>();
	let numbered = 0;
	let replaced = 0;
	for (const b of blocks) {
		let path = b.path;
		let named = !!path;
		if (!path) {
			numbered++;
			const ext = extOf(b.lang);
			path = /^[A-Z]/.test(ext) ? `snippet-${String(numbered).padStart(2, '0')}/${ext}` : `snippet-${String(numbered).padStart(2, '0')}.${ext}`;
			named = false;
		}
		if (byPath.has(path)) {
			replaced++;
			byPath.delete(path); // the later block wins, in its own place
		}
		byPath.set(path, { path, code: b.code.endsWith('\n') ? b.code : `${b.code}\n`, named });
	}
	const files = [...byPath.values()];
	return { files, named: files.filter((f) => f.named).length, numbered: files.filter((f) => !f.named).length, replaced };
}

export const slugOf = (title: string | null | undefined): string =>
	(title ?? '')
		.normalize('NFKD')
		.replace(/[\u0300-\u036f]/g, '')
		.toLowerCase()
		.replace(/[^a-z0-9]+/g, '-')
		.replace(/^-+|-+$/g, '')
		.slice(0, 48);

export const zipNameOf = (title: string | null | undefined): string => `${slugOf(title) || 'reply'}-code.zip`;

/** what the toast says after the download */
export function codeLine(out: CodeOut): string {
	const n = out.files.length;
	const parts = [`${n} file${n === 1 ? '' : 's'} in the zip`]; // 🧹 A-NOEMOJI · in words
	if (out.named) parts.push(`${out.named} named by the reply`);
	if (out.numbered) parts.push(`${out.numbered} numbered`);
	if (out.replaced) parts.push(`${out.replaced} path${out.replaced === 1 ? '' : 's'} named twice: the later kept`);
	return parts.join(' · ');
}

/** the zip itself (JSZip, asked for only on her tap) */
export async function codeZip(out: CodeOut): Promise<Blob> {
	const { default: JSZip } = await import('jszip');
	const zip = new JSZip();
	for (const f of out.files) zip.file(f.path, f.code);
	return zip.generateAsync({ type: 'blob', compression: 'DEFLATE', mimeType: 'application/zip' });
}

/** one tap: the zip downloaded (nothing else written anywhere) → the toast's words, or null with no code */
export async function downloadCode(text: string, title: string | null | undefined): Promise<string | null> {
	const out = codeFiles(text);
	if (!out.files.length) return null;
	const blob = await codeZip(out);
	const url = URL.createObjectURL(blob);
	const a = document.createElement('a');
	a.href = url;
	a.download = zipNameOf(title);
	document.body.appendChild(a);
	a.click();
	a.remove();
	setTimeout(() => URL.revokeObjectURL(url), 30_000);
	return codeLine(out);
}
