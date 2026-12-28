"""Was die Box selbst sagt, bevor der Spielserver mit ihr spricht: beim Einschalten und beim Ausschalten.

Die Texte stehen in `announcements/texts.json` (Schlüssel → Sprache → Satz), fertig gesprochen liegen sie daneben als
`announcements/<sprache>/<schluessel>.wav`, damit sie auch ohne Netz gehen. Gesprochen werden sie mit der Stimme der
Box ausserhalb dieses Repos (der Spielserver hat die Stimme); ändert sich ein Text, die Dateien neu sprechen lassen.
`gesprochen.json` merkt sich, zu welchem Text eine Datei gehört. Fehlt eine Datei, liest `espeak-ng` den Text, sonst
bleibt es still (steht dann im Journal). Die Ansage `einrichten` nennt den Hotspot (`einrichtung.HOTSPOT_SSID`), `aus`
ist für das Ausschalten mit dem Drehregler gedacht und noch nicht benutzt.

Der Klang vor der Ansage entsteht im Code (`klang_wav`), ohne Datei aus fremder Quelle.
"""

import io
import json
import logging
import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path

log = logging.getLogger(__name__)

ORDNER = Path(__file__).resolve().parents[2] / "announcements"
FELDER = 5  # Feld 1 ist der Skalde, 2 bis 5 die Arvlinge; Feld n liest Kanal n - 1 des Verteilers

TEXTE: dict[str, dict[str, str]] = json.loads((ORDNER / "texts.json").read_text(encoding="utf-8"))


def datei(schluessel: str, sprache: str = "de", ordner: Path = ORDNER) -> Path:
    return ordner / sprache / f"{schluessel}.wav"


def klang_wav(rate: int = 22050) -> bytes:
    """Ein kurzer, heller Dreiklang aufwärts (C-Dur, etwa 0.9 s), jeder Ton klingt weich aus wie eine Glocke."""
    toene = [(523.25, 0.0), (659.25, 0.12), (783.99, 0.24)]  # c'' e'' g''
    dauer = 0.9
    proben = []
    for i in range(int(dauer * rate)):
        t = i / rate
        wert = 0.0
        for frequenz, beginn in toene:
            if t >= beginn:
                d = t - beginn
                huelle = min(1.0, d / 0.01) * math.exp(-d * 4.5)  # kurzer Anschlag, dann ausklingen
                wert += huelle * (math.sin(2 * math.pi * frequenz * d) + 0.3 * math.sin(4 * math.pi * frequenz * d))
        ausblenden = min(1.0, (dauer - t) / 0.05)
        proben.append(int(max(-1.0, min(1.0, wert * 0.25 * ausblenden)) * 32767))
    puffer = io.BytesIO()
    with wave.open(puffer, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(proben)}h", *proben))
    return puffer.getvalue()


class Lautsprecher:
    """Spielt Klang und Sätze mit `aplay` (ALSA, Verstärker an I2S) und wartet, bis sie fertig sind."""

    def __init__(self, sprache: str = "de", ordner: Path = ORDNER):
        self.sprache = sprache if sprache in ("de", "en") else "de"
        self.ordner = ordner

    def _abspielen(self, pfad: Path) -> bool:
        if not shutil.which("aplay"):
            log.warning("aplay fehlt, %s bleibt still", pfad.name)
            return False
        ergebnis = subprocess.run(["aplay", "-q", str(pfad)], check=False)
        return ergebnis.returncode == 0

    def klang(self) -> None:
        pfad = self.ordner / "klang.wav"
        if not pfad.exists():
            try:
                pfad.parent.mkdir(parents=True, exist_ok=True)
                pfad.write_bytes(klang_wav())
            except OSError as fehler:  # z.B. Dateisystem schreibgeschützt (Overlay)
                log.warning("Klang lässt sich nicht anlegen: %s", fehler)
                return
        self._abspielen(pfad)

    def sage(self, schluessel: str) -> None:
        text = TEXTE[schluessel][self.sprache]
        log.info("Ansage %s: %s", schluessel, text)
        pfad = datei(schluessel, self.sprache, self.ordner)
        if pfad.exists() and self._abspielen(pfad):
            return
        if shutil.which("espeak-ng"):
            log.warning("%s fehlt, espeak-ng liest vor", pfad)
            subprocess.run(["espeak-ng", "-v", self.sprache, text], check=False)
        else:
            log.warning("%s fehlt und espeak-ng auch, die Ansage bleibt still", pfad)
