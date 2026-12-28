# Protocol

The contract between an Arvling game board (the castle ruin, or the online board in the browser) and the game server. It is described for people in the build guide under [Protocol](../docs/protocol.md). This folder has the machine-readable version:

- `schemas/session-request.json`, `schemas/session-response.json`: body and answer of `POST /sessions`
- `schemas/box-to-server/<type>.json`, `schemas/server-to-box/<type>.json`: one JSON Schema (draft 2020-12) per event on the WebSocket, named after its `type`
- `examples/<kind>/*.json`: example messages; every event type has at least one. The tests here check them against the schemas, and the game server and the boards use the same examples in their own tests.
- `arvling_protocol/`: Python package with the protocol version, the schemas, the examples and a `validate` function
- `npm/`: npm package `@arvling/protocol` with TypeScript types generated from the schemas, the protocol version and the examples

## Protocol version

`arvling_protocol.VERSION` (now **1**). A client sends it when it opens a session (`"protocol": 1`). The server answers with its own version, and with HTTP **426** if it no longer speaks the client's version. The board then says that its software is too old.

The version only goes up for changes that break existing clients: a field removed or renamed, a field with a new meaning, a new required field in a message the board sends. New optional fields and new event types do not need a new version: clients **ignore fields and event types they do not know**.

A protocol change starts here: schema, examples, `VERSION` in `arvling_protocol/__init__.py` and the version in `pyproject.toml` and `npm/package.json` (both the same), then the board software (`src/arvling_box/start.py`, `PROTOKOLL`), then the game server.

## Use

Python (the game server, the board software):

```sh
pip install "arvling-protocol[validate] @ git+https://github.com/joe-akeem/arvling-board@protocol-v1.0.1#subdirectory=protocol"
```

```python
import arvling_protocol

arvling_protocol.validate({"type": "figure_removed", "slot": 2}, "box-to-server")
arvling_protocol.examples("server-to-box")["say"]
```

Reading schemas and examples needs only the standard library; `validate` needs `jsonschema` (the `validate` extra).

TypeScript (the online board): the package is a file in the GitHub release of the tag, not on the npm registry.

```sh
npm install https://github.com/joe-akeem/arvling-board/releases/download/protocol-v1.0.1/arvling-protocol-1.0.1.tgz
```

```ts
import { PROTOCOL_VERSION, examples, type ServerToBoxEvent } from '@arvling/protocol';
```

One type per message (`SayEvent`, `FigurePlacedEvent`, `SessionRequest`, …) and the unions `BoxToServerEvent` and `ServerToBoxEvent`. The types list only the fields the protocol defines; at runtime a board still ignores fields it does not know. Build it with `npm install && npm pack` in `npm/`: `build.mjs` writes `dist/` and checks with `tsc` that every example matches its type.

Tags `protocol-v<version>` (e.g. `protocol-v1.0.1`, the version in `pyproject.toml` and `npm/package.json`) mark releases of this package, separately from the tags of the board image. Pushing such a tag runs [`protocol.yml`](../.github/workflows/protocol.yml): it checks that the three versions are the same, runs the tests and publishes the npm package in a release of the tag (not marked as latest, that stays the board image). `protocol-v1.0.0` and `protocol-v1.0.1` were released by hand.

Field names and values are partly German (`slot`, `tag_uid`, but `gehoert`, `meldung`, `zweck`), as they grew in the first version of the game server. They are part of protocol version 1 and change only with a new version.
