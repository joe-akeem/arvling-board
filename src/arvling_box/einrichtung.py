"""WLAN einrichten ohne SSH: `python3 -m arvling_box.einrichtung` (systemd `arvling-einrichtung`, als root).

Findet die Box nach dem Einschalten kein WLAN, spannt sie selbst eines auf (`HOTSPOT_SSID`, offen). Wer sich mit
dem Handy verbindet, bekommt die Einrichtungsseite angezeigt (Captive Portal: der DNS des Hotspots zeigt jede
Adresse auf die Box, siehe pi/image/). Dort wählt man das WLAN des Hauses und gibt das Passwort ein; dann
schaltet die Box den Hotspot ab und verbindet sich. Klappt das nicht, ist der Hotspot gleich wieder da, die Seite
nennt den Fehler.

Auf derselben Seite, je nur solange es noch nicht gesetzt ist:
- das SSH-Passwort für den Benutzer `pi` (für Bastler; ab Werk kann sich niemand anmelden, ein Standardpasswort
  gibt es absichtlich nicht)
- Box-ID und Code (bis das Koppeln mit Kurzcode kommt)

Ablauf (`laufen`): Ist die Box verbunden (WLAN oder Kabel), wartet der Dienst. Fehlt die Verbindung `WARTEN` lang
(ohne gespeichertes WLAN sofort), geht der Hotspot an. Besucht ihn `RUHE` lang niemand und gibt es ein
gespeichertes WLAN, versucht die Box es damit noch einmal (der Router war vielleicht nur kurz weg).

Die Seite läuft nur, solange der Hotspot an ist, und nur auf seiner Adresse; im WLAN des Hauses ist sie nicht da.
Solange der Hotspot an ist, liegt `MARKE`; daran erkennt der Box-Dienst, dass er «einrichten» ansagen soll.
"""

import html
import logging
import os
import queue
import re
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Protocol
from urllib.parse import parse_qs

log = logging.getLogger(__name__)

HOTSPOT_SSID = "Arvling-Runenkreis"  # so steht es auch in der Ansage «einrichten» (ansagen.py)
HOTSPOT_PROFIL = "arvling-einrichtung"
ADRESSE = "10.42.0.1"  # Standard von NetworkManager für «shared»
SCHNITTSTELLE = "wlan0"
MARKE = Path("/run/arvling-einrichtung")
ENV = Path("/etc/arvling-box.env")
SSH_BENUTZER = "pi"
DIENST = "arvling-box"

WARTEN = 45.0  # Sekunden ohne Verbindung, bevor der Hotspot angeht (der Box-Dienst sagt «kein WLAN» erst nach 60 s)
RUHE = 300.0  # so lange ohne Besuch, dann noch einmal das gespeicherte WLAN versuchen
PAUSE = 5.0
NACHLAUF = 3.0  # die Antwortseite soll noch beim Handy ankommen, bevor der Hotspot abschaltet

LAENDER = ["CH", "DE", "AT", "LI", "FR", "IT", "NL", "BE", "LU", "GB", "US"]


@dataclass
class Netz:
    ssid: str
    signal: int
    gesichert: bool


@dataclass
class Auftrag:
    ssid: str
    passwort: str


class Netzwerk(Protocol):
    def verbunden(self) -> bool: ...

    def gespeichert(self) -> list[str]: ...  # Namen der gespeicherten WLAN-Profile (ohne den Hotspot)

    def suchen(self) -> list[Netz]: ...

    def hotspot_an(self) -> None: ...

    def hotspot_aus(self) -> None: ...

    def verbinden(self, ssid: str, passwort: str) -> bool: ...

    def gespeicherte_versuchen(self) -> bool: ...


# --- nmcli -------------------------------------------------------------------------------------------------------


