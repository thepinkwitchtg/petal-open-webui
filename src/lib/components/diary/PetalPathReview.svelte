<script lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	// 🌿 A61c · her review of moved paths (utils/petal_path_review.py). one card per chat whose path looks moved: where
	// it sits now beside its newest branch, and whether the two are regens of the same message of hers. nothing is
	// decided for her: every card starts undecided, and only her tap acts
	//  · put back: the chat's path goes to its newest leaf (no message is touched); undo puts it back
	//  · keep, my pick: the path stays and the card leaves; two regens of one message of hers tell the ledger her pick
	//  · skip: the card folds and stays in the list
	// item 3 (dec 16) · her picks, as the ledger holds them: the server reads the ledger's own record back at every look,
	// so each kept pick shows its real state (a pick once refused and since taken says both)
	// static on purpose: it reads on open and after each tap, nothing moves at rest
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	import {
		getPathReview,
		keepPath,
		restorePaths,
		undoPath,
		type PathCard,
		type PathReview
	} from '$lib/apis/petal-diary';
	import { pickTally, pickWords, wasWords } from '$lib/utils/petal-path-picks';

	let review: PathReview | null = null;
	let error = '';
	let busy: string | null = null; // the chat whose tap is on its way
	let state: Record<string, 'undecided' | 'restored' | 'skipped'> = {};

	const load = async () => {
		try {
			review = await getPathReview(petalToken());
			error = '';
		} catch (e) {
			error = String(e);
		}
	};
	onMount(load);

	const pad = (n: number) => String(n).padStart(2, '0');
	const when = (s: number | null) => {
		if (!s) return '';
		const d = new Date(s * 1000);
		const today = new Date().toDateString() === d.toDateString();
		return `${today ? 'today' : `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
	};
	const who = (role: string | null) => (role === 'user' ? 'your words' : 'her reply');

	const act = async (chatId: string, fn: () => Promise<void>) => {
		if (busy) return;
		busy = chatId;
		try {
			await fn();
		} catch (e) {
			toast.error(`🌿 ${e}`);
		} finally {
			busy = null;
		}
	};

	const putBack = (c: PathCard) =>
		act(c.chat_id, async () => {
			const r = await restorePaths(petalToken(), [c.chat_id], false);
			const got = r.results?.[0];
			if (!got?.ok) throw got?.why ?? 'it could not be put back';
			state = { ...state, [c.chat_id]: 'restored' };
		});

	const undo = (chatId: string) =>
		act(chatId, async () => {
			await undoPath(petalToken(), chatId);
			state = { ...state, [chatId]: 'undecided' };
			await load();
		});

	const keep = (c: PathCard) =>
		act(c.chat_id, async () => {
			const r = await keepPath(petalToken(), c.chat_id);
			const pair = r.pair;
			toast(
				pair
					? pair.state === 'sent'
						? '🌿 kept · the ledger heard your pick'
						: pair.state === 'held'
							? '🌿 kept · the ledger already holds this pick'
							: pair.state === 'refused'
								? `🌿 kept · the ledger didn’t take it (${pair.why ?? 'refused'})`
								: '🌿 kept · your pick waits for the ledger'
					: '🌿 kept as it is'
			);
			if (review) review = { ...review, cards: review.cards.filter((x) => x.chat_id !== c.chat_id) };
			if (pair) await load(); // her new pick joins the list below, as the ledger holds it
		});

	$: cards = review?.cards ?? [];
	$: recent = (review?.recent ?? []).filter((r) => !cards.some((c) => c.chat_id === r.chat_id));
	$: totals = review?.totals ?? {};
	$: picks = review?.picks ?? [];
	$: unread = !review?.ledger?.record && picks.some((p) => p.state === 'sent');
</script>

