/* 🧪 petal-regression · a stage for hush alone: her field, a stand-in voice, a stand-in rig and a clock of its own, so a
   whole evening passes in a few milliseconds and the very same evening can be played again (page/hush_evenings.py)

   window.hushStage
     evening(seed)            one random evening in a chat: she taps her thumb, takes it back, writes, erases, sends, asks for
                              another reply, has one read again, pauses her voice, looks away, listens elsewhere, Petal goes
                              away, another chat · every few milliseconds, in any order · → { faults, ends, story, … }
     keptFor(minutes, voice)  her thumb with her words in the field, erased after so many minutes (voice: minutes of them her
                              voice reads) · → whether its whisper came
     meeting()                a newer reply ends in the very moment her thumb's whisper types itself in · → the whispers she
                              saw whole, in order
     letters(when)            a few letters of hers, erased or sent, around one reply's whisper · → when it was asked for, when
                              she saw it, how often
     dials                    her pool as the rig sends it, changed before hush.js loads

   loaded before hush.js: the clock, fetch, her voice and the page's own words are stand-ins; hush itself is the real one */
(() => {
	const T0 = 1_800_000_000_000;

	// ── the clock: timers, frames and the time, all from here ──
	let now = T0;
	let ids = 0;
	const timers = new Map(); // id → { at, fn }
	window.setTimeout = (fn, ms = 0, ...args) => {
		timers.set(++ids, { at: now + Math.max(0, Number(ms) || 0), fn: () => fn(...args) });
		return ids;
	};
	window.clearTimeout = (id) => void timers.delete(id);
	window.requestAnimationFrame = (fn) => {
		timers.set(++ids, { at: (Math.floor(now / 16) + 1) * 16, fn: () => fn(performance.now()) });
		return ids;
	};
	window.cancelAnimationFrame = window.clearTimeout;
	Date.now = () => now;
	performance.now = () => now - T0;
	const settle = async () => {
		for (let i = 0; i < 24; i++) await null; // promises and observers, as after any real event
	};
	let watch = () => {}; // looks at the field after every timer
	const pass = async (ms) => {
		const end = now + ms;
		for (;;) {
			let next = null;
			for (const [id, t] of timers) if (t.at <= end && (!next || t.at < next.at || (t.at === next.at && id < next.id))) next = { id, ...t };
			if (!next) break;
			timers.delete(next.id);
			now = Math.max(now, next.at);
			next.fn();
			await settle();
			watch();
		}
		now = end;
		await settle();
		watch();
	};
	const after = (ms) => new Promise((ok) => window.setTimeout(ok, ms));

	// ── the same evening again: every choice comes from its seed ──
	let R = Math.random;
	const seeded = (seed) => {
		let a = seed >>> 0;
		R = () => {
			a = (a + 0x6d2b79f5) >>> 0;
			let t = Math.imul(a ^ (a >>> 15), 1 | a);
			t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
			return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
		};
	};
	const upTo = (n) => R() * n;
	const one = (list) => list[Math.floor(R() * list.length)];
	const uuid = () => 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => Math.floor(R() * 16).toString(16));

	// ── her page: seen or not, and her field as the editor keeps it ──
	let seen = true;
	Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => (seen ? 'visible' : 'hidden') });
	document.hasFocus = () => seen;
	const look = (on) => {
		seen = on;
		document.dispatchEvent(new Event('visibilitychange'));
	};
	window.petalSession = { signedIn: () => true, token: () => null, known: () => true };
	const field = () => document.getElementById('chat-input');
	const words = () => (field().firstElementChild.classList.contains('is-editor-empty') ? '' : field().firstElementChild.textContent);
	const put = (text) => {
		const p = field().firstElementChild;
		p.textContent = text;
		p.classList.toggle('is-editor-empty', !text);
	};
	const key = async (text) => {
		for (const [name, does] of [['keydown'], ['beforeinput', () => put(text)], ['input'], ['keyup']]) {
			field().dispatchEvent(new Event(name, { bubbles: true }));
			await settle(); // each of a real key's events ends before the next begins
			does?.();
			await settle();
		}
	};

	// ── her voice: one thread, as the page tells it ──
	const voice = { state: 'idle', mid: null, elsewhere: false, ended: 0, timer: 0 };
	window.petalVoice = { get thread() { return { state: voice.state, message_id: voice.mid, seq: 1, part: 0, rows: [], voice: 'petal' }; } };
	const sounds = () => ['playing', 'loading', 'paused'].includes(voice.state);
	const voiceIs = (state, mid = voice.mid) => {
		if (sounds() && !['playing', 'loading', 'paused'].includes(state)) voice.ended = now;
		Object.assign(voice, { state, mid });
		window.dispatchEvent(new CustomEvent('petal:voice', { detail: { state } }));
	};
	const hushed = () => {
		window.clearTimeout(voice.timer);
		if (voice.state !== 'idle') voiceIs('idle');
	};
	const reads = (mid, ms) => {
		hushed();
		voiceIs('loading', mid);
		voice.timer = window.setTimeout(() => {
			voiceIs('playing', mid);
			voice.timer = window.setTimeout(() => voiceIs('ended', mid), ms);
		}, 60 + upTo(500));
	};

	// ── the rig: the pool, the listening door, the ask door and Petal's own replies ──
	const dials = {
		live: true, reply_live: true, reply_on_open: true, linger: true, queue: 2, linger_after: 20, linger_max: 3, linger_growth: 2,
		linger_floor_s: 30, queue_fresh_minutes: 15, presence_min: 0, presence_min_phone: 0, reply_read_base: 2, reply_read_cps: 22,
		reply_read_max: 120, max_chars: 72, max_chars_phone: 44, grow_rows: 6, grow_rows_phone: 6, fit_px: 15, reply_rest: 'write…',
		speak: { s_per_char: 0.065, hangul_pace_x: 3, min_expected_s: 0.8, offset_s: 1.5, from: 'default' }, mine: [], petal: [], reply_lines: []
	};
	const rig = { away: false, first: [100, 900], word: [10, 90] };
	const replies = new Map(); // her replies: id → { chat, done, chars, born, doneAt }
	let asks = []; // every whisper asked for: { mode, wait, mid, serial, at }
	const writing = new Set(); // whispers being written right now
	let thumb = null; // her last thumb: { serial, mid, at, end, how }
	let turn = null; // the newest reply here and what became of its own whisper: { id, m, end }
	let leaving = false; // her message is on its way out: the field is empty, the request hasn't left yet
	let whole = []; // the whispers she saw whole, by kind, in order
	let story = [];
	let faults = [];
	const tell = (s) => story.push(`${((now - T0) / 1000).toFixed(2)} ${s}`);
	const fault = (s) => {
		faults.push(s);
		tell('✗ ' + s);
	};
	const json = (o) => ({ ok: true, status: 200, headers: { get: () => 'application/json' }, json: async () => o });
	const unless = (signal, p) =>
		new Promise((ok, no) => {
			const die = () => no(new DOMException('let go', 'AbortError'));
			if (signal?.aborted) return die();
			signal?.addEventListener('abort', die);
			p.then(ok, no);
		});
	const written = (mode, line, signal) => {
		const mine = { mode };
		writing.add(mine);
		signal?.addEventListener('abort', () => writing.delete(mine));
		const steps = line.split(/(?<= )/);
		const enc = new TextEncoder();
		let i = -1;
		let text = '';
		const next = async () => {
			if (++i > steps.length) {
				writing.delete(mine);
				return { done: true };
			}
			const [a, b] = i ? rig.word : rig.first;
			await after(a + upTo(b - a));
			if (i < steps.length) text += steps[i];
			const said = i < steps.length ? { t: 'line', text: text.trimEnd(), marks: [], quote: false } : { t: 'done', whisper: line, marks: [], quote: false };
			return { done: false, value: enc.encode(JSON.stringify(said) + '\n') };
		};
		return { ok: true, status: 200, headers: { get: () => 'application/x-ndjson' }, body: { getReader: () => ({ read: () => unless(signal, next()) }) } };
	};
	window.fetch = async (url, { signal, body } = {}) => {
		url = String(url);
		if (url.includes('/petal_hush/pool')) return json({ ...dials, sources: { pool: 'the stage' } });
		if (url.includes('/petal_hush/listening')) return unless(signal, after(20).then(() => json({ listening: voice.elsewhere || sounds(), retry_s: 3 })));
		if (/\/petal_hush\/(pin|pulse)/.test(url)) return unless(signal, after(15).then(() => json({ note: null, recorded: true })));
		if (!url.includes('/petal_hush/completions')) return after(5).then(() => json({ status: true }));
		const ask = JSON.parse(body);
		const mode = ask.mode;
		asks.push({ mode, wait: ask.wait === 'only', serial: thumb?.serial ?? null, mid: ask.message_id ?? null, at: now });
		tell(`→ asked for a ${mode} whisper${ask.wait ? ' (once her reply is done)' : ''}${mode === 'thumb' ? ` #${thumb?.serial}` : ''}`);
		if (ask.wait !== 'only' && (voice.state === 'playing' || voice.state === 'loading')) fault(`a ${mode} whisper asked for while her voice reads`);
		if (mode === 'thumb' && words()) fault('her thumb’s whisper asked for while her words are in the field');
		if (mode === 'reply' && ask.wait !== 'only') {
			if (words()) fault('a reply’s whisper asked for while her words are in the field');
			if (leaving) fault('a reply’s whisper asked for as her next message leaves');
			if (ask.message_id && turn && ask.message_id !== turn.id) fault('a whisper asked for a reply of before');
		}
		if (mode !== 'thumb' && ask.wait !== 'only' && window.petalHush.thumbNow()?.asking) fault(`a ${mode} whisper asked for over her thumb’s`);
		await unless(signal, after(12));
		if (mode === 'reply') {
			const m = ask.message_id ? replies.get(ask.message_id) : [...replies.values()].filter((r) => r.chat === ask.chat_id).pop();
			if (!m) return json({ whisper: null, reason: 'chat has no messages yet' });
			while (!m.done) await unless(signal, after(50));
			if (ask.wait === 'only') return json({ whisper: null, ready: true, pace: { reply_chars: m.chars, stream_ms: m.doneAt - m.born, gen_ms: 0 } });
		}
		if (voice.elsewhere || sounds()) return json({ whisper: null, listening: true, retry_s: 3 });
		if (rig.away && mode === 'reply' && turn) turn.end ??= 'Petal was away';
		if (rig.away) return json({ whisper: null, away: true, retry_s: 2 + upTo(6) });
		return written(mode, mode === 'thumb' ? `thank you, love, number ${thumb.serial} is mine 💗` : `a ${mode} whisper, soft and slow, just for you`, signal);
	};

	// ── her hands ──
	let chat = null;
	let mine = []; // the replies she can rate, in order
	let aloud = false; // her replies read to her as Petal writes them
	let last = null;
	const hushNow = () => window.petalHush.now();
	const open = async (id) => {
		if (thumb && !thumb.end) thumb.end = 'another chat';
		if (turn) turn.end ??= 'another chat';
		turn = null;
		hushed();
		put('');
		chat = id;
		mine = [];
		history.pushState({}, '', '/c/' + id);
		await settle();
		tell('she opens a chat');
	};
	const post = (text) => {
		if (last) last.cut = true; // a reply of before is never read once she has moved on
		const [id, here, long] = [uuid(), chat, 1500 + upTo(12000)];
		const m = (last = { chat, done: false, chars: 40 + Math.floor(upTo(1500)), born: now, doneAt: 0, cut: false });
		replies.set(id, m);
		if (turn) turn.end ??= 'a newer message';
		turn = { id, m, end: null };
		window.setTimeout(() => {
			Object.assign(m, { done: true, doneAt: now });
			if (here === chat) mine.push(id);
			tell('Petal’s reply is done');
		}, long);
		if (aloud) window.setTimeout(() => here === chat && !m.cut && (tell('her voice begins'), reads(id, long * 0.6 + upTo(20000))), 500 + upTo(3000));
		void window.fetch('/api/chat/completions', { method: 'POST', body: JSON.stringify({ chat_id: chat, id, model: 'stub', messages: [{ role: 'user', content: text }] }) });
	};
	const write = async (letters) => {
		for (let i = 0; i < letters; i++) {
			const n = hushNow();
			if (!words() && thumb && !thumb.end && n.live && n.mode === 'thumb' && n.chars > 0) thumb.end = 'written over, seen begun';
			if (!words() && turn && n.live && n.mode === 'reply' && n.chars > 0) turn.end ??= 'written over, seen begun';
			await key(words() + 'petal'[words().length % 5]);
			await pass(20 + upTo(160));
		}
		tell(`she writes: ${words().length} letters in the field`);
	};
	const erase = async () => {
		if (words()) await key('');
		tell('her field is empty');
	};
	const send = async () => {
		if (!words()) await write(1 + Math.floor(upTo(4)));
		const text = words();
		// hush v0.35 · her send as her page makes it: Enter where Enter sends (never a touch screen's field: there it writes a
		// new line), else her thumb on the send arrow (its pointer, then its click) · the die is cast either way, so each
		// evening stays the same from its seed
		const byKey = R() < 0.5 && !matchMedia('(pointer: coarse)').matches;
		if (byKey) field().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
		else {
			const arrow = document.getElementById('send-message-button');
			arrow.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }));
			arrow.dispatchEvent(new MouseEvent('click', { bubbles: true }));
		}
		await settle();
		leaving = true;
		put(''); // the app clears the field itself: no input event says so
		hushed(); // her send stops the voice of this chat
		tell('she sends');
		await pass(R() < 0.8 ? upTo(300) : upTo(2500)); // what the app does before the request leaves
		leaving = false;
		post(text);
		await pass(60);
	};
	const tap = async (mid) => {
		const how = [words() && 'her words in the field', sounds() && 'her voice reading'].filter(Boolean).join(', ');
		if (thumb && !thumb.end) thumb.end = 'a newer one';
		thumb = { serial: (thumb?.serial ?? 0) + 1, mid, at: now, end: null, how: how || 'nothing in its way' };
		tell(`👍🏻 #${thumb.serial} (${thumb.how})`);
		if (window.petalHush.thumb({ chatId: chat, messageId: mid, model: 'stub', ...(R() < 0.15 ? { note: 'a small note' } : {}) }) !== true) fault('her thumb was turned away');
		await settle();
	};
	const back = async () => {
		if (!thumb) return;
		tell(`#${thumb.serial} taken back`);
		thumb.end ??= 'taken back';
		window.petalHush.unthumb({ chatId: chat, messageId: thumb.mid });
		await settle();
		if (window.petalHush.thumbNow()) fault('taken back, and still on its way');
	};

	/* what must hold, looked at after every timer */
	const guard = () => {
		let was = '';
		let since = null;
		return () => {
			const n = hushNow();
			since = sounds() ? (since ?? now) : null;
			if (thumb && !thumb.end) {
				if (n.mode === 'thumb' && !n.live && n.chars > 0) {
					thumb.end = 'shown';
					tell(`#${thumb.serial} whole in the field`);
				} else if (!sounds() && now - Math.max(thumb.at, voice.ended) >= dials.queue_fresh_minutes * 60000) thumb.old = true;
			}
			const is = `${n.from}|${n.chars}`;
			if (turn && !turn.end && turn.m.done && !n.live && n.chars > 0) {
				if (n.mode === 'reply' && /as she wrote it/.test(n.from)) turn.end = 'shown';
				else if (n.mode === 'thumb' && is !== was) turn.end = 'her thumb’s came in its turn'; // whole after her reply was done
				if (turn.end) tell(`the reply’s own whisper: ${turn.end}`);
			}
			if (is !== was && !n.live && /as she wrote it|of quiet/.test(n.from ?? '')) whole.push(n.mode === 'thumb' ? 'thumb' : /^linger/.test(n.from) ? 'linger' : n.mode);
			if (is !== was && n.live && n.chars > 0 && since !== null && now - since > 40) fault('a line of hers moved while her voice reads');
			was = is;
			if (writing.size > 1) fault(`two whispers written at once: ${[...writing].map((w) => w.mode).join(', ')}`);
		};
	};
	const begin = async (seed) => {
		seeded(seed);
		whole = [];
		story = [];
		faults = [];
		asks = [];
		thumb = null;
		turn = null;
		leaving = false;
		last = null;
		Object.assign(rig, { away: false, first: R() < 0.5 ? [60, 500] : [300, 1800], word: R() < 0.5 ? [5, 40] : [40, 160] });
		voice.elsewhere = false;
		watch = guard();
		await open(uuid());
		await pass(400);
		await send();
	};
	const rest = async () => {
		for (let i = 0; i < 400 && (sounds() || (last && !last.done)); i++) await pass(250);
		await pass(30000);
		const due = () => {
			const l = window.petalHush.loop();
			return hushNow().live || l.reading || l.reply || l.reply_kept || l.listening.length;
		};
		for (let i = 0; i < 600 && due(); i++) await pass(250); // a long reply is read before its whisper comes
	};

	const evening = async (seed) => {
		seeded(seed);
		aloud = R() < 0.6;
		await begin(seed);
		await pass(4000 + upTo(12000));
		const steps = 6 + Math.floor(upTo(16));
		for (let s = 0; s < steps; s++) {
			const r = R();
			if (r < 0.2) mine.length && (await tap(R() < 0.7 ? mine[mine.length - 1] : one(mine)));
			else if (r < 0.25) await back();
			else if (r < 0.42) await write(1 + Math.floor(upTo(8)));
			else if (r < 0.52) await erase();
			else if (r < 0.62) await send();
			else if (r < 0.65) {
				hushed();
				tell('she asks for another reply (her draft stays)');
				post('a message sent before');
				await pass(60);
			} else if (r < 0.72) mine.length && (tell('she has one read again'), reads(one(mine), 1000 + upTo(25000)));
			else if (r < 0.75 && voice.state === 'playing') {
				tell('she pauses her voice');
				voiceIs('paused');
				await pass(500 + upTo(8000));
				if (voice.state === 'paused') voiceIs('playing');
			} else if (r < 0.78) {
				tell('she looks away');
				look(false);
				await pass(200 + upTo(20000));
				look(true);
				tell('she is back');
			} else if (r < 0.81) tell(`she listens elsewhere: ${(voice.elsewhere = !voice.elsewhere)}`);
			else if (r < 0.84) tell(`Petal is away: ${(rig.away = !rig.away)}`);
			else if (r < 0.85) {
				await open(uuid());
				await pass(300);
				await send();
				await pass(3000 + upTo(9000));
			}
			await pass(R() < 0.35 ? upTo(250) : upTo(6000));
		}
		// everything comes to rest: Petal back, nothing read elsewhere, her words erased or sent
		Object.assign(rig, { away: false });
		voice.elsewhere = false;
		tell('the evening comes to rest');
		if (words()) await (R() < 0.5 ? erase() : send());
		await rest();
		if (thumb && !thumb.end && thumb.old) thumb.end = 'too old';
		if (thumb && !thumb.end) fault(`her thumb brought nothing (tapped with ${thumb.how})`);
		if (window.petalHush.thumbNow()) fault('a whisper still on its way once all is at rest');
		if (turn && !turn.end) fault('the newest reply’s own whisper never came');
		if (window.petalHush.loop().reply_kept) fault('a reply’s whisper still kept with her field empty');
		const each = {};
		for (const a of asks) if (a.mode === 'thumb') each[a.serial] = (each[a.serial] ?? 0) + 1;
		if (Math.max(0, ...Object.values(each)) > steps + 6) fault('one thumb asked for again and again');
		const own = asks.filter((a) => a.mode === 'reply' && !a.wait && a.mid && a.mid === turn?.id).length;
		if (own > steps + 6) fault('one reply’s whisper asked for again and again');
		watch = () => {};
		hushed();
		await pass(100);
		return { seed, faults: [...new Set(faults)], ends: thumb?.end ?? 'no thumb', reply: turn?.end ?? 'no reply', at_rest: hushNow().from, story };
	};

	const keptFor = async (minutes, listens = 0) => {
		aloud = false;
		await begin(7);
		await rest();
		await write(3);
		if (listens) reads(mine[0], listens * 60000);
		await pass(700);
		await tap(mine[0]);
		await pass(minutes * 60000 - 700);
		await erase();
		await pass(8000);
		watch = () => {};
		return { came: thumb.end === 'shown', asked: asks.filter((a) => a.mode === 'thumb').length, on_its_way: !!window.petalHush.thumbNow(), faults, story };
	};

	const meeting = async () => {
		aloud = false;
		await begin(11);
		await rest();
		Object.assign(rig, { first: [100, 100], word: [0, 0] }); // her line comes at once, and types itself in
		await send();
		whole = [];
		await tap(mine[0]); // the reply before, while Petal writes the newer one
		for (let i = 0; i < 400 && !(hushNow().live && hushNow().drawn > 0 && !window.petalHush.thumbNow()); i++) await pass(4);
		const drawn = hushNow().chars;
		Object.assign(last, { done: true, doneAt: now }); // whole at the rig, still typing itself in here: the newer reply ends
		await pass(20000);
		watch = () => {};
		return { drawn, whole, faults, story };
	};

	/* one reply and its own whisper, with a few letters of hers somewhere around it · the same reply every time (its seed),
	   so what it would have done without them is `letters('none')` */
	const letters = async (when) => {
		aloud = false;
		await begin(23);
		await pass(300);
		const m = turn.m;
		const till = async (ok, most = 200000) => {
			for (const end = now + most; now < end && !ok(); ) await pass(10);
		};
		const gone = async (hold = 900) => {
			await write(4);
			await pass(hold);
			await erase();
			return now;
		};
		const asked = () => asks.filter((a) => a.mode === 'reply' && !a.wait);
		let freed = null; // when her field emptied
		if (when === 'while Petal writes') freed = await gone();
		if (when === 'as Petal finishes') {
			await write(4);
			await till(() => m.done);
			await pass(200);
			await erase();
			freed = now;
		}
		if (when === 'past her reading') {
			await write(4);
			await till(() => m.done);
			await till(() => window.petalHush.loop().reply_kept);
			await pass(20000);
			if (asked().length) fault('asked for under her words');
			await erase();
			freed = now;
		}
		if (when === 'while she reads' || when === 'a key that writes nothing') {
			await till(() => m.done);
			await pass(1200);
			if (when === 'while she reads') freed = await gone();
			else {
				field().dispatchEvent(new Event('keydown', { bubbles: true }));
				field().dispatchEvent(new Event('beforeinput', { bubbles: true }));
				await settle();
			}
		}
		if (when === 'before its first letter' || when === 'over its first letters') {
			await till(() => asked().length);
			if (when === 'over its first letters') await till(() => hushNow().mode === 'reply' && hushNow().live && hushNow().chars > 0);
			freed = await gone();
		}
		if (when === 'and she sends') {
			await write(4);
			await till(() => m.done);
			await pass(400);
			await send();
			Object.assign(turn.m, { chars: 200 });
		}
		const [own, reply] = [turn, turn.m];
		await till(() => own.end === 'shown' || own.end === 'written over, seen begun', 90000);
		await pass(when === 'over its first letters' ? 60000 : 4000);
		watch = () => {};
		const mine = asked().filter((a) => a.mid === own.id);
		return { end: own.end, asked: mine.length, asked_after: mine.length ? (mine.at(-1).at - reply.doneAt) / 1000 : null,
			after_free: freed === null || !mine.length ? null : (mine.at(-1).at - freed) / 1000, others: asked().length - mine.length, faults, story };
	};

	window.hushStage = { dials, pass, evening, keptFor, meeting, letters };
})();
