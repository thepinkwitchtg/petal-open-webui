<script lang="ts">
	// 🖐️ A59 · the eye on a message: set it aside from what Petal receives (drafts forgotten, focus kept), or bring it
	// back · no confirm, the same tap undoes it, nothing is deleted · the key `e` on the focused message does the same
	// (shift+e on a message with pictures)
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import { asideOf, hands, toggleAside } from '$lib/utils/petal-hands';
	import { isSavedChatId } from '$lib/utils/chatId';

	const i18n: Writable<any> = getContext('i18n');

	export let chatId: string | null = null;
	export let messageId: string;
	export let reveal = 'hover-reveal'; // the action row's own class for a button that shows on hover

	$: on = !!chatId && isSavedChatId(chatId);
	$: aside = on ? asideOf($hands[chatId as string], messageId) : false;
	let busy = false;

	const tap = async () => {
		if (!on || busy) return;
		busy = true;
		await toggleAside(chatId as string, messageId);
		busy = false;
	};
</script>

{#if on}
	<Tooltip
		content={aside ? $i18n.t('bring it back to Petal (e)') : $i18n.t('set it aside from what Petal receives (e)')}
		placement="bottom"
	>
		<button
			type="button"
			class="{aside ? '' : reveal} inline-flex size-7 shrink-0 items-center justify-center p-1.5 hover:bg-base-1000/5 dark:hover:bg-base-0/5 rounded-lg dark:hover:text-base-400 hover:text-base-600 transition petal-eye"
			class:petal-eye-aside={aside}
			aria-pressed={aside}
			aria-label={aside ? $i18n.t('bring it back to Petal') : $i18n.t('set it aside')}
			disabled={busy}
			data-petal-eye={messageId}
			on:click={tap}
		>
			{#if aside}
				<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="size-4" aria-hidden="true"
					><path stroke-linecap="round" stroke-linejoin="round" d="M3.98 8.22A10.5 10.5 0 0 0 1.93 12C3.23 16.34 7.24 19.5 12 19.5c.99 0 1.95-.14 2.86-.4M6.23 6.23A10.45 10.45 0 0 1 12 4.5c4.76 0 8.77 3.16 10.07 7.5a10.52 10.52 0 0 1-4.29 5.77M6.23 6.23 3 3m3.23 3.23 3.65 3.65m7.89 7.89L21 21m-3.23-3.23-3.65-3.65m0 0a3 3 0 1 0-4.24-4.24m4.24 4.24L9.88 9.88" /></svg
				>
			{:else}
				<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="size-4" aria-hidden="true"
					><path stroke-linecap="round" stroke-linejoin="round" d="M2.04 12.32a1.01 1.01 0 0 1 0-.64C3.42 7.51 7.36 4.5 12 4.5c4.64 0 8.57 3.01 9.96 7.18.07.21.07.43 0 .64C20.58 16.49 16.64 19.5 12 19.5c-4.64 0-8.57-3.01-9.96-7.18Z" /><path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" /></svg
				>
			{/if}
		</button>
	</Tooltip>
	{#if aside}
		<!-- the mark: one quiet word beside the eye while the message rests apart -->
		<span class="petal-eye-word" data-petal-eye-word>{$i18n.t('set aside')}</span>
	{/if}
{/if}

<style>
	.petal-eye-aside {
		color: oklch(0.78 0.13 var(--p-h-accent, 352));
	}
	.petal-eye-word {
		align-self: center;
		margin: 0 0.35rem 0 -0.1rem;
		font-size: 0.6875rem;
		white-space: nowrap;
		color: oklch(0.7 0.17 var(--p-h-accent, 352));
	}
</style>