def felder(zeile: str) -> list[str]:
    """Eine Zeile von `nmcli -t`: Felder mit «:» getrennt, «:» und «\\» im Wert mit «\\» davor."""
    teile, aktuell, i = [], [], 0
    while i < len(zeile):
        z = zeile[i]
        if z == "\\" and i + 1 < len(zeile):
            aktuell.append(zeile[i + 1])
            i += 2
            continue
        if z == ":":
            teile.append("".join(aktuell))
            aktuell = []
        else:
            aktuell.append(z)
        i += 1
    teile.append("".join(aktuell))
    return teile


def netze_lesen(ausgabe: str) -> list[Netz]:
    """`nmcli -t -f SSID,SIGNAL,SECURITY dev wifi list`: jedes WLAN einmal (das stärkste), ohne versteckte und den
    eigenen Hotspot, nach Signal sortiert."""
    beste: dict[str, Netz] = {}
    for zeile in ausgabe.splitlines():
        teile = felder(zeile)
        if len(teile) < 3 or not teile[0] or teile[0] == HOTSPOT_SSID:
            continue
        try:
            signal = int(teile[1])
        except ValueError:
            signal = 0
        netz = Netz(teile[0], signal, teile[2] not in ("", "--"))
        if netz.ssid not in beste or beste[netz.ssid].signal < signal:
            beste[netz.ssid] = netz
    return sorted(beste.values(), key=lambda n: -n.signal)


class NetworkManager:
    """Die echten Schritte mit `nmcli` (NetworkManager, Standard in Raspberry Pi OS)."""

    def _nmcli(self, *argumente: str, warten: int | None = None, pruefen: bool = True) -> str:
        befehl = ["nmcli"] + (["--wait", str(warten)] if warten else []) + list(argumente)
        ergebnis = subprocess.run(befehl, capture_output=True, text=True, check=False)
        if pruefen and ergebnis.returncode != 0:
            raise RuntimeError(f"nmcli {argumente[0]} {argumente[1] if len(argumente) > 1 else ''}: "
                               f"{ergebnis.stderr.strip()}")  # fmt: skip
        return ergebnis.stdout

    def verbunden(self) -> bool:
        for zeile in self._nmcli("-t", "-f", "TYPE,STATE,CONNECTION", "device").splitlines():
            typ, zustand, profil = (felder(zeile) + ["", "", ""])[:3]
            if typ in ("wifi", "ethernet") and zustand == "connected" and profil != HOTSPOT_PROFIL:
                return True
        return False

    def gespeichert(self) -> list[str]:
        namen = []
        for zeile in self._nmcli("-t", "-f", "NAME,TYPE", "connection", "show").splitlines():
            name, typ = (felder(zeile) + ["", ""])[:2]
            if typ == "802-11-wireless" and name != HOTSPOT_PROFIL:
                namen.append(name)
        return namen

    def suchen(self) -> list[Netz]:
        try:
            return netze_lesen(self._nmcli("-t", "-f", "SSID,SIGNAL,SECURITY", "device", "wifi", "list",
                                           "--rescan", "yes"))  # fmt: skip
        except RuntimeError as fehler:
            log.warning("WLAN-Suche: %s", fehler)
            return []

    def hotspot_an(self) -> None:
        self._nmcli("connection", "delete", HOTSPOT_PROFIL, pruefen=False)
        self._nmcli("connection", "add", "type", "wifi", "ifname", SCHNITTSTELLE, "con-name", HOTSPOT_PROFIL,
                    "autoconnect", "no", "ssid", HOTSPOT_SSID, "802-11-wireless.mode", "ap",
                    "802-11-wireless.band", "bg", "ipv4.method", "shared", "ipv4.addresses", f"{ADRESSE}/24",
                    "ipv6.method", "disabled")  # fmt: skip
        self._nmcli("connection", "up", HOTSPOT_PROFIL, warten=30)

    def hotspot_aus(self) -> None:
        self._nmcli("connection", "down", HOTSPOT_PROFIL, pruefen=False)

    def verbinden(self, ssid: str, passwort: str) -> bool:
        self._nmcli("connection", "delete", ssid, pruefen=False)  # altes Profil mit altem Passwort
        argumente = ["device", "wifi", "connect", ssid, "ifname", SCHNITTSTELLE, "name", ssid]
        if passwort:
            argumente += ["password", passwort]
        try:
            self._nmcli(*argumente, warten=45)
        except RuntimeError as fehler:
            log.warning("Verbinden mit %s: %s", ssid, fehler)
            self._nmcli("connection", "delete", ssid, pruefen=False)
            return False
        # Nach einem Stromausfall ist der Router oft später da als die Box: nie aufgeben
        self._nmcli("connection", "modify", ssid, "connection.autoconnect-retries", "0", pruefen=False)
        return True

    def gespeicherte_versuchen(self) -> bool:
        for name in self.gespeichert():
            try:
                self._nmcli("connection", "up", name, warten=30)
                return True
            except RuntimeError as fehler:
                log.info("Gespeichertes WLAN %s: %s", name, fehler)
        return False


