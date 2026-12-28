"""Protocol between an Arvling game board and the game server (see README.md next to this package).

Four kinds of messages:

- ``session-request`` and ``session-response``: body and answer of ``POST /sessions``
- ``box-to-server`` and ``server-to-box``: JSON events over the WebSocket ``/sessions/{id}/ws``, one schema per
  value of ``type``

Reading schemas and examples needs nothing but the standard library; ``validate`` needs ``jsonschema``
(``pip install "arvling-protocol[validate]"``).
"""

import json
from functools import cache
from pathlib import Path
from typing import Any

VERSION = 1
"""Protocol version. A client sends it when it opens a session; the server refuses versions it no longer speaks."""

KINDS = ("session-request", "session-response", "box-to-server", "server-to-box")
EVENT_KINDS = ("box-to-server", "server-to-box")


def _root() -> Path:
    installed = Path(__file__).parent  # in a wheel the folders sit inside the package
    return installed if (installed / "schemas").is_dir() else installed.parent


class ProtocolError(ValueError):
    """A message does not match the protocol."""


def _check_kind(kind: str) -> None:
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}, expected one of {', '.join(KINDS)}")


@cache
def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def event_types(kind: str) -> list[str]:
    """All event types of one direction, e.g. ``event_types("server-to-box")``."""
    if kind not in EVENT_KINDS:
        raise ValueError(f"{kind!r} has no event types, expected one of {', '.join(EVENT_KINDS)}")
    return sorted(p.stem for p in (_root() / "schemas" / kind).glob("*.json"))


def schema(kind: str, event_type: str | None = None) -> dict[str, Any]:
    """The JSON Schema of a session message, or of one event type of a direction."""
    _check_kind(kind)
    if kind in EVENT_KINDS:
        if event_type not in event_types(kind):
            raise ProtocolError(f"unknown event type {event_type!r} for {kind}")
        return _load(_root() / "schemas" / kind / f"{event_type}.json")
    return _load(_root() / "schemas" / f"{kind}.json")


def examples(kind: str) -> dict[str, dict[str, Any]]:
    """Example messages of one kind, by file name without ``.json``."""
    _check_kind(kind)
    return {p.stem: _load(p) for p in sorted((_root() / "examples" / kind).glob("*.json"))}


def validate(message: Any, kind: str) -> None:
    """Raises ``ProtocolError`` if the message does not match the protocol. Fields that the schema does not know
    are allowed: a client ignores them, so the server can add fields without a new protocol version."""
    import jsonschema

    _check_kind(kind)
    if kind in EVENT_KINDS:
        if not isinstance(message, dict) or not isinstance(message.get("type"), str):
            raise ProtocolError(f"{kind}: an event is an object with a string field 'type', got {message!r:.200}")
        s = schema(kind, message["type"])
    else:
        s = schema(kind)
    errors = sorted(jsonschema.Draft202012Validator(s).iter_errors(message), key=lambda e: list(e.path))
    if errors:
        where = message.get("type", kind) if isinstance(message, dict) else kind
        details = "; ".join(f"{'/'.join(map(str, e.path)) or '(message)'}: {e.message}" for e in errors)
        raise ProtocolError(f"{where}: {details}")
