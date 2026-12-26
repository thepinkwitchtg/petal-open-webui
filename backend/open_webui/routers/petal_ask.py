"""
🌸🚪 petal ask — the door (A56): POST /api/v1/petal/ask · GET /api/v1/petal/ask/status (her, signed in)
the door's rules, its shapes and what it never keeps live in utils/petal_ask.py.
"""

import copy
import json
import logging
import time

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.requests import Request as StarletteRequest

from open_webui.utils import petal_ask as P
from open_webui.utils import petal_cloud  # ☁️ A-CLOUD · the door never asks a cloud
from open_webui.utils.auth import get_admin_user

log = logging.getLogger(__name__)
router = APIRouter()


def _no(e: 'P.Refused') -> JSONResponse:
    return JSONResponse(
        status_code=e.status,
        content={'detail': e.detail, 'code': e.code, 'ask': True},
        headers={'Retry-After': str(e.retry_after)} if e.retry_after else None,
    )


def _worker_request(app, who: str) -> StarletteRequest:
    """a request of its own: OWUI's model door names the caller (utils/headers.py: User-Agent <from>), nothing of the
    caller's own request rides along"""
    scope = {
        'type': 'http',
        'asgi': {'version': '3.0', 'spec_version': '2.0'},
        'method': 'POST',
        'path': '/api/v1/petal/ask',
        'raw_path': b'/api/v1/petal/ask',
        'query_string': b'',
        'headers': [],
        'client': ('127.0.0.1', 0),
        'server': ('127.0.0.1', 80),
        'scheme': 'http',
        'app': app,
    }
    request = StarletteRequest(scope)
    request.state.petal_caller = who
    return request


def _reason_of(body) -> str:
    """the model's own reason (vLLM / OWUI shapes), one line, never the request"""
    try:
        if isinstance(body, (bytes, bytearray)):
            body = body.decode('utf-8', 'replace')
        if isinstance(body, str):
            try:
                body = json.loads(body)
            except Exception:
                return ' '.join(body.split())[:300]
        if isinstance(body, dict):
            e = body.get('error', body.get('detail', body.get('message')))
            if isinstance(e, dict):
                e = e.get('message') or e.get('detail') or e
            return ' '.join(str(e).split())[:300]
        return type(body).__name__
    except Exception as x:
        return f'unreadable ({type(x).__name__})'


