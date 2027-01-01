/* ═══════════════════════════════════════════════════════════
   🌸 petal · hush  ·  v0.35 · open + reply + linger + pin + pulse + reflex + thumb · she writes it in
   the empty chat field whispers — and Petal writes the words.
   needs the server's hush block ≥ 0.28 (routers/tasks.py: her words from Petal Hush, the guard (off first),
   the quote flag, her markdown as marks, the facts by slot, her thumb answered live, her voice's pace, the
   size her dials were fitted at, and her dials honoured as she set them; the server's startup check reads this
   line and names an older block)

   v0.35 · her thumb answered at once again (A-FLUID, lily dec 31: "the thumbs hush not responding … a regression from our
          improvement of queuing and instant user feedback"):
          · the tap itself is answered in its own frame, in the field's own place: a small soft line over her field ("heard
            · …", data-petal-hush-sign), whatever holds the whisper back: "she writes it now", "… once the field is empty",
            "… once her voice has finished" · it leaves when the whisper's first letters land, or after a few seconds ·
            never a toast · the keep of v0.33/v0.34 still decides when and where the whisper lands, never whether her tap
            was heard (petalHush.heard({chatId, messageId}): the page calls it on the tap, before anything else)
          · only her message leaving counts as leaving: her Enter in the field (where Enter sends: never on a touch field,
            whose Enter writes a new line), the send arrow, and nothing else: her thumbs, the ✧, the 💗 or a scroll with
            her words in the field used to hold a reply's whisper up to 5 s · a key of hers after it says she stayed, as
            before (the app may take a while to empty her field, so no clock decides it)
   v0.34 · a few letters typed and erased never cost a reply its whisper (A-VIBES-e): it was let go at her first letter,
          and again as Petal finished, because her writing session outlives the letters she erases
          · her words in the field when the whisper is due (Petal done, her reply read): it waits, and is asked live once
            the field is empty again · letters typed and gone before that change nothing at all: it comes when it would have
          · the reading wait goes on under her first letters (she may be reading, not answering), and a key that writes
            nothing no longer ends it · she begins to write before the whisper's first letter: kept too, asked again (a
            line she already saw begin is hers, as before)
          · a message she sends, another reply asked for, another chat: it's over, that exchange has its own · her field
            empties a moment before her message leaves: nothing is asked in between (her Enter, her send button) · her
            thumb's whisper still comes first (the reply's is asked if hers brings none)
          · petalHush.status() says so ("reply waiting: kept until the field is empty"), loop().reply_kept too · watched
            by the field itself, as her thumb's: nothing polls

   v0.33 · her thumb's whisper is kept until she can see it (A-DIARY, lily dec 31: thumbs pressed while Petal spoke
          aloud and she was typing brought nothing):
          · her words in the field, or her voice reading to her: the whisper waits instead of letting go, and is asked
            live the moment the field is empty and her voice has finished plus her offset · a message she sends no longer
            lets it go: the field is empty then, so it comes while Petal writes · she begins to write before its first
            letter: it waits again (a line she already saw begin is hers, as before)
          · it waits as long as her queue stays fresh (hush.json queue_fresh_minutes, from her tap; the time her voice
            reads never counts), then lets go and the loop goes on · a newer thumb, her thumb taken back or another chat
            lets it go, as before
          · a race, gone: her thumb and her reply's whisper both waiting for her voice woke in the same instant, and
            whichever had begun to wait last took the field, so a thumb pressed early in a reading lost its whisper.
            her thumb comes first whatever the order; the reply's whisper is asked if hers brings no line
          · petalHush.status() says why it waits: "waiting: field not empty · her voice speaking"
          · the field is watched only while a whisper waits for it (it says when it empties, a message leaving included):
            nothing polls

   v0.32 · her quote's emoji, whole (A-SKIN): a bare ❤ (and every emoji of the basic plane, ☀ ☁ ✂ …) and a
          subdivision flag keep their own colours in her quote, as in her replies' (petal-quote.ts, the same rule)

   v0.31 · her dials are hers, and her listening comes first (A-HUSH-b, lily dec 27: "the artificial 10 max takes my
          sense of agency away"):
          · no clamp on the page any more: every dial the pool sends is used exactly as it came (linger_max any whole
            number: 0 = off, a very large one = as long as she's here · linger_growth from 1 up · the rest likewise).
            the server refuses only nonsense and says which and why (the pool's `dials`, the hush card in Settings
            → 🌸 Petal, petalHush.dials()); a page left with an older answer refuses the same nonsense, never clamps ·
            a wait longer than a browser timer can hold (about 24.8 days) sleeps in steps, never fires at once
          · a small line stays: a whisper holds at least her floor (hush.json linger_floor_s, 30 s) before a linger
            replaces it, beside her speaking time and her quiet (a short line's speaking time is a couple of seconds,
            so its quiet was her linger_after alone)
          · never mid listening: while her voice reads to her (the one voice thread: playing, loading the next
            sentence, or paused mid-way), no line appears: no new chat line, no reply whisper, no linger, no thumb
            whisper, no pool line chosen again, no whisper kept from earlier in a chat · each waits until her voice
            has finished plus her speak offset (the pool's speak.offset_s, hush.json speak_offset_s), then goes on.
            the thread says when it starts and stops (`petal:voice`, an event: nothing polls), and the server holds
            any ask while her voice says a reading is in flight anywhere (another tab, her phone, an app reading in
            her voice): {listening: true, retry_s}, the field keeps what it showed, and before asking again hush looks
            at the listening door (GET …/petal_hush/listening: nothing asked, her field untouched) until it says she's
            done · a line already being written when her voice begins writes its last letters; nothing new begins
          · presence on the right device: presence_min / presence_min_phone (0 on her phone: presence never blocks
            there, the phone closing itself is the guard) · presence_fade / presence_fade_phone (120 s, as before)

   v0.30 · a whisper she can read (A-VIBES-c, lily dec 24: the glass followed a long whisper down as it typed, so its
          start moved away before she had read it):
          · the glass never follows a whisper down. while a whisper types itself (live, or at her pace) the glass
            stays at its start: the rest arrives below, out of sight, until she scrolls herself (her wheel, her thumb,
            PageDown / PageUp in her empty field). once she has scrolled, the glass stays exactly where she put it
            while more arrives, and when the same line is drawn again (her field made anew, the quote door arriving
            late) · a new whisper begins at its top · the ink stays (her newest letters fade in wherever they land);
            nothing moves at rest
          · the pool's dials fitted to her field: max_chars / max_chars_phone were fitted at 15 px (the pool's
            fit_px), and her field is bigger now (18 on a computer, 20 on a phone, whatever she sets in 💗 vibes): a
            row holds max × fit_px ÷ her field's size characters (72 → 60 at 18, 44 → 33 at 20), so a pool line
            fits its rows as it did at 15, and one the grown field can't hold at her size stays quiet · read from
            her field each time a pool line is chosen, so a size she changes is followed at once · live whispers
            are never cut (the server keeps what it kept) · petalHush.fit() says the numbers · a pool line chosen
            before her field or her look reached the page is chosen again once they have (before it was seen)
          · the glass lives in her skin: under another theme it never draws (its words showed plain under her field
            there, and its rows moved the chat above it as they came and went); the dial still holds her line

   v0.29 · her look (A-VIBES, lily dec 24): her field wears the look's face at her words' size (her sent bubbles' own),
          the whisper in the look's ink and strength (white at 0.7, the skin's chat.css): a look worn, or its face
          arriving, places the glass again (its height from the field's new row, the empty field's rest with it)

   v0.28 · a whisper stays as long as she'd take to say it (A-BLOOM 2, lily dec 22: a long one faded before it was
          read): the linger's quiet is never shorter than her speaking time, the line's characters at her voice's
          pace (the pool's `speak`: her voice's tail.json, a hangul block ×3, never under 0.8 s) + a small offset
          (1.5 s), and never shorter than before either (linger_after × growth^n) · an older server: 0.065 s a
          character · loop().linger says both (need_s, speak_s)
          · her thumb taken back (petalHush.unthumb): a whisper still on its way for it lets go, the field shows what
            it said before, and the loop that thumb paused goes on

   v0.27 · OWUI 0.14 (REBASE-0.13.x): her browser's session is an http-only cookie and the localStorage token is gone
          · hush asks with her cookie (a bearer only from the native bridge, through window.petalSession) and knows
            she's signed in from the app, never from localStorage

   v0.26 · porcelain only where skin lives (A-SMALL 3, lily dec 20: a whisper showed 👁️, then a little square of skin
          before 🎀, on her phone):
          · a skin tone (🏻…🏿) stays only right after an emoji that can wear one (Emoji_Modifier_Base: 💅 👍 ✋ 🙏 …,
            less 👪, which has no toned form); after anything else (👁️, 🎀, a letter) or at the very start it leaves
          · every line she sees: live as it's written, her pool, a line kept from before, the rest line · her marks
            follow the letters that stay · the server mends her live lines the same way (block 0.25), this catches
            the lines it never saw

   v0.25 · her thumb's whisper lets go (HUSH-THUMB-c, lily dec 18: it stayed on forever):
          · it holds as long as any whisper does (her linger's quiet: linger_after seconds of her presence, counted
            only while the page is shown and focused), then hush goes on as after any whisper: the linger comes, and
            the loop carries on from there (a reply whisper after her message, the open line on a new chat)
          · a new thumb (or her note's save) while it holds: its whisper takes the field, and the hold starts over
            from that whisper
          · a thumb that brings no line (a miss, or Petal answered without one): the field goes back to what it
            showed, and the loop goes on where it was (the reading wait with the time it had left, the reply whisper
            she was writing, the linger's quiet)
          · a reply Petal is still writing keeps its whisper: her thumb on an older reply lets go only what is
            showing or being written in the field, never the ask that waits for that reply to finish, and no linger
            speaks before that reply's whisper
          · petalHush.loop(): what comes after the line she sees (the linger's quiet, the reading wait, a reply on
            its way), numbers only

   v0.24 · one typing for every live line (HUSH-THUMB-b, lily dec 17: her thumb's whisper landed all at once):
          · a live line is drawn by a typing head that follows her words as they arrive. when they come faster than
            a hand could show them (a whole whisper in one breath of the network, a long one in the glass), the head
            still types them in, never a block: open, reply, linger and her thumb alike
          · its pace is the pace her live lines stream at on this device (learned from them, kept as a number in
            'petal.hush.pace'), between 40 and 200 characters a second, through her Typing speed (Settings → 🌸 Petal
            → Typing: slow, natural, quick; at once draws each word the frame it lands, as before). a stream slower
            than that shows as it comes, so her usual lines look as they did
          · it is never more than 1.5 s behind what arrived (a long line quickens), and her line is whole when its
            last letter is drawn: the dial holds it then, and every pause counts from that moment
          · frames only while it types; hidden, it holds where it is (the hidden time never counts) and carries on
            from there when she's back
          · begin writing over it and it stops on the words you saw

   v0.23 · her thumb, answered live (HUSH-THUMB):
          · petalHush.thumb({chatId, messageId, model, note}): on her thumb (petal-thumbs, the moment she taps it)
            Petal writes a whisper right then, through the ask door, and it streams into the field with the same
            typing as every live line; whatever hush was showing or writing gives way. on her note's save it asks
            again with her note's words (the thumb itself never goes along). a new thumb lets the one in flight go
          · nothing is written ahead of time: while her model is away (or she's being tucked in) the field keeps what
            it showed, and hush asks again when the server says (retry_s), never a canned line; hidden, it waits for
            her to come back before asking again
          · a live line draws only while the page is shown: hidden, her words gather and nothing moves; back, the
            line is drawn where it has reached (every live line, the thumb's too)
          · answered, it pins as kind 'thumb' (the server records trains: false)
          · where she reads a long line is kept when the same line is drawn again: her field made anew as the page
            wakes, or the quote door arriving after her quote was written, no longer sends a line she watched being
            written back to its top (the full test run's "a long quote scrolls" flake: on a busy page her open quote
            was whole before the app installed the door, and the late redraw reset the glass to its top)

   v0.22 · a whisper is read whole, every emoji whole (A57, lily dec 11):
          · her marks are read in characters (as the server counts them) and drawn in the page's own units:
            an emoji before a bold or an italic no longer moves the mark's edge into a later emoji, whose two
            halves each drew a "�" (the "��" she saw where a 💗 was). her stream itself was already read on whole
            characters: the server's lines carry raw UTF-8 and the page decodes them with stream: true, so a
            character cut between two network chunks waits for its other half
          · past the rows her field grows to (6 now, the pool's grow_rows), the glass scrolls: her wheel or her
            thumb reads the rest, a tap still writes (the field is hers at once), and while Petal writes, her
            newest words stay in view unless she scrolled up to read. a soft fade where more of her words wait.
            the server keeps about 1,700 characters of her line (keep_rows 24 · keep_rows_phone 40) before it
            lets it go at a word

   v0.21 · her quote wears the honeyfeed (A54): a whisper quote (> "…") is her reply quotes' own display quote,
          the app's PetalQuote mounted in the glass through window.petalQuote: the same class, gradient range,
          glow, gloss and display face, and the same door (shared, never copied, so the two never drift apart),
          at her field's size and line height, bold. its light waits until her line is whole, then plays as a
          reply quote's does, and moves only while she can see it: still off screen, in a hidden tab, and under
          the words she's writing (the glass hides, the quote is veiled, and carries on from there once her
          field is empty). a page without the door keeps v0.20's gilded copy

   v0.20 · hush grows and speaks markdown (A53): a whisper is never pressed into a box. when her line runs
          past the field's row, the field grows to hold it (a smooth height, at most grow_rows rows, then the
          server lets it go at a word), and gives the height back the moment you type. her light markdown
          is drawn as she meant it: **bold**, *italic*, `code` (the server's marks: a raw * _ ` or > never
          shows, and a marker that never closes leaves its words plain), and a quote (> "…") wears the
          gradient of her display quotes, bold (the A52 pink is gone). all of it lives in the glass, a layer
          of its own over the empty field (chat.css v0.8); a plain line that fits one row stays the field's
          own placeholder, as before. the glass moves only while it changes: a step of her words lands (its
          newest letters fade in, as her ink does), the height eases once. at rest nothing runs

   v0.19 · a calmer hush (A52): every pause counts from the moment her line is whole (the next linger, how
          long it glowed before you answered, the stillness while it glowed): a line she took her time to
          write never eats into the quiet after it. a quote she writes (> "…") lands as a pink quote in the
          field (the server says quote: true; chat.css v0.7 draws it), never a raw >. with the server's
          measure (the default length guard) a line is never rewritten in front of you: whole words only,
          an ellipsis at most. each ask tells the server what you're doing right now, as facts only: her
          voice reading one of her replies to you (state, sentence, voice), and a pick open in front of
          you (its state, and on the phone the side you're on). your Petal Hush words decide what she
          does with them

   v0.18 · one screen alive (A49): with 0.13.4's tabs more than one chat field can be on the page (the
          page's chat under the phone's tabs drawer, a tab parked behind another): hush writes only in a
          field she can see (a chat screen that's alive, petal-screen) and the light runs only there.
          the dial left <html>: the whole line lives in one rule aimed at the chat fields themselves, so a
          line landing restyles those fields, never the whole page (on a long chat that was a full-page
          restyle per line: 55–75 ms here, ~4× on her phone). the console reads it where it lives now.

   v0.17 · you can see her write it (A48): on the rig Petal writes a whole whisper in about a
          tenth of a second, so a line drawn as it arrived landed in a few frames: to the eye,
          at once. each arrival now gets the touch her reply's words get: it lands legible but
          dimmer, and a light follows her words along the line, never more than 0.32 s behind
          the last letter that came (nothing is held back, nothing waits). the line's story is
          told in numbers: petalHush.why() says how the last line reached the field (live: its
          steps, how fast she wrote it, the server's own count; or why it came whole: the pool
          while live rests, a line kept for this chat, an older server that answered JSON, a
          model that answers whole). a new chat opened while her open line is still on its way
          keeps that line (it used to give way to the queue, whole).

   v0.16 · as she writes it (A47): a live line streams from the model into the field while
          Petal writes it (the server's {"stream": true}: each step the part of the line it is
          sure of), drawn once per frame and never behind what arrived; the instant her line is
          whole, the dial holds it. open mode asks live as you open a chat (the pool and any
          queued line only carry the room when she can't); after your message the server
          answers her reply's pace first ({"wait": "only"}), you read her, and then she writes
          her line live (begin answering first and nothing is asked); a linger streams too.
          a line written earlier (the pool, a line kept for this chat, the rest line, her
          thank-you) shows whole at once: nothing replays at a typing pace any more. begin
          writing over a line she's still writing and it stops where it was, her ask let go.

   v0.15 · chat tabs (A44): the field is the chat field on screen — the main one (#chat-input)
          or a chat tab's (chat-tab-input-…), never a note's. a tab mirrors its chat into the
          address, so open and reply mode follow the tab she's looking at, as on the landing.

   v0.14 · nothing appears pre-written (A33): every line types itself in through
          petal type (static/petal/type.js), paced to its length at her speed
          (Settings → 🌸 Petal → Typing), stepping on frames: it holds while the
          page is hidden and carries on when you're back, and a field drawn
          mid-way (a new page, the editor drawn again) starts empty instead of
          showing the whole line. her thank-you types in too, at once: whatever
          was typing stops cleanly where it was and her line starts from nothing.
   v0.13 · the reflex: petalHush.reflex(line) — her thank-you after your feedback
          (petal-thumbs, A27) takes the field at once, and whatever hush was
          showing or writing gives way (a reply whisper on its way, the reading
          wait, a linger). it stays until you type, like any whisper (nothing
          lingers over it); answered, it pins as 'thanks'.
          a line too long for one row of the field (a phone) gets a second row.
          answers false when it couldn't be seen (no 🌸 skin, no field, words
          already in the field): the caller says it another way.
   v0.12.2 · the gentle stop: while the launcher tucks Petal in, the server answers
          {gentle_stop: true} — a quiet rest (never a miss), the pool carries the room.
   v0.12.1 · temp chats ('temporary:…', the new upstream prefix) no longer ask
          for a reply whisper — same is_saved check the server uses.
   v0.12 · reading time: after her reply, the field rests on a quiet line
          (hush.json "reply_rest", default "write…") while you read her —
          her whisper waits about as long as her reply takes to read
          (what you couldn't already read while it streamed), then types
          itself in. the wait only counts while you're on the page; begin
          writing first and she stays out of your way.
          dials: reply_read_base (s) · reply_read_cps · reply_read_max (s).
   v0.12 · the pulse: every message you type carries how you wrote it —
          when you began, how long you wrote, typed / pasted / erased / sent,
          pauses, emptied fields, time looked away. numbers only, recorded
          privately against her reply (data/petal/hush-pulse.jsonl); the
          🌸 petal · pulse filter sets it in her system message. it rides
          with or without a whisper. dials: "pulse": false · pulse_pause (s).

   open  · on a new chat: a line from her queue (written earlier,
           so it's instant), refilled live in the background.
   reply · inside a chat: after you send, the server waits for
           her reply to finish, then she whispers from that
           exchange — through your reply lens. opening an older
           chat gets one too (reply_on_open), tied to where you
           left off.
   pool  · your lines arrive from /petal_hush/pool, signed-in
           only — your lenses are no longer public files.

   no timers while idle; one request per mode at a time; the
   GPU only works after Petal's reply is done. the only motion
   is her line writing itself in (~1s), then everything rests.
   typing is text arriving, not movement: it types with reduced
   motion too ('at once' in Settings shows each line whole).

   v0.3 · a failed ask rests until you navigate; 3 misses → pool only.
   v0.5 · the console window (status · ask · roll · trail · reset · debug).
   v0.6 · reply whispers · pool from the server · and privacy by design:
          status, trail and debug are numbers only (safe to paste);
          petalHush.peek() is the one door to the words, for your eyes.
   v0.7 · inside a chat the field stays silent while she writes —
          no dry pool lines (your reply_lines still play if you add them).
          every line she gives writes itself in, letter by letter.
   v0.11 · fits the field: every ask says phone or computer, and the server
          holds her to that device's max (hush.json max_chars / max_chars_phone).
          on a phone, pool lines too long for the field are skipped.
   v0.10 · the pin: the whisper you answered goes with your message.
          the moment you begin writing over her line, hush holds it
          (how long it glowed, its lingers, your device, how present
          you seemed); on send the server renders it through
          petal-lenses/hush-pin.txt, keeps a private record keyed to
          her reply (data/petal/hush-pins.jsonl, for the ledger), and
          the note rides at the bottom of your system message — under
          her persona, above your memories. never in your bubble.
          regenerations and edits carry no pin. dial: "pin": false.
   v0.9 · presence: a 0–100% guess that you're really here — computer:
          focus + how recently the mouse/keys stirred (fades over ~1 min);
          phone: high whenever the screen is on, touches lift it. below
          ~55% she doesn't linger into an empty room: she waits, and
          whispers the moment you stir. she's told the score too.
   v0.8.2 · the new-chat page lingers too — after her line shows there,
          the same quiet clock runs (open-linger lens on the server).
   v0.8.1 · presence also wakes on any sign of you (click, key, wheel,
          mouse) — some window managers swallow the window 'focus'.
   v0.8 · linger: after her whisper, if you stay quiet ~20s with the
          window focused (unfocused time doesn't count; a phone in hand
          does), she writes a new one knowing how long the hush has been.
          up to 3 per quiet stretch, each waiting twice as long. typing
          or sending resets her. no polling — focus events only.
          queued open lines expire (15 min) so time-aware lines stay true.
   ═══════════════════════════════════════════════════════════ */
