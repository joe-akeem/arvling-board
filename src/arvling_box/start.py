"""Ansage beim Start: Die Box sagt, wann sie bereit ist, und sonst, was fehlt.

Der Pi braucht etwa eine Minute bis er läuft, ohne Bildschirm sieht man das nicht. Sobald der Dienst läuft, prüft
er die Leser (einmal), dann Netz, Spielserver und Kopplung (bis es geht):

- alles da: Klang und «Der Runenkreis ist erwacht …»
- nicht gekoppelt: Klang und der Hinweis aufs Koppeln; die Sitzung läuft trotzdem (der Spielserver sagt es bei jeder
  Figur wieder, und nach dem Koppeln im Portal spielt die Box sofort)
- Hotspot zum Einrichten an (`einrichtung.py`, ohne bekanntes WLAN): sagt, mit welchem WLAN sich das Handy
  verbinden soll, ohne die Frist abzuwarten
- Software zu alt für den Spielserver (HTTP 426, Protokollversion in `protocol/`): eigene Ansage, sonst wie «Server
  weg»
- kein Netz (erst nach `NETZ_FRIST`, WLAN braucht nach dem Booten etwas) oder Server nicht erreichbar: eigene Ansage,
  höchstens `WIEDERHOLUNGEN` Mal im Abstand von `WIEDERHOLEN_NACH`, danach prüft die Box still weiter; geht es
  wieder, kommt die Ansage «bereit»
- fehlende Leser sagt sie vor der ersten Ansage, einmal pro Feld (alle fehlen: ein Satz für alle)
"""

import json
import logging
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from arvling_box import einrichtung
from arvling_box.ansagen import FELDER

log = logging.getLogger(__name__)

NETZ_FRIST = 60.0  # Sekunden nach dem Start des Dienstes, bevor «kein WLAN» kommt (der Hotspot kommt nach 45 s)
PAUSE = 5.0  # zwischen zwei Versuchen
WIEDERHOLEN_NACH = 120.0
WIEDERHOLUNGEN = 3
ZEIT_ANMELDEN = 20.0  # die Anmeldung fragt das Portal, das dauert manchmal etwas
PROTOKOLL = 1  # Version des Protokolls (protocol/, arvling_protocol.VERSION), geht mit der Anmeldung zum Spielserver
VERSION_DATEI = Path(__file__).resolve().parents[2] / "VERSION"  # im Image /opt/arvling/VERSION (Datum des Images)


def software_version() -> str:
    try:
        return VERSION_DATEI.read_text(encoding="utf-8").strip() or "dev"
    except OSError:
        return "dev"  # aus dem Repo gestartet


class ServerWeg(Exception):
    """Spielserver nicht erreichbar, oder er kann die Box gerade nicht anmelden (Portal weg, 409)."""


class SoftwareAlt(ServerWeg):
    """Der Spielserver spricht die Protokollversion der Box nicht mehr (HTTP 426): Nur ein neues Image hilft."""


class Pruefer(Protocol):
    def netz(self) -> bool: ...

    def einrichtung(self) -> bool: ...  # läuft der Hotspot zum Einrichten?

    def fehlende_leser(self) -> list[int]: ...  # Felder 1 bis FELDER, deren Leser nicht antwortet

    def anmelden(self) -> dict: ...  # Antwort von POST /sessions; ServerWeg, wenn das nicht geht


class Sprecher(Protocol):
    def klang(self) -> None: ...

    def sage(self, schluessel: str) -> None: ...


@dataclass
class Ergebnis:
    zustand: str  # «bereit» oder «nicht_gekoppelt»
    sitzung: dict  # Antwort von POST /sessions: id, box, ...


def _verbinden(pruefer: Pruefer) -> tuple[str, dict | None]:
    if not pruefer.netz():
        return ("einrichten" if pruefer.einrichtung() else "kein_netz"), None
    try:
        sitzung = pruefer.anmelden()
    except ServerWeg as fehler:
        log.warning("Spielserver: %s", fehler)
        return ("software_alt" if isinstance(fehler, SoftwareAlt) else "server_weg"), None
    gekoppelt = (sitzung.get("box") or {}).get("gekoppelt", True)
    return ("bereit" if gekoppelt else "nicht_gekoppelt"), sitzung


def leser_ansagen(fehlend: list[int]) -> list[str]:
    if len(fehlend) >= FELDER:
        return ["leser_keine"]
    return [f"leser_fehlt_{n}" for n in sorted(fehlend)]


