<script lang="ts">
	// 🔁 replay a reply (A62) — the reply's exact request sent again on the served names she picks (the model that
	// answered it, the base, the adapters it wears), each alone and one at a time on the rig, the results side by side
	// with what came back the first time. a replay on the same model says whether it matched exactly, or how far it went
	// before parting. nothing here is ever added to the chat or its path: the replays live beside the request, on the rig.
	// still on purpose: no animation; it asks the rig again only while a replay is still on its way.
	import { createEventDispatcher, onDestroy, onMount, tick } from 'svelte';
	import {
		aloneWords,
		getReplay,
		paramsLine,
		pending,
		replayServed,
		runLabel,
		runReplay,
		stateWords,
		stopReplay,
		verdictWords,
		type ReplayStamp,
		type ReplayView,
		type Served
	} from '$lib/utils/petal-replay';

	export let stamp: ReplayStamp;
	export let messageId: string;
	export let saved = ''; // the reply as the chat shows it (when nothing was heard the first time)

	const dispatch = createEventDispatcher();
	const close = () => dispatch('close');

	let view: ReplayView | null = null;
	let served: Served | null = null;
	let picked = new Set<string>();
	let error = '';
	let busy = false;
	let gone = false; // its request is no longer kept (her keep let it go)
	let timer: ReturnType<typeof setTimeout> | null = null;
	let closed = false;
	let before: Element | null = null;
	let closeEl: HTMLButtonElement;

	function portal(node: HTMLElement) {
		document.body.appendChild(node);
		return { destroy: () => node.remove() };
	}

	const token = () => localStorage.token;
	const said = (e: unknown) => String(e instanceof Error ? e.message : e);

	async function load() {
		try {
			view = await getReplay(token(), stamp.request_sha, messageId);
			error = '';
		} catch (e) {
			error = said(e);
			gone = /no longer kept/.test(error);
		}
		schedule();
	}
	function schedule() {
		if (timer) clearTimeout(timer);
		timer = null;
		if (!closed && view && pending(view.runs)) timer = setTimeout(load, 700);
	}

	onMount(async () => {
		before = document.activeElement;
		await tick();
		closeEl?.focus();
		await load();
		if (gone) return;
		try {
			served = await replayServed(token(), stamp.request_sha);
		} catch (e) {
			served = {
				model: stamp.model,
				served: stamp.model ? [{ name: stamp.model, parent: null, adapter: false, here: true }] : [],
				why: said(e)
			};
		}
		picked = new Set((served?.served ?? []).filter((s) => s.here).map((s) => s.name));
	});
	onDestroy(() => {
		closed = true;
		if (timer) clearTimeout(timer);
		(before as HTMLElement | null)?.focus?.();
	});

	const toggle = (name: string) => {
		if (picked.has(name)) picked.delete(name);
		else picked.add(name);
		picked = picked;
	};
	async function go() {
		if (!picked.size || busy) return;
		busy = true;
		try {
			await runReplay(token(), stamp.request_sha, [...picked], messageId);
			await load();
		} catch (e) {
			error = said(e);
		} finally {
			busy = false;
		}
	}
	async function stop() {
		try {
			await stopReplay(token(), stamp.request_sha);
			await load();
		} catch (e) {
			error = said(e);
		}
	}

	const onKey = (e: KeyboardEvent) => {
		if (e.key === 'Escape') {
			e.preventDefault();
			e.stopPropagation();
			close();
		}
	};

	$: here = view?.model ?? stamp.model;
	$: first = view?.original?.content ?? saved;
	$: firstHow = view?.original?.against === 'raw' ? 'as it came back' : 'as the chat saved it';
	$: waiting = !!view && pending(view.runs);
</script>

<svelte:window on:keydown={onKey} />

