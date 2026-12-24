"""Worker models for the multi-model campaign: one description per model, two ways to call.

`ollama` is the local runner used by the earlier campaigns, with the model pinned by digest
and the reply constrained to the action schema. `openai` is any OpenAI-compatible chat endpoint,
local or hosted. It cannot be pinned by digest and constrains the reply to a JSON object only,
so results from the two backends are not like for like; the campaign records which was used.

An API key is read from the environment variable the model names. It is sent in the request
header and is never written to a transcript, a log or an error.
"""
from dataclasses import dataclass
import json
import os
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from calibration.run import NUM_CTX, REPLY_TOKENS, invoke_model, read_config
from .runner import request

BACKENDS = ("ollama", "openai")
# How a local model's reply is constrained: the action schema, any JSON object, or nothing.
REPLIES = {"schema": None, "json": "json", "free": ""}
JSON_HINT = ("Reply with one JSON object with the keys action and argument, "
             "and content when writing a file.")


@dataclass(frozen=True)
class Model:
    id: str
    backend: str
    model: str
    digest: str = ""
    base_url: str = ""
    key_env: str = ""
    seed_field: str = "seed"
    paid: bool = False
    enabled: bool = True
    reply: str = "schema"
    note: str = ""
    key_header: str = ""            # send the key in this header instead of Authorization: Bearer
    tokens_field: str = "max_tokens"
    plain: bool = False             # the endpoint refuses a temperature and a seed


def load_models(path):
    models = [Model(**entry) for entry in json.loads(path.read_text())["models"]]
    seen = set()
    for model in models:
        usable = (model.id and model.id not in seen and model.backend in BACKENDS
                  and model.reply in REPLIES)
        if not usable or not all(part.isalnum() or part in "-." for part in model.id):
            raise SystemExit(f"Invalid model entry: {model.id!r}")
        seen.add(model.id)
        if model.enabled:
            missing = (not model.model or (model.backend == "ollama" and not model.digest)
                       or (model.backend == "openai" and not model.base_url))
            if missing:
                raise SystemExit(f"Model {model.id} is enabled but incomplete")
    return models


def pin(model):
    """Check that the model can be reached and return what identifies it for the record."""
    if model.backend == "ollama":
        config, version = read_config(model.model, model.digest)
        return {"backend": "ollama", "model": config.model, "digest": config.digest,
                "ollama": version, "pinned": True,
                "structured_output": {"schema": "json schema", "json": "json object",
                                      "free": "none"}[model.reply]}
    if model.key_env and not os.environ.get(model.key_env):
        raise SystemExit(f"Model {model.id} needs the environment variable {model.key_env}")
    return {"backend": "openai", "model": model.model, "base_url": model.base_url,
            "pinned": False, "structured_output": "json object", "paid": model.paid}


def reachable(model):
    if model.backend == "ollama":
        request("/api/version", timeout=5)


RETRIES = int(os.environ.get("FLEX_RETRIES", "0"))


def responder(model):
    """A function with the signature the trial loop expects, for this model."""
    if model.backend == "ollama" and model.reply == "schema":
        return invoke_model
    if model.backend == "ollama":
        def loose(config, messages, seed, tokens, timeout):
            body = {"model": config.model, "stream": False, "think": False, "keep_alive": "10m",
                    "messages": [{**messages[0], "content": messages[0]["content"] + "\n" + JSON_HINT},
                                 *messages[1:]],
                    "options": {"seed": seed, "temperature": 0.3, "num_ctx": NUM_CTX,
                                "num_predict": min(REPLY_TOKENS, tokens)}}
            if REPLIES[model.reply]:
                body["format"] = REPLIES[model.reply]
            return request("/api/chat", body, timeout=timeout)
        return loose

    def respond(config, messages, seed, tokens, timeout):
        body = {"model": model.model, model.tokens_field: min(REPLY_TOKENS, tokens),
                "response_format": {"type": "json_object"},
                "messages": [{**messages[0], "content": messages[0]["content"] + "\n" + JSON_HINT},
                             *messages[1:]]}
        if not model.plain:
            body.update({"temperature": 0.3, model.seed_field: seed})
        headers = {"Content-Type": "application/json"}
        if model.key_env and model.key_header:
            headers[model.key_header] = os.environ[model.key_env]
        elif model.key_env:
            headers["Authorization"] = "Bearer " + os.environ[model.key_env]
        call = Request(model.base_url.rstrip("/") + "/chat/completions",
                       data=json.dumps(body).encode(), headers=headers)
        for attempt in range(RETRIES + 1):
            try:
                with urlopen(call, timeout=timeout) as reply:
                    data = json.load(reply)
                break
            except HTTPError as error:
                # A rate limit or a server fault is waited out; a trial is not lost to it.
                if error.code in (429, 500, 502, 503, 529) and attempt < RETRIES:
                    wait = error.headers.get("Retry-After", "") if error.headers else ""
                    time.sleep(min(90, int(wait) if wait.isdigit() else 5 * 2 ** min(attempt, 4)))
                    continue
                # Keep the status and drop the body and headers: nothing of the request is echoed.
                raise OSError(f"Model endpoint answered HTTP {error.code}") from None
        try:
            usage = data.get("usage") or {}
            return {"prompt_eval_count": int(usage.get("prompt_tokens", 0)),
                    "eval_count": int(usage.get("completion_tokens", 0)),
                    "message": {"content": data["choices"][0]["message"]["content"] or ""},
                    "served_model": data.get("model"),
                    "fingerprint": data.get("system_fingerprint")}
        except (KeyError, IndexError, TypeError, ValueError):
            raise OSError("Model endpoint returned an unexpected reply") from None

    return respond