# --- Einstellungen auf der Box -------------------------------------------------------------------------------------


def env_lesen(text: str) -> dict[str, str]:
    werte = {}
    for zeile in text.splitlines():
        if "=" in zeile and not zeile.lstrip().startswith("#"):
            schluessel, wert = zeile.split("=", 1)
            werte[schluessel.strip()] = wert.strip()
    return werte


def env_setzen(text: str, neu: dict[str, str]) -> str:
    """Setzt Werte in einer Env-Datei; Kommentare und Reihenfolge bleiben, fehlende Schlüssel kommen ans Ende."""
    offen = dict(neu)
    zeilen = []
    for zeile in text.splitlines():
        schluessel = zeile.split("=", 1)[0].strip() if "=" in zeile and not zeile.lstrip().startswith("#") else None
        if schluessel in offen:
            zeilen.append(f"{schluessel}={offen.pop(schluessel)}")
        else:
            zeilen.append(zeile)
    zeilen += [f"{k}={v}" for k, v in offen.items()]
    return "\n".join(zeilen) + "\n"


class Box:
    """Was die Seite ausser dem WLAN auf der Box einstellt (als root)."""

    def __init__(self, env: Path = ENV):
        self.env = env

    def einstellungen(self) -> dict[str, str]:
        try:
            return env_lesen(self.env.read_text())
        except OSError:
            return {}

    def box_setzen(self, box_id: str, code: str) -> None:
        alt = self.env.read_text() if self.env.exists() else ""
        self.env.write_text(env_setzen(alt, {"ARVLING_BOX_ID": box_id, "ARVLING_CODE": code}))
        self.env.chmod(0o600)

    def ssh_offen(self) -> bool:
        """Hat `pi` noch kein Passwort? (`passwd -S`: P = gesetzt, L = gesperrt, NP = leer)"""
        ergebnis = subprocess.run(["passwd", "-S", SSH_BENUTZER], capture_output=True, text=True, check=False)
        teile = ergebnis.stdout.split()
        return ergebnis.returncode == 0 and len(teile) > 1 and teile[1] != "P"

    def ssh_setzen(self, passwort: str) -> None:
        subprocess.run(["chpasswd"], input=f"{SSH_BENUTZER}:{passwort}\n", text=True, check=True)

    def land_setzen(self, land: str) -> None:
        subprocess.run(["raspi-config", "nonint", "do_wifi_country", land], check=False)

    def dienst_neu_starten(self) -> None:
        subprocess.run(["systemctl", "restart", DIENST], check=False)


# --- Seite ---------------------------------------------------------------------------------------------------------

