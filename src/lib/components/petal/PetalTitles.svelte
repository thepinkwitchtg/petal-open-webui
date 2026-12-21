<script lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	// 📜 A53 · one chat's titles: every name it wore (who gave it, when), wear any of them again, hand a renamed
	// chat back to Petal ("evolve again"), or ask her for a new title now. phone first: big rows, big taps.
	// one sheet for the whole app (the app layout mounts it), opened by `titlesSheet` from a chat's menu, so a
	// sidebar that re-renders never closes it. it reads the rig when it opens and again when a title lands
	// (`petal:title`, from the layout); nothing runs while it's closed, and nothing animates
	import { getContext, onDestroy, tick } from 'svelte';
	import type { Writable } from 'svelte/store';

	import Modal from '$lib/components/common/Modal.svelte';
	import Switch from '$lib/components/common/Switch.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';
	import { formatMessageTimestamp } from '$lib/utils';
	import {
		askTitleNow,
		getChatTitles,
		restoreChatTitle,
		setChatTitleEvolve,
		type ChatTitles,
		type TitleRow
	} from '$lib/apis/petal-titles';
	import { BY_MARK, titlesSheet } from '$lib/utils/petal-titles';

	const i18n: Writable<any> = getContext('i18n');

	$: chatId = $titlesSheet ?? '';
	$: show = !!$titlesSheet;
	const hide = () => titlesSheet.set(null);

	let state: ChatTitles | null = null;
	let err = '';
	let busy = false; // a tap is on its way to the rig
	let asked = false; // her "ask Petal now" waits for its answer
	let said = ''; // the last answer to her ask, when no title came
	let waitTimer: ReturnType<typeof setTimeout> | null = null;

	const load = async () => {
		if (!chatId) return;
		try {
			state = await getChatTitles(petalToken(), chatId);
			err = '';
		} catch (e) {
			err = String((e as Error)?.message ?? e);
		}
	};

	const heard = (e: Event) => {
		const d = (e as CustomEvent).detail ?? {};
		if (d.chatId !== chatId) return;
		if (asked) {
			asked = false;
			if (waitTimer) clearTimeout(waitTimer);
			said = d.state === 'written' ? '' : wordsFor(d.state, d.why);
		}
		void load();
	};

	let openFor = ''; // the chat this sheet is open for (its listener lives while it's open)
	$: if (show && chatId && chatId !== openFor) open(chatId);
	$: if (!show && openFor) close();

	const open = (id: string) => {
		if (!openFor) window.addEventListener('petal:title', heard);
		openFor = id;
		state = null;
		err = '';
		said = '';
		asked = false;
		if (waitTimer) clearTimeout(waitTimer);
		void load();
	};
	const close = () => {
		openFor = '';
		asked = false;
		if (waitTimer) clearTimeout(waitTimer);
		if (typeof window !== 'undefined') window.removeEventListener('petal:title', heard);
	};
	onDestroy(close);

	const wordsFor = (st: string | undefined, why: string | undefined) => {
		if (st === 'kept') return $i18n.t('She kept the name it has.');
		if (st === 'silent') return $i18n.t('Your title ask is empty, so she writes no titles.');
		if (st === 'resting') return $i18n.t('Petal is resting (gentle stop): no title this time.');
		if (st === 'empty') return $i18n.t('Her answer held no title.') + (why ? ` (${why})` : '');
		return $i18n.t('No title came') + (why ? ` · ${why}` : '');
	};

	const restore = async (row: TitleRow) => {
		busy = true;
		try {
			state = await restoreChatTitle(petalToken(), chatId, row.index);
			err = '';
		} catch (e) {
			err = String((e as Error)?.message ?? e);
		}
		busy = false;
	};

	const evolve = async (on: boolean) => {
		busy = true;
		try {
			state = await setChatTitleEvolve(petalToken(), chatId, on);
			err = '';
		} catch (e) {
			err = String((e as Error)?.message ?? e);
		}
		busy = false;
	};

	const askNow = async () => {
		said = '';
		busy = true;
		try {
			await askTitleNow(petalToken(), chatId);
			asked = true;
			err = '';
			if (waitTimer) clearTimeout(waitTimer);
			waitTimer = setTimeout(() => {
				// the answer never came by socket (a page asleep, a dropped line): read where it stands
				asked = false;
				void load();
			}, 120_000);
			await tick();
			void load();
		} catch (e) {
			err = String((e as Error)?.message ?? e);
		}
		busy = false;
	};

	const whoOf = (row: TitleRow) => {
		if (row.by === 'petal') {
			const why =
				row.why === 'first'
					? $i18n.t('after her first reply')
					: row.why === 'return'
						? $i18n.t('when you came back')
						: row.why === 'asked'
							? $i18n.t('you asked her')
							: row.turns
								? $i18n.t('after {{n}} replies', { n: row.turns })
								: '';
			return [$i18n.t('Petal'), why].filter(Boolean).join(' · ');
		}
		if (row.by === 'renamed') return $i18n.t('you named it');
		if (row.by === 'restored') return $i18n.t('you wore it again');
		if (row.by === 'changed') return $i18n.t('changed elsewhere');
		return $i18n.t('before her titles');
	};

	$: lockWords = !state?.locked
		? ''
		: state.locked.why === 'restored'
			? $i18n.t('You chose this name again, so Petal leaves it be.')
			: state.locked.why === 'changed'
				? $i18n.t('Its name changed outside her hands, so Petal leaves it be.')
				: $i18n.t('You named it yourself, so Petal leaves it be.');

	$: statusWords = !state
		? ''
		: asked || state.writing
			? $i18n.t('Petal is writing its title…')
			: !state.on
				? $i18n.t('Titles are off (Settings → 🌸 Petal → 📜 Titles).')
				: state.ask.silent
					? $i18n.t('Your title ask is empty, so she writes no titles.')
					: state.grows
						? state.next === 'now'
							? $i18n.t('Petal names it after the next reply.')
							: $i18n.t('Petal names it again in {{next}}, or right after you come back from {{gap}} h away.', {
									next: state.next ?? '',
									gap: state.gap_h
								})
						: state.locked && !state.evolve
							? lockWords
							: state.legacy
								? $i18n.t('From before her titles: it keeps its name unless you let it evolve.')
								: '';

	$: canEvolve = !!state && ((!!state.locked || (state.legacy && !state.older)) || state.evolve);
