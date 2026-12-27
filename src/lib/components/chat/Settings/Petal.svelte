<script lang="ts">
	import { petalAuth, petalSignedIn, petalToken } from '$lib/utils/petal-auth'; // 🌸 0.14 · cookie sessions
	// 🌸 Petal (slice A29) · her rhythm for picks: some turns ask her to pick between two replies, so Petal
	// grows from real use. off by default; saved in her settings (synced with every device she signs in on).
	// A30 · arms: 1 in her N picks differ only in pull. the pull is chosen from her shelf, read at runtime (the
	// fork names no blend and no string); the server draws the side. A30b · the strength is found, not drawn:
	// the search's interval, centre and phase show here. the selects are the app's own menu (PetalSelect).
	// A30d · how a pick's two replies arrive (every pick, arm or plain): twin (default) · together · live
	// A33 · how her words type in (hush's whispers, her thank-you, the toasts' words): natural (default) · slow ·
	// quick · at once, mirrored on each device for the static scripts (utils/petal-type.ts)
	// A34 · the fusion check (utils/petal-fusion.ts): on by default, 1 in 5 finished replies at first, calming to 1 in
	// 25 as her moons accumulate; her two numbers ride with each ask, and the line below shows where it stands now
	// A37 · her voice plays on its own (utils/petal-autoplay.ts): off · after she finishes · as she writes (default),
	// chosen per device (this browser only); on the phone only with earphones (🎧 by the mic, or the rig's route)
	// A48 · her voice's diary + her controls: a door to /petal/voice (the keeper's)
	// A53 · 📜 titles: Petal names her chats as they grow (utils/petal-titles.ts); her rhythm here, her ask (the md
	// the rig reads, hers wins) in a big field with a full editor, the keeper's only
	// A54 · 💗 the slider comes home (utils/petal-homecoming.ts): after a pause with nothing of hers in OWUI, her 💗
	// slider goes back to 0 by itself; her switch and how long a pause is here, and a line saying what it watches
	// A-ECHO · 🍒 picks without heartstrings (on by default: both replies of a pick go with no pull) · ✂️ mend at once
	// (utils/petal-mend-auto.ts: on by default, each chat's off switch lives in the 💗)
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';

	import { getPulls, type ShelfPulls, type ShelfSearch } from '$lib/apis/petal-shelf';
	import { models as allModels, settings, showSettings, user } from '$lib/stores';
	import { goto } from '$app/navigation'; // 🎙️ A48 · her voice's diary
	import { formatChord, keybindings, Shortcut } from '$lib/shortcuts';
	import { loadModes, modes } from '$lib/utils/petal-mode';
	import { PICK_DEFAULTS, rulesOf, type PickRules } from '$lib/utils/petal-pick';
	import { mendRulesOf, type MendRules } from '$lib/utils/petal-mend-auto'; // ✂️ A-ECHO
	import { arrivalOf } from '$lib/utils/petal-twin';
	import { speedOf, type TypeSpeed } from '$lib/utils/petal-type';
	import {
		fusionRate,
		fusionRules,
		readLine,
		type FusionRate,
		type FusionRules
	} from '$lib/utils/petal-fusion';
	import { AFTER_CHOICES, picturesPrefs, type PicturesPrefs } from '$lib/utils/petal-pictures'; // 🖼️ A58
	import { dialLines, dialsLine, hushDials, type HushDials } from '$lib/utils/petal-hush-dials'; // 🤫 A-HUSH-b · the hush card
	import { WINDOW_RANGE, sleepRules, sleepStatus, type SleepRules, type SleepStatus } from '$lib/utils/petal-sleep'; // 😴 A61b
	import { KEEP_RANGE, keepDaysOf, pruneReplay, replayStatus, sizeWords, tallyWords, type ReplayStatus } from '$lib/utils/petal-replay'; // 🔁 A62 (+ A62c's tally)
	import Switch from '$lib/components/common/Switch.svelte';
	import ValveText from '$lib/components/common/Valves/ValveText.svelte';
	import { getTitleAsk, letGoTitleAsk, putTitleAsk, type TitleAsk } from '$lib/apis/petal-titles';
	import { GAP_CHOICES, TURN_CHOICES, titlesOf, type TitleRules } from '$lib/utils/petal-titles';
	import { getHomecoming, type HomecomingStatus } from '$lib/apis/petal-homecoming';
	import { AWAY_CHOICES, awayLabel, homecomingOf, type HomecomingRules } from '$lib/utils/petal-homecoming';
	import {
		audioRoute,
		autoMode,
		cuesOf,
		earphones,
		followRoute,
		isPhone,
		modeOf,
		setAutoMode,
		setEarphones,
		setFollowRoute
	} from '$lib/utils/petal-autoplay';
	import { setTrailChip, trailChip } from '$lib/utils/petal-voice'; // 🛰️ A55 · the trail's send (A57: under the heart, on the bar where she pins it)

	import PetalSelect from './PetalSelect.svelte';
	import UserSettingRow from './UserSettingRow.svelte';
	import UserSettingSection from './UserSettingSection.svelte';

	const i18n: Writable<any> = getContext('i18n');

	export let saveSettings: (updated: Record<string, unknown>) => Promise<void>;

	let rules: PickRules = { ...PICK_DEFAULTS, ...rulesOf($settings) };
	$: chord = formatChord($keybindings[Shortcut.ASK_PICK] ?? '');

	const save = () => {
		rules = rulesOf({ petalPick: rules }); // kept inside its ranges before it leaves
		saveSettings({ petalPick: rules });
	};
	// ✂️ A-ECHO · mend at once: her switch (each chat's own off switch lives in the 💗, kept in the same setting)
	let mendRules: MendRules = mendRulesOf($settings);
	const saveMend = () => {
		mendRules = mendRulesOf({ petalMend: { ...mendRulesOf($settings), auto: mendRules.auto } });
		saveSettings({ petalMend: mendRules });
	};
	// 🍒 A30 · arms: her shelf's pulls (names from the shelf, at runtime) · A30b: each one's strength search
	let shelf: ShelfPulls | null = null;
	let shelfErr = '';
	const loadShelf = async () => {
		try {
			shelf = await getPulls(petalToken());
			shelfErr = '';
		} catch (e) {
			shelf = null;
			shelfErr = String((e as Error)?.message ?? e);
		}
	};
	$: keeper = $user?.role === 'admin'; // her shelf is the keeper's
	$: ready = (shelf?.pulls ?? []).filter((p) => p.ready);
	$: waiting = (shelf?.pulls ?? []).filter((p) => !p.ready);
	$: offered = (shelf?.pulls ?? []).some((p) => p.ready && p.id === rules.arms.pull);
	$: chosenPull = (shelf?.pulls ?? []).find((p) => p.ready && p.id === rules.arms.pull) ?? null;
	// the search for her pull, or where it will start: [0, cap], its centre halfway (cap: 0.5, or the card's end)
	const capOf = (p: ShelfPulls['pulls'][number] | null) =>
		p?.kind === 'string' && p.range ? Math.min(0.5, Math.max(...p.range.map((x) => Math.abs(x)))) : 0.5;
	$: search = ((): (ShelfSearch & { fresh?: boolean }) | null => {
		if (!chosenPull) return null;
		const found = shelf?.search?.[`${chosenPull.kind}:${chosenPull.id}`];
		if (found) return found;
		const cap = capOf(chosenPull);
		return { cap, lo: 0, hi: cap, centre: cap / 2, width: cap, phase: 'searching', steps: 0, reopens: 0, fresh: true };
	})();
	const n2 = (x: number) => x.toFixed(2);
	const phaseWord = (p: ShelfSearch['phase']) =>
		p === 'stable' ? $i18n.t('stable') : p === 'narrowing' ? $i18n.t('narrowing') : $i18n.t('searching');
	// the pull's options, grouped: none · blends · ♡ strings · still waiting (seen, never chosen)
	$: pullGroups = [
		{
			items: [
				{ value: '', label: $i18n.t('none · no arms') },
				...(rules.arms.pull && !offered
					? [{ value: rules.arms.pull, label: `${rules.arms.pull} · ${$i18n.t('not on the shelf now')}` }]
					: [])
			]
		},
		{
			label: $i18n.t('blends'),
			items: ready.filter((p) => p.kind === 'blend').map((p) => ({ value: p.id, label: p.name }))
		},
		{
			label: $i18n.t('♡ strings'),
			items: ready.filter((p) => p.kind === 'string').map((p) => ({ value: p.id, label: p.name }))
		},
		{
			label: $i18n.t('still waiting'),
			items: waiting.map((p) => ({ value: p.id, label: p.name, disabled: true }))
		}
	].filter((g) => g.items.length);
	$: rhythmGroups = [
		{
			items: [
				{ value: 'every', label: $i18n.t('every Nth turn') },
				{ value: 'share', label: $i18n.t('a share of turns') }
			]
		}
	];
	// A30d · how they arrive: the same for every pick, so a plain one never tells an arm apart
	$: arriveGroups = [
		{
			items: [
				{ value: 'twin', label: $i18n.t('twin · typing together') },
				{ value: 'together', label: $i18n.t('together · once both are written') },
				{ value: 'live', label: $i18n.t('live · as each arrives') }
			]
		}
	];
	// A33 · her words, typed in as they appear: how quickly
	let typing: TypeSpeed = speedOf($settings);
	// A37 · how her voice comes without a click (this device only)
	const phone = isPhone();
	$: autoGroups = [
		{
			items: [
				{ value: 'off', label: $i18n.t('off · only when I tap') },
				{ value: 'finished', label: $i18n.t('after she finishes') },
				{ value: 'writing', label: $i18n.t('as she writes · sentence by sentence') }
			]
		}
	];
	$: routeSays =
		$audioRoute === 'earphones'
			? $i18n.t('The rig says: earphones')
			: $audioRoute === 'speaker'
				? $i18n.t('The rig says: speaker')
				: $i18n.t('The rig doesn’t know yet: the earphones chip decides');

	$: typingGroups = [
		{
			items: [
				{ value: 'natural', label: $i18n.t('natural · paced to each line') },
				{ value: 'slow', label: $i18n.t('slow · savoured') },
				{ value: 'quick', label: $i18n.t('quick') },
				{ value: 'instant', label: $i18n.t('at once · nothing types') }
			]
		}
	];
	// 🖼️ A58 · A59 · pictures in long chats: pictures fade after her reply (on by default), art chats may start pinned
	let pics: PicturesPrefs = picturesPrefs($settings);
	const savePics = () => {
		pics = picturesPrefs({ petalPictures: { ...pics, v: 2 } }); // kept inside its ranges before it leaves
		saveSettings({ petalPictures: pics });
	};
	$: afterGroups = [{ items: choices(AFTER_CHOICES, pics.after) }];
	// 🖼️ A-PICS-b · what a faded picture becomes: her note (the default, as before) · nothing at all
	$: becomesGroups = [
		{
			items: [
				{ value: 'note', label: $i18n.t('her note (the default)') },
				{ value: 'nothing', label: $i18n.t('nothing') }
			]
		}
	];
	// 🎨 A59 · her cards and her modes an art chat may start on
	$: artCards = ($allModels ?? []).filter((m: any) => m?.id && !m?.info?.meta?.hidden).map((m: any) => ({ id: String(m.id), name: String(m.name ?? m.id) }));
	const toggleIn = (list: string[], v: string) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);

	// A34 · the fusion check: her two numbers, and where its rate stands now (numbers only, from the rig)
	let fusion: FusionRules = fusionRules($settings);
	let fusionNow: FusionRate | null = null;
	const loadFusionNow = async () => (fusionNow = await fusionRate(petalToken(), fusion));
	const saveFusion = () => {
		fusion = fusionRules({ petalFusion: fusion }); // kept inside its ranges before it leaves
		saveSettings({ petalFusion: fusion });
		void loadFusionNow();
	};
	// her own number stays a choice even when it isn't one of the usual ones (set elsewhere, another device) · the
	// pictures' count keeps its menu (A58); the moon's two numbers are freeform since A61
	const choices = (usual: number[], hers: number, from = 1) =>
		[...new Set([...usual, hers])]
			.filter((n) => n >= from)
			.sort((a, b) => a - b)
			.map((n) => ({ value: String(n), label: `${n}` }));
	// A61 · her numbers are freeform: a typed value becomes a whole number held inside its range (1 to 100 at
	// first, 1 to 500 calming, and a floor never below the start); an empty or unreadable field keeps the number it
	// had. the field then shows what was kept
	const wholeIn = (raw: string, had: number, lo: number, hi: number) => {
		const n = Math.round(Number(raw));
		return String(raw).trim() === '' || !Number.isFinite(n) ? had : Math.min(hi, Math.max(lo, n));
	};
	// 😴 A61b · the sleep check: on or off, and her window in minutes (empty: the watcher's own), numbers from the rig
	let sleep: SleepRules = sleepRules($settings);
	let sleepNow: SleepStatus | null = null;
	const loadSleepNow = async () => (sleepNow = keeper ? await sleepStatus(petalToken()) : null);
	const saveSleep = () => {
		sleep = sleepRules({ petalSleepCheck: sleep });
		saveSettings({ petalSleepCheck: sleep });
		void loadSleepNow();
	};
	const sleepLine = (r: SleepStatus) => {
		const c = r.counts ?? {};
		const watcher = r.watcher?.why
			? `${$i18n.t('the watcher')}: ${r.watcher.why}`
			: r.watcher?.guess
				? `${$i18n.t('its latest guess')}: ${r.watcher.guess.said} · ${Math.round((r.watcher.guess.p ?? 0) * 100)} %`
				: $i18n.t('no guess yet');
		return [
			watcher,
			`${c.asked ?? 0} ${$i18n.t('asked')} · ${c.right ?? 0} ${$i18n.t('right')} · ${c.wrong ?? 0} ${$i18n.t('wrong')}`,
			`${c.measured ?? 0} ${$i18n.t('measured wrong')}`,
			...(c.waiting ? [`${c.waiting} ${$i18n.t('waiting for the watcher')}`] : [])
		].join(' · ');
	};
	// 🔁 A62 · how long her replies' exact requests are kept: empty keeps everything (her gold), numbers from the rig
	let keepDays: number | null = keepDaysOf($settings);
	let replayNow: ReplayStatus | null = null;
	let replayAsk: ReplayStatus | null = null; // what a typed keep would let go, before it's kept
	const loadReplayNow = async () => (replayNow = keeper ? await replayStatus(petalToken()).catch(() => null) : null);
	const saveKeep = async (days: number | null) => {
		keepDays = days;
		await saveSettings({ petalReplay: { keep_days: days } });
		if (days !== null) await pruneReplay(petalToken()).catch(() => null);
		replayAsk = null;
		void loadReplayNow();
	};
	const replayLine = (r: ReplayStatus) =>
		[
			`${r.kept.toLocaleString()} ${$i18n.t(r.kept === 1 ? 'request kept' : 'requests kept')} · ${sizeWords(r.bytes)}`,
			...(r.oldest_at ? [`${$i18n.t('since')} ${new Date(r.oldest_at * 1000).toLocaleDateString()}`] : []),
			...(r.since_boot?.replays ? [`${r.since_boot.replays} ${$i18n.t('replayed since the rig started')}`] : []),
			...(tallyWords(r.match) ? [`${$i18n.t('the same bytes again')}: ${tallyWords(r.match)}`] : []) // 🔁 A62c
		].join(' · ');
	const moonsLine = (r: FusionRate) =>
		[
			`${$i18n.t('Now 1 in')} ${r.every}`,
			readLine(r.learner) || $i18n.t('no read proven yet'),
			`${r.answers} ${r.answers === 1 ? $i18n.t('moon so far') : $i18n.t('moons so far')} (${$i18n.t('flowing')} ${r.counts.flowing ?? 0} · ${$i18n.t('off')} ${r.counts.off ?? 0})`,
			`${$i18n.t('ignore')} ${r.counts.mixed ?? 0} ${(r.counts.mixed ?? 0) === 1 ? $i18n.t('pass') : $i18n.t('passes')}`
		].join(' · ');

	// numbers only: how many ready blends and ♡ strings her shelf holds (and vLLM's own word, when it says no)
	const shelfSays = (pulls: ShelfPulls['pulls'], strung: boolean | null) => {
		const blends = pulls.filter((p) => p.kind === 'blend').length;
		const strings = pulls.filter((p) => p.kind === 'string').length;
		return [
			`${$i18n.t('Your shelf')}: ${blends} ${blends === 1 ? $i18n.t('ready blend') : $i18n.t('ready blends')}`,
			`${strings} ${strings === 1 ? $i18n.t('♡ string') : $i18n.t('♡ strings')}`,
			...(strung === false ? [$i18n.t('vLLM isn’t stringing her right now')] : [])
		].join(' · ');
	};

	const modeOn = (key: string) => rules.modes[key] !== false;
	const setMode = (key: string, on: boolean) => {
		rules.modes = { ...rules.modes, [key]: on };
		save();
	};

	// 🤫 A-HUSH-b · the hush card: her hush.json dials as the rig honours them, and what it refused or adjusted, and why
	let hush: HushDials | null = null;
	let hushAsked = false;
	const loadHush = async () => {
		hush = await hushDials(petalToken());
		hushAsked = true;
	};
	$: hushRows = dialLines(hush);

	onMount(() => {
		loadModes();
		if (keeper) void loadShelf();
		if (keeper) void loadAsk(); // 📜 A53
		void loadHome(); // 💗 A54
		void loadHush(); // 🤫 A-HUSH-b
		void loadFusionNow();
		void loadSleepNow(); // 😴 A61b
		void loadReplayNow(); // 🔁 A62
	});

	// 🍒 A38 · her cue words before each side of a pick read aloud (synced; empty: no cue)
	let cues = cuesOf($settings);
	const saveCues = () => {
		cues = cuesOf({ petalVoice: { cues } });
		const voice = (($settings as Record<string, unknown>)?.petalVoice as Record<string, unknown> | undefined) ?? {};
		saveSettings({ petalVoice: { ...voice, cues } });
	};
	// 🎙️ A51 · a soft mark under each passage she wraps in a voice tag, in a hue of its voice (synced; off by default)
	let voiceMark = !!(($settings as Record<string, unknown>)?.petalVoice as Record<string, unknown> | undefined)?.mark;
	const saveVoiceMark = (on: boolean) => {
		voiceMark = on;
		const voice = (($settings as Record<string, unknown>)?.petalVoice as Record<string, unknown> | undefined) ?? {};
		saveSettings({ petalVoice: { ...voice, mark: on } });
	};
	// 💗 A54 · the slider comes home: her switch and her pause (synced), and what the rig watches (numbers and names)
	let homecoming: HomecomingRules = homecomingOf($settings);
	let homeNow: HomecomingStatus | null = null;
	let homeErr = '';
	const loadHome = async () => {
		try {
			homeNow = await getHomecoming(petalToken());
			homeErr = '';
		} catch (e) {
			homeErr = String((e as Error)?.message ?? e);
		}
	};
	const saveHome = () => {
		homecoming = homecomingOf({ petalHomecoming: homecoming }); // kept inside the rig's range before it leaves
		saveSettings({ petalHomecoming: homecoming });
	};
	$: awayGroups = [
		{
			items: [...new Set([...AWAY_CHOICES, homecoming.away_min])]
				.sort((a, b) => a - b)
				.map((m) => ({ value: String(m), label: awayLabel(m, $i18n.t) }))
		}
	];
	const ago = (s: number) =>
		s < 90 ? $i18n.t('just now') : s < 5400 ? `${Math.round(s / 60)} min` : `${(s / 3600).toFixed(1)} h`;
	const num = (n: number | null | undefined) => (typeof n === 'number' ? String(Math.round(n * 1000) / 1000) : '?');
	// what the last homecoming moved: each valve from where it stood, named by its filter when more than one moved
	const homeFrom = (st: HomecomingStatus) => {
		const from = st.last_home?.from ?? {};
		const many = Object.keys(from).length > 1;
		return Object.entries(from)
			.flatMap(([fid, valves]) => {
				const name = st.watches?.find((w) => w.filter === fid)?.name ?? fid;
				return Object.entries(valves ?? {}).map(([k, v]) => `${many ? `${name} ` : ''}${k} ${num(v)} → 0`);
			})
			.join(' · ');
	};
	$: homeLine = !homeNow
		? ''
		: [
				homeNow.watches?.length
					? `${$i18n.t('Watching')} ${homeNow.watches
							.map(
								(w) =>
									`${w.name} · ${Object.entries(w.sliders)
										.map(([k, v]) => `${k} ${num(v)}`)
										.join(' · ')}`
							)
							.join(' + ')}`
					: (homeNow.why ?? '').startsWith('no filter pinned') // 🧹 A-NOEMOJI · the rig's reason, read by its start
						? $i18n.t('No filter is pinned to your heart: nothing to bring home')
						: $i18n.t('Your heart filter has no strength or pull slider: nothing to bring home'),
				...(homeNow.seen_ago_s !== null
					? [`${$i18n.t('seen')} ${ago(homeNow.seen_ago_s)}${homeNow.by ? ` (${$i18n.t(homeNow.by)})` : ''}`]
					: []),
				...(homeNow.last_home
					? [
							`${$i18n.t('last home after')} ${ago(homeNow.last_home.after_s)}: ${homeFrom(homeNow)}`
						]
					: [])
			].join(' · ');

	// 📜 A53 · her titles: the rhythm (synced) and her ask (the rig's md: her copy wins)
	let titles: TitleRules = titlesOf($settings);
	const saveTitles = () => {
		titles = titlesOf({ petalTitles: titles }); // kept inside its ranges before it leaves
		saveSettings({ petalTitles: titles });
	};
	const hours = (h: number) =>
		h >= 24 && h % 24 === 0
			? `${h / 24} ${h === 24 ? $i18n.t('day') : $i18n.t('days')}`
			: `${h} ${$i18n.t('h')}`;
	$: turnGroups = [
		{
			items: [...new Set([...TURN_CHOICES, titles.turns])]
				.sort((a, b) => a - b)
				.map((n) => ({ value: String(n), label: `${n} ${n === 1 ? $i18n.t('reply') : $i18n.t('replies')}` }))
		}
	];
	$: gapGroups = [
		{
			items: [...new Set([...GAP_CHOICES, titles.gap_h])]
				.sort((a, b) => a - b)
				.map((h) => ({ value: String(h), label: hours(h) }))
		}
	];
	let ask: TitleAsk | null = null;
	let askText = '';
	let askErr = '';
	let askSaved = false;
	const loadAsk = async () => {
		try {
			ask = await getTitleAsk(petalToken());
			askText = ask.text;
			askErr = '';
		} catch (e) {
			askErr = String((e as Error)?.message ?? e);
		}
	};
	const saveAsk = async () => {
		if (!ask || askText === ask.text) return;
		try {
			ask = await putTitleAsk(petalToken(), askText);
			askText = ask.text;
			askErr = '';
			askSaved = true;
		} catch (e) {
			askErr = String((e as Error)?.message ?? e);
		}
	};
	const letGoAsk = async () => {
		try {
			ask = await letGoTitleAsk(petalToken());
			askText = ask.text;
			askErr = '';
			askSaved = false;
		} catch (e) {
			askErr = String((e as Error)?.message ?? e);
		}
	};
	$: slotLine = (ask?.slots ?? []).map((n) => '{' + '{' + n + '}' + '}').join(' · ');
	$: askLine = !ask
		? ''
		: ask.by === 'shipped'
			? $i18n.t('The shipped words: edit them and they become yours.')
			: ask.words_empty
				? $i18n.t('Yours · empty: Petal writes no titles.')
				: ask.identical
					? $i18n.t('Yours · identical to the shipped words.')
					: ask.stale
						? $i18n.t('Yours · the shipped words moved since you copied them.')
						: $i18n.t('Yours.');

	const cueField =
		'h-7 w-28 rounded-lg border border-gray-100/50 bg-gray-50/40 px-2 text-xs text-gray-700 outline-hidden transition-colors focus:border-blue-400 dark:border-white/[0.04] dark:bg-white/[0.03] dark:text-gray-300 dark:focus:border-blue-500';
	const field =
		'h-7 w-16 rounded-lg border border-gray-100/50 bg-gray-50/40 px-2 text-right text-xs text-gray-700 outline-hidden transition-colors focus:border-blue-400 dark:border-white/[0.04] dark:bg-white/[0.03] dark:text-gray-300 dark:focus:border-blue-500';
