"""Ansage beim Start der Box (src/arvling_box/start.py), ohne Pi: Prüfungen und Lautsprecher als Attrappen."""

import io
import wave

import pytest

from arvling_box import ansagen, start
from arvling_box.start import ServerWeg, starten


class Uhr:
    def __init__(self):
        self.jetzt = 0.0

    def __call__(self) -> float:
        return self.jetzt

    def schlafen(self, sekunden: float) -> None:
        self.jetzt += sekunden


class Attrappe:
    """Netz und Server nach Zeitplan: `ab` sagt, ab welcher Sekunde etwas geht."""

    def __init__(self, uhr, netz_ab=0.0, server_ab=0.0, fehlend=(), gekoppelt=True, hotspot=None, alt_bis=0.0):
        self.uhr, self.netz_ab, self.server_ab, self.alt_bis = uhr, netz_ab, server_ab, alt_bis
        self.hotspot = hotspot  # (von, bis): so lange läuft der Hotspot zum Einrichten
        self.fehlend, self.gekoppelt = list(fehlend), gekoppelt
        self.anmeldungen = 0

    def netz(self) -> bool:
        return self.uhr() >= self.netz_ab

    def einrichtung(self) -> bool:
        return self.hotspot is not None and self.hotspot[0] <= self.uhr() < self.hotspot[1]

    def fehlende_leser(self) -> list[int]:
        return self.fehlend

    def anmelden(self) -> dict:
        self.anmeldungen += 1
        if self.uhr() < self.server_ab:
            raise ServerWeg("409: Portal nicht erreichbar")
        if self.uhr() < self.alt_bis:
            raise start.SoftwareAlt("426: Protokoll 1 wird nicht mehr unterstützt")
        return {"id": "abc", "box": {"id": "BOX1", "gekoppelt": self.gekoppelt}}


class Sprecher:
    def __init__(self, uhr):
        self.uhr = uhr
        self.gesagt: list[tuple[float, str]] = []

    def klang(self) -> None:
        self.gesagt.append((self.uhr(), "klang"))

    def sage(self, schluessel: str) -> None:
        assert schluessel in ansagen.TEXTE
        self.gesagt.append((self.uhr(), schluessel))

    def nur(self) -> list[str]:
        return [s for _, s in self.gesagt]


@pytest.fixture
def uhr():
    return Uhr()


def lauf(uhr, **kw):
    pruefer, sprecher = Attrappe(uhr, **kw), Sprecher(uhr)
    ergebnis = starten(pruefer, sprecher, uhr=uhr, schlafen=uhr.schlafen)
    return ergebnis, sprecher


def test_alles_da_klang_und_bereit(uhr):
    ergebnis, sprecher = lauf(uhr)
    assert sprecher.nur() == ["klang", "bereit"]
    assert ergebnis.zustand == "bereit" and ergebnis.sitzung["id"] == "abc"


def test_nicht_gekoppelt_sagt_es_und_laeuft_weiter(uhr):
    ergebnis, sprecher = lauf(uhr, gekoppelt=False)
    assert sprecher.nur() == ["klang", "nicht_gekoppelt"]
    assert ergebnis.zustand == "nicht_gekoppelt" and ergebnis.sitzung["id"] == "abc"


def test_wlan_kommt_spaet_ohne_ansage_in_der_frist(uhr):
    _, sprecher = lauf(uhr, netz_ab=30)
    assert sprecher.nur() == ["klang", "bereit"]


def test_kein_wlan_nach_der_frist_dann_bereit(uhr):
    _, sprecher = lauf(uhr, netz_ab=200)
    zeiten = [t for t, s in sprecher.gesagt if s == "kein_netz"]
    assert zeiten[0] >= start.NETZ_FRIST
    assert len(zeiten) == 2 and zeiten[1] - zeiten[0] >= start.WIEDERHOLEN_NACH
    assert sprecher.nur()[-2:] == ["klang", "bereit"]


def test_hotspot_sagt_wie_einrichten_ohne_frist(uhr):
    _, sprecher = lauf(uhr, netz_ab=100, hotspot=(10, 90))
    assert sprecher.gesagt[:2] == [(10.0, "klang"), (10.0, "einrichten")]
    assert "kein_netz" not in sprecher.nur()
    assert sprecher.nur()[-2:] == ["klang", "bereit"]


