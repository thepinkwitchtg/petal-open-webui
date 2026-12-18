# 🧪 petal-regression

the fork's whole regression run, kept inside the fork so it is never lost with a sandbox again.

```bash
python3 petal-regression/run.py                      # every layer: py · api · unit · page (desktop + phone)
python3 petal-regression/run.py --layers py,api,unit  # no browser
python3 petal-regression/run.py --only lounge         # suites whose file name holds a word
```

`--py <python>` names the python that runs the backend (default: `$PETAL_REGRESSION_PY`, then
`~/.venvs/openwebui/bin/python`, then `backend/.venv`). the page layer needs a built page (`./petal-build.sh`)
and playwright with chromium in the python running `run.py` (`--page-py` to name another).

## what it never touches

every suite runs on stand-ins. the replica (`replica/up.py`) starts this fork's backend in a throwaway folder
(its own HOME, DATA_DIR and Petal-App-Data), on high ports (OWUI 18080 · voice 18100 · model 18200), beside a
stand-in model (`replica/stub_model.py`) and a stand-in voice gate (`replica/fake_voice.py`). every door to a rig
service points at a dead port or a stand-in, every key path is taken out of the environment (so a key exported in
your shell is never followed), and the admin is a stand-in with a random password. her chats, her keys, her voice
and her model are never read and never called. the throwaway folder is removed when the run ends.