def starten(pruefer: Pruefer, sprecher: Sprecher, uhr: Callable[[], float] = time.monotonic,
            schlafen: Callable[[float], None] = time.sleep) -> Ergebnis:  # fmt: skip
    """Prüft und sagt an, bis die Box mit dem Spielserver verbunden ist; gibt die Sitzung zurück."""
    beginn = uhr()
    fehlend = pruefer.fehlende_leser()
    if fehlend:
        log.warning("Leser fehlen: Feld %s", ", ".join(map(str, fehlend)))
    offen = leser_ansagen(fehlend)  # noch nicht gesagt

    def ansage(zustand: str) -> None:
        nonlocal offen
        sprecher.klang()
        for schluessel in offen:
            sprecher.sage(schluessel)
        offen = []
        sprecher.sage(zustand)

    zuletzt, gesagt, gesagt_um = None, 0, 0.0
    while True:
        zustand, sitzung = _verbinden(pruefer)
        if sitzung is not None:
            ansage(zustand)
            return Ergebnis(zustand, sitzung)
        jetzt = uhr()
        if zustand == "kein_netz" and zuletzt == "einrichten":
            zustand = "einrichten"  # Hotspot kurz aus, während die Box ein WLAN versucht: kein neuer Satz
        if zustand == "kein_netz" and jetzt - beginn < NETZ_FRIST:
            schlafen(PAUSE)
            continue
        if zustand != zuletzt:
            log.warning("Beim Start: %s", zustand)
            zuletzt, gesagt = zustand, 0
        if gesagt < WIEDERHOLUNGEN and (gesagt == 0 or jetzt - gesagt_um >= WIEDERHOLEN_NACH):
            ansage(zustand)
            gesagt, gesagt_um = gesagt + 1, uhr()
        schlafen(PAUSE)


def anmeldung(box_id: str, code: str) -> dict:
    """Body von POST /sessions (protocol/schemas/session-request.json)."""
    return {"box_id": box_id, "code": code, "protocol": PROTOKOLL, "version": software_version()}


class Pi:
    """Die echten Prüfungen auf dem Pi: Netz, Leser hinter dem I2C-Verteiler, Anmeldung beim Spielserver."""

    def __init__(self, server: str, box_id: str, code: str):
        self.server = server.rstrip("/")
        self.box_id = box_id
        self.code = code

    def einrichtung(self) -> bool:
        return einrichtung.MARKE.exists()

    def netz(self) -> bool:
        """Gibt es eine Route ins Internet? Ein UDP-«connect» schickt nichts, braucht aber eine Route (WLAN oder Kabel)."""
        for familie, ziel in ((socket.AF_INET, "1.1.1.1"), (socket.AF_INET6, "2606:4700:4700::1111")):
            try:
                with socket.socket(familie, socket.SOCK_DGRAM) as s:
                    s.connect((ziel, 53))
                    return True
            except OSError:
                continue
        return False

    def fehlende_leser(self) -> list[int]:
        """Wie reader_test.py: Verteiler bei 0x70, Feld n an Kanal n - 1, PN532 bei 0x24."""
        alle = list(range(1, FELDER + 1))
        try:
            import adafruit_tca9548a
            import board
            import busio
            from adafruit_pn532.i2c import PN532_I2C
        except ImportError as fehler:
            log.error("Bibliotheken für die Leser fehlen: %s", fehler)
            return alle
        try:
            verteiler = adafruit_tca9548a.TCA9548A(busio.I2C(board.SCL, board.SDA))
        except (RuntimeError, OSError, ValueError) as fehler:
            log.error("I2C-Verteiler nicht gefunden: %s", fehler)
            return alle
        fehlend = []
        for feld in alle:
            try:
                pn = PN532_I2C(verteiler[feld - 1])
                _, version, revision, _ = pn.firmware_version
                pn.SAM_configuration()
                log.info("Feld %d: PN532, Firmware %s.%s", feld, version, revision)
            except (RuntimeError, OSError, ValueError) as fehler:
                log.warning("Feld %d: kein Leser (%s)", feld, fehler)
                fehlend.append(feld)
        return fehlend

    def anmelden(self) -> dict:
        if not self.box_id:  # frisch aus dem Image, ohne Box-ID: wie eine nicht gekoppelte Box
            return {"box": {"gekoppelt": False}}
        daten = json.dumps(anmeldung(self.box_id, self.code)).encode()
        anfrage = urllib.request.Request(f"{self.server}/sessions", data=daten, method="POST",
                                         headers={"Content-Type": "application/json"})  # fmt: skip
        try:
            with urllib.request.urlopen(anfrage, timeout=ZEIT_ANMELDEN) as antwort:
                return json.loads(antwort.read())
        except urllib.error.HTTPError as fehler:  # 409: Portal weg oder falscher Code (steht im Text)
            if fehler.code == 426:
                raise SoftwareAlt(f"426: {fehler.read().decode(errors='replace')[:300]}") from None
            raise ServerWeg(f"{fehler.code}: {fehler.read().decode(errors='replace')[:300]}") from None
        except (urllib.error.URLError, OSError, ValueError) as fehler:
            raise ServerWeg(str(fehler)) from None
