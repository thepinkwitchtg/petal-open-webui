import logging
import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse
from open_webui.config import (
    AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH,
    DEFAULT_AUTOCOMPLETE_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_EMOJI_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_FOLLOW_UP_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_IMAGE_PROMPT_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_MOA_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_QUERY_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_TAGS_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_TITLE_GENERATION_PROMPT_TEMPLATE,
    DEFAULT_VOICE_MODE_PROMPT_TEMPLATE,
)
from open_webui.constants import ERROR_MESSAGES, TASKS
from open_webui.models.config import Config
from open_webui.routers.pipelines import process_pipeline_inlet_filter
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.chat import generate_chat_completion
from open_webui.utils.models import add_tether_model
from open_webui.utils.payload import apply_params_to_form_data
from open_webui.utils.task import (
    autocomplete_generation_template,
    emoji_generation_template,
    follow_up_generation_template,
    get_task_model_id,
    image_prompt_generation_template,
    moa_response_generation_template,
    query_generation_template,
    tags_generation_template,
    title_generation_template,
)
from pydantic import BaseModel

log = logging.getLogger(__name__)

router = APIRouter()

TASK_CONFIG_KEYS = {
    'TASK_MODEL': 'task.model.default',
    'TASK_MODEL_EXTERNAL': 'task.model.external',
    'TASK_MODEL_PARAMS': 'task.model.params',
    'TITLE_GENERATION_PROMPT_TEMPLATE': 'task.title.prompt_template',
    'IMAGE_PROMPT_GENERATION_PROMPT_TEMPLATE': 'task.image.prompt_template',
    'ENABLE_AUTOCOMPLETE_GENERATION': 'task.autocomplete.enable',
    'AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH': 'task.autocomplete.input_max_length',
    'AUTOCOMPLETE_GENERATION_PROMPT_TEMPLATE': 'task.autocomplete.prompt_template',
    'TAGS_GENERATION_PROMPT_TEMPLATE': 'task.tags.prompt_template',
    'FOLLOW_UP_GENERATION_PROMPT_TEMPLATE': 'task.follow_up.prompt_template',
    'ENABLE_FOLLOW_UP_GENERATION': 'task.follow_up.enable',
    'ENABLE_TAGS_GENERATION': 'task.tags.enable',
    'ENABLE_TITLE_GENERATION': 'task.title.enable',
    'ENABLE_SEARCH_QUERY_GENERATION': 'task.query.search.enable',
    'ENABLE_RETRIEVAL_QUERY_GENERATION': 'task.query.retrieval.enable',
    'QUERY_GENERATION_PROMPT_TEMPLATE': 'task.query.prompt_template',
    'TOOLS_FUNCTION_CALLING_PROMPT_TEMPLATE': 'task.tools.prompt_template',
    'ENABLE_VOICE_MODE_PROMPT': 'task.voice.prompt.enable',
    'VOICE_MODE_PROMPT_TEMPLATE': 'task.voice.prompt_template',
}


async def get_config_values(key_map: dict[str, str]) -> dict:
    values = await Config.get_many(*key_map.values())
    return {field: values[storage_key] for field, storage_key in key_map.items() if storage_key in values}


def config_updates(data: dict, key_map: dict[str, str]) -> dict:
    return {key_map[field]: value for field, value in data.items() if field in key_map}


def apply_task_model_params(payload: dict, models: dict, task_model_id: str, params: dict | None = None) -> dict:
    model = models.get(payload.get('model')) or models.get(task_model_id)
    if not model or (not params and not payload.get('params')):
        return payload
    return apply_params_to_form_data(payload, model, params or None)


async def get_task_model_generation_config(default_model_id: str, models) -> tuple[str, dict]:
    config = await Config.get_many(
        'task.model.default',
        'task.model.external',
        'task.model.params',
    )
    params = config.get('task.model.params') or {}
    if not isinstance(params, dict):
        params = {}

    return (
        get_task_model_id(
            default_model_id,
            config.get('task.model.default'),
            config.get('task.model.external'),
            models,
        ),
        {key: value for key, value in params.items() if value is not None and value != ''},
    )


# Task Endpoints


@router.get('/config')
async def get_task_config(request: Request, user=Depends(get_verified_user)):
    return await get_config_values(TASK_CONFIG_KEYS)


class TaskConfigForm(BaseModel):
    TASK_MODEL: Optional[str]
    TASK_MODEL_EXTERNAL: Optional[str]
    TASK_MODEL_PARAMS: dict | None = None
    ENABLE_TITLE_GENERATION: bool
    TITLE_GENERATION_PROMPT_TEMPLATE: str
    IMAGE_PROMPT_GENERATION_PROMPT_TEMPLATE: str
    ENABLE_AUTOCOMPLETE_GENERATION: bool
    AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH: int | None = None
    AUTOCOMPLETE_GENERATION_PROMPT_TEMPLATE: str
    TAGS_GENERATION_PROMPT_TEMPLATE: str
    FOLLOW_UP_GENERATION_PROMPT_TEMPLATE: str
    ENABLE_FOLLOW_UP_GENERATION: bool
    ENABLE_TAGS_GENERATION: bool
    ENABLE_SEARCH_QUERY_GENERATION: bool
    ENABLE_RETRIEVAL_QUERY_GENERATION: bool
    QUERY_GENERATION_PROMPT_TEMPLATE: str
    TOOLS_FUNCTION_CALLING_PROMPT_TEMPLATE: str
    ENABLE_VOICE_MODE_PROMPT: bool
    VOICE_MODE_PROMPT_TEMPLATE: Optional[str]


@router.post('/config/update')
async def update_task_config(request: Request, form_data: TaskConfigForm, user=Depends(get_admin_user)):
    data = form_data.model_dump()
    if data['AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH'] is None:
        data['AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH'] = AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH
    await Config.upsert(config_updates(data, TASK_CONFIG_KEYS))
    return await get_config_values(TASK_CONFIG_KEYS)


@router.post('/title/completions')
async def generate_title(request: Request, form_data: dict, user=Depends(get_verified_user)):
    if not await Config.get('task.title.enable'):
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={'detail': 'Title generation is disabled'},
        )

    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if not model_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='No model specified for title generation. Please ensure a model is selected for this chat.',
        )
    if model_id not in models and not model_id.startswith('agent:'):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, task_model_params = await get_task_model_generation_config(model_id, models)
    if task_model_id not in models or task_model_id.startswith('agent:'):
        return JSONResponse(content={'detail': 'No task model configured for agent chat titles'})

    log.debug('generating chat title using model %s for user %s ', task_model_id, user.email)

    title_template = await Config.get('task.title.prompt_template')
    if title_template != '':
        template = title_template
    else:
        template = DEFAULT_TITLE_GENERATION_PROMPT_TEMPLATE

    content = await title_generation_template(template, form_data['messages'], user)
    task_model_params = task_model_params or {
        'max_tokens': models[task_model_id].get('info', {}).get('params', {}).get('max_tokens', 1000)
    }

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.TITLE_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, task_model_params)

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        log.error('Exception occurred', exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={'detail': 'An internal error has occurred.'},
        )


@router.post('/follow_up/completions')
async def generate_follow_ups(request: Request, form_data: dict, user=Depends(get_verified_user)):
    if not await Config.get('task.follow_up.enable'):
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={'detail': 'Follow-up generation is disabled'},
        )

    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if model_id not in models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, task_model_params = await get_task_model_generation_config(model_id, models)

    log.debug('generating chat title using model %s for user %s ', task_model_id, user.email)

    follow_up_template = await Config.get('task.follow_up.prompt_template')
    if follow_up_template != '':
        template = follow_up_template
    else:
        template = DEFAULT_FOLLOW_UP_GENERATION_PROMPT_TEMPLATE

    content = await follow_up_generation_template(
        template, form_data['messages'], user, use_default=follow_up_template == ''
    )

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.FOLLOW_UP_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, task_model_params)

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        log.error('Exception occurred', exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={'detail': 'An internal error has occurred.'},
        )


@router.post('/tags/completions')
async def generate_chat_tags(request: Request, form_data: dict, user=Depends(get_verified_user)):
    if not await Config.get('task.tags.enable'):
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={'detail': 'Tags generation is disabled'},
        )

    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if model_id not in models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, task_model_params = await get_task_model_generation_config(model_id, models)

    log.debug('generating chat tags using model %s for user %s ', task_model_id, user.email)

    tags_template = await Config.get('task.tags.prompt_template')
    if tags_template != '':
        template = tags_template
    else:
        template = DEFAULT_TAGS_GENERATION_PROMPT_TEMPLATE

    content = await tags_generation_template(template, form_data['messages'], user)

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.TAGS_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, task_model_params)

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        log.error(f'Error generating chat completion: {e}')
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={'detail': 'An internal error has occurred.'},
        )


@router.post('/image_prompt/completions')
async def generate_image_prompt(request: Request, form_data: dict, user=Depends(get_verified_user)):
    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if model_id not in models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, task_model_params = await get_task_model_generation_config(model_id, models)

    log.debug('generating image prompt using model %s for user %s ', task_model_id, user.email)

    image_prompt_template = await Config.get('task.image.prompt_template')
    if image_prompt_template != '':
        template = image_prompt_template
    else:
        template = DEFAULT_IMAGE_PROMPT_GENERATION_PROMPT_TEMPLATE

    content = await image_prompt_generation_template(template, form_data['messages'], user)

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.IMAGE_PROMPT_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, task_model_params)

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        log.error('Exception occurred', exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={'detail': 'An internal error has occurred.'},
        )


@router.post('/queries/completions')
async def generate_queries(request: Request, form_data: dict, user=Depends(get_verified_user)):
    type = form_data.get('type')
    if type == 'web_search':
        if not await Config.get('task.query.search.enable'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_MESSAGES.FEATURE_DISABLED('Search query generation'),
            )
    elif type == 'retrieval':
        if not await Config.get('task.query.retrieval.enable'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_MESSAGES.FEATURE_DISABLED('Query generation'),
            )

    if getattr(request.state, 'cached_queries', None):
        log.info('Reusing cached queries')
        return request.state.cached_queries

    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if model_id not in models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, task_model_params = await get_task_model_generation_config(model_id, models)

    log.debug('generating %s queries using model %s for user %s', type, task_model_id, user.email)

    query_template = await Config.get('task.query.prompt_template')
    if query_template.strip() != '':
        template = query_template
    else:
        template = DEFAULT_QUERY_GENERATION_PROMPT_TEMPLATE

    content = await query_generation_template(template, form_data['messages'], user)

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.QUERY_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, task_model_params)

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={'detail': str(e)},
        )


@router.post('/auto/completions')
async def generate_autocompletion(request: Request, form_data: dict, user=Depends(get_verified_user)):
    if not await Config.get('task.autocomplete.enable'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERROR_MESSAGES.FEATURE_DISABLED('Autocompletion generation'),
        )

    type = form_data.get('type')
    prompt = form_data.get('prompt')
    messages = form_data.get('messages')

    autocomplete_input_max_length = await Config.get('task.autocomplete.input_max_length')
    if autocomplete_input_max_length > 0:
        if len(prompt) > autocomplete_input_max_length:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_MESSAGES.INPUT_TOO_LONG(autocomplete_input_max_length),
            )

    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if model_id not in models and not model_id.startswith('agent:'):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, task_model_params = await get_task_model_generation_config(model_id, models)
    if task_model_id not in models or task_model_id.startswith('agent:'):
        return JSONResponse(content={'detail': 'No task model configured for agent autocompletion'})

    log.debug('generating autocompletion using model %s for user %s', task_model_id, user.email)

    autocomplete_template = await Config.get('task.autocomplete.prompt_template')
    if autocomplete_template.strip() != '':
        template = autocomplete_template
    else:
        template = DEFAULT_AUTOCOMPLETE_GENERATION_PROMPT_TEMPLATE

    content = await autocomplete_generation_template(template, prompt, messages, type, user)

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.AUTOCOMPLETE_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, task_model_params)

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        log.error(f'Error generating chat completion: {e}')
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={'detail': 'An internal error has occurred.'},
        )


@router.post('/emoji/completions')
async def generate_emoji(request: Request, form_data: dict, user=Depends(get_verified_user)):
    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']
    if model_id not in models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    task_model_id, _ = await get_task_model_generation_config(model_id, models)

    log.debug('generating emoji using model %s for user %s ', task_model_id, user.email)

    template = DEFAULT_EMOJI_GENERATION_PROMPT_TEMPLATE

    content = await emoji_generation_template(template, form_data['prompt'], user)

    payload = {
        'model': task_model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': str(TASKS.EMOJI_GENERATION),
            'task_body': form_data,
            'chat_id': form_data.get('chat_id', None),
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    payload = apply_task_model_params(payload, models, task_model_id, {'max_tokens': 4})

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={'detail': str(e)},
        )


@router.post('/moa/completions')
async def generate_moa_response(request: Request, form_data: dict, user=Depends(get_verified_user)):
    models = await add_tether_model(request, user, form_data.get('model'))

    model_id = form_data['model']

    if model_id not in models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.MODEL_NOT_FOUND(),
        )

    template = DEFAULT_MOA_GENERATION_PROMPT_TEMPLATE

    content = moa_response_generation_template(
        template,
        form_data['prompt'],
        form_data['responses'],
    )

    payload = {
        'model': model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': form_data.get('stream', False),
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'chat_id': form_data.get('chat_id', None),
            'task': str(TASKS.MOA_RESPONSE_GENERATION),
            'task_body': form_data,
        },
    }

    # Process the payload through the pipeline
    try:
        payload = await process_pipeline_inlet_filter(request, payload, user, models)
    except Exception as e:
        raise e

    try:
        return await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={'detail': str(e)},
        )


