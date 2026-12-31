<script context="module" lang="ts">
	/** 🍄 what a sheet says once it kept a strain: its name, whether it's new, and the copy an undo goes back to */
	export type StrainSaid = { key: string; label: string; added: boolean; backup: string | null; sha: string };
</script>

<script lang="ts">
	// 🍄 A-DIARY · "Moonpetal is in your table now · undo", said in its place (never a toast over her panel): the undo puts her
	// file back exactly as it was, while nothing else moved in it · static
	import { createEventDispatcher } from 'svelte';
	import { isStrainMoved } from '$lib/apis/petal-markers';
	import { takeBackStrain } from '$lib/utils/petal-markers';

	export let kept: StrainSaid;

	const dispatch = createEventDispatcher<{ undone: void }>();
	let busy = false;
	let why = ''; // it couldn't be taken back

	const undo = async () => {
		if (busy || !kept.backup) return;
		busy = true;
		try {
			await takeBackStrain(kept.backup, kept.sha);
			dispatch('undone');
		} catch (e) {
			why = isStrainMoved(e) ? e.message : `${e}`;
		} finally {
			busy = false;
		}
	};
</script>

<div class="psk" role="status" data-petal-strain-kept>
	{#if why}{why}{:else}{kept.label} is {kept.added ? 'in your table now' : 'changed in your table'}
		<button type="button" class="psk-undo" disabled={busy} on:click={undo}>undo</button>{/if}
</div>

<style>
	.psk {
		font-size: 0.72rem;
		color: var(--mist, #cfc3cc);
		overflow-wrap: anywhere;
	}
	.psk-undo {
		margin-left: 0.3rem;
		padding: 0.2rem 0.3rem;
		color: var(--candy-light, #f9c6dc);
		text-decoration: underline;
		text-decoration-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.35);
		text-underline-offset: 2px;
	}
</style>