(() => {
	if (window.__petalHush) return;
	window.__petalHush = true;

	const POOL_URL = '/api/v1/tasks/petal_hush/pool';
	const LISTEN_URL = '/api/v1/tasks/petal_hush/listening'; // v0.31 · her voice reading anywhere? (numbers only)
	const LEGACY_POOL_URL = '/static/petal/hush.json'; // only if the server has no pool yet
	const LIVE_URL = '/api/v1/tasks/petal_hush/completions';
	const PIN_URL = '/api/v1/tasks/petal_hush/pin';
	const PULSE_URL = '/api/v1/tasks/petal_hush/pulse';
	const K = { queue: 'petal.hush.queue', recent: 'petal.hush.recent', debug: 'petal.hush.debug' };
	const rawFetch = window.fetch.bind(window); // hush's own requests never pass the send-watcher

	/* lines + dials — filled from the pool */
	let mine = [];
	let petal = [];
	let replyAll = []; // v0.30 · her reply lines as the pool sent them (replyLines: the ones that fit her field now)
	let replyLines = [];
	let pool = []; // mine + petal, the open-mode fallback (v0.30: the ones that fit her field at its size now)
	let sources = null;
	let poolInfo = { loaded: false, from: null };
	let live = true;
	let cap = 2;
	let replyLive = true;
	let replyOnOpen = true;
	let lingerOn = true;
	let lingerAfter = 20; // seconds of focused quiet before she notices
	let lingerMax = 3; // lingers per quiet stretch
	let lingerGrowth = 2; // each next one waits this many times longer
	// v0.28 · her speaking time: a whisper's quiet is never shorter than her voice would take to say it (the pool's
	// `speak`: her voice's own pace from its tail.json) + a small offset
	let speakPace = 0.065; // seconds a character
	let speakHangulX = 3; // a hangul block weighs this many letters
	let speakMin = 0.8; // seconds: a tiny line never predicts less
	let speakOffset = 1.5; // seconds, after her last word
	let speakFrom = 'default'; // tail.json · voice · default (an older server says nothing: the default)
	let freshMs = 15 * 60 * 1000; // queued open lines older than this are let go
	let presenceMin = 0.55; // below this she waits for you instead of lingering
	let presenceFade = 60; // seconds for a mouse/key stir to fade by ~2/3 (computer)
	let pinOn = true; // the whisper you answered rides with your message
	let maxChars = matchMedia('(pointer: coarse)').matches ? 44 : 72; // filled from the pool's dials
	let fitPx = 15; // v0.30 · the size those dials were fitted at (the pool's fit_px · an older server sends none: 15)
	let readBase = 2; // seconds — a beat after her reply, even a short one
	let readCps = 22; // characters you read per second (≈ 240 words a minute)
	let readMax = 120; // seconds — the longest she'll wait before whispering
	let restLine = 'write…'; // what the field says while she writes, and while you read her
	let pulseOn = true; // how you wrote rides with every message
	let pulsePause = 5; // seconds without a keystroke that count as a pause
	// v0.31 · A-HUSH-b · her dials, honoured
	const HAMMER_S = 2; // a linger's quiet under this would ask her model again and again (the server says the same)
	let lingerFloor = 30; // seconds a line stays at least before a linger replaces it (hush.json linger_floor_s)
	let presenceMinPhone = 0; // her phone's own presence floor: 0, presence never blocks there (hush.json presence_min_phone)
	let presenceFadePhone = 120; // seconds a touch's lift fades over on her phone (hush.json presence_fade_phone)
	let dialsReport = null; // the server's word on each dial: its value, hers or the default, refused or adjusted and why

	/* open mode */
	let inflight = false;
	let navs = 0;
	let restingAt = -1; // nav count at which open mode last failed
	/* reply mode */
	let replyCtrl = null; // the one reply ask in flight
	let replyFor = null; // { chatId, messageId }
	let openTimer = null;
	const replyCache = new Map(); // chatId → her last whisper there (this page session)
	const replyRecent = new Map(); // chatId → recent whispers there (for 'avoid')
	/* shared */
	let misses = 0;
	let shown = { line: null, from: null, mode: null, at: 0, lingered: 0 };
	let stillest = 0; // longest stillness (ms) while the shown line glowed
	let held = null; // the whisper you began answering — taken by the next send
	let lastPin = null; // { at, kind, chars, ms, status } — numbers only
	let lastAsk = null; // { at, mode, ms, status, body }
	let lastPulse = null; // { at, status, recorded, chars, ms, reason } — numbers only
	/* the moment the room became yours to answer — her reply done, a chat opened,
	   or (when hush can't know when she finished) the moment your last message left */
	let anchor = { at: Date.now(), kind: 'open' };
	let leaving = false; // a reload cuts requests off — that's not a miss
	addEventListener('pagehide', () => (leaving = true));

	/* v0.31 · a browser's timer holds at most 2^31 − 1 ms (about 24.8 days) and fires at once past it: every wait she
	   can set long is armed for at most that, and its clock looks again when it fires (a long wait stays long) */
	const TIMER_MAX = 2 ** 31 - 1;
	const timerMs = (ms) => Math.min(TIMER_MAX, Math.max(0, ms));

	const load = (k, d) => {
		try {
			return JSON.parse(localStorage.getItem(k)) ?? d;
		} catch (_) {
			return d;
		}
	};
	const save = (k, v) => {
		try {
			localStorage.setItem(k, JSON.stringify(v));
		} catch (_) {}
	};
	const chatIdOf = (path = location.pathname) => (path.match(/^\/c\/([^/?#]+)/) || [])[1] ?? null;
	const short = (id) => (id ? '…' + String(id).slice(-4) : null);

	/* ── the narrator — numbers only, safe to paste ───────── */
	let debug = load(K.debug, false) === true || /[?&]hushdebug\b/.test(location.search);
	const trail = [];
	const note = (event, data = {}) => {
		trail.push({ time: new Date().toLocaleTimeString(), event, ...data });
		if (trail.length > 30) trail.shift();
		if (debug) console.log('%c🌸 hush%c ' + event, 'color:#f2a7d6;font-weight:600', 'color:inherit', data);
	};
	const once = new Set();
	const tellOnce = (key, ...msg) => {
		if (once.has(key)) return;
		once.add(key);
		console.info('🌸 petal hush:', ...msg);
	};

	/* v0.26 · porcelain only where skin lives (A-SMALL 3): a skin tone stays only right after an emoji that can wear one
	   (base + FE0F + tone reads as base + tone), every other one leaves · her marks (counted in characters) follow the
	   letters that stay · the same rule as the server's (utils/petal_tones.py) · {text, marks} */
	const TONE = /[\u{1F3FB}-\u{1F3FF}]/u;
	const WEARS = /^(?!\u{1F46A})\p{Emoji_Modifier_Base}$/u; // 👪 has no toned form: a tone after it is a square too
	const mendTones = (text, marks) => {
		if (typeof text !== 'string' || !TONE.test(text)) return { text, marks };
		const out = [];
		const at = []; // at[i]: where her i-th character lands among the ones that stay
		for (const ch of text) {
			at.push(out.length);
			const cp = ch.codePointAt(0);
			if (cp >= 0x1f3fb && cp <= 0x1f3ff) {
				const n = out.length;
				if (n && WEARS.test(out[n - 1])) out.push(ch);
				else if (n > 1 && out[n - 1] === '\uFE0F' && WEARS.test(out[n - 2])) out[n - 1] = ch; // the mark gives way
				continue; // a tone with no skin under it leaves
			}
			out.push(ch);
		}
		at.push(out.length);
		const end = at.length - 1;
		const to = (i) => at[Math.max(0, Math.min(end, i))];
		const moved = Array.isArray(marks)
			? marks.map((m) => (Array.isArray(m) && Number.isInteger(m[0]) && Number.isInteger(m[1]) ? [to(m[0]), to(m[1]), ...m.slice(2)] : m))
			: marks;
		return { text: out.join(''), marks: moved };
	};
	const toCss = (s) =>
		'"' +
		String(s)
			.replace(/[\u0000-\u001f\u007f]+/g, ' ')
			.replace(/\\/g, '\\\\')
			.replace(/"/g, '\\"')
			.trim() +
		'"';

	/* her words as she writes them (v0.16, A47): a live whisper streams from the model into the field while
	   Petal writes it. each step is drawn once, on the next frame (one placeholder restyled, never the whole
	   page), never behind what has arrived: a hidden tab draws nothing and catches up on its first frame
	   back. the moment her line is done the <html> dial holds it (the truth), so a field drawn mid-way starts
	   empty and catches up on the next step. a line written earlier (the pool, a reply line kept for this
	   chat, the rest line, her thank-you) shows whole at once: nothing is replayed at a typing pace any more
	   (petal type keeps the interface's own little words). */
	const graphemes = (s) =>
		typeof Intl !== 'undefined' && Intl.Segmenter
			? [...new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(s)].map((g) => g.segment)
			: [...s];
	/* the chat field on screen (v0.15, A44): the main chat's, or a chat tab's; a hidden one (a tab
	   behind another) draws nothing, so the one she can see wins, the one she's typing in first */
	const FIELD = '#chat-input, [id^="chat-tab-input-"]';
	// the editor itself, never the composer's other parts (…-wrapper, …-container, its buttons)
	const TAB_FIELD = /^chat-tab-input-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
	const isField = (el) => !!el?.id && (el.id === 'chat-input' || TAB_FIELD.test(el.id));
	const fieldOf = (node) => {
		for (let n = node; n && n.nodeType === 1; n = n.parentElement) if (isField(n)) return n;
		return null;
	};
	const fields = () => [...document.querySelectorAll(FIELD)].filter(isField);
	/* v0.18 · a chat screen she can't see (A49: under the phone's tabs drawer, a tab parked) wears
	   data-petal-inert: its field is never the one hush writes in */
	const inert = (el) => !!el?.closest?.('[data-petal-screen]')?.hasAttribute('data-petal-inert'); // the screen nearest it decides
	const field = () => {
		const all = fields();
		if (all.length < 2) return all[0] ?? null;
		const seen = all.filter((el) => el.getClientRects().length > 0 && !inert(el));
		const active = document.activeElement;
		return seen.find((el) => el.contains(active)) ?? seen[0] ?? all.find((el) => !inert(el)) ?? all[0];
	};
	const emptyP = () => field()?.querySelector('p.is-editor-empty') ?? null;
	let flowing = null; // the live line in hand: { text (drawn), target (arrived), head, raf, ctrl } (v0.16 · v0.24)
	let flowSteps = 0; // frames that drew a live step (numbers only, for her console and the tests)
	/* v0.24 · one pace for every live line (HUSH-THUMB-b): the typing head never draws faster than this, in
	   characters a second · learned from how her live lines stream on this device (numbers only), within PACE_MIN…
	   PACE_MAX, through her Typing speed (petal type's own setting: at once means no pace at all) */
	const PACE_KEY = 'petal.hush.pace';
	const PACE_DEFAULT = 120; // about how her model writes on the rig (≈30 tokens a second), until her lines teach it
	const PACE_MIN = 40;
	const PACE_MAX = 200;
	const BEHIND_MS = 1500; // the head is never further behind what arrived than this (a long line quickens)
	const SPEED_K = { natural: 1, slow: 1.6, quick: 0.55, instant: 0 };
	const paceNow = () => {
		let sp = 'natural';
		try {
			sp = window.petalType?.speed?.() ?? localStorage.getItem('petal.type.speed') ?? 'natural';
		} catch (_) {}
		const k = SPEED_K[sp] ?? 1;
		if (!k) return Infinity; // at once: every word drawn the frame it lands
		let cps = PACE_DEFAULT;
		try {
			const v = Number(localStorage.getItem(PACE_KEY));
			if (Number.isFinite(v) && v > 0) cps = v;
		} catch (_) {}
		return Math.min(PACE_MAX, Math.max(PACE_MIN, cps)) / k;
	};
	/* a line that streamed (a few steps over a real span) teaches the pace; one that came in one breath teaches nothing */
	const paceLearn = (chars, spanMs, steps) => {
		if (!(steps >= 4 && spanMs >= 120 && chars >= 12)) return null;
		const cps = (chars * 1000) / spanMs;
		try {
			const was = Number(localStorage.getItem(PACE_KEY));
			const next = Number.isFinite(was) && was > 0 ? was * 0.7 + cps * 0.3 : cps;
			localStorage.setItem(PACE_KEY, String(Math.round(Math.min(PACE_MAX * 2, Math.max(PACE_MIN / 2, next)))));
		} catch (_) {}
		return Math.round(cps);
	};
	/* the line's story, numbers only (v0.17 · petalHush.why()): where the field's line came from and, for a live
	   one, how it reached the field: frames drawn on this page, ms from the ask to her first letters and from those
	   to the whole line, and the server's own count (how) · json: an older server answered whole */
	let story = null;
	/* ── the ink (v0.17 · A48): a live line lands legible but dimmer, and a light follows her words along the line,
	   at most INK_MS behind the newest letter (a css transition on --p-hush-lit, the light's edge in px, eased toward
	   the width of what has arrived). nothing is held back: every letter is drawn the frame it lands. a line written
	   earlier shows whole and lit at once (no ink). reduced motion: the light keeps up at once (chat.css) */
	const INK_MS = 320;
	let inkFont = null; // the whisper's font, read once per live line
	let inkTimer = 0;
	/* the light's edge lives in one rule aimed at the whisper itself (the field's ::before, main field and tabs alike):
	   a field drawn again mid-line (a new chat's page, a tab) wears it at once, the ink never waits for a field to
	   exist, and a frame of the light restyles that one pseudo, never the page (🔋 not inherited from <html>: on a
	   long chat each of those frames was a whole-page restyle, 55–110 ms each on the replica) */
	const root = document.documentElement;
	const INK_AT = ":is(#chat-input, [id^='chat-tab-input-']) p.is-editor-empty:first-child:not(.ai-autocompletion)::before";
	/* v0.18 · the light runs only in the field she can see: each live line aims the rule at that one field */
	const inkAt = (f) => (f?.id ? `#${CSS.escape(f.id)} p.is-editor-empty:first-child:not(.ai-autocompletion)::before` : INK_AT);
	let inkSheet = null;
	const inkRule = () => {
		try {
			if (!inkSheet?.isConnected || !inkSheet.sheet?.cssRules?.length) {
				inkSheet?.remove();
				inkSheet = document.createElement('style');
				inkSheet.id = 'petal-hush-ink';
				inkSheet.textContent = `${INK_AT}{}`;
				document.head.appendChild(inkSheet);
			}
			return inkSheet.sheet?.cssRules?.[0] ?? null;
		} catch (_) {
			return null;
		}
	};
	const inkEdge = (px) => {
		const r = inkRule();
		if (!r) return;
		if (px == null) r.style.removeProperty('--p-hush-lit');
		else r.style.setProperty('--p-hush-lit', `${px}px`);
	};
	const inkStop = () => {
		clearTimeout(inkTimer);
		inkTimer = 0;
		delete root.dataset.pHushInk;
		if (inkSheet) inkEdge(null);
	};
	/* v0.19 · her line is a quote (> "…" · the server's quote: true): the whisper wears hush's pink quote (chat.css
	   v0.7) · an attribute only the whisper's selector reads (no value inherited by the page) */
	const quoteAs = (on) => {
		if (on) root.dataset.pHushQuote = '';
		else delete root.dataset.pHushQuote;
	};
	/* ── the glass (v0.20 · A53) ───────────────────────────────────────────────────────────────────────────────
	   her whisper in a layer of its own over the empty field, whenever the placeholder can't hold it: her markdown
	   styled (the server's marks), her quote in her display quotes' gradient, a line longer than one row (the field
	   grows to hold it, at most growRows rows). it sits in the editor's own wrapper (never inside the editor: its
	   words are ProseMirror's), at the empty paragraph's place, in its font. chat.css shows it, and the field keeps
	   its grown height, only while the field is empty (her first letter takes both away, the height easing back) */
	const EMOJI =
		/\p{Regional_Indicator}{2}|[#*0-9]\uFE0F?\u20E3|(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F|(?=[\u{1F000}-\u{1FFFF}])\p{Extended_Pictographic}|(?=[\u2300-\uFFFF])(?=\p{Emoji})\p{Extended_Pictographic}(?!\uFE0E))(?:\p{Emoji_Modifier}|\uFE0F)*(?:[\u{E0020}-\u{E007E}]+\u{E007F})?(?:\u200D\p{Extended_Pictographic}\uFE0F?(?:\p{Emoji_Modifier}|\uFE0F)*)*/gu;
	const KINDS = ['b', 'i', 'code'];
	let growRows = 6; // the rows her field grows to (the pool's grow_rows / grow_rows_phone) · v0.22: 6, then the glass scrolls
	let keepRows = matchMedia('(pointer: coarse)').matches ? 40 : 24; // v0.22 · the rows of her line the server keeps (the pool's keep_rows / keep_rows_phone)
	/* v0.30 · her dials fitted to her field: max_chars was fitted at fitPx (15: her field before A-VIBES-b), so at her
	   field's own size on this device a row holds max × fitPx ÷ size characters (never under 8) · her size is read
	   from the field she can see (her look's, through the skin); before her field is there (the page still waking,
	   a pool line chosen first), from the size the skin gives it on this device (--petal-field-size, her look's when
	   she set one); else the dials' own size · a pool line her grown field can't hold at that size stays quiet, as
	   one past the rows did at 15 · live lines are never cut here */
	const pxOf = (v, base) => {
		const m = /^\s*(\d+(?:\.\d+)?)\s*(px|rem|em)?\s*$/.exec(String(v ?? ''));
		if (!m) return NaN;
		return m[2] === 'rem' || m[2] === 'em' ? parseFloat(m[1]) * base : parseFloat(m[1]);
	};
	const fieldPx = () => {
		const f = field();
		const p = f?.querySelector('p') ?? f;
		let px = p ? parseFloat(getComputedStyle(p).fontSize) : NaN;
		if (!(px > 0)) {
			const rs = getComputedStyle(document.documentElement);
			px = pxOf(rs.getPropertyValue('--petal-field-size'), parseFloat(rs.fontSize) || 16);
		}
		return Number.isFinite(px) && px > 0 ? px : fitPx;
	};
	const rowChars = (px = fieldPx()) => Math.max(8, Math.floor((maxChars * fitPx) / px + 1e-9));
	let fittedAt = 0; // the row (in characters) the pool's lines were last fitted to
	let lookWorn = false; // her look has reached this page (its first petal:look)
	const NOTHING_FITS = 'nothing (no pool line fits the field)';
	const fitPool = () => {
		const row = rowChars();
		if (row === fittedAt) return;
		fittedAt = row;
		const fits = (l) => graphemes(l).length <= row * growRows; // v0.20 · a pool line the grown field can't hold stays quiet
		pool = [...new Set([...mine, ...petal])].filter(fits);
		replyLines = replyAll.filter(fits);
	};
	const poolNow = () => (fitPool(), pool);
	const replyNow = () => (fitPool(), replyLines);
	const looks = new Map(); // a line's look as the server sent it: words → { quote, marks } (this page session)
	const remember = (text, look) => {
		if (!text) return;
		looks.delete(text);
		if (look.quote || look.marks.length) looks.set(text, look);
		if (looks.size > 60) looks.delete(looks.keys().next().value);
	};
	/* her marks, kept only when they make sense over these words: [start, end, b | i | code]
	   v0.22 · the server counts them in characters (python's code points) and the page in UTF-16 units: read as
	   units, an emoji before a mark moved its edge into the middle of a later emoji, cut in two halves that each drew
	   a "�" (lily, dec 11: "��" where a 💗 was). read in characters, drawn in units: an emoji is never cut */
	const unitsAt = (text) => {
		const at = [0];
		let u = 0;
		for (const ch of String(text)) at.push((u += ch.length));
		return at; // at[i]: where her i-th character begins, in units (the last: the whole length)
	};
	const marksOf = (marks, text) => {
		const list = (Array.isArray(marks) ? marks : []).filter(
			(m) => Array.isArray(m) && Number.isInteger(m[0]) && Number.isInteger(m[1]) && KINDS.includes(m[2])
		);
		if (!list.length) return [];
		const at = unitsAt(text);
		const unit = (i) => at[Math.max(0, Math.min(at.length - 1, i))];
		return list.map(([a, b, k]) => [unit(a), unit(b), k]).filter(([a, b]) => b > a);
	};
	const clipMarks = (marks, n) => marks.map(([a, b, k]) => [a, Math.min(b, n), k]).filter(([a, b]) => b > a);
	/* the words between `from` and `to` in runs, each with the styles over it */
	const runsOf = (text, marks, from, to) => {
		const cuts = new Set([from, to]);
		for (const [a, b] of marks) {
			if (a > from && a < to) cuts.add(a);
			if (b > from && b < to) cuts.add(b);
		}
		const at = [...cuts].sort((x, y) => x - y);
		const out = [];
		for (let i = 0; i + 1 < at.length; i++) {
			const [a, b] = [at[i], at[i + 1]];
			out.push({ text: text.slice(a, b), kinds: KINDS.filter((k) => marks.some(([x, y, kk]) => kk === k && x <= a && y >= b)) });
		}
		return out;
	};
	/* a run as nodes: its styles as classes (code as <code>, so her skin's mono reaches it) · in a quote, emoji stand
	   apart (the gradient never cuts them) */
	const runNodes = (run, quote) => {
		const parts = [];
		if (quote) {
			let last = 0;
			for (const m of run.text.matchAll(EMOJI)) {
				if (m.index > last) parts.push([run.text.slice(last, m.index), false]);
				parts.push([m[0], true]);
				last = m.index + m[0].length;
			}
			if (last < run.text.length) parts.push([run.text.slice(last), false]);
		} else parts.push([run.text, false]);
		return parts.map(([t, emoji]) => {
			const cls = [...run.kinds.map((k) => `ph-${k}`), ...(emoji ? ['ph-emoji'] : [])].join(' ');
			if (!cls) return document.createTextNode(t);
			const span = document.createElement(run.kinds.includes('code') ? 'code' : 'span');
			span.className = cls;
			span.textContent = t;
			return span;
		});
	};
	const fragOf = (text, marks, from, to, quote, ink) => {
		const box = ink ? document.createElement('span') : document.createDocumentFragment();
		if (ink) box.className = 'ph-ink'; // her newest letters, fading in (chat.css: ~0.32 s, as her ink)
		for (const run of runsOf(text, marks, from, to)) for (const n of runNodes(run, quote)) box.appendChild(n);
		return box;
	};
	/* v0.24 · the styles of a run already drawn (its classes: ph-b · ph-i · ph-code), in KINDS order */
	const kindsOfNode = (n) =>
		n?.nodeType === 1 && !n.classList.contains('ph-ink') && !n.classList.contains('ph-emoji')
			? KINDS.filter((k) => n.classList.contains(`ph-${k}`))
			: null;
	/* v0.24 · her newest letters join the end of the words: a styled word typed a few letters at a time stays one styled
	   word (its new letters fade in inside it) instead of two, so a bold or an italic is always whole */
	const appendWords = (w, text, marks, from, to, quote, ink) => {
		const runs = runsOf(text, marks, from, to);
		if (!runs.length) return;
		const tail = w.lastChild?.nodeType === 1 && w.lastChild.classList.contains('ph-ink') ? w.lastChild.lastChild : w.lastChild;
		const kinds = kindsOfNode(tail);
		const first = runs[0];
		const emojiFirst = quote && new RegExp(`^(?:${EMOJI.source})`, 'u').test(first.text);
		if (kinds && kinds.length && first.kinds.length && kinds.join() === first.kinds.join() && !emojiFirst) {
			const more = ink ? document.createElement('span') : document.createTextNode(first.text);
			if (ink) {
				more.className = 'ph-ink';
				more.textContent = first.text;
			}
			tail.appendChild(more); // the same word, its new letters inside it
			runs.shift();
		}
		if (!runs.length) return;
		const box = ink ? document.createElement('span') : document.createDocumentFragment();
		if (ink) box.className = 'ph-ink';
		for (const run of runs) for (const n of runNodes(run, quote)) box.appendChild(n);
		w.appendChild(box);
	};
	let glass = null; // { el, field, words: [Element], text, quote, marks, ro, pq, pqMo, pqOn } · the glass by the field she can see
	let glassLine = null; // { text, marks, quote, done } · what the glass holds
	/* v0.23 · where she reads her line, kept apart from the glass itself: the same line drawn again (her field made anew
	   as the page wakes, the quote door arriving after her quote was written) keeps it · v0.30: her place is where she
	   scrolled it (its px from the line's start), never her newest words: the glass never follows a whisper down, and a
	   new line begins at its top (0) */
	let reading = { text: '', top: 0 };
	const readingOf = (text) => {
		const same = !!reading.text && !!text && (text.startsWith(reading.text) || reading.text.startsWith(text));
		if (same) reading.text = text;
		else reading = { text, top: 0 }; // a new line: at its start, live or whole
		return reading.top;
	};
	let glassFrame = 0;
	const glassUp = () => 'pHushGlass' in root.dataset;
	const glassLayer = (quote) => {
		const layer = document.createElement('div');
		layer.className = 'ph-layer';
		const words = document.createElement('span');
		words.className = 'ph-words';
		if (quote) {
			const open = document.createElement('span');
			open.className = 'ph-mark';
			open.textContent = '\u201C';
			const close = open.cloneNode();
			close.textContent = '\u201D';
			const q = document.createElement('span');
			q.className = 'ph-quote';
			q.append(open, words, close);
			layer.appendChild(q);
		} else layer.appendChild(words);
		return [layer, words];
	};
	/* v0.21 · her quote wears her reply quotes' own honeyfeed (A54): the app's PetalQuote, mounted here through its
	   door (window.petalQuote), never a copy of its look. its words grow in place as she writes; the door waits for
	   the line to be whole before its light plays, and it moves only while she can see it (the glass hidden under her
	   own words veils it) · without the door (an older page), v0.20's gilded copy below */
	const quoteDoor = () => {
		const d = window.petalQuote;
		return d && d.v === 1 && typeof d.mount === 'function' ? d : null;
	};
	const pqDrop = (g) => {
		if (!g?.pq) return;
		g.pqMo?.disconnect();
		g.pqMo = null;
		try {
			g.pq.destroy();
		} catch (_) {}
		g.pq = null;
		g.pqOn = undefined;
	};
	/* seen = the glass shows (her field empty): the quote's own computed visibility says it, whatever hid the glass */
	let pqFrame = 0;
	const pqSeen = () => {
		pqFrame = 0;
		const g = glass;
		if (!g?.pq) return;
		const el = g.pq.el;
		let on = false;
		try {
			on = !!el && el.isConnected && getComputedStyle(el).visibility === 'visible';
		} catch (_) {}
		if (on === g.pqOn) return;
		g.pqOn = on;
		try {
			g.pq.seen(on);
		} catch (_) {}
	};
	const pqSeenSoon = () => {
		if (!pqFrame) pqFrame = requestAnimationFrame(pqSeen);
	};
	const glassQuote = (g, door, text, marks, done, top = 0) => {
		const line = { runs: runsOf(text, marks, 0, text.length), raw: text, done };
		const fresh = !(g.pq && g.text && text.startsWith(g.text)); // v0.22 · a new quote, not more of the same one
		try {
			if (g.pq) g.pq.set(line);
			else {
				const host = document.createElement('div');
				host.className = 'ph-pq';
				g.el.replaceChildren(host);
				g.words = [];
				g.pq = door.mount(host, line);
				// her first letter (or her field emptied again) toggles the editor's empty class: seen again, once a frame
				g.pqMo = new MutationObserver(pqSeenSoon);
				g.pqMo.observe(g.field, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
			}
		} catch (e) {
			pqDrop(g);
			note('the quote door failed: the gilded copy draws it', { error: String(e?.message ?? e).slice(0, 120) });
			return false;
		}
		if (fresh) {
			// v0.22 · as a plain line: a new quote begins at its top · v0.23: the same quote drawn again (the door
			// arriving after it was written) keeps where she was reading it · v0.30: never her newest words, only
			// where she put it herself (its start until she scrolls)
			g.el.scrollTop = top;
		}
		g.text = text;
		g.quote = true;
		g.marks = marks;
		root.dataset.pHushGlass = 'quote';
		glassPlace();
		if (fresh && top && g.el.scrollTop !== top) g.el.scrollTop = top; // her place, once its height is set
		pqSeen();
		return true;
	};
	/* the door arrived after her quote was drawn (the page still waking): drawn again through it */
	addEventListener('petal:quote', () => {
		if (glass && glassLine?.quote && !glass.pq) glassDraw(glassLine);
	});

	/* the glass for this field: made once in the editor's wrapper, beside the editor (its own words are ProseMirror's) */
	const glassFor = (f) => {
		const host = f?.parentElement;
		if (!host) return null;
		if (glass?.field === f && glass.el.parentElement === host) return glass;
		glassDrop();
		/* the field's own frame around its one paragraph (paddings, borders, the margins that stay inside), read
		   before any glass rule touches it: grown = the glass + this, and it eases back to just under one row */
		const p0 = f.firstElementChild;
		const frame =
			f.childElementCount === 1 && p0?.tagName === 'P'
				? Math.max(0, f.getBoundingClientRect().height - p0.getBoundingClientRect().height)
				: null;
		host.dataset.petalHushHost = '';
		if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
		const el = document.createElement('div');
		el.className = 'petal-hush-glass';
		el.setAttribute('aria-hidden', 'true');
		el.dataset.petalHushGlass = '';
		host.appendChild(el);
		glass = { el, field: f, host, frame, words: [], text: '', quote: null, marks: [], ro: null, pq: null, pqMo: null, pqOn: undefined };
		/* v0.22 · a whisper longer than the rows her field grows to scrolls in the glass (lily, dec 11: "I want to be able
		   to read whatever she says in those moments"): her wheel or her thumb reads it, a tap still writes (it gives her
		   the field) · v0.30: while Petal writes, the glass stays where it is (her line's start, or where she put it):
		   only her own scroll moves it */
		const g0 = glass;
		el.addEventListener('scroll', () => glassEdges(g0, true), { passive: true });
		el.addEventListener('click', () => {
			try {
				g0.field?.focus({ preventScroll: true });
			} catch (_) {}
		});
		try {
			// the field or its wrapper changed size (a window, a sidebar, the keyboard): placed again, once per frame
			glass.ro = new ResizeObserver(() => glassSoon());
			glass.ro.observe(f);
			glass.ro.observe(host);
		} catch (_) {}
		return glass;
	};
	const glassDrop = () => {
		if (!glass) return;
		pqDrop(glass);
		glass.ro?.disconnect();
		glass.el.remove();
		delete glass.host.dataset.petalHushHost;
		glass = null;
		dialSet('--p-hush-rest', '0px'); /* a new field measures its own row */
	};
	const dialSet = (name, value) => {
		const r = dialRule();
		if (r) r.style.setProperty(name, value);
		else document.documentElement.style.setProperty(name, value);
	};
	/* the glass rests: the placeholder holds the line (or nothing), the field eases back to its own height */
	const glassRest = () => {
		if (glassUp()) delete root.dataset.pHushGlass;
		dialSet('--p-hush-h', '0px');
		if (glass) {
			pqDrop(glass);
			glass.el.replaceChildren();
			glass.words = [];
			glass.text = '';
			glass.quote = null;
			glass.marks = [];
		}
		return false;
	};
	const glassClear = () => {
		glassLine = null;
		reading = { text: '', top: 0 }; // v0.23 · the next line is a new one
		return glassRest();
	};
	/* v0.22 · the glass's edges while it scrolls: a soft fade where more of her words wait (below, above) · v0.30: and
	   where she put it, kept for this line (the glass itself only ever sets a new line at its start, or puts back
	   her own place when the same line is drawn again) · read on a scroll or a placing, never a clock */
	const glassEdges = (g, byScroll = false) => {
		const el = g?.el;
		if (!el) return;
		const scrolls = 'phScroll' in el.dataset;
		const above = scrolls && el.scrollTop > 1;
		const below = scrolls && el.scrollTop + el.clientHeight < el.scrollHeight - 1;
		if (byScroll && g.text && g.text === reading.text) reading.top = el.scrollTop; // kept if the line is drawn again
		if (above !== ('phAbove' in el.dataset)) {
			if (above) el.dataset.phAbove = '';
			else delete el.dataset.phAbove;
		}
		if (below !== ('phBelow' in el.dataset)) {
			if (below) el.dataset.phBelow = '';
			else delete el.dataset.phBelow;
		}
	};
	/* the glass at the empty paragraph's place and in its font; the field's height grown to hold it (at most
	   growRows rows, then it scrolls: v0.22) · only when something changed: a frame of hers, a size, never a clock */
	const glassPlace = () => {
		const g = glass;
		const f = g?.field;
		if (!g) return;
		if (!root.classList.contains('petal')) return void glassRest(); // v0.30 · her skin let go: the glass rests
		if (!f.isConnected) {
			// the page made her field anew (OWUI does, as it wakes): the glass follows her line to the new one
			glassDrop();
			return void glassSeek();
		}
		const p = f.querySelector('p.is-editor-empty');
		if (!p) return;
		if (!g.quote && !g.marks.length && g.text && p.clientWidth > 4 && fitsOneRow(g.text)) return void glassRest(); // fits one row now: the placeholder's again
		const hr = g.host.getBoundingClientRect();
		const pr = p.getBoundingClientRect();
		const pc = getComputedStyle(p);
		const st = g.el.style;
		st.left = `${pr.left - hr.left - g.host.clientLeft}px`;
		st.top = `${pr.top - hr.top - g.host.clientTop}px`;
		st.width = `${p.clientWidth}px`;
		/* v0.35 · never past the host's right edge: a scrollbar that narrows the field can't push the glass out sideways
		   (and the host clips it below: chat.css), so the glass never makes her field scroll */
		const left = pr.left - hr.left - g.host.clientLeft;
		st.maxWidth = left > 0 ? `calc(100% - ${left}px)` : '100%';
		st.font = pc.font || `${pc.fontStyle} ${pc.fontWeight} ${pc.fontSize} / ${pc.lineHeight} ${pc.fontFamily}`;
		st.lineHeight = pc.lineHeight;
		st.letterSpacing = pc.letterSpacing;
		const lh = parseFloat(pc.lineHeight) || parseFloat(pc.fontSize) * 1.5 || 24;
		st.setProperty('--p-hush-rows', String(growRows));
		const view = Math.ceil(growRows * lh);
		st.maxHeight = `${view}px`; // v0.22 · past her rows the glass scrolls (never a line cut off unseen)
		const full = g.el.scrollHeight;
		const h = Math.min(full, view);
		const scrolls = full > view + 1;
		if (scrolls !== ('phScroll' in g.el.dataset)) {
			if (scrolls) g.el.dataset.phScroll = '';
			else delete g.el.dataset.phScroll;
		}
		// v0.30 · never a scroll here: while she writes, the rest of her line arrives below, out of sight, and the
		// glass stays at its start (or where she put it) until she scrolls herself
		glassEdges(g);
		const fc = getComputedStyle(f);
		const px = (v) => parseFloat(v) || 0;
		const frame = g.frame ?? px(fc.paddingTop) + px(fc.paddingBottom) + px(fc.borderTopWidth) + px(fc.borderBottomWidth);
		const want = `${Math.ceil(h + frame)}px`;
		/* where the height eases back to: a hair under the field's own one row (never taller than she'd be without
		   it), so the whole ease is seen on the way down too, not only its first frames */
		const rest = `${Math.max(0, Math.floor(lh + frame) - 1)}px`;
		const r = dialRule();
		if ((r?.style.getPropertyValue('--p-hush-h') ?? '') !== want) dialSet('--p-hush-h', want);
		if ((r?.style.getPropertyValue('--p-hush-rest') ?? '') !== rest) dialSet('--p-hush-rest', rest);
	};
	const glassSoon = () => {
		if (glassFrame || !glassUp()) return;
		glassFrame = requestAnimationFrame(() => {
			glassFrame = 0;
			glassPlace();
		});
	};
	/* v0.29 · her look (A-VIBES): her field wears the look's face, and a look worn (or its face arriving) can change her
	   row without changing the field's size: the glass is placed again, once · an event, never a clock */
	window.addEventListener('petal:look', () => {
		glassSoon();
		// v0.30 · her look's first arrival on this page (the page waking): a pool line chosen before it, at the skin's
		// own size, is chosen again for her field at its size (her later taps only shape the next choice)
		if (lookWorn) return;
		lookWorn = true;
		poolRefit();
	});
	try {
		document.fonts?.addEventListener?.('loadingdone', () => glassSoon());
	} catch (_) {}
	/* v0.30 · her keys read a long whisper too: PageDown / PageUp in her empty field move the glass by its rows, less
	   one (a row of her words stays in sight, never skipped unseen) · only while the glass shows and scrolls in the
	   field she's in; every other key, and every key while she writes, stays the field's · a key, never a clock */
	document.addEventListener(
		'keydown',
		(e) => {
			if ((e.key !== 'PageDown' && e.key !== 'PageUp') || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.isComposing) return;
			const g = glass;
			if (!g || !glassUp() || !('phScroll' in g.el.dataset) || fieldOf(e.target) !== g.field || !g.field.querySelector('p.is-editor-empty')) return;
			const lh = parseFloat(g.el.style.lineHeight) || parseFloat(getComputedStyle(g.el).lineHeight) || 24;
			const step = Math.max(lh, g.el.clientHeight - lh);
			e.preventDefault();
			g.el.scrollTop += e.key === 'PageDown' ? step : -step; // at once (the scroll event keeps her place)
		},
		true
	);
	/* her field can't be measured yet (laid out without a width, as the page wakes) */
	const unmeasured = (f) => {
		const p = f?.querySelector('p.is-editor-empty');
		return !!p && p.clientWidth <= 4;
	};
	/* her line has no field to sit by yet (the page still waking, her field made anew, or not laid out): looked for
	   once a frame, a few seconds at most, then drawn there · nothing runs once it is found, nor at rest */
	let glassSeekRaf = 0;
	const glassSeek = () => {
		if (glassSeekRaf) return;
		const until = performance.now() + 4000;
		const tick = () => {
			glassSeekRaf = 0;
			if (!glassLine?.text) return;
			const f = field();
			// v0.30 · her field can be measured now: a pool line chosen before it could (the page still waking) is
			// chosen again if her grown field can't hold it at its size, before it was ever seen
			if (f?.isConnected && !unmeasured(f)) return void (poolRefit() || glassDraw(glassLine));
			if (performance.now() < until) glassSeekRaf = requestAnimationFrame(tick);
		};
		glassSeekRaf = requestAnimationFrame(tick);
	};
	/* her line in the glass, or the glass at rest when the placeholder can hold it (plain, one row) · ink: her newest
	   letters fade in · lit: how much of it was already lit elsewhere (the placeholder, a step before) · true when
	   the glass shows it */
	const glassDraw = (line, ink = false, lit = null) => {
		const text = line?.text ?? '';
		if (!text) return glassClear();
		const given = Array.isArray(line.marks) ? line.marks : []; // the server's own, in characters
		const marks = marksOf(given, text); // v0.22 · in the page's units, for drawing
		const quote = line.quote === true;
		const done = line.done !== false; // v0.21 · a live line isn't whole yet (its quote's light waits)
		glassLine = { text, marks: given, quote, done }; // kept as the server sent them: a redraw converts them once again
		const top = readingOf(text); // v0.23 · the same line drawn again keeps where she reads it (v0.30: where she put it)
		// v0.30 · the glass lives in her skin: under another theme it never draws (its words showed plain under the
		// field there, and its rows moved the chat above it as they came and went) · the dial holds her line still
		if (!root.classList.contains('petal')) return glassRest();
		const f = field();
		if (!f || unmeasured(f)) {
			// no field yet (or one without its width): the dial holds her words, the glass takes them the frame her
			// field is there to measure
			glassRest();
			glassSeek();
			return false;
		}
		if (!quote && !marks.length && fitsOneRow(text)) return glassRest(); // the placeholder holds it, as before
		const g = glassFor(f);
		if (!g) return glassRest();
		const door = quote ? quoteDoor() : null;
		if (door && glassQuote(g, door, text, marks, done, top)) return true; // v0.21 · her reply quotes' own honeyfeed
		if (g.pq) {
			// a quote the door drew gives way to a plain line (or a style that changed): drawn again whole below
			pqDrop(g);
			g.text = '';
		}
		const grows = g.text && text.startsWith(g.text) && g.quote === quote &&
			JSON.stringify(clipMarks(marks, g.text.length)) === JSON.stringify(clipMarks(g.marks, g.text.length));
		if (grows) {
			// the words she adds join the end (the letters already there keep their light)
			if (text.length > g.text.length)
				for (const w of g.words) appendWords(w, text, marks, g.text.length, text.length, quote, ink);
		} else {
			// a new line, a style that changed: drawn again whole (what was lit stays lit, the rest fades in)
			const keep = ink ? Math.min(text.length, lit ?? (g.text && text.startsWith(g.text) ? g.text.length : 0)) : text.length;
			const layers = [glassLayer(quote)];
			if (quote) layers.push(glassLayer(true)); // her quote: the words, and a gilded copy on top (chat.css)
			if (quote) layers[1][0].classList.add('ph-gild');
			for (const [, words] of layers) {
				words.appendChild(fragOf(text, marks, 0, keep, quote, false));
				if (keep < text.length) words.appendChild(fragOf(text, marks, keep, text.length, quote, true));
			}
			g.el.replaceChildren(...layers.map(([layer]) => layer));
			g.words = layers.map(([, words]) => words);
			// v0.22 · a new line begins at its top · v0.23: the same line drawn again keeps where she was reading it ·
			// v0.30: live or whole, the glass never follows her newest words down: a new line at its start, the same
			// line where she put it herself
			g.el.scrollTop = top;
		}
		g.text = text;
		g.quote = quote;
		g.marks = marks;
		root.dataset.pHushGlass = quote ? 'quote' : marks.length ? 'marks' : 'rows';
		glassPlace();
		if (!grows && top && g.el.scrollTop !== top) g.el.scrollTop = top; // her place, once its height is set
		return true;
	};
	const inkWidth = (text) => {
		const p = emptyP();
		if (!p) return 0;
		try {
			if (!inkFont) {
				const cs = getComputedStyle(p, '::before');
				inkFont = cs.font || `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
			}
			measure = measure ?? document.createElement('canvas').getContext('2d');
			measure.font = inkFont;
			return measure.measureText(text).width;
		} catch (_) {
			return 0;
		}
	};
	/* a live line's ink begins dark: the edge sits at 0 before the transition is worn, so the light starts from her
	   first letter (style read once in between, so the start is never animated from where the last line ended) */
	const inkStart = () => {
		inkStop();
		inkFont = null;
		const r = inkRule();
		if (r)
			try {
				r.selectorText = inkAt(field());
			} catch (_) {}
		inkEdge(0);
		const p = emptyP();
		if (p) void getComputedStyle(p, '::before').getPropertyValue('--p-hush-lit'); // that pseudo only
		root.dataset.pHushInk = '';
	};
	const inkTo = (text) => {
		if (!('pHushInk' in root.dataset)) return;
		inkEdge(Math.ceil(inkWidth(text)));
	};
	/* her line is whole: the light runs to its end (a soft edge past the last letter), then the ink lets go */
	const inkDone = (line) => {
		if (!('pHushInk' in root.dataset)) return;
		inkEdge(Math.ceil(inkWidth(line)) + 48);
		clearTimeout(inkTimer);
		inkTimer = setTimeout(inkStop, INK_MS + 60);
	};
	/* the live line lets go: no frame left waiting, and its ask is let go too (the model stops writing it) */
	const stopFlow = (abort = true) => {
		const f = flowing;
		flowing = null;
		if (!f) return;
		if (f.raf) cancelAnimationFrame(f.raf);
		if (abort) f.ctrl?.abort();
	};
	/* v0.18 · the dial: the whole line, in one rule aimed at the chat fields themselves (never on <html>: a value
	   there is inherited by the whole page, so every line landing restyled all of it) · every field shows it, a tab
	   left behind too, so a screen she comes back to already holds the line of now */
	const DIAL_AT = "#chat-input, [id^='chat-tab-input-']";
	let dialSheet = null;
	const dialRule = () => {
		try {
			if (!dialSheet?.isConnected || !dialSheet.sheet?.cssRules?.length) {
				dialSheet?.remove();
				dialSheet = document.createElement('style');
				dialSheet.id = 'petal-hush-dial';
				dialSheet.textContent = `${DIAL_AT}{}`;
				document.head.appendChild(dialSheet);
			}
			return dialSheet.sheet?.cssRules?.[0] ?? null;
		} catch (_) {
			return null;
		}
	};
	/* the whole line as the dial holds it now (css text, as before: '""' when empty) */
	const dialNow = () => {
		const r = dialSheet ? dialRule() : null;
		const v = r?.style.getPropertyValue('--p-hush');
		return (v || getComputedStyle(document.documentElement).getPropertyValue('--p-hush')).trim();
	};
	const whole = (line) => {
		const r = dialRule();
		if (r) r.style.setProperty('--p-hush', toCss(line));
		else document.documentElement.style.setProperty('--p-hush', toCss(line)); // no stylesheet to write in: the old way
		for (const el of fields()) el.style.removeProperty('--p-hush'); // every field, a tab left behind too
		if (!line) glassClear(); // v0.20 · nothing to hold: the glass rests too
	};
	/* v0.24 · the typing head steps toward what arrived, at most at her pace (never more than BEHIND_MS behind), and
	   draws on the frames a letter changes · the line is whole when its last letter is drawn (then flowFinish) */
	const flowDraw = (now = performance.now()) => {
		const f = flowing;
		if (!f) return;
		f.raf = 0;
		if (document.visibilityState !== 'visible') {
			f.held = true; // hidden: the head holds where it is, the hidden time never counts
			f.lastFrame = null;
			return;
		}
		const n = f.g.length;
		if (f.head < n) {
			if (f.pace === Infinity) f.head = n;
			else {
				const dt = f.lastFrame == null ? 16 : Math.min(250, Math.max(0, now - f.lastFrame)); // a frozen page never jumps
				const behind = n - f.head;
				f.budget += (dt * Math.max(f.pace, (behind * 1000) / BEHIND_MS)) / 1000;
				const step = Math.min(behind, Math.floor(f.budget));
				f.head += step;
				f.budget -= step;
			}
		}
		if (f.head >= n) f.budget = Math.min(f.budget, 1); // caught up: nothing saved up for a later burst
		f.lastFrame = now;
		const text = f.head >= n ? f.target : f.g.slice(0, f.head).join('');
		if (text !== f.text) {
			f.text = text;
			shown.line = text; // the words she can see are the ones she answers
			flowSteps++;
			f.drawn++;
			f.firstAt ??= now;
			f.lastAt = now;
			if (f.drawn === 1 && shown.mode === 'thumb') signHide(); // v0.35 · her whisper's first letters: the sign has said its part
			field()?.style.setProperty('--p-hush', toCss(text)); // the field she can see: the line so far
			// v0.20 · her marks, her quote or a second row: the glass draws it (its newest letters fade in); else the
			// placeholder does and the light follows (A48)
			if (glassDraw({ text, marks: f.marks, quote: f.quote, done: false }, true, glassUp() ? null : f.lit)) inkStop();
			else inkTo(text);
			f.lit = text.length;
		}
		if (f.head < n) {
			f.raf = requestAnimationFrame(flowDraw);
			return;
		}
		if (f.ending) flowFinish(f);
	};
	/* a live line begins: the field empties at once (never a flash of the line before), the dial holds nothing
	   until her line is whole */
	const flowStart = (from, mode, lingered = 0, ctrl = null) => {
		stopFlow();
		delete document.documentElement.dataset.pHushTall;
		whole('');
		quoteAs(false); // v0.19 · plain until her line says it's a quote
		inkStart();
		flowing = {
			text: '', target: '', g: [], head: 0, budget: 0, pace: paceNow(), lastFrame: null, ending: null,
			marks: [], quote: false, lit: 0, raf: 0, ctrl, t0: performance.now(), drawn: 0, firstAt: null, lastAt: null,
			arrived: { first: null, last: null, steps: 0 } // the stream itself, numbers only (it teaches the pace)
		};
		shown = { line: '', from, mode, at: Date.now(), lingered, live: true };
		stillest = 0;
		return flowing;
	};
	/* what arrived becomes the head's target: where her words still agree with what was drawn the head stays (a line
	   that begins again, shorter, or a word the measure let go, walks back to where they part) */
	const flowTarget = (f, text, quote, marks) => {
		({ text, marks } = mendTones(text, marks)); // v0.26 · porcelain only where skin lives
		if (text !== f.target) {
			const g = graphemes(text);
			let same = 0;
			const was = f.g;
			const upTo = Math.min(f.head, g.length);
			while (same < upTo && g[same] === was[same]) same++;
			f.target = text;
			f.g = g;
			f.head = same;
		}
		f.marks = marks; // v0.20 · her markdown so far (closed spans only), in characters of what arrived
		if (quote !== f.quote) quoteAs((f.quote = quote)); // v0.19 · a quote from its first word (v0.20: in the glass)
	};
	const flowWake = (f) => {
		// v0.23 · hidden, her words gather and nothing moves: the line is drawn where it has reached once she's back
		if (document.visibilityState !== 'visible') {
			f.held = true;
			return;
		}
		if (!f.raf) f.raf = requestAnimationFrame(flowDraw);
	};
	/* more of her line is certain: the head follows it on the next frames */
	const flowLine = (f, text, quote = false, marks = []) => {
		if (flowing !== f) return;
		const a = f.arrived;
		if (text) {
			const t = performance.now();
			a.first ??= t;
			a.last = t;
			a.steps++;
		}
		flowTarget(f, text, quote, marks);
		flowWake(f);
	};
	document.addEventListener('visibilitychange', () => {
		const f = flowing;
		if (document.visibilityState !== 'visible' || !f || !f.held) return;
		f.held = false;
		f.lastFrame = null;
		if (!f.raf) f.raf = requestAnimationFrame(flowDraw);
	});
	/* her line is whole at the server: the head types to its end, then the dial holds it (flowFinish) · false when it
	   was let go · (a caller arming the next linger from here arms it at most BEHIND_MS before her last letter is
	   drawn: the linger's own quiet is tens of seconds, and her pauses count from the drawn line, as before) */
	const flowEnd = (f, line, from, how = null, quote = false, marks = []) => {
		if (flowing !== f) return false;
		flowTarget(f, String(line ?? ''), quote, Array.isArray(marks) ? marks : []);
		f.ending = { line, from, how, quote, marks: Array.isArray(marks) ? marks : [] };
		if (f.head >= f.g.length) flowFinish(f);
		else flowWake(f);
		return true;
	};
	/* her line is drawn to its last letter: the dial holds it this instant */
	const flowFinish = (f) => {
		const e = f.ending;
		if (flowing !== f || !e) return;
		f.ending = null;
		const { mode, lingered } = shown;
		stopFlow(false);
		// v0.19 · every pause counts from now, the moment her line is whole: how long it glowed before you answered,
		// the stillness while it glowed, the next linger (armed by the caller from here too)
		paint(e.line, e.from, mode, lingered, Date.now(), { ink: true, quote: e.quote, marks: e.marks });
		const end = performance.now();
		const a = f.arrived;
		const streamMs = a.first != null && a.last != null ? Math.round(a.last - a.first) : 0;
		const taught = paceLearn(String(e.line ?? '').length, streamMs, a.steps);
		story = {
			from: e.from,
			live: true,
			frames: f.drawn + 1, // her steps drawn, and the instant the dial took the whole line
			first_ms: f.firstAt != null ? Math.round(f.firstAt - f.t0) : Math.round(end - f.t0),
			span_ms: f.firstAt != null ? Math.round(end - f.firstAt) : 0,
			arrived: { steps: a.steps, span_ms: streamMs }, // v0.24 · how the stream itself came (its steps, its span)
			pace: f.pace === Infinity ? 'at once' : Math.round(f.pace), // v0.24 · the head's pace (chars a second)
			...(taught ? { taught } : {}), // v0.24 · what this line taught the pace (chars a second it streamed at)
			how: e.how ?? null,
			json: !!lastAsk?.json
		};
	};

	const paint = (line, from, mode = 'open', lingered = 0, at = Date.now(), o = {}) => {
		stopFlow(); // a live line still in hand gives way (its ask is let go)
		const mended = mendTones(line, o.marks); // v0.26 · porcelain only where skin lives: a line kept from before too
		if (mended.text !== line) {
			line = mended.text;
			if (Array.isArray(o.marks)) o = { ...o, marks: mended.marks };
		}
		delete document.documentElement.dataset.pHushTall; // a second row belongs to the line that asked for it
		// v0.20 · her line's look: as the server sent it now, else as it came earlier this session (a line kept for a
		// chat, a line read after her reply), else plain
		const given = o.quote !== undefined || Array.isArray(o.marks);
		const look = given ? { quote: o.quote === true, marks: Array.isArray(o.marks) ? o.marks : [] } : (looks.get(line ?? '') ?? { quote: false, marks: [] });
		if (given) remember(line ?? '', look);
		quoteAs(look.quote); // v0.19 · her quote while it glows (v0.20: in the glass, her display quotes' gradient)
		whole(line ?? ''); // written already: shown whole, at once (v0.16 · nothing replays at a typing pace)
		const inGlass = line ? glassDraw({ text: line, ...look, done: true }, !!o.ink) : false; // v0.20 · marks, a quote, rows
		if (o.ink && !inGlass) inkDone(line ?? ''); // a live line's light runs to its end (A48)
		else {
			inkStop(); // a line written earlier is lit at once (in the glass, its newest letters fade in on their own)
			if (!o.ink) story = { from, live: false, why: o.why ?? null };
		}
		shown = { line, from, mode, at, lingered, quote: look.quote, marks: look.marks };
		stillest = 0;
		if (mode === 'open' && line) {
			const recent = load(K.recent, []).filter((l) => l !== line);
			recent.unshift(line);
			save(K.recent, recent.slice(0, 8));
		}
		note('paint', { chars: line.length, from, mode });
	};

	/* the open queue holds { line, at } — a line written hours ago may name the wrong hour */
	const freshQueue = () => {
		const all = load(K.queue, []);
		const fresh = all.filter((i) => i && typeof i === 'object' && typeof i.line === 'string' && Date.now() - i.at < freshMs);
		if (fresh.length !== all.length) {
			save(K.queue, fresh);
			note('queue let go of stale lines', { dropped: all.length - fresh.length });
		}
		return fresh;
	};

	const pick = (list, last) => {
		if (!list.length) return null;
		const choices = list.length > 1 ? list.filter((l) => l !== last) : list;
		return choices[Math.floor(Math.random() * choices.length)];
	};

	/* v0.27 · her browser's session rides an http-only cookie on OWUI 0.14 (the old localStorage token is gone): the
	   app says whether she's signed in (window.petalSession, src/lib/utils/petal-auth.ts) and hands a bearer only
	   when the native bridge has one · token() answers "signed in?", authHeaders() is what a request carries (her
	   cookie speaks on its own) · before the app has said, hush asks anyway: a refusal is a normal miss */
	const session = () => {
		try {
			return window.petalSession ?? null;
		} catch (_) {
			return null;
		}
	};
	const token = () => {
		try {
			const s = session();
			if (s?.signedIn) return s.signedIn() || !!s.token?.() || !s.known?.() ? 'session' : null;
			return localStorage.getItem('token') || 'session';
		} catch (_) {
			return null;
		}
	};
	const authHeaders = () => {
		let b = '';
		try {
			b = session()?.token?.() || localStorage.getItem('token') || '';
		} catch (_) {}
		return b ? { Authorization: `Bearer ${b}` } : {};
	};
	const pageModel = () => {
		try {
			return JSON.parse(sessionStorage.getItem('selectedModels') ?? 'null')?.[0] ?? null;
		} catch (_) {
			return null;
		}
	};
	const fieldIsEmpty = () => !!emptyP();

	/* one request, recorded as numbers — every mode shares it */
	const askPetal = async (why, extra = {}, signal = null, { withDebug = debug, peek = false } = {}) => {
		const t = token();
		if (!t) {
			note('no token — not signed in on this page');
			return { ok: false, status: -1, data: null };
		}
		const mode = extra.mode ?? 'open';
		const model = pageModel();
		note('ask', { why, mode, chat: short(extra.chat_id), model: model ?? '(server picks)' });
		const t0 = performance.now();
		let r = null;
		let data = null;
		try {
			r = await rawFetch(LIVE_URL, {
				method: 'POST',
				signal,
				headers: { 'Content-Type': 'application/json', ...authHeaders() },
				body: JSON.stringify({
					model,
					device: phone ? 'phone' : 'computer', // the field is narrower on a phone
					avoid: load(K.recent, []).slice(0, 6),
					...nowFacts(), // v0.19 · her voice reading · a pick open (facts only)
					...extra,
					...(withDebug ? { debug: true } : {}),
					...(peek ? { peek: true } : {})
				})
			});
			data = await r.json().catch(() => null); // errors carry the why
		} catch (e) {
			if (e?.name === 'AbortError') {
				note('ask let go', { mode, why: 'a newer message or a new chat' });
				return { ok: false, status: -1, data: null, aborted: true };
			}
			if (leaving) return { ok: false, status: -1, data: null }; // page is closing, stay quiet
			const ms = Math.round(performance.now() - t0);
			lastAsk = { at: new Date().toLocaleTimeString(), mode, ms, status: 0, body: { detail: e?.message ?? 'offline' } };
			note('ask failed (network)', { ms, error: e?.message });
			return { ok: false, status: 0, data: null };
		}
		const ms = Math.round(performance.now() - t0);
		lastAsk = { at: new Date().toLocaleTimeString(), mode, ms, status: r.status, body: data };
		note(r.ok ? 'answer' : 'refused', {
			mode,
			status: r.status,
			ms,
			chars: data?.whisper ? data.whisper.length : 0,
			model: data?.model,
			picked_by: data?.picked_by,
			reason: data?.reason,
			detail: data?.detail
		});
		if (withDebug && data?.debug) {
			console.groupCollapsed('🌸 hush · what the server saw (numbers only)');
			console.log(data.debug);
			console.groupEnd();
		}
		return { ok: r.ok, status: r.status, data };
	};

	/* v0.19 · what you're doing right now, facts only (A52): her voice reading one of her replies to you (the one voice
	   thread: its state, the sentence of how many, the voice), a pick open in front of you (arriving · typing ·
	   ready · dead, and on the phone the side you're on). ids and numbers, never words. the server turns them into
	   slots; your Petal Hush words decide what she does with them */
	const nowFacts = () => {
		const out = {};
		try {
			const t = window.petalVoice?.thread;
			if (t && ['playing', 'paused', 'loading'].includes(t.state) && t.message_id) {
				// the thread's part is the sounding sentence's place in its reply (-1: her cue before it)
				const idx = Number.isFinite(t.part) && t.part >= 0 ? t.part : null;
				const mine = (t.rows ?? []).filter((r) => r.mid === t.message_id && !r.cue);
				const at = idx === null ? null : (mine.find((r) => r.idx === idx) ?? null);
				out.listening = {
					state: t.state,
					message_id: t.message_id,
					idx,
					of: mine.length || null,
					voice: t.voice ?? at?.voice ?? null
				};
			}
		} catch (_) {}
		try {
			const f = field();
			const scope = f?.closest?.('[data-petal-screen]') ?? document;
			const pick = [...scope.querySelectorAll('.petal-pick[data-petal-pick]')].find(
				(el) => el.getClientRects().length > 0 && !inert(el)
			);
			if (pick) {
				const state = pick.hasAttribute('data-pick-dead')
					? 'dead'
					: pick.hasAttribute('data-pick-typing')
						? 'typing'
						: pick.querySelector('[data-pick-this]')
							? 'ready'
							: 'arriving';
				const seen = Number(pick.dataset.pickSeen);
				out.pick = { open: true, state, phone: phone, ...(phone && Number.isFinite(seen) ? { side: seen + 1 } : {}) };
			}
		} catch (_) {}
		return out;
	};

	/* a live ask (v0.16, A47): her line arrives as she writes it — onLine(text) at each step (the line so far,
	   every letter the server is sure of), onLine('') when she begins again because it grew past the field,
	   then the very answer a whole ask gets. an older server answers JSON: read as before */
	const askLive = async (why, extra, signal, onLine) => {
		const t = token();
		if (!t) {
			note('no token — not signed in on this page');
			return { ok: false, status: -1, data: null };
		}
		const mode = extra.mode ?? 'open';
		const model = pageModel();
		note('ask', { why, mode, chat: short(extra.chat_id), model: model ?? '(server picks)', live: true });
		const t0 = performance.now();
		let r = null;
		let data = null;
		let firstMs = null;
		let steps = 0;
		let json = false; // v0.17 · the server answered whole (JSON) to a live ask: an older backend
		try {
			r = await rawFetch(LIVE_URL, {
				method: 'POST',
				signal,
				headers: { 'Content-Type': 'application/json', ...authHeaders() },
				body: JSON.stringify({
					model,
					device: phone ? 'phone' : 'computer',
					avoid: load(K.recent, []).slice(0, 6),
					...nowFacts(), // v0.19 · her voice reading · a pick open (facts only)
					...extra,
					stream: true,
					...(debug ? { debug: true } : {})
				})
			});
			const type = r.headers.get('content-type') ?? '';
			if (r.ok && type.includes('ndjson') && r.body) {
				const reader = r.body.getReader();
				const dec = new TextDecoder();
				let buf = '';
				const take = (raw) => {
					if (!raw.trim()) return;
					let ev = null;
					try {
						ev = JSON.parse(raw);
					} catch (_) {
						return;
					}
					if (ev?.t === 'line') {
						firstMs ??= Math.round(performance.now() - t0);
						steps++;
						onLine(String(ev.text ?? ''), ev.quote === true, Array.isArray(ev.marks) ? ev.marks : []); // v0.20 · her marks
					} else if (ev?.t === 'again') {
						note('she begins again, shorter', { why: ev.why });
						onLine('', false, []);
					} else if (ev?.t === 'done') {
						const { t: _t, ...rest } = ev;
						data = rest;
					}
				};
				for (;;) {
					const { value, done } = await reader.read();
					if (done) break;
					buf += dec.decode(value, { stream: true });
					let i;
					while ((i = buf.indexOf('\n')) >= 0) {
						take(buf.slice(0, i));
						buf = buf.slice(i + 1);
					}
				}
				take(buf + dec.decode());
			} else {
				data = await r.json().catch(() => null);
				json = r.ok && !!data?.whisper; // a line, whole: this server doesn't stream yet (or a proxy turned it)
				if (json)
					tellOnce(
						'json',
						'her line came whole (JSON), not as she writes it — is openwebui restarted on this build? (petal-launcher.sh restart openwebui)'
					);
			}
		} catch (e) {
			if (e?.name === 'AbortError') {
				note('ask let go', { mode, why: 'a newer message, a new chat, or you began writing' });
				return { ok: false, status: -1, data: null, aborted: true };
			}
			if (leaving) return { ok: false, status: -1, data: null };
			const ms = Math.round(performance.now() - t0);
			lastAsk = { at: new Date().toLocaleTimeString(), mode, ms, status: 0, body: { detail: e?.message ?? 'offline' } };
			note('ask failed (network)', { ms, error: e?.message });
			return { ok: false, status: 0, data: null };
		}
		const ms = Math.round(performance.now() - t0);
		const status = data?.status ?? r.status; // a stream that failed says so in its last word
		const ok = r.ok && !(Number(data?.status) >= 400);
		lastAsk = { at: new Date().toLocaleTimeString(), mode, ms, status, body: data, first_ms: firstMs, steps, json };
		note(ok ? 'answer' : 'refused', {
			mode,
			status,
			ms,
			first_ms: firstMs,
			steps,
			json,
			how: data?.how ?? null,
			chars: data?.whisper ? data.whisper.length : 0,
			model: data?.model,
			picked_by: data?.picked_by,
			reason: data?.reason,
			detail: data?.detail
		});
		if (debug && data?.debug) {
			console.groupCollapsed('🌸 hush · what the server saw (numbers only)');
			console.log(data.debug);
			console.groupEnd();
		}
		return { ok, status, data };
	};

	const miss = (why, tried) => {
		misses++;
		if (misses === 1) {
			console.info('🌸 petal hush: no whisper —', why);
			if (Array.isArray(tried)) for (const t of tried) console.info(`   ↳ ${t.model}: ${t.error}`);
		}
		if (misses >= 3) {
			live = false;
			replyLive = false;
			console.info('🌸 petal hush: resting until reload, the pool carries the room');
		}
	};

	/* ── v0.31 · her listening comes first (A-HUSH-b) ───────────
	   while her voice reads to her (the one voice thread: a reply, a quote, a pick's sides; playing, loading its next
	   sentence, or paused mid-way), no line appears in her field, and none until her voice has finished plus her
	   speak offset · the thread says when it starts and stops (`petal:voice`, an event): nothing polls · a reading
	   paused longer than PAUSE_HOLD_MS lets go, as her voice's own gate forgets a still reading · what waits: one
	   action per kind (open · enter · reply · linger · thumb · refit), the newest of each */
	const PAUSE_HOLD_MS = 180000;
	const threadNow = () => {
		try {
			return window.petalVoice?.thread ?? null;
		} catch (_) {
			return null;
		}
	};
	let sounding = false; // what hush last knew of her voice
	let voiceEndedAt = 0; // when it last stopped holding the field (0: not since this page began)
	let pausedAt = 0; // when the reading she paused was paused
	/* ms her voice still holds the field: Infinity while it plays or loads, a pause's time left, 0 when it's quiet */
	const voiceHoldMs = () => {
		const state = threadNow()?.state ?? null;
		const now = Date.now();
		if (state !== 'paused') pausedAt = 0;
		let hold = 0;
		if (state === 'playing' || state === 'loading') hold = Infinity;
		else if (state === 'paused') {
			pausedAt = pausedAt || now;
			hold = Math.max(0, pausedAt + PAUSE_HOLD_MS - now);
		}
		if (sounding && hold === 0) voiceEndedAt = state === 'paused' ? pausedAt + PAUSE_HOLD_MS : now;
		sounding = hold > 0;
		return hold;
	};
	/* ms until a line may appear: her voice's hold, then her speak offset after it */
	const quietLeftMs = () => {
		const hold = voiceHoldMs();
		if (hold === Infinity) return Infinity;
		if (hold > 0) return hold + speakOffset * 1000;
		return Math.max(0, voiceEndedAt + speakOffset * 1000 - Date.now());
	};
	const quietNow = () => quietLeftMs() === 0;
	const voiceWaits = new Map(); // kind → { fn, notBefore, timer, since, elsewhere, looking }
	/* v0.31 · her voice reading where this page can't hear it (the server said so): before asking again, hush looks at
	   the listening door (nothing asked of her model, her field untouched), and only asks once it says she's done */
	let listenRetryMs = 3000;
	const listeningElsewhere = async () => {
		if (!token()) return null;
		try {
			const r = await rawFetch(LISTEN_URL, { headers: { Accept: 'application/json', ...authHeaders() }, cache: 'no-store' });
			if (!r.ok) return null; // an older server (no door): the ask itself says it
			const d = await r.json().catch(() => null);
			listenRetryMs = retryOf(d);
			return d?.listening === true ? true : d?.listening === false ? false : null;
		} catch (_) {
			return null;
		}
	};
	const quietTick = () => {
		for (const [kind, w] of [...voiceWaits]) {
			if (voiceWaits.get(kind) !== w) continue;
			clearTimeout(w.timer);
			const left = Math.max(quietLeftMs(), w.notBefore - Date.now());
			if (left === Infinity) continue; // her voice sounds: its own end wakes this
			if (left > 0) {
				w.timer = setTimeout(quietTick, timerMs(left));
				continue;
			}
			if (w.elsewhere) {
				if (w.looking) continue;
				w.looking = true;
				void listeningElsewhere().then((still) => {
					w.looking = false;
					if (voiceWaits.get(kind) !== w) return;
					if (still === true) w.notBefore = Date.now() + listenRetryMs; // she still listens: look again later
					else w.elsewhere = false; // done (or her voice can't say): the ask goes, and says it if not
					quietTick();
				});
				continue;
			}
			voiceWaits.delete(kind);
			note('her voice has finished: it goes on', { what: kind, waited_s: Math.round((Date.now() - w.since) / 1000) });
			try {
				w.fn();
			} catch (e) {
				console.warn('🌸 petal hush:', kind, e);
			}
		}
	};
	/* one action waits for quiet (the newest of its kind) · retryMs: not before then either (the server's retry_s, when
	   her voice reads somewhere this page can't hear) */
	const afterQuiet = (kind, fn, retryMs = 0) => {
		const was = voiceWaits.get(kind);
		if (was) clearTimeout(was.timer);
		voiceWaits.set(kind, { fn, notBefore: Date.now() + Math.max(0, retryMs), timer: 0, since: was?.since ?? Date.now(), elsewhere: retryMs > 0, looking: false });
		if (!was) note('waits while she listens', { what: kind, sounding: voiceHoldMs() > 0, retry_s: Math.round(retryMs / 100) / 10 });
		quietTick();
	};
	const quietDrop = (kind) => {
		const w = voiceWaits.get(kind);
		if (!w) return;
		clearTimeout(w.timer);
		voiceWaits.delete(kind);
	};
	const retryOf = (data) => {
		const n = Number(data?.retry_s);
		return (Number.isFinite(n) && n > 0 ? n : 3) * 1000;
	};
	/* the field back to what it said before a line began to appear (a line that appeared over nothing leaves nothing) */
	const restoreBefore = (before, why) => {
		stopFlow(false);
		if (before?.line != null) {
			paint(before.line, before.from, before.mode, before.lingered, before.at, { why, quote: before.quote === true, marks: before.marks ?? [] });
			return;
		}
		whole('');
		inkStop();
		shown = { line: null, from: null, mode: before?.mode ?? null, at: Date.now(), lingered: 0 };
		story = { from: null, live: false, why };
	};
	/* her voice began while a line was still appearing (its words arriving, or still typing in): it stops appearing.
	   the field goes back to what it said, the ask is let go, and the path that wrote it asks again once her voice
	   has finished plus her offset (each path says how: flow.onYield) */
	const voiceYield = () => {
		const f = flowing;
		if (!f || !f.onYield || f.yielded || voiceHoldMs() === 0) return;
		f.yielded = true;
		note('her voice began: the line appearing gives way', { from: shown.from, drawn: f.drawn });
		try {
			f.onYield();
		} catch (e) {
			console.warn('🌸 petal hush: yield', e);
		}
	};
	// her voice began, paused or ended: hush learns it at once (so the end is known, and her offset counted from it,
	// even with nothing waiting), a line still appearing gives way, then what waits looks again
	addEventListener('petal:voice', () => {
		voiceHoldMs();
		voiceYield();
		quietTick();
	});

	/* ── open mode: a new chat ────────────────────────────── */
	/* v0.16 · she writes the line live, as you open the chat (one ask, the one a refill always made); the pool
	   (and any line still queued from before) carries the room only when she can't: resting, missed, gently
	   stopped, or signed out — shown whole */
	/* why the pool carries the room right now (v0.17 · told by petalHush.why()) */
	const poolWhy = () =>
		!live
			? 'live is off for open mode (a dial in your hush.json, or 3 misses)'
			: restingAt === navs
				? `live rests until you navigate (the last ask missed${lastAsk?.status ? ': ' + lastAsk.status : ''})`
				: !token()
					? 'not signed in on this page'
					: 'her open line could not be asked';
	const show = () => {
		// v0.31 · never while she listens: the field rests, and her open line comes once her voice has finished
		if (!quietNow()) {
			if (shown.line && shown.mode !== 'rest' && !flowing) paint(restLine, 'rest (while she listens)', 'rest', 0, Date.now(), { why: 'her voice is reading to her: her open line comes once it has finished' });
			return void afterQuiet('open', () => !chatIdOf() && show());
		}
		// v0.17 · her open line still on its way stays (a second new-chat page while she writes it adopts it)
		if (inflight && openFlow && flowing === openFlow && live && token()) {
			openNav = navs;
			return void note('her open line is still on its way: kept');
		}
		if (live && !inflight && restingAt !== navs && token()) return void openLive();
		showPool(poolWhy());
	};

	const showPool = (why = null) => {
		const queue = freshQueue();
		const fromQueue = queue.shift()?.line;
		const line = fromQueue ?? pick(poolNow(), load(K.recent, [])[0]); // v0.30 · the lines that fit her field at its size now
		save(K.queue, queue);
		if (line) {
			paint(line, fromQueue ? 'queue (petal, written earlier)' : 'pool', 'open', 0, Date.now(), { why });
			lingerArm(null, 0);
		} else {
			inkStop();
			story = { from: NOTHING_FITS, live: false, why }; // v0.17 · the field rests empty, said why
			note('nothing to paint', { pool: pool.length, queue: queue.length });
		}
	};

	/* v0.30 · a pool line chosen before her field could be measured (the glass first finding her field) or before her
	   look reached the page (its first petal:look), chosen again for her field at its size: only a line from her pool,
	   and only for another that fits · an open line that found nothing to fit then, given one now · true when it chose */
	const poolRefit = () => {
		if (!quietNow()) {
			afterQuiet('refit', poolRefit); // v0.31 · never while she listens: chosen again once her voice has finished
			return false;
		}
		const from = shown.from ?? '';
		if (!shown.line && story?.from === NOTHING_FITS && !chatIdOf() && !flowing) {
			if (!poolNow().length) return false;
			showPool(story.why ?? null);
			note('a pool line found for her field', { now: shown.line?.length ?? 0, px: fieldPx() });
			return true;
		}
		if (!shown.line || !/pool/.test(from)) return false;
		const reply = /reply pool/.test(from);
		const list = reply ? replyNow() : poolNow();
		if (!list.length || list.includes(shown.line)) return false;
		const was = shown.line.length;
		if (reply) paint(pick(list, shown.line), from, 'reply', 0, Date.now(), { why: story?.why ?? null });
		else {
			const line = pick(list, shown.line);
			paint(line, from, shown.mode ?? 'open', 0, Date.now(), { why: story?.why ?? null });
		}
		note('a pool line chosen again for her field', { was, now: shown.line?.length ?? 0, px: fieldPx() });
		return true;
	};

	let openFlow = null; // v0.17 · the flow of the open ask in flight
	let openNav = -1; // the navigation it belongs to (adopted by a later new-chat page)
	const openLive = async () => {
		if (chatIdOf()) return; // the open line is for new chats — inside a chat, reply mode speaks
		inflight = true;
		openNav = navs;
		const before = { ...shown }; // v0.31 · what the field said, kept if her voice turns out to be reading somewhere
		const ctrl = new AbortController();
		const f = flowStart('live (petal, as she writes it)', 'open', 0, ctrl);
		openFlow = f;
		f.onYield = () => {
			lingerStop('her voice began'); // a line already whole had armed its quiet
			restoreBefore(before, 'her voice began: the field went back to what it said');
			ctrl.abort();
			afterQuiet('open', () => !chatIdOf() && show());
		};
		let res;
		try {
			res = await askLive('a new chat', { mode: 'open' }, ctrl.signal, (text, quote, marks) => flowLine(f, text, quote, marks));
		} finally {
			inflight = false;
			if (openFlow === f) openFlow = null;
		}
		const navAtAsk = openNav;
		if (f.yielded) return; // v0.31 · her voice began: asked again once it has finished
		if (res.aborted || navAtAsk !== navs || chatIdOf()) return; // she moved on: whatever is there now stays
		const { ok, status, data } = res;
		const line = data?.whisper;
		if (line) {
			misses = 0;
			if (flowEnd(f, line, 'live (petal, as she wrote it)', data?.how, data?.quote === true, data?.marks)) lingerArm(null, 0);
			return;
		}
		if (data?.listening) {
			// v0.31 · her voice reads to her where this page can't hear it (the server knows): nothing was asked, the
			// field keeps what it said, her open line waits
			if (flowing === f) restoreBefore(before, 'her voice is reading to her: the field kept what it said');
			return void afterQuiet('open', () => !chatIdOf() && show(), retryOf(data));
		}
		if (status > 0 && !ok) miss(`${status} ${data?.detail ?? ''}`.trim(), data?.tried);
		else if (status === 0) miss(lastAsk?.body?.detail ?? 'offline'); // -1 = not signed in, not a miss
		if (ok && data?.gentle_stop) note('gentle stop — Petal is being tucked in, the pool carries the room');
		else if (ok) tellOnce('trimmed', 'Petal answered but the line was trimmed —', data?.reason ?? 'no reason given', '· petalHush.peek() shows her words, for your eyes');
		else if (status === 404) {
			live = false;
			note('live off: endpoint missing (404)');
		}
		restingAt = navAtAsk;
		note('resting until next navigation');
		if (flowing === f) {
			stopFlow(false);
			showPool(
				status > 0 && !ok
					? `her live line missed (${status}${data?.detail ? ' ' + data.detail : ''})`
					: ok && data?.gentle_stop
						? 'Petal is being tucked in (the gentle stop)'
						: ok
							? `she answered but no line survived (${data?.reason ?? 'no reason given'}${data?.how?.whole ? ' · ' + data.how.whole : ''})`
							: 'her live line could not be asked (offline?)'
			); // the pool carries the room
		}
	};

	/* ── reply mode: inside a chat ────────────────────────── */
	/* how long her reply takes to read, minus what you read while it streamed,
	   minus the time she already spent writing the whisper */
	const readWait = (pace) => {
		if (!pace || !Number.isFinite(+pace.reply_chars)) return 0;
		const left = Math.max(0, (pace.reply_chars / readCps) * 1000 - (+pace.stream_ms || 0));
		const need = Math.min(readMax * 1000, readBase * 1000 + left);
		return Math.max(0, need - (+pace.gen_ms || 0));
	};

	/* v0.16 · after your message the server waits for her reply and answers its pace only ({ready, pace}): you
	   read her first, and then she writes her line live, so the words in the field are the ones she's writing
	   right then (begin answering before that and nothing is asked at all). opening a chat she already
	   finished asks live at once */
	const askReply = async (chatId, messageId, why) => {
		quietDrop('reply'); // v0.33 · one of the exchange before, still waiting for her voice, is over (it woke for nothing)
		replyDrop('a newer one is asked'); // v0.34 · or for an empty field
		if (!replyLive) return;
		replyCtrl?.abort(); // one reply ask at a time — the newest message wins
		const ctrl = new AbortController();
		replyCtrl = ctrl;
		replyFor = { chatId, messageId };
		const fresh = why === 'after your message';
		if (!fresh) return streamReply(chatId, messageId, why, ctrl);
		const res = await askPetal(
			why,
			{ mode: 'reply', chat_id: chatId, message_id: messageId, avoid: replyRecent.get(chatId) ?? [], wait: 'only' },
			ctrl.signal
		);
		if (replyCtrl === ctrl) {
			replyCtrl = null;
			replyFor = null;
		}
		if (res.aborted) return;
		const { ok, status, data } = res;
		const line = data?.whisper;
		if (fresh && data?.pace && chatIdOf() === chatId)
			anchor = { at: Date.now() - (+data.pace.gen_ms || 0), kind: 'reply' }; // when she finished, near enough
		if (data?.ready) {
			if (chatIdOf() !== chatId) return note('you left before she whispered', { chat: short(chatId) });
			// v0.34 · her words in the field or not, the reading begins: what it leads to waits for an empty field (streamReply)
			const wait = readWait(data.pace);
			if (wait > 0) return readStart(chatId, null, wait, data.pace, messageId);
			return void streamReply(chatId, messageId, 'after your message');
		}
		if (line) {
			misses = 0;
			remember(line, { quote: data?.quote === true, marks: Array.isArray(data?.marks) ? data.marks : [] }); // v0.20
			replyCache.set(chatId, line);
			replyRecent.set(chatId, [line, ...(replyRecent.get(chatId) ?? []).filter((l) => l !== line)].slice(0, 6));
			if (chatIdOf() === chatId) {
				const wait = fresh ? readWait(data?.pace) : 0;
				if (wait > 0 && fieldIsEmpty()) readStart(chatId, line, wait, data.pace);
				else if (fresh && !fieldIsEmpty()) note('you were already answering — her line waits in the cache');
				else {
					const land = () => {
						if (chatIdOf() !== chatId) return;
						paint(line, 'reply (petal, just now)', 'reply', 0, Date.now(), { why: 'an older server answered her reply line whole' });
						lingerArm(chatId, 0);
					};
					if (quietNow()) land();
					else afterQuiet('reply', land); // v0.31 · never while she listens
				}
			} else note('reply kept for later', { chat: short(chatId), chars: line.length });
		} else if (status > 0 && !ok) {
			miss(`${status} ${data?.detail ?? ''}`.trim(), data?.tried);
		} else if (status === 0) {
			miss(lastAsk?.body?.detail ?? 'offline');
		} else if (ok && data?.gentle_stop) {
			note('gentle stop — no reply whisper while Petal is tucked in');
		} else if (ok && data?.reason && !/superseded|page left/.test(data.reason)) {
			tellOnce('reply-' + data.reason, 'no reply whisper —', data.reason);
		}
	};

	/* v0.16 · her reply line, live: it streams into the field as she writes it; a miss lets the field go back to
	   what it said before (the rest line, a reply line of the pool) */
	const streamReply = async (chatId, messageId, why, ctrl = null) => {
		if (!replyLive || chatIdOf() !== chatId) return;
		if (tw && tw.chatId === chatId && !tw.timer) {
			// v0.33 · her thumb comes first: its whisper is being written, or kept for this field (her voice's end wakes both
			// in the same instant, and this one took the field from it) · kept as what her thumb paused: asked if hers brings
			// no line · one that waits for Petal to come back (its timer), or waited too long, holds nothing up
			if (!tw.ctrl && thumbStale(tw)) thumbStop('it waited longer than her queue stays fresh');
			else {
				if (ctrl && ctrl === replyCtrl) {
					replyCtrl = null;
					replyFor = null;
				}
				tw.paused = { writing: { messageId: messageId ?? null }, read: null, linger: null };
				if (tw.field) fieldMoved(); // her field may have emptied unseen
				return note('the reply whisper gives way to her thumb');
			}
		} else if (!tw && flowing?.hers) {
			// v0.33 · her thumb's whisper is whole and still typing itself in: she reads it, then this one comes
			if (ctrl && ctrl === replyCtrl) {
				replyCtrl = null;
				replyFor = null;
			}
			return readStart(chatId, null, speakMs(flowing.target), null, messageId);
		}
		// v0.34 · her words are in the field, or just left it with her message: it waits (a field still arriving holds none)
		if (field() && (!fieldIsEmpty() || goesMs() > 0)) return replyKeep(chatId, messageId, why, ctrl);
		if (!quietNow()) {
			// v0.31 · her voice is reading to her (her reply aloud, most often): her whisper waits until it has finished
			// plus her offset · the ask stays hers until then (a newer message lets it go)
			if (!ctrl || ctrl !== replyCtrl) {
				replyCtrl?.abort();
				ctrl = ctrl ?? new AbortController();
			}
			replyCtrl = ctrl;
			replyFor = { chatId, messageId };
			const c = ctrl;
			return void afterQuiet('reply', () => {
				if (c.signal.aborted || replyCtrl !== c || chatIdOf() !== chatId) return;
				void streamReply(chatId, messageId, why, c);
			});
		}
		if (!ctrl || ctrl !== replyCtrl) {
			replyCtrl?.abort();
			ctrl = ctrl ?? new AbortController();
		}
		replyCtrl = ctrl;
		replyFor = { chatId, messageId };
		const before = { ...shown };
		const f = flowStart('reply (petal, as she writes it)', 'reply', 0, ctrl);
		f.onYield = () => {
			lingerStop('her voice began'); // a line already whole had armed its quiet
			restoreBefore(before, 'her voice began: the field went back to what it said');
			ctrl.abort();
			if (chatIdOf() === chatId) void streamReply(chatId, messageId, why); // it waits for her voice, then a fresh ask
		};
		/* v0.34 · she began to write before its first letter: she never saw it, so it waits for the field again, which goes
		   back to what it said under her words */
		f.again = () => {
			lingerStop('her reply whisper waits for the field'); // a line already whole had armed its quiet
			restoreBefore(before, 'you began writing before her reply whisper: the field kept what it said');
			replyKeep(chatId, messageId, why, ctrl);
		};
		const res = await askLive(
			why,
			{ mode: 'reply', chat_id: chatId, message_id: messageId, avoid: replyRecent.get(chatId) ?? [] },
			ctrl.signal,
			(text, quote, marks) => flowLine(f, text, quote, marks)
		);
		if (replyCtrl === ctrl) {
			replyCtrl = null;
			replyFor = null;
		}
		if (res.aborted || f.yielded) return;
		const { ok, status, data } = res;
		const line = data?.whisper;
		if (line) {
			misses = 0;
			replyCache.set(chatId, line);
			replyRecent.set(chatId, [line, ...(replyRecent.get(chatId) ?? []).filter((l) => l !== line)].slice(0, 6));
			if (flowEnd(f, line, 'reply (petal, as she wrote it)', data?.how, data?.quote === true, data?.marks)) lingerArm(chatId, 0);
			return;
		}
		if (data?.listening) {
			// v0.31 · her voice reads to her where this page can't hear it (the server knows): nothing was asked, the
			// field keeps what it said, and her whisper is asked again once it has finished
			if (flowing === f && chatIdOf() === chatId) restoreBefore(before, 'her voice is reading to her: the field kept what it said');
			else if (flowing === f) stopFlow(false);
			if (!replyCtrl && !ctrl.signal.aborted && chatIdOf() === chatId) {
				replyCtrl = ctrl;
				replyFor = { chatId, messageId };
				afterQuiet('reply', () => {
					if (ctrl.signal.aborted || replyCtrl !== ctrl || chatIdOf() !== chatId) return;
					void streamReply(chatId, messageId, why, ctrl);
				}, retryOf(data));
			}
			return;
		}
		if (status > 0 && !ok) miss(`${status} ${data?.detail ?? ''}`.trim(), data?.tried);
		else if (status === 0) miss(lastAsk?.body?.detail ?? 'offline');
		else if (ok && data?.gentle_stop) note('gentle stop — no reply whisper while Petal is tucked in');
		else if (ok && data?.reason && !/superseded|page left/.test(data.reason))
			tellOnce('reply-' + data.reason, 'no reply whisper —', data.reason);
		if (flowing === f) {
			stopFlow(false);
			if (before.line != null && chatIdOf() === chatId)
				paint(before.line, before.from, before.mode, before.lingered, before.at, { why: 'her reply line missed: the field went back to what it said', quote: before.quote === true, marks: before.marks ?? [] }); // what the field said before
		}
	};

	const enterChat = (chatId) => {
		const cached = replyCache.get(chatId);
		if (tw && tw.chatId !== chatId) thumbStop('a different page');
		if (rw && rw.chatId !== chatId) replyDrop('a different page');
		lingerStop('a different page');
		readStop('a different page');
		quietDrop('enter');
		anchor = { at: Date.now(), kind: 'open' };
		if (!quietNow()) {
			// v0.31 · her voice is reading to her: the field rests, and the line kept for this chat (or a line of her
			// reply pool) comes once it has finished, unless her live reply line speaks first
			paint(restLine, 'rest (while she listens)', 'rest', 0, Date.now(), { why: 'her voice is reading to her: the field rests until it has finished' });
			afterQuiet('enter', () => {
				if (chatIdOf() !== chatId || !fieldIsEmpty() || flowing) return;
				if (cached) {
					paint(cached, 'reply (petal, earlier in this chat)', 'reply', 0, Date.now(), { why: 'the line she wrote here earlier (this page session), kept' });
					lingerArm(chatId, 0);
				} else if (!(replyFor && replyFor.chatId === chatId) && replyNow().length)
					paint(pick(replyLines, shown.line), 'reply pool', 'reply', 0, Date.now(), { why: 'a line of your reply pool until she speaks here' });
			});
		} else if (cached) {
			paint(cached, 'reply (petal, earlier in this chat)', 'reply', 0, Date.now(), { why: 'the line she wrote here earlier (this page session), kept' });
			lingerArm(chatId, 0);
		}
		else if (replyNow().length) paint(pick(replyLines, shown.line), 'reply pool', 'reply', 0, Date.now(), { why: 'a line of your reply pool until she speaks here' });
		else paint(restLine, 'rest (until she speaks here)', 'rest', 0, Date.now(), { why: 'the rest line until she speaks here' });
		clearTimeout(openTimer);
		if (!replyLive || !replyOnOpen) return;
		/* a brand-new chat arrives here right as its first message is sent —
		   give that send a moment to claim the whisper with the real reply id */
		openTimer = setTimeout(() => {
			if (chatIdOf() !== chatId) return;
			if (replyFor && replyFor.chatId === chatId) return;
			if (cached) return; // she already whispered here this session
			askReply(chatId, null, 'opened this chat');
		}, 700);
	};

	const onSend = (chatId, messageId) => {
		note('send seen', { chat: short(chatId) });
		clearTimeout(openTimer);
		const hers = thumbCarry(chatId); // v0.33 · her thumb's whisper is kept through her send (true: it's being written right now)
		lingerStop('you sent a message');
		readStop('you sent a message');
		replyDrop('you sent a message');
		goesAt = 0; // v0.34 · it has left
		anchor = { at: Date.now(), kind: 'send' }; // until she's done and hush hears when
		quietDrop('enter');
		if (hers) note('her thumb whisper goes on while she writes');
		else if (replyNow().length && quietNow()) paint(pick(replyLines, shown.line), 'reply pool (while she writes)', 'reply', 0, Date.now(), { why: 'a line of your reply pool while she writes her reply' });
		else paint(restLine, 'rest (while she writes)', 'rest', 0, Date.now(), { why: 'the rest line while she writes her reply' });
		askReply(chatId, messageId, 'after your message');
	};

	/* ── v0.34 · a reply's whisper, kept for an empty field (A-VIBES-e) ─────
	   due while her words are in the field: it's hers still, asked once they're gone. nothing is in flight meanwhile */
	let rw = null; // { chatId, messageId, why, settle }
	const replyKeep = (chatId, messageId, why, ctrl = null) => {
		if (ctrl && ctrl === replyCtrl) {
			replyCtrl = null;
			replyFor = null;
		}
		clearTimeout(rw?.settle);
		if (!rw) note('the reply whisper waits: field not empty');
		rw = { chatId, messageId: messageId ?? null, why, settle: 0 };
		fieldMoved(); // watched from here, and looked at once (her field may have emptied unseen)
	};
	const replyDrop = (why) => {
		if (!rw) return;
		clearTimeout(rw.settle);
		rw = null;
		fieldRest();
		note('the reply whisper let go', { why });
	};
	const replyAsk = (r) => {
		if (rw !== r) return;
		rw = null;
		fieldRest();
		void streamReply(r.chatId, r.messageId, r.why); // her thumb first, her words, her voice: each looked at again there
	};

	/* ── reading: her whisper waits while you read her ──────
	   the same focused clock as linger — time behind other windows
	   doesn't count as reading. one timeout, no polling. */
	let rd = null; // { chatId, line, needMs, bankedMs, resumedAt, timer }
	const readStop = (why) => {
		if (!rd) return;
		clearTimeout(rd.timer);
		note('reading let go', { why });
		rd = null;
	};
	const readClock = () => {
		if (!rd) return;
		clearTimeout(rd.timer);
		if (present()) {
			rd.resumedAt = rd.resumedAt ?? Date.now();
			const left = rd.needMs - rd.bankedMs - (Date.now() - rd.resumedAt);
			rd.timer = setTimeout(readDone, timerMs(left)); // v0.31 · a long wait is armed in steps (readDone looks again)
		} else if (rd.resumedAt) {
			rd.bankedMs += Date.now() - rd.resumedAt;
			rd.resumedAt = null;
		}
	};
	const readStart = (chatId, line, needMs, pace, messageId = null) => {
		readStop('a newer whisper');
		rd = { chatId, line, messageId, needMs, bankedMs: 0, resumedAt: null, timer: null }; // line null: she writes it after
		note('she waits while you read', {
			seconds: Math.round(needMs / 1000),
			reply_chars: pace?.reply_chars,
			streamed_s: Math.round((+pace?.stream_ms || 0) / 1000),
			wrote_whisper_s: Math.round((+pace?.gen_ms || 0) / 1000)
		});
		readClock();
	};
	const readDone = () => {
		const r = rd;
		if (r && r.resumedAt != null && r.needMs - r.bankedMs - (Date.now() - r.resumedAt) > 50) return readClock(); // v0.31 · not yet
		rd = null;
		if (!r || chatIdOf() !== r.chatId) return;
		if (!r.line) return void streamReply(r.chatId, r.messageId ?? null, 'after you read her'); // v0.16: live now (v0.31: once her voice has finished · v0.34: and her field is empty)
		if (!fieldIsEmpty()) return note('you began first — her line stays in the cache');
		const land = () => {
			if (chatIdOf() !== r.chatId || !fieldIsEmpty()) return;
			paint(r.line, 'reply (petal, after you read her)', 'reply', 0, Date.now(), { why: 'an older server answered her reply line whole' });
			lingerArm(r.chatId, 0);
		};
		if (quietNow()) land();
		else afterQuiet('reply', land); // v0.31 · never while she listens
	};

	/* ── linger: you're quiet, she notices ───────────────────
	   the clock only runs while the page is visible AND focused —
	   a laptop window behind others doesn't count, a phone in your
	   hand does. no polling: focus / blur / visibility events move
	   the clock, one timeout waits for the moment. */
	let lw = null; // { chatId, count, shownAt, focusedMs, needMs, resumedAt, timer, ctrl, waiting }
	const present = () => document.visibilityState === 'visible' && document.hasFocus();

	/* ── presence: how sure is she that you're here? ─────── */
	const phone = matchMedia('(pointer: coarse)').matches;
	let lastStir = Date.now(); // page load counts as a stir
	const confidence = () => {
		if (document.visibilityState !== 'visible') return 0;
		return confidenceAt((Date.now() - lastStir) / 1000);
	};
	const confidenceAt = (age) => {
		if (phone) return Math.min(1, 0.75 + 0.25 * Math.exp(-age / presenceFadePhone)); // screen on ≈ in your hand
		return Math.min(1, (document.hasFocus() ? 0.35 : 0.1) + 0.65 * Math.exp(-age / presenceFade));
	};
	/* v0.31 · each device its own presence floor: her computer can be left with its window open (an empty room), her
	   phone closes itself or runs out (presence_min_phone 0: presence never blocks there) */
	const presenceNeed = () => (phone ? presenceMinPhone : presenceMin);
	let lastStill = null; // { ms, at } — the most recent stillness a stir ended
	const presenceWord = (c) => (c >= 0.85 ? 'right here' : c >= 0.65 ? 'probably here' : c >= 0.45 ? 'maybe drifting' : 'likely away');

	const lingerStop = (why) => {
		quietDrop('linger');
		if (!lw) return;
		clearTimeout(lw.timer);
		lw.ctrl?.abort();
		note('linger rests', { why });
		lw = null;
	};

	const lingerClock = () => {
		if (!lw || lw.ctrl || lw.voice) return; // already asking her · v0.31: waiting for her voice to finish
		clearTimeout(lw.timer);
		if (present()) {
			lw.resumedAt = lw.resumedAt ?? Date.now();
			const left = lw.needMs - lw.focusedMs - (Date.now() - lw.resumedAt);
			lw.timer = setTimeout(lingerFire, timerMs(left)); // v0.31 · a long wait in steps (lingerFire looks again)
		} else if (lw.resumedAt) {
			lw.focusedMs += Date.now() - lw.resumedAt; // pause: bank what was focused
			lw.resumedAt = null;
		}
	};

	/* v0.28 · how long her voice would take to say a line, in ms (VOICE-TAIL's expected_s: every character at her
	   pace, a hangul block ×speakHangulX, never under speakMin) + the offset */
	const isHangul = (cp) => (cp >= 0xac00 && cp <= 0xd7a3) || (cp >= 0x1100 && cp <= 0x11ff) || (cp >= 0x3130 && cp <= 0x318f);
	const speakMs = (line) => {
		let n = 0;
		for (const ch of String(line ?? '').trim()) n += isHangul(ch.codePointAt(0)) ? speakHangulX : 1;
		return Math.round((Math.max(speakMin, n * speakPace) + speakOffset) * 1000);
	};

	const lingerArm = (chatId, count) => {
		quietDrop('linger');
		if (lw) {
			clearTimeout(lw.timer);
			lw.ctrl?.abort();
			lw = null;
		}
		if (!lingerOn || !replyLive || count >= lingerMax) return;
		// v0.28 · the line she's reading now: still typing in (its whole words already here) or held by the dial
		const said = flowing?.ending ? flowing.ending.line : shown.line;
		const waitMs = lingerAfter * 1000 * Math.pow(lingerGrowth, count);
		const sayMs = said ? speakMs(said) : 0;
		const floorMs = lingerFloor * 1000; // v0.31 · a small line stays at least her floor before a linger replaces it
		lw = {
			chatId,
			count,
			shownAt: Date.now(),
			focusedMs: 0,
			needMs: Math.max(waitMs, sayMs, floorMs),
			speakMs: sayMs,
			floorMs,
			resumedAt: null,
			timer: null,
			ctrl: null,
			voice: false // v0.31 · waiting for her voice to finish
		};
		note('linger waits', {
			page: chatId ? 'chat ' + short(chatId) : 'new chat',
			focused_seconds_needed: Math.round(lw.needMs / 1000),
			speak_seconds: Math.round(sayMs / 100) / 10,
			floor_seconds: lingerFloor,
			by: floorMs > Math.max(waitMs, sayMs) ? 'her floor' : sayMs > waitMs ? 'her speaking time' : 'the quiet',
			written: count
		});
		lingerClock();
	};

	const lingerFire = async () => {
		if (!lw || lw.ctrl) return;
		const { chatId } = lw;
		if (chatIdOf() !== chatId) return lingerStop('left the chat');
		if (replyFor) return lingerStop('a reply is already on its way');
		// v0.25 · her reply's whisper comes first (her thumb's linger can meet the reading wait of a reply finished meanwhile)
		if (rd && rd.chatId === chatId) return lingerStop('her reply is being read: its whisper comes first');
		if (rw && rw.chatId === chatId) return lingerStop('her reply whisper waits for the field: it comes first'); // v0.34
		if (!present()) return lingerClock();
		// v0.31 · its clock looks again (a wait longer than a timer holds, a clock moved): early, it waits on
		if (lw.resumedAt != null && lw.needMs - lw.focusedMs - (Date.now() - lw.resumedAt) > 50) return lingerClock();
		if (!quietNow()) {
			// v0.31 · her voice is reading to her: the linger waits, its clock banked, until her voice has finished plus
			// her offset, then looks again (her presence, her field)
			if (lw.resumedAt) {
				lw.focusedMs += Date.now() - lw.resumedAt;
				lw.resumedAt = null;
			}
			clearTimeout(lw.timer);
			lw.voice = true;
			const mine = lw;
			return void afterQuiet('linger', () => {
				if (lw !== mine || mine.ctrl) return;
				mine.voice = false;
				lingerClock();
			});
		}
		const conf = confidence();
		if (conf < presenceNeed()) {
			// probably away — don't whisper into an empty room. bank the clock and
			// wait: the next stir (mouse, key, touch) brings her back at once.
			if (lw.resumedAt) {
				lw.focusedMs += Date.now() - lw.resumedAt;
				lw.resumedAt = null;
			}
			clearTimeout(lw.timer);
			lw.waiting = true;
			note('linger waits for you', { presence: Math.round(conf * 100) });
			return;
		}
		lw.waiting = false;
		if (!fieldIsEmpty()) {
			// you're composing — start the quiet over once the field is empty again
			lw.focusedMs = 0;
			lw.resumedAt = null;
			return lingerClock();
		}
		const quiet = Math.round((Date.now() - lw.shownAt) / 1000);
		const count = lw.count + 1;
		const ctrl = new AbortController();
		lw.ctrl = ctrl;
		const before = { ...shown };
		const lastWhisper = shown.line ?? '';
		// v0.16 · her new line streams in as she writes it, over the one that glowed
		const f = flowStart(`linger ${count} (petal, as she writes it)`, chatId ? 'reply' : 'open', count, ctrl);
		f.onYield = () => {
			restoreBefore(before, 'her voice began: the field went back to what it said');
			lingerStop('her voice began'); // this ask (or the quiet its whole line had armed) lets go
			lingerArm(chatId, count - 1); // the same linger again, already due…
			if (!lw) return;
			clearTimeout(lw.timer);
			lw.resumedAt = null;
			lw.focusedMs = lw.needMs;
			lw.voice = true; // …once her voice has finished plus her offset
			const mine = lw;
			afterQuiet('linger', () => {
				if (lw !== mine || mine.ctrl) return;
				mine.voice = false;
				lingerClock();
			});
		};
		const res = await askLive(
			chatId ? 'you have been quiet' : 'you have not begun yet',
			{
				mode: 'linger',
				...(chatId ? { chat_id: chatId, avoid: replyRecent.get(chatId) ?? [] } : {}),
				quiet_seconds: quiet,
				linger_count: count,
				last_whisper: lastWhisper,
				presence: Math.round(confidence() * 100),
				last_active_seconds: Math.round((Date.now() - lastStir) / 1000),
				device: phone ? 'phone' : 'computer'
			},
			ctrl.signal,
			(text, quote, marks) => flowLine(f, text, quote, marks)
		);
		if (f.yielded || res.aborted || !lw || lw.ctrl !== ctrl) return;
		lw.ctrl = null;
		const line = res.data?.whisper;
		if (!line && res.data?.listening) {
			// v0.31 · her voice reads to her where this page can't hear it (the server knows): nothing was asked, the line
			// before stays, and the linger waits to ask again
			if (flowing === f) restoreBefore(before, 'her voice is reading to her: the line before stays');
			lw.voice = true;
			const mine = lw;
			return void afterQuiet('linger', () => {
				if (lw !== mine || mine.ctrl) return;
				mine.voice = false;
				lingerClock();
			}, retryOf(res.data));
		}
		if (line) {
			misses = 0;
			if (chatId) {
				replyCache.set(chatId, line);
				replyRecent.set(chatId, [line, ...(replyRecent.get(chatId) ?? []).filter((l) => l !== line)].slice(0, 6));
			}
			if (chatIdOf() === chatId && flowEnd(f, line, `linger ${count} (petal, after ${quiet}s of quiet)`, res.data?.how, res.data?.quote === true, res.data?.marks))
				lingerArm(chatId, count);
			else lingerStop('you came back first');
		} else {
			if (res.status > 0 && !res.ok) miss(`${res.status} ${res.data?.detail ?? ''}`.trim(), res.data?.tried);
			if (flowing === f) {
				stopFlow(false);
				if (before.line != null) paint(before.line, before.from, before.mode, before.lingered, before.at, { why: 'her linger missed: the line before stays', quote: before.quote === true, marks: before.marks ?? [] }); // the line before stays
			}
			lingerStop(res.data?.reason ?? 'no line this time');
		}
	};

	const clocks = () => {
		lingerClock();
		readClock();
		pulseAway();
	};
	addEventListener('focus', clocks);
	addEventListener('blur', clocks);
	document.addEventListener('visibilitychange', clocks);
	/* some window managers swallow the window 'focus' when you come back from
	   another app — so any sign of you in the page also re-checks presence:
	   element focus, a click, a key, the wheel, or the mouse (at most every 2s). */
	addEventListener('focusin', clocks, true);
	addEventListener('focus', () => (lastStir = Date.now()));
	addEventListener('pageshow', clocks);
	let lastNudge = 0;
	const youreHere = () => {
		const now0 = Date.now();
		const gap = now0 - lastStir;
		if (gap > 1500) {
			lastStill = { ms: gap, at: now0 };
			if (shown.line) stillest = Math.max(stillest, now0 - Math.max(lastStir, shown.at));
		}
		lastStir = now0; // the presence signal
		const lingerIdle = lw && !lw.resumedAt && !lw.ctrl;
		const readIdle = rd && !rd.resumedAt;
		const awayOpen = pulse && pulse.awayAt;
		if (!lingerIdle && !readIdle && !awayOpen) return; // every clock already counting — nothing to do
		const now = Date.now();
		if (now - lastNudge < 2000) return;
		lastNudge = now;
		clocks();
	};
	for (const ev of ['pointerdown', 'keydown', 'wheel', 'pointermove', 'touchstart'])
		addEventListener(ev, youreHere, { capture: true, passive: true });
	document.addEventListener(
		'input',
		(e) => {
			if (!lw || !fieldOf(e.target)) return;
			lw.focusedMs = 0; // you're typing — the quiet starts over
			lw.resumedAt = null;
			lingerClock();
		},
		true
	);
	addEventListener('pagehide', () => lingerStop('page closing'));

	/* ── the pin: hold the whisper the moment you begin answering it ──
	   beforeinput fires before the first letter lands, so the field is still
	   empty and her line is still the one glowing. typing into silence holds
	   nothing; clearing the field and beginning again re-holds. */
	const kindOf = (s) =>
		s.mode === 'thumb' ? 'thumb' : s.mode === 'thanks' ? 'thanks' : s.lingered ? 'linger' : s.mode === 'reply' ? 'reply' : 'open';
	const originOf = (from) => (/pool/.test(from ?? '') ? 'pool' : /queue/.test(from ?? '') ? 'queue' : 'petal');
	document.addEventListener(
		'beforeinput',
		(e) => {
			if (!fieldOf(e.target) || !fieldIsEmpty()) return;
			if (flowing) {
				// v0.16 · you began over a line she was still writing: it stops where it was (her ask is let go),
				// and the words you saw are the ones you answer
				const f = flowing;
				stopFlow(true);
				if (f.text) {
					whole(f.text);
					glassDraw({ text: f.text, marks: f.marks, quote: f.quote, done: true }); // v0.20 · her look kept (it rests unseen while you write)
				} else if (f.hers || f.again) {
					held = null; // nothing glowed: nothing is answered
					return void (f.hers ?? f.again)(); // not a letter of it had shown: it's kept (v0.33 her thumb's, v0.34 a reply's)
				}
				note('you began over her live line', { chars: f.text.length });
			}
			if (!shown.line || shown.mode === 'rest') return void (held = null); // the rest line isn't her whisper
			const now = Date.now();
			// she came back to answer: the stillness that just ended, if it ended while her line glowed
			const back = lastStill && lastStill.at >= shown.at ? lastStill.ms : 0;
			held = {
				chatId: chatIdOf(),
				whisper: shown.line,
				kind: kindOf(shown),
				origin: originOf(shown.from),
				began: now,
				waited_seconds: Math.round((now - shown.at) / 1000),
				linger_count: shown.lingered,
				stillest_seconds: Math.round(Math.max(stillest, back ? Math.min(back, lastStill.at - shown.at) : 0) / 1000),
				presence: Math.round(confidenceAt(back / 1000) * 100),
				device: phone ? 'phone' : 'computer'
			};
			note('holding the whisper you answer', { kind: held.kind, waited: held.waited_seconds, lingered: held.linger_count });
		},
		true
	);

	/* ── the pulse: how you wrote this message ───────────────
	   numbers only, never your words. a session begins with the first
	   letter in the field and ends when the message leaves. ProseMirror
	   swallows some edits (paste, selection deletes, Enter) before the
	   browser's input event, so every change is read as a length change,
	   settled on input, keyup, paste and cut — the hint says what kind. */
	let pulse = null;
	const cpLen = (s) => {
		let n = 0;
		for (const _ of s) n++;
		return n;
	};
	const fieldLen = () => {
		const el = field();
		if (!el || fieldIsEmpty()) return 0;
		return cpLen((el.innerText ?? '').replace(/\n+$/, ''));
	};
	const pulseSettle = (hint = '') => {
		if (!pulseOn) return;
		const now = Date.now();
		const len = fieldLen();
		if (!pulse) {
			if (len === 0) return;
			pulse = {
				began: now, typed: 0, pasted: 0, deleted: 0, emptied: 0,
				pauses: 0, longestMs: 0, lastLen: 0, lastAt: now,
				awayMs: 0, awayAt: present() ? null : now, sendKeyAt: 0
			};
			note('pulse begins', { device: phone ? 'phone' : 'computer' });
		}
		const d = len - pulse.lastLen;
		if (d === 0) return;
		// Enter sends and the field is cleared for you — that's not erasing
		if (len === 0 && now - pulse.sendKeyAt < 2000) return;
		const gap = now - pulse.lastAt;
		if (pulse.lastLen > 0 || pulse.typed + pulse.pasted > 0) {
			if (gap >= pulsePause * 1000) pulse.pauses++;
			pulse.longestMs = Math.max(pulse.longestMs, gap);
		}
		if (d > 0) {
			if (hint === 'paste') pulse.pasted += d;
			else pulse.typed += d;
		} else pulse.deleted += -d;
		if (len === 0 && pulse.lastLen > 0) pulse.emptied++;
		pulse.lastLen = len;
		pulse.lastAt = now;
	};
	/* time looked away while writing: the page hidden or another window in front */
	const pulseAway = () => {
		if (!pulse) return;
		if (!present()) pulse.awayAt = pulse.awayAt ?? Date.now();
		else if (pulse.awayAt) {
			pulse.awayMs += Date.now() - pulse.awayAt;
			pulse.awayAt = null;
		}
	};
	const inField = (e) => !!fieldOf(e.target);
	document.addEventListener('input', (e) => inField(e) && pulseSettle(/FromPaste|FromDrop/.test(e.inputType ?? '') ? 'paste' : ''), true);
	document.addEventListener('keyup', (e) => inField(e) && pulseSettle(), true);
	document.addEventListener('cut', (e) => inField(e) && setTimeout(() => pulseSettle(), 0), true);
	document.addEventListener('paste', (e) => inField(e) && setTimeout(() => pulseSettle('paste'), 0), true);
	document.addEventListener('drop', (e) => inField(e) && setTimeout(() => pulseSettle('paste'), 0), true);
	document.addEventListener(
		'keydown',
		(e) => {
			if (!pulse || !inField(e) || e.key !== 'Enter' || e.shiftKey || e.isComposing) return;
			pulseSettle(); // the last letters, before the field is cleared
			pulse.sendKeyAt = Date.now();
		},
		true
	);

	/* the message is leaving — fold the session into numbers */
	const pulseTake = (b) => {
		const p = pulse;
		if (!p || !pulseOn) return null;
		// (no settle here: by now the field may already be cleared for you, and that isn't erasing)
		const now = Date.now();
		// what actually went out: your last message in the request, else the field's last length
		let sent = p.lastLen;
		const last = Array.isArray(b?.messages) ? [...b.messages].reverse().find((m) => m?.role === 'user') : null;
		const c = last?.content;
		const text = typeof c === 'string' ? c : Array.isArray(c) ? c.filter((i) => i?.type === 'text').map((i) => i.text ?? '').join(' ') : null;
		if (typeof text === 'string') sent = cpLen(text.trim());
		// a regenerate or an edit sends while your draft still sits in the field — that send
		// isn't this session's. ours is the one that just pressed Enter, or carries the field's words.
		const ours = now - p.sendKeyAt < 3000 || Math.abs(sent - p.lastLen) <= Math.max(2, p.lastLen * 0.05);
		if (!ours) return null;
		pulse = null;
		if (p.awayAt) p.awayMs += now - p.awayAt;
		// her reply may have finished after you began (you read while it streamed) — the anchor
		// is whichever moment came last before your first letter
		const a = anchor.at <= p.began ? anchor : { at: p.began, kind: anchor.kind };
		return {
			anchor: a.kind,
			began_seconds: Math.round((p.began - a.at) / 1000),
			wrote_seconds: Math.round((now - p.began) / 1000),
			typed_chars: p.typed,
			pasted_chars: p.pasted,
			deleted_chars: p.deleted,
			sent_chars: sent,
			pauses: p.pauses,
			pause_min_seconds: pulsePause,
			longest_pause_seconds: Math.round(p.longestMs / 1000),
			emptied: p.emptied,
			away_seconds: Math.round(p.awayMs / 1000),
			device: phone ? 'phone' : 'computer'
		};
	};

	// temp-chat silence (sprint contract 0): mirrors isSavedChatId in $lib/utils/chatId —
	// 'temporary:' (now), 'local:' (legacy) and 'channel:' chats have nothing saved to follow
	const savedChat = (id) => !!id && !/^(temporary|local|channel):/.test(String(id));

	const pulseRecord = async (stats, chatId, messageIds, model) => {
		const t = token();
		if (!t) return;
		const ctrl = new AbortController();
		const cut = setTimeout(() => ctrl.abort(), 1500); // never hold your message hostage
		const t0 = performance.now();
		try {
			const r = await rawFetch(PULSE_URL, {
				method: 'POST',
				signal: ctrl.signal,
				headers: { 'Content-Type': 'application/json', ...authHeaders() },
				body: JSON.stringify({ chat_id: chatId, message_ids: messageIds, model, ...stats })
			});
			const data = await r.json().catch(() => null);
			lastPulse = {
				at: new Date().toLocaleTimeString(),
				status: r.status,
				recorded: !!data?.recorded,
				chars: data?.chars ?? 0,
				ms: Math.round(performance.now() - t0),
				reason: data?.reason ?? data?.detail ?? null
			};
		} catch (e) {
			lastPulse = {
				at: new Date().toLocaleTimeString(),
				status: 0,
				recorded: false,
				chars: 0,
				ms: Math.round(performance.now() - t0),
				reason: e?.name === 'AbortError' ? 'took too long — sent without it' : e?.message ?? 'offline'
			};
		} finally {
			clearTimeout(cut);
		}
		note(lastPulse.recorded ? 'pulse recorded' : 'no pulse', { ...stats, ms: lastPulse.ms, reason: lastPulse.reason });
	};

	/* the held whisper, rendered by the server through your pin lens and recorded
	   privately against her reply — so what she saw is what the ledger trains on */
	const pinNote = async (h, chatId, messageIds, model) => {
		const t = token();
		if (!t) return null;
		const ctrl = new AbortController();
		const cut = setTimeout(() => ctrl.abort(), 1500); // never hold your message hostage
		const t0 = performance.now();
		try {
			const r = await rawFetch(PIN_URL, {
				method: 'POST',
				signal: ctrl.signal,
				headers: { 'Content-Type': 'application/json', ...authHeaders() },
				body: JSON.stringify({
					chat_id: chatId,
					message_ids: messageIds,
					model,
					whisper: h.whisper,
					kind: h.kind,
					origin: h.origin,
					waited_seconds: h.waited_seconds,
					wrote_seconds: Math.round((Date.now() - h.began) / 1000),
					linger_count: h.linger_count,
					stillest_seconds: h.stillest_seconds,
					presence: h.presence,
					device: h.device
				})
			});
			const data = await r.json().catch(() => null);
			const ms = Math.round(performance.now() - t0);
			lastPin = {
				at: new Date().toLocaleTimeString(),
				kind: h.kind,
				chars: data?.note?.length ?? 0,
				ms,
				status: r.status,
				recorded: !!data?.recorded,
				reason: data?.reason ?? data?.detail ?? null
			};
			note(data?.note ? 'pinned' : 'no pin', { kind: h.kind, chars: lastPin.chars, recorded: lastPin.recorded, ms, reason: lastPin.reason });
			return r.ok ? data?.note || null : null;
		} catch (e) {
			lastPin = {
				at: new Date().toLocaleTimeString(),
				kind: h.kind,
				chars: 0,
				ms: Math.round(performance.now() - t0),
				status: 0,
				recorded: false,
				reason: e?.name === 'AbortError' ? 'took too long — sent without it' : e?.message ?? 'offline'
			};
			note('no pin', { reason: lastPin.reason });
			return null;
		} finally {
			clearTimeout(cut);
		}
	};

	/* at the bottom of your system message: the server puts her persona above it
	   and your memories below it. a chat with no system prompt gets one, just this. */
	const withPin = (b, noteText) => {
		const msgs = Array.isArray(b.messages) ? b.messages : (b.messages = []);
		const sys = msgs[0]?.role === 'system' && typeof msgs[0].content === 'string' ? msgs[0] : null;
		if (sys) sys.content = sys.content.trim() ? sys.content + '\n\n' + noteText : noteText;
		else msgs.unshift({ role: 'system', content: noteText });
		return b;
	};

	/* the send-watcher — sees your message leave. it only ever ADDS the pin
	   (the whisper you answered) to the system message; your words are untouched,
	   and anything unexpected sends your message exactly as it was. */
	window.fetch = function (input, init) {
		let b = null;
		try {
			const url = typeof input === 'string' ? input : input?.url ?? input?.href ?? '';
			const method = String(init?.method ?? input?.method ?? 'GET').toUpperCase();
			if (method === 'POST' && /\/api\/(v1\/)?chat\/completions(\?|$)/.test(url) && typeof init?.body === 'string')
				b = JSON.parse(init.body);
		} catch (_) {
			b = null;
		}
		if (!b || typeof b !== 'object') return rawFetch(input, init);

		const chatId = b.chat_id ?? null;
		const ids = Array.isArray(b.message_ids)
			? b.message_ids.map((m) => m?.message_id).filter(Boolean)
			: b.message_ids && typeof b.message_ids === 'object'
				? Object.values(b.message_ids).filter(Boolean)
				: b.id
					? [b.id]
					: [];
		// a held whisper belongs to this send only if you began it in this chat (or on the new-chat page that became it)
		const h = held && (held.chatId === chatId || held.chatId === null) ? held : null;
		held = null;
		let ps = null;
		try {
			ps = pulseTake(b);
		} catch (_) {}
		// ☁️ A-CLOUD · a cloud room's chat (or one that ever held a cloud turn): no pin rides along, no pulse is kept ·
		// the whispers themselves stay hers, written by local Petal as everywhere
		if (window.__petalCloudRoom === true) return rawFetch(input, init);
		try {
			if (ids[0] && savedChat(chatId)) onSend(chatId, ids[0]);
		} catch (_) {}
		const pinning = !!(h && pinOn);
		if (!pinning && !ps) return rawFetch(input, init);

		/* both land before your message does (each capped at 1.5s): the pin rides in
		   the request, the pulse waits in its record for the 🌸 petal · pulse filter */
		return Promise.all([
			pinning ? pinNote(h, chatId, ids, b.model ?? null) : Promise.resolve(null),
			ps ? pulseRecord(ps, chatId, ids, b.model ?? null).catch(() => null) : Promise.resolve(null)
		]).then(
			([noteText]) => {
				if (!noteText) return rawFetch(input, init);
				let pinned = null;
				try {
					pinned = JSON.stringify(withPin(b, noteText));
				} catch (_) {}
				return pinned ? rawFetch(input, { ...init, body: pinned }) : rawFetch(input, init);
			},
			() => rawFetch(input, init)
		);
	};

	/* ── where are we? ────────────────────────────────────── */
	const enter = () => {
		const chatId = chatIdOf();
		if (chatId) enterChat(chatId);
		else {
			clearTimeout(openTimer);
			thumbStop('left the chat');
			lingerStop('left the chat');
			readStop('left the chat');
			replyDrop('left the chat');
			anchor = { at: Date.now(), kind: 'new' };
			show();
		}
	};

	let lastPath = location.pathname;
	const onNav = () => {
		if (location.pathname === lastPath) return;
		lastPath = location.pathname;
		navs++;
		note('navigation', { to: chatIdOf() ? 'a chat ' + short(chatIdOf()) : lastPath });
		enter();
	};
	for (const fn of ['pushState', 'replaceState']) {
		const orig = history[fn];
		history[fn] = function (...args) {
			const r = orig.apply(this, args);
			onNav();
			return r;
		};
	}
	window.addEventListener('popstate', onNav);

	/* ── the console window — numbers only, safe to paste ─── */
	const facts = () => {
		const root = document.documentElement;
		const el = field();
		const empty = emptyP();
		const drawn = empty ? getComputedStyle(empty, '::before').content : null;
		const dial = dialNow(); // v0.18 · where the dial lives now (never <html>)
		const skinLoaded = getComputedStyle(root).getPropertyValue('--abyss').trim() !== '';
		let theme = null;
		try {
			theme = localStorage.getItem('theme');
		} catch (_) {}
		const chatId = chatIdOf();
		return {
			theme,
			'html.petal': root.classList.contains('petal'),
			'skin css loaded': skinLoaded,
			'chat field': el ? (el.id === 'chat-input' ? 'the main chat' : 'a chat tab') : false,
			'field empty': !!empty,
			'field draws the dial': !!dial && unquote(drawn) === unquote(dial),
			page: chatId ? `chat ${short(chatId)} (reply mode)` : 'new chat (open mode)',
			shown: shown.line ? `${shown.line.length} chars · ${shown.from}` : shown.from ?? '(nothing yet)',
			'pool from': poolInfo.from,
			'lines mine/petal/reply': `${mine.length}/${petal.length}/${replyAll.length}`,
			'fits the field': `${phone ? 'phone' : 'computer'} · her field ${Math.round(fieldPx() * 100) / 100}px · ≤${rowChars()} chars a row (her dials: ${maxChars} at ${fitPx}px) · grows to ${growRows} rows, then scrolls · keeps ${keepRows} rows · pool lines that fit: ${poolNow().length}`,
			glass: glassUp() // v0.20 · numbers only
				? `${root.dataset.pHushGlass} · ${glassLine?.text.length ?? 0} chars · ${glassLine?.marks.length ?? 0} marks · ${dialRule()?.style.getPropertyValue('--p-hush-h') || 'auto'}`
				: 'resting (the placeholder holds the line)',
			'open lens': sources?.open_lens ?? null,
			'reply lens': sources?.reply_lens ?? null,
			'still exposed': sources?.exposed?.length ? sources.exposed.join(', ') : 'none',
			'live open/reply': `${live}/${replyLive}`,
			'live line': flowing ? `${flowing.text.length} chars so far` : 'none', // v0.16 · numbers only
			'live steps drawn': flowSteps,
			'last line': story // v0.17 · how the field's line got there (petalHush.why() says it in words)
				? story.live
					? `live · ${story.frames} steps · first letters ${story.first_ms} ms · whole ${story.span_ms} ms later${story.how?.whole ? ' · ' + story.how.whole : ''}`
					: `whole · ${story.from}${story.why ? ' · ' + story.why : ''}`
				: '(none yet)',
			'reply on open': replyOnOpen,
			'your dials': dialsReport // v0.31 · as she set them, or what the server refused or adjusted (petalHush.dials())
				? (() => {
						const changed = Object.keys(dialsReport).filter((k) => dialsReport[k]?.refused || dialsReport[k]?.adjusted);
						return changed.length ? `${changed.length} refused or adjusted: ${changed.join(', ')} · petalHush.dials() says why` : 'all honoured as you set them';
					})()
				: 'an older server: no word on them',
			'her voice': (() => {
				const left = quietLeftMs(); // v0.31 · never mid listening
				return `${voiceHoldMs() > 0 ? 'reading to you' : 'quiet'}${left === Infinity ? '' : left > 0 ? ` · a line may come in ${Math.round(left / 1000)}s` : ''}${voiceWaits.size ? ' · waiting: ' + [...voiceWaits.keys()].join(', ') : ''}`;
			})(),
			'her thumb': !tw // v0.33 · its whisper, on its way or kept
				? 'nothing on its way'
				: tw.ctrl
					? 'Petal is writing her whisper'
					: `kept ${Math.round((Date.now() - tw.at) / 1000)}s${waitsNow().length ? ' · ' + waitsNow().join(' · ') : ''}${tw.kept ? ` · lets go past ${Math.round((freshMs / 60000) * 10) / 10} min (the time her voice reads never counts)` : ''}`,
			'open queue': `${freshQueue().length}/${cap}`,
			'reply waiting': rw ? 'kept until the field is empty' : replyFor ? `for chat ${short(replyFor.chatId)}` : 'no', // v0.34
			presence: `${Math.round(confidence() * 100)}% · ${presenceWord(confidence())} · stirred ${Math.round((Date.now() - lastStir) / 1000)}s ago · ${phone ? 'phone' : 'computer'} · waits below ${Math.round(presenceNeed() * 100)}%`,
			linger: !lingerOn
				? 'off'
				: lw
					? `${Math.round((lw.focusedMs + (lw.resumedAt ? Date.now() - lw.resumedAt : 0)) / 1000)}s / ${Math.round(lw.needMs / 1000)}s focused (floor ${lingerFloor}s) · ${lw.count}/${lingerMax} written · ${present() ? 'you are here' : 'away (clock paused)'}${lw.ctrl ? ' · asking her now' : ''}${lw.waiting ? ' · waiting for you to stir' : ''}${lw.voice ? ' · waiting for her voice to finish' : ''}`
					: 'resting',
			'linger lens': sources?.linger_lens ?? null,
			'open-linger lens': sources?.open_linger_lens ?? null,
			pin: !pinOn ? 'off' : held ? `holding a ${held.kind} whisper (${held.whisper.length} chars, glowed ${held.waited_seconds}s)` : 'ready — begin writing over her line',
			'pin lens': sources?.pin_lens ?? null,
			reading: rd
				? `${Math.round((rd.bankedMs + (rd.resumedAt ? Date.now() - rd.resumedAt : 0)) / 1000)}s / ${Math.round(rd.needMs / 1000)}s · ${present() ? 'you are here' : 'away (clock paused)'}`
				: `resting · ${readBase}s + reply ÷ ${readCps} chars/s, ≤${readMax}s`,
			pulse: !pulseOn
				? 'off'
				: pulse
					? `writing · ${Math.round((Date.now() - pulse.began) / 1000)}s · typed ${pulse.typed} · pasted ${pulse.pasted} · erased ${pulse.deleted} · ${pulse.pauses} pauses`
					: 'ready — begins with your first letter',
			'pulse lens': sources?.pulse_lens ?? null,
			'last pulse': lastPulse ? `${lastPulse.at} · ${lastPulse.status} · ${lastPulse.recorded ? 'recorded' : 'not recorded'} · ${lastPulse.chars} chars · ${lastPulse.ms}ms${lastPulse.reason ? ' · ' + lastPulse.reason : ''}` : '(none yet)',
			anchor: `${anchor.kind} · ${Math.round((Date.now() - anchor.at) / 1000)}s ago`,
			'last pin': lastPin ? `${lastPin.at} · ${lastPin.kind} · ${lastPin.status} · ${lastPin.chars} chars · ${lastPin.recorded ? 'recorded' : 'not recorded'} · ${lastPin.ms}ms${lastPin.reason ? ' · ' + lastPin.reason : ''}` : '(none yet)',
			'queue fresh for': `${Math.round(freshMs / 60000)} min`,
			misses,
			'signed in': !!token(),
			'last ask': lastAsk ? `${lastAsk.at} · ${lastAsk.mode} · ${lastAsk.status} · ${lastAsk.ms}ms` : '(none yet)',
			'last model': lastAsk?.body?.model ?? null,
			'picked by': lastAsk?.body?.picked_by ?? null,
			'last whisper': lastAsk?.body?.whisper ? `${lastAsk.body.whisper.length} chars` : null,
			'last reason':
				lastAsk?.body?.reason ??
				(lastAsk?.body?.tried?.[0] ? `${lastAsk.body.tried[0].model} → ${lastAsk.body.tried[0].error}` : null) ??
				lastAsk?.body?.detail ??
				null
		};
	};

	/* "a", 'a' and a are the same words — compare what's inside the quotes */
	function unquote(s) {
		return String(s ?? '')
			.trim()
			.replace(/^(['"])([\s\S]*)\1$/, '$2')
			.replace(/\\(.)/g, '$1');
	}

	const verdict = (f) => {
		if (!f['html.petal'])
			return `skin off — <html> has no "petal" class (theme is "${f.theme}"). pick Petal in Settings → General → Theme`;
		if (!f['chat field']) return 'no chat field on this page — open a chat';
		const waits = waitsNow(); // v0.33 · a whisper is kept, and why
		if (waits.length) return `waiting: ${waits.join(' · ')}`;
		if (!f['field empty']) return 'the field has text in it — the whisper only shows when it is empty';
		if (!f['skin css loaded'])
			return 'skin stylesheets not loaded — custom.css → petal/theme.css did not arrive (hard-refresh, or check /static/custom.css)';
		if (!f['field draws the dial'])
			return 'css not winning — the field draws something other than the dial (whisper rule in chat.css, or --p-hush in tokens.css)';
		if (!f['signed in']) return 'not signed in on this page — live cannot ask (the pool still whispers)';
		if (!poolInfo.loaded) return 'no pool — the server has no /petal_hush/pool yet (re-run petal-hush-apply.sh + restart)';
		const inChat = !!chatIdOf();
		if (inChat ? !replyLive : !live) return `live is off for ${inChat ? 'reply' : 'open'} mode (a dial in your hush.json, or 3 misses) — pool only`;
		if (lastAsk && lastAsk.status > 0 && lastAsk.status !== 200) return `live failing — ${f['last reason']}`;
		if (lastAsk && lastAsk.status === 200 && !lastAsk.body?.whisper)
			return `Petal answered but no line survived — ${f['last reason'] ?? 'see petalHush.peek()'}`;
		if (replyFor) return `waiting for Petal's reply in chat ${short(replyFor.chatId)} — her whisper follows it`;
		if (!lastAsk) return 'live has not asked yet — petalHush.ask() asks now';
		return `all well — the field shows a line from ${shown.from}`;
	};

	/* ── the reflex: a line that takes the field at once, whole (v0.13 · v0.16) ──── */
	let measure = null;
	const fitsOneRow = (line) => {
		const p = emptyP();
		if (!p) return true;
		try {
			const cs = getComputedStyle(p, '::before');
			measure = measure ?? document.createElement('canvas').getContext('2d');
			measure.font = cs.font || `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
			return measure.measureText(line).width <= p.clientWidth - 4;
		} catch (_) {
			return true;
		}
	};
	const reflex = (text, { kind = 'thanks', from = 'thanks (petal, written ahead of time)' } = {}) => {
		const line = typeof text === 'string' ? text.replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim() : '';
		const root = document.documentElement;
		if (!line) return false;
		if (!root.classList.contains('petal') || getComputedStyle(root).getPropertyValue('--abyss').trim() === '')
			return note('reflex not seen', { why: 'no Petal skin' }), false;
		const el = field();
		if (!el) return note('reflex not seen', { why: 'no chat field' }), false;
		if (!fieldIsEmpty()) return note('reflex not seen', { why: 'words already in the field' }), false;
		// can the field draw her line? (another stylesheet may not draw the dial) · asked and undone in this
		// same instant, so nothing of it is ever seen
		const empty = emptyP();
		const was = el.style.getPropertyValue('--p-hush');
		el.style.setProperty('--p-hush', toCss(line));
		const drawn = empty ? getComputedStyle(empty, '::before').content : null;
		if (was) el.style.setProperty('--p-hush', was);
		else el.style.removeProperty('--p-hush');
		if (!empty || unquote(drawn) !== unquote(toCss(line)))
			return note('reflex not seen', { why: 'the field does not draw the dial' }), false;
		// whatever hush had on its way lets go: this line wins, whole at once (v0.16 · a live line's ask let go)
		replyCtrl?.abort();
		replyCtrl = null;
		replyFor = null;
		clearTimeout(openTimer);
		readStop('a reflex line');
		replyDrop('a reflex line');
		lingerStop('a reflex line');
		if (tw?.ctrl) thumbStop('a reflex line'); // v0.33 · said here: a whisper let go before its first letter waits, else
		const interrupted = !!flowing; // a live line she was still writing gives way (v0.16)
		paint(line, from, kind === 'thanks' ? 'thanks' : 'reflex', 0, Date.now(), { why: 'her thank-you, written ahead of time' });
		if (!fitsOneRow(line)) root.dataset.pHushTall = '2';
		note('reflex', { chars: line.length, kind, rows: root.dataset.pHushTall ? 2 : 1, interrupted });
		return true; // no linger is armed: it stays until you type
	};

	/* ── her thumb, answered live (v0.23 · HUSH-THUMB) ───────────────
	   her thumb wakes a whisper Petal writes right then, through the ask door, streamed into the field like every live
	   line. whatever hush was showing or writing gives way. nothing is written ahead of time: while her model is away
	   the field keeps what it showed and hush asks again when the server says, never a canned line. a new thumb (or her
	   note's save) lets the one in flight go. v0.25 · it holds like any whisper (the linger's quiet), then the loop
	   goes on; a thumb that brings no line gives the loop back where it was. v0.33 · her words in the field, or her voice
	   reading to her: it's kept, and asked live once both let it (thumbKeep) */
	let tw = null; // { chatId, messageId, model, note, at, ctrl, timer, tries, due, paused, field, voice, kept, settle }
	const thumbStop = (why) => {
		quietDrop('thumb');
		if (!tw) return;
		clearTimeout(tw.timer);
		clearTimeout(tw.settle);
		const ctrl = tw.ctrl;
		tw = null;
		fieldRest();
		ctrl?.abort();
		note('thumb whisper let go', { why });
	};
	const shownAgain = () =>
		document.visibilityState === 'visible'
			? Promise.resolve()
			: new Promise((ok) => {
					const back = () => {
						if (document.visibilityState !== 'visible') return;
						document.removeEventListener('visibilitychange', back);
						ok();
					};
					document.addEventListener('visibilitychange', back);
				});
	/* can this page show her line at all? (her 🌸 skin draws the dial, a chat field) · words in the field only make it
	   wait (v0.33) */
	const canWhisper = () => {
		const root = document.documentElement;
		if (!root.classList.contains('petal') || getComputedStyle(root).getPropertyValue('--abyss').trim() === '')
			return 'no Petal skin';
		if (!field()) return 'no chat field';
		return null;
	};
	/* ── v0.33 · her whisper kept until she can see it (A-DIARY) ─────
	   while it waits for her field, the field itself says when it empties: her last letter erased, or her message leaving
	   (the app clears the field then, and no input event says so) · watched only while it waits, nothing polls · v0.34 ·
	   her thumb's and a reply's both, each in its turn */
	const SETTLE_MS = 600; // the field stays empty this long before her whisper is asked (erased to begin again)
	/* v0.34 · her message on its way out: she pressed Enter, or touched something outside the field (her send button), with
	   her words in it. the app empties the field a moment before the message leaves, and the send itself lets a reply's
	   whisper go: until then none is asked, for as long as the app may take · a touch of the field says she stayed */
	const LEAVES_MS = 5000;
	let goesAt = 0;
	const goesMs = () => Math.max(0, goesAt + LEAVES_MS - Date.now());
	/* v0.35 · A-FLUID · leaving is her send, nothing else: the send arrow (its pointer, or its click), or her Enter where
	   Enter sends (a touch field's Enter writes a new line, the app never sends on it) · her next key says she stayed
	   (never a clock: the app may take a while to empty her field, and a whisper asked meanwhile would land as her
	   message leaves) */
	const SEND = '#send-message-button, [id^="send-message-button"]';
	const touchField = () => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
	const goes = () => {
		if (field() && !fieldIsEmpty()) goesAt = Date.now();
	};
	const hand = (e) => {
		const mine = !!fieldOf(e.target);
		if (!mine) {
			if ((e.type === 'pointerdown' || e.type === 'click') && e.target?.closest?.(SEND)) goes();
			return;
		}
		if (e.type === 'keydown') {
			const enter = (e.key === 'Enter' || e.keyCode === 13) && !e.shiftKey && !e.isComposing;
			if (enter && !touchField()) return void goes();
			if (e.key !== 'Enter') goesAt = 0;
			return;
		}
		if (e.type === 'beforeinput') {
			// a keyboard whose Enter says nothing in its keydown (an IME's "Unidentified"): its new line says it, where
			// Enter sends
			if ((e.inputType === 'insertParagraph' || e.inputType === 'insertLineBreak') && !touchField()) return void goes();
			return;
		}
		goesAt = 0; // she writes on, cuts, or touches her field: she stayed
	};
	for (const ev of ['keydown', 'beforeinput', 'input', 'cut', 'pointerdown', 'click']) document.addEventListener(ev, hand, true);
	let watched = null; // { el, mo }
	const fieldUnwatch = () => {
		watched?.mo.disconnect();
		watched = null;
	};
	const fieldWatch = () => {
		const el = field();
		if (watched && watched.el === el) return;
		fieldUnwatch();
		if (!el) return;
		const mo = new MutationObserver(fieldMoved);
		mo.observe(el, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
		watched = { el, mo };
	};
	const fieldRest = () => void (tw?.field || rw || fieldUnwatch()); // nothing waits for it any more: it's left alone
	const fieldMoved = () => {
		const t = tw?.field ? tw : null;
		const r = rw;
		if (!t && !r) return fieldUnwatch();
		fieldWatch(); // her field made anew is watched in its turn
		clearTimeout(t?.settle);
		clearTimeout(r?.settle);
		const free = fieldIsEmpty();
		if (t) t.settle = free ? setTimeout(() => void thumbAsk(t), SETTLE_MS) : 0; // hers first (it takes a reply's for later)
		if (r) r.settle = free ? setTimeout(() => replyAsk(r), Math.max(SETTLE_MS, goesMs())) : 0;
	};
	document.addEventListener('input', (e) => void ((tw?.field || rw) && fieldOf(e.target) && fieldMoved()), true);
	/* her whisper can't show yet: it stays hers, and looks again when what holds it lets go · typing: her words are in the
	   field · reading: her voice reads to her (retryMs: somewhere this page can't hear, the server's word) */
	const thumbKeep = (t, typing, reading, retryMs = 0) => {
		const news = typing !== t.field || reading !== t.voice;
		if (typing) t.kept = true; // from here it lets go once it's older than her queue stays fresh
		t.field = typing;
		t.voice = reading;
		if (typing) fieldWatch();
		else fieldRest();
		if (reading)
			afterQuiet(
				'thumb',
				() => {
					if (tw !== t) return;
					t.voice = false;
					void thumbAsk(t);
				},
				retryMs
			);
		else quietDrop('thumb');
		if (news) note('thumb whisper waits', { for: [typing && 'field not empty', reading && 'her voice speaking'].filter(Boolean).join(' · ') });
		if (news && sign?.el.classList.contains('on') && sign.messageId === t.messageId) signShow(t.messageId, typing, reading); // v0.35 · it says why
	};
	/* ── v0.35 · A-FLUID · her tap heard, in its own frame, in the field's own place ─────
	   a small soft line over her field, drawn the moment she taps (the page calls heard() first thing), saying what
	   happens to her whisper: written now, or kept until the field is empty, or until her voice has finished · it leaves
	   when the whisper's first letters land, or after SIGN_MS · no toast, nothing moves at rest (one opacity fade) */
	const SIGN_MS = 2600;
	let sign = null; // { el, host, timer, messageId }
	const signFor = () => {
		const f = field();
		/* on the field's frame, over its top edge: inside, the box her words scroll in would cut it off */
		const host = f?.closest('#message-input-container') ?? f?.closest('form') ?? f?.parentElement;
		if (!host) return null;
		if (sign?.host === host && sign.el.isConnected) return sign;
		sign?.el.remove();
		if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
		const el = document.createElement('div');
		el.className = 'petal-hush-sign';
		el.dataset.petalHushSign = '';
		el.setAttribute('role', 'status');
		el.setAttribute('aria-live', 'polite');
		host.appendChild(el);
		sign = { el, host, timer: 0, messageId: null };
		return sign;
	};
	const signSays = (typing, reading) =>
		typing && reading
			? 'heard · her whisper waits for the field to empty and her voice to finish'
			: typing
				? 'heard · her whisper waits for the field to empty'
				: reading
					? 'heard · her whisper waits until her voice has finished'
					: 'heard · she writes it now';
	const signShow = (messageId, typing, reading) => {
		const sg = signFor();
		if (!sg) return false;
		clearTimeout(sg.timer);
		sg.el.textContent = signSays(typing, reading);
		sg.el.dataset.why = typing && reading ? 'both' : typing ? 'field' : reading ? 'voice' : 'now';
		sg.el.classList.add('on');
		sg.messageId = messageId ?? null;
		sg.timer = setTimeout(signHide, SIGN_MS);
		return true;
	};
	const signHide = () => {
		if (!sign) return;
		clearTimeout(sign.timer);
		sign.timer = 0;
		sign.el.classList.remove('on');
	};
	/* the page's tap, first thing (before the verdict leaves): true when the sign shows */
	const heard = ({ chatId = null, messageId = null } = {}) => {
		if (!chatId || !messageId || canWhisper()) return false;
		const shown_ = signShow(messageId, !fieldIsEmpty(), !quietNow());
		if (shown_) note('thumb heard', { why: sign?.el.dataset.why });
		return shown_;
	};

	/* what holds a whisper right now, in words (petalHush.status()) · nothing when none waits */
	const waitsNow = () => {
		const hers = tw && !tw.ctrl;
		if (!hers && !rw && !voiceWaits.size) return [];
		const out = [];
		if (field() && !fieldIsEmpty()) out.push('field not empty');
		if (voiceWaits.size || !quietNow()) out.push('her voice speaking');
		if (hers && tw.timer) out.push('Petal is away');
		return out;
	};
	/* it waited longer than her queue stays fresh (hush.json queue_fresh_minutes): from her tap, or from her voice's end
	   when it read since (the time she listens never counts) */
	const thumbStale = (t) => t.kept && Date.now() - Math.max(t.at, voiceEndedAt) >= freshMs;
	/* her message leaves: the whisper stays on its way (the field is empty now, so it can come while Petal writes), and
	   what the loop was doing before the message is over, so nothing of it is handed back · true while it's being written
	   right now, or still typing itself in: the field is its own, and goes to the rest line if it brings none */
	const thumbCarry = (chatId) => {
		if (tw && tw.chatId !== chatId) thumbStop('you sent a message');
		const t = tw;
		const hers = !!flowing?.hers && chatIdOf() === chatId;
		if (t) {
			t.kept = true;
			t.paused = hers ? { writing: null, read: null, linger: null } : null;
			if (hers && t.before) Object.assign(t.before, { line: restLine, from: 'rest (while she writes)', mode: 'rest', at: Date.now(), lingered: 0, quote: false, marks: [] });
			if (t.field) fieldMoved();
		}
		return hers;
	};
	/* v0.25 · what the loop is doing in this chat right now (what a thumb that brings no line gives back): a reply
	   whisper being written, the reading wait and the time it has left, the linger's quiet and how many it wrote */
	const loopOf = (chatId) => ({
		writing: replyFor && replyFor.chatId === chatId && flowing && replyCtrl && flowing.ctrl === replyCtrl ? { messageId: replyFor.messageId ?? null } : null,
		read:
			rd && rd.chatId === chatId
				? { line: rd.line, messageId: rd.messageId ?? null, leftMs: Math.max(0, rd.needMs - rd.bankedMs - (rd.resumedAt ? Date.now() - rd.resumedAt : 0)) }
				: null,
		linger: lw && lw.chatId === chatId ? lw.count : null
	});
	/* v0.25 · her thumb brought no line: the loop it paused goes on where it was (the field already shows what it said) */
	const handBack = (chatId, was) => {
		if (!was || chatIdOf() !== chatId) return; // she moved on: that page's own loop speaks
		if (was.writing) {
			note('the loop goes on: her reply whisper again');
			return void streamReply(chatId, was.writing.messageId, 'after her thumb');
		}
		if (was.read) {
			note('the loop goes on: the reading wait');
			return readStart(chatId, was.read.line, was.read.leftMs, null, was.read.messageId);
		}
		if (was.linger != null) {
			note('the loop goes on: the quiet before a linger');
			lingerArm(chatId, was.linger);
		}
	};
	const thumbAsk = async (t) => {
		if (tw !== t) return;
		clearTimeout(t.timer);
		t.timer = 0;
		clearTimeout(t.settle);
		t.settle = 0;
		if (document.visibilityState !== 'visible') {
			t.due = true; // hidden: asked again once she's back
			return note('thumb whisper waits for you to come back');
		}
		t.due = false;
		const why = canWhisper();
		if (why) return thumbStop(why);
		if (chatIdOf() !== t.chatId) return thumbStop('left the chat');
		// v0.31 · her voice reading to her: it waits until it has finished plus her offset · v0.33 · her words in the field:
		// it waits until the field is empty (the field keeps what it shows meanwhile)
		const typing = !fieldIsEmpty();
		const reading = !quietNow();
		if (typing || reading) return thumbKeep(t, typing, reading);
		t.field = false;
		fieldRest();
		if (thumbStale(t)) {
			const was = t.paused;
			thumbStop('it waited longer than her queue stays fresh');
			return handBack(t.chatId, was);
		}
		if (voiceWaits.has('reply') && replyFor?.chatId === t.chatId) {
			// v0.33 · a reply whisper due, waiting for her voice too: it gives way, and is asked if hers brings no line
			t.paused = { writing: { messageId: replyFor.messageId ?? null }, read: null, linger: null };
			quietDrop('reply');
			replyCtrl = null;
			replyFor = null;
		}
		if (rw?.chatId === t.chatId) {
			// v0.34 · or one that waited for the same field
			t.paused = { writing: { messageId: rw.messageId }, read: null, linger: null };
			replyDrop('her thumb comes first');
		}
		t.paused ??= loopOf(t.chatId); // v0.25 · kept from her first ask (an ask again after Petal was away finds it paused)
		// whatever hush was showing or writing gives way: her thumb's whisper takes the field (a reply whisper being
		// written lets go with its flow, below). v0.25 · a reply ask still waiting for Petal to finish her reply has
		// nothing in the field yet: it stays, so her newest message keeps its whisper
		clearTimeout(openTimer);
		readStop('her thumb');
		lingerStop('her thumb');
		const before = { ...shown };
		const ctrl = new AbortController();
		t.ctrl = ctrl;
		const f = flowStart('thumb (petal, as she writes it)', 'thumb', 0, ctrl);
		/* v0.33 · whose line this is (a message leaving meanwhile leaves it the field), and what happens when she begins to
		   write before its first letter: she never saw it, so it waits for the field again, which goes back to what it said
		   under her words */
		f.hers = () => {
			if (tw && tw !== t) return; // a newer thumb has the field
			tw = t; // whole at the server already: it's hers again until she sees it
			t.ctrl = null;
			if (!flowing && !shown.line && chatIdOf() === t.chatId) restoreBefore(before, 'you began writing before her thumb whisper: the field kept what it said');
			lingerStop('her thumb whisper waits for the field'); // a line already whole had armed its quiet
			thumbKeep(t, true, !quietNow());
			fieldMoved(); // a key that wrote nothing: the field is still empty, and it looks again
		};
		t.flow = f; // v0.28 · her thumb taken back finds the line it was writing and what the field said before
		t.before = before;
		f.onYield = () => {
			lingerStop('her voice began'); // a line already whole had armed its quiet
			restoreBefore(before, 'her voice began: the field went back to what it said');
			ctrl.abort();
			if (tw && tw !== t) return; // a newer thumb has the field
			tw = t; // a line already whole had let her thumb go: it's hers again until it's written
			t.ctrl = null;
			thumbKeep(t, false, true);
		};
		const res = await askLive(
			t.note ? 'her note' : 'her thumb',
			{
				mode: 'thumb',
				chat_id: t.chatId,
				message_id: t.messageId,
				...(t.model ? { model: t.model } : {}),
				...(t.note ? { note: t.note } : {})
			},
			ctrl.signal,
			(text, quote, marks) => flowLine(f, text, quote, marks)
		);
		if (f.yielded) return; // v0.31 · her voice began: her thumb's whisper is asked again once it has finished
		if (tw !== t) return; // a newer thumb or her note took the field
		if (res.aborted) {
			if (t.ctrl !== ctrl) return; // v0.33 · kept already: she began to write before its first letter
			if (f.text) return void (tw = null); // her own words took the field over a line she saw begin: hers to answer
			return f.hers(); // another line took the field before its first letter: it waits its turn
		}
		t.ctrl = null;
		const { ok, status, data } = res;
		const line = data?.whisper;
		if (line) {
			await shownAgain(); // hidden: her line lands once she's back (nothing moves while she's away)
			if (tw !== t) return;
			if (flowing !== f) {
				if (!f.yielded) tw = null; // the field went to another line meanwhile: never left standing (v0.33: it would hold the others up)
				return;
			}
			tw = null;
			misses = 0;
			// v0.25 · it holds like any whisper, then the loop goes on: the linger's quiet from here, as after a reply
			// whisper (a new thumb stops it and starts it over from its own whisper)
			if (flowEnd(f, line, 'thumb (petal, as she wrote it)', data?.how, data?.quote === true, data?.marks)) lingerArm(t.chatId, 0);
			return note('thumb whisper', { chars: line.length, note: !!t.note });
		}
		if (flowing === f) {
			if (chatIdOf() === t.chatId) restoreBefore(before, 'her thumb whisper has not come yet: the field kept what it said');
			else stopFlow(false);
		}
		if (data?.listening) {
			// v0.31 · her voice reads to her where this page can't hear it (the server knows): nothing was asked, the
			// field kept what it said, and her thumb's whisper is asked again once it has finished
			return thumbKeep(t, false, true, retryOf(data));
		}
		if (data?.away || status === 0) {
			// her model away, the rig out of reach, or she's being tucked in: she waits and comes later, never a line of ours
			t.tries++;
			const asked = Number(data?.retry_s);
			const wait = Math.min(600, Math.max(1, Number.isFinite(asked) && asked > 0 ? asked : 5 * 2 ** Math.min(t.tries - 1, 4)));
			note('thumb whisper waits: Petal is away', { wait_s: wait, tries: t.tries, why: data?.why ?? lastAsk?.body?.detail ?? null });
			t.timer = setTimeout(() => thumbAsk(t), wait * 1000);
			return;
		}
		tw = null;
		if (status > 0 && !ok) miss(`${status} ${data?.detail ?? ''}`.trim(), data?.tried);
		else if (ok && data?.reason) tellOnce('thumb-' + data.reason, 'no thumb whisper —', data.reason);
		handBack(t.chatId, t.paused); // v0.25 · no line: the loop it paused goes on where it was
	};
	const thumb = ({ chatId = null, messageId = null, model = null, note: words = '' } = {}) => {
		if (!chatId || !messageId) return false;
		const why = canWhisper();
		if (why) return note('thumb not seen', { why }), false;
		const was = tw;
		if (was) thumbStop(words ? 'her note' : 'a new thumb'); // the one in flight lets go
		tw = {
			chatId,
			messageId,
			model: typeof model === 'string' && model ? model : null,
			note: typeof words === 'string' ? words.trim().slice(0, 2000) : '',
			at: Date.now(), // v0.33 · her tap: what its freshness counts from
			ctrl: null,
			timer: 0,
			tries: 0,
			due: false,
			field: false, // v0.33 · waiting for her field to empty
			voice: false, // waiting for her voice to finish
			kept: false, // it has waited for her field, or through a message she sent
			settle: 0,
			paused: was && was.chatId === chatId ? (was.paused ?? null) : null // v0.25 · the loop the first one paused
		};
		void thumbAsk(tw);
		return true;
	};
	document.addEventListener('visibilitychange', () => {
		if (document.visibilityState === 'visible' && tw?.due && !tw.timer) void thumbAsk(tw);
	});
	/* v0.28 · A-BLOOM · her same thumb again takes it back (no stance): a whisper still on its way for it lets go, the
	   field shows again what it said before, and the loop that thumb paused goes on · a whisper already landed stays
	   (it never knew her verdict) · → whether one was let go */
	const unthumb = ({ chatId = null, messageId = null } = {}) => {
		const t = tw;
		if (!t || (chatId && t.chatId !== chatId) || (messageId && t.messageId !== messageId)) return false;
		const f = t.flow;
		const before = t.before;
		thumbStop('her thumb taken back');
		if (f && flowing === f) {
			stopFlow(false);
			if (before?.line != null && chatIdOf() === t.chatId)
				paint(before.line, before.from, before.mode, before.lingered, before.at, { why: 'her thumb taken back: the field kept what it said', quote: before.quote === true, marks: before.marks ?? [] });
		}
		handBack(t.chatId, t.paused);
		return true;
	};

	window.petalHush = {
		/** her thank-you (A27), whole at once over whatever was showing or streaming (A47) · true when the field shows it */
		reflex,
		/** v0.23 · HUSH-THUMB · her thumb (and her note's save) answered live: Petal writes a whisper right then, streamed
		 *  into the field · {chatId, messageId, model?, note?} · true when it began, or is kept until the field can show it
		 *  (v0.33: her words in it, her voice reading to her) · false on a page that never can (no 🌸 skin, no chat field) */
		thumb,
		/** v0.28 · her thumb taken back: {chatId, messageId} · the whisper still on its way for it lets go · true when one did */
		unthumb,
		/** v0.35 · A-FLUID · her tap heard, in its own frame: {chatId, messageId} · the sign over her field says what happens
		 *  to her whisper (now · once the field is empty · once her voice has finished) · true when it shows */
		heard,
		/** v0.35 · A-FLUID · is her message leaving (her send: the arrow, or Enter where Enter sends)? ms left of its wait for
		 *  the app, 0 when it isn't (her thumb, her ✧, her 💗 or a scroll never are) · numbers only */
		leaving: () => ({ ms: goesMs() }),
		/** what the thumb whisper is doing: waiting for her model, asking, or nothing · v0.33: waiting for her field to empty
		 *  (typing), the seconds since her tap · numbers only */
		thumbNow: () =>
			tw
				? {
						asking: !!tw.ctrl, waiting: !!tw.timer, due: !!tw.due, tries: tw.tries, note: !!tw.note,
						listening: !!tw.voice, typing: !!tw.field, kept: !!tw.kept, age_s: Math.round((Date.now() - tw.at) / 1000)
					}
				: null,
		/** v0.25 · what comes after the line she sees, numbers only: the linger's quiet (lingers written, seconds needed,
		 *  seconds of her presence counted so far, asking her now), the reading wait (seconds needed, read so far), a
		 *  reply ask on its way */
		loop: () => ({
			linger: lw
				? {
						count: lw.count,
						need_s: Math.round(lw.needMs / 1000),
						speak_s: Math.round((lw.speakMs ?? 0) / 100) / 10, // v0.28 · her speaking time for the line shown
						pace: { s_per_char: speakPace, hangul_x: speakHangulX, min_s: speakMin, offset_s: speakOffset, from: speakFrom },
						quiet_s: Math.round((lw.focusedMs + (lw.resumedAt ? Date.now() - lw.resumedAt : 0)) / 1000),
						floor_s: lingerFloor, // v0.31 · a small line stays at least this long
						asking: !!lw.ctrl,
						in_chat: !!lw.chatId,
						listening: !!lw.voice, // v0.31 · waiting for her voice to finish
						waiting_you: !!lw.waiting // waiting for her to stir (presence)
					}
				: null,
			reading: rd
				? { need_s: Math.round(rd.needMs / 1000), read_s: Math.round((rd.bankedMs + (rd.resumedAt ? Date.now() - rd.resumedAt : 0)) / 1000) }
				: null,
			reply: !!replyFor,
			reply_kept: !!rw, // v0.34 · a reply's whisper due, waiting for an empty field
			listening: [...voiceWaits.keys()] // v0.31 · what waits for her voice to finish
		}),
		/** v0.31 · her voice and what waits on it, numbers only: does it hold the field now, its state, seconds until a line
		 *  may appear (her voice's end plus her offset), her offset, and the kinds that wait */
		listening() {
			const left = quietLeftMs();
			return {
				sounding: voiceHoldMs() > 0,
				state: threadNow()?.state ?? null,
				quiet_in_s: left === Infinity ? null : Math.round(left / 100) / 10,
				offset_s: speakOffset,
				waits: [...voiceWaits.keys()],
				elsewhere: [...voiceWaits].filter(([, w]) => w.elsewhere).map(([k]) => k) // told by the server: she listens elsewhere
			};
		},
		/** v0.31 · her dials as this page uses them (numbers only), and the server's word on each: its value, hers or the
		 *  default, and what was refused or adjusted, and why (the hush card in Settings → 🌸 Petal says the same) */
		dials() {
			return {
				device: phone ? 'phone' : 'computer',
				used: {
					linger_after: lingerAfter, linger_max: lingerMax, linger_growth: lingerGrowth, linger_floor_s: lingerFloor,
					presence_min: presenceMin, presence_min_phone: presenceMinPhone, presence_fade: presenceFade,
					presence_fade_phone: presenceFadePhone, presence_now: presenceNeed(), queue: cap,
					queue_fresh_minutes: freshMs / 60000, max_chars: maxChars, fit_px: fitPx, grow_rows: growRows,
					keep_rows: keepRows, reply_read_base: readBase, reply_read_cps: readCps, reply_read_max: readMax,
					pulse_pause: pulsePause, speak_offset_s: speakOffset
				},
				server: dialsReport,
				changed: dialsReport ? Object.keys(dialsReport).filter((k) => dialsReport[k]?.refused || dialsReport[k]?.adjusted) : null
			};
		},
		/** v0.23 · what the field holds right now, names and numbers only: its mode and where it came from, its length,
		 *  and a live line's steps (drawn so far, held while the page is hidden) */
		now: () => ({
			mode: shown.mode ?? null,
			from: shown.from ?? null,
			chars: shown.line ? shown.line.length : 0,
			live: !!flowing,
			held: !!flowing?.held,
			drawn: flowing ? flowing.drawn : null,
			arrived: flowing ? flowing.target.length : null, // v0.24 · what has arrived of her live line (the head types toward it)
			pace: flowing ? (flowing.pace === Infinity ? 'at once' : Math.round(flowing.pace)) : null // v0.24 · chars a second
		}),
		/** v0.30 · her dials fitted to her field, numbers only: this device, her field's size here, the dials as the pool
		 *  sent them and the size they were fitted at, a row's characters now, the rows her field grows to and what they
		 *  hold, how many of her pool lines (and reply lines) fit it now, of how many */
		fit() {
			fitPool();
			const px = fieldPx();
			const row = rowChars(px);
			return {
				device: phone ? 'phone' : 'computer',
				field_px: Math.round(px * 100) / 100,
				max_chars: maxChars,
				fit_px: fitPx,
				row_chars: row,
				grow_rows: growRows,
				holds: row * growRows,
				pool: pool.length,
				pool_of: new Set([...mine, ...petal]).size,
				reply: replyLines.length,
				reply_of: replyAll.length
			};
		},
		/** v0.21 · what the glass holds: rows · marks · quote, and how a quote is drawn (honeyfeed: her reply quotes'
		 *  own, through the door · gilded: v0.20's copy) · v0.22: whether it scrolls · numbers and words of the page only */
		glass() {
			const g = glass;
			return {
				up: glassUp(),
				as: root.dataset.pHushGlass ?? null,
				quote: g?.pq ? 'honeyfeed' : g?.quote ? 'gilded' : null,
				seen: g?.pq ? g.pqOn === true : null,
				done: glassLine?.done ?? null,
				chars: glassLine?.text?.length ?? 0,
				// v0.22 · a long whisper: does it scroll, are more of her words above or below · v0.30: where the glass is
				// (px from her line's start: 0 until she scrolls, the glass never follows her newest words down)
				scrolls: !!g && 'phScroll' in g.el.dataset,
				above: !!g && 'phAbove' in g.el.dataset,
				below: !!g && 'phBelow' in g.el.dataset,
				top: g ? Math.round(g.el.scrollTop) : null,
				kept: reading.text && glassLine?.text === reading.text ? Math.round(reading.top) : null
			};
		},
		status() {
			const f = facts();
			const v = verdict(f);
			console.log('%c🌸 hush verdict%c ' + v, 'color:#f2a7d6;font-weight:600', 'color:inherit');
			if (sources?.exposed?.length)
				console.warn('🌸 hush: lens files still sit in a public folder —', sources.exposed.join(', '));
			if (String(poolInfo.from ?? '').startsWith('served static') || poolInfo.from === 'legacy public file')
				console.warn('🌸 hush: your pool is still read from the public copy — move hush.json into petal-lenses/');
			console.table(f);
			return v;
		},
		/** v0.17 · how the field's line got there, in words and numbers (safe to paste: no word of hers) */
		why() {
			const st = story;
			let said;
			if (!st) said = 'no line yet on this page';
			else if (st.live) {
				const h = st.how;
				said =
					`her last line streamed live: ${st.frames} step${st.frames === 1 ? '' : 's'} drawn here, her first letters ` +
					`${st.first_ms} ms after the ask, the whole line ${st.span_ms} ms after them`;
				if (h)
					said +=
						` · the server: ${h.steps} step${h.steps === 1 ? '' : 's'} over ${h.span_ms ?? 0} ms ` +
						`(${h.pieces} pieces in ${h.chunks} reads${h.thinking ? ', ' + h.thinking + ' of thinking, never shown' : ''})`;
				if (h?.whole) said += ` · whole because ${h.whole}`;
				else if (st.json) said += ' · whole because the server answered JSON (an older backend?)';
				else if ((h && (h.span_ms ?? 0) < 250) || st.span_ms < 250)
					said += ' · she wrote it in a blink: the ink lets you see each arrival';
			} else said = `her last line came whole: ${st.from}${st.why ? ' — ' + st.why : ''}`;
			console.log('%c🌸 hush · why%c ' + said, 'color:#f2a7d6;font-weight:600', 'color:inherit');
			return said;
		},
		async ask() {
			const chatId = chatIdOf();
			const res = chatId
				? await askPetal('asked from the console', { mode: 'reply', chat_id: chatId }, null, { withDebug: true })
				: await askPetal('asked from the console', {}, null, { withDebug: true });
			const line = res.data?.whisper;
			if (line) {
				if (chatId) replyCache.set(chatId, line);
				paint(line, 'live (petal, asked from console)', chatId ? 'reply' : 'open', 0, Date.now(), { quote: res.data?.quote === true, marks: res.data?.marks ?? [] });
			}
			return {
				mode: chatId ? 'reply' : 'open',
				status: res.status,
				chars: line ? line.length : 0,
				model: res.data?.model,
				picked_by: res.data?.picked_by,
				reason: res.data?.reason ?? res.data?.detail ?? null
			};
		},
		async peek() {
			const chatId = chatIdOf();
			const res = await askPetal('peek from the console', chatId ? { mode: 'reply', chat_id: chatId } : {}, null, {
				withDebug: true,
				peek: true
			});
			console.groupCollapsed('🔒 hush · peek — for your eyes, not for pasting');
			console.log('prompt she was given:\n' + (res.data?.peek?.prompt ?? '(none)'));
			console.log('her raw answer:\n' + (res.data?.peek?.raw ?? '(none)'));
			console.log('whisper that survived:', res.data?.whisper ?? `(none — ${res.data?.reason ?? res.data?.detail ?? 'no answer'})`);
			console.groupEnd();
			if (res.data?.whisper) paint(res.data.whisper, 'live (petal, peeked)', chatId ? 'reply' : 'open', 0, Date.now(), { quote: res.data?.quote === true, marks: res.data?.marks ?? [] });
			return 'peeked — open the locked group above';
		},
		roll() {
			enter();
			return shown.line ? `${shown.line.length} chars · ${shown.from}` : shown.from ?? 'nothing to paint';
		},
		trail() {
			console.table(trail);
			return trail.length;
		},
		reset() {
			save(K.queue, []);
			replyCache.clear();
			replyRecent.clear();
			thumbStop('reset');
			lingerStop('reset');
			readStop('reset');
			replyDrop('reset');
			pulse = null;
			held = null;
			misses = 0;
			restingAt = -1;
			live = true;
			replyLive = true;
			once.clear();
			note('reset — queue + reply cache cleared, live awake');
			enter();
			return 'reset';
		},
		debug(on = true) {
			debug = !!on;
			save(K.debug, debug);
			console.info('🌸 petal hush: debug', debug ? 'on — narrating in numbers, the server sends its numbers too' : 'off');
			return debug;
		}
	};

	/* ── the pool: from the server (signed in), else the old public file ── */
	const loadPool = async () => {
		const t = token();
		let data = null;
		if (t) {
			try {
				const r = await rawFetch(POOL_URL, { headers: authHeaders(), cache: 'no-store' });
				if (r.ok) {
					data = await r.json();
					poolInfo = { loaded: true, from: data?.sources?.pool ?? 'server' };
				}
			} catch (_) {}
		}
		if (!data) {
			try {
				const r = await rawFetch(LEGACY_POOL_URL, { cache: 'no-cache' });
				if (r.ok) {
					data = await r.json();
					poolInfo = { loaded: true, from: 'legacy public file' };
				}
			} catch (_) {}
		}
		if (data) {
			const lines = (v) => [...new Set((v ?? []).filter((l) => typeof l === 'string' && l.trim()).map((l) => mendTones(l.trim()).text.trim()))]; // v0.26 · mended
			live = data.live !== false;
			replyLive = data.reply_live !== false;
			replyOnOpen = data.reply_on_open !== false;
			lingerOn = data.linger !== false;
			// v0.31 · her dials exactly as the pool sent them: the server honoured them and refused only nonsense (and said
			// which, and why, in `dials`); an older answer is held to the same refusals here, never to a clamp
			const val = (v, d, { whole = false, min = 0, above = false } = {}) => {
				const n = typeof v === 'number' ? v : NaN; // a word is no number (the server refuses it too)
				if (!Number.isFinite(n) || n < min || (above && n <= 0)) return d;
				return whole ? Math.round(n) : n;
			};
			cap = val(data.queue, cap, { whole: true });
			lingerAfter = Math.max(HAMMER_S, val(data.linger_after, lingerAfter));
			lingerMax = val(data.linger_max, lingerMax, { whole: true });
			lingerGrowth = Math.max(1, val(data.linger_growth, lingerGrowth));
			lingerFloor = val(data.linger_floor_s, lingerFloor);
			freshMs = val(data.queue_fresh_minutes, freshMs / 60000) * 60000;
			presenceMin = Math.min(1, val(data.presence_min, presenceMin));
			presenceMinPhone = Math.min(1, val(data.presence_min_phone, presenceMinPhone));
			presenceFade = val(data.presence_fade, presenceFade, { above: true });
			presenceFadePhone = val(data.presence_fade_phone, presenceFadePhone, { above: true });
			pinOn = data.pin !== false;
			maxChars = val(phone ? data.max_chars_phone : data.max_chars, maxChars, { whole: true, min: 1 });
			fitPx = val(data.fit_px, fitPx, { above: true }); // v0.30 · the size her dials were fitted at (an older server: 15)
			growRows = val(phone ? data.grow_rows_phone : data.grow_rows, growRows, { whole: true, min: 1 }); // v0.20
			keepRows = val(phone ? data.keep_rows_phone : data.keep_rows, keepRows, { whole: true, min: 1 }); // v0.22
			readBase = val(data.reply_read_base, readBase);
			readCps = val(data.reply_read_cps, readCps, { above: true });
			readMax = val(data.reply_read_max, readMax);
			dialsReport = data.dials && typeof data.dials === 'object' ? data.dials : null;
			// v0.28 · her voice's pace (an older server sends none: the defaults stay)
			const sp = data.speak && typeof data.speak === 'object' ? data.speak : null;
			if (sp) {
				// her voice's own pace, ranged as her voice ranges it (its tail.json) · her offset is her hush.json dial: as she set it
				const num = (v, d, lo, hi) => (Number.isFinite(+v) ? Math.min(hi, Math.max(lo, +v)) : d);
				speakPace = num(sp.s_per_char, speakPace, 0.005, 1);
				speakHangulX = num(sp.hangul_pace_x, speakHangulX, 0.5, 10);
				speakMin = num(sp.min_expected_s, speakMin, 0, 30);
				speakOffset = val(sp.offset_s, speakOffset);
				speakFrom = typeof sp.from === 'string' ? sp.from.slice(0, 24) : speakFrom;
			}
			if (typeof data.reply_rest === 'string') restLine = data.reply_rest.trim();
			pulseOn = data.pulse !== false;
			pulsePause = val(data.pulse_pause, pulsePause, { above: true });
			mine = lines(data.mine);
			petal = lines(data.petal);
			replyAll = lines(data.reply_lines);
			fittedAt = 0; // v0.30 · fitted to her field at its size (again each time a line is chosen: a size she changes is followed)
			fitPool();
			sources = data.sources ?? null;
		}
		note('pool', { from: poolInfo.from, mine: mine.length, petal: petal.length, reply: replyAll.length, live, cap });
		if (sources?.exposed?.length) tellOnce('exposed', 'lens files still sit in a public folder —', sources.exposed.join(', '), '· petalHush.status() for more');
		enter();
	};
	loadPool();

	console.info('🌸 petal hush alive — petalHush.status() for a look inside');
})();
