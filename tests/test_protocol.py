"""The protocol in protocol/: schemas are valid, every example matches, every event type has an example."""

import pytest
from jsonschema import Draft202012Validator

import arvling_protocol as p


@pytest.mark.parametrize("kind", p.KINDS)
def test_every_kind_has_examples(kind):
    assert p.examples(kind)


@pytest.mark.parametrize("kind", p.EVENT_KINDS)
def test_every_event_type_has_an_example_and_a_valid_schema(kind):
    types = p.event_types(kind)
    assert types
    shown = {e["type"] for e in p.examples(kind).values()}
    assert set(types) - shown == set(), "event types without an example"
    for t in types:
        s = p.schema(kind, t)
        Draft202012Validator.check_schema(s)
        assert s["properties"]["type"] == {"const": t}, f"{kind}/{t}.json must be named after its type"


@pytest.mark.parametrize("kind", ["session-request", "session-response"])
def test_session_schemas_are_valid(kind):
    Draft202012Validator.check_schema(p.schema(kind))


@pytest.mark.parametrize(("kind", "name"), [(k, n) for k in p.KINDS for n in p.examples(k)])
def test_examples_match(kind, name):
    p.validate(p.examples(kind)[name], kind)


def test_unknown_or_broken_events_are_refused():
    with pytest.raises(p.ProtocolError, match="unknown event type"):
        p.validate({"type": "teleport"}, "box-to-server")
    with pytest.raises(p.ProtocolError, match="slot"):
        p.validate({"type": "figure_removed"}, "box-to-server")
    with pytest.raises(p.ProtocolError, match="not valid under any"):
        p.validate({"type": "figure_placed", "slot": 2}, "box-to-server")
    with pytest.raises(p.ProtocolError, match="'type'"):
        p.validate(["figure_removed"], "box-to-server")


def test_unknown_fields_are_allowed():
    p.validate({"type": "say", "text": "Hallo", "voice": "box", "neu": 1}, "server-to-box")
