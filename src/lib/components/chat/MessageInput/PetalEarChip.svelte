<script lang="ts">
	// 🎧 by the mic (slice A37): her voice's two small hands.
	//  · 🎧 on the phone (when Settings → 🌸 Petal → Voice isn't off): one tap says "earphones in", so replies may
	//    speak by themselves here; remembered on this device. when she follows the rig's audio route and it knows,
	//    the route decides and the chip shows it (her tap still counts whenever the rig doesn't know)
	//  · ⏹ on every device, only while her voice speaks or waits paused: one tap stops her (pause is the bubble)
	//  · 🛰️ A55 · beside it while she speaks: one tap sends the trail the moment it drifts (its flight recorder, kept
	//    on the rig) · its edge turns pink once the recorder caught an odd move (back · jump · drift) since her voice
	//    began · A57: it lives under the 💗 heart now, and sits here only when she pins it there (the bar holds only
	//    what she pinned) · Settings → 🌸 Petal → Voice stays this device's on/off
	// nothing here moves at rest: colours change on a tap or an event, never on a timer
	import { getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import type { Writable } from 'svelte/store';

	import { audioRoute, autoMode, earphones, followRoute, isPhone, setEarphones } from '$lib/utils/petal-autoplay';
	import {
		sendTrailNow,
		stopAllVoice,
		trailChip,
		trailDrifted,
		trailSaid,
		trailSending,
		voiceUI as uiAll,
		watchTrail
	} from '$lib/utils/petal-voice';
	import { everAlive, gate, type PetalScreen } from '$lib/utils/petal-screen';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	export let ear = true; // 💗 A39 · unpinned: 🎧 lives under the heart; ⏹ always shows while she speaks
	export let trail = false; // 🛰️ A57 · on the bar only when she pinned it (it lives under the heart)

	const i18n: Writable<any> = getContext('i18n');
	// 🪟 A49 · her voice reaches this chip only while its chat is the screen she sees
	const voiceUI = gate(uiAll, getContext<PetalScreen | undefined>('petal-screen') ?? everAlive, 'ear·voiceUI');
	const phone = isPhone();

	$: routed = $followRoute && ($audioRoute === 'earphones' || $audioRoute === 'speaker');
	$: inEars = routed ? $audioRoute === 'earphones' : $earphones;
	$: earTitle = routed
		? inEars
			? $i18n.t('Earphones in (the rig says so): replies may speak by themselves')
			: $i18n.t('Speaker (the rig says so): replies wait for your tap')
		: inEars
			? $i18n.t('Earphones in: replies may speak by themselves · tap when they’re out')
			: $i18n.t('No earphones: replies wait for your tap · tap when they’re in');
	$: speaking = $voiceUI.state !== 'idle';

	// 🛰️ A55 · the trail's send (A57: one state with the heart's row: what the recorder caught since her voice began)
	watchTrail();
	$: odd = $trailDrifted;
	const sendNow = async () => {
		const r = await sendTrailNow();
		if (!r) return; // one already on its way
		const said = trailSaid(r, (x) => $i18n.t(x));
		if (said.ok) toast.success(said.text);
		else toast.error(said.text);
	};
</script>

{#if ear && phone && $autoMode !== 'off'}
	<button
		type="button"
		class="pec"
		class:pec-on={inEars}
		class:pec-routed={routed}
		data-petal-ear={inEars ? 'in' : 'out'}
		title={earTitle}
		aria-label={earTitle}
		aria-pressed={inEars}
		on:click={() => setEarphones(!$earphones)}
	>
		<span class="pec-glyph" aria-hidden="true"><PetalIcon name="earphones" className="size-3.5" /></span>
	</button>
{/if}
{#if speaking}
	<button
		type="button"
		class="pec pec-stop"
		data-petal-voice-stop
		title={$i18n.t('Stop her voice')}
		aria-label={$i18n.t('Stop her voice')}
		on:click={() => stopAllVoice('her stop (the ear chip)')}
	>
		<svg viewBox="0 0 24 24" class="pec-square" aria-hidden="true">
			<rect x="6.5" y="6.5" width="11" height="11" rx="2.5" />
		</svg>
	</button>
	{#if $trailChip && trail}
		<button
			type="button"
			class="pec pec-trail"
			class:pec-odd={odd}
			data-petal-trail-send="bar"
			data-trail-odd={odd ? '' : undefined}
			disabled={$trailSending}
			title={$i18n.t('Send the trail (it drifted from her voice just now)')}
			aria-label={$i18n.t('Send the trail (it drifted from her voice just now)')}
			on:click={sendNow}
		>
			<span class="pec-glyph" aria-hidden="true"><PetalIcon name="trail" className="size-4" /></span>
		</button>
	{/if}
{/if}

<style>
	/* the cherry's size and manners (PetalPickArm): arming or stopping never moves anything beside it */
	.pec {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		align-self: center;
		flex-shrink: 0;
		height: 1.875rem;
		width: 1.875rem;
		padding: 0;
		margin-right: 0.15rem;
		border-radius: 999px;
		border: 1px solid transparent;
		background: transparent;
		font-size: 0.85rem;
		line-height: 1;
		transition:
			background-color 120ms,
			border-color 120ms;
	}
	.pec .pec-glyph {
		display: inline-flex;
		opacity: 0.45;
		filter: saturate(0.55);
	}
	.pec-on .pec-glyph {
		color: oklch(0.8 0.14 var(--p-h-accent, 352));
	}
	.pec:hover .pec-glyph,
	.pec:focus-visible .pec-glyph,
	.pec-on .pec-glyph {
		opacity: 1;
		filter: none;
	}
	.pec:hover {
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.07);
	}
	.pec-on,
	.pec-on:hover {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.45);
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.12);
	}
	/* the rig decides: its edge in iris, like Petal's own asks */
	.pec-routed,
	.pec-routed:hover {
		border-style: dashed;
	}
	.pec-stop .pec-square {
		width: 0.95rem;
		height: 0.95rem;
		fill: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.85);
	}
	.pec-stop {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.3);
	}
	.pec:focus-visible {
		outline: 2px solid oklch(0.711 0.214 var(--p-h-accent, 352) / 0.7);
		outline-offset: 2px;
	}
	/* 🛰️ A55 · quiet like the 🎧 until the recorder caught something: then its edge says so (a colour, never a motion) */
	.pec-trail.pec-odd {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.55);
	}
	.pec-trail.pec-odd .pec-glyph {
		opacity: 1;
		filter: none;
	}
	.pec-trail:disabled .pec-glyph {
		opacity: 0.25;
	}
</style>
