<script lang="ts">
	// ☁️ A-CLOUD-b · a zip she dropped into a room: one row for the zip, its files as a tree under it (folded until
	// she opens it; a search opens it on what matched) · nothing animates, nothing redraws while she looks
	import { getContext } from 'svelte';

	import { decodeString, formatFileSize } from '$lib/utils';
	import { treeRows, visibleRows, zipLine, type ZipGroup, type ZipItem } from '$lib/utils/petal-room';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	const i18n = getContext<typeof import('$lib/i18n').default>('i18n');

	export let group: ZipGroup;
	export let query = '';
	export let readOnly = false;
	export let removing: Set<string> = new Set();
	export let keyOf: (item: ZipItem) => string;
	export let onOpen: (item: ZipItem) => void = () => {};
	export let onRemove: (item: ZipItem) => void = () => {};
	export let onRemoveGroup: (group: ZipGroup) => void = () => {};

	let open = false;
	let folded = new Set<string>();

	$: rows = treeRows(group.items);
	$: searching = !!query.trim();
	$: shownRows = searching ? rows : visibleRows(rows, folded);
	$: groupBusy = group.items.length > 0 && group.items.every((item) => removing.has(keyOf(item)));

	const toggleDir = (path: string) => {
		const next = new Set(folded);
		if (next.has(path)) next.delete(path);
		else next.add(path);
		folded = next;
	};
</script>

<li data-petal-zip={group.id}>
	<div
		class="flex items-center gap-2.5 rounded-xl px-3 py-1.5 transition-colors hover:bg-base-50 dark:hover:bg-base-850/50"
	>
		<button
			type="button"
			class="flex min-w-0 flex-1 items-center gap-2.5 text-start"
			aria-expanded={open || searching}
			title={group.name}
			data-petal-zip-toggle
			on:click={() => (open = !open)}
		>
			<span class="inline-flex shrink-0" aria-hidden="true"><PetalIcon name="zip" className="size-3.5" /></span>
			<span class="min-w-0 shrink truncate text-[0.8125rem] leading-5 text-base-700 dark:text-base-200"
				>{decodeString(group.name)}</span
			>
			<span class="shrink-0 text-[0.6875rem] text-base-500 dark:text-base-400" aria-hidden="true"
				>{open || searching ? '▾' : '▸'}</span
			>
		</button>
		<span class="shrink-0 text-[0.6875rem] tabular-nums text-base-500 dark:text-base-400"
			>{zipLine(group)}</span
		>
		{#if !readOnly}
			<button
				type="button"
				class="flex size-5 shrink-0 items-center justify-center rounded-full text-base-500 transition hover:text-base-700 disabled:cursor-default dark:text-base-400 dark:hover:text-base-200"
				aria-label={$i18n.t('Remove the zip and its files')}
				title={$i18n.t('Remove')}
				data-petal-zip-remove
				disabled={groupBusy}
				on:click={() => onRemoveGroup(group)}
			>
				{#if groupBusy}<Spinner className="size-3" />{:else}<XMark className="size-3" />{/if}
			</button>
		{/if}
	</div>

	{#if open || searching}
		<ul class="pb-1" aria-label={group.name} data-petal-zip-tree>
			{#each shownRows as row (row.key)}
				{#if row.dir}
					<li>
						<button
							type="button"
							class="flex w-full items-center gap-2 rounded-lg py-1 pe-3 text-start text-[0.78125rem] leading-5 text-base-600 hover:bg-base-50 dark:text-base-300 dark:hover:bg-base-850/50"
							style="padding-inline-start: {1.5 + row.depth * 0.875}rem"
							aria-expanded={searching || !folded.has(row.path)}
							data-petal-zip-dir={row.path}
							on:click={() => toggleDir(row.path)}
						>
							<span aria-hidden="true">{searching || !folded.has(row.path) ? '▾' : '▸'}</span>
							<span class="min-w-0 truncate">{row.name}/</span>
						</button>
					</li>
				{:else if row.item}
					{@const item = row.item}
					{@const busy = removing.has(keyOf(item))}
					<li
						class="flex items-center gap-2 rounded-lg py-1 pe-3 hover:bg-base-50 dark:hover:bg-base-850/50"
						style="padding-inline-start: {1.5 + row.depth * 0.875}rem"
						data-petal-zip-file={row.path}
					>
						<button
							type="button"
							class="min-w-0 flex-1 truncate text-start text-[0.78125rem] leading-5 text-base-700 dark:text-base-200"
							title={row.path}
							on:click={() => onOpen(item)}>{row.name}</button
						>
						<span class="shrink-0 text-[0.6875rem] tabular-nums text-base-500 dark:text-base-400"
							>{item.size ? formatFileSize(item.size) : ''}</span
						>
						{#if !readOnly}
							<button
								type="button"
								class="flex size-5 shrink-0 items-center justify-center rounded-full text-base-500 transition hover:text-base-700 disabled:cursor-default dark:text-base-400 dark:hover:text-base-200"
								aria-label={$i18n.t('Remove File')}
								title={$i18n.t('Remove')}
								disabled={busy}
								on:click={() => onRemove(item)}
							>
								{#if busy}<Spinner className="size-3" />{:else}<XMark className="size-3" />{/if}
							</button>
						{/if}
					</li>
				{/if}
			{/each}
		</ul>
	{/if}
</li>
