<script lang="ts">
	// 💅🏻 A-VIBES · her looks, in the 💗 heart (vibes): one tap wears a look, ＋ makes a copy of the one she wears, its
	// name a tap away · the face from the drop-in list, its two weights, her picture's size, the whisper's ink and
	// strength, the voice it carries · every tap is seen at once on the page behind (a live preview) and saved to her
	// account a breath later (the phone follows the PC) · steppers with big targets, a few taps, nothing to drag (her
	// wrists) · her weights stop at the face's real range, the whisper's strength at its cap (it always reads apart
	// from her typing) · nothing moves at rest
	// A-VIBES-b · sizes: this device's first (field · Petal · me), the other device's one tap away, steppers by 1 px
	// (13–24), each with its own live sample line · her field its own face and weight · the inks of Petal's words and
	// hers, one tap each or any colour, a dark one refused so her words stay readable
	// A-VIBES-c · a font row inside Petal and inside me (her bubbles) too, each starting as the look's, like her field's:
	// every part names the face it wears right where she looks at it (its head and its sample line), and the look's
	// own face row says it is the one they follow
	// A-VIBES-d · a weight inside Petal and inside me too, the same big steppers as her field's, each with a "the look's"
	// chip: pressed, the part follows the look's normal (one step of it moves them all) · a step gives the part its own
	// number, inside its face's range · Petal starts as the look's, her bubbles at their old 400 · bold stays the look's
	// A-SKIN-b · my entries, inside me: four chips, each wearing the shape it names, drawn by the skin's very rules (so a
	// sample never lies) · the strand is the one she has; square, glass and blush are there to try, none chosen for her ·
	// one tap, seen at once on the page behind · it belongs to the look, so a look for coding may be square
	// 🪭 and her long messages: past N lines (8 at first, 4–40) a sent message of hers folds to its first 3, or off · for
	// every look and both devices (ui.petalFold, apart from her looks) · a chat's ⋯ can say otherwise
	// A-VIBES-e · a shape dresses her field too (its frame, its edge, its light): a small entry and a small field under the
	// chips show the two together, drawn by the skin's very rules
	// 🌘 the dusk at the edges: how far words dissolve from the top and from the foot (px), and how strongly at the very
	// edge (0–100%), for each device · two small windows show both edges at their true size, live (on her phone this sheet
	// covers the page), and on this device the page behind follows too · a tap on the line, a slide or the big − + ·
	// where they start is today's, and nothing is written until she moves one
	import { getContext, onDestroy, onMount, tick } from 'svelte';
	import type { Writable } from 'svelte/store';

	import { getVoices } from '$lib/apis/audio';
	import { settings } from '$lib/stores';
	import { petalToken } from '$lib/utils/petal-auth';
	import {
		addLook,
		contrastOf,
		currentLook,
		deviceOf,
		ENTRIES,
		faceOf,
		fieldFaceOf,
		followsNormal,
		fontOf,
		INK_MIN_CONTRAST,
		inkOf,
		LOOKS_MAX,
		patchInk,
		patchLook,
		patchSizes,
		PIC_MAX,
		PIC_MIN,
		rangeOf,
		removeLook,
		renameLook,
		SIZE_MAX,
		SIZE_MIN,
		stepPic,
		stepSize,
		stepStrength,
		stepWeight,
		STRENGTH_MIN,
		vibesOf,
		weightOf,
		whisperCap,
		WHISPER_INKS,
		WORD_INKS,
		type Device,
		type Entry,
		type Inks,
		type Look
	} from '$lib/utils/petal-vibes';
	import { carryVoice, ensureFont, fontState, loadManifest, manifestDropped, setVibes, vibeFonts, wearLook } from '$lib/utils/petal-vibes-live';
	import { FOLD_SHOW, foldRulesOf, LINES_MAX, LINES_MIN, setFold, stepLines, withFoldLines, withFoldOn } from '$lib/utils/petal-fold';
	import { foldRunaways, setFoldRunaways } from '$lib/utils/petal-runaway'; // 🌀 A-LOOP · her fold of a loop, this device's
	import {
		DIAL_MAX,
		DIAL_STEP,
		DIALS,
		DUSK,
		dusksOf,
		duskVars,
		isFirst,
		previewDusk,
		setDusk,
		stepDial,
		withDusk,
		type Dial,
		type Dusks
	} from '$lib/utils/petal-dusk';

	export let phone = false;
	export let onSize: () => void = () => {};

	const i18n: Writable<any> = getContext('i18n');

	$: fonts = $vibeFonts;
	$: v = vibesOf($settings, fonts);
	$: look = currentLook(v);
	$: range = rangeOf(fonts, look.font);
	$: here = fontOf(fonts, look.font);
	$: missing = !here || $fontState[look.font] === 'missing';
	$: cap = whisperCap(look.whisper.ink);
	$: capped = look.whisper.strength >= cap - 0.001 && cap < 1;

	const patch = (p: Parameters<typeof patchLook>[1]) => setVibes(patchLook(v, p, fonts));

	// ── her sizes: this device's first (a phone is a coarse pointer, as hush and the keyboard decide) ──
	const thisDevice: Device = deviceOf(typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches);
	let showing: Device = thisDevice;
	const other = (d: Device): Device => (d === 'pc' ? 'phone' : 'pc');
	const deviceName = (d: Device, mine: boolean) =>
		mine ? $i18n.t(d === 'phone' ? 'this phone' : 'this computer') : $i18n.t(d === 'phone' ? 'the phone' : 'the computer');
	$: ds = look.sizes[showing];
	$: fieldFace = fieldFaceOf(look, ds);
	$: fieldRange = rangeOf(fonts, fieldFace);
	$: fieldMissing = !fontOf(fonts, fieldFace) || $fontState[fieldFace] === 'missing';
	const sized = (p: Parameters<typeof patchSizes>[2]) => setVibes(patchSizes(v, showing, p, fonts));
	const faceVar = (name: string) => `'${String(name).replace(/'/g, '')}'`;
	$: sayFace = faceOf(look, ds, 'say');
	$: herFace = faceOf(look, ds, 'her');
	$: sayMissing = !fontOf(fonts, sayFace) || $fontState[sayFace] === 'missing';
	$: herMissing = !fontOf(fonts, herFace) || $fontState[herFace] === 'missing';
	$: fieldSample = `--s-face: ${faceVar(fieldMissing ? 'Inter' : fieldFace)}; --s-size: ${ds.field.size / 16}rem; --s-weight: ${ds.field.weight}; --s-ink: #fff`;
	// Petal's and her bubbles' weights: their own, or the look's normal, inside each part's face's range (A-VIBES-d)
	$: sayRange = rangeOf(fonts, sayFace);
	$: herRange = rangeOf(fonts, herFace);
	$: sayWeight = weightOf(look, ds, 'say', fonts);
	$: herWeight = weightOf(look, ds, 'her', fonts);
	$: sayFollows = followsNormal(ds, 'say');
	$: herFollows = followsNormal(ds, 'her');
	$: saySample = `--s-face: ${faceVar(sayMissing ? 'Inter' : sayFace)}; --s-size: ${ds.say.size / 16}rem; --s-weight: ${sayWeight}; --s-ink: ${look.inks.say}`;
	$: herSample = `--s-face: ${faceVar(herMissing ? 'Inter' : herFace)}; --s-size: ${ds.her.size / 16}rem; --s-weight: ${herWeight}; --s-ink: ${look.inks.her}`;
	// a step from the look's normal gives the part its own number · the chip lets it follow the look's normal again
	const weighed = (part: 'say' | 'her', dir: 1 | -1) => {
		const next = stepWeight(part === 'say' ? sayWeight : herWeight, dir, part === 'say' ? sayRange : herRange);
		sized(part === 'say' ? { say: { weight: next } } : { her: { weight: next } });
	};
	const followLook = (part: 'say' | 'her') => {
		if (!followsNormal(ds, part)) sized(part === 'say' ? { say: { weight: null } } : { her: { weight: null } });
	};
	// how her entries and her field are drawn, in a few words, and what each keeps of the style she wears on claude.ai
	$: entryNote = (
		{
			strand: $i18n.t('the line down its edge and its curl, my field with its own thin light, as they are now'),
			fine: $i18n.t('one quiet violet, the line your desktop wears: down the edge of my entries, around my field · for long talks'),
			contour: $i18n.t('that quiet line all the way around both, soft corners'),
			square: $i18n.t("both squared: a line, its foot, light across from it · her Stylus's own shape, in cold pink"),
			glass: $i18n.t("both lit along their top edge, a cold haze falling from it · from her Stylus, the light and that lit line"),
			blush: $i18n.t('no line on either, round, one corner tucked · from her Stylus, only the light')
		} as Record<Entry, string>
	)[look.entry];
	// 🌘 the dusk at the edges: the device she's looking at (the sizes' own switch) · while a dial is under her finger the
	// windows here and the page behind follow it; it is hers (saved) when she lets go
	let sliding: Dusks | null = null;
	$: dusks = sliding ?? dusksOf($settings);
	$: dusk = dusks[showing];
	$: duskSample = Object.entries(duskVars(dusk)).map(([k, x]) => `${k}: ${x}`).join('; ');
	$: duskNames = { top: $i18n.t('top'), foot: $i18n.t('foot'), strength: $i18n.t('strength') } as Record<Dial, string>;
	const duskUnit = (k: Dial) => (k === 'strength' ? '%' : ' px');
	const slideDusk = (k: Dial, n: number) => {
		sliding = withDusk(dusks, showing, { [k]: n });
		previewDusk(sliding);
	};
	const keepDusk = (next: Dusks) => {
		sliding = null;
		setDusk(next);
		void resize();
	};
	onDestroy(() => {
		if (sliding) setDusk(sliding); // the sheet closed under her finger: what she saw is what she keeps
	});
	// 🪭 her long messages: a threshold, or off (a step folds again)
	$: fold = foldRulesOf($settings);
	// each part's face, named where she looks at it: the face itself, drawn in it (one not here falls back to Inter in
	// the skin's stack), and whether it is the look's
	const chipFace = (name: string) => `--chip-face: ${faceVar(name)}`;
	// a font chip's own attribute per part (data-petal-say-font · data-petal-her-font, as her field's data-petal-field-font)
	const fontAttr = (part: 'say' | 'her', name: string) => ({ [`data-petal-${part}-font`]: name });

	// ── the inks of Petal's words and hers: one too dark to read on her ground is refused ──
	let inkRefused: { which: keyof Inks; ink: string; ratio: number } | null = null;
	const inked = (which: keyof Inks, ink: string) => {
		const out = patchInk(v, which, ink, fonts);
		inkRefused = out.refused ? { which, ink: inkOf(ink) ?? ink, ratio: contrastOf(inkOf(ink) ?? '#000000') } : null;
		if (!out.refused) setVibes(out.v);
		void resize();
	};
	const resize = async () => {
		await tick();
		onSize();
	};

	// ── her looks ──
	let naming = false;
	let nameDraft = '';
	let nameInput: HTMLInputElement;
	let letGo = false;
	const startNaming = async () => {
		naming = true;
		letGo = false;
		nameDraft = look.name;
		await tick();
		nameInput?.focus();
		nameInput?.select();
	};
	const saveName = () => {
		if (!naming) return;
		naming = false;
		if (nameDraft.trim() && nameDraft.trim() !== look.name) setVibes(renameLook(v, look.id, nameDraft), {}, true);
	};
	const nameKey = (e: KeyboardEvent) => {
		if (e.key === 'Enter') {
			e.preventDefault();
			saveName();
		} else if (e.key === 'Escape') {
			e.preventDefault();
			e.stopPropagation(); // the heart's Esc steps back; here it only lets the name go
			naming = false;
		}
	};
	const add = () => {
		letGo = false;
		setVibes(addLook(v), {}, true);
		void resize();
	};
	const wear = (l: Look) => {
		letGo = false;
		naming = false;
		if (l.id !== v.on) wearLook(v, l.id);
	};
	const remove = () => {
		letGo = false;
		setVibes(removeLook(v, look.id), {}, true);
		void resize();
	};

	// ── the voice it carries: her voice pick's own list (Settings → Audio's) ──
	let voices: { id: string; name: string }[] | null = null;
	let voicesNote = '';
	const loadVoices = async () => {
		if (voices) return;
		try {
			const res = await getVoices(petalToken());
			voices = (res?.voices ?? [])
				.map((x: { id?: string; name?: string }) => ({ id: String(x?.id ?? ''), name: String(x?.name ?? x?.id ?? '') }))
				.filter((x: { id: string }) => x.id);
			voicesNote = voices?.length ? '' : $i18n.t('no voices listed yet');
		} catch {
			voices = [];
			voicesNote = $i18n.t("couldn't reach her voices");
		}
		void resize();
	};
	$: voiceList = (() => {
		const list = voices ?? [];
		return look.voice && !list.some((x) => x.id === look.voice) ? [{ id: look.voice, name: look.voice }, ...list] : list;
	})();
	const pickVoice = (e: Event) => {
		const id = (e.currentTarget as HTMLSelectElement).value || null;
		carryVoice(v, id, (vv) => patchLook(vv, { voice: id }, fonts));
	};

	onMount(() => {
		// every face in the list loaded, so each chip shows itself (only while she looks at them)
		void loadManifest().then((list) => list.forEach((f) => void ensureFont(f)));
		void loadVoices();
		void resize();
	});

	const pct = (s: number) => s.toFixed(2);

	// her steppers: the face's two weights inside its real range, her picture 24–40
	type Step = { key: string; label: string; value: number; min: number; max: number; step: (d: 1 | -1) => void };
	$: steps = [
		{ key: 'normal', label: $i18n.t('normal'), value: look.normal, min: range[0], max: range[1], step: (d) => patch({ normal: stepWeight(look.normal, d, range) }) },
		{ key: 'bold', label: $i18n.t('bold'), value: look.bold, min: range[0], max: range[1], step: (d) => patch({ bold: stepWeight(look.bold, d, range) }) },
		{ key: 'pic', label: $i18n.t('her picture'), value: look.pic, min: PIC_MIN, max: PIC_MAX, step: (d) => patch({ pic: stepPic(look.pic, d) }) }
	] as Step[];
