<script lang="ts">
	// 🌙 A50 · preparing the veil: a small ritual before the floor opens from here. she chooses how long (15 min ·
	// 1 h · 2 h, nothing chosen for her), writes her intent (required), then holds the button for 3 s: no tap, click
	// or quick key ever opens it. a refusal is said in plain words and the sheet keeps what she wrote. still at rest:
	// only the button's fill moves, and only while she holds it.
	import { createEventDispatcher, onMount, tick } from 'svelte';
	import { hold, openTheVeil, VeilRefused, VEIL_HOLD_MS, type Veil } from '$lib/utils/petal-veil';

	export let info: Veil;

	const dispatch = createEventDispatcher<{ close: void; opened: Veil }>();
	const LABEL: Record<number, string> = { 900: '15 min', 3600: '1 h', 7200: '2 h' };

	let forS: number | null = null;
	let note = '';
	let busy = false;
	let refused = '';
	let area: HTMLTextAreaElement;

	$: length = [...note.trim()].length; // characters as her voice counts them (an emoji is one)
	$: short = length < info.note.min;
	$: long = length > info.note.max;
	$: ready = forS !== null && !short && !long && !busy;

	async function open() {
		if (!ready || forS === null) return;
		busy = true;
		refused = '';
		try {
			const v = await openTheVeil(forS, note.trim());
			dispatch('opened', v);
		} catch (e) {
			refused = e instanceof VeilRefused ? e.message : ((e as Error)?.message ?? String(e));
		}
		busy = false;
	}

	const keys = (e: KeyboardEvent) => {
		if (e.key === 'Escape' && !busy) dispatch('close');
	};
	onMount(async () => {
		await tick();
		area?.focus({ preventScroll: true });
	});
</script>

<svelte:window on:keydown={keys} />

