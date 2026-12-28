# arvling-board

Public repository with everything needed to build the Arvling game board yourself (castle ruin, Raspberry Pi image, board software, build guide) and the protocol between board and game server. The game server, the web portal, prompts and all planning documents live in the **private** repository `../abenteuerbox`. The plan for this split is `../abenteuerbox/docs/trennung-selbstbau.md` (German); the current state of work is in `../abenteuerbox/docs/umsetzungsplan.md`, step H6.

Printed on a **Bambu Lab X1 Carbon** (build volume 256 × 256 × 256 mm); every printed part must fit.

## Rules

- **No git and no GitHub without permission:** no commits, no pushes, no tags or releases, no changes to repository settings. Only with explicit permission at that moment. After changes, say what changed and suggest a commit message.
- **This repository is public.** Never add anything from `abenteuerbox` that is not meant to be public: business model, concept and planning notes, prompts, server code, secrets, tokens, 1Password references, private URLs. Git history of a public repository cannot be taken back, so check before every commit. The figures (made with Meshy) only after their licence has been checked.
- **Language: English** for README, documentation, build guide, comments in new code, commit messages and folder names. Code moved over from `abenteuerbox` keeps its German identifiers and file names for now (`burgruine.py`, `einrichtung.py`, `staerke`); translating them is a separate step (H6). What the board says stays bilingual (`de`, `en`); German announcements in correct Standard German without Swiss expressions, no ß.
- **Terms:** use the fixed English terms in `docs/glossary.md` (castle ruin, skald, Arvling/Arvlinge, field, reader); German originals are in `../abenteuerbox/docs/glossar.md`.
- **Test script:** manual test cases for the board live in `../abenteuerbox/docs/testskript.md` (they test the whole product with server and portal). A new behaviour you can see or hear at the table gets a case there.
- **Protocol changes** start here (`protocol/`), with a new protocol version and examples; then the game server and the portal in `abenteuerbox` follow. Changes affecting both repos are committed separately, this repository first.