</script>

<div class="pv" class:pv-phone={phone} data-petal-vibes>
	<div class="pv-looks" role="radiogroup" aria-label={$i18n.t('her looks')}>
		{#each v.looks as l (l.id)}
			<button
				type="button"
				class="pv-look"
				class:on={l.id === v.on}
				role="radio"
				aria-checked={l.id === v.on}
				data-petal-heart-go
				data-petal-look={l.id}
				on:click={() => wear(l)}>{l.name}</button
			>
		{/each}
		{#if v.looks.length < LOOKS_MAX}
			<button type="button" class="pv-look pv-add" data-petal-heart-go data-petal-look-add aria-label={$i18n.t('a new look, from this one')}
				title={$i18n.t('a new look, from this one')} on:click={add}>＋</button>
		{/if}
	</div>

	<div class="pv-line">
		{#if naming}
			<input
				bind:this={nameInput}
				bind:value={nameDraft}
				class="pv-name-in"
				maxlength="40"
				aria-label={$i18n.t("this look's name")}
				data-petal-look-name-input
				on:keydown={nameKey}
				on:blur={saveName}
			/>
		{:else}
			<button type="button" class="pv-name" data-petal-heart-go data-petal-look-name on:click={startNaming}
				title={$i18n.t('rename')}>{look.name}<span class="pv-pen" aria-hidden="true">✎</span></button>
		{/if}
		{#if v.looks.length > 1}
			{#if letGo}
				<button type="button" class="pv-small pv-sure" data-petal-look-remove on:click={remove}>{$i18n.t('let it go')}</button>
				<button type="button" class="pv-small" on:click={() => (letGo = false)}>{$i18n.t('keep')}</button>
			{:else}
				<button type="button" class="pv-small" data-petal-look-remove-ask on:click={() => (letGo = true)}>{$i18n.t('let go…')}</button>
			{/if}
		{/if}
	</div>

	<p class="pv-sample petal-look-sample" data-petal-look-sample>{$i18n.t('the garden wakes')} 🌸 <b>{$i18n.t('and holds')}</b></p>
	{#if missing}
		<p class="pv-quiet" data-petal-look-missing>{look.font} {$i18n.t("isn't here yet · Inter for now")}</p>
	{/if}

	<div class="pv-label pv-sizes-head" data-petal-sizes>
		<span>{$i18n.t('sizes')} · {deviceName(showing, showing === thisDevice)}</span>
		<button type="button" class="pv-small pv-device" data-petal-heart-go data-petal-sizes-device={other(showing)}
			on:click={() => {
				showing = other(showing);
				void resize();
			}}>{deviceName(other(showing), other(showing) === thisDevice)} ›</button>
	</div>
	<div class="pv-part" data-petal-size-part="field" data-device={showing}>
		<div class="pv-part-head">
			<span class="pv-part-name">{$i18n.t('her field')}</span>
			<span class="pv-part-face petal-look-chip-face" style={chipFace(fieldFace)} data-petal-part-face="field"
				>{fieldFace}{ds.field.font ? '' : ` · ${$i18n.t("the look's")}`}</span
			>
		</div>
		<p class="pv-sample-line petal-size-sample" style={fieldSample} data-petal-size-sample="field">{$i18n.t('what she types')} 🌸 <b>{$i18n.t('and holds')}</b></p>
		{#if fieldMissing}
			<p class="pv-quiet">{fieldFace} {$i18n.t("isn't here yet · Inter for now")}</p>
		{/if}
		<div class="pv-fonts">
			<button type="button" class="pv-font" class:on={!ds.field.font} aria-pressed={!ds.field.font} data-petal-heart-go
				data-petal-field-font="" on:click={() => sized({ field: { font: null } })}>{$i18n.t("the look's")}</button>
			{#each fonts as f (f.name)}
				<button
					type="button"
					class="pv-font petal-look-chip-face"
					class:on={ds.field.font === f.name}
					aria-pressed={ds.field.font === f.name}
					style="--chip-face: '{f.name.replace(/'/g, '')}'"
					data-petal-heart-go
					data-petal-field-font={f.name}
					on:click={() => sized({ field: { font: f.name } })}>{f.name}</button
				>
			{/each}
		</div>
		{#each [
			{ key: 'field', label: $i18n.t('size'), value: ds.field.size, min: SIZE_MIN, max: SIZE_MAX },
			{ key: 'field-weight', label: $i18n.t('weight'), value: ds.field.weight, min: fieldRange[0], max: fieldRange[1] }
		] as s (s.key)}
			<div class="pv-step" data-petal-look-step={s.key}>
				<span class="pv-step-name">{s.label}</span>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down={s.key} disabled={s.value <= s.min}
					aria-label={`${s.label} −`}
					on:click={() => sized({ field: s.key === 'field' ? { size: stepSize(ds.field.size, -1) } : { weight: stepWeight(ds.field.weight, -1, fieldRange) } })}>−</button>
				<span class="pv-val" data-petal-step-value={s.key} aria-live="polite">{s.value}</span>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up={s.key} disabled={s.value >= s.max}
					aria-label={`${s.label} +`}
					on:click={() => sized({ field: s.key === 'field' ? { size: stepSize(ds.field.size, 1) } : { weight: stepWeight(ds.field.weight, 1, fieldRange) } })}>+</button>
			</div>
		{/each}
	</div>
	{#each [
		{ key: 'say', who: $i18n.t('Petal'), sample: saySample, text: $i18n.t('the garden wakes'), value: ds.say.size, ink: look.inks.say, face: sayFace, own: ds.say.font, missing: sayMissing,
			weight: sayWeight, range: sayRange, follows: sayFollows },
		{ key: 'her', who: $i18n.t('me'), sample: herSample, text: $i18n.t('what she sent'), value: ds.her.size, ink: look.inks.her, face: herFace, own: ds.her.font, missing: herMissing,
			weight: herWeight, range: herRange, follows: herFollows }
	] as w (w.key)}
		<div class="pv-part" data-petal-size-part={w.key} data-device={showing}>
			<div class="pv-part-head">
				<span class="pv-part-name">{w.who}</span>
				<span class="pv-part-face petal-look-chip-face" style={chipFace(w.face)} data-petal-part-face={w.key}
					>{w.face}{w.own ? '' : ` · ${$i18n.t("the look's")}`}</span
				>
			</div>
			<p class="pv-sample-line petal-size-sample" style={w.sample} data-petal-size-sample={w.key}>{w.text} 🌸 <b>{$i18n.t('and holds')}</b></p>
			{#if w.missing}
				<p class="pv-quiet">{w.face} {$i18n.t("isn't here yet · Inter for now")}</p>
			{/if}
			<div class="pv-fonts" data-petal-part-fonts={w.key}>
				<button type="button" class="pv-font" class:on={!w.own} aria-pressed={!w.own} data-petal-heart-go
					{...fontAttr(w.key === 'say' ? 'say' : 'her', '')}
					on:click={() => sized(w.key === 'say' ? { say: { font: null } } : { her: { font: null } })}>{$i18n.t("the look's")}</button>
				{#each fonts as f (f.name)}
					<button
						type="button"
						class="pv-font petal-look-chip-face"
						class:on={w.own === f.name}
						aria-pressed={w.own === f.name}
						style="--chip-face: '{f.name.replace(/'/g, '')}'"
						data-petal-heart-go
						{...fontAttr(w.key === 'say' ? 'say' : 'her', f.name)}
						on:click={() => sized(w.key === 'say' ? { say: { font: f.name } } : { her: { font: f.name } })}>{f.name}</button
					>
				{/each}
			</div>
			<div class="pv-step" data-petal-look-step={w.key}>
				<span class="pv-step-name">{$i18n.t('size')}</span>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down={w.key} disabled={w.value <= SIZE_MIN}
					aria-label={`${w.who} ${$i18n.t('size')} −`}
					on:click={() => sized(w.key === 'say' ? { say: { size: stepSize(w.value, -1) } } : { her: { size: stepSize(w.value, -1) } })}>−</button>
				<span class="pv-val" data-petal-step-value={w.key} aria-live="polite">{w.value}</span>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up={w.key} disabled={w.value >= SIZE_MAX}
					aria-label={`${w.who} ${$i18n.t('size')} +`}
					on:click={() => sized(w.key === 'say' ? { say: { size: stepSize(w.value, 1) } } : { her: { size: stepSize(w.value, 1) } })}>+</button>
			</div>
			<div class="pv-step pv-step-weight" data-petal-look-step={`${w.key}-weight`}>
				<span class="pv-step-name">{$i18n.t('weight')}</span>
				<button type="button" class="pv-font pv-follow" class:on={w.follows} aria-pressed={w.follows} data-petal-heart-go
					data-petal-weight-follow={w.key} aria-label={`${w.who} ${$i18n.t('weight')}: ${$i18n.t("the look's")}`}
					title={$i18n.t("the look's normal")} on:click={() => followLook(w.key === 'say' ? 'say' : 'her')}>{$i18n.t("the look's")}</button>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down={`${w.key}-weight`} disabled={w.weight <= w.range[0]}
					aria-label={`${w.who} ${$i18n.t('weight')} −`} on:click={() => weighed(w.key === 'say' ? 'say' : 'her', -1)}>−</button>
				<span class="pv-val" data-petal-step-value={`${w.key}-weight`} aria-live="polite">{w.weight}</span>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up={`${w.key}-weight`} disabled={w.weight >= w.range[1]}
					aria-label={`${w.who} ${$i18n.t('weight')} +`} on:click={() => weighed(w.key === 'say' ? 'say' : 'her', 1)}>+</button>
			</div>
			<div class="pv-inks" data-petal-inks={w.key}>
				{#each WORD_INKS as ink (ink)}
					<button
						type="button"
						class="pv-ink"
						class:on={ink === w.ink}
						aria-pressed={ink === w.ink}
						aria-label={`${w.who} ${$i18n.t('ink')} ${ink}`}
						style="--ink: {ink}"
						data-petal-heart-go
						data-petal-word-ink={`${w.key}:${ink}`}
						on:click={() => inked(w.key === 'say' ? 'say' : 'her', ink)}
					></button>
				{/each}
				<label class="pv-ink pv-ink-any" class:on={!WORD_INKS.includes(w.ink)} style="--ink: {w.ink}" title={$i18n.t('any ink')}>
					<input type="color" value={w.ink} aria-label={`${w.who} ${$i18n.t('any ink')}`} data-petal-word-ink-any={w.key}
						on:change={(e) => inked(w.key === 'say' ? 'say' : 'her', e.currentTarget.value)} />
				</label>
			</div>
			{#if inkRefused && inkRefused.which === w.key}
				<p class="pv-quiet pv-refused" data-petal-ink-refused={w.key}>
					{inkRefused.ink} {$i18n.t('is too dark to read on her ground')} ({inkRefused.ratio}:1 · {$i18n.t('it needs')} {INK_MIN_CONTRAST})
				</p>
			{/if}
			{#if w.key === 'her'}
				<div class="pv-label">{$i18n.t('my entries and my field')}</div>
				<div class="pv-entries" role="radiogroup" aria-label={$i18n.t('my entries and my field')} data-petal-entries>
					{#each ENTRIES as shape (shape)}
						<button
							type="button"
							class="pv-entry"
							class:on={look.entry === shape}
							role="radio"
							aria-checked={look.entry === shape}
							data-petal-heart-go
							data-petal-entry-pick={shape}
							on:click={() => {
								patch({ entry: shape });
								void resize();
							}}
						>
							<span class="pv-entry-sample petal-look-chip-face" style={chipFace(w.missing ? 'Inter' : w.face)} data-petal-entry-sample={shape}
								>{$i18n.t(shape)}</span
							>
						</button>
					{/each}
				</div>
				<div class="pv-scene" data-petal-entry-scene={look.entry} aria-hidden="true">
					<p class="pv-scene-her petal-size-sample" style={herSample} data-petal-entry-sample={look.entry}>{$i18n.t('what she sent')}</p>
					<p class="pv-scene-field petal-size-sample" style={fieldSample} data-petal-bar-sample={look.entry}>{$i18n.t('what she types')}</p>
				</div>
				<p class="pv-quiet" data-petal-entry-note>{entryNote}</p>
			{/if}
		</div>
	{/each}

	<div class="pv-label pv-sizes-head" data-petal-dusk={showing}>
		<span>{$i18n.t('the dusk at the edges')} · {deviceName(showing, showing === thisDevice)}</span>
		<button type="button" class="pv-small pv-device" data-petal-heart-go data-petal-dusk-device={other(showing)}
			on:click={() => {
				showing = other(showing);
				void resize();
			}}>{deviceName(other(showing), other(showing) === thisDevice)} ›</button>
	</div>
	<div class="pv-part">
		<div class="pv-panes" aria-hidden="true">
			{#each ['top', 'foot'] as edge (edge)}
				<div class="pv-pane" style={duskSample} data-petal-dusk-sample={edge}>
					<p class="petal-size-sample" style={saySample}>
						{$i18n.t('the lamps come on one by one along the hedge, a ribbon left on the gate, rain drying on the roses, and past the wall the whole garden turns its face to the moon and stays there, quite still, listening')}
					</p>
				</div>
			{/each}
		</div>
		{#each DIALS as k (k)}
			<div class="pv-dial" data-petal-dusk-dial={k}>
				<span class="pv-step-name">{duskNames[k]}</span>
				<span class="pv-val pv-dial-val" data-petal-step-value={`dusk-${k}`} aria-live="polite">{dusk[k]}{duskUnit(k)}</span>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down={`dusk-${k}`} disabled={dusk[k] <= 0}
					aria-label={`${$i18n.t('the dusk')} ${duskNames[k]} −`} on:click={() => keepDusk(withDusk(dusks, showing, { [k]: stepDial(k, dusk[k], -1) }))}>−</button>
				<input
					type="range"
					class="pv-slide"
					min="0"
					max={DIAL_MAX[k]}
					step={DIAL_STEP[k]}
					value={dusk[k]}
					style="--at: {dusk[k] / DIAL_MAX[k]}"
					aria-label={`${$i18n.t('the dusk')} ${duskNames[k]}`}
					aria-valuetext={`${dusk[k]}${duskUnit(k)}`}
					data-petal-heart-go
					data-petal-dusk-slide={k}
					on:input={(e) => slideDusk(k, e.currentTarget.valueAsNumber)}
					on:change={(e) => keepDusk(withDusk(dusks, showing, { [k]: e.currentTarget.valueAsNumber }))}
				/>
				<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up={`dusk-${k}`} disabled={dusk[k] >= DIAL_MAX[k]}
					aria-label={`${$i18n.t('the dusk')} ${duskNames[k]} +`} on:click={() => keepDusk(withDusk(dusks, showing, { [k]: stepDial(k, dusk[k], 1) }))}>+</button>
			</div>
		{/each}
		{#if !isFirst(dusk)}
			<div class="pv-fonts">
				<button type="button" class="pv-font" data-petal-heart-go data-petal-dusk-first
					on:click={() => keepDusk(withDusk(dusks, showing, DUSK))}>{$i18n.t('as it began')} · {DUSK.top} · {DUSK.foot} · {DUSK.strength}%</button>
			</div>
		{/if}
		<p class="pv-quiet" data-petal-dusk-note>
			{dusk.strength
				? $i18n.t('how far words dissolve from each edge, and how strongly at the very edge')
				: $i18n.t('no dusk: words stay whole right to the edge')}
			· {$i18n.t('the list of chats follows · every look, only on')} {deviceName(showing, showing === thisDevice)}
		</p>
	</div>

	<div class="pv-label" data-petal-fold-head>{$i18n.t('her long messages')}</div>
	<div class="pv-step pv-step-weight" data-petal-look-step="fold">
		<span class="pv-step-name">{$i18n.t('fold after')}</span>
		<button type="button" class="pv-font pv-follow" class:on={!fold.on} aria-pressed={!fold.on} data-petal-heart-go
			data-petal-fold-off aria-label={`${$i18n.t('fold her long messages')}: ${$i18n.t('off')}`}
			on:click={() => setFold(withFoldOn(fold, !fold.on))}>{$i18n.t('off')}</button>
		<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down="fold" disabled={fold.lines <= LINES_MIN}
			aria-label={`${$i18n.t('fold after')} −`} on:click={() => setFold(withFoldLines(fold, stepLines(fold.lines, -1)))}>−</button>
		<span class="pv-val" data-petal-step-value="fold" aria-live="polite">{fold.lines}</span>
		<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up="fold" disabled={fold.lines >= LINES_MAX}
			aria-label={`${$i18n.t('fold after')} +`} on:click={() => setFold(withFoldLines(fold, stepLines(fold.lines, 1)))}>+</button>
	</div>
	<p class="pv-quiet" data-petal-fold-note>
		{fold.on
			? `${$i18n.t('past')} ${fold.lines} ${$i18n.t('lines, a message of hers shows its first')} ${FOLD_SHOW} · ${$i18n.t('one tap opens it')}`
			: $i18n.t('her messages show whole')}
		· {$i18n.t("every look, both devices · a chat's ⋯ can say otherwise")}
	</p>

	<!-- 🌀 A-LOOP · her loops stream as written: folding one is her choice, on this device -->
	<div class="pv-label" data-petal-runaway-head>{$i18n.t("Petal's loops")}</div>
	<div class="pv-step pv-step-weight" data-petal-look-step="runaway">
		<span class="pv-step-name">{$i18n.t('fold a reply that runs away')}</span>
		<button type="button" class="pv-font pv-follow" class:on={$foldRunaways} aria-pressed={$foldRunaways} data-petal-heart-go
			data-petal-runaway-switch aria-label={`${$i18n.t('fold a reply that runs away')}: ${$foldRunaways ? $i18n.t('on') : $i18n.t('off')}`}
			on:click={() => setFoldRunaways(!$foldRunaways)}>{$foldRunaways ? $i18n.t('on') : $i18n.t('off')}</button>
	</div>
	<p class="pv-quiet" data-petal-runaway-note>
		{$foldRunaways
			? $i18n.t('a reply that runs away shows folded · one tap opens it · her voice reads it all the same')
			: $i18n.t('a reply that runs away streams as written, her voice reading along')}
		· {$i18n.t('only on this device')}
	</p>

	<div class="pv-label" data-petal-look-face-label>{$i18n.t("the look's face")}</div>
	<div class="pv-fonts">
		{#each fonts as f (f.name)}
			<button
				type="button"
				class="pv-font petal-look-chip-face"
				class:on={f.name === look.font}
				aria-pressed={f.name === look.font}
				style="--chip-face: '{f.name.replace(/'/g, '')}'"
				data-petal-heart-go
				data-petal-look-font={f.name}
				on:click={() => patch({ font: f.name })}>{f.name}</button
			>
		{/each}
	</div>
	<p class="pv-quiet" data-petal-look-face-note>
		{$i18n.t('her field, Petal and me wear it, unless they wear a face of their own (their rows above)')}
	</p>
	{#if $manifestDropped.length}
		<p class="pv-quiet" data-petal-fonts-dropped>{$i18n.t('fonts.json skipped')}: {$manifestDropped.join(' · ')}</p>
	{/if}

	{#each steps as s (s.key)}
		<div class="pv-step" data-petal-look-step={s.key}>
			<span class="pv-step-name">{s.label}</span>
			<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down={s.key} disabled={s.value <= s.min}
				aria-label={`${s.label} −`} on:click={() => s.step(-1)}>−</button>
			<span class="pv-val" data-petal-step-value={s.key} aria-live="polite">{s.value}</span>
			<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up={s.key} disabled={s.value >= s.max}
				aria-label={`${s.label} +`} on:click={() => s.step(1)}>+</button>
		</div>
	{/each}
	<p class="pv-range">{look.font} · {range[0]}–{range[1]} · {$i18n.t('her picture')} {PIC_MIN}–{PIC_MAX}</p>

	<div class="pv-label">{$i18n.t('whisper')}</div>
	<div class="pv-inks">
		{#each WHISPER_INKS as ink (ink)}
			<button
				type="button"
				class="pv-ink"
				class:on={ink === look.whisper.ink}
				aria-pressed={ink === look.whisper.ink}
				aria-label={`${$i18n.t('ink')} ${ink}`}
				style="--ink: {ink}"
				data-petal-heart-go
				data-petal-look-ink={ink}
				on:click={() => patch({ whisper: { ink } })}
			></button>
		{/each}
		<label class="pv-ink pv-ink-any" class:on={!WHISPER_INKS.includes(look.whisper.ink)} style="--ink: {look.whisper.ink}" title={$i18n.t('any ink')}>
			<input type="color" value={look.whisper.ink} aria-label={$i18n.t('any ink')} data-petal-look-ink-any
				on:change={(e) => patch({ whisper: { ink: e.currentTarget.value } })} />
		</label>
	</div>
	<div class="pv-step" data-petal-look-step="strength">
		<span class="pv-step-name">{$i18n.t('strength')}</span>
		<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-down="strength" disabled={look.whisper.strength <= STRENGTH_MIN}
			aria-label={`${$i18n.t('strength')} −`} on:click={() => patch({ whisper: { strength: stepStrength(look.whisper.strength, -1, look.whisper.ink) } })}>−</button>
		<span class="pv-val" data-petal-step-value="strength" aria-live="polite">{pct(look.whisper.strength)}</span>
		<button type="button" class="pv-btn" data-petal-heart-go data-petal-step-up="strength" disabled={look.whisper.strength >= cap - 0.001}
			aria-label={`${$i18n.t('strength')} +`} on:click={() => patch({ whisper: { strength: stepStrength(look.whisper.strength, 1, look.whisper.ink) } })}>+</button>
	</div>
	{#if capped}
		<p class="pv-quiet" data-petal-look-capped>{$i18n.t('stops at')} {pct(cap)}: {$i18n.t('stronger reads as her own typing')}</p>
	{/if}

	<div class="pv-label">{$i18n.t('her voice')}</div>
	<select class="pv-voice" data-petal-look-voice value={look.voice ?? ''} on:change={pickVoice} aria-label={$i18n.t('the voice this look carries')}>
		<option value="">{$i18n.t('keep her voice as it is')}</option>
		{#each voiceList as vo (vo.id)}
			<option value={vo.id}>{vo.name}</option>
		{/each}
	</select>
	{#if voicesNote}<p class="pv-quiet">{voicesNote}</p>{/if}
</div>

<style>
	.pv {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		padding: 0.1rem 0.25rem 0.35rem;
	}
	.pv-looks,
	.pv-fonts,
	.pv-inks {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem;
	}
	.pv-look,
	.pv-font,
	.pv-name,
	.pv-small,
	.pv-btn,
	.pv-voice {
		min-height: 2.25rem;
		border-radius: 10px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: oklch(0 0 0 / 0.18);
		color: inherit;
		touch-action: manipulation;
		transition:
			background-color 120ms,
			border-color 120ms;
	}
	.pv-phone .pv-look,
	.pv-phone .pv-font,
	.pv-phone .pv-name,
	.pv-phone .pv-small,
	.pv-phone .pv-btn,
	.pv-phone .pv-voice {
		min-height: 2.75rem; /* 44 px: a thumb's reach */
	}
	.pv-look,
	.pv-font {
		padding: 0.25rem 0.75rem;
	}
	.pv-add {
		min-width: 2.75rem;
		font-size: 1.05em;
	}
	.pv-look.on,
	.pv-font.on {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.6);
		background: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.16);
		color: var(--petal-white, #fff);
	}
	.pv-look:hover,
	.pv-font:hover,
	.pv-name:hover,
	.pv-small:hover,
	.pv-btn:hover:not(:disabled),
	.pv-look:focus-visible,
	.pv-font:focus-visible,
	.pv-name:focus-visible,
	.pv-small:focus-visible,
	.pv-btn:focus-visible {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.4);
		outline: none;
	}
	.pv-line {
		display: flex;
		gap: 0.3rem;
		align-items: stretch;
	}
	.pv-name {
		flex: 1;
		min-width: 0;
		display: flex;
		align-items: center;
		gap: 0.4rem;
		padding: 0.25rem 0.6rem;
		text-align: left;
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}
	.pv-pen {
		opacity: 0.5;
		font-size: 0.85em;
	}
	.pv-name-in {
		flex: 1;
		min-width: 0;
		min-height: 2.25rem;
		padding: 0.25rem 0.6rem;
		border-radius: 10px;
		border: 1px solid oklch(0.711 0.214 var(--p-h-accent, 352) / 0.5);
		background: oklch(0 0 0 / 0.25);
		color: var(--petal-white, #fff);
		font-size: 16px; /* a phone never zooms into it */
	}
	.pv-phone .pv-name-in {
		min-height: 2.75rem;
	}
	.pv-small {
		padding: 0.25rem 0.6rem;
		font-size: 0.85em;
		opacity: 0.75;
	}
	.pv-sure {
		opacity: 1;
		border-color: oklch(0.65 0.2 20 / 0.6);
	}
	.pv-sample {
		margin: 0.2rem 0 0;
		padding: 0.45rem 0.6rem;
		border-radius: 10px;
		background: oklch(0 0 0 / 0.22);
		font-size: 0.9375rem;
		line-height: 1.5;
	}
	.pv-quiet,
	.pv-range {
		margin: 0;
		padding: 0 0.2rem;
		font-size: 0.74em;
		line-height: 1.35;
		opacity: 0.55;
		overflow-wrap: anywhere;
	}
	.pv-label {
		margin-top: 0.35rem;
		padding: 0 0.2rem;
		font-size: 0.78em;
		letter-spacing: 0.02em;
		opacity: 0.6;
	}
	.pv-sizes-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.4rem;
	}
	.pv-device {
		opacity: 0.85;
	}
	.pv-part {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		padding: 0.35rem 0.4rem 0.45rem;
		border-radius: 12px;
		background: oklch(0 0 0 / 0.14);
	}
	.pv-part-head {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 0.5rem;
		padding: 0 0.1rem;
		min-width: 0;
	}
	.pv-part-name {
		flex: none;
		font-size: 0.8em;
		opacity: 0.7;
	}
	.pv-part-face {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		font-size: 0.8em;
		opacity: 0.85;
		color: var(--petal-white, #fff);
	}
	.pv-sample-line {
		margin: 0;
		padding: 0.3rem 0.5rem;
		border-radius: 9px;
		background: oklch(0 0 0 / 0.22);
		overflow-wrap: anywhere;
	}
	.pv-refused {
		opacity: 0.8;
	}
	/* my entries: each chip a small entry in the shape it names, on the page's own dark */
	.pv-entries {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 0.3rem;
	}
	.pv-entry {
		min-width: 0;
		padding: 0.35rem;
		border-radius: 12px;
		border: 1px solid var(--edge-soft, #2a2433);
		background: var(--obsidian, #0a0710);
		color: inherit;
		touch-action: manipulation;
		transition: border-color 120ms;
	}
	.pv-entry-sample {
		display: flex;
		align-items: center;
		min-height: 2.25rem;
		color: var(--mist, #cbbfd0); /* the shape at its full strength, only the word waits */
	}
	.pv-phone .pv-entry-sample {
		min-height: 2.75rem;
	}
	.pv-entry:hover,
	.pv-entry:focus-visible {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.4);
		outline: none;
	}
	.pv-entry.on {
		border-color: oklch(0.711 0.214 var(--p-h-accent, 352) / 0.7);
	}
	.pv-entry.on .pv-entry-sample {
		color: var(--petal-white, #fff);
	}
	/* the shape she picked, both of them at once: one entry of hers over a field, on the page's own dark */
	.pv-scene {
		display: flex;
		flex-direction: column;
		gap: 0.6rem;
		padding: 0.6rem;
		border-radius: 12px;
		background: var(--obsidian, #0a0710);
	}
	.pv-scene-her {
		align-self: flex-end;
		max-width: 88%;
		margin: 0;
	}
	.pv-scene-field {
		margin: 0;
		padding: 0.6rem 0.85rem;
	}
	/* the dusk: both edges in two small windows at their true size, then its three dials */
	.pv-panes {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 0.3rem;
	}
	.pv-pane {
		position: relative;
		display: flex;
		flex-direction: column;
		height: 12rem; /* past the furthest a dusk reaches, so some of every window is in clear air */
		padding: 0 0.55rem;
		overflow: hidden;
		border-radius: 9px;
		background: var(--obsidian, #0a0710);
	}
	/* the line at the edge is half out of sight, as when she scrolls (its letters stop 1 px short of it: an edge falls
	   between two pixels, and none may show in the crack) · at the other end the words stop on a whole line */
	.pv-pane p {
		display: flex;
		flex: none;
		max-height: round(down, 11.5rem + 0.55lh, 1lh);
		margin: -0.55lh 0 0;
		overflow: hidden;
		overflow-wrap: anywhere;
		clip-path: inset(calc(0.55lh + 1px) 0 0);
	}
	.pv-pane[data-petal-dusk-sample='foot'],
	.pv-pane[data-petal-dusk-sample='foot'] p {
		justify-content: flex-end;
	}
	.pv-pane[data-petal-dusk-sample='foot'] p {
		flex-direction: column;
		margin: 0 0 -0.55lh;
		clip-path: inset(0 0 calc(0.55lh + 1px));
	}
	.pv-dial {
		display: grid;
		grid-template-columns: auto 1fr auto;
		align-items: center;
		gap: 0.1rem 0.4rem;
	}
	.pv-dial > .pv-step-name {
		grid-column: 1 / 3;
	}
	.pv-dial-val {
		padding-right: 0.2rem;
		text-align: right;
	}
	.pv-slide {
		--thumb: 1.25rem;
		--line: linear-gradient(
			90deg,
			oklch(0.711 0.214 var(--p-h-accent, 352) / 0.75) calc(var(--thumb) / 2 + (100% - var(--thumb)) * var(--at, 1)),
			oklch(1 0 0 / 0.12) 0
		);
		appearance: none;
		-webkit-appearance: none;
		width: 100%;
		min-width: 0;
		height: 2.25rem; /* all of it takes a tap, not only its thin line */
		margin: 0;
		background: transparent;
		cursor: pointer;
		touch-action: pan-y; /* a slide along it moves it, up and down still scrolls her sheet */
	}
	.pv-phone .pv-slide {
		--thumb: 1.6rem;
		height: 2.75rem;
	}
	.pv-slide::-webkit-slider-runnable-track {
		height: 4px;
		border-radius: 999px;
		background: var(--line);
	}
	.pv-slide::-moz-range-track {
		height: 4px;
		border-radius: 999px;
		background: var(--line);
	}
	.pv-slide::-webkit-slider-thumb {
		-webkit-appearance: none;
		width: var(--thumb);
		height: var(--thumb);
		margin-top: calc((4px - var(--thumb)) / 2);
		border: 0;
		border-radius: 999px;
		background: oklch(0.83 0.12 var(--p-h-accent, 352));
		box-shadow: 0 0 0 3px var(--obsidian, #15111b);
	}
	.pv-slide::-moz-range-thumb {
		width: var(--thumb);
		height: var(--thumb);
		border: 0;
		border-radius: 999px;
		background: oklch(0.83 0.12 var(--p-h-accent, 352));
		box-shadow: 0 0 0 3px var(--obsidian, #15111b);
	}
	.pv-slide:focus-visible {
		outline: none;
	}
	.pv-slide:focus-visible::-webkit-slider-thumb {
		box-shadow:
			0 0 0 3px var(--obsidian, #15111b),
			0 0 0 5px oklch(0.711 0.214 var(--p-h-accent, 352) / 0.6);
	}
	.pv-slide:focus-visible::-moz-range-thumb {
		box-shadow:
			0 0 0 3px var(--obsidian, #15111b),
			0 0 0 5px oklch(0.711 0.214 var(--p-h-accent, 352) / 0.6);
	}
	.pv-step {
		display: grid;
		grid-template-columns: 1fr auto 3.4rem auto;
		align-items: center;
		gap: 0.3rem;
	}
	.pv-step-weight {
		grid-template-columns: 1fr auto auto 3.4rem auto; /* the look's chip before her steppers */
	}
	.pv-follow {
		padding: 0.25rem 0.45rem;
		font-size: 0.85em; /* a computer's sheet is narrow: her row's name stays whole beside it */
		white-space: nowrap;
	}
	.pv-phone .pv-follow {
		padding: 0.25rem 0.75rem;
		font-size: 1em;
	}
	.pv-step-name {
		padding-left: 0.2rem;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.pv-btn {
		width: 2.75rem;
		font-size: 1.15em;
		line-height: 1;
	}
	.pv-phone .pv-btn {
		width: 3.25rem;
	}
	.pv-btn:disabled {
		opacity: 0.3;
	}
	.pv-val {
		text-align: center;
		font-variant-numeric: tabular-nums;
		color: var(--petal-white, #fff);
	}
	.pv-ink {
		position: relative;
		width: 2.25rem;
		height: 2.25rem;
		border-radius: 999px;
		border: 2px solid var(--edge-soft, #2a2433);
		background: var(--ink, #fff);
		touch-action: manipulation;
	}
	.pv-phone .pv-ink {
		width: 2.75rem;
		height: 2.75rem;
	}
	.pv-ink.on {
		border-color: oklch(0.8 0.16 var(--p-h-accent, 352));
		box-shadow: 0 0 0 2px oklch(0.711 0.214 var(--p-h-accent, 352) / 0.35);
	}
	.pv-ink-any {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		background:
			linear-gradient(var(--ink, #fff), var(--ink, #fff)) center / 40% 40% no-repeat,
			conic-gradient(#ff9fd2, #d9b8ff, #a7d8ff, #b8ffd0, #fff3a7, #ff9fd2);
		cursor: pointer;
	}
	.pv-ink-any input {
		position: absolute;
		inset: 0;
		opacity: 0;
		width: 100%;
		height: 100%;
		cursor: pointer;
	}
	.pv-voice {
		width: 100%;
		padding: 0.25rem 0.5rem;
		font-size: 0.95em;
	}
	@media (prefers-reduced-motion: reduce) {
		.pv-look,
		.pv-font,
		.pv-name,
		.pv-small,
		.pv-btn,
		.pv-entry,
		.pv-voice {
			transition: none;
		}
	}
</style>
