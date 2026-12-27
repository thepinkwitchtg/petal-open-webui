<script lang="ts">
	import { getAccessToken } from '$lib/stores/session';
	import { getContext, onDestroy } from 'svelte';
	import { writable } from 'svelte/store';
	import { goto } from '$app/navigation';
	import { toast } from 'svelte-sonner';
	import { v4 as uuidv4 } from 'uuid';
	import type { AppLayoutContext } from '$lib/types';

	import {
		chatId,
		config,
		embed,
		selectedFolder,
		settings,
		showEmbeds,
		showTabs,
		user
	} from '$lib/stores';
	import { updateFolderDetails, type FolderDetails } from '$lib/stores/folderStates';
	import { getFolderById, updateFolderById } from '$lib/apis/folders';
	import { uploadFile } from '$lib/apis/files';
	import { decodeString, formatFileSize } from '$lib/utils';
	import { withListFocus } from '$lib/utils/listFocus';
	import { isRoom } from '$lib/utils/petal-cloud';
	import {
		budgetLine,
		filesModeOf,
		fmtNumber,
		isZip,
		roomBudget,
		sendZip,
		unpackedLine,
		zipGroups,
		zipIdOf,
		type BudgetView,
		type ZipGroup
	} from '$lib/utils/petal-room';
	import PetalZipTree from './PetalZipTree.svelte';

	import FilesOverlay from '$lib/components/chat/MessageInput/FilesOverlay.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import ChatBubble from '$lib/components/icons/ChatBubble.svelte';
	import Database from '$lib/components/icons/Database.svelte';
	import DocumentPage from '$lib/components/icons/DocumentPage.svelte';
	import Folder from '$lib/components/icons/Folder.svelte';
	import PageEdit from '$lib/components/icons/PageEdit.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';

	const i18n = getContext<typeof import('$lib/i18n').default>('i18n');
	const appLayout = getContext<AppLayoutContext | undefined>('appLayout');

	/** The folder's knowledge as a list, saved as soon as it changes, like the edit modal's Knowledge field. */
	export let folder: FolderDetails | null = null;
	export let readOnly = false;
	/** Opens the knowledge picker, which lives with the section's toolbar button. */
	export let onPick: () => void = () => {};

	type Item = {
		type?: string;
		id?: string | null;
		name?: string;
		description?: string;
		size?: number;
		status?: string;
		itemId?: string;
		context?: string;
		[key: string]: any;
	};

	let uploads: Item[] = [];
	let removing = new Set<string>();
	let saving = 0;
	let dragging = false;
	let inputElement: HTMLInputElement;
	let listElement: HTMLUListElement;

	$: files = (folder?.data?.files ?? []) as Item[];
	/** Everything shown, saved first, so the count in the toolbar matches the list. */
	export let items: Item[] = [];
	// Filters what's shown by name; adding and removing still use every item.
	export let query = '';
	$: items = [...files, ...uploads];
	const matches = (item: Item, q: string) =>
		!q || (item.petal_path ?? item.name ?? '').toLowerCase().includes(q);
	// ☁️ A-CLOUD-b · a zip's files gather under the zip (a tree), the rest stay a list
	$: split = zipGroups(items);
	$: q = query.trim().toLowerCase();
	$: shownRest = split.rest.filter((item) => matches(item, q));
	$: shownGroups = split.groups
		.map((g) => (q ? { ...g, items: g.items.filter((item) => matches(item, q)) } : g))
		.filter((g) => g.items.length);
	$: shown = [...shownRest, ...shownGroups.flatMap((g) => g.items)];

	// ☁️ A-CLOUD-b · a whole room says what a cloud reply takes of its files (asked again only when they change)
	$: room = isRoom(folder);
	$: whole = room && filesModeOf(folder) === 'whole';
	let budget: BudgetView | null = null;
	let budgetKey = '';
	let budgetOpen = false;
	let budgetTimer: ReturnType<typeof setTimeout> | null = null;
	let budgetTries = 0;
	$: wantBudget =
		whole && folder?.id
			? `${folder.id}|${folder?.data?.petal_cloud?.budget ?? ''}|${files.map((f) => keyOf(f)).join(',')}`
			: '';
	$: if (wantBudget !== budgetKey) {
		budgetTries = 0;
		void loadBudget(wantBudget);
	}
	async function loadBudget(key: string) {
		budgetKey = key;
		if (budgetTimer) clearTimeout(budgetTimer);
		budgetTimer = null;
		if (!key || !folder?.id) {
			budget = null;
			return;
		}
		const view = await roomBudget(getAccessToken(), folder.id).catch(() => null);
		if (budgetKey !== key) return;
		budget = view;
		// a file still being read: asked again a few times (only while one is), never on an idle room
		if (view?.waiting?.some((w) => w.why === 'waiting') && budgetTries < 24) {
			budgetTries++;
			budgetTimer = setTimeout(() => {
				if (budgetKey === key) void loadBudget(key);
			}, 5000);
		}
	}
	onDestroy(() => {
		if (budgetTimer) clearTimeout(budgetTimer);
	});

	$: canUpload =
		!readOnly && ($user?.role === 'admin' || ($user?.permissions?.chat?.file_upload ?? true));

	const keyOf = (item: Item) => `${item.type ?? 'file'}:${item.id ?? item.itemId}`;
	const sameEntry = (a: Item, b: Item) =>
		(a.type ?? 'file') === (b.type ?? 'file') && a.id === b.id;

	const maxFiles = () => {
		const max = $config?.features?.folder_max_file_count;
		return max ? Number(max) : null;
	};

	// Changes save one at a time against the folder's latest list, so uploads finishing together
	// and a shared folder's other editors don't overwrite each other's additions.
	let queue: Promise<unknown> = Promise.resolve();
	function save(change: (current: Item[]) => Item[] | null): Promise<boolean> {
		const folderId = folder?.id;
		if (!folderId || readOnly) return Promise.resolve(false);
		saving++;
		const run = queue
			.then(async () => {
				const latest = await getFolderById(getAccessToken(), folderId);
				const next = change((latest?.data?.files ?? []) as Item[]);
				if (!next) return false;
				const updated = await updateFolderById(getAccessToken(), folderId, {
					data: { files: next }
				});
				if (!updated) return false;
				updateFolderDetails(folderId, updated);
				selectedFolder.update((current) =>
					current?.id === folderId ? { ...current, ...updated } : current
				);
				return true;
			})
			.catch((error) => {
				toast.error(`${error?.detail ?? error}`);
				return false;
			})
			.finally(() => saving--);
		queue = run;
		return run;
	}

	/** Adds a knowledge base, note, chat or file picked from the knowledge picker. */
	export function add(item: Item) {
		if (readOnly || items.some((entry) => sameEntry(entry, item))) return;
		void save((current) => {
			if (current.some((entry) => sameEntry(entry, item))) return null;
			const max = maxFiles();
			if (max && current.length >= max) {
				toast.error($i18n.t('Maximum number of files per folder is {{max}}.', { max }));
				return null;
			}
			return [...current, item];
		});
	}

	async function remove(item: Item) {
		if (item.status === 'error') {
			uploads = uploads.filter((entry) => entry.itemId !== item.itemId);
			return;
		}
		const key = keyOf(item);
		removing = new Set(removing).add(key);
		await save((current) => current.filter((entry) => !sameEntry(entry, item)));
		removing.delete(key);
		removing = removing;
	}

	/** Opens the file chooser. */
	export function upload() {
		if (canUpload) inputElement?.click();
	}

	async function uploadOne(file: File) {
		if (file.size === 0) {
			toast.error($i18n.t('You cannot upload an empty file.'));
			return;
		}
		const maxSize = $config?.file?.max_size ?? null;
		if (maxSize !== null && file.size > maxSize * 1024 * 1024) {
			toast.error($i18n.t(`File size should not exceed {{maxSize}} MB.`, { maxSize }));
			return;
		}
		if (file.type.startsWith('image/')) {
			toast.error($i18n.t(`Unsupported file type.`));
			return;
		}
		const max = maxFiles();
		if (max && items.length >= max) {
			toast.error($i18n.t('Maximum number of files per folder is {{max}}.', { max }));
			return;
		}

		const itemId = uuidv4();
		const pending: Item = {
			type: 'file',
			file: '',
			id: null,
			url: '',
			name: file.name,
			collection_name: '',
			status: 'uploading',
			size: file.size,
			error: '',
			itemId
		};
		uploads = [...uploads, pending];
		let failed = false;

		try {
			// Audio and video are transcribed on upload, in the user's speech-to-text language.
			const language = $settings?.audio?.stt?.language;
			const metadata =
				(file.type.startsWith('audio/') || file.type.startsWith('video/')) && language
					? { language }
					: null;
			const uploaded = await uploadFile(getAccessToken(), file, metadata);
			if (!uploaded) return;
			if (uploaded.error) {
				toast.warning(uploaded.error);
				failed = true;
				uploads = uploads.map((entry) =>
					entry.itemId === itemId ? { ...entry, status: 'error', error: uploaded.error } : entry
				);
				return;
			}

			const item: Item = {
				...pending,
				status: 'uploaded',
				file: uploaded,
				id: uploaded.id,
				collection_name: uploaded?.meta?.collection_name || uploaded?.collection_name,
				url: `${uploaded.id}`
			};
			await save((current) => {
				const max = maxFiles();
				if (max && current.length >= max) {
					toast.error($i18n.t('Maximum number of files per folder is {{max}}.', { max }));
					return null;
				}
				return [...current, item];
			});
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			if (!failed) uploads = uploads.filter((entry) => entry.itemId !== itemId);
		}
	}

	function uploadAll(list: FileList | File[] | null | undefined) {
		if (!canUpload) {
			if (!readOnly) toast.error($i18n.t('You do not have permission to upload files.'));
			return;
		}
		for (const file of Array.from(list ?? [])) void (room && isZip(file) ? uploadZip(file) : uploadOne(file));
	}

	/** ☁️ A-CLOUD-b · a zip into a room: the server unpacks it into files keeping their paths (in the save queue, so
	 *  nothing she adds meanwhile is lost) */
	function uploadZip(file: File) {
		const folderId = folder?.id;
		if (!folderId || readOnly) return;
		const itemId = uuidv4();
		uploads = [
			...uploads,
			{ type: 'file', id: null, name: file.name, status: 'uploading', size: file.size, itemId, petal_unpacking: true }
		];
		saving++;
		const run = queue
			.then(async () => {
				const answer = await sendZip(getAccessToken(), file, folderId, 'room');
				const latest = await getFolderById(getAccessToken(), folderId);
				if (latest) {
					updateFolderDetails(folderId, latest);
					selectedFolder.update((current) =>
						current?.id === folderId ? { ...current, ...latest } : current
					);
				}
				if (answer.zip.files) toast.success(unpackedLine(answer));
				else
					toast.warning(
						`📦 ${answer.zip.name}: ${$i18n.t('nothing in it is text')}${answer.skipped_line ? ` · ${answer.skipped_line}` : ''}`
					);
				return true;
			})
			.catch((error) => {
				toast.error(`📦 ${file.name}: ${error?.message ?? error}`);
				return false;
			})
			.finally(() => {
				saving--;
				uploads = uploads.filter((entry) => entry.itemId !== itemId);
			});
		queue = run;
	}

	function removeGroup(group: ZipGroup) {
		const keys = group.items.map(keyOf);
		removing = new Set([...removing, ...keys]);
		void save((current) => current.filter((entry) => zipIdOf(entry) !== group.id)).finally(() => {
			for (const key of keys) removing.delete(key);
			removing = removing;
		});
	}

	// Notes and chats open as their own page, in a tab beside the folder like chats do.
	const pageOf = (item: Item) =>
		!item.id
			? null
			: item.type === 'note'
				? `/notes/${item.id}`
				: item.type === 'chat'
					? `/c/${item.id}`
					: null;
	const canOpen = (item: Item) =>
		!['uploading', 'error'].includes(item.status ?? '') &&
		(!!pageOf(item) || ['file', 'collection'].includes(item.type ?? 'file'));

	function open(item: Item) {
		if (!canOpen(item)) return;
		const href = pageOf(item);
		if (href) {
			if (appLayout?.openPageTab) appLayout.openPageTab({ href, label: item.name ?? '' });
			else void goto(href);
			return;
		}
		if (item.id) openFile(item);
	}

	// A file's tab can switch it between focused retrieval and its full text while the folder is shown.
	let openedFiles: { folderId?: string; item: Item }[] = [];
	const attachedFiles = writable<Item[]>([]);
	$: attachedFiles.set(
		readOnly
			? []
			: openedFiles
					.filter(
						(file) =>
							file.folderId === folder?.id && files.some((entry) => sameEntry(entry, file.item))
					)
					.map((file) => file.item)
	);
	onDestroy(() => {
		attachedFiles.set([]);
		if ($embed?.file?.attachedFiles === attachedFiles) embed.set(null);
	});

	function openFile(item: Item) {
		const attachment = { ...item, type: item.type ?? 'file' };
		openedFiles = [
			...openedFiles.filter((file) => !sameEntry(file.item, item)),
			{ folderId: folder?.id, item: attachment }
		];
		showTabs.set(true);
		showEmbeds.set(true);
		embed.set({
			file: {
				id: item.type === 'collection' ? undefined : item.id,
				knowledgeId: item.type === 'collection' ? item.id : null,
				page: null,
				passages: [],
				content: item.file?.data?.content ?? '',
				attachment,
				attachedFiles,
				onAttachmentChange: () => {
					const { context } = attachment as Item;
					void save((current) =>
						current.map((entry) =>
							sameEntry(entry, attachment)
								? context
									? { ...entry, context }
									: (({ context, ...rest }) => rest)(entry)
								: entry
						)
					);
				}
			},
			key: item.id,
			url: item.url,
			title: decodeString(item.name ?? ''),
			chatId: $chatId
		});
	}

	const typeLabel = (item: Item) =>
		item.type === 'collection'
			? $i18n.t('Knowledge')
			: item.type === 'note'
				? $i18n.t('Note')
				: item.type === 'chat'
					? $i18n.t('Chat')
					: item.type === 'folder'
						? $i18n.t('Folder')
						: $i18n.t('File');

	const isFiles = (event: DragEvent) => event.dataTransfer?.types.includes('Files') ?? false;
