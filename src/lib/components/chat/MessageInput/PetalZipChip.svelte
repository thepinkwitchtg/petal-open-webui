<script lang="ts">
	// ☁️ A-CLOUD-b · a zip attached in a room's chat: one chip for all its files (a tap lists their paths), in her
	// composer and in her sent message alike · still until she taps it
	import { createEventDispatcher, getContext } from 'svelte';

	import { settings } from '$lib/stores';
	import { treeRows, zipLine, type ZipGroup } from '$lib/utils/petal-room';

	import XMark from '$lib/components/icons/XMark.svelte';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	const i18n = getContext<any>('i18n');
	const dispatch = createEventDispatcher();

	export let group: ZipGroup;
	export let dismissible = false;
	export let className = 'w-60';

	let open = false;
	let root: HTMLDivElement;
	$: rows = open ? treeRows(group.items) : [];

	const outside = (event: PointerEvent) => {
		if (open && root && !root.contains(event.target as Node)) open = false;
	};
</script>

<svelte:window
	on:pointerdown={outside}
	on:keydown={(event) => {
		if (open && event.key === 'Escape') open = false;
	}}
/>

<div bind:this={root} class="relative group {className}" data-petal-zip-chip={group.id}>
	<button
		type="button"
		class="flex h-8 w-full items-center gap-1.5 rounded-xl border border-base-50/30 bg-base-0 px-2.5 text-start text-[0.8125rem] leading-5 dark:border-base-800/30 dark:bg-base-850"
		aria-expanded={open}
		title={group.name}
		on:click={() => (open = !open)}
	>
		<span class="inline-flex shrink-0" aria-hidden="true"><PetalIcon name="zip" className="size-3.5" /></span>
		<span class="min-w-0 flex-1 truncate pe-1 font-normal dark:text-base-100">{group.name}</span>
		<span class="max-w-[45%] shrink-0 truncate text-[0.6875rem] text-base-500">{zipLine(group)}</span>
	</button>

	{#if dismissible}
		<div class="absolute -end-[3px] -top-[3px] flex">
			<button
				aria-label={$i18n.t('Remove the zip and its files')}
				class="rounded-full border border-base-50 bg-base-0 text-base-1000 {($settings?.highContrastMode ??
				false)
					? ''
					: 'hover-reveal transition'}"
				type="button"
				data-petal-zip-chip-remove
				on:click|stopPropagation={() => dispatch('dismiss')}
			>
				<XMark className={'size-4'} />
			</button>
		</div>
	{/if}

	{#if open}
		<div
			class="absolute start-0 top-full z-30 mt-1 max-h-64 w-72 overflow-y-auto rounded-xl border border-base-100 bg-base-0 p-1.5 text-[0.75rem] leading-5 shadow-lg dark:border-base-800 dark:bg-base-900"
			role="list"
			aria-label={group.name}
			data-petal-zip-chip-list
		>
			{#each rows as row (row.key)}
				<div
					role="listitem"
					class="truncate {row.dir ? 'text-base-600 dark:text-base-300' : 'text-base-800 dark:text-base-100'}"
					style="padding-inline-start: {0.25 + row.depth * 0.75}rem"
					title={row.path}
				>
					{row.dir ? `${row.name}/` : row.name}
				</div>
			{/each}
		</div>
	{/if}
</div>
