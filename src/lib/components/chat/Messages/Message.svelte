<script lang="ts">
	import { toast } from 'svelte-sonner';

	import { tick, getContext, onMount, createEventDispatcher } from 'svelte';
	import type { Writable } from 'svelte/store';
	const dispatch = createEventDispatcher();
	const i18n: Writable<any> = getContext('i18n'); // typed (A30): the pull's chip speaks through it

	import { settings } from '$lib/stores';
	import { copyToClipboard, isInternalMessage, needsDateSeparator } from '$lib/utils';

	import DateSeparator from '$lib/components/common/DateSeparator.svelte';
	import MultiResponseMessages from './MultiResponseMessages.svelte';
	import PetalPick from './PetalPick.svelte'; // 🍒 A29 · two replies, one tap
	import PetalFusion from './PetalFusion.svelte'; // 🌕 A34 · the fusion check: three moons, now and then
	import PetalSleepCheck from './PetalSleepCheck.svelte'; // 😴 A61b · the sleep watcher's guess, right or wrong
	import { endLine, openPick, pickGlow, pickGlowOn, revealOf } from '$lib/utils/petal-pick';
	import { petalHand } from '$lib/utils/petal-hands'; // 🖐️ A59 · her hands: the key e, the aside mark
	import ResponseMessage from './ResponseMessage.svelte';
	import UserMessage from './UserMessage.svelte';
	import PetalCloudPair from './PetalCloudPair.svelte'; // ☁️ A-CLOUD · Petal summoned in a room: one pair behind an 👁
	import { pairOpen, pairState } from '$lib/utils/petal-cloud';
	import PetalIcon from '$lib/components/petal/PetalIcon.svelte'; // 🧹 A-NOEMOJI

	export let chatId;
	export let selectedModels: string[] = [];
	export let idx = 0;

	export let history: any; // typed (A29): the pick reads and binds it
	export let messageId;

	export let user;

	export let setInputText: Function = () => {};
	export let gotoMessage;
	export let showPreviousMessage;
	export let showNextMessage;
	export let updateChat;

	export let editMessage;
	export let saveMessage;
	export let deleteMessage;
	export let rateMessage;
	export let actionMessage;
	export let submitMessage;

	export let regenerateResponse;
	export let continueResponse;
	export let mergeResponses;

	export let addMessages;
	export let onToolCallResolved: Function = () => {};
	export let forkHandler: Function | null = null;
	export let triggerScroll;
	export let readOnly = false;
	export let writeAccess = false;
	export let allowDelete = true;
	export let allowToolApproval: boolean = false;
	export let compactPreview = false;
	export let editCodeBlock = true;
	export let topPadding = false;
	export let onInsertToNote: ((content: string) => void) | null = null;
	export let onOpenPreview: ((code?: string) => void) | null = null;
	export let onOpenPath: ((path: string, modelId?: string) => void) | null = null;

	// 🍒 A29 · a pick still waiting on this turn shows both replies (never in previews or shared views),
	// across the whole chat area: two real columns (A29b)
	$: pick = compactPreview || readOnly ? null : openPick(history, messageId);
	// ☁️ A-CLOUD · her summons and Petal's reply in a room: folded into one row once Petal is done
	$: cloudPair = compactPreview ? null : pairState(history, messageId, $pairOpen);
	// 🍒 A30 · an arm, after her 💗 (never before: revealOf is null while the pair is open), each side's pull in one
	// quiet line under the reply · never in previews or shared views (as the pick)
	$: reveal = compactPreview || readOnly ? null : revealOf(history, messageId);
	// 🍒 A52 · a pick that ended unpicked (she kept one side, or it dissolved): one quiet line under it, stamped on
	// both replies, so a reload still says why · never in previews or shared views
	$: pickEnd = compactPreview || readOnly || pick ? null : endLine(history, messageId);

	// Shown at the top of the reply to it.
	$: shownInReply =
		isInternalMessage(history.messages[messageId]) &&
		history.messages[messageId].childrenIds?.length > 0;

	// Compare against the parent in history, as older messages may not be rendered yet.
	const showsDateSeparator = (history: any, messageId: string) => {
		const message = history.messages[messageId];
		if (!message?.timestamp || isInternalMessage(message)) return false;

		const visited = new Set([messageId]);
		let previous = history.messages[message.parentId];
		while (previous && (!previous.timestamp || isInternalMessage(previous))) {
			if (visited.has(previous.id)) return false;
			visited.add(previous.id);
			previous = history.messages[previous.parentId];
		}

		if (!previous) return true;
		return needsDateSeparator(
			message.timestamp * 1000,
			previous.timestamp * 1000,
			(previous.meta?.response_ended_at ?? previous.timestamp) * 1000
		);
	};

	$: dateSeparator = !compactPreview && showsDateSeparator(history, messageId);

	// Keep the latest turn's real height when assigning a chat ID remounts the message list, and once
	// it is no longer the latest: virtualizing it on screen blanks it before it is drawn again.
	let wasCurrentTurn = false;
	$: if (
		messageId === history.currentId ||
		messageId === history.messages[history.currentId]?.parentId
	)
		wasCurrentTurn = true;

	// WebKit's content-visibility implementation has paint bugs that leave
	// on-screen messages blank (#26712), so skip virtualization there
	// iOS WebViews and home screen apps carry no Safari token, hence the vendor check
	const isWebKit =
		navigator.vendor === 'Apple Computer, Inc.' ||
		/^((?!chrome|android).)*safari/i.test(navigator.userAgent);

	// Firefox scroll anchoring ignores content-visibility height changes, so scrolling up jumps
	const isFirefox = /firefox/i.test(navigator.userAgent);
