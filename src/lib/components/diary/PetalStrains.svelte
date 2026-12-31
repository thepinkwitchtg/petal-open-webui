<script lang="ts">
	// 🍄 A-DIARY · her strains, by substance, in her diary: her own table read as it stands (trip-markers/substances.json), a
	// strain added or changed in one small sheet · the rest of the table is hers to tune by hand · read when it opens, after
	// each write, and when the page comes back into view (she may have saved the file meanwhile) · static: nothing moves
	import { createEventDispatcher, onDestroy, onMount } from 'svelte';
	import type { MarkerSubstance } from '$lib/apis/petal-markers';
	import { markersError, markersNow, refreshMarkers, strainText } from '$lib/utils/petal-markers';
	import PetalMark from '$lib/components/petal/PetalMark.svelte';
	import PetalStrainKept, { type StrainSaid } from '$lib/components/petal/PetalStrainKept.svelte';
	import PetalStrainSheet from '$lib/components/petal/PetalStrainSheet.svelte';

	let open: { sub: string; key: string | null } | null = null; // one sheet at a time · key null: a new strain
	let said: (StrainSaid & { sub: string }) | null = null; // the last one kept, with its undo
	const show = (sub: string, key: string | null) => {
		said = null;
		open = { sub, key };
	};

	$: table = $markersNow?.table ?? [];
	/** the dose it's said with: her last of it, else where her first tier starts */
	const doseOf = (sub: MarkerSubstance, last: Record<string, string>) =>
		last[sub.key] ?? (sub.tiers.length ? String(sub.tiers[0].from) : null);

	const onVisible = () => {
		if (document.visibilityState === 'visible') refreshMarkers();
	};
	onMount(() => {
		refreshMarkers(true);
		document.addEventListener('visibilitychange', onVisible);
	});
	onDestroy(() => {
		if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisible);
	});
	const dispatch = createEventDispatcher<{ kept: void }>();
	const done = () => (open = null);
	const kept = (sub: string, e: CustomEvent<StrainSaid>) => {
		done();
		said = e.detail.backup ? { ...e.detail, sub } : null;
		dispatch('kept'); // (the diary reads its trips again: a tier may read anew)
	};
	const undone = () => {
		said = null;
		dispatch('kept');
	};
</script>

<section class="psn" aria-label="your strains" data-petal-strains>
	{#if $markersError}
		<p class="psn-note">{$markersError}</p>
	{:else if !$markersNow}
		<p class="psn-dim">opening your table…</p>
	{/if}

	{#each table as sub (sub.key)}
		<div class="psn-sub" data-petal-strains-of={sub.key}>
			<h2 class="psn-name"><PetalMark emoji={sub.emoji} /> {sub.label}</h2>
			{#each sub.strains as sv (sv.key)}
				{#if open?.sub === sub.key && open.key === sv.key}
					<div class="psn-sheet"><PetalStrainSheet {sub} strain={sv} dose={doseOf(sub, $markersNow?.last_dose ?? {})} on:kept={(e) => kept(sub.key, e)} on:close={done} /></div>
				{:else}
					<div class="psn-row" data-petal-strain={sv.key}>
						<div class="psn-what">
							<span class="psn-label">{sv.label}</span>
							{#if sub.strain_default === sv.key}<span class="psn-dim">· your usual</span>{/if}
							<div class="psn-dim"><span class="psn-nums">{strainText(sv)}</span>{#if sv.note}{' · '}{sv.note}{/if}</div>
						</div>
						<button type="button" class="psn-edit" aria-label="edit {sv.label}" on:click={() => show(sub.key, sv.key)}>edit</button>
					</div>
				{/if}
			{/each}
			{#if open?.sub === sub.key && open.key === null}
				<div class="psn-sheet"><PetalStrainSheet {sub} dose={doseOf(sub, $markersNow?.last_dose ?? {})} on:kept={(e) => kept(sub.key, e)} on:close={done} /></div>
			{:else}
				{#if said?.sub === sub.key}<div class="psn-said"><PetalStrainKept kept={said} on:undone={undone} /></div>{/if}
				<button type="button" class="psn-add" data-petal-strain-add on:click={() => show(sub.key, null)}>＋ add a strain</button>
			{/if}
		</div>
	{/each}

	{#if table.length}
		<p class="psn-dim">
			the rest of your table is yours to tune by hand: <span class="psn-nums">Petal-App-Data/trip-markers/substances.json</span>
		</p>
	{/if}
</section>

<style>
	/* the Abyssal Pink tokens · no keyframes, no transitions, no blur, no blend */
	.psn,
	.psn * {
		box-sizing: border-box;
	}
	.psn {
		display: flex;
		flex-direction: column;
		gap: 0.9rem;
	}
	.psn-dim {
		margin: 0;
		color: var(--whisper, #8a7d92);
		font-size: 0.75rem;
		overflow-wrap: anywhere;
	}
	.psn-note {
		margin: 0;
		padding: 0.8rem;
		border-radius: var(--radius, 14px);
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #15111b);
	}
	.psn-sub {
		display: flex;
		flex-direction: column;
	}
	.psn-name {
		margin: 0;
		padding: 0.35rem 0;
		border-bottom: 1px solid var(--edge-soft, #2a2433);
		font-family: var(--font-display, Georgia, serif);
		font-size: 1rem;
		font-weight: 400;
		color: var(--pearl, #f6eef3);
	}
	.psn-row {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.55rem 0;
		border-bottom: 1px solid oklch(1 0 0 / 0.04);
	}
	.psn-what {
		flex: 1;
		min-width: 0;
	}
	.psn-label {
		color: var(--pearl, #f6eef3);
		overflow-wrap: anywhere;
	}
	.psn-nums {
		font-family: var(--font-mono, ui-monospace, monospace);
		font-size: 0.72rem;
	}
	.psn-edit,
	.psn-add {
		min-height: 2.25rem;
		padding: 0 0.85rem;
		border-radius: 999px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian-lit, #1d1724);
		color: var(--mist, #cfc3cc);
		font-size: 0.8rem;
	}
	.psn-edit:hover,
	.psn-add:hover {
		color: var(--pearl, #f6eef3);
	}
	.psn-add {
		align-self: flex-start;
		margin-top: 0.55rem;
	}
	.psn-said {
		padding-top: 0.55rem;
	}
	.psn-sheet {
		margin: 0.55rem 0 0;
		padding: 0.75rem;
		max-width: 26rem;
		border-radius: var(--radius, 14px);
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #15111b);
	}
	@media (pointer: fine) and (min-width: 641px) {
		.psn-edit,
		.psn-add {
			min-height: 1.85rem;
			font-size: 0.75rem;
		}
	}
</style>