TEXTE = {
    "de": {
        "titel": "Runenkreis einrichten",
        "einleitung": "Wählt das WLAN, mit dem sich der Runenkreis verbinden soll. Er kennt nur 2.4 GHz: Zeigt "
        "euer Router zwei Netze, nehmt das ohne «5G».",
        "wlan": "WLAN",
        "anderes": "Anderes WLAN (versteckt) …",
        "name": "Name des WLANs",
        "passwort": "Passwort des WLANs",
        "land": "Land",
        "box": "Box-ID und Code",
        "box_hilfe": "Stehen auf der Unterseite des Runenkreises. Selbst gebaut? Dann leer lassen.",
        "box_id": "Box-ID",
        "code": "Code",
        "bastler": "Für Bastler: Anmelden mit SSH",
        "bastler_hilfe": "Legt ein Passwort für den Benutzer pi fest, dann geht danach im selben WLAN: ssh "
        "pi@arvling-box.local. Ohne Passwort kann sich niemand anmelden. Festlegen geht hier nur einmal.",
        "ssh_passwort": "Passwort für pi (mindestens 8 Zeichen)",
        "senden": "Verbinden",
        "fehler_ssid": "Bitte ein WLAN wählen.",
        "fehler_passwort": "Das Passwort eines WLANs hat 8 bis 63 Zeichen.",
        "fehler_ssh": "Das Passwort für pi braucht mindestens 8 Zeichen.",
        "fehler_box": "Box-ID und Code gehören zusammen: bitte beide eintragen oder beide leer lassen.",
        "fehler_verbinden": "Mit «{ssid}» hat es nicht geklappt. Stimmt das Passwort? Ist das WLAN in Reichweite?",
        "verbinde_titel": "Der Runenkreis verbindet sich",
        "verbinde": "Der Runenkreis verbindet sich jetzt mit «{ssid}». Das WLAN «{hotspot}» verschwindet dabei, "
        "euer Handy wechselt von selbst zurück. Klappt es, hört ihr nach einer Weile «Der Runenkreis ist erwacht». "
        "Sonst ist «{hotspot}» in etwa einer Minute wieder da; verbindet euch dann noch einmal, hier steht, was "
        "fehlte.",
    },
    "en": {
        "titel": "Set up the rune circle",
        "einleitung": "Choose the Wi-Fi network the rune circle should join. It only knows 2.4 GHz: if your "
        "router shows two networks, take the one without «5G».",
        "wlan": "Wi-Fi network",
        "anderes": "Other network (hidden) …",
        "name": "Network name",
        "passwort": "Wi-Fi password",
        "land": "Country",
        "box": "Box ID and code",
        "box_hilfe": "Printed underneath the rune circle. Built it yourself? Leave them empty.",
        "box_id": "Box ID",
        "code": "Code",
        "bastler": "For makers: log in with SSH",
        "bastler_hilfe": "Set a password for the user pi, then on the same network: ssh pi@arvling-box.local. "
        "Without a password nobody can log in. This can only be set here once.",
        "ssh_passwort": "Password for pi (at least 8 characters)",
        "senden": "Connect",
        "fehler_ssid": "Please choose a network.",
        "fehler_passwort": "A Wi-Fi password has 8 to 63 characters.",
        "fehler_ssh": "The password for pi needs at least 8 characters.",
        "fehler_box": "Box ID and code belong together: please enter both or leave both empty.",
        "fehler_verbinden": "Joining «{ssid}» didn't work. Is the password right? Is the network in range?",
        "verbinde_titel": "The rune circle is connecting",
        "verbinde": "The rune circle is now joining «{ssid}». The network «{hotspot}» disappears, your phone "
        "switches back by itself. If it works, you'll hear «The rune circle is awake» after a while. Otherwise "
        "«{hotspot}» is back in about a minute; join it again and this page tells you what was missing.",
    },
}

