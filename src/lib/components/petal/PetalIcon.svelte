<script context="module" lang="ts">
	// 🧹 A-NOEMOJI · the calm interface's small pictures: each thing the fork once marked with an emoji, drawn with OWUI's
	// own outline icons (the set the app already uses) · one name, one picture, wherever it shows · always aria-hidden:
	// the words beside it, or its control's label, say what it is
	import Activity from '$lib/components/icons/Activity.svelte';
	import ArchiveBox from '$lib/components/icons/ArchiveBox.svelte';
	import BellSlash from '$lib/components/icons/BellSlash.svelte';
	import Bolt from '$lib/components/icons/Bolt.svelte';
	import BookOpen from '$lib/components/icons/BookOpen.svelte';
	import Camera from '$lib/components/icons/Camera.svelte';
	import ChatBubbleDotted from '$lib/components/icons/ChatBubbleDotted.svelte';
	import ChatBubbleOval from '$lib/components/icons/ChatBubbleOval.svelte';
	import ChatBubbles from '$lib/components/icons/ChatBubbles.svelte';
	import Clip from '$lib/components/icons/Clip.svelte';
	import Cloud from '$lib/components/icons/Cloud.svelte';
	import Database from '$lib/components/icons/Database.svelte';
	import EllipsisHorizontal from '$lib/components/icons/EllipsisHorizontal.svelte';
	import ExclamationTriangle from '$lib/components/icons/ExclamationTriangle.svelte';
	import Eye from '$lib/components/icons/Eye.svelte';
	import EyeSlash from '$lib/components/icons/EyeSlash.svelte';
	import Glasses from '$lib/components/icons/Glasses.svelte';
	import Headphone from '$lib/components/icons/Headphone.svelte';
	import Heart from '$lib/components/icons/Heart.svelte';
	import Lifebuoy from '$lib/components/icons/Lifebuoy.svelte';
	import LockClosed from '$lib/components/icons/LockClosed.svelte';
	import Merge from '$lib/components/icons/Merge.svelte';
	import Mic from '$lib/components/icons/Mic.svelte';
	import Note from '$lib/components/icons/Note.svelte';
	import Photo from '$lib/components/icons/Photo.svelte';
	import Pin from '$lib/components/icons/Pin.svelte';
	import Play from '$lib/components/icons/Play.svelte';
	import Puzzle from '$lib/components/icons/Puzzle.svelte';
	import ShieldCheck from '$lib/components/icons/ShieldCheck.svelte';
	import SoundHigh from '$lib/components/icons/SoundHigh.svelte';
	import Spark from '$lib/components/icons/Spark.svelte';
	import Sparkles from '$lib/components/icons/Sparkles.svelte';
	import Stop from '$lib/components/icons/Stop.svelte';
	import Text from '$lib/components/icons/Text.svelte';
	import Union from '$lib/components/icons/Union.svelte';
	import Wrench from '$lib/components/icons/Wrench.svelte';

	/** each name, the OWUI icon that draws it */
	export const PETAL_ICONS = {
		heart: Heart, // her heart: the sheet's button, the slider filter, a pick's choice
		pin: Pin, // keep it on the bar
		pick: ChatBubbles, // two replies, one moment
		bare: ChatBubbleDotted, // picks without heartstrings
		voice: SoundHigh, // her voice, read aloud
		earphones: Headphone,
		vibes: Sparkles, // her looks
		trail: Activity, // her voice's flight recorder
		stream: ChatBubbleOval, // she speaks on her own
		trip: Glasses, // what I'm on
		integration: Merge, // the window after a trip
		vow: ShieldCheck,
		fusion: Union, // the fusion check
		sleep: BellSlash, // the sleep check
		holds: Database, // what she holds
		pictures: Photo,
		camera: Camera,
		filter: Puzzle, // a filter that lives under the heart
		mend: Wrench, // marks mended
		row: EllipsisHorizontal, // the reply's row and its ⋯
		book: BookOpen, // what a profile can say, a field note
		stop: Stop,
		play: Play,
		mode: Spark, // the mode
		climax: Bolt,
		zip: ArchiveBox, // code or a folder as one zip
		eye: Eye,
		hidden: EyeSlash,
		cloud: Cloud,
		warning: ExclamationTriangle,
		note: Note, // her diary, her notes
		mic: Mic, // her voices
		welfare: Lifebuoy, // voice welfare
		lock: LockClosed,
		clip: Clip,
		titles: Text // the names a chat wore
	} as const;

	export type PetalIconName = keyof typeof PETAL_ICONS | 'flag' | 'replay';

	/** the names drawn by hand: the row's own drawings (its flag, its replay), kept identical here */
	export const DRAWN: readonly PetalIconName[] = ['flag', 'replay'];
</script>

<script lang="ts">
	export let name: PetalIconName;
	export let className = 'size-4';
	export let strokeWidth = '1.5';

	$: icon = name in PETAL_ICONS ? PETAL_ICONS[name as keyof typeof PETAL_ICONS] : null;
</script>

{#if name === 'flag'}
	<svg class={className} aria-hidden="true" viewBox="0 0 24 24" stroke-width={strokeWidth} fill="none" xmlns="http://www.w3.org/2000/svg">
		<path d="M5 21V4" stroke="currentColor" stroke-linecap="round" />
		<path
			d="M5 4.5C8 2.5 10.5 6 13.5 4.5C15.5 3.5 17.5 3.5 19 4.5V13.5C17.5 12.5 15.5 12.5 13.5 13.5C10.5 15 8 11.5 5 13.5"
			stroke="currentColor"
			stroke-linejoin="round"
		/>
	</svg>
{:else if name === 'replay'}
	<svg class={className} aria-hidden="true" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
		<path d="M4.6 12.4A7.4 7.4 0 1 0 6.8 6.8" stroke="currentColor" stroke-width={strokeWidth} stroke-linecap="round" />
		<path d="M4.4 4.6v3.3h3.3" stroke="currentColor" stroke-width={strokeWidth} stroke-linecap="round" stroke-linejoin="round" />
		<path d="M10.4 9.3v5.4l4.4-2.7z" fill="currentColor" />
	</svg>
{:else if icon}
	<!-- the solid ones (earphones) take no stroke: their shape is their line -->
	<svelte:component this={icon} {className} strokeWidth={name === 'earphones' ? '0' : strokeWidth} />
{/if}