</script>

<input
	bind:this={inputElement}
	type="file"
	hidden
	multiple
	on:change={(event) => {
		uploadAll(event.currentTarget.files);
		event.currentTarget.value = '';
	}}
/>

<!-- Dropped files land in the folder, not in the composer (see MessageInput's isAttachmentDrop). -->
<div
	class="relative h-full"
	data-file-drop-target
	role="region"
	aria-label={$i18n.t('Knowledge')}
	aria-busy={saving > 0}
	on:dragover={(event) => {
		if (!canUpload || !isFiles(event)) return;
		event.preventDefault();
		dragging = true;
	}}
	on:dragleave={(event) => {
		if (!event.currentTarget.contains(event.relatedTarget as Node)) dragging = false;
	}}
	on:drop={(event) => {
		dragging = false;
		if (!canUpload || !isFiles(event)) return;
		event.preventDefault();
		uploadAll(event.dataTransfer?.files);
	}}
>
	<div class="sr-only" aria-live="polite" aria-atomic="true">
		{#if query.trim()}
			{shown.length === 0
				? $i18n.t('No results found')
				: shown.length === 1
					? $i18n.t('1 item')
					: $i18n.t('{{count}} items', { count: shown.length })}
		{/if}
	</div>
	{#if !items.length}
		<div class="flex h-full flex-col items-center justify-center gap-1 px-6 pb-16 text-center">
			<div class="text-sm text-base-800 dark:text-base-100">{$i18n.t('No knowledge yet')}</div>
			<div class="text-xs text-base-500 dark:text-base-400">
				{readOnly
					? $i18n.t('Knowledge added to this folder will show up here.')
					: $i18n.t('Add knowledge bases, notes, or files. New chats in this folder can use them.')}
			</div>
			{#if !readOnly}
				<div class="mt-2 flex items-center gap-3 text-xs">
					<button
						type="button"
						class="text-base-400 transition-colors hover:text-base-600 dark:text-base-500 dark:hover:text-base-300"
						on:click={onPick}>{$i18n.t('Add knowledge')}</button
					>
					{#if canUpload}
						<button
							type="button"
							class="text-base-400 transition-colors hover:text-base-600 dark:text-base-500 dark:hover:text-base-300"
							on:click={upload}>{$i18n.t('Upload Files')}</button
						>
					{/if}
				</div>
			{/if}
		</div>
	{:else if query.trim() && !shown.length}
		<div
			class="flex h-full items-center justify-center px-6 pb-16 text-sm text-base-500 dark:text-base-400"
		>
			{$i18n.t('No results found')}
		</div>
	{:else}
		<ul
			bind:this={listElement}
			class="scrollbar-hidden h-full overflow-y-auto px-3"
			aria-label={$i18n.t('Knowledge')}
		>
			{#if whole && budget}
				<!-- ☁️ A-CLOUD-b · what a cloud reply takes of the room's files, and what didn't fit (never cut) -->
				<li class="px-3 pb-1 pt-0.5" data-petal-room-budget>
					<button
						type="button"
						class="w-full text-start text-[0.71875rem] leading-5 text-base-600 disabled:cursor-default dark:text-base-300"
						aria-expanded={budget.over.length ? budgetOpen : undefined}
						disabled={!budget.over.length}
						on:click={() => (budgetOpen = !budgetOpen)}>{budgetLine(budget)}</button
					>
					{#if budgetOpen && budget.over.length}
						<div class="text-[0.71875rem] leading-5 text-base-600 dark:text-base-300" data-petal-room-over>
							{#each budget.over as row (row.path)}
								<div class="truncate" title={row.path}>
									{row.path} · ≈{fmtNumber(row.tokens ?? 0)}
								</div>
							{/each}
						</div>
					{/if}
				</li>
			{/if}
			{#each shownRest as item (keyOf(item))}
				{@const busy = item.status === 'uploading' || removing.has(keyOf(item))}
				<li
					class="flex items-center gap-2.5 rounded-xl px-3 py-1.5 transition-colors hover:bg-base-50 dark:hover:bg-base-850/50"
				>
					<button
						type="button"
						class="flex min-w-0 flex-1 items-center gap-2.5 text-start disabled:cursor-default"
						disabled={!canOpen(item)}
						title={item.error || item.description || item.name || item.id || ''}
						on:click={() => open(item)}
					>
						<span class="shrink-0 text-base-400 dark:text-base-500">
							{#if busy}
								<Spinner className="size-3.5" />
							{:else if item.type === 'collection'}
								<Database className="size-3.5" />
							{:else if item.type === 'note'}
								<PageEdit className="size-3.5" />
							{:else if item.type === 'chat'}
								<ChatBubble className="size-3.5" />
							{:else if item.type === 'folder'}
								<Folder className="size-3.5" />
							{:else}
								<DocumentPage className="size-3.5" />
							{/if}
						</span>
						<span
							class="min-w-0 shrink truncate text-[0.8125rem] leading-5 text-base-700 dark:text-base-200"
							>{decodeString(item.name || item.id || '')}</span
						>
						{#if item.context === 'full'}
							<span class="hidden shrink-0 text-xs text-base-400 @md:block dark:text-base-500"
								>{$i18n.t('Full text')}</span
							>
						{/if}
					</button>
					<span class="shrink-0 text-[0.6875rem] tabular-nums text-base-400 dark:text-base-500">
						{#if item.status === 'uploading' && item.petal_unpacking}
							{$i18n.t('Unpacking')}
						{:else if item.status === 'uploading'}
							{$i18n.t('Uploading')}
						{:else if item.status === 'error'}
							{$i18n.t('Failed')}
						{:else if (item.type ?? 'file') === 'file' && item.size}
							{formatFileSize(item.size)}
						{:else}
							{typeLabel(item)}
						{/if}
					</span>
					{#if !readOnly && item.status !== 'uploading'}
						<button
							type="button"
							class="flex size-5 shrink-0 items-center justify-center rounded-full text-base-400 transition hover:text-base-700 disabled:opacity-50 dark:text-base-500 dark:hover:text-base-200"
							data-focus-row={keyOf(item)}
							aria-label={$i18n.t('Remove File')}
							title={$i18n.t('Remove')}
							disabled={busy}
							on:click={() => withListFocus(listElement, keyOf(item), () => remove(item))}
							><XMark className="size-3" /></button
						>
					{/if}
				</li>
			{/each}
			{#each shownGroups as group (group.id)}
				<PetalZipTree
					{group}
					{query}
					{readOnly}
					{removing}
					{keyOf}
					onOpen={(item) => open(item)}
					onRemove={(item) => withListFocus(listElement, keyOf(item), () => remove(item))}
					onRemoveGroup={removeGroup}
				/>
			{/each}
		</ul>
	{/if}

	<FilesOverlay show={dragging} />
</div>