STIL = """
body{margin:0;font:17px/1.45 system-ui,sans-serif;background:#f3e7cf;color:#3b2a14}
main{max-width:30rem;margin:0 auto;padding:1.2rem}
h1{font-size:1.5rem;margin:.4rem 0 1rem}
label{display:block;margin:1rem 0 .3rem;font-weight:600}
input,select{box-sizing:border-box;width:100%;font:inherit;padding:.55rem;border:1px solid #a08560;border-radius:6px;
background:#fffaf0;color:inherit}
button{margin-top:1.4rem;width:100%;font:inherit;font-weight:700;padding:.75rem;border:0;border-radius:6px;
background:#7a3e12;color:#fffaf0}
details{margin-top:1.4rem;border-top:1px solid #c9b48f;padding-top:.6rem}
summary{font-weight:600;cursor:pointer}
.hilfe{font-size:.92rem;opacity:.85;margin:.3rem 0}
.fehler{background:#f6d2c4;border-left:4px solid #a3341b;padding:.6rem .8rem;margin:1rem 0}
"""


@dataclass
class Zustand:
    """Was die Seite zeigt und was der Ablauf von ihr bekommt; die Seite läuft in eigenen Threads."""

    sprache: str = "de"
    netze: list[Netz] = field(default_factory=list)
    fehler: str | None = None
    besucht: float = 0.0
    auftraege: "queue.Queue[Auftrag]" = field(default_factory=queue.Queue)


def _seite(titel: str, inhalt: str, sprache: str) -> bytes:
    return (f'<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(titel)}</title>'
            f"<style>{STIL}</style></head><body><main><h1>{html.escape(titel)}</h1>{inhalt}</main></body></html>"
            ).encode()  # fmt: skip


def formular(zustand: Zustand, box: Box, fehler: str | None = None, eingabe: dict[str, str] | None = None) -> bytes:
    t = TEXTE[zustand.sprache]
    e = eingabe or {}
    wert = lambda k: html.escape(e.get(k, ""), quote=True)  # noqa: E731
    teile = [f"<p>{html.escape(t['einleitung'])}</p>"]
    for meldung in (fehler, zustand.fehler):
        if meldung:
            teile.append(f'<p class="fehler">{html.escape(meldung)}</p>')
    optionen = "".join(
        f'<option value="{html.escape(n.ssid, quote=True)}"{" selected" if e.get("ssid") == n.ssid else ""}>'
        f"{html.escape(n.ssid)}{' 🔒' if n.gesichert else ''}</option>"
        for n in zustand.netze
    )
    teile.append(
        f'<form method="post" action="/"><label for="ssid">{t["wlan"]}</label><select id="ssid" name="ssid">'
        f'{optionen}<option value="">{t["anderes"]}</option></select>'
        f'<label for="ssid_anders">{t["name"]}</label>'
        f'<input id="ssid_anders" name="ssid_anders" autocapitalize="none" value="{wert("ssid_anders")}">'
        f'<label for="passwort">{t["passwort"]}</label>'
        f'<input id="passwort" name="passwort" type="password" autocomplete="off">'
        f'<label for="land">{t["land"]}</label><select id="land" name="land">'
        + "".join(f'<option{" selected" if l == e.get("land", "CH") else ""}>{l}</option>' for l in LAENDER)
        + "</select>"
    )
    if not box.einstellungen().get("ARVLING_BOX_ID"):
        teile.append(
            f'<details{" open" if e.get("box_id") else ""}><summary>{t["box"]}</summary>'
            f'<p class="hilfe">{t["box_hilfe"]}</p>'
            f'<label for="box_id">{t["box_id"]}</label>'
            f'<input id="box_id" name="box_id" autocapitalize="characters" value="{wert("box_id")}">'
            f'<label for="code">{t["code"]}</label>'
            f'<input id="code" name="code" autocapitalize="characters" value="{wert("code")}"></details>'
        )
    if box.ssh_offen():
        teile.append(
            f'<details><summary>{t["bastler"]}</summary><p class="hilfe">{html.escape(t["bastler_hilfe"])}</p>'
            f'<label for="ssh">{t["ssh_passwort"]}</label>'
            f'<input id="ssh" name="ssh" type="password" autocomplete="new-password"></details>'
        )
    teile.append(f'<button type="submit">{t["senden"]}</button></form>')
    return _seite(t["titel"], "".join(teile), zustand.sprache)


