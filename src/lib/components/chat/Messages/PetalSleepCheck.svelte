<script lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	// 😴 A61b · the sleep check under a reply (utils/petal-sleep.ts): the sleep watcher thought she was asleep. its
	// guess and how sure, in plain words, and two taps: right · wrong. once something stands (her tap, or the rig's
	// measured "wrong" because she wrote inside the guess's window) it folds into one small line; a tap on it opens
	// the two again, and her tap always outranks what was measured. the rig tells the watcher, never this page.
	// it appears once with a short fade; at rest nothing moves
	import { getContext } from 'svelte';
	import { fade, scale } from 'svelte/transition';

	import {
		guessWords,
		labelSleep,
		sleepFace,
		standing,
		standingWords,
		sureWords,
		type SleepStamp,
		type SleepVerdict
	} from '$lib/utils/petal-sleep';

	const i18n: any = getContext('i18n');

	export let chatId: string;
	export let message: { id: string; petal_sleep?: SleepStamp | null };

	let stamp: SleepStamp | null = message?.petal_sleep ?? null;
	const face = sleepFace(message.id); // 🎀 A-KEEP · 😴, rarely 😪 (never twice in a row), kept per card
	let open = false; // the two taps shown again, to change what stands
	let busy = false;
	let failed = false; // the rig couldn't be reached: a tap tries again
	let waits = false; // the rig has it; the watcher is away (sent at the next sign of her)

	$: if (message?.petal_sleep && message.petal_sleep !== stamp) stamp = message.petal_sleep;
	$: now = standing(stamp);
	$: folded = !!now && !open && !failed;
	$: waits = !!stamp?.hers && stamp.hers.sent === false && !stamp.hers.refused;

	const choose = async (verdict: SleepVerdict) => {
		if (busy) return;
		if (open && now?.by === 'her' && now.verdict === verdict) return void (open = false); // hers already: kept
		busy = true;
		failed = false;
		const was = stamp;
		const t = Math.floor(Date.now() / 1000);
		stamp = { ...(stamp as SleepStamp), hers: { verdict, at: t } };
		const got = await labelSleep(petalToken(), chatId, message.id, verdict);
		busy = false;
		if (!got?.stamp) {
			stamp = { ...(was as SleepStamp), hers: { verdict, at: t, sent: false } };
			failed = true;
			return;
		}
		stamp = got.stamp;
		message.petal_sleep = got.stamp; // the page's copy of the chat keeps it too (the rig's copy wins anyway)
		open = false;
	};

	const onKey = (e: KeyboardEvent) => {
		if (open && now && e.key === 'Escape') open = false;
	};
</script>

<svelte:window on:keydown={onKey} />

