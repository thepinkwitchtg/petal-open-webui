<script lang="ts">
	// 🎀 A-DIARY · one of her marks (utils/petal-marks), or a trip's own emoji from her table, in her emoji font · always
	// aria-hidden: the words beside it say what it is
	import { MARKS, type PetalMarkName } from '$lib/utils/petal-marks';

	export let name: PetalMarkName | null = null;
	export let emoji = '✧'; // a trip's, when no name is given
	export let className = '';
</script>

<span class="petal-mark {className}" data-petal-mark={name ?? 'trip'} aria-hidden="true">{name ? MARKS[name] : emoji}</span>

<style>
	/* its own colours, whole: even inside a gradient's words, or on a row whose ink is quiet (an emoji takes its ink's
	   transparency) · nothing moves */
	.petal-mark {
		font-family: var(--font-emoji, 'SamsungColorEmoji'), sans-serif;
		font-style: normal;
		font-weight: 400;
		-webkit-text-fill-color: initial;
		-webkit-text-fill-color: rgb(from currentcolor r g b / 1);
	}
</style>
