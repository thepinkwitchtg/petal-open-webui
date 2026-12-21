<script lang="ts">
	// 🌸 A52 · a text valve she can write in. OWUI gave every text valve a two-row box: her prompts, cards and notes
	// live in these now (Petal Voices, Petal Hush), so the box grows with its words (to about half the screen),
	// keeps a resize handle (her hand wins: once she drags it, it stops growing on its own), and ⤢ opens the
	// whole text in a full editor (monospace, wrapped, the whole screen on her phone) that saves back to the valve.
	// nothing animates and nothing runs at rest: the box measures itself only when its words change
	import { createEventDispatcher, getContext, onMount, tick } from 'svelte';
	import type { Writable } from 'svelte/store';

	import Modal from '../Modal.svelte';
	import Expand from '../../icons/Expand.svelte';

	const dispatch = createEventDispatcher();
	const i18n: Writable<any> = getContext('i18n');

	export let value: string | null = '';
	export let label = '';
	export let placeholder = '';
	export let required = false;
	export let id = '';

	let area: HTMLTextAreaElement;
	let editor: HTMLTextAreaElement;
	let open = false;
	let draft = '';
	let atOpen = ''; // her words when the editor opened (↺ brings them back)
	let manual = false; // she resized it by hand: her height stays
	let pressH = 0;

	const MIN_PX = 64;
	const maxPx = () => Math.max(160, Math.round((typeof window === 'undefined' ? 800 : window.innerHeight) * 0.45));

	/** the box as tall as its words, up to about half the screen (then it scrolls) */
	const grow = () => {
		if (!area || manual) return;
		area.style.height = 'auto';
		const h = Math.min(Math.max(area.scrollHeight + 2, MIN_PX), maxPx());
		area.style.height = `${h}px`;
		area.style.overflowY = area.scrollHeight + 2 > h ? 'auto' : 'hidden';
	};
	// her words changed (typed, pasted, the editor saved, the valve switched to Custom): measured once, on the next frame
	let queued = 0;
	const soon = () => {
		if (queued || typeof requestAnimationFrame === 'undefined') return;
		queued = requestAnimationFrame(() => {
			queued = 0;
			grow();
		});
	};
	$: (value, soon());

	// the resize handle: a press that ends at another height was her hand
	const pressed = () => (pressH = area?.offsetHeight ?? 0);
	const released = () => {
		if (area && pressH && Math.abs(area.offsetHeight - pressH) > 2) {
			manual = true;
			area.style.overflowY = 'auto';
		}
		pressH = 0;
	};

	const openEditor = async () => {
		draft = value ?? '';
		atOpen = draft;
		open = true;
		await tick();
		editor?.focus();
		editor?.setSelectionRange(0, 0);
		editor?.scrollTo({ top: 0 });
	};
	/** closing keeps what she wrote (Done, Esc, a tap outside): a long edit is never lost to a stray key */
	const close = () => {
		if (!open) return;
		open = false;
		if (draft !== (value ?? '')) {
			value = draft;
			dispatch('change');
		}
		soon();
	};

	$: lines = draft ? draft.split('\n').length : 0;
	$: chars = draft ? [...draft].length : 0;

	onMount(() => {
		soon();
		return () => {
			if (queued) cancelAnimationFrame(queued);
		};
	});
</script>

<div class="petal-valve-text relative" data-petal-valve-text={id || undefined}>
	<textarea
		bind:this={area}
		{id}
		class="w-full rounded-lg py-2 pl-4 pr-10 text-sm leading-relaxed dark:text-base-300 dark:bg-base-850 outline-hidden border border-base-100/30 dark:border-base-850/30"
		style="resize: vertical; min-height: {MIN_PX}px;"
		aria-label={label}
		{placeholder}
		bind:value
		autocomplete="off"
		spellcheck="true"
		{required}
		on:input={soon}
		on:pointerdown={pressed}
		on:pointerup={released}
		on:change={() => dispatch('change')}
	></textarea>
	<button
		type="button"
		class="petal-valve-expand absolute top-1.5 right-1.5 flex items-center justify-center size-8 rounded-lg text-base-500 hover:text-base-800 dark:hover:text-base-100 hover:bg-base-100/60 dark:hover:bg-base-800/60"
		title={$i18n.t('Open in a full editor')}
		aria-label={$i18n.t('Open {{name}} in a full editor', { name: label })}
		data-petal-valve-expand
		on:click={openEditor}
	>
		<Expand className="size-4" />
	</button>
</div>

{#if open}
	<Modal
		bind:show={open}
		size="full"
		containerClassName="p-0 sm:p-4"
		className="petal-valve-editor bg-base-0 dark:bg-base-900 sm:rounded-3xl flex flex-col h-[100dvh] sm:h-[86vh] sm:max-w-[62rem]"
		ariaLabel={label}
		onRequestClose={close}
	>
		<div class="flex items-center gap-2 px-4 pt-3 pb-2 sm:px-5 sm:pt-4">
			<div class="flex-1 min-w-0 truncate text-sm font-medium" data-petal-valve-editor-title>{label}</div>
			<button
				type="button"
				class="px-2.5 py-1 text-xs rounded-lg text-base-500 hover:bg-base-100/70 dark:hover:bg-base-800/60 disabled:opacity-40"
				disabled={draft === atOpen}
				title={$i18n.t('Bring back the words it had when you opened it')}
				data-petal-valve-revert
				on:click={() => {
					draft = atOpen;
					editor?.focus();
				}}>↺ {$i18n.t('Revert')}</button
			>
			<button
				type="button"
				class="px-3.5 py-1.5 text-sm rounded-full bg-base-900 text-base-0 dark:bg-base-100 dark:text-base-900"
				data-petal-valve-done
				on:click={close}>{$i18n.t('Done')}</button
			>
		</div>
		<textarea
			bind:this={editor}
			bind:value={draft}
			class="petal-valve-editor-text flex-1 min-h-0 w-full px-4 py-3 sm:px-5 text-[0.9rem] leading-relaxed font-mono bg-transparent outline-hidden resize-none border-t border-b border-base-100/40 dark:border-base-800/60"
			style="white-space: pre-wrap; overflow-wrap: anywhere; tab-size: 4;"
			aria-label={label}
			{placeholder}
			spellcheck="true"
			autocomplete="off"
			data-petal-valve-editor-text
			on:keydown={(e) => {
				if ((e.metaKey || e.ctrlKey) && (e.key === 's' || e.key === 'Enter')) {
					e.preventDefault();
					close();
				}
			}}
		></textarea>
		<div class="flex items-center gap-3 px-4 py-2 sm:px-5 text-xs text-base-500 tabular-nums">
			<span data-petal-valve-count>{chars} {$i18n.t('characters')} · {lines} {$i18n.t('lines')}</span>
			<span class="ms-auto hidden sm:inline">{$i18n.t('Ctrl+S or Esc keeps your words')}</span>
		</div>
	</Modal>
{/if}
