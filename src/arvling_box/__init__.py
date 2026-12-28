"""Software der Box auf dem Raspberry Pi (Spielbrett Arvling).

Läuft mit dem Python des Pi ohne die Abhängigkeiten des Spielservers: nur die Standardbibliothek, die Leser über
die Adafruit-Bibliotheken (erst beim Prüfen der Leser importiert). Auf den Pi kommen nur dieser Ordner
und `announcements/` (siehe pi/README.md, «Board service»).

Bisher gebaut: die Ansage beim Start (`start.py`). Das Event-Protokoll mit dem Spielserver folgt.
"""