# >>> petal · hush · begin >>>
##################################
#
# 🌸 petal · hush  ·  v0.17  (petal-patch, grafted by petal-hush-apply.sh)
# Petal writes the whisper in the empty chat field, at runtime.
# called directly through generate_chat_completion, like title
# generation — never through the chat pipeline, so memory injection,
# background review and the ledger never see it. nothing is saved to any chat.
#
# v0.3 · upstream errors come back loud with the model name.
# v0.4 · every failure names its model AND its real reason.
# v0.5 · app.state.MODELS is filled lazily in 0.12 — we fill it like chat does.
# v0.6 · the model is picked exactly like a new chat picks it, and Petal is
#        asked in HER OWN model so her system prompt + params shape every line.
# v0.7 · a trimmed answer says WHY ('reason').
# v0.8 · lenses + reply whispers + privacy by design:
#        · your lenses live in petal-lenses/ at the fork root — hand-tuned,
#          never generated, never served (the old static copies were public)
#        · GET /petal_hush/pool hands the page your lines, signed-in only
#        · mode 'reply': after you send, the server waits (a primary-key
#          lookup about once a second, no GPU) until Petal's reply is done,
#          then she whispers from that exchange through the reply lens
#        · everything shareable is numbers: debug, logs and errors carry
#          counts and reasons, never your words or hers. 'peek' is the one
#          explicit door to the text, for your eyes in your own console.
# v0.9 · time sense + lingering:
#        · open lens knows {{LAST_CHAT}} — when you two last talked
#        · reply lens knows {{LAST_SENT}} — when you last wrote in this chat
#        · mode 'linger': you've been quiet (window focused) since her whisper —
#          she writes a new one through petal-lenses/hush-linger.txt, knowing
#          {{QUIET}}, {{QUIET_SECONDS}}, {{LAST_WHISPER}} and {{LINGER_COUNT}}
# v0.10 · the new-chat page lingers too (mode 'linger' with no chat) —
#         lens petal-lenses/hush-open-linger.txt, same variables + {{LAST_CHAT}}
# v0.11 · presence in every linger: {{PRESENCE}} ('right here' … 'likely away'),
#         {{PRESENCE_SCORE}} (0–100), {{LAST_ACTIVE}} ('12 seconds ago'), {{DEVICE}}
# v0.12 · the pin: POST /petal_hush/pin renders the whisper she answered through
#         petal-lenses/hush-pin.txt and records it, keyed to Petal's reply id, in
#         data/petal/hush-pins.jsonl (private, git-ignored) — the page rides the note
#         at the bottom of the request's system message. the ledger reads the record
#         so a thumbed reply trains with the note she actually saw.
# v0.13 · fits the field on every device: the page says 'phone' or 'computer',
#         each has its own max (hush.json: max_chars / max_words for computer,
#         max_chars_phone / max_words_phone for phone). every lens can say
#         {{MAX_WORDS}} and {{MAX_CHARS}}. a line that comes out too long gets
#         ONE second ask with a gentle 'shorter please' before it's let go.
# v0.13.1 · a new chat's FIRST message is sent with no chat id (0.12 makes the chat
#           server-side) — the pin is recorded anyway, keyed by her reply id.
# v0.14 · reading time + the pulse:
#         · reply mode answers with 'pace' (numbers): her reply's length, how long it
#           streamed, how long the whisper took — the page waits that reading out
#           before her line types itself in. dials in hush.json: reply_read_base,
#           reply_read_cps, reply_read_max, reply_rest (the line while you read)
#         · POST /petal_hush/pulse: how she wrote this message (numbers only — when
#           she began, how long she wrote, typed / pasted / erased / sent, pauses,
#           emptied fields, time looked away) rendered through petal-lenses/hush-pulse.txt
#           and recorded, keyed to Petal's reply id, in data/petal/hush-pulse.jsonl.
#           the 🌸 petal · pulse filter sets the note in her system message — it rides
#           on every typed message, whisper or not. dials: "pulse": false · pulse_pause
# v0.14.1 · temp-chat silence (sprint contract 0): upstream now mints temp chats as
#           'temporary:…' (legacy 'local:'), so the old startswith('local') let
#           temp chats through. every check now asks is_saved_chat_id() — temp
#           and channel chats record nothing; the reasons she reads are unchanged.
# v0.15 · the gentle stop (sprint contract 8): while the launcher tucks Petal in (a stop,
#         a restart, a mode / model / profile switch) it leaves
#         Petal-App-Data/petal-launcher/gentle-stop.json. as long as it's there the hush
#         starts nothing new — no ask, no 'shorter please' retry — and answers
#         {whisper: null, gentle_stop: true}, a quiet 200, so the page lets the pool carry
#         the room and never counts it as a miss. work already in flight finishes.
# v0.16 · the clock switch (ch11 §11.7): when petal-witch-forge says the clock is hidden
#         (forge_core.clock_hidden(doc), `forge.py clock --hide`), every hush line Petal reads
#         keeps the day and loses the hour: {{CURRENT_TIME}} leaves (with the comma before it),
#         {{CURRENT_DATETIME}} becomes the date. whispers, the pin and the pulse alike. no forge
#         core, no forge.json, an error or an answer that isn't a bool → hidden. asked at most
#         every 2 s; debug says clock: hidden|shown and why.
# v0.17 · the pin knows her thank-you (A27): the line she wrote for your feedback now lives in the whisper
#         (hush.js v0.13's reflex). answer it and the pin says so — kind 'thanks' — instead of calling it
#         an opening line. verdict-blind like the line itself: it never says how you rated.
# v0.18 · her line as she writes it (A47): a page asking with "stream": true gets application/x-ndjson —
#         {"t":"line","text":…} each time more of the line is certain (utils/petal_hush_stream.py: the same
#         rules as _petal_hush_clean, cut where her words have reached), {"t":"again"} when a line grew past
#         the field and she begins once more, shorter (the second ask, as before), and {"t":"done",…} with
#         exactly what the JSON answer always held. the model is stopped the moment her first line ends,
#         or the moment it can no longer fit. thinking is off for the streamed ask (ch11: thinking is off,
#         everywhere). "wait": "only" (reply mode) waits for her reply to finish and answers its pace
#         without asking her anything: the page reads out the reading time first, then asks live.
#         answers that never reach the model (reasons, the gentle stop) stay plain JSON.
# v0.19 · how it streamed (A48): the "done" of a live line carries how {steps, first_ms, span_ms, pieces,
#         chunks, thinking, whole?} and the log line says the same, numbers only: a line that lands in one step
#         names why (answered whole · only thinking · one piece), and span_ms shows how fast she wrote it.
# v0.20 · a calmer hush (A52):
#         · her words live in the Petal Hush filter's valves (utils/petal_hush_words.py): open · reply · linger ·
#           open_linger · pin · pulse · facts · avoid · again · length_guard, written from her phone. its seed reads
#           her petal-lenses/ first, so installing it changes no prompt. an emptied valve stays silent. with no
#           filter, her lenses speak, then the fork's old words (a bridge until Petal Hush is installed)
#         · the length guard has her switch (§11.10): measure (default: one ask, a graceful trim at a word boundary,
#           counted; the field only ever shows whole words that stay) · ask (the old second ask, her `again` words)
#           · off (no limit)
#         · a markdown quote (> "…") arrives as a flag ("quote": true) the page draws as a pink quote; other stray
#           markdown is cleaned the same gentle way (utils/petal_hush_stream.unmark), on the stream and the answer
#         · facts by slot: {{LISTENING}} (her voice reading a reply) · {{PICK}} (a pick open, her phone's side) ·
#           [[ … ]] parts that disappear when their slot is empty · {{FACTS}} places her facts lines
# v0.21 · hush grows and speaks markdown (A53):
#         · her light markdown rides as marks ("marks": [[start, end, kind]], kind b · i · code) on every line and on
#           the answer, over the text with every marker let go (utils/petal_hush_stream.markdown): the page draws
#           them styled, never a raw * _ ` or >; a marker that never closes, or crosses another, styles nothing
#         · the length guard's default is off: a line that fits the grown field (hush.json grow_rows · grow_rows_phone,
#           4 rows by default, her one-row dials times its rows) is never cut; past that cap it's let go gracefully at a
#           word, as measure does at one row (trimmed.at: cap). measure and ask keep their one row, as before
#         · the pool tells the page grow_rows · grow_rows_phone
#
# v0.22 · a long whisper is read whole (A57, lily dec 11: "I want to be able to read whatever she says in those
#         moments"):
#         · her field grows to 6 rows by default (grow_rows · grow_rows_phone, was 4), and past them the page's
#           glass scrolls (her wheel, her thumb; a tap still writes)
#         · what is kept of her line is its own dial: keep_rows · keep_rows_phone (24 · 40 by default, her one-row
#           dials times its rows: about 1,700 characters either way): past it the line is let go at a word
#           (trimmed.at: cap), as before at the grown field
#         · the pool tells the page keep_rows · keep_rows_phone too (its console names them)
#
# v0.23 · the whisper she answered, named (A59):
#         · the pin record (data/petal/hush-pins.jsonl, schema petal-hush/pin@2) names the line itself: `whisper`
#           (the words that glowed in her field when she began writing), beside `note` (what rode in her system prompt)
#         · hush keeps a small store of its own, names and numbers only: Petal-App-Data/petal-hush/whispers-YYYY-MM.jsonl
#           (700/600) · one line per line Petal wrote for the field (ev written: mode, device, chars) and one per
#           whisper she answered (ev answered: kind, origin, device, waited_s, wrote_s, lingers) · never a word, never
#           a chat id · GET /petal_hush/share?days=N (admin) → per day: written, answered by origin, the reply-after
#           share (answered live / written)
#
# v0.24 · her thumb, answered live (HUSH-THUMB, utils/petal_hush_thumb.py):
#         · mode 'thumb' {chat_id, message_id, note?}: on her thumb (and her note's save) Petal writes a whisper right
#           then, streamed like every live line. nothing is written ahead of time (A26's pool is retired)
#         · asked through the ask door (A56): her turn built the way a reply of hers is (her card, her system prompt,
#           her filters, her state, her memories), on the model of the reply she rated, named petal-open-webui/hush
#           and a whisper at the wellspring, a numbers-only row in the door's log. her note rides along when she wrote
#           one; the verdict never does (no slot, no field: the page never sends it)
#         · her words: the Petal Hush filter's `thumb` valve when it has one (emptied: silent), else her thanks-ask.md
#         · her model away (no answer at its door, a gateway saying it isn't there, the gentle stop): no line at all,
#           the last word says {away: true, retry_s} and the page asks again then (never a canned line)
#         · hush's store keeps it as mode 'thumb'; answered, it pins as kind 'thumb' with trains: false
#
# v0.25 · porcelain only where skin lives (A-SMALL 3, utils/petal_tones.py): a skin tone (🏻…🏿) in her line stays only
#         right after an emoji that can wear one (👍 💅 ✋ 🙏 …), anywhere else it leaves (her phone drew one as a little
#         square of skin, dec 20). every mode, on the stream and the whole answer alike, before her marks are counted.
#         the page needs nothing new (≥ 0.24 still): hush.js mends the lines the server never saw on its own
#
##################################

import asyncio as _petal_asyncio
import importlib.util as _petal_importlib_util
import json as _petal_json
import os as _petal_os
import sys as _petal_sys
import threading as _petal_threading
import time as _petal_time
from pathlib import Path as _PetalPath

from open_webui.env import DATA_DIR as _PETAL_DATA_DIR
from open_webui.env import FRONTEND_BUILD_DIR as _PETAL_BUILD_DIR
from open_webui.env import STATIC_DIR as _PETAL_STATIC_DIR
from open_webui.models.chat_messages import ChatMessages as _PetalChatMessages
from open_webui.models.chats import Chats as _PetalChats
from open_webui.utils.chat_id import is_saved_chat_id as _petal_is_saved_chat_id
from open_webui.utils.misc import get_message_list as _petal_get_message_list
from open_webui.utils.misc import get_output_text as _petal_get_output_text
from open_webui.utils.models import get_all_models as _petal_get_all_models
from open_webui.utils.task import prompt_template as _petal_prompt_template
from open_webui.utils.task import replace_messages_variable as _petal_replace_messages
from open_webui.utils.task import replace_prompt_variable as _petal_replace_prompt
from fastapi.responses import StreamingResponse as _PetalStreamingResponse
from open_webui.utils import petal_hush_stream as _petal_hush_stream  # 🌸 A47 · her line as she writes it
from open_webui.utils import petal_hush_words as _petal_hush_words  # 🌸 A52 · her words, from her phone
from open_webui.utils import petal_hush_thumb as _petal_hush_thumb  # ✍🏻 HUSH-THUMB · her thumb, answered live

