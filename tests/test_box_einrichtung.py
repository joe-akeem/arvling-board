"""WLAN einrichten über den Hotspot (src/arvling_box/einrichtung.py), ohne Pi: NetworkManager als Attrappe."""

import pytest

from arvling_box import einrichtung
from arvling_box.einrichtung import Auftrag, Netz, Zustand, env_lesen, env_setzen, felder, netze_lesen


def test_felder_mit_maskierten_doppelpunkten():
    assert felder(r"Haus\:WLAN:72:WPA2") == ["Haus:WLAN", "72", "WPA2"]
    assert felder(r"a\\b::") == ["a\\b", "", ""]


def test_netze_einmal_nach_signal_ohne_versteckte_und_hotspot():
    ausgabe = "\n".join(["Haus:40:WPA2", "Haus:80:WPA2", ":90:WPA2", "Gast:60:", f"{einrichtung.HOTSPOT_SSID}:99:"])
    assert netze_lesen(ausgabe) == [Netz("Haus", 80, True), Netz("Gast", 60, False)]


def test_env_setzen_behaelt_kommentare_und_ergaenzt():
    alt = "# Vorlage\nARVLING_SERVER=https://arvling.com\nARVLING_BOX_ID=\nARVLING_SPRACHE=de\n"
    neu = env_setzen(alt, {"ARVLING_BOX_ID": "AB12", "ARVLING_CODE": "XY"})
    assert neu.startswith("# Vorlage\n")
    assert env_lesen(neu) == {"ARVLING_SERVER": "https://arvling.com", "ARVLING_BOX_ID": "AB12",
                              "ARVLING_SPRACHE": "de", "ARVLING_CODE": "XY"}  # fmt: skip


@pytest.mark.parametrize(
    ("eingabe", "fehler"),
    [
        ({"ssid": "", "ssid_anders": ""}, "fehler_ssid"),
        ({"ssid": "Haus", "passwort": "kurz"}, "fehler_passwort"),
        ({"ssid": "Haus", "ssh": "1234"}, "fehler_ssh"),
        ({"ssid": "Haus", "box_id": "AB12", "code": ""}, "fehler_box"),
    ],
)
def test_pruefen_fehler(eingabe, fehler):
    assert einrichtung.pruefen(eingabe) == (None, einrichtung.TEXTE["de"][fehler])


def test_pruefen_verstecktes_wlan_ohne_passwort():
    assert einrichtung.pruefen({"ssid": "", "ssid_anders": " Keller ", "passwort": ""}) == (Auftrag("Keller", ""), None)


class Uhr:
    def __init__(self):
        self.jetzt = 0.0

    def __call__(self) -> float:
        return self.jetzt

    def schlafen(self, sekunden: float) -> None:
        self.jetzt += sekunden


class Netzwerk:
    def __init__(self, uhr, gespeichert=(), klappt=True):
        self.uhr, self.profile, self.klappt = uhr, list(gespeichert), klappt
        self.ist_verbunden, self.hotspot, self.schritte = False, False, []

    def verbunden(self):
        return self.ist_verbunden

    def gespeichert(self):
        return self.profile

    def suchen(self):
        return [Netz("Haus", 70, True)]

    def hotspot_an(self):
        self.hotspot = True
        self.schritte.append((self.uhr(), "hotspot_an"))

    def hotspot_aus(self):
        self.hotspot = False
        self.schritte.append((self.uhr(), "hotspot_aus"))

    def verbinden(self, ssid, passwort):
        self.schritte.append((self.uhr(), f"verbinden {ssid}"))
        self.ist_verbunden = self.klappt
        return self.klappt

    def gespeicherte_versuchen(self):
        self.schritte.append((self.uhr(), "gespeicherte"))
        return False


class Seite:
    """Statt der Webseite: gibt bei einem bestimmten Start des Hotspots (`bei`) einen Auftrag ein."""

    def __init__(self, zustand, marke, auftraege=()):
        self.zustand, self.marke, self.auftraege, self.laeuft = zustand, marke, list(auftraege), False

    def starten(self):
        self.laeuft = True
        if self.auftraege:
            self.zustand.auftraege.put(self.auftraege.pop(0))

    def stoppen(self):
        assert self.marke.exists()  # die Marke liegt, solange die Seite läuft
        self.laeuft = False