<div use:portal class="pr-root" role="dialog" aria-modal="true" aria-label="replay this reply" data-petal-replay>
	<header class="pr-head">
		<div class="pr-bar">
			<div class="pr-title">
				<span class="pr-emoji" aria-hidden="true">🔁</span> <span class="pr-word">replay this reply</span>
			</div>
			<button bind:this={closeEl} class="pr-x" aria-label="close" on:click={close}>✕</button>
		</div>
		<div class="pr-line" data-replay-params>{paramsLine(view ?? stamp)}</div>
		{#if !gone}
			<div class="pr-pick" role="group" aria-label="replay on">
				<span class="pr-on">replay on</span>
				{#each served?.served ?? [] as s (s.name)}
					<button
						class="pr-chip"
						class:on={picked.has(s.name)}
						aria-pressed={picked.has(s.name)}
						data-replay-served={s.name}
						on:click={() => toggle(s.name)}
						>{s.name}{#if s.here}<span class="pr-tag">answered it</span>{/if}{#if s.adapter}<span class="pr-tag"
								>adapter{s.parent ? ` · on ${s.parent}` : ''}</span
							>{/if}</button
					>
				{/each}
				<button class="pr-go" data-replay-go disabled={!picked.size || busy} on:click={go}>replay</button>
				{#if waiting}<button class="pr-stop" data-replay-stop on:click={stop}>stop</button>{/if}
			</div>
		{/if}
		{#if served?.why}<div class="pr-note">{served.why}</div>{/if}
		{#if error}<div class="pr-note pr-err" data-replay-error>{error}</div>{/if}
	</header>

	<div class="pr-cols">
		<section class="pr-col pr-first" data-replay-col="original">
			<div class="pr-label">the reply · {here ?? ''} · {firstHow}</div>
			{#if view?.original?.cut}<div class="pr-state">it was cut short the first time</div>{/if}
			<div class="pr-text">{first}</div>
		</section>
		{#each view?.runs ?? [] as run (run.id)}
			<section
				class="pr-col"
				data-replay-col={run.served}
				data-replay-state={run.state}
				data-replay-same={run.verdict ? String(run.verdict.same) : ''}
			>
				<div class="pr-label">{runLabel(run, here)}</div>
				{#if stateWords(run)}<div class="pr-state">{stateWords(run)}</div>{/if}
				{#if verdictWords(run)}<div class="pr-verdict" class:same={run.verdict?.same} data-replay-verdict>
						{verdictWords(run)}
					</div>{/if}
				{#if run.state === 'done' && aloneWords(run.alone)}<div class="pr-state">{aloneWords(run.alone)}</div>{/if}
				<div class="pr-text">{run.content}</div>
			</section>
		{/each}
	</div>
</div>

<style>
	/* the Abyssal Pink tokens, opaque on purpose (no blur behind a full-screen view), no transitions, no keyframes:
	   nothing redraws while it sits open */
	.pr-root,
	.pr-root * {
		box-sizing: border-box;
	}
	.pr-root {
		position: fixed;
		inset: 0;
		z-index: 10000;
		display: flex;
		flex-direction: column;
		background: var(--abyss, #0b0910);
		color: var(--mist, #cfc3cc);
		font-size: 0.85rem;
		line-height: 1.55;
	}
	.pr-head {
		flex: none;
		padding: 0.7rem 1rem 0.6rem;
		border-bottom: 1px solid var(--edge-soft, #2a2433);
	}
	.pr-bar {
		display: flex;
		align-items: center;
		gap: 0.6rem;
	}
	.pr-title {
		flex: 1;
		min-width: 0;
		font-family: var(--font-display, 'Fraunces', Georgia, serif);
		font-size: 1.15rem;
	}
	.pr-word {
		white-space: nowrap;
		font-variation-settings: 'SOFT' 60;
		background: var(--grad-text, linear-gradient(100deg, #ffe1f2 0%, #ff90cf 46%, #c07de0 100%));
		-webkit-background-clip: text;
		background-clip: text;
		-webkit-text-fill-color: transparent;
	}
	.pr-emoji {
		font-family: var(--font-emoji, 'SamsungColorEmoji'), sans-serif;
	}
	.pr-x {
		width: 2.25rem;
		height: 2.25rem;
		border-radius: 999px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: transparent;
		color: inherit;
		cursor: pointer;
	}
	.pr-line,
	.pr-note {
		margin-top: 0.3rem;
		font-size: 0.75rem;
		opacity: 0.75;
		overflow-wrap: anywhere;
	}
	.pr-err {
		color: var(--candy, #ff90cf);
		opacity: 1;
	}
	.pr-pick {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.4rem;
		margin-top: 0.55rem;
	}
	.pr-on {
		font-size: 0.75rem;
		opacity: 0.7;
	}
	.pr-chip,
	.pr-go,
	.pr-stop {
		border-radius: 999px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: transparent;
		color: inherit;
		padding: 0.25rem 0.7rem;
		font-size: 0.8rem;
		cursor: pointer;
	}
	.pr-chip.on {
		border-color: var(--candy, #ff90cf);
		background: color-mix(in srgb, var(--candy, #ff90cf) 14%, transparent);
	}
	.pr-tag {
		margin-left: 0.4rem;
		font-size: 0.68rem;
		opacity: 0.7;
	}
	.pr-go {
		border-color: var(--candy, #ff90cf);
		background: var(--candy, #ff90cf);
		color: var(--abyss, #0b0910);
		font-weight: 600;
	}
	.pr-go:disabled {
		opacity: 0.4;
		cursor: default;
	}
	.pr-cols {
		flex: 1;
		min-height: 0;
		display: flex;
		gap: 0.8rem;
		padding: 0.9rem 1rem 1rem;
		overflow-x: auto;
		overscroll-behavior: contain;
		scroll-snap-type: x proximity;
		scroll-padding-inline: 1rem; /* a snapped column keeps its margin from the edge */
	}
	.pr-col {
		/* side by side: they share the width down to a floor, then the row scrolls (a phone swipes one at a time) */
		flex: 1 1 0;
		min-width: min(22rem, 86vw);
		max-width: 40rem;
		min-height: 0;
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		padding: 0.7rem 0.8rem;
		border: 1px solid var(--edge-soft, #2a2433);
		border-radius: 0.9rem;
		scroll-snap-align: start;
		overflow-y: auto;
		overscroll-behavior: contain;
	}
	.pr-first {
		border-color: color-mix(in srgb, var(--iris, #c07de0) 45%, var(--edge-soft, #2a2433));
	}
	.pr-label {
		font-size: 0.75rem;
		opacity: 0.8;
		overflow-wrap: anywhere;
	}
	.pr-state {
		font-size: 0.72rem;
		opacity: 0.65;
	}
	.pr-verdict {
		font-size: 0.78rem;
		color: var(--iris, #c07de0);
	}
	.pr-verdict.same {
		color: var(--candy, #ff90cf);
	}
	.pr-text {
		white-space: pre-wrap;
		overflow-wrap: anywhere;
		font-size: 0.9rem;
		color: var(--snow, #f3ecf1);
	}
</style>