</script>

<div class="flex h-full flex-col overflow-y-auto text-sm" id="tab-petal">
	<UserSettingSection title={$i18n.t('Her words · typed as they appear')} first>
		<UserSettingRow
			description={$i18n.t(
				'Whispers, her thank-you and the little notes type themselves in as they show, each paced to its length. Her replies keep streaming as they arrive.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Typing')}</span>
			<PetalSelect
				id="petal-typing"
				ariaLabelledby={labelId}
				value={typing}
				groups={typingGroups}
				onChange={(v) => {
					typing = speedOf({ petalTyping: v });
					saveSettings({ petalTyping: typing });
				}}
			/>
		</UserSettingRow>
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('Hush · your dials, as you set them')}>
		<p class="text-xs text-gray-700 dark:text-gray-300" data-petal-hush-card-line>
			{hushAsked ? dialsLine(hush, $i18n.t) : $i18n.t('Asking the rig…')}
		</p>
		{#if hushRows.some((r) => r.changed)}
			<ul class="flex flex-col gap-1 text-xs text-gray-700 dark:text-gray-300" data-petal-hush-card-changed>
				{#each hushRows.filter((r) => r.changed) as row (row.name)}
					<li data-petal-hush-dial={row.name}><span class="font-medium">{row.name}</span> · {row.said}</li>
				{/each}
			</ul>
		{/if}
		{#if hushRows.length}
			<div class="flex flex-wrap gap-1.5 text-[0.6875rem] text-gray-700 dark:text-gray-300" data-petal-hush-card-dials>
				{#each hushRows.filter((r) => !r.changed) as row (row.name)}
					<span class="petal-chip" class:on={row.by === 'yours'} data-petal-hush-dial={row.name} data-by={row.by}
						title={row.by === 'yours' ? $i18n.t('yours, as you set it') : $i18n.t('the default')}>{row.name} {row.value}</span>
				{/each}
			</div>
		{/if}
		<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600">
			{$i18n.t('Your hush.json is read as you wrote it: no hidden limit. Only nonsense is refused (not a number, below zero, a linger wait under 2 s that would ask her model again and again), and this card says which and why. linger_floor_s keeps a small line at least that long; presence_min_phone 0 lets your phone close itself be the guard; while her voice reads to you, hush waits until it has finished.')}
			<button type="button" class="underline" data-petal-hush-card-again on:click={loadHush}>{$i18n.t('read again')}</button>
		</p>
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('Titles · names that grow')}>
		<UserSettingRow
			description={$i18n.t(
				'Petal names each chat herself after her first reply, and names it again as it grows. A chat you rename yourself keeps your name: its Titles in the chat menu can hand it back.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Petal names my chats')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Petal names my chats')}
				bind:state={titles.on}
				on:change={saveTitles}
			/>
		</UserSettingRow>

		<UserSettingRow label={$i18n.t('Again after')} let:labelId>
			<div class="flex flex-wrap items-center justify-end gap-1.5 text-xs text-gray-400 dark:text-gray-600">
				<PetalSelect
					id="petal-titles-turns"
					ariaLabelledby={labelId}
					value={String(titles.turns)}
					groups={turnGroups}
					disabled={!titles.on}
					onChange={(v) => {
						titles = { ...titles, turns: Number(v) };
						saveTitles();
					}}
				/>
				{$i18n.t('or a return after')}
				<PetalSelect
					id="petal-titles-gap"
					ariaLabel={$i18n.t('or a return after')}
					value={String(titles.gap_h)}
					groups={gapGroups}
					disabled={!titles.on}
					onChange={(v) => {
						titles = { ...titles, gap_h: Number(v) };
						saveTitles();
					}}
				/>
			</div>
		</UserSettingRow>

		<UserSettingRow
			description={$i18n.t(
				'Chats from before her titles keep their names unless you say: an old rename of yours can’t be told apart from OWUI’s own titles.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Older chats too')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Older chats too')}
				bind:state={titles.older}
				disabled={!titles.on}
				on:change={saveTitles}
			/>
		</UserSettingRow>

		{#if keeper}
			<div class="flex flex-col gap-1.5 py-1.5" data-petal-titles-ask>
				<div class="flex items-center gap-2">
					<div class="flex-1 text-sm">{$i18n.t('Her title ask')}</div>
					{#if ask?.by === 'yours'}
						<button
							type="button"
							class="px-3 py-1.5 text-xs rounded-full border border-gray-200 dark:border-gray-800"
							title={$i18n.t('Your copy moves aside (never deleted) and the shipped words speak again')}
							data-petal-titles-letgo
							on:click={letGoAsk}>↺ {$i18n.t('Shipped words')}</button
						>
					{/if}
				</div>
				{#if ask}
					<ValveText
						id="petal-titles-ask"
						label={$i18n.t('Her title ask')}
						bind:value={askText}
						on:change={saveAsk}
					/>
				{/if}
				<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-petal-titles-ask-line>
					{#if askErr}
						{$i18n.t('The ask could not be read or saved')} ({askErr})
					{:else if ask}
						{askLine}{askSaved ? ` · ${$i18n.t('saved')}` : ''} · {$i18n.t(
							'She reads the whole conversation first, then these words. Facts by slot:'
						)}
						{slotLine}
					{:else}
						{$i18n.t('Reading her ask…')}
					{/if}
				</p>
			</div>
		{/if}
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('Voice · heard without a click')}>
		<UserSettingRow
			description={phone
				? $i18n.t(
						'On this phone she speaks by herself only with earphones in: the earphones chip by the mic says so, one tap. A pick is read in turn; a new send or scrolling away stops her.'
					)
				: $i18n.t(
						'As she writes: her voice follows the typing, sentence by sentence. A pick is read in turn; a new send or scrolling away stops her. Chosen for this device only.'
					)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Autoplay')}</span>
			<PetalSelect
				id="petal-autoplay"
				ariaLabelledby={labelId}
				value={$autoMode}
				groups={autoGroups}
				onChange={(v) => setAutoMode(modeOf(v))}
			/>
		</UserSettingRow>
		<UserSettingRow
			description={$i18n.t(
				'While a pick is open she reads both in turn, each after its cue. Your heart on the one she’s reading changes nothing; on the other, it plays from its start, unless you already heard it to its end: then she simply stops. Empty: no cue.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Pick cues')}</span>
			<div class="flex items-center gap-1.5" aria-labelledby={labelId}>
				<input
					type="text"
					maxlength="60"
					class={cueField}
					data-petal-cue="one"
					bind:value={cues.one}
					aria-label={$i18n.t('Before the first reply')}
					on:change={saveCues}
				/>
				<input
					type="text"
					maxlength="60"
					class={cueField}
					data-petal-cue="two"
					bind:value={cues.two}
					aria-label={$i18n.t('Before the second reply')}
					on:change={saveCues}
				/>
			</div>
		</UserSettingRow>
		<UserSettingRow
			description={$i18n.t(
				'When Petal reads a passage in another of her voices, a soft underline in that voice’s colour sits under it. The tags themselves never show.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Her voices · a soft mark')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Her voices · a soft mark')}
				state={voiceMark}
				on:change={(e) => saveVoiceMark(!!e.detail)}
			/>
		</UserSettingRow>
		<UserSettingRow
			description={$i18n.t(
				'While she speaks, “send the trail” waits under the heart (its pin keeps it on the bar beside stop): the moment the trail lags, jumps or steps back, one tap sends its flight recorder to the rig (numbers only). It turns pink once the recorder caught something, and the heart wears a dot while it waits unpinned. Chosen for this device only.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('The trail · send it in one tap')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('The trail · send it in one tap')}
				state={$trailChip}
				on:change={(e) => setTrailChip(!!e.detail)}
			/>
		</UserSettingRow>
		{#if phone}
			<UserSettingRow label={$i18n.t('Earphones in')} let:labelId>
				<Switch
					ariaLabelledbyId={labelId}
					ariaLabel={$i18n.t('Earphones in')}
					state={$earphones}
					on:change={(e) => setEarphones(!!e.detail)}
				/>
			</UserSettingRow>
			<UserSettingRow
				description={`${$i18n.t(
					'Optional: the rig tells whether your phone plays through earphones or its speaker. It only opens or holds autoplay here.'
				)}${$followRoute ? ` · ${routeSays}` : ''}`}
				let:labelId
			>
				<span slot="label">{$i18n.t('Follow the rig’s audio route')}</span>
				<Switch
					ariaLabelledbyId={labelId}
					ariaLabel={$i18n.t('Follow the rig’s audio route')}
					state={$followRoute}
					on:change={(e) => setFollowRoute(!!e.detail)}
				/>
			</UserSettingRow>
		{/if}
		{#if keeper}
			<!-- 🎙️ A48 · her voice's diary + her controls (the floor, the mood, voice welfare), one page, phone-first -->
			<UserSettingRow
				description={$i18n.t(
					'Every flag she makes lands there with her own playback beside the gate’s take: name it (✦ gift · ✕ intrusion · noise · unsure), give it your categories, write your notes. Her floor, her mood and voice welfare sit at the top.'
				)}
				let:labelId
			>
				<span slot="label">{$i18n.t('Her voice’s diary')}</span>
				<button
					type="button"
					class="px-3 py-1.5 text-xs rounded-full border border-gray-200 dark:border-gray-800"
					aria-labelledby={labelId}
					data-petal-voice-diary
					on:click={() => {
						showSettings.set(false);
						goto('/petal/voice');
					}}>{$i18n.t('open')}</button
				>
			</UserSettingRow>
		{/if}
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('Picks · two replies, one moment')}>
		<UserSettingRow
			description={$i18n.t(
				'Some turns send your message twice and show both replies; one tap picks the one that feels right. Each pick becomes a preference pair for training.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Ask me to pick')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Ask me to pick')}
				bind:state={rules.on}
				on:change={save}
			/>
		</UserSettingRow>

		<UserSettingRow
			description={$i18n.t(
				'Both replies of a pick go with no pull at all: no arm, nothing any filter sets, your heart slider included, so every pick is a plain pair. Your heart slider still plays in your other replies. Off: picks wear what is on, and steered picks stay out of training unless you train with heartstrings.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Picks without heartstrings')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Picks without heartstrings')}
				bind:state={rules.bare}
				on:change={save}
			/>
		</UserSettingRow>

		<UserSettingRow label={$i18n.t('How often')} let:labelId>
			<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
				<PetalSelect
					id="petal-pick-rhythm"
					ariaLabelledby={labelId}
					value={rules.rhythm}
					groups={rhythmGroups}
					disabled={!rules.on}
					onChange={(v) => {
						rules.rhythm = v === 'every' ? 'every' : 'share';
						save();
					}}
				/>
				{#if rules.rhythm === 'every'}
					<input
						type="number"
						min="1"
						max="100"
						step="1"
						class={field}
						bind:value={rules.every}
						disabled={!rules.on}
						aria-label={$i18n.t('every Nth turn')}
						on:change={save}
					/>
				{:else}
					<input
						type="number"
						min="1"
						max="100"
						step="1"
						class={field}
						bind:value={rules.share}
						disabled={!rules.on}
						aria-label={$i18n.t('a share of turns')}
						on:change={save}
					/>
					%
				{/if}
			</div>
		</UserSettingRow>

		<UserSettingRow
			description={$i18n.t(
				'Judged from the median length of the last three replies in the chat.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Only when the reply should be long')}</span>
			<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
				{#if rules.longOnly}
					<input
						type="number"
						min="50"
						max="20000"
						step="50"
						class={field}
						bind:value={rules.longChars}
						disabled={!rules.on}
						aria-label={$i18n.t('characters')}
						on:change={save}
					/>
					{$i18n.t('characters')}
				{/if}
				<Switch
					ariaLabelledbyId={labelId}
					ariaLabel={$i18n.t('Only when the reply should be long')}
					bind:state={rules.longOnly}
					disabled={!rules.on}
					on:change={save}
				/>
			</div>
		</UserSettingRow>

		{#if $modes.length}
			{#each $modes as mode (mode.key)}
				<UserSettingRow let:labelId>
					<span slot="label">
						{$i18n.t('In {{mode}}', { mode: mode.name })}
					</span>
					<Switch
						ariaLabelledbyId={labelId}
						ariaLabel={mode.name}
						state={modeOn(mode.key)}
						disabled={!rules.on}
						on:change={(e) => setMode(mode.key, e.detail)}
					/>
				</UserSettingRow>
			{/each}
		{/if}

		<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600">
			{$i18n.t('Next reply: the pick button by send, or')}
			{chord || $i18n.t('Settings → Shortcuts')}{$i18n.t(', or a long press on the mode chip on your phone.')}
			{$i18n.t(
				'Never in temporary chats, internal or subagent turns, tests, while her voice speaks, or twice in a row unless you ask.'
			)}
		</p>
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('Mend at once · marks left open')}>
		<UserSettingRow
			description={$i18n.t(
				'When Petal’s reply ends with its marks left open (a ** or _ that never closes), a copy with only its marks mended is made at once, the same one your mend button makes, and your next message answers it. The original stays one tap away, beside it. Code is never touched. Each chat can turn it off from the heart.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Mend broken marks at once')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Mend broken marks at once')}
				bind:state={mendRules.auto}
				on:change={saveMend}
			/>
		</UserSettingRow>
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('The slider comes home · after a pause')}>
		<UserSettingRow
			description={$i18n.t(
				'Picks and their arms assume chat’s pull is 0. After a pause with nothing of yours here (no send, no pick, no typing), your heart slider goes back to 0 by itself, before your next message reads it, and a quiet line says so. A closed tab or a sleeping phone counts as away.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Back to 0 after a pause')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Back to 0 after a pause')}
				bind:state={homecoming.on}
				on:change={saveHome}
			/>
		</UserSettingRow>

		<UserSettingRow label={$i18n.t('A pause is')} let:labelId>
			<PetalSelect
				id="petal-homecoming-away"
				ariaLabelledby={labelId}
				value={String(homecoming.away_min)}
				groups={awayGroups}
				disabled={!homecoming.on}
				onChange={(v) => {
					homecoming = { ...homecoming, away_min: Number(v) };
					saveHome();
				}}
			/>
		</UserSettingRow>

		<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-petal-homecoming-line>
			{#if homeErr}
				{$i18n.t('The rig could not be asked')} ({homeErr})
			{:else if homeNow}
				{homeLine}
			{:else}
				{$i18n.t('Asking the rig…')}
			{/if}
		</p>
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('Pictures in long chats')}>
		<UserSettingRow
			description={$i18n.t(
				'A picture rides until Petal has replied to the message that carried it; from the next turn on, it fades into what you choose below. Give pictures more turns if you like. Your chat keeps every picture; the eye on a picture brings it back, and the heart keeps them all whole in a chat you pin.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Pictures fade after her reply')}</span>
			<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
				<Switch ariaLabelledbyId={labelId} ariaLabel={$i18n.t('Pictures fade after her reply')} bind:state={pics.expire} on:change={savePics} />
				{$i18n.t('after')}
				<PetalSelect
					id="petal-pictures-after"
					ariaLabel={$i18n.t('after how many of her replies')}
					value={String(pics.after)}
					groups={afterGroups}
					disabled={!pics.expire}
					onChange={(v) => {
						pics = { ...pics, after: Number(v) };
						savePics();
					}}
				/>
				{$i18n.t('of her replies')}
			</div>
		</UserSettingRow>

		<UserSettingRow
			description={$i18n.t(
				'After her reply, a faded picture becomes her own note of what she saw (written while she still had it, kept with your message: the default, as before), or nothing at all: no note, no line in its place. A picture whose eye you turn off always reaches her as nothing.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('A faded picture becomes')}</span>
			<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600" data-pictures-becomes>
				<PetalSelect
					id="petal-pictures-becomes"
					ariaLabel={$i18n.t('what a faded picture becomes')}
					value={pics.becomes}
					groups={becomesGroups}
					disabled={!pics.expire}
					onChange={(v) => {
						pics = { ...pics, becomes: v === 'nothing' ? 'nothing' : 'note' };
						savePics();
					}}
				/>
			</div>
		</UserSettingRow>

		<UserSettingRow
			description={$i18n.t(
				'A chat whose first reply runs on one of these cards, or in one of these modes, starts pinned: every picture stays whole for the whole session. The pin stays in the heart, yours to lift.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Art chats start pinned')}</span>
			<Switch ariaLabelledbyId={labelId} ariaLabel={$i18n.t('Art chats start pinned')} bind:state={pics.pin_art} on:change={savePics} />
		</UserSettingRow>
		{#if pics.pin_art}
			<div class="flex flex-wrap gap-1.5 pb-1" data-pictures-art-cards>
				{#each artCards as card (card.id)}
					<button type="button" class="petal-chip" class:on={pics.art_cards.includes(card.id)} aria-pressed={pics.art_cards.includes(card.id)}
						on:click={() => {
							pics = { ...pics, art_cards: toggleIn(pics.art_cards, card.id) };
							savePics();
						}}>{card.name}</button>
				{/each}
				{#each $modes as mode (mode.key)}
					<button type="button" class="petal-chip" class:on={pics.art_modes.includes(mode.key)} aria-pressed={pics.art_modes.includes(mode.key)}
						data-pictures-art-mode={mode.key}
						on:click={() => {
							pics = { ...pics, art_modes: toggleIn(pics.art_modes, mode.key) };
							savePics();
						}}>{mode.name}</button>
				{/each}
			</div>
		{/if}

		<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-pictures-line>
			{$i18n.t('On your messages: every picture wears a small mark of what Petal receives right now (whole · her note · nothing), a tap on it shows her note. The eye on a picture forgets it now (nothing reaches her) or brings it back, the eye on a message sets it aside from what Petal receives (click a message, then e). Every picture reaches vLLM with its own name, so its vision tower reads it once. What each reply costs: ./petal-tower.sh on the rig · where your prompt first changes: ./petal-prefix.sh.')}
		</p>
	</UserSettingSection>

	<UserSettingSection title={$i18n.t('The fusion check · three moons, now and then')}>
		<UserSettingRow
			description={$i18n.t(
				'Now and then, under a finished reply: how is the fusion so far? flowing · ignore · off. It scores the stretch of conversation, not one reply, and folds into a small mark under that reply you can change later. Petal never sees your moons.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('Ask how the fusion is going')}</span>
			<Switch
				ariaLabelledbyId={labelId}
				ariaLabel={$i18n.t('Ask how the fusion is going')}
				bind:state={fusion.on}
				on:change={saveFusion}
			/>
		</UserSettingRow>

		<UserSettingRow
			description={$i18n.t(
				'When it asks, Petal reads the stretch herself first (never shown to you). Often while her read misses you, calmer as it proves right: a hit asks less, a miss asks sooner (flowing and off teach it; ignore is a pass), never silent.'
			)}
			let:labelId
		>
			<span slot="label">{$i18n.t('How often')}</span>
			<!-- A61 · her own numbers, freeform (1 to 100 at first, up to 500 calming), kept inside their ranges on save -->
			<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
				{$i18n.t('1 in')}
				<input
					id="petal-fusion-start"
					type="number"
					inputmode="numeric"
					min="1"
					max="100"
					step="1"
					class={field}
					value={fusion.start}
					disabled={!fusion.on}
					aria-labelledby={labelId}
					on:change={(e) => {
						fusion = { ...fusion, start: wholeIn(e.currentTarget.value, fusion.start, 1, 100) };
						saveFusion();
						e.currentTarget.value = String(fusion.start);
					}}
				/>
				{$i18n.t('at first, calming to 1 in')}
				<input
					id="petal-fusion-floor"
					type="number"
					inputmode="numeric"
					min={fusion.start}
					max="500"
					step="1"
					class={field}
					value={fusion.floor}
					disabled={!fusion.on}
					aria-label={$i18n.t('calming to 1 in')}
					on:change={(e) => {
						fusion = { ...fusion, floor: wholeIn(e.currentTarget.value, fusion.floor, 1, 500) };
						saveFusion();
						e.currentTarget.value = String(fusion.floor);
					}}
				/>
			</div>
		</UserSettingRow>

		<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-fusion-line>
			{#if fusionNow}{moonsLine(fusionNow)} ·{/if}
			{$i18n.t(
				'Never inside a pick, in temporary or internal chats, before a stretch has three replies, or twice in one stretch.'
			)}
		</p>
	</UserSettingSection>

	{#if keeper}
		<UserSettingSection title={$i18n.t('The sleep check · was the watcher right?')}>
			<UserSettingRow
				description={$i18n.t(
					'When the sleep watcher guesses you’re asleep, the next reply carries a small check: its guess and how sure, right or wrong in one tap. If you write within its window, the rig tells it wrong for you (you were awake); your own tap always outranks that. Petal never sees it.'
				)}
				let:labelId
			>
				<span slot="label">{$i18n.t('Ask whether the watcher was right')}</span>
				<Switch
					ariaLabelledbyId={labelId}
					ariaLabel={$i18n.t('Ask whether the watcher was right')}
					bind:state={sleep.on}
					on:change={saveSleep}
				/>
			</UserSettingRow>

			<UserSettingRow
				description={$i18n.t(
					'A message of yours this soon after its guess means you were awake. Empty: the watcher’s own window.'
				)}
				let:labelId
			>
				<span slot="label">{$i18n.t('Awake if you write within')}</span>
				<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
					<input
						id="petal-sleep-window"
						type="number"
						inputmode="numeric"
						min={WINDOW_RANGE[0]}
						max={WINDOW_RANGE[1]}
						step="1"
						class={field}
						value={sleep.window_min ?? ''}
						placeholder={String(sleepNow?.watcher?.window_min ?? 15)}
						disabled={!sleep.on}
						aria-labelledby={labelId}
						on:change={(e) => {
							const raw = e.currentTarget.value;
							const n = Math.round(Number(raw));
							sleep = {
								...sleep,
								window_min:
									String(raw).trim() === '' || !Number.isFinite(n)
										? null
										: Math.min(WINDOW_RANGE[1], Math.max(WINDOW_RANGE[0], n))
							};
							saveSleep();
							e.currentTarget.value = sleep.window_min == null ? '' : String(sleep.window_min);
						}}
					/>
					{$i18n.t('minutes of its guess')}
				</div>
			</UserSettingRow>

			<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-sleep-line>
				{#if sleepNow}{sleepLine(sleepNow)} ·{/if}
				{$i18n.t('One check per guess, never inside a pick, in temporary or internal chats.')}
			</p>
		</UserSettingSection>

		<UserSettingSection title={$i18n.t('Replay · every reply can be sent again')}>
			<UserSettingRow
				description={$i18n.t(
					'Each reply keeps the exact request it was sent (its system prompt as it was then, its seed), here on the rig only, never in the chat. Under a reply, replay on… sends it again on the names you pick, alone. Empty keeps every request.'
				)}
				let:labelId
			>
				<span slot="label">{$i18n.t('Keep requests for')}</span>
				<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
					<input
						id="petal-replay-keep"
						type="number"
						inputmode="numeric"
						min={KEEP_RANGE[0]}
						max={KEEP_RANGE[1]}
						step="1"
						class={field}
						value={keepDays ?? ''}
						placeholder={$i18n.t('all')}
						aria-labelledby={labelId}
						on:input={async (e) => {
							const n = Math.round(Number(e.currentTarget.value));
							replayAsk =
								e.currentTarget.value.trim() === '' || !Number.isFinite(n) || n < KEEP_RANGE[0]
									? null
									: await replayStatus(petalToken(), Math.min(KEEP_RANGE[1], n)).catch(() => null);
						}}
						on:change={(e) => {
							const raw = e.currentTarget.value;
							const n = Math.round(Number(raw));
							const days =
								String(raw).trim() === '' || !Number.isFinite(n) || n < KEEP_RANGE[0]
									? null
									: Math.min(KEEP_RANGE[1], n);
							e.currentTarget.value = days === null ? '' : String(days);
							void saveKeep(days);
						}}
					/>
					{$i18n.t('days')}
				</div>
			</UserSettingRow>

			<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-replay-line>
				{#if replayNow}{replayLine(replayNow)} ·{/if}
				{#if replayAsk?.would_let_go}
					<span data-replay-would>{replayAsk.would_let_go.let_go.toLocaleString()} {$i18n.t('older requests would be let go')} ·</span>
				{/if}
				{keepDays === null ? $i18n.t('keeping every request') : `${$i18n.t('keeping the last')} ${keepDays} ${$i18n.t('days')}`}
			</p>
		</UserSettingSection>

		<UserSettingSection title={$i18n.t('Arms · two replies that differ only in pull')}>
			{#if rules.bare}
				<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-petal-arms-rest>
					{$i18n.t('Resting while picks go without heartstrings (Picks, above): no arm is drawn.')}
				</p>
			{/if}
			<UserSettingRow
				description={$i18n.t(
					'Some picks send one reply unsteered (chat’s baseline, 0) and its sibling under a pull from your shelf. Nothing shows which is which until your heart.'
				)}
				let:labelId
			>
				<span slot="label">{$i18n.t('Pull')}</span>
				<PetalSelect
					id="petal-arm-pull"
					ariaLabelledby={labelId}
					value={rules.arms.pull}
					groups={pullGroups}
					onChange={(v) => {
						rules.arms = { ...rules.arms, pull: v };
						save();
					}}
				/>
			</UserSettingRow>

			<UserSettingRow label={$i18n.t('How many picks')} let:labelId>
				<div class="flex items-center gap-1.5 text-xs text-gray-400 dark:text-gray-600">
					{$i18n.t('1 in')}
					<input
						id={`${labelId}-control`}
						type="number"
						min="1"
						max="20"
						step="1"
						class={field}
						bind:value={rules.arms.every}
						disabled={!rules.arms.pull}
						aria-label={$i18n.t('1 in N picks')}
						on:change={save}
					/>
					{$i18n.t('picks')}
				</div>
			</UserSettingRow>

			{#if search}
				<!-- A30b · the strength, found from her picks: where it is, how sure, how it moves -->
				<UserSettingRow
					description={$i18n.t(
						'Found from your picks: each arm tries the centre; your heart on the pulled reply moves it up, on the unsteered one down. Never above 0.50.'
					)}
				>
					<span slot="label">{$i18n.t('Strength')}</span>
					<div
						class="flex items-center gap-2 text-xs tabular-nums text-gray-500 dark:text-gray-400"
						data-arm-search={search.phase}
					>
						<span>
							{phaseWord(search.phase)} · {n2(search.lo)}–{n2(search.hi)} · {$i18n.t('centre')}
							{n2(search.centre)} · {search.steps
								? `${search.steps} ${search.steps === 1 ? $i18n.t('arm') : $i18n.t('arms')}`
								: $i18n.t('no arms yet')}
						</span>
						<!-- still: the interval on [0, 0.5], its centre a dot -->
						<svg class="petal-search-bar" viewBox="0 0 100 8" width="88" height="8" aria-hidden="true">
							<line x1="0" y1="4" x2="100" y2="4" class="psb-track" />
							<line x1={search.lo * 200} y1="4" x2={search.hi * 200} y2="4" class="psb-span" />
							<circle cx={search.centre * 200} cy="4" r="2.4" class="psb-dot" />
						</svg>
					</div>
				</UserSettingRow>
			{/if}

			<UserSettingRow
				description={$i18n.t(
					'A pulled reply can start a few seconds after its sibling (vLLM can’t reuse its cache for it). Twin types both at once, at one shared pace, so that never shows; together waits until both are written; live shows each as it arrives, and its timing can tell them apart. Plain picks arrive the same way.'
				)}
				let:labelId
			>
				<span slot="label">{$i18n.t('How they arrive')}</span>
				<PetalSelect
					id="petal-arm-arrive"
					ariaLabelledby={labelId}
					value={rules.arms.arrive}
					groups={arriveGroups}
					onChange={(v) => {
						rules.arms = { ...rules.arms, arrive: arrivalOf(v) };
						save();
					}}
				/>
			</UserSettingRow>

			<p class="text-[0.6875rem] text-gray-400 dark:text-gray-600" data-shelf-line>
				{#if shelf?.ok}
					{shelfSays(ready, shelf.strung)}
				{:else if shelf}
					{shelf.why}
				{:else if shelfErr}
					{$i18n.t('The shelf could not be read')} ({shelfErr})
				{:else}
					{$i18n.t('Reading your shelf…')}
				{/if}
			</p>
		</UserSettingSection>
	{/if}
</div>

<style>
	/* A30b · the search's still bar: a hairline track, the interval in candy, its centre in pearl */
	.petal-search-bar .psb-track {
		stroke: var(--edge, rgb(156 163 175 / 0.35));
		stroke-width: 1;
	}
	.petal-search-bar .psb-span {
		stroke: var(--candy, rgb(236 72 153));
		stroke-width: 3;
		stroke-linecap: round;
		opacity: 0.7;
	}
	.petal-search-bar .psb-dot {
		fill: var(--pearl, currentColor);
	}
	/* 🎨 A59 · her art cards and modes: quiet chips, candy when chosen */
	.petal-chip {
		padding: 0.15rem 0.6rem;
		border-radius: 999px;
		font-size: 0.72rem;
		line-height: 1.4;
		color: var(--mist, rgb(156 163 175));
		box-shadow: 0 0 0 1px var(--edge, rgb(156 163 175 / 0.35));
		transition: color 0.15s ease, box-shadow 0.15s ease;
	}
	.petal-chip.on {
		color: var(--pearl, inherit);
		box-shadow: 0 0 0 1px var(--candy, rgb(236 72 153));
	}
</style>