{#if stamp}
	<div
		class="petal-sleep pl-1 @lg:pl-10"
		data-petal-sleep={folded ? 'folded' : 'asking'}
		data-sleep-verdict={now?.verdict ?? ''}
		data-sleep-by={now?.by ?? ''}
		data-sleep-sent={stamp?.hers ? String(stamp.hers.sent !== false) : ''}
		in:fade={{ duration: 220 }}
	>
		{#if folded}
			<button
				type="button"
				class="ps-line"
				class:ps-waits={waits}
				aria-label={`${guessWords(stamp)} · ${standingWords(stamp)} · ${$i18n.t('tap to change')}`}
				title={waits ? $i18n.t('kept · it goes to the watcher at the next sign of you') : $i18n.t('tap to change')}
				on:click={() => (open = true)}
				in:scale={{ duration: 200, start: 0.8 }}
			>
				<span class="ps-ico" aria-hidden="true" data-sleep-face={face}>{face}</span>
				<span class="ps-q">{guessWords(stamp)}</span>
				<span class="ps-said" data-sleep-said>{standingWords(stamp)}</span>
			</button>
		{:else}
			<div class="ps-card" role="group" aria-label={guessWords(stamp)}>
				<span class="ps-ico" aria-hidden="true" data-sleep-face={face}>{face}</span>
				<span class="ps-words">
					<span class="ps-q">{guessWords(stamp)}</span>
					<span class="ps-sure">{sureWords(stamp)}{now?.by === 'measured' ? ` · ${standingWords(stamp)}` : ''}</span>
				</span>
				<span class="ps-taps">
					{#each ['right', 'wrong'] as v (v)}
						<button
							type="button"
							class="ps-tap"
							class:ps-chosen={now?.verdict === v}
							data-sleep-tap={v}
							aria-pressed={now?.verdict === v}
							disabled={busy}
							on:click={() => choose(v === 'right' ? 'right' : 'wrong')}>{$i18n.t(v)}</button
						>
					{/each}
				</span>
				{#if failed}
					<span class="ps-note" data-sleep-failed>{$i18n.t('not sent · tap again')}</span>
				{/if}
			</div>
		{/if}
	</div>
{/if}

<style>
	/* 😴 A61b · its own small card, Abyssal Pink: obsidian, an iris → candy hairline, still at rest */
	.petal-sleep {
		display: flex;
		margin: 0.05rem 0 0.4rem;
	}
	.ps-card {
		display: inline-flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.3rem 0.65rem;
		max-width: 100%;
		padding: 0.36rem 0.45rem 0.36rem 0.65rem;
		border-radius: var(--radius, 14px);
		border: 1px solid transparent;
		background:
			linear-gradient(var(--obsidian, #141018), var(--obsidian, #141018)) padding-box,
			linear-gradient(135deg, rgb(168 115 240 / 0.5), rgb(255 91 176 / 0.38) 60%, rgb(255 204 233 / 0.4))
				border-box;
		box-shadow:
			0 12px 30px -22px #000,
			0 0 20px -12px rgb(168 115 240 / 0.4);
	}
	.ps-ico {
		font-family: var(--font-emoji, 'Noto Color Emoji', 'Segoe UI Emoji', sans-serif);
		font-size: 0.95rem;
		line-height: 1;
	}
	.ps-words {
		display: inline-flex;
		flex-direction: column;
		line-height: 1.2;
	}
	.ps-q {
		font-family: var(--font-display, ui-serif, Georgia, serif);
		font-style: italic;
		font-size: 0.86rem;
		color: var(--mist, #cdbfd2);
	}
	.ps-sure {
		font-size: 0.7rem;
		color: var(--whisper, #a397a7);
	}
	.ps-taps {
		display: inline-flex;
		gap: 0.2rem;
	}
	.ps-tap {
		padding: 0.18rem 0.6rem;
		border-radius: 999px;
		border: 1px solid transparent;
		font-size: 0.74rem;
		line-height: 1.2;
		color: var(--whisper, #a397a7);
		transition:
			color 160ms,
			background-color 160ms,
			box-shadow 160ms;
	}
	.ps-tap:hover,
	.ps-tap:focus-visible {
		outline: none;
		color: var(--pearl, #f6eef4);
		background-color: rgb(168 115 240 / 0.1);
		box-shadow: 0 0 14px -7px rgb(190 140 255 / 0.75);
	}
	.ps-tap.ps-chosen {
		color: var(--pearl, #f6eef4);
		border-color: rgb(205 170 255 / 0.35);
		background-color: rgb(168 115 240 / 0.12);
	}
	.ps-tap:disabled {
		opacity: 0.6;
	}
	.ps-note {
		font-size: 0.7rem;
		color: rgb(255 140 200 / 0.9);
	}
	.ps-line {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		padding: 0.12rem 0.55rem 0.12rem 0.35rem;
		border-radius: 999px;
		font-size: 0.72rem;
		color: var(--whisper, #a397a7);
		transition:
			color 160ms,
			box-shadow 160ms;
	}
	.ps-line .ps-q {
		font-size: 0.74rem;
	}
	.ps-line:hover,
	.ps-line:focus-visible {
		outline: none;
		color: var(--pearl, #f6eef4);
		box-shadow: 0 0 14px -8px rgb(190 140 255 / 0.7);
	}
	.ps-line.ps-waits {
		box-shadow: 0 0 0 1px rgb(168 115 240 / 0.45);
	}
	@media (prefers-reduced-motion: reduce) {
		.ps-tap,
		.ps-line {
			transition: none;
		}
	}
</style>