async def _turn(wreq, user, a: dict, model_id: str, model: dict, door: 'P.Door') -> tuple[dict, list]:
    """her turn, built the way a reply of hers is (main.chat_completion → process_chat_payload → petal_state, as the
    lounge's turn): her card's params under her own, her own system prompt, the filters a new chat of hers runs, the
    page's variables, her memory switch · nothing of a chat: no chat id, no message id, no session, no task ·
    → (form_data, the filters that ran)"""
    from open_webui.models.config import Config
    from open_webui.models.models import Models
    from open_webui.utils import petal_state
    from open_webui.utils.filter import get_sorted_filter_ids
    from open_webui.utils.middleware import process_chat_payload
    from open_webui.utils.misc import merge_model_params

    card = await Models.get_model_by_id(model_id)
    card_params = card.params.model_dump() if card and card.params else {}
    card_meta = card.meta.model_dump() if card and card.meta else {}
    ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}

    # the params, as main merges them: global defaults · her card · her settings (no chat of its own)
    defaults = copy.deepcopy(await Config.get('models.default_params', {}) or {})
    model_info_params = merge_model_params(defaults, card_params)
    model_info_params.pop('model_controls', None)
    request_params = {k: v for k, v in (ui.get('params') if isinstance(ui.get('params'), dict) else {}).items()
                      if v is not None and k not in ('model_controls', 'system')}
    params = merge_model_params(model_info_params, request_params)

    system = ui.get('system') if isinstance(ui.get('system'), str) and ui['system'].strip() else ''
    messages = ([{'role': 'system', 'content': system}] if system else []) + [dict(m) for m in a['messages']]
    filter_ids = [f for f in (card_meta.get('defaultFilterIds') or []) if isinstance(f, str)][:64]
    memory = ui.get('memory') if isinstance(ui.get('memory'), bool) else bool(await Config.get('memories.enable'))
    metadata = {
        'model_id': model_id,
        'tool_approval_resume': None,
        'user_id': user.id,
        'user_agent': a['from'],  # a caller, never her (petal_homecoming.hers: a Petal worker never brings her home)
        'client_ip': '127.0.0.1',
        'internal': False,
        'chat_id': None,  # no chat: nothing of OWUI's keeps this request
        'message_id': None,
        'user_message': None,
        'user_message_id': None,
        'assistant_message_id': None,
        'regeneration_message_id': None,
        'session_id': None,
        'petal_mode': None,
        'petal_turn': None,
        'petal_ask': {'from': a['from'], 'kind': a['kind'], **({'dry': True} if a['dry'] else {})},
        P.DOOR_KEY: door.id,
        'automation_id': None,
        'folder_id': None,
        'filter_ids': filter_ids,
        'tool_ids': None,
        'files': None,
        'features': {'memory': True} if memory else {},
        'variables': P.variables(user, ui),
        'chat_variables': {},
        'chat_context': {'messages': [m for m in messages if m.get('role') == 'system'], 'params': {}, 'chat_variables': {}},
        'model': model,
        'params': {
            'stream_delta_chunk_size': None,
            'reasoning_tags': None,
            'compact_token_threshold': None,
            'function_calling': params.get('function_calling') or 'native',
            'tool_approval_mode': None,
            'model_controls': {},
        },
    }
    ran: list = []
    try:
        ran = list(await get_sorted_filter_ids(wreq, model, filter_ids))
    except Exception:
        pass
    form_data = {'model': model_id, 'messages': messages, 'stream': False, 'params': params, 'metadata': metadata}
    wreq.state.metadata = metadata
    form_data, metadata, _events, _paused = await process_chat_payload(wreq, form_data, user, metadata, model)
    try:
        await petal_state.apply(wreq, form_data, user, metadata, model)
    except Exception as e:
        log.warning(f'🚪 petal ask: petal state skipped ({type(e).__name__})')  # her state never breaks an ask
    form_data['metadata'] = metadata
    wreq.state.metadata = metadata
    return form_data, ran