</script>

<Modal
	{show}
	onRequestClose={hide}
	size="sm"
	containerClassName="p-0 sm:p-3"
	className="petal-titles bg-base-0 dark:bg-base-900 sm:rounded-3xl rounded-t-3xl"
	ariaLabel={$i18n.t('Titles')}
>
	<div class="flex flex-col gap-3 px-5 pt-4 pb-5 max-h-[86dvh] overflow-y-auto" data-petal-titles={chatId}>
		<div class="flex items-start gap-2">
			<div class="flex-1 min-w-0">
				<div class="text-xs text-base-500">📜 {$i18n.t('Titles')}</div>
				<div class="text-base font-medium break-words" data-petal-titles-current>
					{state?.title ?? ''}
				</div>
			</div>
			<button
				type="button"
				class="shrink-0 flex items-center justify-center size-9 rounded-full hover:bg-base-100 dark:hover:bg-base-850"
				aria-label={$i18n.t('Close')}
				on:click={hide}
			>
				<XMark className="size-5" />
			</button>
		</div>

		{#if statusWords}
			<p class="text-sm text-base-600 dark:text-base-400" data-petal-titles-status>{statusWords}</p>
		{/if}
		{#if said}
			<p class="text-sm text-base-600 dark:text-base-400" data-petal-titles-said>{said}</p>
		{/if}
		{#if state?.failed && !asked && !said}
			<p class="text-xs text-base-500" data-petal-titles-failed>
				{$i18n.t('Her last try didn’t land')} · {state.failed.why}
			</p>
		{/if}
		{#if err}
			<p class="text-xs text-red-500" data-petal-titles-err>{err}</p>
		{/if}

		{#if state}
			<button
				type="button"
				class="w-full min-h-11 px-4 py-2.5 rounded-2xl text-sm font-medium bg-base-900 text-base-0 dark:bg-base-100 dark:text-base-900 disabled:opacity-40"
				disabled={busy || asked || state.writing || state.ask.silent}
				data-petal-titles-now
				on:click={askNow}>✨ {$i18n.t('Ask Petal for a title now')}</button
			>

			{#if canEvolve}
				<div class="flex items-center gap-3 rounded-2xl px-4 py-3 bg-base-50 dark:bg-base-850">
					<div class="flex-1 min-w-0">
						<div class="text-sm" id="petal-titles-evolve-label">{$i18n.t('Evolve again')}</div>
						<div class="text-xs text-base-500">
							{$i18n.t('Petal names it as it grows, until you rename it again.')}
						</div>
					</div>
					<Switch
						ariaLabelledbyId="petal-titles-evolve-label"
						ariaLabel={$i18n.t('Evolve again')}
						state={state.evolve}
						disabled={busy}
						on:change={(e) => evolve(!!e.detail)}
					/>
				</div>
			{/if}

			<div class="flex flex-col gap-1.5" data-petal-titles-list>
				{#each state.history as row (row.index)}
					<div
						class="flex items-center gap-3 rounded-2xl px-4 py-3 {row.current
							? 'bg-base-50 dark:bg-base-850'
							: 'border border-base-100 dark:border-base-850'}"
						data-petal-title-row={row.index}
						data-by={row.by}
					>
						<div class="flex-1 min-w-0">
							<div class="text-sm break-words select-text">{row.title}</div>
							<div class="text-xs text-base-500">
								{BY_MARK[row.by] ?? '·'}
								{whoOf(row)} · {formatMessageTimestamp(row.at, $i18n.language)}
							</div>
						</div>
						{#if row.current}
							<span class="shrink-0 text-xs text-base-500">{$i18n.t('now')}</span>
						{:else}
							<button
								type="button"
								class="shrink-0 min-h-10 px-3 rounded-full text-xs border border-base-200 dark:border-base-700 hover:bg-base-100 dark:hover:bg-base-800 disabled:opacity-40"
								disabled={busy}
								data-petal-title-restore={row.index}
								on:click={() => restore(row)}>↺ {$i18n.t('Wear it again')}</button
							>
						{/if}
					</div>
				{:else}
					<p class="text-sm text-base-500">{$i18n.t('No titles kept yet: the first comes after her first reply.')}</p>
				{/each}
			</div>
		{:else if !err}
			<p class="text-sm text-base-500">{$i18n.t('Reading its titles…')}</p>
		{/if}
	</div>
</Modal>