def test_ohne_box_id_nicht_gekoppelt_ohne_anfrage():
    pi = start.Pi("http://nirgends.invalid", "", "")
    assert pi.anmelden() == {"box": {"gekoppelt": False}}


def test_ansage_hoechstens_dreimal(uhr):
    _, sprecher = lauf(uhr, server_ab=3600)
    assert sprecher.nur().count("server_weg") == start.WIEDERHOLUNGEN
    assert sprecher.nur()[-2:] == ["klang", "bereit"]


def test_server_weg_sofort_ohne_frist(uhr):
    _, sprecher = lauf(uhr, server_ab=10)
    assert sprecher.gesagt[:2] == [(0.0, "klang"), (0.0, "server_weg")]
    assert sprecher.nur()[-1] == "bereit"


def test_fehlende_leser_einmal_vor_der_ersten_ansage(uhr):
    _, sprecher = lauf(uhr, fehlend=[3, 1], server_ab=10)
    assert sprecher.nur() == ["klang", "leser_fehlt_1", "leser_fehlt_3", "server_weg", "klang", "bereit"]


def test_alle_leser_fehlen_ein_satz(uhr):
    _, sprecher = lauf(uhr, fehlend=range(1, ansagen.FELDER + 1))
    assert sprecher.nur() == ["klang", "leser_keine", "bereit"]


def test_texte_in_beiden_sprachen_ohne_scharfes_s():
    for schluessel, texte in ansagen.TEXTE.items():
        assert set(texte) == {"de", "en"}, schluessel
        assert "ß" not in texte["de"]
    for n in range(1, ansagen.FELDER + 1):
        assert f"leser_fehlt_{n}" in ansagen.TEXTE


def test_klang_ist_kurzes_wav():
    with wave.open(io.BytesIO(ansagen.klang_wav())) as w:
        assert w.getnchannels() == 1 and 0.5 < w.getnframes() / w.getframerate() < 1.5


def test_lautsprecher_spielt_datei_oder_bleibt_still(tmp_path, monkeypatch):
    gespielt = []
    monkeypatch.setattr(ansagen.shutil, "which", lambda name: "/usr/bin/aplay" if name == "aplay" else None)
    monkeypatch.setattr(ansagen.subprocess, "run", lambda befehl, check: gespielt.append(befehl) or type("R", (), {"returncode": 0}))
    datei = ansagen.datei("bereit", "de", tmp_path)
    datei.parent.mkdir(parents=True)
    datei.write_bytes(b"RIFF")
    l = ansagen.Lautsprecher("de", tmp_path)
    l.klang()
    l.sage("bereit")
    l.sage("kein_netz")  # keine Datei, kein espeak-ng: still
    assert [b[-1] for b in gespielt] == [str(tmp_path / "klang.wav"), str(datei)]


def test_software_zu_alt_sagt_es(uhr):
    _, sprecher = lauf(uhr, alt_bis=3600)
    assert sprecher.nur()[:2] == ["klang", "software_alt"]
    assert sprecher.nur().count("software_alt") == start.WIEDERHOLUNGEN


def test_anmeldung_mit_protokollversion_passt_zum_schema():
    import arvling_protocol

    assert start.PROTOKOLL == arvling_protocol.VERSION
    daten = start.anmeldung("K7Q4-2M9X", "4821-7730")
    arvling_protocol.validate(daten, "session-request")
    assert daten["protocol"] == arvling_protocol.VERSION
    assert daten["version"]  # «dev» aus dem Repo, im Image das Datum


def test_426_heisst_software_zu_alt(monkeypatch):
    import urllib.error

    def urlopen(anfrage, timeout):
        raise urllib.error.HTTPError(anfrage.full_url, 426, "Upgrade Required", {}, io.BytesIO(b"zu alt"))

    monkeypatch.setattr(start.urllib.request, "urlopen", urlopen)
    with pytest.raises(start.SoftwareAlt):
        start.Pi("http://server.invalid", "BOX1", "code").anmelden()
