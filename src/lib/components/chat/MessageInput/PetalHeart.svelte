<script context="module" lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	let seq = 0; // one heart per bar (a split view holds two): each opens its own picker
</script>

<script lang="ts">
	// 💗 the heart by send (slice A39) — one tap opens the picker where every Petal control lives: 🌀 the mode,
	// 🍒 the next reply's pick, 🎧 her voice, 🌊 her stream (A41: Petal speaks on her own in this chat, the way a
	// profile of hers says), 🌙 the trip window (🔥 her vow), 🌕 the fusion check and her pinned filters (💗
	// heartstrings: on or off in this chat, and its sliders). deeper menus where a control has more
	// to it (the modes, the voice's three ways). 📌 keeps one or two of them on the bar beside the heart (her
	// choice, per device · utils/petal-heart.ts). a tiny dot on the heart when a non-default mode or a pick is on.
	// 🤍 A-ECHO · picks without heartstrings: a row under the 🍒 (her setting, on by default), and her 💗 filter's row
	// says "picks bare" while it holds · ✂️ mend at once: this chat's own off switch (shown while her setting is on) ·
	// ✂️ A-MEND-c · "show mends in the chat": mends wait in each reply's ⋯; this brings back the quiet ✂️ by their names
	// 🛰️ A57 · while her voice speaks, "send the trail" is a row here (A55's chip moved in, unpinned: the bar holds
	// only what she pinned) · it turns pink once the recorder caught an odd move, and the heart's dot says so while
	// the row sits unpinned
	// 💅🏻 A-VIBES · vibes: her saved looks (the face Petal writes in, its weights, her picture's size, the whisper's ink,
	// the voice a look carries), one tap to wear one (PetalVibes.svelte · utils/petal-vibes.ts)
	//  · the phone: a sheet the screen's width, above the keyboard, rows a thumb can reach (44 px)
	//  · the desktop: a panel above the heart; ↑ ↓ move between rows, Esc steps back then closes, and the keys of
	//    the controls work as ever (Ctrl+Space, Ctrl+Alt+P) whether their chips are pinned or not
	//  · nothing moves at rest: the sheet settles in once when it opens (none with reduced motion), then rests
	import { getContext, onDestroy, tick } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { get, type Writable } from 'svelte/store';

	import { updateUserSettings } from '$lib/apis/users';
	import { formatChord, keybindings, Shortcut } from '$lib/shortcuts';
	import { settings, showSettings } from '$lib/stores';
	import { audioRoute, autoMode, earphones, followRoute, isPhone, setAutoMode, setEarphones, type AutoMode } from '$lib/utils/petal-autoplay';
	import { fusionRules } from '$lib/utils/petal-fusion';
	import { sleepRules } from '$lib/utils/petal-sleep'; // 😴 A61b · the sleep check's row
	import { pictureLine, pinPictures, type PictureState } from '$lib/utils/petal-pictures'; // 🖼️ A58
	import { hands, holdsLine, loadHands } from '$lib/utils/petal-hands'; // 🖐️ A59 · what she holds now
	import { isSavedChatId } from '$lib/utils/chatId';
	import { heartAsk, heartOpen, heartPins, isHeartMark, placeSheet, togglePin, type HeartPin, type Place } from '$lib/utils/petal-heart';
	import { placeOf, resetPlaces, ROW_ACTS, rowPlaces, tallyOf, togglePlace } from '$lib/utils/petal-row'; // 🎀 ROW-TIDY
	import { keepMode, leadOf, modeOf, modes, modeTick } from '$lib/utils/petal-mode';
	import { askPick, pickAsked, pickAskWhy, rulesOf as pickRulesOf } from '$lib/utils/petal-pick';
	import { autoMendOn, mendRulesOf, withChat, withShow } from '$lib/utils/petal-mend-auto'; // ✂️ A-ECHO · A-MEND-c
	import {
		lastOf,
		loadLoungeKnobs,
		loadLoungeShelf,
		loungeOn,
		loungeSheet,
		loungeShelf,
		loungeShelfError,
		loungeStatus,
		loungeTurnOff,
		loungeTurnOn,
		type LoungeProfile,
		type LoungeStatus
	} from '$lib/utils/petal-lounge';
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
	import { currentLook, deviceOf, lookLine, vibesOf } from '$lib/utils/petal-vibes'; // 💅🏻 A-VIBES · her looks
	import { vibeFonts } from '$lib/utils/petal-vibes-live';
	import PetalVibes from './PetalVibes.svelte';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI · outline pictures, no emoji (A-SKIN: the heart's rows wear them again)
	import PetalActIcon from '$lib/components/petal/PetalActIcon.svelte';

	type PinnedFilter = { id: string; emoji: string; name: string; on: boolean; valves: boolean };

	export let chatId: string | null = null;
	export let admin = false;
	export let filters: PinnedFilter[] = [];
	export let onFilter: (id: string, what: 'toggle' | 'valves') => void = () => {};
	export let trip: { emoji: string; text: string } | null = null; // the trip chip's words (null: no markers here)
	export let vow: { text: string } | null = null;
	export let onTrip: (which: 'trip' | 'vow', anchor: HTMLElement) => void = () => {};

	const i18n: Writable<any> = getContext('i18n');
	// 🪟 A49 · her voice reaches this heart only while its chat is the screen she sees
	const voiceUI = gate(uiAll, getContext<PetalScreen | undefined>('petal-screen') ?? everAlive, 'heart·voiceUI');
	const me = `heart-${++seq}`;
	const phone = isPhone();

	let btn: HTMLButtonElement;
	let sheet: HTMLDivElement;
	let view: 'main' | 'mode' | 'voice' | 'stream' | 'knobs' | 'row' | 'vibes' = 'main';
	let place: Place = { phone: false, left: 8, width: 320, bottom: 64, maxH: 480 };

	$: open = $heartOpen === me;
	$: current = $modeTick >= 0 ? modeOf($modes, chatId) : null;
	$: lead = leadOf($modes);
	$: offMode = !!(current && lead && current.key !== lead.key);
	$: stream = chatId ? ($loungeOn[chatId] ?? null) : null; // 🌊 A41 · this chat's stream, when it's open to her
	$: dot = offMode || $pickAsked || !!stream?.on || trailDot;
	$: shelf = $loungeShelf;
	$: shelfError = $loungeShelfError;
	$: line = chatId && stream?.on ? ($loungeStatus[chatId] ?? null) : null;
	// 🌊 A42 · the sheet keeps this chat's looks going while it's open (and visible), and a clock for "next in 42s"
	$: sheetFor = open && (view === 'stream' || view === 'knobs') && chatId ? chatId : null;
	$: if (sheetFor) loungeSheet.set(sheetFor);
	else if (chatId && get(loungeSheet) === chatId) loungeSheet.set(null);
	let nowS = Date.now() / 1000;
	let clock: ReturnType<typeof setInterval> | null = null;
	$: if (open && view === 'stream' && line?.kind === 'next') {
		if (!clock) clock = setInterval(() => (nowS = Date.now() / 1000), 1000);
	} else if (clock) {
		clearInterval(clock);
		clock = null;
	}
	const hhmm = (s: number) => new Date(s * 1000).toTimeString().slice(0, 5);
	const lineOf = (l: LoungeStatus | null, now: number): string => {
		if (!l) return '';
		const last = lastOf(l.last); // A43 · spoke · she let it pass · old turns left out
		if (l.kind === 'next') {
			const s = Math.max(0, Math.round((l.at ?? now) - now));
			const next = s ? `${$i18n.t('next in')} ${s < 120 ? `${s}s` : `${Math.round(s / 60)} min`}` : $i18n.t('any moment now');
			return last ? `${$i18n.t(last)} · ${next}` : next;
		}
		if (l.kind === 'waiting' && last) return `${$i18n.t(last)} · ${$i18n.t('waiting for a reply')}`;
		if (l.kind === 'held') return `${$i18n.t('held')}: ${l.why ?? ''}`;
		if (l.kind === 'writing') return $i18n.t('she is writing…');
		if (l.kind === 'resting') return $i18n.t('resting');
		if (l.kind === 'waiting') return $i18n.t('waiting for a reply');
		if (l.kind === 'quiet') return `${$i18n.t('quiet until')} ${hhmm(l.at ?? now)}`;
		if (l.kind === 'lead') return $i18n.t('another page leads');
		if (l.kind === 'stopped') return `${$i18n.t('stopped after 3 model errors')} · ${l.why ?? ''} · ${$i18n.t('she tries again once the profile changes or you turn it on again')}`;
		return l.why ?? '';
	};
	let knobs: string | null = null;
	const openKnobs = async () => {
		knobs = null;
		void go('knobs');
		knobs = (await loadLoungeKnobs()) ?? $i18n.t("couldn't reach the rig");
		await tick();
		replace();
	};
	$: routed = $followRoute && ($audioRoute === 'earphones' || $audioRoute === 'speaker');
	$: inEars = routed ? $audioRoute === 'earphones' : $earphones;
	$: speaking = $voiceUI.state !== 'idle';
	// 🛰️ A57 · the trail's send, while she speaks (her switch in Settings → 🌸 Petal is this device's on/off)
	$: trailShown = speaking && $trailChip;
	$: trailDot = trailShown && $trailDrifted && !$heartPins.includes('trail');
	watchTrail();
	const sendTrailRow = async () => {
		const r = await sendTrailNow();
		if (!r) return; // one already on its way
		const said = trailSaid(r, (x) => $i18n.t(x));
		if (said.ok) toast.success(said.text);
		else toast.error(said.text);
	};
	$: fusionOn = fusionRules($settings).on;
	$: sleepOn = sleepRules($settings).on; // 😴 A61b
	$: pickKey = formatChord($keybindings[Shortcut.ASK_PICK] ?? '');
	$: modeKey = formatChord($keybindings[Shortcut.CYCLE_MODE] ?? '');
	$: ways = [
		{ value: 'off' as AutoMode, label: $i18n.t('off · only when I tap') },
		{ value: 'finished' as AutoMode, label: $i18n.t('after she finishes') },
		{ value: 'writing' as AutoMode, label: $i18n.t('as she writes') }
	];
	$: wayNow = ways.find((w) => w.value === $autoMode)?.label ?? '';
	$: title = [
		$i18n.t('Petal'),
		offMode && current ? `${current.emoji} ${current.name}`.trim() : '',
		$pickAsked ? $i18n.t('next reply: a pick') : '',
		stream?.on ? `🌊 ${stream.title ?? stream.profile ?? ''}`.trim() : '',
		trailDot ? `🛰️ ${$i18n.t('the trail drifted just now')}` : ''
	]
		.filter(Boolean)
		.join(' · ');

	const pinned = (k: HeartPin, pins: HeartPin[]) => pins.includes(k);

	// ── open · place · close ──
	function portal(node: HTMLElement) {
		document.body.appendChild(node);
		return { destroy: () => node.remove() };
	}
	const replace = () => btn && (place = placeSheet(btn, 320));
	const rows = () => [...(sheet?.querySelectorAll<HTMLElement>('[data-petal-heart-go]') ?? [])];

	const show = async (first: typeof view = 'main') => {
		view = first;
		replace();
		heartOpen.set(me);
		listen();
		void loadPictures();
		await tick();
		rows()[0]?.focus({ preventScroll: true });
	};
	const close = (back = false) => {
		if ($heartOpen === me) heartOpen.set(null);
		unlisten();
		if (back) btn?.focus({ preventScroll: true });
	};
	const toggle = () => (open ? close() : show());
	// 🎀 ROW-TIDY · the ⋯ menu's "choose what lives on the row": the first heart she can see opens on the reply's row
	$: if ($heartAsk) claim($heartAsk);
	const claim = (v: string) => {
		if (!btn || !btn.getClientRects().length) return; // a heart she can't see (a tab behind, a drawer) leaves it
		heartAsk.set(null);
		void show(v === 'row' ? 'row' : 'main');
	};
	$: rowTally = tallyOf($rowPlaces);
	const go = async (v: typeof view) => {
		view = v;
		await tick();
		replace();
		rows()[0]?.focus({ preventScroll: true });
	};

	const onOutside = (e: PointerEvent) => {
		const t = e.target as Node;
		if (sheet?.contains(t) || btn?.contains(t)) return;
		close();
	};
	const onKey = (e: KeyboardEvent) => {
		if (!open) return;
		if (e.key === 'Escape') {
			e.preventDefault();
			e.stopPropagation();
			if (view !== 'main') void go('main');
			else close(true);
			return;
		}
		if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
		if (!sheet?.contains(document.activeElement)) return;
		const all = rows();
		const i = all.indexOf(document.activeElement as HTMLElement);
		e.preventDefault();
		all[(i + (e.key === 'ArrowDown' ? 1 : all.length - 1)) % all.length]?.focus({ preventScroll: true });
	};
	let listening = false;
	function listen() {
		if (listening) return;
		listening = true;
		document.addEventListener('pointerdown', onOutside, true);
		document.addEventListener('keydown', onKey, true);
		window.addEventListener('resize', replace);
		window.visualViewport?.addEventListener('resize', replace);
		window.visualViewport?.addEventListener('scroll', replace);
	}
	function unlisten() {
		if (!listening) return;
		listening = false;
		document.removeEventListener('pointerdown', onOutside, true);
		document.removeEventListener('keydown', onKey, true);
		window.removeEventListener('resize', replace);
		window.visualViewport?.removeEventListener('resize', replace);
		window.visualViewport?.removeEventListener('scroll', replace);
	}
	$: if (!open && listening) unlisten(); // another heart opened
	onDestroy(() => {
		if (clock) clearInterval(clock);
		if ($loungeSheet === chatId) loungeSheet.set(null);
		unlisten();
		if ($heartOpen === me) heartOpen.set(null);
	});

	// ── the controls ──
	const pickMode = (key: string) => {
		keepMode(chatId, key);
		void go('main');
	};
	// 🖼️ A58 · this chat's pictures: keep every one (creative focus), or let them fade by her setting
	let pics: PictureState | null = null;
	let picsFor: string | null = null;
	let picsBusy = false;
	$: savedChat = !!chatId && isSavedChatId(chatId);
	$: if (chatId !== picsFor) {
		picsFor = chatId;
		pics = null;
	}
	const loadPictures = async () => {
		if (!chatId || !isSavedChatId(chatId)) return;
		const at = chatId;
		const got = await loadHands(at); // 🖐️ A59 · one read for the row, the count and her messages' marks
		if (chatId === at && got) pics = got;
	};
	// 🖐️ A59 · the chat's hands, as her messages see them (a tap on a picture or a message updates it)
	$: if (chatId && $hands[chatId]) pics = $hands[chatId];
	$: holds = chatId ? holdsLine($hands[chatId], $i18n.t) : '';
	const togglePictures = async () => {
		if (!chatId || picsBusy) return;
		picsBusy = true;
		const want = !(pics?.keep ?? false);
		const got = await pinPictures(petalToken(), chatId, want);
		picsBusy = false;
		if (got) {
			pics = got;
			void loadHands(chatId); // her messages' marks follow the pin
		} else toast.error($i18n.t('the pin could not be kept'));
	};

	// 😴 A61b · the sleep check on or off from the heart (her window stays as she set it in Settings → 🌸 Petal)
	const setSleep = async (on: boolean) => {
		const rules = { ...sleepRules($settings), on };
		settings.set({ ...$settings, petalSleepCheck: rules } as unknown as typeof $settings);
		await updateUserSettings(petalToken(), { ui: { petalSleepCheck: rules } }).catch(() => null);
	};
	// 🤍 A-ECHO · picks without heartstrings, from the heart (the rest of her pick rules stay as she set them)
	$: picksBare = pickRulesOf($settings).bare;
	const setBare = async (bare: boolean) => {
		const raw = (($settings as Record<string, unknown>)?.petalPick ?? {}) as Record<string, unknown>;
		const rules = { ...raw, bare };
		settings.set({ ...$settings, petalPick: rules } as unknown as typeof $settings);
		await updateUserSettings(petalToken(), { ui: { petalPick: rules } }).catch(() => null);
	};
	const heartEmoji = isHeartMark; // her heart filter, told by its mark (petal-heart)
	// ✂️ A-ECHO · this chat's own off switch for mending at once
	$: mendAll = mendRulesOf($settings);
	$: mendHere = autoMendOn(mendAll, chatId);
	const setMendHere = async (on: boolean) => {
		if (!chatId) return;
		const rules = withChat(mendRulesOf($settings), chatId, on);
		settings.set({ ...$settings, petalMend: rules } as unknown as typeof $settings);
		await updateUserSettings(petalToken(), { ui: { petalMend: rules } }).catch(() => null);
	};
	// ✂️ A-MEND-c · her switch: the quiet ✂️ by every mended reply's name (off: each mend waits in its reply's ⋯)
	$: mendShow = mendAll.show;
	const setMendShow = async (on: boolean) => {
		const rules = withShow(mendRulesOf($settings), on);
		settings.set({ ...$settings, petalMend: rules } as unknown as typeof $settings);
		await updateUserSettings(petalToken(), { ui: { petalMend: rules } }).catch(() => null);
	};
	const setFusion = async (on: boolean) => {
		const rules = { ...fusionRules($settings), on };
		settings.set({ ...$settings, petalFusion: rules } as unknown as typeof $settings);
		await updateUserSettings(petalToken(), { ui: { petalFusion: rules } }).catch(() => null);
	};
	const toTrip = (which: 'trip' | 'vow') => {
		close();
		onTrip(which, btn);
	};
	// 🌊 A41 · her stream: a profile of hers turns it on for this chat only · off here, or Esc
	const openStream = () => {
		void loadLoungeShelf();
		void go('stream');
	};
	const streamOn = async (name: string) => {
		if (!chatId) return;
		await loungeTurnOn(chatId, name);
		void go('main');
	};
	const streamOff = async () => {
		if (chatId && stream?.on) await loungeTurnOff(chatId);
		void go('main');
	};
	const retryShelf = async () => {
		await loadLoungeShelf();
		await tick();
		replace();
	};
	const every = (min: number | undefined) =>
		min === undefined ? '' : min < 1 ? `${Math.round(min * 60)} s` : min < 90 ? `${Math.round(min)} min` : `${Math.round(min / 6) / 10} h`;
	const subOf = (p: LoungeProfile) =>
		p.problems?.length
			? `${$i18n.t('needs a look')} · ${p.problems[0]}`
			: [
					`≈ ${every(p.mean_min)}`,
					p.voice === 'off' ? $i18n.t('text only') : p.voice === 'always' ? $i18n.t('voice, always') : $i18n.t('voice'),
					p.quiet ? `${$i18n.t('quiet')} ${p.quiet}` : ''
				]
					.filter(Boolean)
					.join(' · ');

	const toSettings = () => {
		close();
		showSettings.set('petal');
	};
	// 💅🏻 A-VIBES · the look she wears, in one line (its own view holds the rest)
	$: lookNow = currentLook(vibesOf($settings, $vibeFonts));
	const lookDevice = deviceOf(typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches); // A-VIBES-b
</script>

<button
	type="button"
	bind:this={btn}
	class="phh"
	class:phh-open={open}
	data-petal-heart
	data-petal-heart-dot={dot ? '' : undefined}
	data-petal-heart-trail={trailDot ? '' : undefined}
	{title}
	aria-label={title}
	aria-haspopup="dialog"
	aria-expanded={open}
	on:click|preventDefault={toggle}
>
	<span class="phh-glyph" aria-hidden="true">💗</span>
	{#if dot}<span class="phh-dot" aria-hidden="true"></span>{/if}
</button>

{#if open}
	<div
		use:portal
		bind:this={sheet}
		class="phh-sheet"
		class:phh-phone={place.phone}
		data-petal-heart-sheet={view}
		role="dialog"
		aria-label={$i18n.t('Petal')}
		style="left:{place.left}px; bottom:{place.bottom}px; width:{place.width}px; max-height:{place.maxH}px"
	>
		{#if place.phone}<span class="phh-handle" aria-hidden="true"></span>{/if}

		{#if view === 'main'}
			{#if admin && current}
				<div class="phh-row" data-petal-heart-row="mode">
					<button type="button" class="phh-go" data-petal-heart-go on:click={() => go('mode')}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="mode" /></span>
						<span class="phh-main">
							<span class="phh-name">{current.name}</span>
							<span class="phh-sub">{$i18n.t('the mode')}{!phone && modeKey ? ` · ${modeKey}` : ''}</span>
						</span>
						<span class="phh-more" aria-hidden="true">›</span>
					</button>
					<button type="button" class="phh-pin" class:on={pinned('mode', $heartPins)} data-petal-heart-pin="mode"
						aria-pressed={pinned('mode', $heartPins)} aria-label={$i18n.t('Keep on the bar')} title={$i18n.t('Keep on the bar')}
						on:click={() => togglePin('mode')}><PetalIcon name="pin" className="size-3.5" /></button>
				</div>
			{/if}

			<div class="phh-row" data-petal-heart-row="pick">
				<button type="button" class="phh-go" data-petal-heart-go aria-pressed={$pickAsked} on:click={() => askPick()}>
					<span class="phh-ico" aria-hidden="true"><PetalIcon name="pick" /></span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('next reply: a pick')}</span>
						<span class="phh-sub"
							>{$pickAsked
								? $pickAskWhy
									? `${$i18n.t('Petal asked')}: ${$pickAskWhy}`
									: $i18n.t('on · tap to take it back')
								: $i18n.t('two replies to choose from')}{!phone && pickKey ? ` · ${pickKey}` : ''}</span
						>
					</span>
					<span class="phh-switch" class:on={$pickAsked} aria-hidden="true"></span>
				</button>
				<button type="button" class="phh-pin" class:on={pinned('pick', $heartPins)} data-petal-heart-pin="pick"
					aria-pressed={pinned('pick', $heartPins)} aria-label={$i18n.t('Keep on the bar')} title={$i18n.t('Keep on the bar')}
					on:click={() => togglePin('pick')}><PetalIcon name="pin" className="size-3.5" /></button>
			</div>

			<!-- 🤍 A-ECHO · picks without heartstrings: both replies of a pick go with no pull -->
			<div class="phh-row" data-petal-heart-row="bare">
				<button type="button" class="phh-go" data-petal-heart-go data-petal-picks-bare aria-pressed={picksBare}
					on:click={() => setBare(!picksBare)}>
					<span class="phh-ico" aria-hidden="true"><PetalIcon name="bare" /></span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('picks without heartstrings')}</span>
						<span class="phh-sub">{picksBare ? $i18n.t('picks bare · no pull on either reply') : $i18n.t("picks wear what's on")}</span>
					</span>
					<span class="phh-switch" class:on={picksBare} aria-hidden="true"></span>
				</button>
				<span class="phh-pin-gap" aria-hidden="true"></span>
			</div>

			<div class="phh-row" data-petal-heart-row="ear">
				<button type="button" class="phh-go" data-petal-heart-go on:click={() => go('voice')}>
					<span class="phh-ico" aria-hidden="true"><PetalIcon name="voice" /></span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('her voice')}</span>
						<span class="phh-sub">{wayNow}{phone && $autoMode !== 'off' ? ` · ${inEars ? $i18n.t('earphones in') : $i18n.t('no earphones')}` : ''}</span>
					</span>
					<span class="phh-more" aria-hidden="true">›</span>
				</button>
				{#if phone}
					<button type="button" class="phh-pin" class:on={pinned('ear', $heartPins)} data-petal-heart-pin="ear"
						aria-pressed={pinned('ear', $heartPins)} aria-label={$i18n.t('Keep on the bar')} title={$i18n.t('Keep on the bar')}
						on:click={() => togglePin('ear')}><PetalIcon name="pin" className="size-3.5" /></button>
				{:else}
					<span class="phh-pin-gap" aria-hidden="true"></span>
				{/if}
			</div>

			<!-- 💅🏻 A-VIBES · her looks: the face Petal writes in, its weights, her picture, the whisper, the voice a look carries -->
			<div class="phh-row" data-petal-heart-row="vibes">
				<button type="button" class="phh-go" data-petal-heart-go data-petal-vibes-open on:click={() => go('vibes')}>
					<span class="phh-ico phh-glyph" aria-hidden="true">💅🏻</span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('vibes')}</span>
						<span class="phh-sub">{lookNow.name} · {lookLine(lookNow, lookDevice)}</span>
					</span>
					<span class="phh-more" aria-hidden="true">›</span>
				</button>
				<span class="phh-pin-gap" aria-hidden="true"></span>
			</div>

			{#if trailShown}
				<div class="phh-row" data-petal-heart-row="trail">
					<button type="button" class="phh-go" class:phh-odd={$trailDrifted} data-petal-heart-go data-petal-trail-send="heart"
						data-trail-odd={$trailDrifted ? '' : undefined} disabled={$trailSending} on:click={sendTrailRow}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="trail" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('send the trail')}</span>
							<span class="phh-sub"
								>{$trailSending
									? $i18n.t('on its way to the rig…')
									: $trailDrifted
										? $i18n.t('it drifted from her voice just now')
										: $i18n.t('its flight recorder, to the rig')}</span
							>
						</span>
					</button>
					<button type="button" class="phh-pin" class:on={pinned('trail', $heartPins)} data-petal-heart-pin="trail"
						aria-pressed={pinned('trail', $heartPins)} aria-label={$i18n.t('Keep on the bar')} title={$i18n.t('Keep on the bar')}
						on:click={() => togglePin('trail')}><PetalIcon name="pin" className="size-3.5" /></button>
				</div>
			{/if}

			{#if admin}
				<div class="phh-row" data-petal-heart-row="stream">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={!!stream?.on} on:click={openStream}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="stream" /></span>
						<span class="phh-main">
							<span class="phh-name"
								>{stream?.on ? `${stream.title ?? stream.profile ?? ''}`.trim() : $i18n.t('her stream')}</span
							>
							<span class="phh-sub"
								>{stream?.on
									? $i18n.t('she speaks on her own here')
									: chatId
										? $i18n.t('off in this chat')
										: $i18n.t('opens once this chat exists')}</span
							>
						</span>
						<span class="phh-more" aria-hidden="true">›</span>
					</button>
					<span class="phh-pin-gap" aria-hidden="true"></span>
				</div>
			{/if}

			{#if admin && trip}
				<div class="phh-row" data-petal-heart-row="trip">
					<button type="button" class="phh-go" data-petal-heart-go on:click={() => toTrip('trip')}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="trip" /></span>
						<span class="phh-main">
							<span class="phh-name">{trip.text}</span>
							<span class="phh-sub">{$i18n.t('what I’m on')}</span>
						</span>
						<span class="phh-more" aria-hidden="true">›</span>
					</button>
					<button type="button" class="phh-pin" class:on={pinned('trip', $heartPins)} data-petal-heart-pin="trip"
						aria-pressed={pinned('trip', $heartPins)} aria-label={$i18n.t('Keep on the bar')} title={$i18n.t('Keep on the bar')}
						on:click={() => togglePin('trip')}><PetalIcon name="pin" className="size-3.5" /></button>
				</div>
				{#if vow}
					<div class="phh-row" data-petal-heart-row="vow">
						<button type="button" class="phh-go" data-petal-heart-go on:click={() => toTrip('vow')}>
							<span class="phh-ico" aria-hidden="true"><PetalIcon name="vow" /></span>
							<span class="phh-main">
								<span class="phh-name">{vow.text}</span>
								<span class="phh-sub">{$i18n.t('my vow')}</span>
							</span>
							<span class="phh-more" aria-hidden="true">›</span>
						</button>
						<span class="phh-pin-gap" aria-hidden="true"></span>
					</div>
				{/if}
			{/if}

			<div class="phh-row" data-petal-heart-row="fusion">
				<button type="button" class="phh-go" data-petal-heart-go aria-pressed={fusionOn} on:click={() => setFusion(!fusionOn)}>
					<span class="phh-ico" aria-hidden="true"><PetalIcon name="fusion" /></span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('the fusion check')}</span>
						<span class="phh-sub">{fusionOn ? $i18n.t('asks now and then, under a reply') : $i18n.t('off')}</span>
					</span>
					<span class="phh-switch" class:on={fusionOn} aria-hidden="true"></span>
				</button>
				<span class="phh-pin-gap" aria-hidden="true"></span>
			</div>

			{#if admin}
				<!-- 😴 A61b · the sleep check: a heart row, nothing in the bar -->
				<div class="phh-row" data-petal-heart-row="sleep">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={sleepOn} on:click={() => setSleep(!sleepOn)}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="sleep" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('the sleep check')}</span>
							<span class="phh-sub">{sleepOn ? $i18n.t('asks when the watcher thinks you sleep') : $i18n.t('off')}</span>
						</span>
						<span class="phh-switch" class:on={sleepOn} aria-hidden="true"></span>
					</button>
					<span class="phh-pin-gap" aria-hidden="true"></span>
				</div>
			{/if}

			{#if savedChat}
				<!-- 🖐️ A59 · what Petal holds now (messages · pictures · rough tokens): a quiet count, a tap reads it again -->
				<div class="phh-row" data-petal-heart-row="holds">
					<button type="button" class="phh-go" data-petal-heart-go data-petal-holds on:click={() => loadHands(chatId)}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="holds" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('what she holds')}</span>
							<span class="phh-sub phh-sub-wrap" data-petal-holds-line>{holds}</span>
						</span>
					</button>
					<span class="phh-pin-gap" aria-hidden="true"></span>
				</div>
				<!-- 🖼️ A58 · every picture of this chat stays (no bar button: the heart holds it) -->
				<div class="phh-row" data-petal-heart-row="pictures">
					<button type="button" class="phh-go" data-petal-heart-go data-petal-pictures-keep aria-pressed={!!pics?.keep}
						disabled={picsBusy} on:click={togglePictures}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="pictures" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('keep every picture')}</span>
							<span class="phh-sub" data-petal-pictures-line>{pictureLine(pics, $i18n.t)}</span>
						</span>
						<span class="phh-switch" class:on={!!pics?.keep} aria-hidden="true"></span>
					</button>
					<span class="phh-pin-gap" aria-hidden="true"></span>
				</div>
			{/if}

			{#each filters as f (f.id)}
				<div class="phh-row" data-petal-heart-row="filter:{f.id}">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={f.on} on:click={() => onFilter(f.id, 'toggle')}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name={heartEmoji(f.emoji) ? 'heart' : 'filter'} /></span>
						<span class="phh-main">
							<span class="phh-name">{f.name}</span>
							<span class="phh-sub" data-petal-heart-filter-line
								>{f.on ? $i18n.t('on in this chat') : $i18n.t('off in this chat')}{picksBare && heartEmoji(f.emoji)
									? ` · ${$i18n.t('picks bare')}`
									: ''}</span
							>
						</span>
						<span class="phh-switch" class:on={f.on} aria-hidden="true"></span>
					</button>
					{#if f.valves}
						<button type="button" class="phh-pin phh-knob" data-petal-heart-go data-petal-heart-valves={f.id}
							aria-label={$i18n.t('its sliders')} title={$i18n.t('its sliders')} on:click={() => (close(), onFilter(f.id, 'valves'))}>⋯</button>
					{/if}
					<button type="button" class="phh-pin" class:on={pinned(`filter:${f.id}`, $heartPins)} data-petal-heart-pin="filter:{f.id}"
						aria-pressed={pinned(`filter:${f.id}`, $heartPins)} aria-label={$i18n.t('Keep on the bar')} title={$i18n.t('Keep on the bar')}
						on:click={() => togglePin(`filter:${f.id}`)}><PetalIcon name="pin" className="size-3.5" /></button>
				</div>
			{/each}

			{#if savedChat && mendAll.auto}
				<!-- ✂️ A-ECHO · mend at once, this chat's own switch -->
				<div class="phh-row" data-petal-heart-row="mend">
					<button type="button" class="phh-go" data-petal-heart-go data-petal-mend-here aria-pressed={mendHere}
						on:click={() => setMendHere(!mendHere)}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="mend" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('mend broken marks at once')}</span>
							<span class="phh-sub">{mendHere ? $i18n.t('on in this chat') : $i18n.t('off in this chat')}</span>
						</span>
						<span class="phh-switch" class:on={mendHere} aria-hidden="true"></span>
					</button>
					<span class="phh-pin-gap" aria-hidden="true"></span>
				</div>
			{/if}

			<!-- ✂️ A-MEND-c · show mends in the chat: off, each mend waits in its reply's ⋯ (her setting, every chat) -->
			<div class="phh-row" data-petal-heart-row="mend-show">
				<button type="button" class="phh-go" data-petal-heart-go data-petal-mend-show aria-pressed={mendShow}
					on:click={() => setMendShow(!mendShow)}>
					<span class="phh-ico" aria-hidden="true"><PetalIcon name="mend" /></span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('show mends in the chat')}</span>
						<span class="phh-sub" data-petal-mend-show-line
							>{mendShow ? $i18n.t('a quiet mark by each mended reply’s name') : $i18n.t('kept in each reply’s ⋯')}</span
						>
					</span>
					<span class="phh-switch" class:on={mendShow} aria-hidden="true"></span>
				</button>
				<span class="phh-pin-gap" aria-hidden="true"></span>
			</div>

			<!-- 🎀 ROW-TIDY · which actions live on a reply's row, which wait in its ⋯ (this device) -->
			<div class="phh-row" data-petal-heart-row="row">
				<button type="button" class="phh-go" data-petal-heart-go on:click={() => go('row')}>
					<span class="phh-ico" aria-hidden="true"><PetalIcon name="row" /></span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t("the reply's row")}</span>
						<span class="phh-sub">{rowTally.row} {$i18n.t('on the row')} · {rowTally.more} {$i18n.t('in ⋯')}</span>
					</span>
					<span class="phh-more" aria-hidden="true">›</span>
				</button>
			</div>

			<button type="button" class="phh-foot" data-petal-heart-go on:click={toSettings}>
				{$i18n.t('more in Settings → Petal')} · {$i18n.t('a pin keeps two on the bar')}
			</button>
		{:else if view === 'row'}
			<button type="button" class="phh-back" data-petal-heart-go on:click={() => go('main')}>‹ {$i18n.t("the reply's row")}</button>
			<div class="phh-note">{$i18n.t('a tap moves it: ✓ on the row, ⋯ in the menu at its end · kept on this device')}</div>
			{#each ROW_ACTS as a (a.id)}
				{@const here = placeOf(a.id, $rowPlaces) === 'row'}
				<div class="phh-row" data-petal-heart-row="row:{a.id}">
					<button type="button" class="phh-go" data-petal-heart-go data-petal-row-place={a.id} aria-pressed={here}
						on:click={() => togglePlace(a.id)}>
						<span class="phh-ico" aria-hidden="true"><PetalActIcon id={a.id} /></span>
						<span class="phh-main"><span class="phh-name">{$i18n.t(a.name)}</span></span>
						<span class="phh-check" aria-hidden="true">{here ? '✓' : '⋯'}</span>
					</button>
				</div>
			{/each}
			<button type="button" class="phh-foot" data-petal-heart-go data-petal-row-reset on:click={resetPlaces}>
				{$i18n.t('back to how it began')}
			</button>
		{:else if view === 'mode'}
			<button type="button" class="phh-back" data-petal-heart-go on:click={() => go('main')}>‹ {$i18n.t('the mode')}</button>
			{#each $modes as m (m.key)}
				<div class="phh-row" data-petal-heart-row="mode:{m.key}">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={current?.key === m.key} on:click={() => pickMode(m.key)}>
						<span class="phh-ico" aria-hidden="true">·</span>
						<span class="phh-main"><span class="phh-name">{m.name}</span>
							{#if lead?.key === m.key}<span class="phh-sub">{$i18n.t('where a chat begins')}</span>{/if}</span>
						<span class="phh-check" aria-hidden="true">{current?.key === m.key ? '✓' : ''}</span>
					</button>
				</div>
			{/each}
		{:else if view === 'stream'}
			<button type="button" class="phh-back" data-petal-heart-go on:click={() => go('main')}>‹ {$i18n.t('her stream')}</button>
			<div class="phh-row" data-petal-heart-row="stream:off">
				<button type="button" class="phh-go" data-petal-heart-go aria-pressed={!stream?.on} on:click={streamOff}>
					<span class="phh-ico" aria-hidden="true">·</span>
					<span class="phh-main">
						<span class="phh-name">{$i18n.t('off')}</span>
						<span class="phh-sub">{$i18n.t('she speaks when you write')}</span>
					</span>
					<span class="phh-check" aria-hidden="true">{!stream?.on ? '✓' : ''}</span>
				</button>
			</div>
			{#if line}
				<div class="phh-note phh-status" data-petal-lounge-status={line.kind}>{lineOf(line, nowS)}</div>
			{/if}
			{#if shelfError}
				<div class="phh-row" data-petal-heart-row="stream:retry">
					<button type="button" class="phh-go" data-petal-heart-go on:click={retryShelf}>
						<span class="phh-ico" aria-hidden="true">↻</span>
						<span class="phh-main">
							<span class="phh-name" data-petal-lounge-error>{shelfError}</span>
							<span class="phh-sub">{$i18n.t('try again')}</span>
						</span>
					</button>
				</div>
			{:else if shelf === null}
				<div class="phh-note">{$i18n.t('reading your folder…')}</div>
			{/if}
			{#each shelf?.profiles ?? [] as p (p.name)}
				<div class="phh-row" data-petal-heart-row="stream:{p.name}">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={stream?.profile === p.name}
						disabled={!chatId || !p.ok} on:click={() => streamOn(p.name)}>
						<span class="phh-ico" aria-hidden="true">·</span>
						<span class="phh-main">
							<span class="phh-name">{p.title}</span>
							<span class="phh-sub">{subOf(p)}</span>
						</span>
						<span class="phh-check" aria-hidden="true">{stream?.profile === p.name ? '✓' : ''}</span>
					</button>
				</div>
			{/each}
			{#if shelf}
				<div class="phh-note" data-petal-lounge-folder>
					{shelf.profiles.length ? '' : `${$i18n.t('your folder holds no profile yet')} · `}{shelf.folder}{shelf.asleep
						? ` · ${shelf.asleep} ${$i18n.t('asleep')} (enabled: false)`
						: ''}{shelf.profiles.some((p) => p.ignored?.length) ? ` · ${$i18n.t('place and turns are read no more: she reads the whole chat, your words ride in the floor note')}` : ''} · {$i18n.t('Esc turns it off')}
				</div>
				<div class="phh-row" data-petal-heart-row="stream:knobs">
					<button type="button" class="phh-go" data-petal-heart-go on:click={openKnobs}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="book" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('the knobs')}</span>
							<span class="phh-sub">{$i18n.t('what a profile can say')}</span>
						</span>
						<span class="phh-more" aria-hidden="true">›</span>
					</button>
				</div>
			{/if}
		{:else if view === 'vibes'}
			<button type="button" class="phh-back" data-petal-heart-go on:click={() => go('main')}>‹ {$i18n.t('vibes')}</button>
			<PetalVibes phone={place.phone} onSize={replace} />
		{:else if view === 'knobs'}
			<button type="button" class="phh-back" data-petal-heart-go on:click={() => go('stream')}>‹ {$i18n.t('the knobs')}</button>
			<pre class="phh-knobs" data-petal-lounge-knobs>{knobs ?? $i18n.t('reading…')}</pre>
		{:else}
			<button type="button" class="phh-back" data-petal-heart-go on:click={() => go('main')}>‹ {$i18n.t('her voice')}</button>
			{#each ways as w (w.value)}
				<div class="phh-row" data-petal-heart-row="voice:{w.value}">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={$autoMode === w.value} on:click={() => setAutoMode(w.value)}>
						<span class="phh-main"><span class="phh-name">{w.label}</span></span>
						<span class="phh-check" aria-hidden="true">{$autoMode === w.value ? '✓' : ''}</span>
					</button>
				</div>
			{/each}
			{#if phone && $autoMode !== 'off'}
				<div class="phh-row" data-petal-heart-row="voice:ear">
					<button type="button" class="phh-go" data-petal-heart-go aria-pressed={inEars} disabled={routed} on:click={() => setEarphones(!$earphones)}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="earphones" className="size-3.5" /></span>
						<span class="phh-main">
							<span class="phh-name">{$i18n.t('earphones in')}</span>
							<span class="phh-sub">{routed ? $i18n.t('the rig says so') : $i18n.t('remembered on this phone')}</span>
						</span>
						<span class="phh-switch" class:on={inEars} aria-hidden="true"></span>
					</button>
				</div>
			{/if}
			{#if speaking}
				<div class="phh-row" data-petal-heart-row="voice:stop">
					<button type="button" class="phh-go" data-petal-heart-go on:click={() => (stopAllVoice('her stop (the heart)'), close())}>
						<span class="phh-ico" aria-hidden="true"><PetalIcon name="stop" /></span>
						<span class="phh-main"><span class="phh-name">{$i18n.t('Stop her voice')}</span></span>
					</button>
				</div>
			{/if}
		{/if}
	</div>
{/if}

<style>
	/* the cherry's size and manners: one size in every state, so opening it never moves anything beside it */
	.phh {
		position: relative;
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
		touch-action: manipulation;
		transition:
			border-color 140ms,
			background-color 140ms;
	}
	.phh:hover,
	.phh-open {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.4);
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.1);
	}
	.phh:focus-visible {
		outline: 2px solid oklch(0.711 0.214 var(--p-h-accent, 352) / 0.7);
		outline-offset: 2px;
	}
	/* 🎀 A-KEEP · her 💗 on the bar, as she chose it (A-SKIN: the rows inside went back to their calm pictures · A-VIBES-e:
	   but vibes, which wears its 💅🏻 again by her word) */
	.phh-glyph {
		font-family: var(--font-emoji, 'SamsungColorEmoji'), sans-serif;
		font-size: 0.98rem;
		line-height: 1;
	}
	/* the quiet state: a still dot, never a pulse */
	.phh-dot {
		position: absolute;
		top: 0.2rem;
		right: 0.2rem;
		width: 0.36rem;
		height: 0.36rem;
		border-radius: 999px;
		background: oklch(0.78 0.16 var(--p-h-accent, 352));
		box-shadow: 0 0 0 1.5px var(--obsidian, #15111b);
	}

	.phh-sheet {
		position: fixed;
		z-index: 9999;
		display: flex;
		flex-direction: column;
		gap: 0.15rem;
		overflow-y: auto;
		overscroll-behavior: contain;
		padding: 0.45rem;
		border-radius: var(--radius, 14px);
		/* A-SKIN · the menus' own frame: their ground, in the resting hairline */
		border: 1px solid transparent;
		background:
			linear-gradient(var(--petal-menu, #15111b), var(--petal-menu, #15111b)) padding-box,
			var(--grad-hairline-rest, linear-gradient(#2a2433, #2a2433)) border-box;
		box-shadow: 0 24px 60px -20px #000;
		color: var(--mist, #cfc3cc);
		font-size: 0.8rem;
		animation: phh-in 160ms cubic-bezier(0.2, 0.8, 0.2, 1) 1;
	}
	.phh-phone {
		padding: 0.35rem 0.5rem 0.6rem;
		font-size: 0.9rem;
		border-radius: 18px;
	}
	@keyframes phh-in {
		from {
			opacity: 0;
			transform: translateY(6px);
		}
		to {
			opacity: 1;
			transform: none;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.phh-sheet {
			animation: none;
		}
	}
	.phh-handle {
		align-self: center;
		width: 2.2rem;
		height: 0.22rem;
		margin: 0.15rem 0 0.35rem;
		border-radius: 999px;
		background: var(--edge-soft, #2a2433);
	}

	.phh-row {
		display: flex;
		align-items: stretch;
		gap: 0.2rem;
	}
	.phh-go,
	.phh-back,
	.phh-foot {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		flex: 1;
		min-width: 0;
		min-height: 2.5rem;
		padding: 0.35rem 0.55rem;
		border-radius: 10px;
		border: 1px solid transparent;
		background: transparent;
		color: inherit;
		text-align: left;
		transition:
			background-color 120ms,
			border-color 120ms;
	}
	.phh-phone .phh-go,
	.phh-phone .phh-back,
	.phh-phone .phh-foot {
		min-height: 2.75rem; /* 44 px: a thumb's reach */
	}
	.phh-go:hover,
	.phh-go:focus-visible,
	.phh-back:hover,
	.phh-back:focus-visible,
	.phh-foot:hover,
	.phh-foot:focus-visible {
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.08);
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.22);
		outline: none;
	}
	/* what is on: its words in true white, its picture in her pink (words stay white, pink is for light and pictures) */
	.phh-go[aria-pressed='true'] .phh-name {
		color: var(--petal-white, #fff);
	}
	.phh-go[aria-pressed='true'] .phh-ico {
		color: oklch(0.8 0.14 var(--p-h-accent, 352));
		opacity: 1;
	}
	.phh-go:disabled {
		opacity: 0.6;
	}
	/* 🛰️ A57 · the trail drifted since her voice began: its row wears A55's pink edge (still, never a pulse) */
	.phh-go.phh-odd {
		border-color: oklch(0.72 0.19 var(--p-h-accent, 352) / 0.7);
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.1);
	}
	.phh-go.phh-odd .phh-sub {
		color: var(--petal-white, #fff);
		opacity: 0.9;
	}
	.phh-ico {
		width: 1.4rem;
		flex-shrink: 0;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		opacity: 0.85;
	}
	.phh-main {
		display: flex;
		flex-direction: column;
		min-width: 0;
		flex: 1;
	}
	.phh-name {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.phh-sub {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		font-size: 0.82em;
		opacity: 0.6;
	}
	/* 🖐️ A59 · the count may take a second line on a phone: every number of it read, none cut */
	.phh-sub.phh-sub-wrap {
		white-space: normal;
		overflow-wrap: anywhere;
	}
	.phh-more,
	.phh-check {
		flex-shrink: 0;
		opacity: 0.55;
		min-width: 0.8rem;
		text-align: right;
	}
	.phh-check {
		opacity: 0.9;
		color: oklch(0.8 0.14 var(--p-h-accent, 352));
	}
	/* a switch drawn with borders and colour alone: it changes on a tap, never on a timer */
	.phh-switch {
		flex-shrink: 0;
		position: relative;
		width: 1.9rem;
		height: 1.05rem;
		border-radius: 999px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: oklch(0 0 0 / 0.25);
		transition:
			background-color 140ms,
			border-color 140ms;
	}
	.phh-switch::after {
		content: '';
		position: absolute;
		top: 0.12rem;
		left: 0.14rem;
		width: 0.7rem;
		height: 0.7rem;
		border-radius: 999px;
		background: var(--mist, #cfc3cc);
		opacity: 0.6;
		transition: transform 140ms;
	}
	.phh-switch.on {
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.45);
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.6);
	}
	.phh-switch.on::after {
		transform: translateX(0.82rem);
		opacity: 1;
	}
	@media (prefers-reduced-motion: reduce) {
		.phh-switch::after {
			transition: none;
		}
	}
	.phh-pin,
	.phh-pin-gap {
		flex-shrink: 0;
		width: 2.25rem;
	}
	.phh-pin {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		border-radius: 10px;
		border: 1px solid transparent;
		background: transparent;
		font-size: 0.85em;
		filter: grayscale(1);
		opacity: 0.35;
		transition:
			opacity 120ms,
			filter 120ms;
	}
	.phh-phone .phh-pin,
	.phh-phone .phh-pin-gap {
		width: 2.75rem;
	}
	.phh-pin:hover,
	.phh-pin:focus-visible {
		opacity: 0.7;
		outline: none;
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.22);
	}
	.phh-pin.on {
		filter: none;
		opacity: 1;
		color: oklch(0.8 0.14 var(--p-h-accent, 352));
	}
	.phh-knob {
		filter: none;
		opacity: 0.7;
		font-size: 1.1em;
	}
	.phh-back {
		flex: none;
		opacity: 0.75;
		font-size: 0.92em;
	}
	.phh-knobs {
		margin: 0;
		padding: 0.4rem 0.55rem 0.6rem;
		font-size: 0.72em;
		line-height: 1.45;
		white-space: pre-wrap;
		overflow-wrap: anywhere;
		opacity: 0.85;
	}
	.phh-status {
		opacity: 0.8;
	}
	.phh-note {
		padding: 0.35rem 0.55rem 0.15rem;
		font-size: 0.74em;
		line-height: 1.35;
		opacity: 0.5;
		overflow-wrap: anywhere;
	}
	.phh-foot {
		flex: none;
		justify-content: center;
		margin-top: 0.15rem;
		font-size: 0.78em;
		opacity: 0.5;
	}
</style>
