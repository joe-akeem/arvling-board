# Protocol

How a board talks to the game server. The rune circle and the online board in the browser speak the same protocol. If you build your own board, or your own server, this is the contract.

The machine-readable version is in [`protocol/`](https://github.com/joe-akeem/arvling-board/tree/main/protocol): one JSON Schema per message, example messages, a small Python package and TypeScript types. When this page and the schemas disagree, the schemas win.

**Protocol version: 1**

## Overview

1. The board opens a session with `POST /sessions`.
2. With the session ID it opens a WebSocket at `/sessions/{id}/ws`.
3. Both sides send JSON objects with a field `type`, one per WebSocket message.

The server decides what happens in the game: who speaks, who rolls, what a roll means. The board reports what happens on it (figures placed and lifted, recordings, dice) and plays what the server sends (speech, light, sounds).

## Opening a session

`POST /sessions` with a JSON body ([schema](https://github.com/joe-akeem/arvling-board/blob/main/protocol/schemas/session-request.json)):

```json
{"box_id": "K7Q4-2M9X", "code": "4821-7730", "protocol": 1, "version": "2026-12-28"}
```

| Field | Meaning |
| --- | --- |
| `box_id`, `code` | From the label underneath the board. The game server checks them with the portal. |
| `ticket` | Instead of `box_id` and `code`: the online board gets a one-time ticket from the portal. |
| `protocol` | Protocol version the board speaks. Missing means 1. |
| `version` | Software version of the board (the date of the image), for logs and support only. |

Answer ([schema](https://github.com/joe-akeem/arvling-board/blob/main/protocol/schemas/session-response.json)):

```json
{"id": "9b2f6c1d8e4a4f7b9c3d2e1f0a5b6c7d", "protocol": 1, "box": {"id": "K7Q4-2M9X", "name": "Kinderzimmer", "gekoppelt": true}, "hinweis": null}
```

- `box.gekoppelt` is `false` while the board is not linked to an account. The session still starts. The server says on every figure that the board has to be linked, and plays as soon as it is.
- `hinweis` is a note for the people at the table, or `null`.

Errors:

| Status | Meaning | What the board does |
| --- | --- | --- |
| 409 | Wrong code, or the portal cannot be reached (reason in `detail`) | Says the server cannot be reached and tries again |
| 426 | The server does not speak this protocol version | Says its software is too old (announcement `software_alt`) |
| 401 | Invalid ticket (online board) | Gets a new ticket |

One session per board: if the same board opens a new session, the server ends the old one (see `uebernommen`). Whatever the AI was still working on for the old session is cancelled.

### Figures already on the board

When the board starts (or opens a new session after it was switched off), figures may already be standing on it. The readers poll all the time, so a chip that is already there answers like one that was just placed. Report every figure and skald that is on the board with `figure_placed` once the WebSocket is open, the Arvlinge first and the skald last; a board must not drop these because they came before the session. Nobody has to lift a figure and put it back.

## Switching off

`DELETE /sessions/{id}` ends the session right away, like pulling the plug, but cleanly: the server cancels what the AI is computing (planning or a turn), drops the speech it had queued, sends nothing more and closes the WebSocket with 4410. An unfinished adventure brings no rewards. The answer is always `204`, also for a session that no longer exists.

The online board calls it from its «Switch off» button. A rune circle should call it before it shuts down (long press on the knob). Switching on is opening a new session; then report the figures on the board as above.

## WebSocket

`/sessions/{id}/ws`. Right after connecting, the server sends `state`. Close codes from the server:

| Code | Meaning |
| --- | --- |
| 4404 | Unknown session. Open a new one. |
| 4409 | The same board opened another session (`uebernommen` comes first). Do not reconnect. |
| 4410 | The session was switched off (`DELETE /sessions/{id}`). Do not reconnect; open a new session to switch on again. |

Rules for both sides:

- **Ignore what you do not know.** Unknown fields and unknown event types are not errors. The server may add both without a new protocol version.
- Fields marked as required in the schemas are always there.
- Fields are numbered from 1 (`slot`). On the rune circle field 1 is the skald's, fields 2 to 5 are for the Arvlinge.

## Board to server

| Event | Fields | When |
| --- | --- | --- |
| `figure_placed` | `slot`, `tag_uid` (online board: `figur_id`) | A figure or a skald is put on a field. The board only sends the UID of the chip; the server asks the portal what is on it. With a skald and at least one figure on the board, the adventure begins by itself after about 3 s. |
| `figure_removed` | `slot` | A figure is lifted. During an adventure that means: *I want to speak* (see `hoeren_an`). After 30 s it counts as gone until it is back. Taking the skald away pauses the game. |
| `player_audio` | `slot`, `wav` | The recording after `hoeren_aus`: WAV, mono, base64. The server answers with `gehoert`. |
| `dice_rolled` | `value`, `die_id` | A die was rolled; `value` is the sum. Without `value` the server rolls. People can also just say the number; the server reads it from the recording. |
| `player_text` | `slot`, `text` | For tests: typed text instead of a recording. |

## Server to board

What a board without a screen has to handle is marked **●**. The rest is for boards with a display (the online board) and may be ignored.

| Event | Fields | Meaning |
| --- | --- | --- |
| `say` **●** | `text`, `voice`, `audio`, `sprache` | Say something. `voice` is `box` (the board itself, hints) or `erzaehler` (the skald telling the story). `audio` lists the sentences as WAV files on the server (`url`, `text`); play them in order. Without `audio`, read `text` yourself. |
| `hoeren_an` **●** | `slot`, `name` | A lifted figure may speak: stop speaking at once, play a short sound and record. Take about 0.5 s from a buffer that runs all the time, so the first word is not cut off. |
| `hoeren_aus` **●** | `slot`, `name`, `grund` | Stop recording and send it as `player_audio` with this `slot`. `grund`: `zurueck` (figure put back), `zu_lange`, `pause`, `ende`. |
| `gehoert` **●** | `slot`, `name`, `text` | What the server understood. Empty `text`: nothing understood, the server asks again. |
| `led` **●** | `slot`, `color`, `effect` | Light a field, or the whole board with `slot` `null`. |
| `sound` **●** | `name` | A short sound, e.g. `nachdenken` while the server thinks. |
| `musik` **●** | `name` | Music while the skald plans the adventure; `null` fades it out. Quieter under speech. |
| `uebernommen` **●** | | Another session took over (close code 4409 follows). |
| `listen` | `slot`, `name`, `optionen`, `frei` | Waiting for an answer, from the figure on `slot` or from everybody (`slot` `null`). With `frei` anybody may answer. |
| `request_roll` | `slot`, `name`, `color`, `nummer`, `anzahl`, `zweck`, `worum`, `wuerfel`, `min`, `max` | Somebody has to roll (the skald has already said who). `wuerfel` in German notation, e.g. `W20` or `2W6+3`. `zweck`: `probe`, `angriff`, `initiative`, `schaden`, `heilung` or `todeswurf` (death saving throw, since protocol package 1.1.0). |
| `state` | `phase` and more | State of the round, after connecting and after every change. |
| `start`, `szene`, `ende` | `titel`, `stufe` / `nummer`, `titel` / `grund` | Adventure begins, new scene, adventure ends. |
| `meldung` | `art`, `text` | Result or hint: roll, check, fight, health, error. |
| `fortschritt` | `name`, `meldungen` | Reward at the end of an adventure. The server stores it in the portal. |
| `figur_gespeichert` | `tag_uid`, `name` | The reward is stored. |

## Versions

The protocol version only goes up for changes that break existing boards: a field removed or renamed, a field with a new meaning, a new required field in a message the board sends. The server accepts a range of versions and answers older boards with 426 once it drops their version.

Field names and values are partly German (`gehoert`, `meldung`, `zweck`). They grew with the first game server and stay as they are in version 1.

## Testing your own board or server

```sh
pip install "arvling-protocol[validate] @ git+https://github.com/joe-akeem/arvling-board@protocol-v1.1.0#subdirectory=protocol"
```

```python
import arvling_protocol

arvling_protocol.validate(message, "box-to-server")  # raises ProtocolError
for name, example in arvling_protocol.examples("server-to-box").items():
    ...  # feed every example to your board
```

For TypeScript there are generated types and the same examples (see [`protocol/README.md`](https://github.com/joe-akeem/arvling-board/tree/main/protocol#use)):

```sh
npm install https://github.com/joe-akeem/arvling-board/releases/download/protocol-v1.1.0/arvling-protocol-1.1.0.tgz
```

The game server runs the same examples in its tests and checks every event it sends against the schemas. The online board feeds every example to its connection in its tests.