def test_ohne_gespeichertes_wlan_sofort_hotspot_dann_verbunden(tmp_path):
    uhr, marke, zustand = Uhr(), tmp_path / "marke", Zustand()
    netz, seite = Netzwerk(uhr), Seite(zustand, marke, [Auftrag("Haus", "geheim123")])
    erledigt = []
    einrichtung.laufen(netz, seite, zustand, marke, nach_verbinden=lambda: erledigt.append(1), uhr=uhr,
                       schlafen=uhr.schlafen, runden=3)  # fmt: skip
    assert [s for _, s in netz.schritte] == ["hotspot_an", "hotspot_aus", "verbinden Haus"]
    assert netz.schritte[0][0] == 0 and erledigt == [1] and not marke.exists() and zustand.netze


def test_mit_gespeichertem_wlan_erst_warten(tmp_path):
    uhr, marke, zustand = Uhr(), tmp_path / "marke", Zustand()
    netz = Netzwerk(uhr, gespeichert=["Haus"])
    einrichtung.laufen(netz, Seite(zustand, marke, [Auftrag("Haus", "geheim123")]), zustand, marke, uhr=uhr,
                       schlafen=uhr.schlafen, runden=20)  # fmt: skip
    assert netz.schritte[0] == (einrichtung.WARTEN, "hotspot_an")


def test_falsches_passwort_hotspot_wieder_mit_fehler(tmp_path):
    uhr, marke, zustand = Uhr(), tmp_path / "marke", Zustand()
    netz = Netzwerk(uhr, klappt=False)
    seite = Seite(zustand, marke, [Auftrag("Haus", "falsch123"), Auftrag("Haus", "richtig123")])
    fehler_beim_start = []
    starten = seite.starten
    seite.starten = lambda: fehler_beim_start.append(zustand.fehler) or starten()
    einrichtung.laufen(netz, seite, zustand, marke, uhr=uhr, schlafen=uhr.schlafen, runden=2)
    assert [s for _, s in netz.schritte] == ["hotspot_an", "hotspot_aus", "verbinden Haus"] * 2
    assert fehler_beim_start[0] is None and "Haus" in fehler_beim_start[1]


def test_ohne_besuch_gespeichertes_wlan_noch_einmal(tmp_path):
    uhr, marke, zustand = Uhr(), tmp_path / "marke", Zustand()
    netz = Netzwerk(uhr, gespeichert=["Haus"])
    einrichtung.laufen(netz, Seite(zustand, marke), zustand, marke, uhr=uhr, schlafen=uhr.schlafen, runden=10)
    an, aus, nochmal = netz.schritte[:3]
    assert an[1] == "hotspot_an" and aus[1] == "hotspot_aus" and nochmal[1] == "gespeicherte"
    assert aus[0] - an[0] >= einrichtung.RUHE


class Box:
    def __init__(self, box_id="", ssh_offen=True):
        self.werte = {"ARVLING_BOX_ID": box_id}
        self.offen, self.gesetzt = ssh_offen, []

    def einstellungen(self):
        return self.werte

    def ssh_offen(self):
        return self.offen

    def ssh_setzen(self, passwort):
        self.gesetzt.append(("ssh", passwort))

    def box_setzen(self, box_id, code):
        self.gesetzt.append(("box", box_id, code))

    def land_setzen(self, land):
        self.gesetzt.append(("land", land))


def test_formular_zeigt_ssh_und_box_nur_solange_offen():
    zustand = Zustand(netze=[Netz("Haus <1>", 70, True)])
    seite = einrichtung.formular(zustand, Box()).decode()
    assert "Haus &lt;1&gt;" in seite and 'name="ssh"' in seite and 'name="box_id"' in seite
    seite = einrichtung.formular(zustand, Box(box_id="AB12", ssh_offen=False)).decode()
    assert 'name="ssh"' not in seite and 'name="box_id"' not in seite


def test_anwenden_setzt_ssh_nur_einmal_und_box_id():
    box = Box()
    assert einrichtung.anwenden({"land": "DE", "ssh": "bastler123", "box_id": "AB12", "code": "XY"}, box)
    assert box.gesetzt == [("land", "DE"), ("ssh", "bastler123"), ("box", "AB12", "XY")]
    box = Box(box_id="AB12", ssh_offen=False)
    assert not einrichtung.anwenden({"ssh": "bastler123", "box_id": "ZZ99", "code": "1"}, box)
    assert box.gesetzt == [("land", "CH")]
