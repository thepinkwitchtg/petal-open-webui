// 🧪 A-NOEMOJI · where an emoji shows in the page's own words: every string the page's code can show (svelte text and
// attributes, script strings and templates, css content), read through the real parsers (svelte's own, TypeScript's),
// so comments and regular expressions are never words · an emoji is told by its Unicode properties, never a hand list
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);

/* an emoji: a pictograph that is an emoji, from U+2300 up (below it ©, ®, ™, ‼, ⁉, ℹ and the arrows stay text: the
   fork's candy-text rule, and Honeyfeed's), unless it asks to be text (U+FE0E) · any pictograph that asks to be an
   emoji (U+FE0F: ℹ️, ↩️) · anything that shows as emoji by default (skin tones, flags' letters…) · a keycap */
export const EMOJI =
	/(?:(?=[\u2300-\u{10FFFF}])(?=\p{Emoji})\p{Extended_Pictographic}(?!\uFE0E))|\p{Extended_Pictographic}\uFE0F|\p{Emoji_Presentation}|\u20E3/gu;

export const emojiIn = (s) => (typeof s === 'string' ? s.match(EMOJI) ?? [] : []);
export const hasEmoji = (s) => emojiIn(s).length > 0;

const lineOf = (text, offset) => {
	let n = 1;
	for (let i = 0; i < offset && i < text.length; i++) if (text.charCodeAt(i) === 10) n++;
	return n;
};

/* ── svelte: the compiler's own tree (template text, attributes, every expression, the script, the style) ── */
const SKIP = new Set(['parent', 'leadingComments', 'trailingComments', 'comments', 'metadata', 'loc']);

const calleeName = (callee) => {
	if (!callee) return '';
	if (callee.type === 'Identifier') return callee.name;
	if (callee.type === 'MemberExpression') {
		const o = calleeName(callee.object);
		const p = callee.property?.type === 'Identifier' ? callee.property.name : '';
		return o && p ? `${o}.${p}` : o || p;
	}
	return '';
};

const contextOf = (stack) => {
	let call = '';
	let attr = '';
	for (let i = stack.length - 1; i >= 0; i--) {
		const n = stack[i];
		if (!call && n.type === 'CallExpression') call = calleeName(n.callee);
		if (!attr && n.type === 'Attribute') attr = n.name;
		if (call && attr) break;
	}
	return { call, attr };
};

export function scanSvelte(source, file) {
	const { parse } = require('svelte/compiler');
	const ast = parse(source, { modern: true, filename: file });
	const found = [];
	const stack = [];
	const put = (node, kind, text) => {
		const em = emojiIn(text);
		if (!em.length) return;
		const { call, attr } = contextOf(stack);
		found.push({ file, line: lineOf(source, node.start ?? 0), kind: attr ? `attr:${attr}` : kind, call, text, emoji: em });
	};
	const walk = (node) => {
		if (!node || typeof node !== 'object') return;
		if (Array.isArray(node)) {
			for (const n of node) walk(n);
			return;
		}
		if (node.type === 'Comment') return;
		if (node.type === 'Text' && typeof node.data === 'string') put(node, 'text', node.data);
		else if (node.type === 'Literal' && typeof node.value === 'string') put(node, 'string', node.value);
		else if (node.type === 'TemplateElement') put(node, 'template', node.value?.cooked ?? node.value?.raw ?? '');
		else if (node.type === 'Declaration' && typeof node.value === 'string') put(node, 'css', node.value);
		stack.push(node);
		for (const [k, v] of Object.entries(node)) if (!SKIP.has(k) && v && typeof v === 'object') walk(v);
		stack.pop();
	};
	walk(ast);
	return found;
}

/* ── ts / js: TypeScript's own tree (comments are trivia, regular expressions their own kind) ── */
export function scanScript(source, file) {
	const ts = require('typescript');
	const kind = /\.m?js$/.test(file) ? ts.ScriptKind.JS : ts.ScriptKind.TS;
	const sf = ts.createSourceFile(file, source, ts.ScriptTarget.Latest, true, kind);
	const found = [];
	const nameOf = (e) => {
		if (!e) return '';
		if (ts.isIdentifier(e)) return e.text;
		if (ts.isPropertyAccessExpression(e)) {
			const o = nameOf(e.expression);
			return o ? `${o}.${e.name.text}` : e.name.text;
		}
		return '';
	};
	const callOf = (node) => {
		for (let p = node.parent; p; p = p.parent) if (ts.isCallExpression(p)) return nameOf(p.expression);
		return '';
	};
	const visit = (node) => {
		let text = null;
		let k = '';
		if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) {
			text = node.text;
			k = 'string';
		} else if (node.kind === ts.SyntaxKind.TemplateHead || node.kind === ts.SyntaxKind.TemplateMiddle || node.kind === ts.SyntaxKind.TemplateTail) {
			text = node.text;
			k = 'template';
		}
		if (text !== null) {
			const em = emojiIn(text);
			if (em.length) found.push({ file, line: sf.getLineAndCharacterOfPosition(node.getStart(sf)).line + 1, kind: k, call: callOf(node), text, emoji: em });
		}
		ts.forEachChild(node, visit);
	};
	visit(sf);
	return found;
}

/* ── css: the words a style can show (content: "…"), comments set aside ── */
export function scanCss(source, file) {
	const clean = source.replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, ' '));
	const found = [];
	const re = /content\s*:\s*([^;}]*)/g;
	let m;
	while ((m = re.exec(clean))) {
		const em = emojiIn(m[1]);
		if (em.length) found.push({ file, line: lineOf(clean, m.index), kind: 'css', call: '', text: m[1].trim(), emoji: em });
	}
	return found;
}

export function scanFile(abs, rel) {
	const source = fs.readFileSync(abs, 'utf8');
	if (rel.endsWith('.svelte')) return scanSvelte(source, rel);
	if (/\.(m?js|ts)$/.test(rel)) return scanScript(source, rel);
	if (rel.endsWith('.css')) return scanCss(source, rel);
	return [];
}

/* the page's own code: src (svelte, ts, js) and the skin (static/static: loader, petal/*.js, petal/*.css) */
export function pageFiles(root) {
	const out = [];
	const walkDir = (dir) => {
		let entries;
		try {
			entries = fs.readdirSync(path.join(root, dir), { withFileTypes: true });
		} catch {
			return;
		}
		for (const e of entries) {
			const rel = path.join(dir, e.name);
			if (e.isDirectory()) {
				if (e.name === 'node_modules' || e.name.startsWith('.') || rel.endsWith(path.join('i18n', 'locales'))) continue;
				walkDir(rel);
			} else if (/\.(svelte|ts|m?js|css)$/.test(e.name) && !/\.d\.ts$/.test(e.name)) out.push(rel);
		}
	};
	walkDir('src');
	for (const f of ['static/static/loader.js', 'static/static/custom.css']) if (fs.existsSync(path.join(root, f))) out.push(f);
	walkDir('static/static/petal');
	return out.sort();
}

export function scanPage(root) {
	const found = [];
	for (const rel of pageFiles(root)) {
		try {
			found.push(...scanFile(path.join(root, rel), rel));
		} catch (e) {
			found.push({ file: rel, line: 0, kind: 'unreadable', call: '', text: String(e?.message ?? e).slice(0, 200), emoji: [] });
		}
	}
	return found;
}