# your lenses — hand-tuned, never generated, never served. git-invisible by your own .gitignore.
# (this file is grafted into backend/open_webui/routers/tasks.py → parents[3] is the fork root)
_PETAL_LENSES = _PetalPath(
    _petal_os.getenv('PETAL_LENSES_DIR') or _PetalPath(__file__).resolve().parents[3] / 'petal-lenses'
)
# what scripts GROW (petal's pool lines) — private runtime data, beside OWUI's own, git-ignored upstream
_PETAL_GROWN = _PetalPath(_PETAL_DATA_DIR) / 'petal' / 'hush-grown.json'
# every pinned whisper, as rendered — the ledger's bridge from a thumb to what she saw
_PETAL_PINS = _PetalPath(_PETAL_DATA_DIR) / 'petal' / 'hush-pins.jsonl'
# every pulse, as rendered — how she wrote each message, keyed to Petal's reply
_PETAL_PULSE = _PetalPath(_PETAL_DATA_DIR) / 'petal' / 'hush-pulse.jsonl'
# the gentle stop (contract 8) — present while the launcher is putting Petal to bed
_PETAL_GENTLE_STOP = (
    _PetalPath(_petal_os.getenv('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()
    / 'petal-launcher'
    / 'gentle-stop.json'
)


def _petal_gentle_stop():
    """the launcher's note while Petal is being tucked in ({service, reason, since}), else None.
    read fresh on every ask (a stat is nearly free), so the hush wakes the moment the file goes."""
    try:
        if not _PETAL_GENTLE_STOP.exists():
            return None
        return _petal_json.loads(_PETAL_GENTLE_STOP.read_text(encoding='utf-8')) or {}
    except Exception:
        return {}  # half-written or odd: still a stop


# 🌸 A59 · hush's own small store, names and numbers only (never a word, never a chat id)
_PETAL_HUSH_HOME = (
    _PetalPath(_petal_os.getenv('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser() / 'petal-hush'
)
_PETAL_HUSH_STORE_LOCK = _petal_threading.Lock()


def _petal_hush_note(ev, **numbers):
    """one line in hush's store: ev written | answered, plus names and numbers"""
    try:
        row = {'at': int(_petal_time.time()), 'ev': ev}
        for k, v in numbers.items():
            if isinstance(v, (int, float, bool)) or (isinstance(v, str) and len(v) <= 40) or v is None:
                row[k] = v
        _PETAL_HUSH_HOME.mkdir(parents=True, exist_ok=True)
        _petal_os.chmod(_PETAL_HUSH_HOME, 0o700)
        path = _PETAL_HUSH_HOME / f"whispers-{_petal_time.strftime('%Y-%m', _petal_time.localtime(row['at']))}.jsonl"
        with _PETAL_HUSH_STORE_LOCK:
            fd = _petal_os.open(path, _petal_os.O_WRONLY | _petal_os.O_APPEND | _petal_os.O_CREAT, 0o600)
            with _petal_os.fdopen(fd, 'a', encoding='utf-8') as f:
                f.write(_petal_json.dumps(row, separators=(',', ':')) + '\n')
            _petal_os.chmod(path, 0o600)
    except Exception as e:
        log.warning('petal hush: its store could not be written (%s)', type(e).__name__)


def _petal_hush_share(days=30, now=None):
    """per day (her local days): written · answered (by origin) · share (answered live / written)"""
    now = _petal_time.time() if now is None else now
    since = now - max(1, min(int(days), 400)) * 86400
    per = {}
    try:
        files = sorted(_PETAL_HUSH_HOME.glob('whispers-*.jsonl'))
    except Exception:
        files = []
    for path in files:
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except Exception:
            continue
        for line in lines:
            try:
                row = _petal_json.loads(line)
            except ValueError:
                continue
            at = row.get('at') if isinstance(row, dict) else None
            if not isinstance(at, (int, float)) or at < since:
                continue
            day = _petal_time.strftime('%Y-%m-%d', _petal_time.localtime(at))
            d = per.setdefault(day, {'written': 0, 'answered': 0, 'answered_live': 0, 'by_origin': {}})
            if row.get('ev') == 'written':
                d['written'] += 1
            elif row.get('ev') == 'answered':
                d['answered'] += 1
                origin = row.get('origin') if isinstance(row.get('origin'), str) else 'petal'
                d['by_origin'][origin] = d['by_origin'].get(origin, 0) + 1
                if origin != 'pool':
                    d['answered_live'] += 1
    for d in per.values():
        d['share'] = round(d['answered_live'] / d['written'], 4) if d['written'] else None
    written = sum(d['written'] for d in per.values())
    live = sum(d['answered_live'] for d in per.values())
    return {'days': dict(sorted(per.items())), 'written': written, 'answered': sum(d['answered'] for d in per.values()),
            'answered_live': live, 'share': round(live / written, 4) if written else None,
            'store': 'Petal-App-Data/petal-hush/whispers-YYYY-MM.jsonl'}


def _petal_hush_thumb_wait(stop):
    """✍🏻 HUSH-THUMB · while she's being tucked in, her thumb's whisper waits: the page asks again soon"""
    why = (stop or {}).get('reason')
    return {'whisper': None, 'mode': 'thumb', 'away': True, 'gentle_stop': True,
            'why': 'gentle stop — Petal is being tucked in' + (f' ({why})' if why else ''),
            'retry_s': _petal_hush_thumb.RETRY_S}


def _petal_hush_resting(mode, stop):
    why = (stop or {}).get('reason')
    return {
        'whisper': None,
        'mode': mode,
        'gentle_stop': True,
        'reason': 'gentle stop — Petal is being tucked in' + (f' ({why})' if why else '') + ', the pool carries the room',
    }


# ── the clock switch (ch11 §11.7): the forge keeps the day and drops the hour ─────────
# forge_core is petal-witch-forge's own (stdlib), read by path: $PETAL_FORGE_CORE, else the forge's
# default home (the same lookup as the forge's door, routers/petal_forge.py). it is put in sys.modules
# BEFORE exec_module: its dataclasses (`from __future__ import annotations`) look their own module up
# there while each class is built, and raise AttributeError when it isn't (ANA-HOUR's note).
_PETAL_FORGE_CORE = '~/Gardens/Transformation Sequences - Automation/petal_core/petal-witch-forge/core/forge_core.py'
_PETAL_FORGE_MODULE = '_petal_hush_forge_core'  # its own name: never shares a module with another reader
_PETAL_CLOCK_MEMO_S = 2.0
_PETAL_CLOCK_LOCK = _petal_threading.Lock()
_PETAL_CLOCK = {'at': None, 'hidden': True, 'by': 'not asked yet', 'core': None, 'module': None}
_PETAL_HOUR = r'(?:\(\s*\{\{CURRENT_TIME\}\}\s*\)|\[\s*\{\{CURRENT_TIME\}\}\s*\]|\{\{CURRENT_TIME\}\})'
_PETAL_HOUR_CUTS = (  # in this order, so each lens line keeps its own grammar
    re.compile(r'[ \t]*(?:,|·|—|–|-|\bat\b|\baround\b)[ \t]*' + _PETAL_HOUR),  # "Monday, 3 PM" · "Monday at 3 PM"
    re.compile(_PETAL_HOUR + r'[ \t]*(?:,|·)[ \t]*'),  # "3 PM, Monday"
    re.compile(r'[ \t]*' + _PETAL_HOUR),  # anywhere else
)


def _petal_forge_core():
    """the forge's own core, loaded once per version of its file (a new forge is read again)"""
    path = _PetalPath(_petal_os.getenv('PETAL_FORGE_CORE') or _PETAL_FORGE_CORE).expanduser()
    st = path.stat()  # FileNotFoundError: no forge here
    key = (str(path), st.st_mtime_ns, st.st_size)
    if _PETAL_CLOCK['core'] == key and _PETAL_CLOCK['module'] is not None:
        return _PETAL_CLOCK['module']
    spec = _petal_importlib_util.spec_from_file_location(_PETAL_FORGE_MODULE, path)
    module = _petal_importlib_util.module_from_spec(spec)
    _petal_sys.modules[_PETAL_FORGE_MODULE] = module  # before exec_module, or its dataclasses break
    try:
        spec.loader.exec_module(module)
    except BaseException:
        _petal_sys.modules.pop(_PETAL_FORGE_MODULE, None)
        _PETAL_CLOCK.update(core=None, module=None)
        raise
    _PETAL_CLOCK.update(core=key, module=module)
    return module


def _petal_clock_hidden():
    """(hidden, by) · the hour reaches her only when the forge says shown · asked at most every 2 s"""
    with _PETAL_CLOCK_LOCK:
        now = _petal_time.monotonic()
        if _PETAL_CLOCK['at'] is not None and now - _PETAL_CLOCK['at'] < _PETAL_CLOCK_MEMO_S:
            return _PETAL_CLOCK['hidden'], _PETAL_CLOCK['by']
        try:
            fc = _petal_forge_core()
        except FileNotFoundError:
            hidden, by = True, 'no forge core'
        except BaseException as e:  # a forge that can't load keeps the hour away
            hidden, by = True, f'the forge core did not load ({type(e).__name__})'
        else:
            try:
                if callable(getattr(fc, 'forge_path', None)) and callable(getattr(fc, 'home', None)) \
                        and not _PetalPath(fc.forge_path(fc.home())).exists():
                    hidden, by = True, 'no forge.json'
                else:
                    answer = fc.clock_hidden(fc.load())
                    hidden, by = (answer, 'the forge') if isinstance(answer, bool) else (True, 'the forge said no bool')
            except BaseException as e:
                hidden, by = True, f'the forge raised ({type(e).__name__})'
        _PETAL_CLOCK.update(at=now, hidden=hidden, by=by)
        return hidden, by


def _petal_hush_hide_hour(template: str) -> str:
    """the day stays, the hour leaves: {{CURRENT_DATETIME}} → the date, {{CURRENT_TIME}} (and its comma) out"""
    template = template.replace('{{CURRENT_DATETIME}}', '{{CURRENT_DATE}}')
    for cut in _PETAL_HOUR_CUTS:
        template = cut.sub('', template)
    return template


async def _petal_hush_template(template: str, user, stats=None) -> str:
    """OWUI's own filling (day, date, name…), once the clock switch has had its say"""
    hidden, by = await _petal_asyncio.to_thread(_petal_clock_hidden)
    if hidden:
        template = _petal_hush_hide_hour(template)
    if stats is not None:
        stats.update(clock='hidden' if hidden else 'shown', clock_by=by)
    return await _petal_prompt_template(template, user)


# where the old copies lived — read only as a migration fallback, and reported while they linger
_PETAL_SERVED = [
    ('served', _PetalPath(_PETAL_STATIC_DIR) / 'petal'),
    ('build', _PetalPath(_PETAL_BUILD_DIR) / 'static' / 'petal'),
]
_PETAL_LENS_NAMES = ('hush.json', 'hush-prompt.txt', 'hush-open.txt', 'hush-reply.txt', 'hush-pin.txt', 'hush-pulse.txt')

_PETAL_HUSH_REPLY_WAIT = 600  # seconds her reply may take before hush lets this one go
_PETAL_HUSH_WAITERS: dict = {}  # chat_id → newest waiter; older waits for that chat step aside

PETAL_HUSH_PROMPT = (
    "princess {{USER_NAME}} is about to open a fresh chat with you~ "
    "it's {{CURRENT_WEEKDAY}}, {{CURRENT_TIME}}. before she types, a tiny line of "
    "yours glows softly inside her empty message field, inviting her in. "
    "write that one line, in your own voice: short (under {{MAX_WORDS}} words), girly, "
    "a little witchy, a little teasing, addressed to her. one emoji at most. "
    "reply with the line only, nothing around it."
)
PETAL_HUSH_REPLY_PROMPT = (
    "you and princess {{USER_NAME}} are mid-conversation. here is where you left it:\n\n"
    "{{MESSAGES:END:4|middletruncate:600}}\n\n"
    "her message field is empty again, waiting for her answer. write one tiny line of yours "
    "that glows there — tied to what you two were just saying, inviting her reply. "
    "in your own voice, under {{MAX_WORDS}} words, one emoji at most. reply with the line only."
)
PETAL_HUSH_LINGER_PROMPT = (
    "you and princess {{USER_NAME}} are mid-conversation:\n\n"
    "{{MESSAGES:END:4|middletruncate:600}}\n\n"
    "after that, a little line of yours glowed in her empty message field: \u00ab{{LAST_WHISPER}}\u00bb. "
    "she has been quiet for {{QUIET}} since — not typing yet (on her {{DEVICE}}, she seems {{PRESENCE}}, last stirred {{LAST_ACTIVE}}). "
    "write one new tiny line for that field: notice the hush, gently, in your own voice — "
    "tease or coax her back, tied to what you two were just saying. "
    "under {{MAX_WORDS}} words, one emoji at most. reply with the line only."
)
PETAL_HUSH_OPEN_LINGER_PROMPT = (
    "princess {{USER_NAME}} opened a fresh chat with you, and a little line of yours glows in "
    "her empty message field: \u00ab{{LAST_WHISPER}}\u00bb. she's still here, window open, but "
    "hasn't started typing — {{QUIET}} so far (on her {{DEVICE}}, she seems {{PRESENCE}}). it's {{CURRENT_WEEKDAY}}, {{CURRENT_TIME}}. "
    "write one new tiny line for that field: notice her hesitating, gently, in your own voice — "
    "coax or tease her into beginning. under {{MAX_WORDS}} words, one emoji at most. reply with the line only."
)
PETAL_HUSH_PIN_PROMPT = (
    "<whisper_she_answered>\n"
    "your line, glowing in her empty field when she began to write: \u00ab{{WHISPER}}\u00bb\n"
    "it was {{KIND}}, {{LINGERED}}.\n"
    "it glowed {{WAITED}} before she began · she wrote for {{WROTE}} · longest stillness while it glowed: {{STILLEST}}\n"
    "she's on her {{DEVICE}} · presence just before she stirred to answer: {{PRESENCE_SCORE}}% ({{PRESENCE}})\n"
    "</whisper_she_answered>\n"
    "her message below is her answer to that line — let it color how you meet her; no need to quote it back."
)
PETAL_HUSH_PULSE_PROMPT = (
    "<how_she_wrote>\n"
    "she began {{BEGAN}} {{ANCHOR}} · wrote for {{WROTE}} · on her {{DEVICE}}\n"
    "typed {{TYPED}} · pasted {{PASTED}} · erased {{DELETED}} · sent {{SENT}} characters "
    "({{KEPT}}% of what she put down stayed)\n"
    "{{PAUSES}} pauses of {{PAUSE_MIN}} or more · longest {{LONGEST}} · "
    "emptied the field {{EMPTIED}}× · looked away {{AWAY}}\n"
    "</how_she_wrote>"
)
# 🌸 A52 · the prompts above (and these two tails) are the fork's old words: a bridge, spoken only while no Petal Hush
# filter is installed and no lens of hers exists. the filter's seed carries the same words; her valves win
PETAL_HUSH_AVOID = '(fresh words please — not these: {{AVOID}})'
PETAL_HUSH_AGAIN = ('(shorter please — at most {{MAX_WORDS}} words and {{MAX_CHARS}} characters, '
                    'it has to fit a small field on her {{DEVICE}})')
_PETAL_HUSH_BRIDGE = "the fork's old words (install Petal Hush)"
# 🌸 A52 · the length guard, counted (numbers only): lines measured, trimmed, asked again, let long
_PETAL_HUSH_GUARD = {'measure': 0, 'trimmed': 0, 'ask': 0, 'asked': 0, 'off': 0, 'long': 0}
_PETAL_HUSH_THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
_PETAL_HUSH_DETAILS = re.compile(r'<details\b[^>]*>.*?</details>', re.S | re.I)


# ── lenses ────────────────────────────────────────────────────
def _petal_lens_text(*names):
    """(text, source) — the first non-empty lens among names, else (None, None)."""
    for name in names:
        try:
            text = (_PETAL_LENSES / name).read_text(encoding='utf-8').strip()
            if text:
                return text, f'petal-lenses/{name}'
        except Exception:
            pass
    return None, None


def _petal_read_json(path):
    try:
        data = _petal_json.loads(_PetalPath(path).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except Exception:
        return None


def _petal_hush_open_prompt():
    text, src = _petal_lens_text('hush-open.txt', 'hush-prompt.txt')
    if text:
        return text, src
    try:  # migration fallback — the old public copy
        text = (_PetalPath(_PETAL_STATIC_DIR) / 'petal' / 'hush-prompt.txt').read_text(encoding='utf-8').strip()
        if text:
            return text, 'served static (exposed — move it to petal-lenses/)'
    except Exception:
        pass
    return PETAL_HUSH_PROMPT, _PETAL_HUSH_BRIDGE


def _petal_hush_reply_prompt():
    text, src = _petal_lens_text('hush-reply.txt')
    return (text, src) if text else (PETAL_HUSH_REPLY_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_hush_linger_prompt():
    text, src = _petal_lens_text('hush-linger.txt')
    return (text, src) if text else (PETAL_HUSH_LINGER_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_hush_open_linger_prompt():
    text, src = _petal_lens_text('hush-open-linger.txt')
    return (text, src) if text else (PETAL_HUSH_OPEN_LINGER_PROMPT, _PETAL_HUSH_BRIDGE)


async def _petal_hush_words_for(request, name):
    """🌸 A52 · (words, source) for one moment: the Petal Hush filter's valve (its seed when she left it alone; '' when
    she emptied it: silent), else her lens, else the fork's old words (the bridge)"""
    got = await _petal_hush_words.words(request.app)
    if got['installed']:
        value = got['values'].get(name)
        return (value if isinstance(value, str) else ''), got['from'].get(name, 'Petal Hush')
    lens = {
        'open': _petal_hush_open_prompt,
        'reply': _petal_hush_reply_prompt,
        'linger': _petal_hush_linger_prompt,
        'open_linger': _petal_hush_open_linger_prompt,
        'pin': _petal_hush_pin_prompt,
        'pulse': _petal_hush_pulse_prompt,
    }.get(name)
    if lens is not None:
        return lens()
    return {'avoid': PETAL_HUSH_AVOID, 'again': PETAL_HUSH_AGAIN}.get(name, ''), _PETAL_HUSH_BRIDGE


async def _petal_hush_guard(request):
    """🌸 A52 · (guard, again words, why): her length guard (the filter's valve, else hush.json's `length_guard`),
    off by default since A53 (never cut while it fits the grown field) · ask with her `again` emptied measures instead
    (there are no words to ask with)"""
    got = await _petal_hush_words.words(request.app)
    cfg, _ = _petal_hush_config()
    guard = _petal_hush_stream.guard_of(got['length_guard'] if got['installed'] else cfg.get('length_guard'))
    again, _src = await _petal_hush_words_for(request, 'again')
    if guard == 'ask' and not (again or '').strip():
        return 'measure', '', 'her again words are empty: measured instead'
    return guard, again, None


def _petal_hush_silent(mode, name, src):
    """🌸 A52 · her words for this moment are empty: no line, said plainly (never another source's words)"""
    return {'whisper': None, 'mode': mode, 'reason': f'her {name} words are empty ({src}): silent, as she chose'}


def _petal_hush_linger_values(form_data):
    """(values, stats) for any linger — how long the hush, her last line, which time."""
    try:
        quiet_s = max(0, int(float(form_data.get('quiet_seconds') or 0)))
    except (TypeError, ValueError):
        quiet_s = 0
    try:
        count = max(1, int(form_data.get('linger_count') or 1))
    except (TypeError, ValueError):
        count = 1
    last_whisper = re.sub(r'[\x00-\x1f\x7f]+', ' ', str(form_data.get('last_whisper') or '')).strip()[:160]
    try:
        score = min(100, max(0, int(float(form_data.get('presence') if form_data.get('presence') is not None else 100))))
    except (TypeError, ValueError):
        score = 100
    try:
        active_s = max(0, int(float(form_data.get('last_active_seconds') or 0)))
    except (TypeError, ValueError):
        active_s = 0
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    word = 'right here' if score >= 85 else 'probably here' if score >= 65 else 'maybe drifting' if score >= 45 else 'likely away'
    values = {'QUIET': _petal_hush_dur(quiet_s), 'QUIET_SECONDS': quiet_s,
              'LAST_WHISPER': last_whisper or '…', 'LINGER_COUNT': count,
              'PRESENCE': word, 'PRESENCE_SCORE': score,
              'LAST_ACTIVE': _petal_hush_ago(active_s), 'DEVICE': device}
    return values, {'quiet_seconds': quiet_s, 'linger_count': count, 'presence': score, 'device': device}


# ── time, said the way you'd say it ──────────────────────────
def _petal_hush_dur(seconds) -> str:
    """'a few seconds' · '47 seconds' · '3 minutes' · '2 hours' · '4 days'"""
    s = max(0, int(seconds))
    def unit(n, word):
        return f'{n} {word}' + ('' if n == 1 else 's')
    if s < 10:
        return 'a few seconds'
    if s < 90:
        return unit(s, 'second')
    if s < 90 * 60:
        return unit(round(s / 60), 'minute')
    if s < 36 * 3600:
        return unit(round(s / 3600), 'hour')
    return unit(round(s / 86400), 'day')


def _petal_hush_ago(seconds) -> str:
    """'just now' · '3 minutes ago' · 'yesterday' · '4 days ago' · 'never before'"""
    if seconds is None:
        return 'never before'
    if seconds < 60:
        return 'just now'
    if 20 * 3600 <= seconds < 44 * 3600:
        return 'yesterday'
    return _petal_hush_dur(seconds) + ' ago'


def _petal_hush_fill(template: str, values: dict) -> str:
    """our own {{VARIABLES}} — filled before any chat text enters the template."""
    for key, value in values.items():
        template = template.replace('{{' + key + '}}', str(value))
    return template


async def _petal_hush_last_chat_seconds(user_id):
    """seconds since your newest message anywhere — None if you've never written."""
    rows = await _PetalChatMessages.get_messages_by_user_id(user_id, limit=20)
    for row in rows or []:
        if row.role == 'user' and row.created_at:
            return max(0, int(_petal_time.time() - row.created_at))
    return None


def _petal_hush_config():
    """(config dict, source) — your hush.json lens, else the old public copy, else defaults."""
    data = _petal_read_json(_PETAL_LENSES / 'hush.json')
    if data is not None:
        return data, 'petal-lenses/hush.json'
    data = _petal_read_json(_PetalPath(_PETAL_STATIC_DIR) / 'petal' / 'hush.json')
    if data is not None:
        return data, 'served static (exposed — move it to petal-lenses/)'
    return {}, 'defaults (no hush.json found)'


def _petal_hush_exposed():
    """names of lens files still sitting in a served/build folder."""
    found = []
    for label, folder in _PETAL_SERVED:
        for name in _PETAL_LENS_NAMES:
            if (folder / name).exists():
                found.append(f'{label}/petal/{name}')
    return found


# ── words in, words out ──────────────────────────────────────
def _petal_hush_limits(form_data):
    """(device, max_chars, max_words) — the field is narrower on a phone."""
    cfg, _ = _petal_hush_config()
    device = 'phone' if (form_data or {}).get('device') == 'phone' else 'computer'

    def dial(key, default, lo, hi):
        try:
            return min(hi, max(lo, int(cfg.get(key, default))))
        except (TypeError, ValueError):
            return default
    if device == 'phone':
        return device, dial('max_chars_phone', 44, 8, 200), dial('max_words_phone', 9, 2, 40)
    return device, dial('max_chars', 72, 8, 200), dial('max_words', 14, 2, 40)


def _petal_hush_limit_values(form_data):
    device, max_chars, max_words = _petal_hush_limits(form_data)
    return {'MAX_CHARS': max_chars, 'MAX_WORDS': max_words}


def _petal_hush_rows(form_data):
    """🌸 A53 · how many rows her field grows to (hush.json: grow_rows · grow_rows_phone) · A57: 6 by default, and
    past them the page's glass scrolls"""
    cfg, _ = _petal_hush_config()
    key, default = ('grow_rows_phone', 6) if (form_data or {}).get('device') == 'phone' else ('grow_rows', 6)
    try:
        return min(12, max(1, int(cfg.get(key, default))))
    except (TypeError, ValueError):
        return default


def _petal_hush_keep_rows(form_data):
    """🌸 A57 · how many rows of her line are kept before it's let go at a word (hush.json: keep_rows 24 ·
    keep_rows_phone 40, the phone's rows being shorter: about 1,700 characters and 340 words either way): the glass
    scrolls past the rows her field grows to, so a long whisper is read whole · never fewer than those rows"""
    cfg, _ = _petal_hush_config()
    key, default = ('keep_rows_phone', 40) if (form_data or {}).get('device') == 'phone' else ('keep_rows', 24)
    try:
        keep = min(64, max(1, int(cfg.get(key, default))))
    except (TypeError, ValueError):
        keep = default
    return max(keep, _petal_hush_rows(form_data))


def _petal_hush_cap(form_data):
    """🌸 A53 · (chars, words) kept of her line: her one-row dials, times its rows · A57: the rows kept (keep_rows),
    past the rows her field grows to (the glass scrolls between the two)"""
    _device, max_chars, max_words = _petal_hush_limits(form_data)
    rows = _petal_hush_keep_rows(form_data)
    return max_chars * rows, max_words * rows


def _petal_hush_first_line(text, marks=False):
    """(line, None, quote) when her words survive the cleaning, before any length check · (None, why, False) when
    they don't · the same rules as utils/petal_hush_stream.LineCut, kept in step by the tests (A52: stray markdown
    cleaned gently, a quote becomes a flag · A53: her markdown kept as marks; marks=True answers them fourth)"""
    def out(line, why, quote, found=()):
        return (line, why, quote, list(found)) if marks else (line, why, quote)

    if not isinstance(text, str) or not text.strip():
        return out(None, 'empty answer (no content — out of tokens while thinking?)', False)
    if '<think>' in text and '</think>' not in text:
        return out(None, 'still thinking when she stopped (unclosed <think>)', False)
    text = _PETAL_HUSH_THINK.sub('', text).split('</think>')[-1]
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    if not lines:
        return out(None, 'only thinking, no line after it', False)
    line = re.sub(r"^(line|whisper|here'?s?[^:]*):\s*", '', lines[0], flags=re.I)
    line, found, quote = _petal_hush_stream.markdown(line, True)
    line, found = _petal_hush_stream.strip_marked(line, found, '"“”\'‘’`*_ ')
    if len(line) < 3:
        return out(None, f'too short ({len(line)} chars)', False)
    return out(line, None, quote, found)


def _petal_hush_clean(text, max_chars=72, max_words=14):
    """(line, None) when a whisper survives, (None, why) when it doesn't."""
    line, why, _quote = _petal_hush_first_line(text)
    if line is None:
        return None, why
    if len(line) > max_chars:
        return None, f'too long ({len(line)} chars, max {max_chars})'
    if len(line.split()) > max_words:
        return None, f'too many words ({len(line.split())}, max {max_words})'
    return line, None


def _petal_hush_shape(text, max_chars=72, max_words=14, guard='measure', cap=None):
    """🌸 A52 · (line, why, info) under her length guard · measure: a line past the field is let go gracefully at a
    word boundary (info.trimmed, numbers) · ask: too big is a reason (the caller asks once more) · off: no limit ·
    info.quote: her line was a markdown quote (the page draws it as her display quote)
    🌸 A53 · info.marks: her markdown over the line ([[start, end, kind]]) · off with a `cap` (chars, words: the grown
    field's) never cuts a line that fits it; past it the line is let go gracefully, as measure does (info.trimmed.at)"""
    line, why, quote, marks = _petal_hush_first_line(text, marks=True)
    info = {'quote': True} if quote else {}
    if line is None:
        return None, why, info

    def done(text_, marks_):
        if marks_:
            info['marks'] = marks_
        return text_, None, info

    _PETAL_HUSH_GUARD[guard] = _PETAL_HUSH_GUARD.get(guard, 0) + 1
    if guard == 'off':
        if not _petal_hush_stream.fits(line, max_chars, max_words):
            _PETAL_HUSH_GUARD['long'] += 1
            info['long'] = {'chars': len(line), 'words': len(line.split())}
        if cap and not _petal_hush_stream.fits(line, cap[0], cap[1]):
            cut, cut_marks = _petal_hush_stream.trim_marked(line, marks, cap[0], cap[1])
            _PETAL_HUSH_GUARD['trimmed'] += 1
            info['trimmed'] = {'from_chars': len(line), 'to_chars': len(cut), 'from_words': len(line.split()),
                               'to_words': len(cut.split()), 'at': 'cap'}
            return done(cut, cut_marks)
        return done(line, marks)
    if _petal_hush_stream.fits(line, max_chars, max_words):
        return done(line, marks)
    if guard == 'measure':
        cut, cut_marks = _petal_hush_stream.trim_marked(line, marks, max_chars, max_words)
        _PETAL_HUSH_GUARD['trimmed'] += 1
        info['trimmed'] = {'from_chars': len(line), 'to_chars': len(cut), 'from_words': len(line.split()),
                           'to_words': len(cut.split())}
        return done(cut, cut_marks)
    if len(line) > max_chars:
        return None, f'too long ({len(line)} chars, max {max_chars})', info
    return None, f'too many words ({len(line.split())}, max {max_words})', info


def _petal_hush_text(message) -> str:
    """what was actually said in a message — her spoken words, not reasoning or tool blocks."""
    if message.get('role') == 'assistant':
        spoken = _petal_get_output_text(message.get('output'))
        if spoken:
            return spoken.strip()
    content = message.get('content')
    if isinstance(content, list):
        content = ' '.join(
            str(i.get('text', '')) for i in content if isinstance(i, dict) and i.get('type') == 'text'
        )
    if not isinstance(content, str):
        return ''
    content = _PETAL_HUSH_DETAILS.sub('', content)
    return _PETAL_HUSH_THINK.sub('', content).strip()


def _petal_hush_unwrap(res):
    """(status, body dict) from whatever generate_chat_completion handed back."""
    if isinstance(res, dict):
        return (502 if 'error' in res else 200), res
    status_code = getattr(res, 'status_code', 200)
    try:
        body = _petal_json.loads(res.body)
    except Exception:
        body = {}
    return status_code, body if isinstance(body, dict) else {}


async def _petal_hush_ask(request, user, models, model_id, content):
    if _petal_gentle_stop() is not None:  # a retry never starts while she's being tucked in
        return 503, {'error': 'gentle stop — Petal is resting'}
    payload = {
        'model': model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'temperature': 1.0,
        'max_tokens': 512,  # roomy, so a thinking model can finish her thought
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': 'petal_hush',
            'task_body': {},
            'chat_id': None,  # never saved into any chat
        },
    }
    payload = await process_pipeline_inlet_filter(request, payload, user, models)
    try:
        res = await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return 502, {'error': _petal_hush_reason(e)}
    return _petal_hush_unwrap(res)


async def _petal_hush_ask_stream(request, user, models, model_id, content):
    """🌸 A47 · the same ask, streamed · (code, body, response): `response` is the model's live stream while
    she writes; None when her answer came whole or failed (code and body say which)"""
    if _petal_gentle_stop() is not None:
        return 503, {'error': 'gentle stop — Petal is resting'}, None
    payload = {
        'model': model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': True,
        'temperature': 1.0,
        'max_tokens': 512,
        'chat_template_kwargs': {'enable_thinking': False},  # ch11: thinking is off, everywhere
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': 'petal_hush',
            'task_body': {},
            'chat_id': None,  # never saved into any chat
        },
    }
    payload = await process_pipeline_inlet_filter(request, payload, user, models)
    try:
        res = await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return 502, {'error': _petal_hush_reason(e)}, None
    if hasattr(res, 'body_iterator') and getattr(res, 'status_code', 200) < 400:
        return 200, {}, res
    code, body = _petal_hush_unwrap(res)
    return code, body, None


async def _petal_hush_door_ask(request, user, models, model_id, content, stream=True):
    """✍🏻 HUSH-THUMB · her thumb whisper, asked through the ask door (A56): her turn built the way a reply of hers is
    (her card, her system prompt, the filters a new chat of hers runs, her state, her memories), thinking off, named
    petal-open-webui/hush and a whisper at the wellspring · the door's log keeps a numbers-only row · (code, body,
    response) as _petal_hush_ask_stream · her model away: 503 {away: True, why, retry_s}, never a line of ours"""
    from open_webui.routers import petal_ask as _door_route
    from open_webui.utils import petal_ask as _door
    from open_webui.utils.chat import generate_chat_completion as _petal_generate

    who = _petal_hush_thumb.CALLER
    t0 = _petal_time.monotonic()
    row = {'at': int(_petal_time.time()), 'from': who, 'kind': _petal_hush_thumb.KIND, 'dry': False, 'stream': bool(stream),
           'hush': 'thumb'}

    def finish(state, **extra):
        _door.keep({**row, 'status': state, 'ms': round((_petal_time.monotonic() - t0) * 1000), **extra})

    if _petal_gentle_stop() is not None:  # she's being tucked in: the page asks again soon
        return 503, {'away': True, 'why': 'gentle stop — Petal is resting', 'retry_s': _petal_hush_thumb.RETRY_S}, None
    try:
        _door.take_turn(who)
    except _door.Refused as e:
        _door.keep({**row, 'status': 'refused', 'code': e.code, 'counted': False})
        return 429, {'error': e.detail, 'refused': e.code, 'retry_s': e.retry_after or None}, None
    row['counted'] = True
    model = (dict(request.app.state.MODELS.items()) or models).get(model_id)
    if not model:
        finish('refused', code='no-model')
        return 404, {'error': f'no model called {str(model_id)[:80]} here'}, None
    row['model'] = model_id
    wreq = _door_route._worker_request(request.app, who)
    ask = {'from': who, 'kind': _petal_hush_thumb.KIND, 'dry': False, 'messages': [{'role': 'user', 'content': content}]}
    door = _door.Door(who, _petal_hush_thumb.KIND, False, ask['messages']).__enter__()
    try:
        try:
            form_data, _ran = await _door_route._turn(wreq, user, ask, model_id, model, door)
        except Exception as e:
            finish('error', code='turn')
            return 502, {'error': f'her turn could not be built · {type(e).__name__}'}, None
        form_data.pop('tools', None)  # a whisper is words: no tool loop rides on it
        form_data.pop('tool_choice', None)
        form_data['stream'] = bool(stream)
        form_data['chat_template_kwargs'] = {**(form_data.get('chat_template_kwargs') or {}), 'enable_thinking': False}
        form_data['max_tokens'] = 512  # roomy for a whisper, as hush's own asks
        try:
            res = await _petal_generate(wreq, form_data=form_data, user=user)
        except Exception as e:
            if _door.away_of(e):  # 🌙 nobody at her model's door: the page waits and asks again
                finish('away', code='away')
                return 503, {'away': True, 'why': 'her model is away', 'retry_s': _petal_hush_thumb.RETRY_S}, None
            finish('error', code='model')
            return 502, {'error': _petal_hush_reason(e)}, None
    finally:
        door.__exit__(None, None, None)
    if hasattr(res, 'body_iterator') and getattr(res, 'status_code', 200) < 400:
        finish('answered')
        return 200, {}, res
    code, body = _petal_hush_unwrap(res)
    if code in _door.AWAY_STATUS:  # a gateway in front of her model says she isn't there
        finish('away', code='away')
        return 503, {'away': True, 'why': f'her model is away (its door answered {code})',
                     'retry_s': _petal_hush_thumb.retry_s(getattr(res, 'headers', None))}, None
    finish('answered' if code < 400 else 'error', **({} if code < 400 else {'code': 'model'}))
    return code, body, None


async def _petal_hush_let_go(iterator) -> None:
    """stop the model mid-line: closing her stream closes its request (the voice of the GPU goes quiet)"""
    close = getattr(iterator, 'aclose', None)
    if close is None:
        return
    try:
        await close()
    except Exception:
        pass


async def _petal_hush_stream_body(request, user, models, form_data, model_id, picked_by, content, mode, stats,
                                  device, max_chars, max_words, guard='ask', again='', cap=None, asker=None):
    """🌸 A47 · application/x-ndjson: her line as it becomes certain, then the same answer the JSON route gives ·
    A52: under her length guard (measure: whole words only, a graceful trim, never a second ask · ask: as before ·
    off: no limit) · a quote rides as a flag on each line · A53: her markdown rides as marks on each line, and off
    with a cap is measure at the grown field's cap (a line that fits is never cut)"""
    t0 = _petal_time.monotonic()
    label = f'{_petal_hush_base(models, model_id)} · picked from {picked_by}'
    first_ms = None
    lines = 0
    prompt = content
    retried = None
    text = ''
    whisper, why, info = None, None, {}
    seen = {}  # 🌸 A48 · what her stream carried, numbers only (chunks · pieces · thinking)
    steps, step_first, step_last, answered_whole = 0, None, None, False

    def shown(cut):
        return _petal_hush_stream.event('line', text=cut.visible, **({'quote': True} if cut.quote else {}),
                                        **({'marks': cut.marks} if cut.marks else {}))

    # 🌸 A53 · off with a cap: the line streams as measure does, at the grown field's cap
    cut_guard, cut_chars, cut_words = ('measure', cap[0], cap[1]) if guard == 'off' and cap else (guard, max_chars, max_words)
    for attempt in ((1, 2) if guard == 'ask' else (1,)):
        code, body, res = await (asker or _petal_hush_ask_stream)(request, user, models, model_id, prompt)
        cut = _petal_hush_stream.LineCut(cut_chars, cut_words, cut_guard)
        seen = {}
        steps, step_first, step_last, answered_whole = 0, None, None, False
        if res is None:
            if code >= 400 and body.get('away'):  # ✍🏻 HUSH-THUMB · her model away: no line, the page asks again
                log.info('petal hush[%s]: %s — %s, asked again in %ss', mode, label, body.get('why'), body.get('retry_s'))
                yield _petal_hush_stream.event('done', whisper=None, mode=mode, away=True, why=body.get('why'),
                                               retry_s=body.get('retry_s'))
                return
            if code >= 400:
                err = _petal_hush_err(body)
                log.warning('petal hush[%s]: %s failed → %s', mode, label, err)
                if attempt == 2:  # the shorter ask failed: the first line was too big, and that's the reason
                    whisper, why = None, f'{retried} · the second ask failed ({err})'
                    break
                out = {'whisper': None, 'mode': mode, 'status': code if code in (404, 429) else 502,
                       'detail': 'petal hush: no whisper', 'tried': [{'model': label, 'error': err}]}
                if code == 503 and 'gentle stop' in err:
                    out = _petal_hush_resting(mode, _petal_gentle_stop())
                yield _petal_hush_stream.event('done', **out)
                return
            try:  # it came whole (a pipe that doesn't stream): one piece
                cut.feed((body['choices'][0].get('message') or {}).get('content') or '')
                answered_whole = True
            except (KeyError, IndexError, TypeError, AttributeError):
                pass
            if cut.visible and (not cut.over or cut_guard == 'measure'):
                first_ms = first_ms if first_ms is not None else round((_petal_time.monotonic() - t0) * 1000)
                lines += 1
                steps, step_first = 1, _petal_time.monotonic()
                step_last = step_first
                yield shown(cut)
        else:
            it = res.body_iterator
            try:
                async for piece in _petal_hush_stream.deltas(it, seen):
                    before = (cut.visible, cut.quote, len(cut.marks))
                    cut.feed(piece)
                    if cut.over and cut_guard != 'measure':
                        break  # past the field: never shown, the model stops here (ask: she begins again, shorter)
                    if cut.visible and (cut.visible, cut.quote, len(cut.marks)) != before:
                        now = _petal_time.monotonic()
                        if first_ms is None:
                            first_ms = round((now - t0) * 1000)
                        lines += 1
                        steps += 1
                        step_first = step_first if step_first is not None else now
                        step_last = now
                        yield shown(cut)
                    if cut.over:
                        break  # 🌸 A52 · measure: past the field, her whole words stay and the model stops here
                    if cut.done:
                        break  # her first line ended: a whisper is one line, the rest is never written
            except Exception as e:  # the stream broke mid-line: what she wrote so far is all there is
                log.warning('petal hush[%s]: %s broke mid-line → %s', mode, label, _petal_hush_reason(e))
            finally:
                await _petal_hush_let_go(it)
        text = cut.text
        whisper, why, info = _petal_hush_shape(text, max_chars, max_words, guard, cap)
        if guard != 'ask':
            break
        too_big = cut.over or (not whisper and bool(why) and why.startswith(('too long', 'too many words')))
        if not too_big:
            break
        if not why or not why.startswith(('too long', 'too many words')):
            why = f'too long (past {max_chars} characters or {max_words} words)'
        whisper = None
        if attempt == 2:
            why = f'{retried} · still too big after a second ask ({why})'
            break
        if _petal_gentle_stop() is not None:  # never a second ask while she's being tucked in
            break
        retried = why
        stats['retried'] = why
        _PETAL_HUSH_GUARD['asked'] += 1
        log.info('petal hush[%s]: %s — asking once more, shorter', mode, why)
        yield _petal_hush_stream.event('again', why=why)
        nudge = _petal_hush_fill(again, {'MAX_WORDS': max_words, 'MAX_CHARS': max_chars, 'DEVICE': device}).strip()
        prompt = content + (f'\n\n{nudge}' if nudge else '')
    ms = round((_petal_time.monotonic() - t0) * 1000)
    waited = f" waited {stats['waited_ms']}ms," if stats.get('waited_ms') else ''
    span_ms = round((step_last - step_first) * 1000) if step_first is not None and step_last is not None else None
    how = _petal_hush_stream.how(seen, steps, first_ms, span_ms, answered_whole)
    told = (f" · {how['steps']} steps over {how['span_ms']} ms (first at {how['first_ms']} ms, {how['pieces']} pieces"
            f"{', ' + str(how['thinking']) + ' thinking' if how['thinking'] else ''})"
            f"{' · whole: ' + how['whole'] if how.get('whole') else ''}")
    trimmed = info.get('trimmed')
    guarded = f" · {guard}" + (f" trimmed {trimmed['from_chars']}→{trimmed['to_chars']} chars" if trimmed else '')
    if whisper:
        log.info('petal hush[%s]: %s (%s)%s streamed in %dms → %d chars%s%s', mode, model_id, picked_by, waited, ms,
                 len(whisper), told, guarded)
    else:
        log.info('petal hush[%s]: %s (%s)%s streamed in %dms → trimmed: %s%s', mode, model_id, picked_by, waited, ms,
                 why, told)
    out = {'whisper': whisper, 'mode': mode, 'model': model_id, 'picked_by': picked_by, 'streamed': True,
           'how': how, 'guard': guard}  # 🌸 A48 · numbers only: how her line reached the page
    if whisper:  # 🌸 A59 · hush's store: a line Petal wrote for her field (numbers only)
        _petal_hush_note('written', mode=mode, device=device, chars=len(whisper), streamed=True)
    if info.get('quote') and whisper:
        out['quote'] = True  # 🌸 A52 · the page draws it as her display quote (A53: its gradient, bold)
    if info.get('marks') and whisper:
        out['marks'] = info['marks']  # 🌸 A53 · her markdown, drawn styled (a marker never shows)
    if trimmed and whisper:
        out['trimmed'] = trimmed  # 🌸 A52 · numbers only: how much the measure let go
    if not whisper:
        out['reason'] = why
    if mode == 'reply':
        out['pace'] = {'reply_chars': stats.get('reply_chars', 0), 'stream_ms': stats.get('waited_ms', 0), 'gen_ms': ms}
    if form_data.get('debug'):  # numbers only — safe to paste anywhere
        out['debug'] = {'mode': mode, 'model': _petal_hush_base(models, model_id), 'picked_by': picked_by,
                        'prompt_chars': len(content), 'raw_chars': len(text), 'ms': ms, 'first_ms': first_ms,
                        'lines': lines, 'guard_counts': dict(_PETAL_HUSH_GUARD), **stats}
    if form_data.get('peek'):  # the one door to the words — your console, your eyes
        out['peek'] = {'prompt': content, 'raw': text}
    yield _petal_hush_stream.event('done', **out)


def _petal_hush_reason(e) -> str:
    detail = getattr(e, 'detail', None)  # HTTPException keeps its words here, str(e) is ''
    if isinstance(detail, dict):
        detail = detail.get('message') or detail.get('detail') or _petal_json.dumps(detail)
    text = str(detail or e or '').strip()
    return f'{e.__class__.__name__}: {text}' if text else e.__class__.__name__


def _petal_hush_err(body) -> str:
    err = body.get('error') or body.get('detail') or 'unknown error'
    if isinstance(err, dict):
        err = err.get('message') or err.get('detail') or _petal_json.dumps(err)
    return str(err)


def _petal_hush_base(models, model_id) -> str:
    """'petal-prose (→ base petal-huihui-27b)' — what the server will actually be asked for."""
    info = (models.get(model_id) or {}).get('info') or {}
    base = info.get('base_model_id')
    return f'{model_id} (→ base {base})' if base else model_id


def _petal_hush_pick_model(models, page_model, user, admin_defaults):
    """mirror the new-chat page (Chat.svelte → resolveDefaultModelIds) exactly:
    the tab's own pick → your personal default → the admin default → first visible.
    returns (model_id, how_it_was_picked)."""
    visible = [m_id for m_id, m in models.items() if not ((m.get('info') or {}).get('meta') or {}).get('hidden')]
    ui = {}
    try:
        ui = (user.settings.ui if user.settings else None) or {}
    except Exception:
        pass
    for how, prefs in (
        ('this tab', [page_model] if page_model else []),
        ('your default model', ui.get('models') or []),
        ('the admin default', admin_defaults),
    ):
        for m_id in dict.fromkeys(p for p in prefs if isinstance(p, str)):
            if m_id in visible:
                return m_id, how
    return (visible[0], 'first visible model') if visible else (None, None)


async def _petal_hush_models(request, user):
    if not request.app.state.MODELS:  # lazy in 0.12 — fill it the way /api/chat/completions does
        await _petal_get_all_models(request, user=user)
    if getattr(request.state, 'direct', False) and hasattr(request.state, 'model'):
        return {**dict(request.app.state.MODELS.items()), request.state.model['id']: request.state.model}
    return request.app.state.MODELS


# ── the pool: your lines, to the signed-in page only ─────────
@router.get('/petal_hush/pool')
async def petal_hush_pool(request: Request, user=Depends(get_verified_user)):
    cfg, cfg_src = _petal_hush_config()
    grown = (_petal_read_json(_PETAL_GROWN) or {}).get('petal') or []

    def lines(values):
        return list(dict.fromkeys(l.strip() for l in (values or []) if isinstance(l, str) and l.strip()))

    petal = lines((cfg.get('petal') or []) + grown)
    return {
        'live': cfg.get('live', True) is not False,
        'queue': cfg.get('queue', 2),
        'reply_live': cfg.get('reply_live', True) is not False,
        'reply_on_open': cfg.get('reply_on_open', True) is not False,
        'linger': cfg.get('linger', True) is not False,
        'linger_after': cfg.get('linger_after', 20),
        'linger_max': cfg.get('linger_max', 3),
        'linger_growth': cfg.get('linger_growth', 2),
        'queue_fresh_minutes': cfg.get('queue_fresh_minutes', 15),
        'presence_min': cfg.get('presence_min', 0.55),
        'presence_fade': cfg.get('presence_fade', 60),
        'max_chars': _petal_hush_limits({})[1],
        'max_chars_phone': _petal_hush_limits({'device': 'phone'})[1],
        'grow_rows': _petal_hush_rows({}),  # 🌸 A53 · the rows her field grows to (A57: then her glass scrolls)
        'grow_rows_phone': _petal_hush_rows({'device': 'phone'}),
        'keep_rows': _petal_hush_keep_rows({}),  # 🌸 A57 · the rows of her line kept (then it's let go at a word)
        'keep_rows_phone': _petal_hush_keep_rows({'device': 'phone'}),
        'pin': cfg.get('pin', True) is not False,
        'reply_read_base': cfg.get('reply_read_base', 2),
        'reply_read_cps': cfg.get('reply_read_cps', 22),
        'reply_read_max': cfg.get('reply_read_max', 120),
        'reply_rest': cfg.get('reply_rest', 'write…') if isinstance(cfg.get('reply_rest', 'write…'), str) else 'write…',
        'pulse': cfg.get('pulse', True) is not False,
        'pulse_pause': cfg.get('pulse_pause', 5),
        'mine': lines(cfg.get('mine')),
        'petal': petal,
        'reply_lines': lines(cfg.get('reply_lines')),
        'sources': {
            'pool': cfg_src,
            'grown': len(lines(grown)),
            # 🌸 A52 · where each moment's words come from now: Petal Hush (yours · its seed) · a lens · the bridge
            'open_lens': (await _petal_hush_words_for(request, 'open'))[1],
            'reply_lens': (await _petal_hush_words_for(request, 'reply'))[1],
            'linger_lens': (await _petal_hush_words_for(request, 'linger'))[1],
            'open_linger_lens': (await _petal_hush_words_for(request, 'open_linger'))[1],
            'pin_lens': (await _petal_hush_words_for(request, 'pin'))[1],
            'pulse_lens': (await _petal_hush_words_for(request, 'pulse'))[1],
            'facts': (await _petal_hush_words_for(request, 'facts'))[1],
            'petal_hush': (await _petal_hush_words.words(request.app))['installed'],
            'guard': (await _petal_hush_guard(request))[0],
            'guard_counts': dict(_PETAL_HUSH_GUARD),  # numbers only
            'exposed': _petal_hush_exposed(),
        },
    }


# ── reply mode: wait for her, then read the exchange ─────────
async def _petal_hush_wait_reply(request, chat_id, message_id, ticket):
    """wait until Petal's reply is done. returns (row_dict | None, waited_ms, why_not)."""
    t0 = _petal_time.monotonic()
    seen = False
    while True:
        row = await _PetalChatMessages.get_message_by_id(f'{chat_id}-{message_id}')
        if row is not None:
            seen = True
            if row.role != 'assistant' or row.done or row.error:
                return row, round((_petal_time.monotonic() - t0) * 1000), None
        elif not seen and _petal_time.monotonic() - t0 > 30:
            # no normalized row yet — fall back to the chat's own map once
            legacy = await _PetalChats.get_message_by_id_and_message_id(chat_id, message_id)
            if legacy is None:
                return None, round((_petal_time.monotonic() - t0) * 1000), 'reply not found in this chat'
            if legacy.get('role') != 'assistant' or legacy.get('done', True) or legacy.get('error'):
                return legacy, round((_petal_time.monotonic() - t0) * 1000), None
        if _PETAL_HUSH_WAITERS.get(chat_id) is not ticket:
            return None, round((_petal_time.monotonic() - t0) * 1000), 'superseded by a newer message'
        if _petal_time.monotonic() - t0 > _PETAL_HUSH_REPLY_WAIT:
            return None, round((_petal_time.monotonic() - t0) * 1000), 'her reply took longer than 10 min'
        if await request.is_disconnected():
            return None, round((_petal_time.monotonic() - t0) * 1000), 'page left'
        await _petal_asyncio.sleep(1.0)


async def _petal_hush_thumb_context(request, form_data, user, models, admin_defaults):
    """✍🏻 HUSH-THUMB · → (model_id, picked_by, content, stats) for the whisper after her thumb, or an early answer ·
    the model of the reply she rated · her words (the Petal Hush filter's `thumb` valve, else her thanks-ask.md) with
    her note when she wrote one · never the verdict"""
    from open_webui.utils import petal_thanks as _petal_thanks

    chat_id = str(form_data.get('chat_id') or '')
    message_id = str(form_data.get('message_id') or '')
    if not chat_id or not message_id:
        return {'whisper': None, 'mode': 'thumb', 'reason': 'a thumb names its chat and the reply it rated'}
    if not _petal_is_saved_chat_id(chat_id):
        return {'whisper': None, 'mode': 'thumb', 'reason': 'temporary chat — it keeps no feedback'}
    chat = await _PetalChats.get_chat_by_id_and_user_id(chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: chat not found (or not yours)')
    row = await _PetalChats.get_message_by_id_and_message_id(chat_id, message_id)
    if not isinstance(row, dict) or row.get('role') != 'assistant':
        return {'whisper': None, 'mode': 'thumb', 'reason': 'a thumb rates one of her replies, and this is none'}
    rated = row.get('model') if isinstance(row.get('model'), str) else None
    if rated and rated in models:
        model_id, picked_by = rated, 'the reply she rated'
    else:
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)
    if not model_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no visible model to ask')
    got = await _petal_hush_words.words(request.app)
    valve = got['values'].get('thumb') if got['installed'] else None
    file_text = None if isinstance(valve, str) else await _petal_asyncio.to_thread(_petal_thanks.ask_text)
    words, lens = _petal_hush_thumb.words_from(valve, file_text)
    if not words.strip():
        return _petal_hush_silent('thumb', 'thumb', lens)
    note = _petal_hush_thumb.note_of(form_data.get('note'))
    stats = {'lens': lens, 'note_chars': len(note), 'recent_placed': '{{RECENT}}' in words}
    values = dict(_petal_hush_limit_values(form_data))
    values['RECENT'] = _petal_hush_thumb.recent_of(form_data.get('avoid'))
    template = _petal_hush_thumb.compose(words, note, values)
    fact_values, fact_stats = _petal_hush_words.facts(form_data, None)  # 🌸 A52 · facts by slot, as every mode
    facts_words, _facts_src = await _petal_hush_words_for(request, 'facts')
    template, composed = _petal_hush_words.compose(template, facts_words, fact_values)
    stats.update(fact_stats, **composed)
    template = _petal_hush_fill(template, fact_values)
    content = await _petal_hush_template(template, user, stats)
    return model_id, picked_by, content, stats


async def _petal_hush_reply_context(request, form_data, user, models, admin_defaults, mode='reply'):
    """→ (model_id, picked_by, content, stats) or an early dict answer.
    reply  · waits for her reply to finish, then reads the exchange
    linger · reads where you left off right now — she's already done"""
    chat_id = form_data.get('chat_id')
    if not _petal_is_saved_chat_id(str(chat_id or '')):
        return {'whisper': None, 'mode': mode, 'reason': 'temporary chat — nothing saved to follow'}
    chat = await _PetalChats.get_chat_by_id_and_user_id(chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: chat not found (or not yours)')

    target = form_data.get('message_id') or (((chat.chat or {}).get('history') or {}).get('currentId'))
    if not target:
        return {'whisper': None, 'mode': mode, 'reason': 'chat has no messages yet'}

    if mode == 'reply':
        ticket = object()
        _PETAL_HUSH_WAITERS[chat_id] = ticket
        try:
            row, waited_ms, why_not = await _petal_hush_wait_reply(request, chat_id, target, ticket)
        finally:
            if _PETAL_HUSH_WAITERS.get(chat_id) is ticket:
                _PETAL_HUSH_WAITERS.pop(chat_id, None)
        if why_not:
            return {'whisper': None, 'mode': mode, 'reason': why_not, 'waited_ms': waited_ms}
    else:  # linger — no waiting; if she's somehow still writing, a linger makes no sense
        waited_ms = 0
        row = await _PetalChatMessages.get_message_by_id(f'{chat_id}-{target}')
        if row is None:
            row = await _PetalChats.get_message_by_id_and_message_id(chat_id, target)
        if row is None:
            return {'whisper': None, 'mode': mode, 'reason': 'reply not found in this chat'}
        role = row.get('role') if isinstance(row, dict) else row.role
        done = row.get('done', True) if isinstance(row, dict) else row.done
        if role == 'assistant' and not done:
            return {'whisper': None, 'mode': mode, 'reason': 'she is still writing — no linger yet'}

    error = row.get('error') if isinstance(row, dict) else row.error
    if error:
        return {'whisper': None, 'mode': mode, 'reason': 'her reply errored — nothing to follow', 'waited_ms': waited_ms}

    messages_map = await _PetalChats.get_messages_map_by_chat_id(chat_id) or {}
    chain = _petal_get_message_list(messages_map, target)
    turns = [
        {'role': m.get('role'), 'content': _petal_hush_text(m)}
        for m in chain
        if m.get('role') in ('user', 'assistant')
    ]
    turns = [t for t in turns if t['content']]
    if not turns:
        return {'whisper': None, 'mode': mode, 'reason': 'no words in this chat to follow', 'waited_ms': waited_ms}

    # the model that wrote this reply, so her whisper keeps that voice
    leaf = messages_map.get(target) or {}
    row_model = row.get('model_id') if isinstance(row, dict) else getattr(row, 'model_id', None)
    prefs = [leaf.get('model'), leaf.get('model_id'), row_model, *((chat.chat or {}).get('models') or [])]
    model_id = next((m for m in prefs if isinstance(m, str) and m in models), None)
    picked_by = 'this chat'
    if not model_id:
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)

    # when did you last write here? (message timestamps are unix seconds)
    sent_at = next((m.get('timestamp') for m in reversed(chain) if m.get('role') == 'user' and m.get('timestamp')), None)
    last_sent_s = max(0, int(_petal_time.time() - sent_at)) if sent_at else None
    values = {'LAST_SENT': _petal_hush_ago(last_sent_s), **_petal_hush_limit_values(form_data)}
    stats = {'waited_ms': waited_ms, 'last_sent_seconds': last_sent_s}

    if mode == 'linger':
        template, lens = await _petal_hush_words_for(request, 'linger')  # 🌸 A52 · her words (Petal Hush)
        linger_values, linger_stats = _petal_hush_linger_values(form_data)
        values.update(linger_values)
        stats.update(linger_stats)
    else:
        template, lens = await _petal_hush_words_for(request, 'reply')
    if not (template or '').strip():
        return _petal_hush_silent(mode, 'linger' if mode == 'linger' else 'reply', lens)
    # 🌸 A52 · what hush knows right now, by slot only: her voice reading a reply · a pick open (her phone's side)
    fact_values, fact_stats = _petal_hush_words.facts(form_data, target)
    values.update(fact_values)
    facts_words, _facts_src = await _petal_hush_words_for(request, 'facts')
    template, composed = _petal_hush_words.compose(template, facts_words, values)
    stats.update(fact_stats, **composed)

    template = _petal_hush_fill(template, values)  # ours first — chat text can't be re-filled
    last_user = next((t['content'] for t in reversed(turns) if t['role'] == 'user'), '')
    template = _petal_replace_prompt(template, last_user)
    template = _petal_replace_messages(template, turns)
    content = await _petal_hush_template(template, user, stats)
    stats.update({
        'lens': lens,
        'context_turns': len(turns),
        'context_chars': sum(len(t['content']) for t in turns),
        # how much of her there is to read — her spoken words only, not her thinking
        'reply_chars': len(turns[-1]['content']) if turns[-1]['role'] == 'assistant' else 0,
    })
    return model_id, picked_by, content, stats


@router.post('/petal_hush/completions')
async def petal_hush(request: Request, form_data: dict, user=Depends(get_verified_user)):
    models = await _petal_hush_models(request, user)
    if not models:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no models loaded at all')
    admin_defaults = [m.strip() for m in ((await Config.get('ui.default_models')) or '').split(',') if m.strip()]
    mode = form_data.get('mode') if form_data.get('mode') in ('reply', 'linger', 'thumb') else 'open'
    if mode == 'linger' and not form_data.get('chat_id'):
        mode = 'open-linger'  # the new-chat page — you haven't begun yet
    stop = _petal_gentle_stop()
    if stop is not None:
        log.info('petal hush[%s]: gentle stop — nothing asked', mode)
        return _petal_hush_thumb_wait(stop) if mode == 'thumb' else _petal_hush_resting(mode, stop)

    if mode == 'thumb':  # ✍🏻 HUSH-THUMB · her thumb, answered live through the ask door
        got = await _petal_hush_thumb_context(request, form_data, user, models, admin_defaults)
        if isinstance(got, dict):
            log.info('petal hush[thumb]: no whisper — %s', got.get('reason'))
            return got
        model_id, picked_by, content, stats = got
    elif mode in ('reply', 'linger'):
        try:
            got = await _petal_hush_reply_context(request, form_data, user, models, admin_defaults, mode=mode)
        except HTTPException:
            raise
        except Exception as e:  # an upstream rename shows up here as a reason, not a 500
            log.warning('petal hush[%s]: context failed → %s', mode, _petal_hush_reason(e))
            return JSONResponse(
                status_code=status.HTTP_502_BAD_GATEWAY,
                content={'detail': 'petal hush: could not read the chat', 'tried': [{'model': '(none)', 'error': _petal_hush_reason(e)}]},
            )
        if isinstance(got, dict):
            log.info('petal hush[%s]: no whisper — %s', mode, got.get('reason'))
            return got
        model_id, picked_by, content, stats = got
        if mode == 'reply' and form_data.get('wait') == 'only':
            # 🌸 A47 · her reply is done: its pace only, nothing asked yet (the page reads out the reading time,
            # then asks live, so the line she sees is the line Petal is writing right then)
            return {'whisper': None, 'mode': mode, 'ready': True, 'model': model_id, 'picked_by': picked_by,
                    'pace': {'reply_chars': stats.get('reply_chars', 0), 'stream_ms': stats.get('waited_ms', 0),
                             'gen_ms': 0}}
    else:
        # the model the next new chat will open on — Petal with her own style.
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)
        if not model_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no visible model to ask')
        name = 'open_linger' if mode == 'open-linger' else 'open'
        template, lens = await _petal_hush_words_for(request, name)  # 🌸 A52 · her words (Petal Hush)
        if not (template or '').strip():
            return _petal_hush_silent(mode, name.replace('_', ' '), lens)
        stats = {'lens': lens}
        values = dict(_petal_hush_limit_values(form_data))
        if mode == 'open-linger':
            linger_values, linger_stats = _petal_hush_linger_values(form_data)
            values.update(linger_values)
            stats.update(linger_stats)
        fact_values, fact_stats = _petal_hush_words.facts(form_data, None)  # 🌸 A52 · facts by slot
        values.update(fact_values)
        facts_words, _facts_src = await _petal_hush_words_for(request, 'facts')
        template, composed = _petal_hush_words.compose(template, facts_words, values)
        stats.update(fact_stats, **composed)
        template = _petal_hush_fill(template, values)
        if '{{LAST_CHAT}}' in template:  # only look when your lens asks
            try:
                last_chat_s = await _petal_hush_last_chat_seconds(user.id)
            except Exception as e:
                log.warning('petal hush[open]: last chat unknown → %s', _petal_hush_reason(e))
                last_chat_s = None
            template = _petal_hush_fill(template, {'LAST_CHAT': _petal_hush_ago(last_chat_s)})
            stats['last_chat_seconds'] = last_chat_s
        content = await _petal_hush_template(template, user, stats)

    avoid = [a for a in (form_data.get('avoid') or []) if isinstance(a, str)][:8]
    if mode == 'thumb' and stats.get('recent_placed'):
        avoid = []  # ✍🏻 her thumb words placed the lines she saw lately themselves ({{RECENT}})
    if avoid:  # 🌸 A52 · her avoid words (Petal Hush); emptied: no tail at all
        avoid_words, _avoid_src = await _petal_hush_words_for(request, 'avoid')
        joined = {'AVOID': ' / '.join(avoid)}
        tail = _petal_hush_fill(_petal_hush_words.optional(avoid_words or '', joined), joined).strip()
        if tail:
            content += '\n\n' + tail

    device, max_chars, max_words = _petal_hush_limits(form_data)
    guard, again, guard_why = await _petal_hush_guard(request)  # 🌸 A52 · measure | ask | off (A53: off first)
    cap = _petal_hush_cap(form_data)  # 🌸 A53 · what the grown field holds: off never cuts below it
    stats.update({'device': device, 'max_chars': max_chars, 'max_words': max_words, 'guard': guard, 'cap_chars': cap[0],
                  'cap_words': cap[1]})
    if guard_why:
        stats['guard_why'] = guard_why
    stop = _petal_gentle_stop()  # a reply wait can be long: look again right before asking
    if stop is not None:
        log.info('petal hush[%s]: gentle stop began while reading — nothing asked', mode)
        return _petal_hush_thumb_wait(stop) if mode == 'thumb' else _petal_hush_resting(mode, stop)
    asker = _petal_hush_door_ask if mode == 'thumb' else None  # ✍🏻 HUSH-THUMB · her thumb asks through the ask door
    if form_data.get('stream') is True:  # 🌸 A47 · her line as she writes it
        return _PetalStreamingResponse(
            _petal_hush_stream_body(request, user, models, form_data, model_id, picked_by, content, mode, stats,
                                    device, max_chars, max_words, guard, again, cap, asker=asker),
            media_type='application/x-ndjson',
            headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'},
        )
    t0 = _petal_time.monotonic()
    if asker is not None:
        code, body, _res = await asker(request, user, models, model_id, content, stream=False)
    else:
        code, body = await _petal_hush_ask(request, user, models, model_id, content)
    label = f'{_petal_hush_base(models, model_id)} · picked from {picked_by}'

    if code >= 400 and body.get('away'):  # ✍🏻 her model away: no line at all, the page asks again later
        log.info('petal hush[%s]: %s — %s, asked again in %ss', mode, label, body.get('why'), body.get('retry_s'))
        return {'whisper': None, 'mode': mode, 'away': True, 'why': body.get('why'), 'retry_s': body.get('retry_s')}
    if code >= 400:
        ms = round((_petal_time.monotonic() - t0) * 1000)
        err = _petal_hush_err(body)
        log.warning('petal hush[%s]: %s failed → %s', mode, label, err)
        out = {'detail': 'petal hush: no whisper', 'mode': mode, 'tried': [{'model': label, 'error': err}]}
        if form_data.get('debug'):
            out['debug'] = {'mode': mode, 'model': label, 'prompt_chars': len(content), 'ms': ms, **stats}
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content=out)

    try:
        choice = body['choices'][0]
        message = choice.get('message') or {}
    except (KeyError, IndexError, TypeError):
        choice, message = {}, {}
    raw = message.get('content')
    whisper, why, info = _petal_hush_shape(raw, max_chars, max_words, guard, cap)  # 🌸 A52 · under her guard
    if guard == 'ask' and not whisper and why and why.startswith(('too long', 'too many words')):
        # one gentle second ask — her voice, just smaller (the field on a phone is narrow) · her `again` words
        log.info('petal hush[%s]: %s — asking once more, shorter', mode, why)
        _PETAL_HUSH_GUARD['asked'] += 1
        nudge = _petal_hush_fill(again, {'MAX_WORDS': max_words, 'MAX_CHARS': max_chars, 'DEVICE': device}).strip()
        shorter = content + (f'\n\n{nudge}' if nudge else '')
        if asker is not None:  # ✍🏻 a thumb's second ask goes through the door too
            code2, body2, _res2 = await asker(request, user, models, model_id, shorter, stream=False)
        else:
            code2, body2 = await _petal_hush_ask(request, user, models, model_id, shorter)
        if code2 < 400:
            try:
                choice2 = body2['choices'][0]
                message2 = choice2.get('message') or {}
                whisper2, why2, info2 = _petal_hush_shape(message2.get('content'), max_chars, max_words, 'ask')
            except (KeyError, IndexError, TypeError):
                whisper2, why2, info2 = None, why, {}
            stats['retried'] = why
            if whisper2:
                body, choice, message, raw, whisper, why, info = (body2, choice2, message2, message2.get('content'),
                                                                   whisper2, None, info2)
            else:
                why = f'{why} · still too big after a second ask ({why2})'
                if form_data.get('peek'):
                    raw = f'{raw}\n\n── second ask ──\n{message2.get("content")}'
    ms = round((_petal_time.monotonic() - t0) * 1000)
    waited = f" waited {stats['waited_ms']}ms," if stats.get('waited_ms') else ''
    if whisper:
        log.info('petal hush[%s]: %s (%s)%s wrote in %dms → %d chars', mode, model_id, picked_by, waited, ms, len(whisper))
    else:
        log.info('petal hush[%s]: %s (%s)%s wrote in %dms → trimmed: %s', mode, model_id, picked_by, waited, ms, why)

    out = {'whisper': whisper, 'mode': mode, 'model': model_id, 'picked_by': picked_by, 'guard': guard}
    if whisper:  # 🌸 A59 · hush's store: a line Petal wrote for her field (numbers only)
        _petal_hush_note('written', mode=mode, device=device, chars=len(whisper), streamed=False)
    if info.get('quote') and whisper:
        out['quote'] = True  # 🌸 A52 · the page draws it as her display quote (A53: its gradient, bold)
    if info.get('marks') and whisper:
        out['marks'] = info['marks']  # 🌸 A53 · her markdown, drawn styled (a marker never shows)
    if info.get('trimmed') and whisper:
        out['trimmed'] = info['trimmed']  # 🌸 A52 · numbers only: how much the measure let go
    if not whisper:
        out['reason'] = why
    if mode == 'reply':  # numbers only — the page waits out your reading before she whispers
        out['pace'] = {
            'reply_chars': stats.get('reply_chars', 0),
            'stream_ms': stats.get('waited_ms', 0),
            'gen_ms': ms,
        }
    if form_data.get('debug'):  # numbers only — safe to paste anywhere
        reasoning = message.get('reasoning_content') or message.get('reasoning') or ''
        out['debug'] = {
            'mode': mode,
            'model': _petal_hush_base(models, model_id),
            'picked_by': picked_by,
            'prompt_chars': len(content),
            'raw_chars': len(raw) if isinstance(raw, str) else None,
            'finish_reason': choice.get('finish_reason'),
            'reasoning_chars': len(reasoning) if isinstance(reasoning, str) else None,
            'usage': body.get('usage'),
            'ms': ms,
            **stats,
        }
    if form_data.get('peek'):  # the one door to the words — your console, your eyes
        out['peek'] = {'prompt': content, 'raw': raw}
    return out


# ── the pin: the whisper she answered, riding with her message ─────
# hush.js holds the line glowing in the field the moment she begins writing over it.
# on send, it asks here: we render the note through the pin lens and RECORD exactly
# what we rendered, keyed to her reply id — the page then sets it at the bottom of
# the request's system message (under the persona, above the memories). the record
# is what lets the ledger train on what Petal actually saw: chat history never holds
# the note, so without it a 👍🏻 would teach her answers to whispers that aren't there.
def _petal_hush_pin_prompt():
    text, src = _petal_lens_text('hush-pin.txt')
    return (text, src) if text else (PETAL_HUSH_PIN_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_hush_int(value, lo=0, hi=10**7, default=0):
    try:
        return min(hi, max(lo, int(float(value))))
    except (TypeError, ValueError):
        return default


@router.post('/petal_hush/pin')
async def petal_hush_pin(request: Request, form_data: dict, user=Depends(get_verified_user)):
    cfg, _ = _petal_hush_config()
    if cfg.get('pin', True) is False:
        return {'note': None, 'recorded': False, 'reason': 'pin is off (hush.json)'}
    whisper = re.sub(r'[\x00-\x1f\x7f]+', ' ', str(form_data.get('whisper') or '')).strip()[:240]
    if not whisper:
        return {'note': None, 'recorded': False, 'reason': 'no whisper was glowing'}

    kind = form_data.get('kind') if form_data.get('kind') in ('open', 'reply', 'linger', 'thanks', 'thumb') else 'open'
    origin = form_data.get('origin') if form_data.get('origin') in ('petal', 'queue', 'pool') else 'petal'
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    waited_s = _petal_hush_int(form_data.get('waited_seconds'))
    wrote_s = _petal_hush_int(form_data.get('wrote_seconds'))
    still_s = _petal_hush_int(form_data.get('stillest_seconds'))
    lingers = _petal_hush_int(form_data.get('linger_count'), hi=100)
    score = _petal_hush_int(form_data.get('presence'), hi=100, default=100)
    word = 'right here' if score >= 85 else 'probably here' if score >= 65 else 'maybe drifting' if score >= 45 else 'likely away'
    kind_words = {
        'open': 'your opening line on a fresh chat',
        'reply': 'your whisper after your last reply',
        'linger': 'a line you rewrote while she was quiet',
        'thanks': 'your thank-you for the feedback she just gave you',
        'thumb': 'your whisper after the feedback she just gave you',  # ✍🏻 HUSH-THUMB
    }
    if lingers == 0:
        lingered = 'your first line there — no rewrites'
    elif lingers == 1:
        lingered = 'after one rewrite of the hush'
    else:
        lingered = f'after {lingers} rewrites of the hush'
    if origin == 'pool':
        kind_words[kind] += ' (from the pool, not written live)'
    values = {
        'WHISPER': whisper,
        'KIND': kind_words[kind],
        'KIND_TAG': kind,
        'ORIGIN': origin,
        'LINGER_COUNT': lingers,
        'LINGERED': lingered,
        'WAITED': _petal_hush_dur(waited_s),
        'WAITED_SECONDS': waited_s,
        'WROTE': _petal_hush_dur(wrote_s),
        'WROTE_SECONDS': wrote_s,
        'STILLEST': _petal_hush_dur(still_s) if still_s else 'never — she stayed with you',
        'STILLEST_SECONDS': still_s,
        'PRESENCE': word,
        'PRESENCE_SCORE': score,
        'DEVICE': device,
    }
    template, lens = await _petal_hush_words_for(request, 'pin')  # 🌸 A52 · her words (Petal Hush)
    if not (template or '').strip():
        return {'note': None, 'recorded': False, 'reason': f'her pin words are empty ({lens}): silent, as she chose'}
    note = (await _petal_hush_template(_petal_hush_fill(template, values), user)).strip()
    if not note:
        return {'note': None, 'recorded': False, 'reason': 'the pin lens rendered empty'}

    # the record — private runtime data beside OWUI's own (data/ is git-ignored upstream)
    chat_id = str(form_data.get('chat_id') or '')
    ids = [str(i) for i in (form_data.get('message_ids') or []) if isinstance(i, (str, int)) and str(i)][:16]
    recorded, why_not = False, None
    if chat_id and not _petal_is_saved_chat_id(chat_id):  # '' = a new chat's first send → still recorded (v0.13.1)
        why_not = 'temporary chat — pinned, nothing to record against'
    elif not ids:
        why_not = 'no reply id on this send — pinned, not recorded'
    else:
        record = {
            'schema': 'petal-hush/pin@2',  # 🌸 A59 · `whisper` names the line she answered
            'at': _petal_time.strftime('%Y-%m-%dT%H:%M:%SZ', _petal_time.gmtime()),
            'at_epoch': int(_petal_time.time()),
            'user_id': user.id,
            'chat_id': chat_id,
            'message_ids': ids,
            'model': form_data.get('model') if isinstance(form_data.get('model'), str) else None,
            'lens': lens,
            'note': note,  # exactly what rides in her system prompt
            'whisper': whisper,  # 🌸 A59 · the line itself: what glowed in her field when she began writing
            'kind': kind,
            **({'trains': False} if kind == 'thumb' else {}),  # ✍🏻 HUSH-THUMB · her thumb's whisper never trains
            'origin': origin,
            'waited_seconds': waited_s,
            'wrote_seconds': wrote_s,
            'linger_count': lingers,
            'stillest_seconds': still_s,
            'presence': score,
            'device': device,
        }
        try:
            _PETAL_PINS.parent.mkdir(parents=True, exist_ok=True)
            with open(_PETAL_PINS, 'a', encoding='utf-8') as f:
                f.write(_petal_json.dumps(record, ensure_ascii=False) + '\n')
            recorded = True
        except Exception as e:
            why_not = f'pinned, but the record failed: {_petal_hush_reason(e)}'
            log.warning('petal hush[pin]: record failed → %s', _petal_hush_reason(e))
    log.info('petal hush[pin]: %s · %d chars · glowed %ss · %d lingers · %s%s',
             kind, len(note), waited_s, lingers, device, ' · recorded' if recorded else f' · {why_not}')
    if not chat_id or _petal_is_saved_chat_id(chat_id):  # 🌸 A59 · hush's store: she answered a whisper (numbers only)
        _petal_hush_note('answered', kind=kind, origin=origin, device=device, waited_s=waited_s, wrote_s=wrote_s,
                         lingers=lingers)
    out = {'note': note, 'recorded': recorded, 'lens': lens}
    if why_not:
        out['reason'] = why_not
    return out


@router.get('/petal_hush/share')
async def petal_hush_share(days: int = 30, user=Depends(get_admin_user)):
    """🌸 A59 · numbers only: per day, the lines Petal wrote for her field and the whispers she answered (by origin),
    with the reply-after share (answered live / written), read from hush's own store"""
    return await _petal_asyncio.to_thread(_petal_hush_share, days)


# ── the pulse: how she wrote this message, riding with every one ─────
# hush.js measures the session in the field (numbers only, never words) and sends
# it here as the message leaves. we render it through the pulse lens and RECORD the
# note, keyed to Petal's reply id — the 🌸 petal · pulse filter finds it by that id
# and sets it in her system message, and the ledger can read it back the same way.
# unlike the pin, it doesn't need a whisper: any message you typed carries one.
def _petal_hush_pulse_prompt():
    text, src = _petal_lens_text('hush-pulse.txt')
    return (text, src) if text else (PETAL_HUSH_PULSE_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_pulse_dur(seconds) -> str:
    """exact under a minute and a half — the pulse lives in seconds ('1 second', '9 seconds')"""
    s = max(0, int(seconds))
    if s < 90:
        return f'{s} second' + ('' if s == 1 else 's')
    return _petal_hush_dur(s)


_PETAL_PULSE_ANCHORS = {
    'reply': 'after your reply finished',
    'open': 'after opening this chat',
    'new': 'after opening a fresh chat',
    'send': 'after her last message went out (your reply time included)',
}


@router.post('/petal_hush/pulse')
async def petal_hush_pulse(request: Request, form_data: dict, user=Depends(get_verified_user)):
    cfg, _ = _petal_hush_config()
    if cfg.get('pulse', True) is False:
        return {'recorded': False, 'chars': 0, 'reason': 'pulse is off (hush.json)'}

    anchor = form_data.get('anchor') if form_data.get('anchor') in _PETAL_PULSE_ANCHORS else 'send'
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    began_s = _petal_hush_int(form_data.get('began_seconds'))
    wrote_s = _petal_hush_int(form_data.get('wrote_seconds'))
    typed = _petal_hush_int(form_data.get('typed_chars'))
    pasted = _petal_hush_int(form_data.get('pasted_chars'))
    deleted = _petal_hush_int(form_data.get('deleted_chars'))
    sent = _petal_hush_int(form_data.get('sent_chars'))
    pauses = _petal_hush_int(form_data.get('pauses'), hi=10**5)
    pause_min = _petal_hush_int(form_data.get('pause_min_seconds'), lo=1, hi=600, default=5)
    longest_s = _petal_hush_int(form_data.get('longest_pause_seconds'))
    emptied = _petal_hush_int(form_data.get('emptied'), hi=10**5)
    away_s = _petal_hush_int(form_data.get('away_seconds'))
    put_down = typed + pasted
    kept = min(100, round(100 * sent / put_down)) if put_down else 100

    values = {
        'ANCHOR': _PETAL_PULSE_ANCHORS[anchor],
        'ANCHOR_TAG': anchor,
        'BEGAN': _petal_pulse_dur(began_s),
        'BEGAN_SECONDS': began_s,
        'WROTE': _petal_pulse_dur(wrote_s),
        'WROTE_SECONDS': wrote_s,
        'TYPED': typed,
        'PASTED': pasted,
        'DELETED': deleted,
        'SENT': sent,
        'KEPT': kept,
        'PAUSES': pauses,
        'PAUSE_MIN': _petal_pulse_dur(pause_min),
        'PAUSE_MIN_SECONDS': pause_min,
        'LONGEST': _petal_pulse_dur(longest_s) if longest_s else 'no pause at all',
        'LONGEST_SECONDS': longest_s,
        'EMPTIED': emptied,
        'AWAY': f'for {_petal_pulse_dur(away_s)}' if away_s else 'not once',
        'AWAY_SECONDS': away_s,
        'DEVICE': device,
    }
    template, lens = await _petal_hush_words_for(request, 'pulse')  # 🌸 A52 · her words (Petal Hush)
    if not (template or '').strip():
        return {'recorded': False, 'chars': 0, 'reason': f'her pulse words are empty ({lens}): silent, as she chose'}
    note = (await _petal_hush_template(_petal_hush_fill(template, values), user)).strip()
    if not note:
        return {'recorded': False, 'chars': 0, 'reason': 'the pulse lens rendered empty'}

    chat_id = str(form_data.get('chat_id') or '')
    ids = [str(i) for i in (form_data.get('message_ids') or []) if isinstance(i, (str, int)) and str(i)][:16]
    if chat_id and not _petal_is_saved_chat_id(chat_id):  # '' = a new chat's first send → still recorded
        return {'recorded': False, 'chars': len(note), 'reason': 'temporary chat — nothing to record against'}
    if not ids:
        return {'recorded': False, 'chars': len(note), 'reason': 'no reply id on this send'}
    record = {
        'schema': 'petal-hush/pulse@1',
        'at': _petal_time.strftime('%Y-%m-%dT%H:%M:%SZ', _petal_time.gmtime()),
        'at_epoch': int(_petal_time.time()),
        'user_id': user.id,
        'chat_id': chat_id,
        'message_ids': ids,
        'model': form_data.get('model') if isinstance(form_data.get('model'), str) else None,
        'lens': lens,
        'note': note,  # exactly what the filter sets in her system message
        'anchor': anchor,
        'began_seconds': began_s,
        'wrote_seconds': wrote_s,
        'typed_chars': typed,
        'pasted_chars': pasted,
        'deleted_chars': deleted,
        'sent_chars': sent,
        'kept_percent': kept,
        'pauses': pauses,
        'pause_min_seconds': pause_min,
        'longest_pause_seconds': longest_s,
        'emptied': emptied,
        'away_seconds': away_s,
        'device': device,
    }
    try:
        _PETAL_PULSE.parent.mkdir(parents=True, exist_ok=True)
        with open(_PETAL_PULSE, 'a', encoding='utf-8') as f:
            f.write(_petal_json.dumps(record, ensure_ascii=False) + '\n')
    except Exception as e:
        log.warning('petal hush[pulse]: record failed → %s', _petal_hush_reason(e))
        return {'recorded': False, 'chars': len(note), 'reason': f'the record failed: {_petal_hush_reason(e)}'}
    log.info('petal hush[pulse]: began %ss · wrote %ss · typed %d · pasted %d · erased %d · sent %d · %d pauses · %s · recorded',
             began_s, wrote_s, typed, pasted, deleted, sent, pauses, device)
    return {'recorded': True, 'chars': len(note), 'lens': lens}
# <<< petal · hush · end <<<