the stand-ins speak the way her rig does where a polite guest listens: the model's `/metrics` carries vLLM's
`num_requests_running` / `num_requests_waiting` (the asks in flight there; knob `"gauges": false` hides them), and the
voice's `/health` carries `reading {now, since}`, the readings in flight by its own clock (A62b; knobs `"reading":
"absent"` for a gate that doesn't count yet, `"reading_now": n` to hold readings by hand). the model keeps the
wellspring's quiet gate as W-GATE does (A62c): `GET|POST /__wellspring/gate` holds every ask but a replay while it's
closed and lets replays through one at a time, opens itself at its limit (knob `"gate_cap_s"`), and `"gate":
"absent"` takes the door away; knob `"crowd": true` parts a `[[seeded]]` answer's words from the moment another ask is
answered beside it (what the gate keeps away), and `"whisper_pace_ms"` writes a whisper slowly (HUSH-THUMB). the
voice's knob `"slow": {"<line start>": x}` says that line x times too long on every take, so the fork's own welfare
(woken by a suite's `welfare.json`) kills it and its last resort speaks it (item 4, dec 16). the stand-in ledger
answers as L-SIBLINGS does (a pick by her hand, a pair it held already, its own `why`) and keeps its own record where
the real one does, `app/petal-ledger/soft-hints/reviews.jsonl`, which the path review reads back (item 3; knobs
`refuse`, `hand`, `held`, `record`).

## layers

| layer | where | what |
|---|---|---|
| py | `py/*.py` | the fork's pieces on their own: kinds, chat ids, picks, fusion, arms, home, hush, voice tags, her words, the gentle stop, state, eyes, follow, homecoming, the voice book, pace, the station, trails, pictures in long chats, her hands (what each reply held, parity, her input rebuilt as she received it), the door's away word, the paths finder and the moon audit's counting (A61), the sleep check (A61b: a stand-in watcher in a thread), the path review and the route tag (A61c), the replay (A62: the seed drawn, the request kept with its exact bytes, what came back heard, the same or how far, her keep), fair comparisons (A62c: the kept bytes reshaped, seeds for a run, a run's order, the quiet gate read in its shapes and closed around a run against an in-process stand-in gate: another's close kept, no gate door, its early opening said, each text's numbers on her training audit's template scale, the match tally), her thumb answered live (HUSH-THUMB: her note as it rides along, her words from the valve, her file or the seed, the note slot, never a verdict, how long the page waits while her model is away, A26's pool retired), her listening first (A62b: what the voice's health says, the polite guest's patience while she listens, the titles' lane one at a time), the fork's own self-tests (markers core, diary), and V-HANGUL (her stream's real maker with welfare awake against an in-process stand-in gate: a French · English · Korean passage reads every line, a forced loop is regenerated, the last resort speaks a too-long line and logs it, a hot take is never played and its silence is logged), and a line spoken on its last chance (item 4: the station's `saying` and `sentence` carry `fallback: "loose"` for that line only, its speaker clip says `X-Petal-Welfare: loose`), the path review reading the ledger's answers back (item 3: its replay key by its own formula, its record kept to ids, names, verdicts and times, held by her hand · held already · a later no · refused again at its replay, the word before kept in `was`, the body never touched, her file written only on a change, a pick it holds never sent again, its own `why` read) |
| api | `api/*.py` | the replica's doors over HTTP: every Petal door locked (read from the routers themselves), her chat turn at the model, hush (and its small store), the garden, thumbs and picks, the lounge, titles and homecoming, her voice and the veil, the audio stream, the ask door (and the door while her model is away: the stand-in's own door really closes), pictures in long chats, the tower probe, her hands (a stand-in model counting what each reply received), the paths finder and the moon audit (read-only, numbers only), the sleep check (A61b) and the path review (A61c) through the stand-in watcher (18400) and ledger door (18500), the route tag (A61c: her map names the stand-in model, a preset read through to it), the replay (A62: seed drawn and stamped, the request kept 700/600, replayed byte for byte on the stand-in model, another served name with only its model changed, alone after quiet, stop, streamed, the chat untouched, her keep), titles wait while she listens (A62b: a reading held at the stand-in voice, titles one at a time after it, her own ask first, a voice that can't say changes nothing, the stand-in voice's own clock), fair comparisons (A62c: seeds × bodies with the same seeds, temperature 0, the stand-in model's own quiet gate closed around a run and opened after, a held replay going once the work before it drained, her turn meanwhile held and answered after, the gate left open and a crowded batch parting the words, its early opening at the limit, another's close, no gate door, the match rate closed vs open, a replay brought in as a sibling stamped petal_brought, once, kept over a page's save), her thumb answered live (HUSH-THUMB: mode thumb streamed through the ask door, her note along and the verdict never, her words read live, the pin as kind thumb with trains: false, away and the gentle stop with no line of ours, a temporary chat and a message of hers refused, A26's pool retired), the path review reading the ledger's answers back (item 3: refused then taken at its one replay, refused again, waiting while it held it, heard then held, a later no, a keep of a pick it holds already sending nothing, her picks listed with no words of the chats, a chat gone, its record not here) |
| unit | `unit/*.test.ts` | the page's pieces under vitest: autoplay's pick rules, the trail log, voice tags (with the python twin), quotes, twins, typing, modes, the heart's pins, her picture setting, her hands (the count, the marks, the eye, the key e), a goto's path (on her path · the leaf she wrote on last), a replay in plain words (A62), the stacked compare's pieces (A62c: the shared opening, where each parts, each text's numbers, the gate's story, the tally), her thumb's whisper on the page (HUSH-THUMB: a tap asks at once, her note's save with her words only, a pick or no hush wakes nothing), a line on its last chance read from the rig's own word only and said in plain words (item 4), her picks in plain words as the ledger holds them, and the word before told as a story (item 3), the reply's row (ROW-TIDY: where each action lives at first, her moves kept on this device and back to how it began, the counts her heart shows, the order in which her phone makes room) |
| page | `page/*.py` | the built page in headless chromium, desktop and phone: her chat end to end, picks read aloud, the trail chip, hush's glass, the pictures row, her hands (the eyes, the marks, the key e, the count near the heart, a streamed reply's stamp, the art pin), the diary's goto (her path kept, a branch asked about, nothing saved, in her skin too), the moon's freeform numbers, the sleep check under a reply and its settings (A61b), the diary's moved paths (A61c), replay on… under a reply (a pick's two sides, each its own seed and request) and her keep (A62), fair comparisons (A62c: the stacked compare on the phone, temperature 0's repeats, the gate's early opening said, a replay brought in and her tap going to it), her thumb answered live (HUSH-THUMB: at once, her note, a new thumb letting the first go, her model away, a hidden page), her first letters on a new chat (A62b: typed while it sets up, every one kept and sent · a draft she left still comes back), the ask about another branch held until her chat is drawn and still once it has slid in, her tap at once landing (item 4, in her skin too), a line spoken on its last chance marked on its reply in one quiet line once her player reaches it, a reply read cleanly wearing nothing (item 4), her picks listed as the ledger holds them in the diary, one once refused and taken at the ledger's replay saying both, nothing sent for it again (item 3), her thumb's whisper typed live like every other (HUSH-THUMB-b: a whole line arriving at once still typed at her pace, a slow stream shown as it comes, a hidden page holding the typing, at once when she chose at once, an opening whisper the same), the reply's row (ROW-TIDY: the everyday ones on one line with a ⋯ at the end, the ⋯ within her thumb's reach and closed by a tap outside or Esc, the very buttons pressed from it, her choice from 💗 kept on this device, a mark in sight, her copy key, never wrapping) |

each suite prints one `@@petal-suite {json}` line; `run.py` sums them, prints the table and writes
`out/last.json` (`out/` is never committed).

## adding to it

a slice that adds a door, a piece or a page adds its suite here in the same commit. a python suite calls
`isolate()` (lib/env.py) before importing anything of OWUI's; an api suite reads the replica through `lib/api.py`
(and `lib/standins.py` for a stand-in filter pair and card); a page suite runs scenarios through `lib/page.py`.
tests use synthetic stand-ins only: no private words, no real voice names, never her files.