</script>

<div
	role="listitem"
	aria-live={messageId === history.currentId ? 'polite' : undefined}
	class="flex flex-col justify-between px-3.5 mb-3 w-full {($settings?.widescreenMode ?? null) || pick
		? 'max-w-full'
		: 'max-w-[58rem]'} mx-auto rounded-lg group message-listitem"
	class:hidden={shownInReply || !!cloudPair?.hide}
	class:message-virtualized={!isWebKit && !isFirefox && !wasCurrentTurn}
	class:petal-picked-glow={$pickGlow === messageId}
	use:pickGlowOn={messageId}
	use:petalHand={{ chatId, messageId, enabled: !compactPreview && !readOnly, label: $i18n.t('set aside · Petal doesn’t receive it') }}
>
	{#if history.messages[messageId]}
		{#if dateSeparator}
			<DateSeparator timestamp={history.messages[messageId].timestamp * 1000} />
		{/if}

		{#if cloudPair?.head}
			<PetalCloudPair {chatId} bind:history state={cloudPair} />
		{/if}
		{#if cloudPair?.head && cloudPair.folded}
			<!-- ☁️ folded: the row above stands for the pair -->
		{:else if history.messages[messageId].role === 'user'}
			<UserMessage
				{user}
				{chatId}
				{history}
				{messageId}
				isFirstMessage={idx === 0}
				siblings={history.messages[messageId].parentId !== null
					? (history.messages[history.messages[messageId].parentId]?.childrenIds ?? [])
					: (Object.values(history.messages)
							.filter((message) => message.parentId === null)
							.map((message) => message.id) ?? [])}
				{gotoMessage}
				{showPreviousMessage}
				{showNextMessage}
				{editMessage}
				{deleteMessage}
				{allowDelete}
				{readOnly}
				{writeAccess}
				{compactPreview}
				{editCodeBlock}
				{topPadding}
			/>
		{:else if pick}
			<PetalPick
				{chatId}
				bind:history
				pair={pick}
				{selectedModels}
				{setInputText}
				{updateChat}
				{editMessage}
				{saveMessage}
				{rateMessage}
				{actionMessage}
				{deleteMessage}
				{submitMessage}
				{continueResponse}
				{regenerateResponse}
				{addMessages}
				{onToolCallResolved}
				{forkHandler}
				{allowDelete}
				{allowToolApproval}
				{editCodeBlock}
				{topPadding}
				{onInsertToNote}
			/>
		{:else if compactPreview || (history.messages[history.messages[messageId].parentId]?.models?.length ?? 1) === 1}
			<ResponseMessage
				{chatId}
				{history}
				{messageId}
				{selectedModels}
				isLastMessage={messageId === history.currentId}
				siblings={history.messages[history.messages[messageId].parentId]?.childrenIds ?? []}
				{setInputText}
				{gotoMessage}
				{showPreviousMessage}
				{showNextMessage}
				{updateChat}
				{editMessage}
				{saveMessage}
				{rateMessage}
				{actionMessage}
				{submitMessage}
				{deleteMessage}
				{allowDelete}
				{allowToolApproval}
				{continueResponse}
				{regenerateResponse}
				{addMessages}
				{onToolCallResolved}
				{forkHandler}
				{readOnly}
				{compactPreview}
				{editCodeBlock}
				{topPadding}
				{onInsertToNote}
				{onOpenPreview}
				{onOpenPath}
				{writeAccess}
			/>
			{#if reveal}
				<!-- under the reply's own words: past its avatar where the chat is wide enough to show one -->
				<div class="petal-pull-reveal pl-1 @lg:pl-10" data-pick-reveal={messageId}>
					<span class="pr-ico" aria-hidden="true"><PetalIcon name="pick" className="size-3" /></span>
					<span class:pr-chosen={reveal.chosen === 'mine'} data-pull-side="mine"
						>{#if reveal.chosen === 'mine'}<span class="pr-ico pr-heart" role="img" aria-label={$i18n.t('your pick')}
								><PetalIcon name="heart" className="size-3" /></span
							>{' '}{/if}{reveal.mine}</span
					>
					<span class="pr-dot" aria-hidden="true">·</span>
					<span class="pr-dim">{$i18n.t('its sibling')}</span>
					<span class:pr-chosen={reveal.chosen === 'other'} data-pull-side="other"
						>{#if reveal.chosen === 'other'}<span class="pr-ico pr-heart" role="img" aria-label={$i18n.t('your pick')}
								><PetalIcon name="heart" className="size-3" /></span
							>{' '}{/if}{reveal.other}</span
					>
				</div>
			{/if}
			{#if pickEnd}
				<div class="petal-pick-end pl-1 @lg:pl-10" data-pick-end={messageId}>
					<span class="pr-ico" aria-hidden="true"><PetalIcon name="pick" className="size-3" /></span>
					<span>{pickEnd}</span>
				</div>
			{/if}
			{#if !compactPreview && !readOnly && history.messages[messageId]?.petal_fusion}
				<!-- 🌕 A34 · a fusion check asked under this reply: its card, then her tiny moon (never in a pick) -->
				<PetalFusion {chatId} message={history.messages[messageId]} />
			{/if}
			{#if !compactPreview && !readOnly && history.messages[messageId]?.petal_sleep}
				<!-- 😴 A61b · the sleep watcher thought she was asleep: right or wrong (never in a pick) -->
				<PetalSleepCheck {chatId} message={history.messages[messageId]} />
			{/if}
		{:else}
			{#key messageId}
				<MultiResponseMessages
					bind:history
					{chatId}
					{messageId}
					{selectedModels}
					isLastMessage={messageId === history?.currentId}
					{setInputText}
					{updateChat}
					{editMessage}
					{saveMessage}
					{rateMessage}
					{actionMessage}
					{submitMessage}
					{deleteMessage}
					{allowDelete}
					{allowToolApproval}
					{continueResponse}
					{regenerateResponse}
					{mergeResponses}
					{triggerScroll}
					{addMessages}
					{onToolCallResolved}
					{forkHandler}
					{readOnly}
					{compactPreview}
					{editCodeBlock}
					{topPadding}
					{onInsertToNote}
					{onOpenPreview}
					{onOpenPath}
					{writeAccess}
				/>
			{/key}
			{#if pickEnd}
				<!-- 🍒 A52 · the pick dissolved into the side-by-side view: why, once, under the pair -->
				<div class="petal-pick-end pl-1" data-pick-end={messageId}>
					<span class="pr-ico" aria-hidden="true"><PetalIcon name="pick" className="size-3" /></span>
					<span>{pickEnd}</span>
				</div>
			{/if}
		{/if}
	{/if}
</div>

<style>
	/* Browser-native virtualization: skip rendering of off-screen messages
	   without destroying their component trees. Replaces the JS-based
	   culling that caused catastrophic mount/destroy thrashing. */
	.message-virtualized {
		content-visibility: auto;
		contain-intrinsic-size: auto 150px;
	}

	/* 🖐️ A59 · a message she set aside: quieter, never hidden (its eye, still in sight, says so and brings it back) */
	.message-listitem:global([data-petal-aside]) > :global(*) {
		opacity: 0.5;
		transition: opacity 0.2s ease;
	}
	.message-listitem:global([data-petal-aside]:hover) > :global(*),
	.message-listitem:global([data-petal-aside]:focus-within) > :global(*) {
		opacity: 0.85;
	}
	.message-listitem:global(:focus) {
		outline: none;
	}
	.message-listitem:global(:focus-visible) {
		outline: 1px solid oklch(0.711 0.214 var(--p-h-accent, 352) / 0.35);
		outline-offset: 2px;
	}
	/* 🍒 A52 · why a pick ended unpicked: one still line in the chat's quiet tones, under the pair */
	.petal-pick-end {
		display: flex;
		align-items: baseline;
		gap: 0.35rem;
		margin: -0.15rem 0 0.25rem;
		font-size: 0.72rem;
		line-height: 1.3;
		color: var(--mist, #9a8f98);
	}
	/* 🍒 A30 · an arm's pulls, after her pick: one still line in the chat's quiet tones */
	.petal-pull-reveal {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 0.35rem;
		margin: -0.15rem 0 0.25rem;
		font-size: 0.72rem;
		line-height: 1.3;
		color: var(--mist, #9a8f98);
	}
	.petal-pull-reveal .pr-dim {
		opacity: 0.75;
	}
	.petal-pull-reveal .pr-chosen {
		color: var(--pearl, inherit);
	}
	/* 🧹 A-NOEMOJI · the outline pictures in these quiet lines sit on the words' middle */
	.pr-ico {
		display: inline-flex;
		align-self: center;
		vertical-align: middle;
	}
	.pr-heart {
		color: oklch(0.8 0.14 var(--p-h-accent, 352));
	}
	/* 🍒 A29 · the chosen reply glows once, quietly: one opacity fade on a still ring (compositor only),
	   paused while the page is hidden or off her screen (A35, it glows on from there), gone when it ends */
	.petal-picked-glow {
		position: relative;
	}
	.petal-picked-glow::after {
		content: '';
		position: absolute;
		inset: 0;
		border-radius: 1rem;
		box-shadow:
			0 0 0 1px oklch(0.711 0.214 var(--p-h-accent, 352) / 0.45),
			0 0 24px oklch(0.711 0.214 var(--p-h-accent, 352) / 0.3);
		opacity: 0;
		pointer-events: none;
		animation: petal-picked 1.6s ease-out 1;
	}
	:global(html[data-petal-hidden]) .petal-picked-glow::after {
		animation-play-state: paused;
	}
	@keyframes petal-picked {
		22% {
			opacity: 1;
		}
		100% {
			opacity: 0;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.petal-picked-glow::after {
			animation-duration: 1ms;
		}
	}
</style>
