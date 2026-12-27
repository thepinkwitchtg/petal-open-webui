<script lang="ts">
	// 🎀 ROW-TIDY (dec 17) · the reply's ⋯ menu: the actions she keeps off the row, each pressing the very same button
	// the row would (it stays in the page, hidden, so its keys keep working too) · on the phone a sheet at the bottom
	// of her screen, within her thumb's reach (44 px a row); on the desktop a small panel by the ⋯ · a tap outside, Esc
	// or a chosen action closes it · ↑ ↓ move between its rows · nothing runs while it's closed, nothing moves at rest
	// ✂️ A-MEND-c · a mended reply keeps its mend here, with the rest of its data: "✂️ mended · N" on top, one tap shows
	// what changed right inside this menu (PetalMendDiff), one tap folds it (the chat itself shows nothing)
	import { createEventDispatcher, getContext, onDestroy, onMount, tick } from 'svelte';
	import type { Writable } from 'svelte/store';
	import { heartAsk, phoneLike } from '$lib/utils/petal-heart';
	import { ROW_ACTS } from '$lib/utils/petal-row';
	import type { MendDiff } from '$lib/utils/petal-mend';
	import PetalMendDiff from './PetalMendDiff.svelte';
	import PetalActIcon from '$lib/components/petal/PetalActIcon.svelte';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte';

	const i18n: Writable<any> = getContext('i18n');
	const dispatch = createEventDispatcher<{ close: void }>();

	export let row: HTMLElement | null = null; // the reply's action row
	export let anchor: HTMLElement | null = null; // its ⋯
	/** ✂️ A-MEND-c · this reply is a mend: how many marks it mended, what changed, whether its first words are gone */
	export let mended: { count: number | null; told: MendDiff | null; gone: boolean } | null = null;
	let mendOpen = false;
	$: mendLine =
		mended?.count === null || mended?.count === undefined
			? $i18n.t('mended')
			: $i18n.t('mended · {{n}}', { n: mended.count });
	const toggleMend = async () => {
		mendOpen = !mendOpen;
		await tick();
		placeIt(); // a little wider and taller while it shows what changed (the desktop's panel)
	};

	type Entry = { key: string; act: string; icon: string; name: string; toggle: boolean; pressed: boolean; disabled: boolean; button: HTMLButtonElement };

	const phone = phoneLike();
	let menu: HTMLDivElement;
	let entries: Entry[] = [];
	let place = '';

	/** 🧹 A-NOEMOJI · an entry wears its row button's own picture (its thumb, its action's icon), as it is right now */
	const iconOf = (b: HTMLButtonElement): string => b.querySelector('svg, img')?.outerHTML ?? '';

	/** what waits in ⋯ on this reply, read from its row as it is now (a button the row doesn't show here never shows) */
	const read = (): Entry[] => {
		const out: Entry[] = [];
		const wraps = [...(row?.querySelectorAll<HTMLElement>('[data-row-act][data-row-in="more"]') ?? [])];
		for (const w of wraps) {
			const id = w.dataset.rowAct ?? '';
			const act = ROW_ACTS.find((a) => a.id === id);
			// regenerate: the row's own plain button (the one the shortcut presses), never the menu's trigger
			const plain = w.querySelector<HTMLButtonElement>('button.regenerate-response-button');
			const buttons = plain ? [plain] : [...w.querySelectorAll<HTMLButtonElement>('button')].filter((b) => !b.classList.contains('hidden'));
			buttons.forEach((b, i) => {
				const label = b.getAttribute('aria-label') ?? '';
				out.push({
					key: `${id}:${i}`,
					act: id,
					icon: iconOf(b),
					name: buttons.length > 1 ? $i18n.t(label || act?.name || id) : $i18n.t(act?.name ?? (label || id)),
					toggle: b.hasAttribute('aria-pressed'), // a thumb or a mark: it says whether it's on
					pressed: b.getAttribute('aria-pressed') === 'true',
					disabled: b.disabled,
					button: b
				});
			});
		}
		return out;
	};

	const items = () => [...(menu?.querySelectorAll<HTMLButtonElement>('[data-row-more-item]') ?? [])];

	const placeIt = () => {
		if (phone || !anchor) {
			place = '';
			return;
		}
		const r = anchor.getBoundingClientRect();
		const w = Math.min(mendOpen ? 360 : 248, window.innerWidth - 16);
		const h = menu?.offsetHeight ?? 0;
		const vw = window.innerWidth;
		const vh = window.innerHeight;
		const left = Math.min(Math.max(8, r.right - w), vw - w - 8);
		const below = r.bottom + 6 + h <= vh - 8 || r.top - 6 - h < 8;
		const top = below ? Math.min(r.bottom + 6, Math.max(8, vh - h - 8)) : r.top - 6 - h;
		place = `left:${left}px; top:${Math.max(8, top)}px; width:${w}px`;
	};

	const close = (back = false) => {
		dispatch('close');
		if (back) anchor?.focus({ preventScroll: true });
	};

	const run = async (e: Entry) => {
		if (e.disabled) return;
		close();
		await tick();
		e.button.click(); // the very button the row would press: everything it does, it does
	};

	const arrange = () => {
		close();
		heartAsk.set('row'); // 💗 · the heart opens on the reply's row
	};

	const onOutside = (ev: PointerEvent) => {
		const t = ev.target as Node;
		if (menu?.contains(t) || anchor?.contains(t)) return;
		close();
	};
	const onKey = (ev: KeyboardEvent) => {
		if (ev.key === 'Escape') {
			ev.preventDefault();
			ev.stopPropagation();
			close(true);
			return;
		}
		if (ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp') return;
		const all = items();
		if (!all.length) return;
		ev.preventDefault();
		const at = all.indexOf(document.activeElement as HTMLButtonElement);
		const next = ev.key === 'ArrowDown' ? (at + 1) % all.length : (at - 1 + all.length) % all.length;
		all[next]?.focus({ preventScroll: true });
	};
	const onResize = () => (phone ? undefined : close());

	function portal(node: HTMLElement) {
		document.body.appendChild(node);
		return { destroy: () => node.remove() };
	}

	onMount(async () => {
		entries = read();
		await tick();
		placeIt();
		document.addEventListener('pointerdown', onOutside, true);
		document.addEventListener('keydown', onKey, true);
		window.addEventListener('resize', onResize);
		items()[0]?.focus({ preventScroll: true });
	});
	onDestroy(() => {
		document.removeEventListener('pointerdown', onOutside, true);
		document.removeEventListener('keydown', onKey, true);
		window.removeEventListener('resize', onResize);
	});
</script>

{#if phone}<div use:portal class="prm-veil" aria-hidden="true"></div>{/if}
<div
	use:portal
	bind:this={menu}
	class="prm"
	class:prm-phone={phone}
	role="menu"
	aria-label={$i18n.t('more for this reply')}
	data-row-more-menu
	style={place}
>
	{#if phone}<span class="prm-handle" aria-hidden="true"></span>{/if}
	{#if mended}
		<!-- ✂️ A-MEND-c · this reply's mend, kept with its data -->
		<button
			type="button"
			role="menuitem"
			class="prm-item prm-mend"
			data-row-more-item="mended"
			aria-expanded={mendOpen}
			on:click={toggleMend}
		>
			<span class="prm-ico" aria-hidden="true"><PetalIcon name="mend" /></span>
			<span class="prm-name">{mendLine}</span>
			<span class="prm-fold" aria-hidden="true">{mendOpen ? '▾' : '▸'}</span>
		</button>
		{#if mendOpen}
			<div class="prm-diff" data-row-more-mend>
				<PetalMendDiff told={mended.told} gone={mended.gone} count={mended.count} />
			</div>
		{/if}
	{/if}
	{#each entries as e (e.key)}
		<button
			type="button"
			role={e.toggle ? 'menuitemcheckbox' : 'menuitem'}
			aria-checked={e.toggle ? e.pressed : undefined}
			class="prm-item"
			data-row-more-item={e.act}
			disabled={e.disabled}
			on:click={() => run(e)}
		>
			<span class="prm-ico" aria-hidden="true">{#if e.icon}{@html e.icon}{:else}<PetalActIcon id={e.act} />{/if}</span>
			<span class="prm-name">{e.name}</span>
		</button>
	{/each}
	{#if !entries.length && !mended}
		<div class="prm-empty">{$i18n.t('nothing waits here on this reply')}</div>
	{/if}
	<button type="button" role="menuitem" class="prm-item prm-foot" data-row-more-item="arrange" on:click={arrange}>
		<span class="prm-ico" aria-hidden="true"><PetalIcon name="heart" /></span>
		<span class="prm-name">{$i18n.t('choose what lives on the row')}</span>
	</button>
</div>

<style>
	.prm-veil {
		position: fixed;
		inset: 0;
		z-index: 9998;
		background: rgb(0 0 0 / 0.28);
	}
	.prm {
		position: fixed;
		z-index: 9999;
		display: flex;
		flex-direction: column;
		gap: 0.1rem;
		max-height: min(60vh, 26rem);
		overflow-y: auto;
		overscroll-behavior: contain;
		padding: 0.35rem;
		border-radius: var(--radius, 14px);
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #15111b);
		color: var(--mist, #e8dff0);
		box-shadow: 0 12px 32px rgb(0 0 0 / 0.45);
		font-size: 0.88rem;
	}
	:global(html:not(.dark)) .prm {
		background: #fff;
		color: #2a2230;
		border-color: #eadff0;
		box-shadow: 0 12px 32px rgb(60 20 60 / 0.18);
	}
	/* her phone: a sheet along the bottom of the screen, every row a thumb's reach */
	.prm-phone {
		left: 8px;
		right: 8px;
		bottom: calc(8px + env(safe-area-inset-bottom, 0px));
		padding: 0.35rem 0.5rem 0.55rem;
		border-radius: 18px;
		font-size: 0.95rem;
	}
	.prm-handle {
		align-self: center;
		width: 2.2rem;
		height: 0.22rem;
		margin: 0.15rem 0 0.35rem;
		border-radius: 999px;
		background: var(--edge-soft, #2a2433);
	}
	.prm-item {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		min-height: 2.25rem;
		padding: 0.3rem 0.55rem;
		border-radius: 10px;
		border: 1px solid transparent;
		background: transparent;
		color: inherit;
		text-align: left;
		cursor: pointer;
	}
	.prm-phone .prm-item {
		min-height: 2.75rem; /* 44 px: a thumb's reach */
	}
	.prm-item:hover,
	.prm-item:focus-visible {
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.08);
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.22);
		outline: none;
	}
	.prm-item[aria-checked='true'] .prm-name {
		color: var(--blush, oklch(0.86 0.09 var(--p-h-accent, 352)));
	}
	.prm-item:disabled {
		opacity: 0.5;
		cursor: default;
	}
	/* 🧹 A-NOEMOJI · an outline picture in the old emoji's place, the same width, centred */
	.prm-ico {
		width: 1.4rem;
		flex-shrink: 0;
		display: inline-flex;
		align-items: center;
		justify-content: center;
	}
	.prm-ico :global(svg),
	.prm-ico :global(img) {
		width: 1rem;
		height: 1rem;
	}
	.prm-name {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.prm-fold {
		margin-left: auto;
		padding-left: 0.4rem;
		font-size: 0.75em;
	}
	.prm-diff {
		padding: 0 0.25rem;
	}
	.prm-empty {
		padding: 0.4rem 0.6rem;
		opacity: 0.6;
	}
	.prm-foot {
		margin-top: 0.2rem;
		border-top-color: var(--edge-soft, #2a2433);
		border-radius: 0 0 10px 10px;
		opacity: 0.8;
		font-size: 0.85em;
	}
</style>