def pruefen(eingabe: dict[str, str], sprache: str = "de") -> tuple[Auftrag | None, str | None]:
    """Prüft das Formular; gibt den Auftrag oder den Fehler zurück."""
    t = TEXTE[sprache]
    ssid = (eingabe.get("ssid") or eingabe.get("ssid_anders") or "").strip()
    passwort = eingabe.get("passwort", "")
    if not ssid or len(ssid.encode()) > 32:
        return None, t["fehler_ssid"]
    if passwort and not 8 <= len(passwort) <= 63:
        return None, t["fehler_passwort"]
    if eingabe.get("ssh") and len(eingabe["ssh"]) < 8:
        return None, t["fehler_ssh"]
    if bool(eingabe.get("box_id", "").strip()) != bool(eingabe.get("code", "").strip()):
        return None, t["fehler_box"]
    if eingabe.get("land", "CH") not in LAENDER:
        eingabe["land"] = "CH"
    return Auftrag(ssid, passwort), None


def anwenden(eingabe: dict[str, str], box: Box) -> bool:
    """Land, SSH-Passwort und Box-ID setzen, bevor die Box sich verbindet; True, wenn der Box-Dienst die neue Box-ID
    nach dem Verbinden lesen muss."""
    box.land_setzen(eingabe.get("land", "CH"))
    if eingabe.get("ssh") and box.ssh_offen():
        box.ssh_setzen(eingabe["ssh"])
        log.info("SSH-Passwort für %s gesetzt", SSH_BENUTZER)
    box_id, code = eingabe.get("box_id", "").strip(), eingabe.get("code", "").strip()
    if box_id and not box.einstellungen().get("ARVLING_BOX_ID"):
        box.box_setzen(box_id, code)
        log.info("Box-ID %s eingetragen", box_id)
        return True
    return False


def handler(zustand: Zustand, box: Box, uhr: Callable[[], float], neu_starten: threading.Event):
    class Seite(BaseHTTPRequestHandler):
        def _antworten(self, status: int, inhalt: bytes = b"", ort: str | None = None) -> None:
            self.send_response(status)
            if ort:
                self.send_header("Location", ort)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(inhalt)))
            self.end_headers()
            self.wfile.write(inhalt)

        def do_GET(self) -> None:  # noqa: N802
            zustand.besucht = uhr()
            # Jede andere Adresse (Prüfung der Handys auf ein Captive Portal) leitet auf die Seite um
            if self.path != "/" or self.headers.get("Host", ADRESSE) != ADRESSE:
                self._antworten(302, ort=f"http://{ADRESSE}/")
                return
            self._antworten(200, formular(zustand, box))

        def do_POST(self) -> None:  # noqa: N802
            zustand.besucht = uhr()
            laenge = min(int(self.headers.get("Content-Length") or 0), 10_000)
            roh = parse_qs(self.rfile.read(laenge).decode(errors="replace"), keep_blank_values=True)
            eingabe = {k: v[0] for k, v in roh.items()}
            auftrag, fehler = pruefen(eingabe, zustand.sprache)
            if auftrag is None:
                self._antworten(200, formular(zustand, box, fehler, eingabe))
                return
            if anwenden(eingabe, box):
                neu_starten.set()
            t = TEXTE[zustand.sprache]
            text = t["verbinde"].format(ssid=auftrag.ssid, hotspot=HOTSPOT_SSID)
            self._antworten(200, _seite(t["verbinde_titel"], f"<p>{html.escape(text)}</p>", zustand.sprache))
            zustand.auftraege.put(auftrag)

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            log.debug("Seite: " + format, *args)

    return Seite


# --- Ablauf --------------------------------------------------------------------------------------------------------


class Server(Protocol):
    def starten(self) -> None: ...

    def stoppen(self) -> None: ...


