// 🧪 the tilde wave (A-BLOOM · dec 22): a line Petal opens with a lone ~ shows its inline marks (italic, bold, code,
// links) · ~~double~~ stays a strikethrough and ~~~ stays a code fence · the page's own marked setup (Markdown.svelte)
import { describe, expect, it, vi } from 'vitest';
import { Marked } from 'marked';
import { writable } from 'svelte/store';

// the mention extension reads the page's skill stores: two empty stand-ins
vi.mock('$lib/stores', () => ({ skills: writable([]), machineSkills: writable([]) }));

const { disableSingleTilde } = await import('$lib/utils/marked/strikethrough-extension');
const markedExtension = (await import('$lib/utils/marked/extension')).default;
const katex = (await import('$lib/utils/marked/katex-extension')).default;
const citation = (await import('$lib/utils/marked/citation-extension')).default;
const footnote = (await import('$lib/utils/marked/footnote-extension')).default;
const colonFence = (await import('$lib/utils/marked/colon-fence-extension')).default;
const { mentionExtension } = await import('$lib/utils/marked/mention-extension');
const { rubyExtension } = await import('$lib/utils/marked/ruby-extension');
const { emptyTaskExtension } = await import('$lib/utils/marked/empty-task-extension');

// the page's order, on an instance of its own
const page = () => {
	const m = new Marked();
	const options = { throwOnError: false };
	m.use(katex(options));
	m.use(markedExtension(options));
	m.use(citation(options));
	m.use(footnote(options));
	m.use(colonFence(options));
	m.use(disableSingleTilde);
	m.use(emptyTaskExtension);
	m.use({ breaks: true });
	m.use({
		extensions: [
			mentionExtension({ triggerChar: '@' }),
			mentionExtension({ triggerChar: '#' }),
			mentionExtension({ triggerChar: '$' }),
			rubyExtension()
		]
	});
	return m;
};
const html = (src: string) => (page().parse(src) as string).trim();

describe('the tilde wave', () => {
	const cases: [string, string][] = [
		['~a *b* c~', '<p>~a <em>b</em> c~</p>'],
		['~a *b* c', '<p>~a <em>b</em> c</p>'],
		['~**b**~ 🎀', '<p>~<strong>b</strong>~ 🎀</p>'],
		['x ~a *b*~', '<p>x ~a <em>b</em>~</p>'],
		['~~gone~~', '<p><del>gone</del></p>'],
		['~~~\ncode\n~~~', '<pre><code>code\n</code></pre>'],
		['~a `*code*` c~', '<p>~a <code>*code*</code> c~</p>']
	];
	for (const [src, want] of cases) it(`draws ${JSON.stringify(src)}`, () => expect(html(src)).toBe(want));

	it('shows a link inside the wave, and a wave beside a strikethrough', () => {
		expect(html('~see [her](https://x.com)~')).toBe('<p>~see <a href="https://x.com">her</a>~</p>');
		expect(html('~soft~ and ~~gone~~')).toBe('<p>~soft~ and <del>gone</del></p>');
		expect(html('~_held_~\n~__close__~')).toBe('<p>~<em>held</em>~<br>~<strong>close</strong>~</p>');
	});

	it('keeps every tilde she wrote (the wave is text, never eaten)', () => {
		const lex = page().lexer('~a *b* c~');
		const p = lex[0] as { tokens: { type: string; raw: string }[] };
		expect(p.tokens.map((t) => t.raw).join('')).toBe('~a *b* c~');
		expect(p.tokens.filter((t) => t.type === 'del')).toHaveLength(0);
		expect(html('~')).toBe('<p>~</p>');
		expect(html('a ~ b ~ c')).toBe('<p>a ~ b ~ c</p>');
	});
});
