<script lang="ts">
	// 🧹 A-NOEMOJI · a cloud room, quietly: OWUI's own outline cloud where the ☁️ sat, its words for whoever can't see it
	// (the same `data-petal-cloud-room` mark every page check reads)
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import Cloud from '$lib/components/icons/Cloud.svelte';

	const i18n: Writable<any> = getContext('i18n');

	export let className = 'size-3'; // the icon's size
	export let gap = false; // a little room before it, inside a line of words
</script>

<span
	class="petal-cloud-mark inline-flex shrink-0 items-center align-middle {gap ? 'ms-1' : ''}"
	data-petal-cloud-room
	role="img"
	aria-label={$i18n.t('cloud room')}
	title={$i18n.t('cloud room')}><Cloud {className} strokeWidth="1.5" /></span
>
