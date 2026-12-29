# SD card image

One image for every board, self-built or bought: Raspberry Pi OS Lite (64-bit, trixie) with everything the board needs. Built with [pi-gen](https://github.com/RPi-Distro/pi-gen), the tool Raspberry Pi OS itself is built with, as an extra stage after `stage2` (Lite).

```sh
pi/image/bauen.sh
```

Needs Docker (privileged containers, loop devices). On arm64 (Apple silicon, arm64 Linux) without emulation, otherwise with qemu. Takes about 10 minutes on arm64; the image is just under 600 MB. `bauen.sh` fetches pi-gen at the fixed tag `PI_GEN_TAG` into `bau/pi-gen` (not in git), copies the stage and the files from this repository into it and writes `bau/arvling-box-<version>.img.xz` (version from `ARVLING_VERSION`, otherwise today's date; it also goes into `/opt/arvling/VERSION`). For a newer Raspberry Pi OS, raise the tag.

## Download

Every [release](https://github.com/joe-akeem/arvling-board/releases) has the image and its SHA-256 checksum. The newest image is always at
`https://github.com/joe-akeem/arvling-board/releases/latest/download/arvling-box.img.xz`, so the file name in a release stays the same; the date is in the tag (`v2026.12.28`) and on the board in `/opt/arvling/VERSION`.

## Releases

GitHub Actions builds them ([`image.yml`](../../.github/workflows/image.yml)), on an arm64 runner without emulation:

- **Tag `v<year>.<month>.<day>`** (e.g. `v2027.01.15`, a second one on the same day `v2027.01.15.2`): tests, image with that version, then a release marked as latest with `arvling-box.img.xz` and `arvling-box.img.xz.sha256`.
- **Started by hand** (Actions → Board image → Run workflow): only builds; the image is a workflow artifact for 5 days, to try it on a Pi before tagging.

The first release, `v2026.12.28`, was built by hand (its `VERSION` reads `2026-12-28`).

## What's in it

- hostname `arvling-box`; country CH (Wi-Fi rules, time zone, keyboard); I2C on (`dtparam=i2c_arm=on`, `i2c-dev`)
- sound through the amplifier MAX98357A on I2S (`dtoverlay=max98357a`); headphone jack and HDMI sound off (`dtparam=audio=off`, `vc4-kms-v3d,noaudio`), so the amplifier is the only sound card. `/etc/asound.conf` makes it the default device with volume in software (mixer control `Master`) and lets several sounds play at once (`dmix`)
- packages `i2c-tools`, `alsa-utils` (`aplay`), `espeak-ng` (reads announcements whose recording is missing), `dnsmasq-base` (DHCP and DNS in the hotspot)
- `/opt/arvling`: board service (`src/arvling_box/`), announcements (`announcements/`), `reader_test.py`, a venv with the reader libraries, `VERSION` (build date)
- services `arvling-box` (start-up announcement, see [pi/README.md](../README.md#board-service)) and `arvling-einrichtung` (Wi-Fi setup, below)
- `/usr/local/bin/reader-test`: the reader test from the build guide
- `/etc/arvling-box.env` from the template, without box ID
- SSH on, user `pi` without a valid password

## SSH without a default password

Since August 2025, a fixed password shared by all devices is no longer allowed for radio equipment in the EU (Delegated Regulation 2022/30 to the Radio Equipment Directive, standard EN 18031). So SSH is on, but `pi` has a locked password: only someone who sets a password on the setup page under «Für Bastler» can log in. That only works as long as no password is set; afterwards change it with `passwd`. pi-gen needs a password for a user without the first-boot wizard (`FIRST_USER_PASS`): `bauen.sh` picks a random one, and `01-run.sh` locks it again at the end. If you set your own options in the Imager (cloud-init), you get user and Wi-Fi as with Raspberry Pi OS; not tested.

## Wi-Fi setup without SSH

`src/arvling_box/einrichtung.py`, service `arvling-einrichtung` (root, for `nmcli`, port 80 and `chpasswd`):

1. Connected (Wi-Fi or cable): do nothing.
2. Not connected: with a saved Wi-Fi wait 45 s, otherwise start right away. Scan the Wi-Fi networks in range (a Pi 3 can't scan while it runs the hotspot), then open the open hotspot `Arvling-Runenkreis` (NetworkManager «shared», `10.42.0.1`). The hotspot's DNS points every address to the board (`stage-arvling/00-arvling/files/captive-portal.conf`) and every page redirects to the setup page, so phones open it by themselves.
3. On the page: Wi-Fi (from the list or hidden), password, country; as long as they are not set, also box ID and code, and the password for `pi`. After «Verbinden» the hotspot goes off and the board connects. If that fails, the hotspot comes back right away and the page shows the error.
4. If nobody visits the hotspot for 5 minutes and there is a saved Wi-Fi, the board tries it again (the router may come up later than the board after a power cut). Saved Wi-Fi networks are never given up (`autoconnect-retries 0`).

While the hotspot runs, `/run/arvling-einrichtung` exists. The board service uses it to say «Connect a phone to the Wi-Fi network Arvling Runenkreis …» instead of «no Wi-Fi». The page is only served on the hotspot's address, not in the home network.

Open issue: the hotspot is open, so during the minutes of setup somebody in range could set the board's Wi-Fi. The SSH password and the box ID can only be set this way while they are empty. Before a small series, consider a hotspot password that the board announces or that is printed underneath.