<section class="pr" aria-label="moved paths" data-path-review>
	<p class="pr-intro">
		chats whose path may have been moved by an old jump. where each sits now, beside its newest branch: <b>put back</b>
		moves its path to the newest leaf (undo any time), <b>keep, my pick</b> leaves it as it is, <b>skip</b> decides nothing.
	</p>
	{#if error}
		<p class="pr-dim" data-path-error>{error}</p>
	{:else if !review}
		<p class="pr-dim">reading your chats…</p>
	{:else}
		<p class="pr-dim pr-small" data-path-totals>
			{cards.length} to review · {totals.kept ?? 0} kept · {totals.held_by_a_mark ?? 0} held by a mark · {totals.at_newest ?? 0}
			already on their newest leaf · {totals.chats_read ?? 0} chats read
		</p>
		{#if !cards.length}
			<p class="pr-dim" data-path-empty>nothing waits for your eyes 🌸</p>
		{/if}
		{#each cards as c (c.chat_id)}
			{@const s = state[c.chat_id] ?? 'undecided'}
			<article class="pr-card" class:pr-folded={s === 'skipped'} data-path-card={c.chat_id} data-path-state={s}>
				<header class="pr-head">
					<a class="pr-title" href={`/c/${c.chat_id}`} title="open the chat">{c.title || 'untitled chat'}</a>
					{#if c.siblings}
						<span class="pr-badge" data-path-siblings>regens of the same message of yours</span>
					{/if}
				</header>
				{#if s !== 'skipped'}
					<div class="pr-sides">
						<div class="pr-side" class:pr-here={s !== 'restored'} data-path-side="now">
							<div class="pr-label">{s === 'restored' ? 'where it sat' : 'where it sits now'} · {who(c.now.role)} · {when(c.now.at)}</div>
							<p class="pr-text">{c.now.preview || '…'}</p>
						</div>
						<div class="pr-side" class:pr-here={s === 'restored'} data-path-side="newest">
							<div class="pr-label">the newest branch · {who(c.newest.role)} · {when(c.newest.at)}</div>
							<p class="pr-text">{c.newest.preview || '…'}</p>
						</div>
					</div>
					<div class="pr-row">
						{#if s === 'restored'}
							<span class="pr-done" data-path-done>put back ✓</span>
							<button class="pr-chip" data-path-act="undo" disabled={busy === c.chat_id} on:click={() => undo(c.chat_id)}
								>undo</button
							>
						{:else}
							<button class="pr-keep" data-path-act="restore" disabled={busy === c.chat_id} on:click={() => putBack(c)}
								>put back</button
							>
							<button class="pr-chip" data-path-act="keep" disabled={busy === c.chat_id} on:click={() => keep(c)}
								>keep, my pick</button
							>
							<button class="pr-chip" data-path-act="skip" on:click={() => (state = { ...state, [c.chat_id]: 'skipped' })}
								>skip</button
							>
						{/if}
					</div>
				{:else}
					<button class="pr-chip pr-small" data-path-act="show" on:click={() => (state = { ...state, [c.chat_id]: 'undecided' })}
						>skipped · show again</button
					>
				{/if}
			</article>
		{/each}
		{#if recent.length}
			<h2 class="pr-sub">put back lately</h2>
			{#each recent as r (r.chat_id)}
				<div class="pr-recent" data-path-recent={r.chat_id}>
					<span class="pr-grow">{r.title || 'untitled chat'} · {when(r.at)}</span>
					<button class="pr-chip" data-path-act="undo" disabled={busy === r.chat_id} on:click={() => undo(r.chat_id)}>undo</button>
				</div>
			{/each}
		{/if}
		{#if picks.length}
			<h2 class="pr-sub">your picks, as the ledger holds them</h2>
			<p class="pr-dim pr-small" data-path-picks-tally>{pickTally(review?.picks_totals)}</p>
			{#if unread}
				<p class="pr-dim pr-small" data-path-picks-unread>the ledger’s own record isn’t readable here, so a pick it heard can’t be checked yet</p>
			{/if}
			{#each picks as k (k.chat_id)}
				<div class="pr-pick" data-path-pick={k.chat_id} data-path-pick-state={k.state}>
					<span class="pr-grow">
						{#if k.title === null}
							<span class="pr-dim">a chat no longer here</span>
						{:else}
							<a class="pr-link" href={`/c/${k.chat_id}`} title="open the chat">{k.title || 'untitled chat'}</a>
						{/if}
						<span class="pr-dim">{` · ${when(k.at)}`}</span>
					</span>
					<span class="pr-word" class:pr-held={k.state === 'held'} data-path-pick-words
						>{pickWords(k)}{#if wasWords(k)}<span class="pr-dim">{` · ${wasWords(k)}`}</span>{/if}</span
					>
				</div>
			{/each}
		{/if}
	{/if}
</section>

<style>
	.pr {
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
	}
	.pr-intro {
		margin: 0;
		line-height: 1.5;
		color: var(--mist, #cfc3cc);
	}
	.pr-dim {
		margin: 0;
		color: var(--whisper, #8a7d92);
	}
	.pr-small {
		font-size: 0.78rem;
	}
	.pr-card {
		display: flex;
		flex-direction: column;
		gap: 0.55rem;
		padding: 0.75rem;
		border-radius: var(--radius, 14px);
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #15111b);
	}
	.pr-card.pr-folded {
		padding: 0.45rem 0.75rem;
		gap: 0.3rem;
		opacity: 0.75;
	}
	.pr-head {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 0.5rem;
	}
	.pr-title {
		color: var(--pearl, #f6eef3);
		font-family: var(--font-display, Georgia, serif);
		font-size: 1rem;
		text-decoration: none;
	}
	.pr-title:hover {
		text-decoration: underline;
	}
	.pr-badge {
		font-size: 0.72rem;
		padding: 0.1rem 0.5rem;
		border-radius: 999px;
		color: var(--pearl, #f6eef3);
		background: rgb(168 115 240 / 0.14);
		border: 1px solid rgb(205 170 255 / 0.3);
	}
	.pr-sides {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 0.5rem;
	}
	@media (max-width: 640px) {
		.pr-sides {
			grid-template-columns: 1fr;
		}
	}
	.pr-side {
		padding: 0.5rem 0.6rem;
		border-radius: var(--radius-sm, 8px);
		background: var(--obsidian-lit, #1d1724);
		border: 1px solid transparent;
	}
	.pr-side.pr-here {
		border-color: rgb(255 91 176 / 0.35);
	}
	.pr-label {
		font-size: 0.72rem;
		color: var(--whisper, #8a7d92);
		margin-bottom: 0.25rem;
	}
	.pr-text {
		margin: 0;
		line-height: 1.45;
		color: var(--mist, #cfc3cc);
		overflow-wrap: anywhere;
	}
	.pr-row,
	.pr-recent {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.4rem;
	}
	.pr-grow {
		flex: 1;
		min-width: 0;
	}
	.pr-chip,
	.pr-keep {
		padding: 0.25rem 0.75rem;
		border-radius: 999px;
		font-size: 0.8rem;
		border: 1px solid var(--edge-soft, #2a2433);
		color: var(--mist, #cfc3cc);
	}
	.pr-keep {
		color: var(--pearl, #f6eef3);
		border-color: rgb(255 91 176 / 0.45);
		background: rgb(255 91 176 / 0.12);
	}
	.pr-chip:hover,
	.pr-keep:hover {
		color: var(--pearl, #f6eef3);
	}
	.pr-chip:disabled,
	.pr-keep:disabled {
		opacity: 0.55;
	}
	.pr-done {
		color: rgb(255 159 214);
		font-size: 0.8rem;
	}
	.pr-sub {
		margin: 0.4rem 0 0;
		font-size: 0.85rem;
		font-weight: 400;
		color: var(--whisper, #8a7d92);
	}
	/* item 3 · her picks: one quiet line each, the state in plain words (wraps under the title on the phone) */
	.pr-pick {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		column-gap: 0.6rem;
		row-gap: 0.1rem;
		font-size: 0.82rem;
		line-height: 1.45;
	}
	.pr-pick > .pr-grow {
		flex: 1 1 14rem; /* the title keeps a line of its own on the phone: the words wrap under it */
	}
	.pr-link {
		color: var(--mist, #cfc3cc);
		text-decoration: none;
	}
	.pr-link:hover {
		text-decoration: underline;
	}
	.pr-word {
		flex: 0 1 auto;
		min-width: 0;
		color: var(--whisper, #8a7d92);
		overflow-wrap: anywhere;
	}
	.pr-word.pr-held {
		color: rgb(255 159 214);
	}
</style>
