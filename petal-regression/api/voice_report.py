"""🧪 api · A-VOICE-REPORT (dec 22): her 🚩 says what went wrong with her voice: `kinds` ["intrusion"] · ["cut_short"] ·
both · ["other"] ride to the gate's flag door with the take (the page's index, else the sentence playing at her 🚩),
come back in the answer, and her diary page wears them as tags · unknown kinds are let go, "other" stands alone, a 🚩
that says nothing carries no kinds (the earbuds, the trail, an older page) · the stand-in gate keeps them as V is asked"""

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · her voice report')
A = Api()
GATE = f"http://127.0.0.1:{A.state['ports']['voice']}"


def incident(iid: str) -> dict:
    with urllib.request.urlopen(f'{GATE}/v1/petal/incidents/{iid}', timeout=15) as r:
        return json.loads(r.read())


parts = [{'text': 'The garden wakes in a slow pink light.', 'para_end': False},
         {'text': 'Every petal turns toward the window.', 'para_end': True}]
op = A.post('/api/v1/audio/petal-stream', {'parts': parts, 'voice': 'petal', 'meta': {'message_id': 'm-report'}})
tid, trace = (op.json or {}).get('id'), (op.json or {}).get('trace')
with urllib.request.urlopen(urllib.request.Request(f'{A.base}/api/v1/audio/petal-stream/{tid}'), timeout=120) as r:
    r.read()  # she heard it whole: the trace is done


def flag(**body):
    return A.post('/api/v1/audio/petal-stream/flag', {'trace': trace, 'message_id': 'm-report', 'via': 'button', **body})


both = flag(at_s=1.0, kinds=['cut_short', 'intrusion'])  # her first sentence plays from ~0.4 s
j = both.json or {}
S.true('report · both: lands at the voice', both.status == 200 and j.get('at') == 'voice' and j.get('incident'), both)
S.eq('report · both: kinds in her order, and the take playing then', (j.get('kinds'), j.get('take'), j.get('part')), (['intrusion', 'cut_short'], 0, 0))
inc = incident(j.get('incident') or 'none')
S.eq('report · the gate is told the kinds and the take', (inc.get('kinds'), inc.get('take')), (['intrusion', 'cut_short'], 0))
S.eq('report · her diary page wears them', inc.get('tags'), ['intrusion', 'cut short'])

one = flag(at_s=1.0, kinds=['other', 'intrusion', 'bogus'], take=1)
j1 = one.json or {}
S.eq('report · "other" beside a real kind is let go, an unknown one too · the page’s take wins', (j1.get('kinds'), j1.get('take')), (['intrusion'], 1))
S.eq('report · a new incident wears its own report', incident(j1.get('incident') or 'none').get('tags'), ['intrusion'])
late = flag(at_s=3.5, kinds=['cut_short'])
S.eq('report · her 🚩 in the second sentence: take 1', ((late.json or {}).get('take'), (late.json or {}).get('part')), (1, 1))

other = flag(kinds=['other'])
jo = other.json or {}
S.eq('report · other alone (no moment: no take)', (jo.get('kinds'), 'take' in jo), (['other'], False))
S.eq('report · …worn as "other"', incident(jo.get('incident') or 'none').get('tags'), ['other'])

plain = flag(at_s=1.0)
jp = plain.json or {}
S.eq('report · a 🚩 that says nothing carries no kinds (an older page, the earbuds)', ('kinds' in jp, 'kinds' in incident(jp.get('incident') or 'none')), (False, False))
junk = flag(at_s=1.0, kinds='intrusion')
S.eq('report · kinds are a list, else none', 'kinds' in (junk.json or {}), False)

sys.exit(S.done())
