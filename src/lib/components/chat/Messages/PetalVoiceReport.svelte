<script lang="ts">
	// 🚩 A-VOICE-REPORT (dec 22) · her 🚩 says what went wrong with her voice on this reply: 😈 an intrusion (a sound that
	// isn't her line), ✂️ cut short (her line ended before its words did), both, or something else · one tap on a
	// choice files it (the incident carries `kinds`, and the take when it's known) · opens beside the 🚩 (or its ⋯),
	// closes on a tap outside, Escape, a scroll · static: nothing moves
	import { createEventDispatcher, onDestroy, onMount, tick } from 'svelte';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	export let anchor: HTMLElement;
	export let busy = false;

	type ReportKind = 'intrusion' | 'cut_short' | 'other';
	// 🧹 A-NOEMOJI · each choice in its words alone
	const CHOICES: { kinds: ReportKind[]; label: string; hint: string }[] = [
		{ kinds: ['intrusion'], label: 'intrusion', hint: 'a sound that isn’t her line' },
		{ kinds: ['cut_short'], label: 'cut short', hint: 'her line ended before its words did' },
		{ kinds: ['intrusion', 'cut_short'], label: 'both', hint: 'an intrusion, and cut short' },
		{ kinds: ['other'], label: 'other', hint: 'something else' }
	];

	const dispatch = createEventDispatcher<{ close: void; pick: { kinds: ReportKind[] } }>();
	const close = () => dispatch('close');

	function portal(node: HTMLElement) {
		document.body.appendChild(node);
		return { destroy: () => node.remove() };
	}

	let el: HTMLDivElement;
	let pos = { left: 8, top: 8 };

	const place = () => {
		if (!anchor || !el) return;
		const r = anchor.getBoundingClientRect();
		const vw = window.innerWidth;
		const vh = window.visualViewport?.height ?? window.innerHeight;
		const w = el.offsetWidth;
		const h = el.offsetHeight;
		const left = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), vw - w - 8);
		const below = r.bottom + 6;
		pos = { left, top: below + h <= vh - 8 ? below : Math.max(8, r.top - h - 6) };
	};

	const outside = (e: PointerEvent) => {
		const t = e.target as Node;
		if (el?.contains(t) || anchor?.contains(t)) return; // the 🚩 itself toggles
		close();
	};
	const onKey = (e: KeyboardEvent) => {
		if (e.key === 'Escape') {
			e.stopPropagation();
			close();
		}
	};

	onMount(async () => {
		await tick();
		place();
		el?.querySelector('button')?.focus({ preventScroll: true });
		document.addEventListener('pointerdown', outside, true);
		window.addEventListener('resize', close);
		window.addEventListener('scroll', close, true);
	});
	onDestroy(() => {
		document.removeEventListener('pointerdown', outside, true);
		window.removeEventListener('resize', close);
		window.removeEventListener('scroll', close, true);
	});
</script>

<svelte:window on:keydown={onKey} />

<div
	use:portal
	bind:this={el}
	class="pvr"
	role="dialog"
	aria-label="what went wrong with her voice"
	data-petal-voice-report
	style="left:{pos.left}px; top:{pos.top}px"
>
	<div class="pvr-head"><span class="pvr-emoji" aria-hidden="true"><PetalIcon name="flag" className="size-3.5" /></span> her voice · what went wrong?</div>
	<div class="pvr-choices" role="group" aria-label="what went wrong">
		{#each CHOICES as c (c.label)}
			<button
				class="pvr-choice"
				data-kinds={c.kinds.join(' ')}
				disabled={busy}
				title={c.hint}
				on:click={() => dispatch('pick', { kinds: c.kinds })}
				>{c.label}<span class="pvr-dim">· {c.hint}</span></button
			>
		{/each}
	</div>
</div>

<style>
	/* the Abyssal Pink tokens, as the ✧ menu wears them. no keyframes, nothing moves. */
	.pvr,
	.pvr * {
		box-sizing: border-box;
	}
	.pvr {
		position: fixed;
		z-index: 9999;
		width: 17rem;
		max-width: calc(100vw - 16px);
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
		padding: 0.6rem;
		border-radius: var(--radius, 14px);
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #15111b);
		box-shadow:
			inset 0 1px 0 var(--glass-sheen, rgba(255, 255, 255, 0.03)),
			0 18px 40px -18px oklch(0 0 0 / 0.7);
		color: var(--mist, #cfc3cc);
		font-size: 0.8rem;
	}
	.pvr-head {
		display: flex;
		align-items: baseline;
		gap: 0.3rem;
		color: var(--pearl, #f6eef3);
		font-family: var(--font-display, Georgia, serif);
		font-size: 0.95rem;
	}
	.pvr-emoji {
		display: inline-flex;
		vertical-align: middle;
	}
	.pvr-dim {
		margin-left: auto;
		padding-left: 0.4rem;
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
		color: var(--whisper, #8a7d92);
		font-family: var(--font-ui, system-ui), sans-serif;
		font-size: 0.7rem;
	}
	.pvr-choices {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		margin-top: 0.1rem;
	}
	.pvr-choice {
		display: flex;
		align-items: center;
		gap: 0.45rem;
		width: 100%;
		min-height: 2.35rem;
		padding: 0 0.85rem;
		border-radius: 999px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian-lit, #1d1724);
		color: var(--mist, #cfc3cc);
		text-align: left;
		font-size: 0.82rem;
	}
	.pvr-choice:hover:not(:disabled),
	.pvr-choice:focus-visible {
		border-color: transparent;
		background:
			linear-gradient(var(--obsidian-lit, #1d1724), var(--obsidian-lit, #1d1724)) padding-box,
			var(--grad-hairline, linear-gradient(135deg, #f9c6dc, #f472b6 45%, #a873f0)) border-box;
		color: var(--pearl, #f6eef3);
		outline: none;
	}
	.pvr-choice:disabled {
		opacity: 0.45;
		cursor: default;
	}
	@media (pointer: fine) and (min-width: 641px) {
		.pvr-choice {
			min-height: 1.95rem;
			font-size: 0.78rem;
		}
	}
</style>
