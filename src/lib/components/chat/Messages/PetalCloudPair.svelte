<script lang="ts">
	// ☁️ A-CLOUD · Petal summoned in a cloud room: once she's done, her summons and Petal's reply fold into one row
	// behind an 👁 (one tap opens it, one more folds it again, remembered for this tab) · the pair stays hidden from the
	// cloud until Lily ticks it: one door shows (or hides) both halves on the rig · nothing here moves while she's idle
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import { pairPeek, showPair, togglePair, type PairState } from '$lib/utils/petal-cloud';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	const i18n = getContext('i18n') as Writable<{ t: (s: string) => string }>;

	export let chatId: string;
	export let history: any;
	export let state: PairState;

	let busy = false;
	$: reply = history?.messages?.[state.replyId];
	$: peek = pairPeek(reply?.content ?? '');

	const tick = async () => {
		if (busy || !chatId) return;
		busy = true;
		const next = !state.shown;
		try {
			const changed = await showPair(getAccessToken(), chatId, state.herId ?? state.replyId, next);
			for (const id of changed) {
				const m = history.messages[id];
				if (m?.petal_cloud_pair) m.petal_cloud_pair = { ...m.petal_cloud_pair, shown: next };
			}
			history = history;
		} catch (e) {
			toast.error(`${e}`);
		} finally {
			busy = false;
		}
	};
</script>

<div
	class="petal-cloud-pair flex w-full items-center justify-between gap-2 text-xs text-base-500"
	data-petal-cloud-pair={state.key}
	data-petal-cloud-pair-open={state.folded ? 'false' : 'true'}
>
	<button
		type="button"
		class="flex min-w-0 items-center gap-1.5 rounded-lg px-1 py-0.5 text-start hover:bg-base-1000/5 dark:hover:bg-base-0/5"
		aria-expanded={!state.folded}
		on:click={() => togglePair(state.key)}
	>
		<span class="inline-flex shrink-0" aria-hidden="true"><PetalIcon name="eye" className="size-3.5" /></span>
		<span class="shrink-0">{$i18n.t('Petal')}</span>
		{#if state.folded && peek}<span class="min-w-0 truncate">· {peek}</span>{/if}
	</button>
	<button
		type="button"
		class="shrink-0 rounded-full px-2 py-0.5 ring-1 ring-base-200 dark:ring-base-800 {state.shown
			? 'bg-base-100 text-base-900 dark:bg-base-850 dark:text-base-100'
			: ''}"
		aria-pressed={state.shown}
		data-petal-cloud-show
		disabled={busy}
		on:click={tick}
	>
		{state.shown ? $i18n.t('shown to the cloud') : $i18n.t('show to the cloud')}
	</button>
</div>
