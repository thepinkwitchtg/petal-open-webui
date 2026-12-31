<script lang="ts">
	// 🍄 A-DIARY · a strain in her own table: added, or one of hers changed. one small sheet for both, in the status panel
	// and in her diary · it writes trip-markers/substances.json on the rig: only that strain's own letters move, and a copy
	// of the file is kept first (utils/petal_strains.py) · what it would do to a dose is asked of the rig as she types, by the
	// very path that writes · nothing is bent into something else: what can't be is said, in words · static: nothing moves
	import { createEventDispatcher, onDestroy, onMount, tick } from 'svelte';
	import { petalToken } from '$lib/utils/petal-auth';
	import { isStrainMoved, lookStrain, type MarkerStrain, type MarkerSubstance, type StrainAsk, type StrainFields, type StrainLook } from '$lib/apis/petal-markers';
	import { doseText, keepStrain, strainText } from '$lib/utils/petal-markers';
	import PetalMark from '$lib/components/petal/PetalMark.svelte';
	import type { StrainSaid } from '$lib/components/petal/PetalStrainKept.svelte';

	export let sub: MarkerSubstance;
	export let strain: MarkerStrain | null = null; // one of hers, opened · null: a new one
	export let dose: string | null = null; // the dose it's said with

	const dispatch = createEventDispatcher<{ kept: StrainSaid; close: void }>();

	const fieldsOf = (s: StrainFields): StrainFields => ({
		label: s.label,
		potency: s.potency,
		duration_x: s.duration_x,
		note: s.note
	});
	const words = (n: number | null) => (n === null ? '' : String(n));

	let key = strain?.key ?? null;
	let was: StrainFields | null = strain ? fieldsOf(strain) : null; // how it read when she opened it
	let label = strain?.label ?? '';
	let potency = words(strain?.potency ?? null);
	let lasts = words(strain?.duration_x ?? null);
	let note = strain?.note ?? '';

	let nameEl: HTMLInputElement;
	let busy = false;
	let said = ''; // her file moved meanwhile: what stands there now
	let there: { key: string; strain: StrainFields } | null = null; // a strain of hers already wears this name

	/** what she typed as a number · anything else goes as it is, and the rig says why it can't be one */
	const num = (text: string): number | string | null => {
		const s = text.trim().replace(',', '.');
		if (!s) return null;
		const v = Number(s);
		return Number.isFinite(v) ? v : text.trim();
	};
	const STEP = 0.1;
	const stepped = (text: string, by: number): string => {
		const v = num(text);
		const next = Math.round(((typeof v === 'number' ? v : 1) + by) * 1e6) / 1e6; // empty: from 1, the same as her usual
		return next > 0 ? String(next) : text;
	};
	const bump = (which: 'potency' | 'lasts', by: number) => {
		if (which === 'potency') potency = stepped(potency, by);
		else lasts = stepped(lasts, by);
	};
	const onKeys = (which: 'potency' | 'lasts') => (e: KeyboardEvent) => {
		if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
		e.preventDefault();
		bump(which, (e.key === 'ArrowUp' ? STEP : -STEP) * (e.shiftKey ? 5 : 1));
	};
	const onWheel = (which: 'potency' | 'lasts') => (e: WheelEvent) => {
		e.preventDefault();
		bump(which, e.deltaY < 0 ? STEP : -STEP);
	};

	const ask = (): StrainAsk => ({
		substance: sub.key,
		...(key !== null && was ? { key, was } : {}),
		label,
		potency: num(potency),
		duration_x: num(lasts),
		note: note.trim() || null
	});

	// ── what it would do to a dose, asked as she types ──
	let look: StrainLook | null = null;
	let wrong = ''; // what can't be, said as she types (or when she keeps it)
	let timer: ReturnType<typeof setTimeout> | undefined;
	let turn = 0;
	const lookAt = (..._: unknown[]) => {
		clearTimeout(timer);
		timer = setTimeout(async () => {
			const mine = ++turn;
			try {
				const r = await lookStrain(petalToken(), { ...ask(), dose });
				if (mine !== turn) return;
				look = r;
				wrong = '';
				there = null;
			} catch (e) {
				if (mine !== turn) return;
				look = null;
				there = isStrainMoved(e) && e.code === 'exists' && e.key && e.strain ? { key: e.key, strain: e.strain } : null;
				wrong = isStrainMoved(e) ? (there ? e.message : '') : `${e}`; // (moved in her file: said when she keeps it)
			}
		}, 220);
	};
	$: lookAt(label, potency, lasts, note, key, was, dose);

	const h = (x: number) => `${Math.round(x * 10) / 10}h`;
	$: p = look?.preview ?? null;
	$: untuned = num(potency) === null && num(lasts) === null;
	$: eff = p && p.dose_eff !== null && p.dose_eff !== p.dose_value ? String(Math.round(p.dose_eff * 100) / 100) : '';
	$: reads = untuned
		? 'not tuned yet, so it changes nothing'
		: !p || !dose
			? ''
			: [
					doseText(dose, p.dose_unit) + (eff ? ` reads as ${doseText(eff, p.dose_unit)}` : ''),
					p.tier?.label ?? '',
					p.duration_h !== null ? `~${h(p.duration_h)}` : ''
				]
					.filter(Boolean)
					.join(' · ');
	// what a change does to the trips she logged with it: their end was written when they began, their tier is read anew
	$: repotent = !!was && num(potency) !== was.potency;
	$: retuned = repotent || (!!was && num(lasts) !== was.duration_x);

	/** hers already: the sheet turns to that one · what she typed for a new one stays on top of what it holds */
	const openThere = () => {
		if (!there) return;
		const { key: k, strain: s } = there;
		const typed = !was;
		if (!typed || !potency.trim()) potency = words(s.potency);
		if (!typed || !lasts.trim()) lasts = words(s.duration_x);
		if (!typed || !note.trim()) note = s.note ?? '';
		label = s.label;
		key = k;
		was = fieldsOf(s);
		there = null;
		wrong = said = '';
	};

	const keep = async () => {
		if (busy) return;
		if (!label.trim()) return nameEl?.focus();
		busy = true;
		said = '';
		try {
			const r = await keepStrain(ask());
			dispatch('kept', { key: r.key, label: r.strain.label, added: r.added, backup: r.backup, sha: r.sha });
		} catch (e) {
			if (!isStrainMoved(e)) wrong = `${e}`;
			else if (e.code === 'exists' && e.key && e.strain) there = { key: e.key, strain: e.strain };
			else if (e.code === 'changed' && e.strain) {
				was = fieldsOf(e.strain);
				said = `it changed in your file since you opened it: ${[was.label, strainText(was), was.note].filter(Boolean).join(' · ')}. keep it again to write yours over it`;
			} else {
				key = null;
				was = null;
				said = `${e.message}. keep it again to add it anew`;
			}
		} finally {
			busy = false;
		}
	};

	onMount(async () => {
		await tick();
		if (!strain) nameEl?.focus({ preventScroll: true });
	});
	onDestroy(() => {
		clearTimeout(timer);
		turn = -1;
	});
