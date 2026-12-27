<script lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	// 🔁 replay a reply (A62) — the reply's exact request sent again on the served names she picks (the model that
	// answered it, the base, the adapters it wears), each alone and one at a time on the rig, the results side by side
	// with what came back the first time. a replay on the same model says whether it matched exactly, or how far it went
	// before parting. nothing here moves her path.
	// A62c · a run is her bodies × 1–5 seeds (the same seeds for each) at her temperature or 0, the wellspring's quiet
	// gate closed around it (said plainly when it opened on its own). the compare stacks the texts: the opening they
	// share shown once, the word where each parts lit, each with its length, how much of the reply before it repeats
	// and how templated it reads. a finished replay can be brought into the chat as a sibling of the reply; only her
	// tap on "go to it" moves the path.
	// still on purpose: no animation; it asks the rig again only while a replay is still on its way.
	import { createEventDispatcher, onDestroy, onMount, tick } from 'svelte';
	import {
		aloneWords,
		bringReplay,
		gateWords,
		getReplay,
		jobGateWords,
		MAX_SEEDS,
		meanOf,
		metricsWords,
		paramsLine,
		partAt,
		pending,
		replayServed,
		replayStatus,
		runLabel,
		runReplay,
		sharedCount,
		stateWords,
		stopReplay,
		tallyWords,
		verdictWords,
		type GateWanted,
		type ReplayRun,
		type ReplayStamp,
		type ReplayView,
		type Served,
		type Tally,
		type Temperature
	} from '$lib/utils/petal-replay';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	export let stamp: ReplayStamp;
	export let messageId: string;
	export let saved = ''; // the reply as the chat shows it (when nothing was heard the first time)
	export let siblings: string[] = []; // the reply's siblings as the page draws them (a brought reply shows up here)

	const dispatch = createEventDispatcher();
	const close = () => dispatch('close');

	let view: ReplayView | null = null;
	let served: Served | null = null;
	let picked = new Set<string>();
	let temperature: Temperature = 'hers';
	let seeds = 1;
	let gate: GateWanted = 'closed';
	const LAYOUT = 'petal-replay-layout'; // her last choice of view, this browser only
	let layout: 'stacked' | 'side' = (() => {
		try {
			return localStorage.getItem(LAYOUT) === 'side' ? 'side' : 'stacked';
		} catch {
			return 'stacked';
		}
	})();
	const flip = () => {
		layout = layout === 'stacked' ? 'side' : 'stacked';
		try {
			localStorage.setItem(LAYOUT, layout);
		} catch {
			// a browser that keeps nothing: the view still flips
		}
	};
	let overall: Tally | null = null;
	let error = '';
	let busy = false;
	let bringing: Record<string, boolean> = {};
	let gone = false; // its request is no longer kept (her keep let it go)
	let timer: ReturnType<typeof setTimeout> | null = null;
	let closed = false;
	let before: Element | null = null;
	let closeEl: HTMLButtonElement;

	function portal(node: HTMLElement) {
		document.body.appendChild(node);
		return { destroy: () => node.remove() };
	}

	const token = () => petalToken();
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
		else if (!closed && view && !pending(view.runs) && overall === null) void tally();
	}
	async function tally() {
		try {
			overall = (await replayStatus(token())).match ?? null;
		} catch {
			overall = null;
		}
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
			await runReplay(token(), stamp.request_sha, [...picked], messageId, { seeds, temperature, gate });
			overall = null;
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
	async function bring(run: ReplayRun) {
		if (bringing[run.id]) return;
		bringing = { ...bringing, [run.id]: true };
		try {
			await bringReplay(token(), stamp.request_sha, run.id, messageId);
			await load();
		} catch (e) {
			error = said(e);
		} finally {
			bringing = { ...bringing, [run.id]: false };
		}
	}
	const goTo = (id: string) => dispatch('go', { id }); // her tap: the only thing that moves the path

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
	$: sets = [...(view?.sets ?? [])].reverse(); // the newest run first
	$: latest = sets[0] ?? null;
	$: byId = new Map((view?.runs ?? []).map((r) => [r.id, r]));
	// A62's replays (before runs) sit together as one earlier group
	$: loose = (view?.runs ?? []).filter((r) => !r.run || !(view?.sets ?? []).some((s) => s.id === r.run));
	$: shown = latest ? latest.jobs.map((id) => byId.get(id)).filter((r): r is ReplayRun => !!r) : loose;
	$: finished = shown.filter((r) => r.state === 'done' && r.content);
	$: opening = sharedCount([first ?? '', ...finished.map((r) => r.content)]);
	$: bodies = latest
		? latest.served.map((name) => {
				const mine = shown.filter((r) => r.served === name && r.state === 'done');
				const distinct = new Set(mine.map((r) => r.content)).size;
				return { name, n: mine.length, mean: meanOf(mine.map((r) => r.metrics)), distinct };
			})
		: [];
	$: earlier = sets.slice(1);
	$: thisTally = tallyWords(view?.match ?? null);
	$: allTally = tallyWords(overall);
	$: drawn = (id: string | undefined) => !!id && siblings.includes(id);
</script>

<svelte:window on:keydown={onKey} />

<div use:portal class="pr-root" role="dialog" aria-modal="true" aria-label="replay this reply" data-petal-replay>
	<header class="pr-head">
		<div class="pr-bar">
			<div class="pr-title">
				<span class="pr-emoji" aria-hidden="true"><PetalIcon name="replay" className="size-4" /></span> <span class="pr-word">replay this reply</span>
			</div>
			<button
				class="pr-view"
				data-replay-layout={layout}
				aria-label={layout === 'stacked' ? 'side by side' : 'stacked'}
				on:click={flip}
				>{layout === 'stacked' ? 'side by side' : 'stacked'}</button
			>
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
			</div>
			<div class="pr-pick" role="group" aria-label="how">
				<span class="pr-seg" role="radiogroup" aria-label="temperature">
					<span class="pr-on">temperature</span>
					<button class="pr-chip" class:on={temperature === 'hers'} aria-pressed={temperature === 'hers'}
						data-replay-temp="hers" on:click={() => (temperature = 'hers')}>hers</button
					>
					<button class="pr-chip" class:on={temperature === 0} aria-pressed={temperature === 0}
						data-replay-temp="0" on:click={() => (temperature = 0)}>0</button
					>
				</span>
				<span class="pr-seg" aria-label="seeds">
					<span class="pr-on">seeds</span>
					<button class="pr-chip pr-step" aria-label="fewer seeds" data-replay-seeds-less disabled={seeds <= 1}
						on:click={() => (seeds = Math.max(1, seeds - 1))}>−</button
					>
					<span class="pr-n" data-replay-seeds>{seeds}</span>
					<button class="pr-chip pr-step" aria-label="more seeds" data-replay-seeds-more disabled={seeds >= MAX_SEEDS}
						on:click={() => (seeds = Math.min(MAX_SEEDS, seeds + 1))}>+</button
					>
				</span>
				<span class="pr-seg" role="radiogroup" aria-label="the quiet gate">
					<span class="pr-on">gate</span>
					<button class="pr-chip" class:on={gate === 'closed'} aria-pressed={gate === 'closed'}
						data-replay-gate="closed" on:click={() => (gate = 'closed')}>closed</button
					>
					<button class="pr-chip" class:on={gate === 'open'} aria-pressed={gate === 'open'}
						data-replay-gate="open" on:click={() => (gate = 'open')}>open</button
					>
				</span>
				<button class="pr-go" data-replay-go disabled={!picked.size || busy} on:click={go}>replay</button>
				{#if waiting}<button class="pr-stop" data-replay-stop on:click={stop}>stop</button>{/if}
			</div>
			<div class="pr-note" data-replay-hint>
				{picked.size * seeds} replay{picked.size * seeds === 1 ? '' : 's'}, one at a time{seeds > 1
					? ' · every body at the same seeds'
					: ''}{temperature === 0 ? ' · temperature 0: each seed a repeat' : ''} · {gate === 'closed'
					? 'the gate holds every other ask while it runs, your own turns too'
					: 'the gate left open: each waits for quiet, your day runs beside it'}
			</div>
		{/if}
		{#if served?.why}<div class="pr-note">{served.why}</div>{/if}
		{#if error}<div class="pr-note pr-err" data-replay-error>{error}</div>{/if}
		{#if thisTally || allTally}
			<div class="pr-note" data-replay-tally>
				the reply's own bytes again{thisTally ? ` · here: ${thisTally}` : ''}{allTally ? ` · every reply: ${allTally}` : ''}
			</div>
		{/if}
	</header>

	{#if layout === 'stacked'}
		<div class="pr-stack" data-replay-stacked>
			{#if latest}
				<div class="pr-gate" data-replay-gate-story={latest.gate.state ?? 'waiting'}
					data-replay-reopened={latest.gate.reopened_at !== undefined ? '' : undefined}>
					{gateWords(latest.gate, shown.map((r) => r.gate), latest.state !== 'done')}
				</div>
				{#if bodies.length && latest.seeds.length > 1}
					<div class="pr-bodies" data-replay-bodies>
						{#each bodies as b (b.name)}
							<div class="pr-body">
								<span class="pr-label">{b.name} · {b.n} of {latest.seeds.length} seeds</span>
								{#if b.mean}<span class="pr-metrics">{metricsWords(b.mean, view?.previous)}</span>{/if}
								{#if b.n > 1}<span class="pr-state"
										>{b.distinct === 1 ? 'all alike' : `${b.distinct} different`}</span
									>{/if}
							</div>
						{/each}
					</div>
				{/if}
			{/if}
			{#if opening > 0}
				<section class="pr-card pr-open" data-replay-opening={opening}>
					<div class="pr-label">they all open alike · {opening} word{opening === 1 ? '' : 's'}</div>
					<div class="pr-text">{partAt(first ?? '', opening).opening}</div>
				</section>
			{/if}
			<section class="pr-card pr-first" data-replay-col="original">
				<div class="pr-label">the reply · {here ?? ''} · {firstHow}</div>
				{#if view?.original?.metrics}<div class="pr-metrics">
						{metricsWords(view.original.metrics, view?.previous)}
					</div>{/if}
				{#if view?.original?.cut}<div class="pr-state">it was cut short the first time</div>{/if}
				<div class="pr-text">
					{#if opening > 0}{#if partAt(first ?? '', opening).parting}<span class="pr-dots">… </span><mark class="pr-part"
								>{partAt(first ?? '', opening).parting}</mark
							>{partAt(first ?? '', opening).rest}{:else}<span class="pr-dots">every word as above</span>{/if}{:else}{first}{/if}
				</div>
			</section>
			{#each shown as run (run.id)}
				<section
					class="pr-card"
					data-replay-col={run.served}
					data-replay-state={run.state}
					data-replay-seed={run.seed ?? ''}
					data-replay-same={run.verdict ? String(run.verdict.same) : ''}
				>
					<div class="pr-label">{runLabel(run, here)}</div>
					{#if stateWords(run)}<div class="pr-state">{stateWords(run)}</div>{/if}
					{#if verdictWords(run)}<div class="pr-verdict" class:same={run.verdict?.same} data-replay-verdict>
							{verdictWords(run)}
						</div>{/if}
					{#if run.state === 'done'}
						{#if run.metrics}<div class="pr-metrics" data-replay-metrics>{metricsWords(run.metrics, view?.previous)}</div>{/if}
						<div class="pr-state">
							{[jobGateWords(run.gate), aloneWords(run.alone)].filter(Boolean).join(' · ')}
						</div>
						<div class="pr-text">
							{#if opening > 0}{#if partAt(run.content, opening).parting}<span class="pr-dots">… </span><mark
										class="pr-part">{partAt(run.content, opening).parting}</mark
									>{partAt(run.content, opening).rest}{:else}<span class="pr-dots">every word as above</span
									>{/if}{:else}{run.content}{/if}
						</div>
						<div class="pr-acts">
							{#if run.brought}
								{#if drawn(run.brought.message_id)}
									<button class="pr-go" data-replay-goto={run.brought.message_id}
										on:click={() => run.brought && goTo(run.brought.message_id)}>in the chat · go to it</button
									>
								{:else}
									<span class="pr-state" data-replay-brought>in the chat · drawing it…</span>
								{/if}
							{:else if !run.cut}
								<button class="pr-chip" data-replay-bring={run.id} disabled={!!bringing[run.id]}
									on:click={() => bring(run)}>bring into the chat</button
								>
							{/if}
						</div>
					{:else if run.content}
						<div class="pr-text">{run.content}</div>
					{/if}
				</section>
			{/each}
			{#if earlier.length}
				<details class="pr-earlier">
					<summary>earlier runs · {earlier.length}</summary>
					{#each earlier as set (set.id)}
						<div class="pr-state">{set.served.join(' · ')} · {set.seeds.length} seed{set.seeds.length === 1
								? ''
								: 's'}{set.temperature === 0 ? ' · temperature 0' : ''} · {gateWords(
								set.gate,
								set.jobs.map((id) => byId.get(id)?.gate ?? null)
							)}</div>
					{/each}
				</details>
			{/if}
		</div>
	{:else}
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
	{/if}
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
		display: inline-flex;
		vertical-align: middle;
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
	/* 🔁 A62c · the stacked compare: one column a phone reads top to bottom (a wide screen keeps it to a reading width) */
	.pr-view {
		border-radius: 999px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: transparent;
		color: inherit;
		padding: 0.25rem 0.7rem;
		font-size: 0.75rem;
		cursor: pointer;
	}
	.pr-seg {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
		margin-right: 0.4rem;
	}
	.pr-step {
		min-width: 2rem;
		padding-inline: 0.5rem;
	}
	.pr-step:disabled {
		opacity: 0.35;
		cursor: default;
	}
	.pr-n {
		min-width: 1.2rem;
		text-align: center;
		font-variant-numeric: tabular-nums;
	}
	.pr-stack {
		flex: 1;
		min-height: 0;
		overflow-y: auto;
		overscroll-behavior: contain;
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		padding: 0.9rem 1rem 1.2rem;
		width: 100%;
		max-width: 48rem;
		margin-inline: auto;
	}
	.pr-card {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		padding: 0.7rem 0.8rem;
		border: 1px solid var(--edge-soft, #2a2433);
		border-radius: 0.9rem;
	}
	.pr-open {
		border-style: dashed;
	}
	.pr-gate,
	.pr-bodies {
		font-size: 0.75rem;
		opacity: 0.8;
	}
	.pr-body {
		display: flex;
		flex-wrap: wrap;
		gap: 0.2rem 0.6rem;
	}
	.pr-metrics {
		font-size: 0.75rem;
		color: var(--iris, #c07de0);
	}
	.pr-part {
		background: color-mix(in srgb, var(--candy, #ff90cf) 28%, transparent);
		color: inherit;
		border-radius: 0.25rem;
		padding: 0 0.1rem;
	}
	.pr-dots {
		opacity: 0.55;
	}
	.pr-acts {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem;
		margin-top: 0.2rem;
	}
	.pr-chip:disabled {
		opacity: 0.45;
		cursor: default;
	}
	.pr-earlier summary {
		cursor: pointer;
		font-size: 0.75rem;
		opacity: 0.75;
	}
</style>
