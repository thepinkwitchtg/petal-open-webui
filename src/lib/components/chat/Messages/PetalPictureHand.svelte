<script lang="ts">
	// 🖐️ A59 · one picture of hers, and her hand on it: an eye to forget it now or bring it back (no confirm, the same
	// tap undoes it), and a small mark while it rests as her note (hover or tap the mark: the note Petal receives
	// instead). nothing here changes the chat: only what Petal receives on the next turns
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import { isRasterImageContentType } from '$lib/utils';
	import { hands, pictureOf, restingWord, togglePicture } from '$lib/utils/petal-hands';

	const i18n: Writable<any> = getContext('i18n');

	export let chatId: string | null = null;
	export let messageId: string;
	export let files: any[] = [];
	export let index = 0; // the file's place in the message's files
	export let enabled = true;

	// a picture the way her message draws one and the rig counts one (a bitmap: never an SVG), so the numbers agree
	const isPicture = (f: any) => !!f?.url && (f.type === 'image' || isRasterImageContentType(f?.content_type));
	// its number among the message's pictures (1-based), as the rig counts them
	$: n = files.slice(0, index + 1).filter(isPicture).length;
	$: st = enabled && chatId ? $hands[chatId] : null;
	$: pic = st ? pictureOf(st, messageId, n) : null;
	$: resting = !!pic && pic.as !== 'whole';
	$: word = restingWord(pic, $i18n.t);
	let busy = false;

	const tap = async (e: Event) => {
		e.preventDefault();
		e.stopPropagation();
		if (!pic || !chatId || busy) return;
		busy = true;
		await togglePicture(chatId, messageId, pic);
		busy = false;
	};
</script>

<div
	class="petal-pic-hand"
	class:resting
	data-petal-picture={pic?.pic ?? null}
	data-petal-picture-as={pic?.as ?? null}
>
	<slot />
	{#if pic}
		<Tooltip
			content={resting ? $i18n.t('bring it back to Petal') : $i18n.t('forget it now (her note takes its place)')}
			placement="bottom"
			className="pph-eye-at"
		>
			<button
				type="button"
				class="pph-eye"
				aria-pressed={resting}
				aria-label={resting ? $i18n.t('bring it back to Petal') : $i18n.t('forget it now')}
				disabled={busy}
				data-petal-picture-eye
				on:click={tap}
			>
				{#if resting}
					<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="size-3.5" aria-hidden="true"
						><path stroke-linecap="round" stroke-linejoin="round" d="M3.98 8.22A10.5 10.5 0 0 0 1.93 12C3.23 16.34 7.24 19.5 12 19.5c.99 0 1.95-.14 2.86-.4M6.23 6.23A10.45 10.45 0 0 1 12 4.5c4.76 0 8.77 3.16 10.07 7.5a10.52 10.52 0 0 1-4.29 5.77M6.23 6.23 3 3m3.23 3.23 3.65 3.65m7.89 7.89L21 21m-3.23-3.23-3.65-3.65m0 0a3 3 0 1 0-4.24-4.24m4.24 4.24L9.88 9.88" /></svg
					>
				{:else}
					<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="size-3.5" aria-hidden="true"
						><path stroke-linecap="round" stroke-linejoin="round" d="M2.04 12.32a1.01 1.01 0 0 1 0-.64C3.42 7.51 7.36 4.5 12 4.5c4.64 0 8.57 3.01 9.96 7.18.07.21.07.43 0 .64C20.58 16.49 16.64 19.5 12 19.5c-4.64 0-8.57-3.01-9.96-7.18Z" /><path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" /></svg
					>
				{/if}
			</button>
		</Tooltip>
		{#if resting}
			<Tooltip content={pic.note ?? $i18n.t('no note of it yet: nothing stands in its place')} placement="top" className="pph-mark-at">
				<span class="pph-mark" data-petal-picture-mark>{word}</span>
			</Tooltip>
		{/if}
	{/if}
</div>

<style>
	.petal-pic-hand {
		position: relative;
		display: inline-block;
		max-width: 100%;
	}
	/* her picture at rest: quieter, never hidden (her chat keeps it whole) */
	.petal-pic-hand.resting :global(img) {
		opacity: 0.42;
		filter: saturate(0.55);
		transition: opacity 0.2s ease, filter 0.2s ease;
	}
	/* the tooltips' own boxes carry the places (their reference must have a box of its own) */
	.petal-pic-hand :global(.pph-eye-at) {
		position: absolute;
		top: 0.4rem;
		right: 0.4rem;
		display: flex;
	}
	.petal-pic-hand :global(.pph-mark-at) {
		position: absolute;
		left: 0.45rem;
		bottom: 0.45rem;
		display: flex;
		max-width: calc(100% - 0.9rem);
	}
	.pph-eye {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 1.65rem;
		height: 1.65rem;
		border-radius: 999px;
		color: #fff;
		background: rgb(20 12 22 / 0.52);
		box-shadow: 0 0 0 1px rgb(255 255 255 / 0.14);
		backdrop-filter: blur(6px);
		opacity: 0;
		transition: opacity 0.15s ease;
		cursor: pointer;
	}
	.petal-pic-hand:hover .pph-eye,
	.petal-pic-hand:focus-within .pph-eye,
	.petal-pic-hand.resting .pph-eye,
	.pph-eye:focus-visible {
		opacity: 1;
	}
	@media (hover: none) {
		.pph-eye {
			opacity: 0.85;
		}
	}
	.pph-eye[aria-pressed='true'] {
		color: oklch(0.85 0.12 var(--p-h-accent, 352));
	}
	.pph-mark {
		max-width: 100%;
		padding: 0.1rem 0.5rem;
		border-radius: 999px;
		font-size: 0.68rem;
		line-height: 1.35;
		color: #fff;
		background: rgb(20 12 22 / 0.6);
		box-shadow: 0 0 0 1px oklch(0.711 0.214 var(--p-h-accent, 352) / 0.45);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		cursor: help;
	}
</style>
