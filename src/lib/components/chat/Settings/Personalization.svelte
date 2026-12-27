<script lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	import { getAccessToken } from '$lib/stores/session';
	import Switch from '$lib/components/common/Switch.svelte';
	import { config, settings } from '$lib/stores';
	import { createEventDispatcher, onMount, getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';
	import Dropdown from '$lib/components/common/Dropdown.svelte';
	import DropdownMenu from '$lib/components/common/DropdownMenu.svelte';
	import ExperimentalBadge from '$lib/components/common/ExperimentalBadge.svelte';
	import MemoryModal from './Personalization/MemoryModal.svelte';
	import MemoryList from './Personalization/MemoryList.svelte';
	import {
		addNewMemory,
		deleteMemoriesByUserId,
		deleteMemoryById,
		getMemories,
		updateMemoryMeta
	} from '$lib/apis/memories';
	import { withListFocus } from '$lib/utils/listFocus';
	import { toast } from 'svelte-sonner';
	import UserSettingRow from './UserSettingRow.svelte';
	import UserSettingSection from './UserSettingSection.svelte';
	import EllipsisHorizontal from '$lib/components/icons/EllipsisHorizontal.svelte';
	import Plus from '$lib/components/icons/Plus.svelte';
	import Search from '$lib/components/icons/Search.svelte';
	import Trash from '$lib/components/icons/Trash.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';

	const dispatch = createEventDispatcher();

	const i18n = getContext<Writable<i18nType>>('i18n');

	export let saveSettings: (settings: any) => void | Promise<void>;

	// ── petal: mirrors backend user-memory budget (utils/memory.py). keep in lockstep. ──
	const BUDGET = 6000;

	// Addons
	let enableMemory = false;

	// 🌸👁 what Petal sees of you (slice A8) · saved with your settings, read by the server per request
	let sightThumbs = true;
	let sightNotes = true;
	let sightDebug = false;
	const saveSight = () =>
		saveSettings({ petalSight: { thumbs: sightThumbs, notes: sightNotes, debug: sightDebug } });
	let memories: Memory[] = [];
	let loadingMemories = true;

	let showMemoryModal = false;
	let selectedMemory: Memory | null = null;
	let showClearConfirmDialog = false;
	let showDeleteConfirm = false;
	let searchInput: HTMLInputElement;
	let query = '';
	let memoryListElement: HTMLElement;
	const actionButtonClass =
		'shrink-0 text-xs text-base-500 transition-colors hover:text-base-900 dark:text-base-500 dark:hover:text-base-0';

	type Memory = {
		id: string;
		content: string;
		type?: string;
		path?: string;
		meta?: Record<string, any>;
		created_at?: number;
		updated_at?: number;
	};

	// ── petal helpers ── (byte-parity with backend memory_label + budget rule) ──
	const labelOf = (m: Memory) => (m.path ? `${m.path}: ${m.content}` : (m.content ?? ''));
	const isEnabled = (m: Memory) => (m.meta?.enabled ?? true) !== false;

	const byOrder = (a: Memory, b: Memory) => {
		const oa = a.meta?.order ?? Number.MAX_SAFE_INTEGER;
		const ob = b.meta?.order ?? Number.MAX_SAFE_INTEGER;
		if (oa !== ob) return oa - ob;
		const pa = a.path ?? '';
		const pb = b.path ?? '';
		if (pa !== pb) return pa < pb ? -1 : 1;
		return (a.created_at ?? 0) - (b.created_at ?? 0);
	};

	const matchesQuery = (m: Memory) => {
		const v = query.trim().toLowerCase();
		if (!v) return true;
		return (
			m.content?.toLowerCase().includes(v) ||
			m.path?.toLowerCase().includes(v) ||
			m.type?.toLowerCase().includes(v)
		);
	};

	// budget pass — mirrors backend exactly: enabled user rows only, in order,
	// cost = len(label) + join-\n, and it BREAKS at the first overflow (so the
	// dropped set is a clean suffix). status: 'in' | 'dropped' | 'off'.
	const computeBudget = (list: Memory[]) => {
		let used = 0;
		let added = 0;
		let over = false;
		const status = new Map<string, string>();
		for (const m of list) {
			if (!isEnabled(m)) {
				status.set(m.id, 'off');
				continue;
			}
			if (over) {
				status.set(m.id, 'dropped');
				continue;
			}
			const cost = labelOf(m).length + (added > 0 ? 1 : 0);
			if (used + cost > BUDGET) {
				over = true;
				status.set(m.id, 'dropped');
			} else {
				used += cost;
				added += 1;
				status.set(m.id, 'in');
			}
		}
		return { used, status };
	};

	$: allUser = memories.filter((m) => (m.type ?? 'user') === 'user').sort(byOrder);
	$: budget = computeBudget(allUser);
	$: userView = allUser.filter(matchesQuery);
	$: contextView = memories
		.filter((m) => m.type === 'context')
		.filter(matchesQuery)
		.sort((a, b) => (b.updated_at ?? 0) - (a.updated_at ?? 0));
	$: sortedMemories = [...allUser, ...contextView];  // ── petal: upstream's header count reads this
	$: pct = Math.min(100, (budget.used / BUDGET) * 100);

	const loadMemories = async () => {
		loadingMemories = true;
		memories =
			(await getMemories(getAccessToken()).catch((error) => {
				toast.error(`${error}`);
				return [];
			})) ?? [];
		loadingMemories = false;
	};

	// ── petal: enable/disable without touching content (no re-embed) ──
	const toggleMemory = async (m: Memory) => {
		const next = !isEnabled(m);
		m.meta = { ...(m.meta ?? {}), enabled: next };
		memories = memories;
		try {
			await updateMemoryMeta(petalToken(), m.id, { enabled: next });
		} catch (error) {
			toast.error(`${error}`);
			m.meta.enabled = !next;
			memories = memories;
		}
	};

	// ── petal: drag-to-order (writes integer meta.order, only for changed rows) ──
	let dragId: string | null = null;
	let overId: string | null = null;

	const onDragStart = (e: DragEvent, id: string) => {
		dragId = id;
		if (e.dataTransfer) e.dataTransfer.effectAllowed = 'move';
	};
	const onDragOver = (e: DragEvent, id: string) => {
		e.preventDefault();
		overId = id;
	};
	const onDragEnd = () => {
		dragId = null;
		overId = null;
	};
	const onDrop = async (e: DragEvent, id: string) => {
		e.preventDefault();
		const dropped = dragId;
		dragId = null;
		overId = null;
		if (!dropped || dropped === id) return;

		const list = allUser.slice();
		const from = list.findIndex((m) => m.id === dropped);
		const to = list.findIndex((m) => m.id === id);
		if (from < 0 || to < 0) return;
		const [moved] = list.splice(from, 1);
		list.splice(to, 0, moved);
		await persistOrder(list);
	};

	const persistOrder = async (ordered: Memory[]) => {
		const writes: Promise<any>[] = [];
		ordered.forEach((m, i) => {
			if (m.meta?.order !== i) {
				m.meta = { ...(m.meta ?? {}), order: i };
				writes.push(updateMemoryMeta(petalToken(), m.id, { order: i }));
			}
		});
		memories = memories; // resort from new orders
		if (writes.length) {
			try {
				await Promise.all(writes);
			} catch (error) {
				toast.error(`${error}`);
				await loadMemories();
			}
		}
	};

	const confirmDeleteMemory = (memory: Memory) => {
		selectedMemory = memory;
		showDeleteConfirm = true;
	};

	const editMemory = (memory: Memory) => {
		selectedMemory = memory;
		showMemoryModal = true;
	};

	let onClearConfirmed = async () => {
		const res = await deleteMemoriesByUserId(getAccessToken()).catch((error) => {
			toast.error(`${error}`);
			return null;
		});

		if (res && memories.length > 0) {
			toast.success($i18n.t('Memory cleared successfully'));
			memories = [];
		}
		showClearConfirmDialog = false;
	};

	// ── petal: export / import / copy — all ride existing endpoints ──
	// import is client-side; /delete/user already drops the chroma collection
	// (see memories.py), so a replace-restore is ghost-free. no new backend.
	let importMode: 'replace' | 'merge' = 'replace';
	let importing = false;
	let fileInput: HTMLInputElement;

	// clipboard that survives http on the phone (LAN IP:3000 = insecure context
	// → navigator.clipboard is undefined). falls back to execCommand.
	const petalCopy = async (text: string) => {
		try {
			if (window.isSecureContext && navigator?.clipboard?.writeText) {
				await navigator.clipboard.writeText(text);
			} else {
				const ta = document.createElement('textarea');
				ta.value = text;
				ta.style.position = 'fixed';
				ta.style.top = '-9999px';
				document.body.appendChild(ta);
				ta.focus();
				ta.select();
				document.execCommand('copy');
				document.body.removeChild(ta);
			}
			toast.success($i18n.t('Copied to clipboard'));
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	// a full, faithful mirror — every entry, enabled or silenced, user + context,
	// carrying meta (enabled / order / provenance) so a restore lands intact.
	const buildSnapshot = () => ({
		petal_memory_snapshot: 1,
		exported_at: new Date().toISOString(),
		count: memories.length,
		memories: memories.map((m) => ({
			content: m.content,
			type: m.type ?? 'user',
			path: m.path ?? null,
			meta: m.meta ?? {},
			created_at: m.created_at,
			updated_at: m.updated_at
		}))
	});

	const exportSnapshot = () => {
		const blob = new Blob([JSON.stringify(buildSnapshot(), null, 2)], {
			type: 'application/json'
		});
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
		a.href = url;
		a.download = `petal-memories-${stamp}.json`;
		document.body.appendChild(a);
		a.click();
		document.body.removeChild(a);
		URL.revokeObjectURL(url);
	};

	const copyAll = () => petalCopy(JSON.stringify(buildSnapshot(), null, 2));

	const chooseImport = (mode: 'replace' | 'merge') => {
		importMode = mode;
		fileInput?.click();
	};

	const onImportFile = async (event: Event) => {
		const input = event.target as HTMLInputElement;
		const file = input.files?.[0];
		input.value = ''; // let the same file be re-picked
		if (!file) return;

		let parsed: any;
		try {
			parsed = JSON.parse(await file.text());
		} catch {
			toast.error($i18n.t('That file is not valid JSON'));
			return;
		}
		const items = Array.isArray(parsed) ? parsed : parsed?.memories;
		if (!Array.isArray(items) || items.length === 0) {
			toast.error($i18n.t('No memories found in that file'));
			return;
		}
		await runImport(items, importMode);
	};

	const runImport = async (items: any[], mode: 'replace' | 'merge') => {
		importing = true;
		const tId = toast.loading(
			mode === 'replace' ? $i18n.t('Restoring memories…') : $i18n.t('Merging memories…')
		);
		try {
			if (mode === 'replace') {
				// drops rows AND the vector collection in one move → ghost-free
				await deleteMemoriesByUserId(petalToken());
				memories = [];
			}

			// merge: skip entries already present (type + path + content)
			const seen = new Set(
				mode === 'merge'
					? memories.map((m) => `${m.type ?? 'user'}\u0000${m.path ?? ''}\u0000${m.content}`)
					: []
			);

			let added = 0;
			let failed = 0;
			for (const it of items) {
				const content = (it?.content ?? '').trim();
				if (!content) continue;
				const type = it?.type === 'context' ? 'context' : 'user';
				const path = it?.path ?? '';
				const key = `${type}\u0000${path ?? ''}\u0000${content}`;
				if (mode === 'merge' && seen.has(key)) continue;
				try {
					await addNewMemory(petalToken(), content, type, path, it?.meta ?? undefined);
					seen.add(key);
					added += 1;
				} catch {
					failed += 1;
				}
			}

			await loadMemories();
			toast.dismiss(tId);
			if (failed) {
				toast.error($i18n.t('Restored {{added}}, {{failed}} failed', { added, failed }));
			} else {
				toast.success(
					mode === 'replace'
						? $i18n.t('Restored {{added}} memories', { added })
						: $i18n.t('Merged {{added}} new memories', { added })
				);
			}
		} catch (error) {
			toast.dismiss(tId);
			toast.error(`${error}`);
			await loadMemories();
		} finally {
			importing = false;
		}
	};

	onMount(async () => {
		enableMemory = $settings?.memory ?? $config?.features?.enable_memories ?? false;
		sightThumbs = $settings?.petalSight?.thumbs ?? true;
		sightNotes = $settings?.petalSight?.notes ?? true;
		sightDebug = $settings?.petalSight?.debug ?? false;
		await loadMemories();
	});
</script>

<form
	id="tab-personalization"
	class="flex flex-col h-full justify-between text-sm"
	on:submit|preventDefault={() => {
		dispatch('save');
	}}
>
	<div class="flex-1 min-h-0 overflow-y-auto scrollbar-hover pe-1.5">
		<UserSettingSection
			title={$i18n.t('settings.personal.personalization.sections.memory.title')}
			first
		>
			<UserSettingRow
				let:labelId
				description={$i18n
					.t('settings.personal.personalization.memory.description')
					.replace(
						$i18n.t('settings.personal.personalization.manageMemories.label'),
						$i18n.t('Add Memory')
					)}
			>
				<div slot="label" class="flex items-center gap-2">
					{$i18n.t('settings.personal.personalization.memory.label')}
					<ExperimentalBadge />
				</div>

				<Switch
					ariaLabelledbyId={labelId}
					bind:state={enableMemory}
					on:change={async () => {
						saveSettings({ memory: enableMemory });
					}}
				/>
			</UserSettingRow>

			{#if enableMemory}
				<div class="petal-mem" bind:this={memoryListElement}>
					<div class="mb-1 flex items-center">
						<div class="text-xs text-base-800 dark:text-base-200">
							{$i18n.t('settings.personal.personalization.savedMemories.label')}
							{#if !loadingMemories}
								<span class="ms-1 text-base-500 dark:text-base-400">{memories.length}</span>
							{/if}
						</div>
					</div>

					{#if loadingMemories}
						<div class="flex min-h-16 w-full items-center justify-center">
							<Spinner className="size-4" />
						</div>
					{:else}
						<div class="mb-2 flex min-w-0 items-center justify-between gap-3">
							{#if memories.length > 0}
								<div class="flex min-w-0 flex-1 items-center gap-2">
									<Search className="size-3.5 shrink-0 text-base-400 dark:text-base-600" />
									<div class="sr-only" aria-live="polite" aria-atomic="true">
										{#if query}
											{sortedMemories.length === 0
												? $i18n.t('No results found')
												: sortedMemories.length === 1
													? $i18n.t('1 item')
													: $i18n.t('{{count}} items', { count: sortedMemories.length })}
										{/if}
									</div>
									<input
										bind:this={searchInput}
										data-settings-search
										data-focus-fallback
										class="min-w-0 flex-1 bg-transparent py-0.5 text-xs text-base-700 outline-hidden placeholder:text-base-300 dark:text-base-300 dark:placeholder:text-base-700"
										bind:value={query}
										aria-label={$i18n.t('Search Memories')}
										placeholder={$i18n.t('Search Memories')}
										maxlength="500"
									/>
									{#if query}
										<div class="shrink-0">
											<button
												class="rounded-lg p-0.5 text-base-400 transition-colors hover:text-base-700 dark:text-base-600 dark:hover:text-base-300"
												type="button"
												aria-label={$i18n.t('Clear search')}
												on:click={() => {
													query = '';
													searchInput?.focus();
												}}
											>
												<XMark className="size-3" strokeWidth="2" />
											</button>
										</div>
									{/if}
								</div>
							{:else}
								<div class="min-w-0 flex-1"></div>
							{/if}

							<Dropdown closeOnSelect align="end">
								<Tooltip content={$i18n.t('Actions')}>
									<button
										class="relative flex size-6.5 shrink-0 items-center justify-center rounded-full border border-base-100 bg-base-50/60 text-base-500 transition-colors hover:bg-base-100 hover:text-base-900 aria-expanded:bg-base-100 aria-expanded:text-base-900 dark:border-base-850 dark:bg-base-850/50 dark:text-base-400 dark:hover:bg-base-850 dark:hover:text-base-0 dark:aria-expanded:bg-base-850 dark:aria-expanded:text-base-0"
										type="button"
										data-focus-fallback
										aria-label={$i18n.t('Actions')}
									>
										<EllipsisHorizontal className="size-3.5" />
									</button>
								</Tooltip>

								<div slot="content">
									<DropdownMenu className="min-w-[10.625rem] shadow-sm">
										<button
											class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-lg bg-transparent px-2 text-xs hover:text-base-900 disabled:cursor-default disabled:opacity-30 dark:hover:text-base-100"
											type="button"
											on:click={() => {
												selectedMemory = null;
												showMemoryModal = true;
											}}
										>
											<Plus className="size-3.5 shrink-0" strokeWidth="1.5" />
											<div class="min-w-0 flex-1 truncate text-start">{$i18n.t('Add Memory')}</div>
										</button>

										<div class="my-1 border-t border-gray-100 dark:border-gray-800"></div>

										<button
											class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-lg bg-transparent px-2 text-xs hover:text-gray-900 disabled:cursor-default disabled:opacity-30 dark:hover:text-gray-100"
											disabled={memories.length === 0}
											type="button"
											on:click={exportSnapshot}
										>
											<svg
												class="size-3.5 shrink-0"
												viewBox="0 0 24 24"
												fill="none"
												stroke="currentColor"
												stroke-width="1.5"
												stroke-linecap="round"
												stroke-linejoin="round"
												><path
													d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5"
												/><path d="M12 3v12m4.5-4.5L12 15l-4.5-4.5" /></svg
											>
											<div class="min-w-0 flex-1 truncate text-left">
												{$i18n.t('Export snapshot')}
											</div>
										</button>

										<button
											class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-lg bg-transparent px-2 text-xs hover:text-gray-900 disabled:cursor-default disabled:opacity-30 dark:hover:text-gray-100"
											disabled={memories.length === 0}
											type="button"
											on:click={copyAll}
										>
											<svg
												class="size-3.5 shrink-0"
												viewBox="0 0 24 24"
												fill="none"
												stroke="currentColor"
												stroke-width="1.5"
												stroke-linecap="round"
												stroke-linejoin="round"
												><rect x="9" y="9" width="11" height="11" rx="1.5" /><path
													d="M5 15H4.5A1.5 1.5 0 0 1 3 13.5v-9A1.5 1.5 0 0 1 4.5 3h9A1.5 1.5 0 0 1 15 4.5V5"
												/></svg
											>
											<div class="min-w-0 flex-1 truncate text-left">
												{$i18n.t('Copy all to clipboard')}
											</div>
										</button>

										<button
											class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-lg bg-transparent px-2 text-xs hover:text-gray-900 disabled:cursor-default disabled:opacity-30 dark:hover:text-gray-100"
											disabled={importing}
											type="button"
											on:click={() => chooseImport('replace')}
										>
											<svg
												class="size-3.5 shrink-0"
												viewBox="0 0 24 24"
												fill="none"
												stroke="currentColor"
												stroke-width="1.5"
												stroke-linecap="round"
												stroke-linejoin="round"
												><path
													d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5"
												/><path d="M12 15V3m4.5 4.5L12 3 7.5 7.5" /></svg
											>
											<div class="min-w-0 flex-1 truncate text-left">
												{$i18n.t('Import — replace all')}
											</div>
										</button>

										<button
											class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-lg bg-transparent px-2 text-xs hover:text-gray-900 disabled:cursor-default disabled:opacity-30 dark:hover:text-gray-100"
											disabled={importing}
											type="button"
											on:click={() => chooseImport('merge')}
										>
											<Plus className="size-3.5 shrink-0" strokeWidth="1.5" />
											<div class="min-w-0 flex-1 truncate text-left">
												{$i18n.t('Import — merge')}
											</div>
										</button>

										<div class="my-1 border-t border-gray-100 dark:border-gray-800"></div>

										<button
											class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-lg bg-transparent px-2 text-xs hover:text-base-900 disabled:cursor-default disabled:opacity-30 dark:hover:text-base-100"
											disabled={memories.length === 0}
											type="button"
											on:click={() => {
												showClearConfirmDialog = true;
											}}
										>
											<Trash className="size-3.5 shrink-0" strokeWidth="1.5" />
											<div class="min-w-0 flex-1 truncate text-start">
												{$i18n.t('settings.personal.personalization.clearMemory.label')}
											</div>
										</button>
									</DropdownMenu>
								</div>
							</Dropdown>
						</div>

						<!-- ─────────────────────  USER · your shelf  ───────────────────── -->
						<div class="mem-section">
							<div class="mem-sec-head">
								<span class="mem-sec-title">{$i18n.t('User Memory')}</span>
								<span class="mem-sec-sub">your shelf · drag to order</span>
								<span class="mem-flex"></span>
								<span class="mem-sec-count">{allUser.length}</span>
							</div>

							<!-- budget bar -->
							<div class="mem-bar-wrap" title="how full your always-on memory block is">
								<div class="mem-bar">
									<div class="mem-bar-fill" class:hot={pct > 90} style="width:{pct}%"></div>
								</div>
								<span class="mem-bar-num" class:hot={pct > 90}>{budget.used} / {BUDGET}</span>
							</div>

							{#if userView.length === 0}
								<div class="mem-empty">
									{#if allUser.length === 0}
										{$i18n.t('Memories accessible by LLMs will be shown here.')}
									{:else}
										{$i18n.t('No results found')}
									{/if}
								</div>
							{:else}
								<div class="mem-list">
									{#each userView as memory (memory.id)}
										{@const st = budget.status.get(memory.id)}
										<div
											class="mem-row"
											class:off={!isEnabled(memory)}
											class:dropped={st === 'dropped'}
											class:dragging={dragId === memory.id}
											class:over={overId === memory.id && dragId !== memory.id}
											draggable="true"
											on:dragstart={(e) => onDragStart(e, memory.id)}
											on:dragover={(e) => onDragOver(e, memory.id)}
											on:drop={(e) => onDrop(e, memory.id)}
											on:dragend={onDragEnd}
										>
											<span class="mem-grip" aria-hidden="true">⠿</span>

											<button
												type="button"
												class="mem-toggle"
												class:on={isEnabled(memory)}
												aria-label={isEnabled(memory) ? 'disable memory' : 'enable memory'}
												title={isEnabled(memory)
													? 'injected · click to silence'
													: 'silenced · click to arm'}
												on:click={() => toggleMemory(memory)}
											>
												<span class="mem-knob"></span>
											</button>

											<div class="mem-body">
												{#if memory.path}<span class="mem-path">{memory.path}</span>{/if}
												<span class="mem-text">{memory.content}</span>
												{#if st === 'dropped'}
													<span class="mem-flag">not injected · over budget</span>
												{:else if !isEnabled(memory)}
													<span class="mem-flag off">silenced</span>
												{/if}
											</div>

											<span class="mem-cost" title="characters this entry spends"
												>{labelOf(memory).length}</span
											>

											<div class="mem-actions">
												<button
													type="button"
													class={actionButtonClass + ' hover:underline'}
													on:click={() => editMemory(memory)}
												>
													{$i18n.t('Edit')}
												</button>
												<button
													type="button"
													class={actionButtonClass + ' hover:underline'}
													on:click={() => petalCopy(memory.content)}
												>
													{$i18n.t('Copy')}
												</button>
												<button
													type="button"
													class={actionButtonClass + ' hover:underline'}
													on:click={() => confirmDeleteMemory(memory)}
												>
													{$i18n.t('Remove')}
												</button>
											</div>
										</div>
									{/each}
								</div>
							{/if}
						</div>

						<!-- ─────────────────  CONTEXT · her ledger  ───────────────── -->
						<div class="mem-section context">
							<div class="mem-sec-head">
								<span class="mem-sec-title">{$i18n.t('Context')}</span>
								<span class="mem-sec-sub">what Petal remembers · she manages these</span>
								<span class="mem-flex"></span>
								<span class="mem-sec-count">{contextView.length}</span>
							</div>

							{#if contextView.length === 0}
								<div class="mem-empty">Nothing gathered yet — this fills as she learns.</div>
							{:else}
								<div class="mem-list">
									{#each contextView as memory (memory.id)}
										<div class="mem-row context" class:off={!isEnabled(memory)}>
											<button
												type="button"
												class="mem-toggle"
												class:on={isEnabled(memory)}
												aria-label={isEnabled(memory) ? 'silence context' : 'arm context'}
												title={isEnabled(memory)
													? 'retrievable · click to silence'
													: 'silenced · click to arm'}
												on:click={() => toggleMemory(memory)}
											>
												<span class="mem-knob"></span>
											</button>

											<div class="mem-body">
												{#if memory.path}<span class="mem-path">{memory.path}</span>{/if}
												<span class="mem-text">{memory.content}</span>
												{#if !isEnabled(memory)}<span class="mem-flag off">silenced</span>{/if}
											</div>

											<span class="mem-cost">{labelOf(memory).length}</span>

											<div class="mem-actions">
												<button
													type="button"
													class={actionButtonClass + ' hover:underline'}
													on:click={() => editMemory(memory)}
												>
													{$i18n.t('Edit')}
												</button>
												<button
													type="button"
													class={actionButtonClass + ' hover:underline'}
													on:click={() => petalCopy(memory.content)}
												>
													{$i18n.t('Copy')}
												</button>
												<button
													type="button"
													class={actionButtonClass + ' hover:underline'}
													on:click={() => confirmDeleteMemory(memory)}
												>
													{$i18n.t('Remove')}
												</button>
											</div>
										</div>
									{/each}
								</div>
							{/if}
						</div>
					{/if}
				</div>
			{/if}
		</UserSettingSection>

		<!-- 🌸👁 what Petal sees · the climax lines and the trail always ride; these are yours to quiet -->
		<UserSettingSection title="what Petal sees">
			<UserSettingRow
				let:labelId
				label="your thumbs"
				description="after a rated reply she reads a quiet thumbs-up or thumbs-down note, so an ick you never said aloud can still reach her"
			>
				<Switch ariaLabelledbyId={labelId} bind:state={sightThumbs} on:change={saveSight} />
			</UserSettingRow>
			<UserSettingRow
				let:labelId
				className="mt-2"
				label="show my notes"
				description="the words you left with a thumb ride with it"
			>
				<Switch ariaLabelledbyId={labelId} bind:state={sightNotes} disabled={!sightThumbs} on:change={saveSight} />
			</UserSettingRow>
			<UserSettingRow
				let:labelId
				className="mt-2"
				label="show what was added"
				description="a small chip under her reply with exactly what she read about you (debug)"
			>
				<Switch ariaLabelledbyId={labelId} bind:state={sightDebug} on:change={saveSight} />
			</UserSettingRow>
		</UserSettingSection>
	</div>

	<div class="shrink-0 flex justify-end pt-3 text-sm font-normal">
		<button
			class="flex h-7 shrink-0 items-center justify-center gap-1.5 rounded-lg bg-base-900 px-2.5 text-xs font-normal text-base-0 transition hover:bg-base-1000 disabled:opacity-60 dark:bg-base-100 dark:text-base-900 dark:hover:bg-base-0"
			type="submit"
		>
			{$i18n.t('Save')}
		</button>
	</div>
</form>

<input
	bind:this={fileInput}
	type="file"
	accept="application/json,.json"
	class="hidden"
	on:change={onImportFile}
/>

<ConfirmDialog
	title={$i18n.t('Clear Memory')}
	message={$i18n.t('Are you sure you want to clear all memories? This action cannot be undone.')}
	show={showClearConfirmDialog}
	on:confirm={onClearConfirmed}
	on:cancel={() => {
		showClearConfirmDialog = false;
	}}
/>

<ConfirmDialog
	title={$i18n.t('Delete Memory?')}
	show={showDeleteConfirm}
	on:confirm={() => {
		if (!selectedMemory) return;

		withListFocus(memoryListElement, selectedMemory, async (memory) => {
			const res = await deleteMemoryById(getAccessToken(), memory.id).catch((error) => {
				toast.error(`${error}`);
				return null;
			});

			if (res) {
				toast.success($i18n.t('Memory deleted successfully'));
				await loadMemories();
			}
			showDeleteConfirm = false;
		});
	}}
	on:cancel={() => {
		showDeleteConfirm = false;
	}}
>
	<div class="text-sm text-base-500 flex-1">
		{$i18n.t('Are you sure you want to delete this memory? This action cannot be undone.')}
		<div
			class="mt-2 max-h-32 overflow-y-auto whitespace-pre-wrap break-words rounded-lg border border-base-100/50 bg-base-50/40 p-2 text-xs text-base-600 dark:border-base-0/[0.04] dark:bg-base-0/[0.03] dark:text-base-400"
		>
			{selectedMemory?.content}
		</div>
	</div>
</ConfirmDialog>

<MemoryModal
	bind:show={showMemoryModal}
	memory={selectedMemory as any}
	on:save={async () => {
		await loadMemories();
	}}
/>

<style>
	/* 🌸 memory panel — STRUCTURE ONLY. every colour + font drinks from
	   petal/tokens.css on html.petal, so turning a global dial turns this
	   room too. nothing hardcoded → no drift.
	   (map: petal-owui-theme-and-memory-map.md) */

	.mem-section {
		margin-top: 0.5rem;
	}
	.mem-section.context {
		margin-top: 1rem;
		padding-top: 0.75rem;
		border-top: 1px solid var(--edge-soft);
	}

	.mem-sec-head {
		display: flex;
		align-items: baseline;
		gap: 0.5rem;
		margin-bottom: 0.5rem;
	}
	.mem-flex {
		flex: 1;
	}
	.mem-sec-title {
		font-size: 0.75rem;
		font-weight: 600;
		background: var(--grad-hairline);
		-webkit-background-clip: text;
		background-clip: text;
		-webkit-text-fill-color: transparent;
		letter-spacing: 0.01em;
	}
	.mem-sec-sub {
		font-size: 0.625rem;
		color: var(--whisper);
	}
	.mem-sec-count {
		font-family: var(--font-mono);
		font-size: 0.625rem;
		color: var(--mist);
	}

	/* budget bar */
	.mem-bar-wrap {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin-bottom: 0.6rem;
	}
	.mem-bar {
		flex: 1;
		height: 6px;
		border-radius: 999px;
		background: var(--obsidian);
		box-shadow: inset 0 0 0 1px var(--edge-soft);
		overflow: hidden;
	}
	.mem-bar-fill {
		height: 100%;
		border-radius: 999px;
		background: linear-gradient(90deg, var(--candy-light), var(--candy) 55%, var(--iris));
		box-shadow: 0 0 10px oklch(0.711 0.214 var(--p-h-accent) / 0.45);
		transition: width 0.25s ease;
	}
	.mem-bar-fill.hot {
		background: linear-gradient(90deg, var(--candy), var(--candy-deep));
		box-shadow: 0 0 10px oklch(0.607 0.198 var(--p-h-accent) / 0.55);
	}
	.mem-bar-num {
		font-family: var(--font-mono);
		font-size: 0.625rem;
		color: var(--mist);
		white-space: nowrap;
	}
	.mem-bar-num.hot {
		color: var(--candy-deep);
	}

	/* rows */
	.mem-list {
		display: flex;
		flex-direction: column;
		gap: 0.4rem;
	}
	.mem-row {
		display: flex;
		align-items: flex-start;
		gap: 0.55rem;
		padding: 0.5rem 0.6rem;
		border-radius: var(--radius-sm, 8px);
		background: linear-gradient(180deg, var(--obsidian-lit), var(--obsidian));
		box-shadow: inset 0 0 0 1px var(--edge-soft);
		transition:
			box-shadow 0.15s ease,
			opacity 0.15s ease,
			transform 0.08s ease;
	}
	.mem-row.over {
		box-shadow: inset 0 0 0 1px transparent;
		background:
			linear-gradient(var(--obsidian), var(--obsidian)) padding-box,
			var(--grad-hairline) border-box;
		border: 1px solid transparent;
	}
	.mem-row.dragging {
		opacity: 0.5;
	}
	.mem-row.off {
		opacity: 0.45;
	}
	.mem-row.dropped {
		opacity: 0.6;
		box-shadow: inset 0 0 0 1px oklch(0.607 0.198 var(--p-h-accent) / 0.35);
	}

	.mem-grip {
		color: var(--whisper);
		cursor: grab;
		font-size: 0.85rem;
		line-height: 1.2;
		user-select: none;
		padding-top: 1px;
	}
	.mem-grip:active {
		cursor: grabbing;
	}
	.mem-row.context .mem-grip {
		display: none;
	}

	/* Abyss toggle — obsidian track, candy when armed, gradient hairline */
	.mem-toggle {
		flex: 0 0 auto;
		width: 26px;
		height: 15px;
		border-radius: 999px;
		position: relative;
		margin-top: 1px;
		background: var(--obsidian);
		box-shadow: inset 0 0 0 1px var(--edge);
		transition:
			background 0.18s ease,
			box-shadow 0.18s ease;
		cursor: pointer;
	}
	.mem-toggle .mem-knob {
		position: absolute;
		top: 2px;
		left: 2px;
		width: 11px;
		height: 11px;
		border-radius: 50%;
		background: var(--whisper);
		transition:
			left 0.18s ease,
			background 0.18s ease;
	}
	.mem-toggle.on {
		background: linear-gradient(135deg, var(--candy), var(--iris));
		box-shadow: 0 0 8px oklch(0.711 0.214 var(--p-h-accent) / 0.4);
	}
	.mem-toggle.on .mem-knob {
		left: 13px;
		background: var(--candy-light);
	}

	.mem-body {
		min-width: 0;
		flex: 1;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.mem-path {
		font-family: var(--font-mono);
		font-size: 0.5625rem;
		color: var(--iris);
		opacity: 0.85;
	}
	.mem-text {
		font-size: 0.75rem;
		color: var(--pearl);
		white-space: pre-wrap;
		word-break: break-word;
		line-height: 1.4;
	}
	.mem-flag {
		font-family: var(--font-mono);
		font-size: 0.5rem;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: var(--candy-deep);
		margin-top: 2px;
	}
	.mem-flag.off {
		color: var(--whisper);
	}

	.mem-cost {
		flex: 0 0 auto;
		font-family: var(--font-mono);
		font-size: 0.5625rem;
		color: var(--mist);
		padding-top: 2px;
		min-width: 2.5ch;
		text-align: right;
	}

	.mem-actions {
		flex: 0 0 auto;
		display: flex;
		gap: 0.5rem;
		padding-top: 1px;
	}

	.mem-empty {
		min-height: 3rem;
		font-size: 0.6875rem;
		color: var(--whisper);
		padding: 0.25rem 0;
	}
</style>
