"""🧪 page · the trail stays on its own words (A59b), desktop and phone

her prose read as Petal writes it (bold, italics and an emoji in every sentence): while it's written each word is its
own fade-in piece, and when the reply is done those pieces give way to plain text. a sentence held across that moment
used to be laid again under other words (the line before, half of itself): the lead stepped back a line, or crawled
along a road too short for her voice, until the next sentence. here every road has to lie under its own sentence, from
its first word to its last, the whole way (her reply finishing under it included), the lead never steps back inside a
sentence, and it glides between her clock's looks"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, rhythm, run  # noqa: E402
from trail_words import judge, redrawn, sample  # noqa: E402

S = Suite('page · the trail on its own words')
THREAD = "window.petalVoice ? window.petalVoice.thread : {state: 'none'}"


def verdict(j: dict, need_finish: bool) -> str:
    assert j['judged'] >= 60 and j['sentences'] >= 4, f"too little was read to judge: {j['judged']} looks, {j['sentences']} sentences"
    if need_finish:
        assert j['finishing']['writing'] and j['finishing']['written'], f"her reply didn't finish while she spoke: {j['finishing']}"
    assert not j['off'], f"{len(j['off'])} looks found the road under other words: {j['off'][:3]}"
    assert not j['back'], f"the lead stepped back inside a sentence: {j['back'][:4]}"
    glide = j['moving'] / max(1, j['moving'] + j['still'])
    assert glide >= 0.9, f"the lead sat still between looks while she spoke ({j['still']} still, {j['moving']} gliding)"
    return (f"{j['judged']} looks · {j['sentences']} sentences · written under her voice "
            f"{j['finishing']['writing']}/{j['finishing']['written']} · glide {glide:.2f}")


async def as_she_writes(p):
    # the reply is written slower than her voice reads it: it finishes while she's in the middle of it
    await p.send('[[rich]] [[pace=80]] read me my prose')
    await p.until(f"(t => t.state === 'playing' && t.part !== null && t.part >= 0)({THREAD})", 90, what='her voice')
    rows = await sample(p, 60, until=lambda r: r.get('state') == 'playing' and (r.get('part') or 0) >= 9 and r.get('fading') == 0)
    return verdict(judge(rows), need_finish=True) + f' · found again {await redrawn(p)}×'


SCENARIOS = [
    ('her prose as she writes: every road under its own sentence, the reply finishing under it', as_she_writes),
]

knobs(pace={'petal': 40}, rtf={'petal': 0.25})
rhythm(False)
try:
    run(S, SCENARIOS)
finally:
    knobs()
sys.exit(S.done())