class Webseite:
    """Die Seite auf der Adresse des Hotspots, nur solange er läuft."""

    def __init__(self, zustand: Zustand, box: Box, uhr: Callable[[], float], neu_starten: threading.Event):
        self.zustand, self.box, self.uhr, self.neu_starten = zustand, box, uhr, neu_starten
        self.server: ThreadingHTTPServer | None = None

    def starten(self) -> None:
        self.server = ThreadingHTTPServer((ADRESSE, 80), handler(self.zustand, self.box, self.uhr, self.neu_starten))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stoppen(self) -> None:
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None


def hotspot(netz: Netzwerk, seite: Server, zustand: Zustand, marke: Path, uhr: Callable[[], float],
            schlafen: Callable[[float], None]) -> Auftrag | None:  # fmt: skip
    """Hotspot und Seite an, bis jemand ein WLAN eingibt oder lange niemand kommt; danach beides wieder aus."""
    zustand.netze = netz.suchen()  # vorher suchen: im Hotspot sieht der Pi 3 keine anderen WLANs
    netz.hotspot_an()
    log.info("Hotspot %s an, %d WLANs in Reichweite", HOTSPOT_SSID, len(zustand.netze))
    try:
        seite.starten()
        marke.touch()
        zustand.besucht = uhr()
        while True:
            try:
                auftrag = zustand.auftraege.get_nowait()
            except queue.Empty:
                auftrag = None
            if auftrag:
                schlafen(NACHLAUF)
                return auftrag
            if uhr() - zustand.besucht >= RUHE and netz.gespeichert():
                log.info("Niemand eingerichtet, versuche das gespeicherte WLAN")
                return None
            schlafen(1.0)
    finally:
        seite.stoppen()
        marke.unlink(missing_ok=True)
        netz.hotspot_aus()


def laufen(netz: Netzwerk, seite: Server, zustand: Zustand, marke: Path = MARKE,
           nach_verbinden: Callable[[], None] = lambda: None, uhr: Callable[[], float] = time.monotonic,
           schlafen: Callable[[float], None] = time.sleep, runden: int | None = None) -> None:  # fmt: skip
    """Wacht über die Verbindung; `runden` begrenzt die Durchläufe (für Tests)."""
    offline_seit: float | None = uhr()
    while runden is None or runden > 0:
        if runden is not None:
            runden -= 1
        if netz.verbunden():
            offline_seit = None
            schlafen(PAUSE)
            continue
        if offline_seit is None:
            offline_seit = uhr()
        if netz.gespeichert() and uhr() - offline_seit < WARTEN:
            schlafen(PAUSE)
            continue
        auftrag = hotspot(netz, seite, zustand, marke, uhr, schlafen)
        if auftrag is None:
            netz.gespeicherte_versuchen()
            continue
        if netz.verbinden(auftrag.ssid, auftrag.passwort):
            log.info("Verbunden mit %s", auftrag.ssid)
            zustand.fehler = None
            nach_verbinden()
        else:
            zustand.fehler = TEXTE[zustand.sprache]["fehler_verbinden"].format(ssid=auftrag.ssid)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s", stream=sys.stdout)
    box = Box()
    sprache = os.environ.get("ARVLING_SPRACHE") or box.einstellungen().get("ARVLING_SPRACHE", "de")
    zustand = Zustand(sprache=sprache if sprache in TEXTE else "de")
    neu_starten = threading.Event()

    def nach_verbinden() -> None:
        if neu_starten.is_set():  # neue Box-ID: der Box-Dienst liest sie nur beim Start
            neu_starten.clear()
            box.dienst_neu_starten()

    MARKE.unlink(missing_ok=True)
    laufen(NetworkManager(), Webseite(zustand, box, time.monotonic, neu_starten), zustand,
           nach_verbinden=nach_verbinden)  # fmt: skip


if __name__ == "__main__":
    main()