</script>

<!-- (in the status panel, its own Escape folds the sheet first) -->
<svelte:window on:keydown={(e) => e.key === 'Escape' && dispatch('close')} />

<form class="pst" data-petal-strain-sheet={key ?? 'new'} aria-label={was ? `${was.label}, a strain of yours` : 'a new strain'} on:submit|preventDefault={keep}>
	<div class="pst-head">
		<PetalMark emoji={sub.emoji} />
		{sub.label} · {was ? was.label : 'a new strain'}
	</div>

	<input bind:this={nameEl} class="pst-field" aria-label="its name" placeholder="its name" autocomplete="off" autocapitalize="none" spellcheck="false"
		bind:value={label} />
	{#if there}
		<div class="pst-warn">
			{there.strain.label} is already in your table
			<button type="button" class="pst-link" data-petal-strain-open on:click={openThere}>open it</button>
		</div>
	{/if}

	<!-- (− and + are for a thumb or a mouse: from the keys, tab goes from field to field and ↑ ↓ step it) -->
	<div class="pst-row">
		<span class="pst-k" id="pst-potency">potency ×</span>
		<button type="button" class="pst-step" tabindex="-1" aria-label="a little less potent" on:click={() => bump('potency', -STEP)}>−</button>
		<input class="pst-num" inputmode="decimal" aria-labelledby="pst-potency" placeholder="–" autocomplete="off" bind:value={potency}
			on:keydown={onKeys('potency')} on:wheel={onWheel('potency')} />
		<button type="button" class="pst-step" tabindex="-1" aria-label="a little more potent" on:click={() => bump('potency', STEP)}>+</button>
	</div>
	<div class="pst-row">
		<span class="pst-k" id="pst-lasts">lasts ×</span>
		<button type="button" class="pst-step" tabindex="-1" aria-label="a little shorter" on:click={() => bump('lasts', -STEP)}>−</button>
		<input class="pst-num" inputmode="decimal" aria-labelledby="pst-lasts" placeholder="–" autocomplete="off" bind:value={lasts}
			on:keydown={onKeys('lasts')} on:wheel={onWheel('lasts')} />
		<button type="button" class="pst-step" tabindex="-1" aria-label="a little longer" on:click={() => bump('lasts', STEP)}>+</button>
		<span class="pst-dim pst-hint">1 is your usual · empty: not tuned yet</span>
	</div>

	<input class="pst-field" aria-label="a note" placeholder="a note, shown when you pick it" autocomplete="off" autocapitalize="none"
		bind:value={note} />

	{#if wrong && !there}
		<div class="pst-warn" data-petal-strain-wrong>{wrong}</div>
	{:else if reads}
		<div class="pst-reads" data-petal-strain-reads>{reads}</div>
	{/if}
	{#if retuned}
		<div class="pst-dim" data-petal-strain-past>
			trips you logged with it keep their end{repotent ? '; their tier is read with the new potency' : ''}
		</div>
	{/if}
	{#if said}<div class="pst-warn" role="status" data-petal-strain-said>{said}</div>{/if}

	<div class="pst-foot">
		<button type="submit" class="pst-go" disabled={busy || !label.trim() || !!there} data-petal-strain-keep>{was ? 'keep the change' : 'keep it'}</button>
		<button type="button" class="pst-back" on:click={() => dispatch('close')}>back</button>
	</div>
	<div class="pst-dim pst-where">
		{#if key !== null}“{key}” in your substances.json · only what you change is written{:else}into your substances.json{#if look?.key}{' '}as “{look.key}”{/if}{/if} ·
		a copy of it is kept first
	</div>
</form>

<style>
	/* the Abyssal Pink tokens; pink lives in gradients, never a flat fill · no keyframes, no blur, no blend */
	.pst,
	.pst * {
		box-sizing: border-box;
	}
	.pst {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
		color: var(--mist, #cfc3cc);
		font-size: 0.8rem;
	}
	.pst-head {
		font-family: var(--font-display, Georgia, serif);
		font-size: 1rem;
		color: var(--pearl, #f6eef3);
		overflow-wrap: anywhere;
	}
	.pst-row {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.4rem;
	}
	.pst-k {
		width: 4.6rem;
		color: var(--whisper, #8a7d92);
		font-size: 0.75rem;
	}
	.pst-dim {
		color: var(--whisper, #8a7d92);
		font-size: 0.7rem;
	}
	.pst-hint {
		flex: 1 1 6rem;
		min-width: 0;
	}
	.pst-where {
		overflow-wrap: anywhere;
	}
	.pst-field,
	.pst-num {
		min-height: 2.25rem; /* thumb-sized on the phone */
		padding: 0 0.7rem;
		border-radius: var(--radius-sm, 8px);
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--abyss, #0c0910);
		color: var(--pearl, #f6eef3);
		outline: none;
		font-size: 0.85rem;
	}
	.pst-field {
		width: 100%;
	}
	.pst-num {
		width: 3.4rem;
		padding: 0;
		text-align: center;
		font-family: var(--font-mono, ui-monospace, monospace);
	}
	.pst-field:focus,
	.pst-num:focus {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.55);
	}
	.pst-step {
		width: 2.25rem;
		min-height: 2.25rem;
		flex-shrink: 0;
		border-radius: var(--radius-sm, 8px);
		background: var(--obsidian-lit, #1d1724);
		color: var(--mist, #cfc3cc);
		font-size: 1rem;
		line-height: 1;
	}
	.pst-reads {
		font-family: var(--font-mono, ui-monospace, monospace);
		font-size: 0.72rem;
		color: var(--candy-light, #f9c6dc);
	}
	.pst-warn {
		font-size: 0.72rem;
		color: var(--candy-light, #f9c6dc);
		overflow-wrap: anywhere;
	}
	.pst-link {
		margin-left: 0.35rem;
		color: var(--candy-light, #f9c6dc);
		text-decoration: underline;
		text-decoration-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.35);
		text-underline-offset: 2px;
	}
	.pst-foot {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem;
	}
	.pst-go,
	.pst-back {
		min-height: 2.25rem;
		padding: 0 0.8rem;
		border-radius: 999px;
		font-size: 0.78rem;
	}
	.pst-go {
		background: var(--grad-fill, linear-gradient(135deg, #f9c6dc, #f472b6 48%, #a873f0));
		color: var(--abyss, #0c0910);
		font-weight: 600;
	}
	.pst-go:disabled {
		opacity: 0.45;
		cursor: default;
	}
	.pst-back {
		color: var(--whisper, #8a7d92);
		background: transparent;
	}
	.pst-back:hover {
		color: var(--pearl, #f6eef3);
	}
	/* a mouse needs less room than a thumb (as the status panel) */
	@media (pointer: fine) and (min-width: 641px) {
		.pst {
			gap: 0.4rem;
			font-size: 0.74rem;
		}
		.pst-head {
			font-size: 0.88rem;
		}
		.pst-field,
		.pst-num {
			min-height: 1.8rem;
			font-size: 0.78rem;
		}
		.pst-num {
			width: 3rem;
		}
		.pst-step {
			width: 1.7rem;
			min-height: 1.8rem;
			font-size: 0.85rem;
		}
		.pst-go,
		.pst-back {
			min-height: 1.7rem;
			padding: 0 0.6rem;
			font-size: 0.71rem;
		}
	}
</style>
