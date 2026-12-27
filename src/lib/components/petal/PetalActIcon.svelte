<script lang="ts">
	// 🧹 A-NOEMOJI · a reply-row action's own picture, for the heart's list of them: the very drawing its button wears on
	// the row (OWUI's icons, the fork's own for its own actions), so the list and the row read alike
	import EditPencil from '$lib/components/layout/Sidebar/icons/EditPencil.svelte';
	import Copy from '$lib/components/layout/Sidebar/icons/Copy.svelte';
	import Trash from '$lib/components/layout/Sidebar/icons/Trash.svelte';
	import Sparkles from '$lib/components/layout/Sidebar/icons/Sparkles.svelte';
	import PetalIcon from './PetalIcon.svelte';

	export let id: string;
	export let className = 'size-4';
</script>

{#if id === 'edit'}
	<EditPencil {className} />
{:else if id === 'copy'}
	<Copy {className} />
{:else if id === 'delete'}
	<Trash {className} />
{:else if id === 'actions'}
	<Sparkles {className} />
{:else if id === 'mend'}
	<PetalIcon name="mend" {className} />
{:else if id === 'code'}
	<PetalIcon name="zip" {className} />
{:else if id === 'flag'}
	<PetalIcon name="flag" {className} />
{:else if id === 'replay'}
	<PetalIcon name="replay" {className} />
{:else}
	<svg class={className} aria-hidden="true" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
		{#if id === 'note'}
			<path d="M19 19L6 6M6 6L6 18.48M6 6L18.48 6" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
		{:else if id === 'aside'}
			<path
				stroke="currentColor"
				stroke-linecap="round"
				stroke-linejoin="round"
				d="M2.04 12.32a1.01 1.01 0 0 1 0-.64C3.42 7.51 7.36 4.5 12 4.5c4.64 0 8.57 3.01 9.96 7.18.07.21.07.43 0 .64C20.58 16.49 16.64 19.5 12 19.5c-4.64 0-8.57-3.01-9.96-7.18Z"
			/>
			<path stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
		{:else if id === 'read'}
			<path
				d="M1 13.8571V10.1429C1 9.03829 1.89543 8.14286 3 8.14286H5.9C6.09569 8.14286 6.28708 8.08544 6.45046 7.97772L12.4495 4.02228C13.1144 3.5839 14 4.06075 14 4.85714V19.1429C14 19.9392 13.1144 20.4161 12.4495 19.9777L6.45046 16.0223C6.28708 15.9146 6.09569 15.8571 5.9 15.8571H3C1.89543 15.8571 1 14.9617 1 13.8571Z"
				stroke="currentColor"
			/>
			<path d="M17.5 7.5C17.5 7.5 19 9 19 11.5C19 14 17.5 15.5 17.5 15.5" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
			<path d="M20.5 4.5C20.5 4.5 23 7 23 11.5C23 16 20.5 18.5 20.5 18.5" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
		{:else if id === 'orbit'}
			<path
				d="M12 2.5C12.7 7.8 16.2 11.3 21.5 12C16.2 12.7 12.7 16.2 12 21.5C11.3 16.2 7.8 12.7 2.5 12C7.8 11.3 11.3 7.8 12 2.5Z"
				stroke="currentColor"
				stroke-linejoin="round"
			/>
			<path d="M19 3.5V6.5M17.5 5H20.5" stroke="currentColor" stroke-linecap="round" />
		{:else if id === 'eyes'}
			<path
				d="M2.5 12C4.6 7.6 8 5.5 12 5.5C16 5.5 19.4 7.6 21.5 12C19.4 16.4 16 18.5 12 18.5C8 18.5 4.6 16.4 2.5 12Z"
				stroke="currentColor"
				stroke-linejoin="round"
			/>
			<circle cx="12" cy="12" r="3.25" stroke="currentColor" />
		{:else if id === 'info'}
			<path d="M12 11.5V16.5" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
			<path d="M12 7.51L12.01 7.49889" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
			<path
				d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z"
				stroke="currentColor"
				stroke-linecap="round"
				stroke-linejoin="round"
			/>
		{:else if id === 'fork'}
			<g transform="rotate(90 12 12)">
				<path d="M17 7C18.1046 7 19 6.10457 19 5C19 3.89543 18.1046 3 17 3C15.8954 3 15 3.89543 15 5C15 6.10457 15.8954 7 17 7Z" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M7 7C8.10457 7 9 6.10457 9 5C9 3.89543 8.10457 3 7 3C5.89543 3 5 3.89543 5 5C5 6.10457 5.89543 7 7 7Z" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M7 21C8.10457 21 9 20.1046 9 19C9 17.8954 8.10457 17 7 17C5.89543 17 5 17.8954 5 19C5 20.1046 5.89543 21 7 21Z" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M7 7V17" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M17 7V8C17 10.5 15 11 15 11L9 13C9 13 7 13.5 7 16V17" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
			</g>
		{:else if id === 'thumbs'}
			<path
				d="M16.4724 20H4.1C3.76863 20 3.5 19.7314 3.5 19.4V9.6C3.5 9.26863 3.76863 9 4.1 9H6.86762C7.57015 9 8.22116 8.6314 8.5826 8.02899L11.293 3.51161C11.8779 2.53688 13.2554 2.44422 13.9655 3.33186C14.3002 3.75025 14.4081 4.30635 14.2541 4.81956L13.2317 8.22759C13.1162 8.61256 13.4045 9 13.8064 9H18.3815C19.7002 9 20.658 10.254 20.311 11.5262L18.4019 18.5262C18.1646 19.3964 17.3743 20 16.4724 20Z"
				stroke="currentColor"
				stroke-linecap="round"
			/>
			<path d="M7 20L7 9" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
		{:else if id === 'continue'}
			<path
				d="M6.90588 4.53682C6.50592 4.2998 6 4.58808 6 5.05299V18.947C6 19.4119 6.50592 19.7002 6.90588 19.4632L18.629 12.5162C19.0211 12.2838 19.0211 11.7162 18.629 11.4838L6.90588 4.53682Z"
				stroke="currentColor"
				stroke-linecap="round"
				stroke-linejoin="round"
			/>
		{:else if id === 'regenerate'}
			<g transform="translate(12 12) scale(0.857) translate(-12 -12)">
				<path d="M21.1679 8C19.6247 4.46819 16.1006 2 11.9999 2C6.81459 2 2.55104 5.94668 2.04932 11" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M17 8H21.4C21.7314 8 22 7.73137 22 7.4V3" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M2.88146 16C4.42458 19.5318 7.94874 22 12.0494 22C17.2347 22 21.4983 18.0533 22 13" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M7.04932 16H2.64932C2.31795 16 2.04932 16.2686 2.04932 16.6V21" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" />
			</g>
		{:else}
			<circle cx="12" cy="12" r="1.25" fill="currentColor" />
		{/if}
	</svg>
{/if}
