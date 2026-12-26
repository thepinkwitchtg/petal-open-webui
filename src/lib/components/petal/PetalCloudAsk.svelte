<script lang="ts">
	// ☁️ A-CLOUD · the one question a move into a cloud room asks: a Petal chat's earlier turns would be sent to the
	// cloud · asked once per move (the server asks for it: 409 cloud_room_ask) · Escape, the backdrop or cancel: a no
	import { getContext, onDestroy } from 'svelte';
	import type { Writable } from 'svelte/store';

	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';
	import { moveAsk } from '$lib/utils/petal-cloud';

	const i18n = getContext('i18n') as Writable<{ t: (s: string) => string }>;

	let show = false;
	let opened: unknown = null; // each question opens the dialog once
	$: if ($moveAsk && $moveAsk !== opened) {
		opened = $moveAsk;
		show = true;
	}

	const answer = (yes: boolean) => $moveAsk?.resolve(yes);
	onDestroy(() => $moveAsk?.resolve(false));
</script>

<ConfirmDialog
	bind:show
	title={`☁️ ${$i18n.t('Move into a cloud room?')}`}
	message={$i18n.t('Her earlier turns would be sent to the cloud.')}
	confirmLabel={$i18n.t('Move it')}
	on:confirm={() => answer(true)}
	on:cancel={() => answer(false)}
/>
