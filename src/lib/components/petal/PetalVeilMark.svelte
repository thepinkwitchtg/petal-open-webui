<script lang="ts">
	// 🌙 A50 · while the floor is open, a quiet mark on every page: <html data-petal-floor="open"> and a thin veil
	// line under the page's header with the minutes left, "close the veil" one tap away. it closes on its own at the
	// end. still at rest: the line never moves, the minutes are written once a minute (only while this page is in
	// view), and with the floor closed nothing here runs at all.
	import { onDestroy, onMount, tick } from 'svelte';
	import { page } from '$app/stores';
	import { showSidebar } from '$lib/stores';
	import { toast } from 'svelte-sonner';
	import { closeTheVeil, leftWords, nextChange, startVeil, veil, VeilRefused } from '$lib/utils/petal-veil';

	let words = '';
	let box = { top: 0, left: 0, width: 0 };
	let minute: ReturnType<typeof setTimeout> | null = null;
	let closing = false;
	let stop: (() => void) | null = null;

	/** the page's own header band (her chat's bar, the tabs over it, her controls' head): the line sits right under
	 *  its lowest edge, as wide as it is (the top of the page when there's none). the same place: nothing redrawn */
	const HEADS = 'nav.sticky, .pvd-head, [data-petal-header]';
	function measure() {
		if (typeof document === 'undefined') return;
		let bottom = -1;
		let left = Infinity;
		let right = -Infinity;
		for (const el of document.querySelectorAll<HTMLElement>(HEADS)) {
			const r = el.getBoundingClientRect();
			if (r.width <= 120 || r.height <= 0 || r.top >= 64 || r.bottom <= 0) continue;
			bottom = Math.max(bottom, r.bottom);
			left = Math.min(left, r.left);
			right = Math.max(right, r.right);
		}
		const at =
			bottom < 0
				? { top: 0, left: 0, width: window.innerWidth }
				: { top: Math.round(bottom), left: Math.round(left), width: Math.round(right - left) };
		if (at.top !== box.top || at.left !== box.left || at.width !== box.width) box = at;
	}

	// a chat's bar mounts once the chat has loaded, after its page: measured again a few times, then never
	const LATE = [250, 750, 2000];
	let again: ReturnType<typeof setTimeout> | null = null;
	function late(i: number) {
		if (again) clearTimeout(again);
		again =
			i < LATE.length
				? setTimeout(() => {
						again = null;
						if (!$veil?.open) return;
						measure();
						late(i + 1);
					}, LATE[i])
				: null;
	}

	function write() {
		if (minute) clearTimeout(minute);
		minute = null;
		const v = $veil;
		if (!v?.open) return;
		words = leftWords(v.until);
		if (typeof document !== 'undefined' && document.visibilityState !== 'visible') return;
		const next = nextChange(v.until);
		if (next !== null) minute = setTimeout(write, Math.min(next, 2 ** 31 - 1));
	}

	async function closeIt() {
		if (closing) return;
		closing = true;
		try {
			await closeTheVeil();
			toast.success('🌙 the veil is closed');
		} catch (e) {
			toast.error(`🌙 ${e instanceof VeilRefused ? e.message : ((e as Error)?.message ?? e)}`);
		}
		closing = false;
	}

	const seen = () => write();
	const resized = () => $veil?.open && measure();

	// open: measure and write (on each page, each sidebar change, each new end); closed: nothing runs. (the timer is
	// never named in the statement itself: a statement that read it would run again each time write() sets it)
	$: open = !!$veil?.open;
	$: until = $veil?.until ?? null;
	$: open ? settle($page.url.pathname, $showSidebar, until) : rest();
	function settle(..._: unknown[]) {
		tick().then(() => {
			measure();
			write();
		});
		late(0);
	}
	function rest() {
		if (minute) clearTimeout(minute);
		minute = null;
		if (again) clearTimeout(again);
		again = null;
	}

	onMount(() => {
		stop = startVeil();
		document.addEventListener('visibilitychange', seen);
		window.addEventListener('resize', resized);
	});
	onDestroy(() => {
		stop?.();
		if (minute) clearTimeout(minute);
		if (again) clearTimeout(again);
		if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', seen);
		if (typeof window !== 'undefined') window.removeEventListener('resize', resized);
	});
</script>

{#if open}
	<div
		class="pvm"
		data-petal-veil={$veil?.via ?? 'open'}
		style="top: {box.top}px; left: {box.left}px; width: {box.width || 0}px"
	>
		<div class="pvm-line" aria-hidden="true"></div>
		<div class="pvm-tag" role="status">
			<span class="pvm-words" data-petal-veil-left
				><span class="pvm-emoji">🌙</span> the veil is open · {words}{#if $veil?.scope === 'groups'}
					· {$veil.groups.length} group{$veil.groups.length === 1 ? '' : 's'}{/if}</span
			>
			<button class="pvm-close" data-petal-veil-close disabled={closing} on:click={closeIt}>close the veil</button>
		</div>
	</div>
{/if}

<style>
	.pvm {
		position: fixed;
		z-index: 60;
		pointer-events: none;
		contain: layout style;
	}
	.pvm-line {
		height: 1px;
		width: 100%;
		background: linear-gradient(
			90deg,
			transparent,
			color-mix(in oklab, var(--candy-glow, #f9a8d4) 75%, transparent) 18%,
			color-mix(in oklab, var(--lilac, #c4b5fd) 70%, transparent) 82%,
			transparent
		);
	}
	.pvm-tag {
		display: flex;
		justify-content: flex-end;
		align-items: center;
		gap: 0.4rem;
		padding: 0.15rem 0.6rem 0;
		font-size: 0.68rem;
		line-height: 1.2rem;
		color: color-mix(in oklab, var(--pearl, #f3e9f1) 78%, transparent);
	}
	.pvm-words {
		pointer-events: auto;
		padding: 0 0.45rem;
		border-radius: 999px;
		background: color-mix(in oklab, var(--obsidian, #15111b) 72%, transparent);
	}
	.pvm-emoji {
		font-family: var(--emoji-font, inherit);
	}
	.pvm-close {
		pointer-events: auto;
		padding: 0 0.55rem;
		border-radius: 999px;
		border: 1px solid color-mix(in oklab, var(--candy, #f472b6) 45%, transparent);
		background: color-mix(in oklab, var(--obsidian, #15111b) 72%, transparent);
		color: var(--pearl, #f3e9f1);
	}
	.pvm-close:disabled {
		opacity: 0.6;
	}
</style>
