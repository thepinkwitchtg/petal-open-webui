<script lang="ts">
	// ✂️ A-MEND-b · what a mend changed, one tap away from the ✂️ by a mended reply's name: for each place, what was
	// there and what is there now, with a little of her words around it (the marks shown as written: a mark taken out is
	// struck, a mark put in is lit) · drawn once when she opens it: nothing in it moves or redraws while she's idle, and
	// its words keep their full ink (never dimmed) · her words here are raw marks, so they read in mono (the skin leaves
	// .font-mono its own face, as it does code)
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import type { MendDiff } from '$lib/utils/petal-mend';

	const i18n = getContext<Writable<i18nType>>('i18n');

	export let told: MendDiff | null = null;
	export let gone = false; // Petal's first words were deleted: only the count stays
	export let count: number | null = null;
</script>

<div class="petal-mend-diff" data-petal-mend-diff role="group" aria-label={$i18n.t('what the mend changed')}>
	{#if gone}
		<p class="pmd-note" data-petal-mend-note="gone">
			{count !== null
				? $i18n.t("Petal's first words were deleted: only the count stays ({{n}} mended)", { n: count })
				: $i18n.t("Petal's first words were deleted: nothing left to show")}
		</p>
	{:else if !told || !told.whole}
		<p class="pmd-note" data-petal-mend-note="edited">
			{$i18n.t('these words changed past their marks since the mend (an edit): nothing to show')}
		</p>
	{:else if !told.changes.length}
		<p class="pmd-note" data-petal-mend-note="same">{$i18n.t('nothing differs from her first words any more')}</p>
	{:else}
		{#each told.changes as ch, n (n)}
			<div class="pmd-change" data-petal-mend-change={n}>
				<span class="pmd-k">{$i18n.t('was')}</span>
				<span class="pmd-t font-mono" data-petal-mend-was
					>{#each ch.was as p}{#if p.k}<span class="pmd-{p.k}" data-petal-mend-piece={p.k}>{p.t}</span
							>{:else}{p.t}{/if}{/each}</span
				>
				<span class="pmd-k">{$i18n.t('now')}</span>
				<span class="pmd-t font-mono" data-petal-mend-now
					>{#each ch.now as p}{#if p.k}<span class="pmd-{p.k}" data-petal-mend-piece={p.k}>{p.t}</span
							>{:else}{p.t}{/if}{/each}</span
				>
			</div>
		{/each}
		{#if told.more}
			<p class="pmd-note" data-petal-mend-note="more">
				{$i18n.t('and {{n}} more places like these', { n: told.more })}
			</p>
		{/if}
	{/if}
</div>

<style>
	.petal-mend-diff {
		display: flex;
		flex-direction: column;
		gap: 0.4rem;
		margin: 0.3rem 0 0.45rem;
		padding: 0.5rem 0.7rem;
		border-radius: 0.75rem;
		border: 1px solid color-mix(in srgb, var(--candy, #f472b6) 34%, transparent);
		background: color-mix(in srgb, var(--candy, #f472b6) 7%, transparent);
		color: var(--petal-say-ink, currentColor);
		font-size: 0.8125rem;
		line-height: 1.45;
	}
	.pmd-change {
		display: grid;
		grid-template-columns: auto 1fr;
		column-gap: 0.6rem;
		row-gap: 0.1rem;
		align-items: baseline;
	}
	.pmd-k {
		font-size: 0.72rem;
		letter-spacing: 0.02em;
		color: var(--mist, currentColor);
		user-select: none;
	}
	.pmd-t {
		font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);
		white-space: pre-wrap;
		overflow-wrap: anywhere;
		min-width: 0;
	}
	.pmd-gone {
		color: var(--candy-glow, #db2777);
		text-decoration: line-through;
		text-decoration-thickness: 2px;
		font-weight: 700;
	}
	.pmd-new {
		color: var(--abyss, #1d1726);
		background: var(--candy, #f472b6);
		border-radius: 0.2rem;
		padding: 0 0.1rem;
		font-weight: 700;
	}
	.pmd-note {
		margin: 0;
		font-size: 0.75rem;
		color: var(--mist, currentColor);
	}
</style>
