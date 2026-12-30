"""One input contract shared by CLI and HTTP. Error payloads never echo user input."""

import json

from .qa import Turn, assess

MAX_JSON = 128 * 1024


def from_json(data: bytes):
    if not isinstance(data, bytes) or len(data) > MAX_JSON:
        raise ValueError("invalid size")
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
    if not isinstance(obj, dict) or set(obj) != {"duration_ms", "turns"}:
        raise ValueError("invalid call")
    if type(obj["turns"]) is not list or len(obj["turns"]) > 1000:
        raise ValueError("invalid turn list")
    turns = []
    for item in obj["turns"]:
        if not isinstance(item, dict) or set(item) != {"role", "start_ms", "end_ms", "text"}:
            raise ValueError("invalid turn")
        turns.append(Turn(**item))
    return assess(obj["duration_ms"], turns)


def _unique(items):
    values = dict(items)
    if len(values) != len(items):
        raise ValueError("duplicate keys")
    return values
