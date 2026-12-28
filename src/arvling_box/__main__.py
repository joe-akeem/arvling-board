"""Box-Dienst auf dem Pi: `python3 -m arvling_box` (systemd, pi/arvling-box.service).

Einstellungen aus der Umgebung (`/etc/arvling-box.env`):
- ARVLING_SERVER: Adresse des Spielservers (Standard https://arvling.com; /sessions liegt auch unter dem Portal)
- ARVLING_BOX_ID, ARVLING_CODE: Box-ID und Code von der Unterseite (bis das Koppeln mit Kurzcode kommt); ohne
  sie läuft der Dienst trotzdem und sagt «nicht gekoppelt»
- ARVLING_SPRACHE: de oder en, Sprache der Ansagen beim Start (Standard de)
- ARVLING_ANSAGEN: Ordner der gesprochenen Ansagen (Standard announcements/ neben dem Code)
"""

import logging
import os
import signal
import sys
from pathlib import Path

from arvling_box import ansagen
from arvling_box.start import Pi, starten


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s", stream=sys.stdout)
    log = logging.getLogger("arvling_box")
    box_id = os.environ.get("ARVLING_BOX_ID", "").strip()
    if not box_id:  # frisch aus dem Image; eintragen geht auf der Einrichtungsseite (einrichtung.py)
        log.warning("ARVLING_BOX_ID fehlt (in /etc/arvling-box.env), die Box gilt als nicht gekoppelt")
    ordner = Path(os.environ["ARVLING_ANSAGEN"]) if os.environ.get("ARVLING_ANSAGEN") else ansagen.ORDNER
    lautsprecher = ansagen.Lautsprecher(os.environ.get("ARVLING_SPRACHE", "de"), ordner)
    pi = Pi(os.environ.get("ARVLING_SERVER", "https://arvling.com"), box_id, os.environ.get("ARVLING_CODE", ""))
    ergebnis = starten(pi, lautsprecher)
    log.info("Bereit (%s), Sitzung %s", ergebnis.zustand, ergebnis.sitzung.get("id"))
    # Hier folgt das Event-Protokoll mit dem Spielserver. Bis dahin wartet der Dienst, damit systemd ihn nicht
    # neu startet und die Box nicht immer wieder ansagt.
    signal.pause()


if __name__ == "__main__":
    main()