<div class="pvs-back" data-petal-veil-sheet role="presentation" on:click|self={() => !busy && dispatch('close')}>
	<div class="pvs" role="dialog" aria-modal="true" aria-labelledby="pvs-title">
		<header class="pvs-head">
			<h2 id="pvs-title"><span class="pvs-emoji">🌙</span> prepare the veil</h2>
			<button class="pvs-x" aria-label="not now" disabled={busy} on:click={() => dispatch('close')}>✕</button>
		</header>
		<p class="pvs-words">
			the floor opens: her voice speaks without its sieve, and every line is kept in the black box. it closes on
			its own.
		</p>

		<div class="pvs-label" id="pvs-for">how long</div>
		<div class="pvs-durations" role="radiogroup" aria-labelledby="pvs-for">
			{#each info.durations as d}
				<button
					class="pvs-chip"
					role="radio"
					aria-checked={forS === d}
					class:on={forS === d}
					data-veil-for={d}
					disabled={busy}
					on:click={() => (forS = d)}>{LABEL[d] ?? `${Math.round(d / 60)} min`}</button
				>
			{/each}
		</div>

		<label class="pvs-label" for="pvs-note">your intent</label>
		<textarea
			id="pvs-note"
			class="pvs-note"
			data-veil-note
			bind:this={area}
			bind:value={note}
			rows="4"
			maxlength={info.note.max * 2 + 200}
			placeholder="what this session is for"
			disabled={busy}
		></textarea>
		<div class="pvs-small" data-veil-note-count>
			{#if short}at least {info.note.min} characters{:else if long}{length} of {info.note.max} · shorter, please{:else}{length} characters{/if}
		</div>

		{#if refused}<div class="pvs-refused" role="alert" data-veil-refused>{refused}</div>{/if}

		<button
			class="pvs-hold"
			data-veil-hold
			disabled={!ready}
			aria-disabled={!ready}
			aria-describedby="pvs-hold-how"
			use:hold={{ ms: VEIL_HOLD_MS, disabled: !ready, done: open }}
		>
			<span class="pvs-fill" aria-hidden="true"></span>
			<span class="pvs-hold-words">{busy ? 'opening…' : 'hold to open the veil'}</span>
		</button>
		<div class="pvs-small" id="pvs-hold-how">
			hold for 3 s{#if info.fingerprint} · key {info.fingerprint}{/if} · at most {info.opensPerDay} opens a day from here{#if info.opensLeft !== null}
				· {info.opensLeft} left today{/if}
		</div>
	</div>
</div>

<style>
	.pvs-back {
		position: fixed;
		inset: 0;
		z-index: 70;
		display: flex;
		align-items: flex-end;
		justify-content: center;
		background: color-mix(in oklab, #08060c 62%, transparent);
	}
	@media (min-width: 640px) {
		.pvs-back {
			align-items: center;
		}
	}
	.pvs {
		width: min(28rem, 100%);
		max-height: 92dvh;
		overflow-y: auto;
		padding: 1rem 1rem calc(1rem + env(safe-area-inset-bottom, 0px));
		border-radius: var(--radius, 14px) var(--radius, 14px) 0 0;
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #15111b);
		color: var(--pearl, #f3e9f1);
		display: flex;
		flex-direction: column;
		gap: 0.6rem;
	}
	@media (min-width: 640px) {
		.pvs {
			border-radius: var(--radius, 14px);
		}
	}
	.pvs-head {
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}
	.pvs-head h2 {
		flex: 1;
		font-size: 1rem;
		font-weight: 600;
	}
	.pvs-emoji {
		font-family: var(--emoji-font, inherit);
	}
	.pvs-x {
		width: 2rem;
		height: 2rem;
		border-radius: 999px;
		color: var(--mist, #cfc3cc);
	}
	.pvs-words {
		font-size: 0.82rem;
		color: var(--mist, #cfc3cc);
		line-height: 1.45;
	}
	.pvs-label {
		font-size: 0.78rem;
		color: var(--mist, #cfc3cc);
		margin-top: 0.2rem;
	}
	.pvs-durations {
		display: flex;
		gap: 0.45rem;
	}
	.pvs-chip {
		flex: 1;
		min-height: 2.4rem;
		border-radius: 999px;
		border: 1px solid var(--edge, #3a3045);
		color: var(--mist, #cfc3cc);
		font-size: 0.85rem;
	}
	.pvs-chip.on {
		border-color: color-mix(in oklab, var(--candy, #f472b6) 70%, transparent);
		color: var(--pearl, #f3e9f1);
		background: color-mix(in oklab, var(--candy, #f472b6) 14%, transparent);
	}
	.pvs-note {
		width: 100%;
		resize: vertical;
		min-height: 5.5rem;
		padding: 0.6rem 0.7rem;
		border-radius: 12px;
		border: 1px solid var(--edge, #3a3045);
		background: color-mix(in oklab, var(--obsidian, #15111b) 70%, black);
		color: var(--pearl, #f3e9f1);
		font-size: 0.9rem;
		line-height: 1.45;
	}
	.pvs-small {
		font-size: 0.72rem;
		color: var(--mist, #cfc3cc);
		opacity: 0.8;
	}
	.pvs-refused {
		font-size: 0.82rem;
		padding: 0.5rem 0.7rem;
		border-radius: 10px;
		border: 1px solid color-mix(in oklab, var(--candy, #f472b6) 45%, transparent);
		color: var(--pearl, #f3e9f1);
	}
	.pvs-hold {
		position: relative;
		overflow: hidden;
		min-height: 3rem;
		margin-top: 0.3rem;
		border-radius: 999px;
		border: 1px solid color-mix(in oklab, var(--candy, #f472b6) 55%, transparent);
		color: var(--pearl, #f3e9f1);
		font-size: 0.92rem;
		touch-action: none;
		user-select: none;
		-webkit-user-select: none;
		-webkit-touch-callout: none;
	}
	.pvs-hold:disabled {
		opacity: 0.45;
		border-color: var(--edge, #3a3045);
	}
	.pvs-fill {
		position: absolute;
		inset: 0;
		transform-origin: left center;
		transform: scaleX(0);
		background: var(--grad-fill, linear-gradient(135deg, #f9c6dc, #f472b6 48%, #a873f0));
		opacity: 0.55;
		transition: none;
	}
	:global(.pvs-hold[data-holding]) .pvs-fill {
		transform: scaleX(1);
		transition: transform 3s linear;
	}
	.pvs-hold-words {
		position: relative;
	}
</style>
