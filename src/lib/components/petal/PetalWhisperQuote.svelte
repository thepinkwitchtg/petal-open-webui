<script lang="ts">
	// 💗 A54 · hush's quote (> "…") wears her reply quotes' own honeyfeed: this is PetalQuote itself, the same class,
	// gradient, glow, gloss and door (shared, never copied, so the two can't drift apart), set in her field's type and
	// kept bold. hush.js mounts it in its glass through window.petalQuote (utils/petal-whisper-quote.ts) and hands it
	// her line as runs: her words with their marks (bold · italic · code), what the server sent, never raw markdown.
	// its curly marks wear the quotes' accent and emoji keep their colours (petal-quote.ts, as in a reply). nothing
	// here is injected as html: every run is text in its element
	import type { Readable } from 'svelte/store';

	import PetalQuote from '$lib/components/chat/Messages/Markdown/PetalQuote.svelte';
	import { dress, quoteSegs } from '$lib/utils/petal-quote';
	import type { WhisperLine } from '$lib/utils/petal-whisper-quote';

	export let line: Readable<WhisperLine>;

	const has = (kinds: string[], k: string) => Array.isArray(kinds) && kinds.includes(k);
</script>

{#snippet segs(text: string)}{#each quoteSegs(dress(text)) as seg}{#if seg.kind === 'mark'}<span class="pq-mark"
				>{seg.text}</span
			>{:else if seg.kind === 'emoji'}<span class="pq-emoji">{seg.text}</span>{:else}{seg.text}{/if}{/each}{/snippet}

<PetalQuote display whisper raw={$line.raw} done={$line.done}>
	<p dir="auto">
		<span class="pq-mark">“</span>{#each $line.runs as run}{#if has(run.kinds, 'code')}<code>{run.text}</code
				>{:else if has(run.kinds, 'b') && has(run.kinds, 'i')}<strong><em>{@render segs(run.text)}</em></strong
				>{:else if has(run.kinds, 'b')}<strong>{@render segs(run.text)}</strong
				>{:else if has(run.kinds, 'i')}<em>{@render segs(run.text)}</em>{:else}{@render segs(run.text)}{/if}{/each}<span
			class="pq-mark">”</span
		>
	</p>
</PetalQuote>