@router.post('/ask')
async def ask(request: Request):
    t0 = time.monotonic()
    try:
        P.knock(request.client.host if request.client else None, request.headers)
        size = request.headers.get('content-length')
        if size and size.isdigit() and int(size) > P.MAX_BODY:
            raise P.Refused(413, 'too-large', 'an ask is at most 1 MB')
        try:
            raw = await request.json()
        except Exception:
            raise P.Refused(400, 'bad-body', 'an ask is one json object')
        a = P.read_body(raw)
    except P.Refused as e:
        return _no(e)

    from open_webui.utils import petal_gentle_stop

    if petal_gentle_stop.read_stop() is not None:
        return _no(P.Refused(503, 'resting', 'Petal is tucked in for a moment (a gentle stop): ask again soon', 30))
    row = {'at': int(time.time()), 'from': a['from'], 'kind': a['kind'], 'dry': a['dry'], 'stream': a['stream']}
    try:
        P.take_turn(a['from'])
    except P.Refused as e:
        P.keep({**row, 'status': 'refused', 'code': e.code, 'counted': False})
        return _no(e)
    row['counted'] = True

    from open_webui.utils import petal_thanks as T
    from open_webui.utils.chat import generate_chat_completion

    def finish(status: str, **extra) -> None:
        P.keep({**row, 'status': status, 'ms': round((time.monotonic() - t0) * 1000), **extra})

    try:
        user = await P.her()
    except P.Refused as e:
        finish('refused', code=e.code)
        return _no(e)
    wreq = _worker_request(request.app, a['from'])
    models = await T._models(wreq, user)
    if a['model'] and a['model'] in models and not await petal_cloud.is_local(a['model'], models):
        finish('refused', code='cloud')  # ☁️ A-CLOUD · the door never asks a cloud
        return _no(P.Refused(403, 'cloud', 'this door asks Petal only: a cloud model never answers here'))
    if a['model']:
        model_id = await T._pick(wreq, models, a['model'], user)
        if model_id != a['model']:
            finish('refused', code='no-model')
            return _no(P.Refused(404, 'no-model', f"no model called {a['model'][:80]} here"))
    else:
        model_id = await T._pick(wreq, models, await P.newest_reply_model(user.id), user)
    models = dict(request.app.state.MODELS.items()) or models
    model = models.get(model_id) if model_id else None
    if not model:
        finish('refused', code='no-model')
        return _no(P.Refused(404, 'no-model', 'no model to ask'))
    row['model'] = model_id
    if a['dry'] and (model.get('pipe') or model.get('owned_by') == 'ollama'):
        finish('refused', code='dry-blind')
        return _no(P.Refused(409, 'dry-blind', "this model never reaches the model's door (a pipe or ollama): a dry ask can't show its request"))

    door = P.Door(a['from'], a['kind'], a['dry'], a['messages']).__enter__()
    try:
        try:
            form_data, ran = await _turn(wreq, user, a, model_id, model, door)
        except P.Refused as e:
            finish('refused', code=e.code)
            return _no(e)
        except Exception as e:
            log.warning(f'🚪 petal ask: her turn could not be built ({type(e).__name__}: {e})')
            finish('error', code='turn')
            return _no(P.Refused(502, 'turn', f'her turn could not be built · {type(e).__name__}'))
        form_data.pop('tools', None)  # an ask is words: no tool loop rides on it, nothing is acted on or kept
        form_data.pop('tool_choice', None)
        form_data['stream'] = a['stream'] and not a['dry']
        if form_data['stream']:
            form_data['stream_options'] = {'include_usage': True}
        form_data['chat_template_kwargs'] = {**(form_data.get('chat_template_kwargs') or {}), 'enable_thinking': a['think']}
        for k in ('max_tokens', 'temperature', 'seed'):
            if a[k] is not None:
                form_data[k] = a[k]
        home = await P.home_voice(model, (user.settings.ui if getattr(user, 'settings', None) else None) or {})
        try:
            res = await generate_chat_completion(wreq, form_data=form_data, user=user)
        except P.Dry as d:
            try:
                payload = json.loads(d.body)
            except ValueError:
                payload = {}
            ground = P.ground_sha12(payload, door.asks)
            finish('dry', ground=ground)
            return JSONResponse({'t': 'dry', 'messages': payload.get('messages'),
                                 'request': {k: v for k, v in payload.items() if k != 'messages'}, 'model': model_id,
                                 'ground_sha12': ground, 'filters': ran, 'from': a['from'], 'kind': a['kind']})
        except Exception as e:
            if P.away_of(e):  # 🌙 A59 · nobody there: no answer at all, said as away (503 + Retry-After), not a fault
                log.info(f'🚪 petal ask: her model is away ({type(e).__name__})')
                finish('away', code='away')
                return _no(P.Refused(503, 'away', 'her model is away: nothing answered at its door · ask again later',
                                     P.AWAY_RETRY_S))
            log.warning(f'🚪 petal ask: the model call failed ({type(e).__name__})')
            finish('error', code='model')
            return _no(P.Refused(502, 'model', f'the model call failed · {type(e).__name__}'))
        if a['dry']:  # never: the request always meets the door first (refused above when it can't)
            finish('error', code='dry-blind')
            return _no(P.Refused(409, 'dry-blind', 'this request never reached the model door'))
        sent = door.sent
    finally:
        door.__exit__(None, None, None)

    def ground() -> str | None:
        try:
            return P.ground_sha12(json.loads(sent), door.asks) if sent else None
        except ValueError:
            return None

    def done(text: str, usage, finish_reason) -> dict:
        return {'t': 'done', 'text': text.strip(), 'voices': P.voices(text, home), 'usage': usage, 'model': model_id,
                'ground_sha12': ground(), 'finish': finish_reason, 'ms': round((time.monotonic() - t0) * 1000),
                'filters': ran, 'from': a['from'], 'kind': a['kind']}

    def tokens(usage) -> dict:
        u = usage if isinstance(usage, dict) else {}
        return {'in': u.get('prompt_tokens'), 'out': u.get('completion_tokens')}

    if hasattr(res, 'body_iterator') and getattr(res, 'status_code', 200) < 400:

        async def lines():
            reading = P.Reading()
            it = res.body_iterator
            ended = False
            try:
                async for new in P.read_stream(it, reading):
                    yield P.event('line', text=reading.shown, delta=new)
                out = done(reading.shown, reading.usage, reading.finish)
                ended = True
                finish('answered', ground=out['ground_sha12'], **tokens(reading.usage))
                yield P.event('done', **out)
            except Exception as e:  # the stream broke mid-way: what she said so far is all there is
                if not ended:
                    ended = True
                    log.warning(f'🚪 petal ask: the stream broke ({type(e).__name__})')
                    finish('error', code='broke', ground=ground())
                    yield P.event('error', status=502, why=f'the stream broke mid-way · {type(e).__name__}')
            finally:
                await P.let_go(it)  # closing her stream closes its request (the GPU goes quiet)
                if not ended:  # the caller left before the end: its ask counted all the same
                    finish('gone', ground=ground())

        return StreamingResponse(lines(), media_type='application/x-ndjson',
                                 headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'})

    code, body = T._unwrap(res)
    if code in P.AWAY_STATUS:  # 🌙 A59 · the gateway in front of her model says it isn't there: away, before her turn
        log.info(f'🚪 petal ask: her model is away (its door answered {code})')
        finish('away', code='away', ground=ground())
        return _no(P.Refused(503, 'away', f'her model is away: its door answered {code} · ask again later',
                             P.retry_after_of(getattr(res, 'headers', None))))
    if code >= 400:
        why = _reason_of(body)
        finish('error', code='model', ground=ground())
        return _no(P.Refused(502, 'model', f'the model answered {code} · {why}'))
    try:
        choice = body['choices'][0]
        raw_text = (choice.get('message') or {}).get('content')
    except (KeyError, IndexError, TypeError, AttributeError):
        choice, raw_text = {}, None
    text = P.visible(raw_text if isinstance(raw_text, str) else '')
    out = done(text, body.get('usage'), (choice or {}).get('finish_reason'))
    finish('answered', ground=out['ground_sha12'], **tokens(body.get('usage')))
    if a['stream']:  # asked as a stream, answered whole (a pipe, a server that doesn't stream): one line, then done
        return StreamingResponse(iter([P.event('line', text=text, delta=text), P.event('done', **out)]),
                                 media_type='application/x-ndjson', headers={'Cache-Control': 'no-store'})
    return JSONResponse(out)


@router.get('/ask/status')
async def ask_status(user=Depends(get_admin_user)):
    """her view of the door: open or shut (and why), its key's fingerprint, the caps, how often each caller asked"""
    key, why = P.door_key()
    doc = P.settings()
    callers = doc.get('callers') if isinstance(doc.get('callers'), dict) else {}
    return {
        'door': 'open' if key else 'shut',
        'why': None if key else why,
        'fingerprint': P.fingerprint(key) if key else None,
        'caps': {**{k: P.caps_for('')[k] for k in P.CAPS}, 'callers': {w: P.caps_for(w) for w in callers if isinstance(w, str)}},
        'asked': P.counts(),
        'kinds': list(P.KINDS),
        'settings': 'Petal-App-Data/petal-open-webui/ask.json',
        'log': 'Petal-App-Data/petal-open-webui/ask/',
    }
