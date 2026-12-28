#!/usr/bin/env bash
# Builds the SD card image of the board with pi-gen (pi/image/README.md): Raspberry Pi OS Lite (64-bit) with the
# board service, Wi-Fi setup over a hotspot and the reader test. Needs Docker; on arm64 (Apple silicon, arm64 Linux)
# without emulation. Result: pi/image/bau/arvling-box-<version>.img.xz (version: ARVLING_VERSION, else today's date)
set -euo pipefail

PI_GEN_TAG=2026-12-24-raspios-trixie-arm64  # Stand von Raspberry Pi OS, auf dem das Image aufbaut

hier=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$hier/../.." && pwd)
bau="$hier/bau"
pigen="$bau/pi-gen"
mkdir -p "$bau"

if [ "$(cat "$bau/pi-gen.tag" 2>/dev/null)" != "$PI_GEN_TAG" ]; then
	rm -rf "$pigen"
	git clone --quiet --depth 1 --branch "$PI_GEN_TAG" https://github.com/RPi-Distro/pi-gen.git "$pigen"
	echo "$PI_GEN_TAG" > "$bau/pi-gen.tag"
fi

# Eigene Stufe nach stage2 (Lite); das reine Lite-Image nicht exportieren
rm -rf "$pigen/stage-arvling"
cp -r "$hier/stage-arvling" "$pigen/stage-arvling"
touch "$pigen/stage2/SKIP_IMAGES"
# Manche Docker-Hosts (z.B. in einer Sandbox) melden ein freies Loop-Device ohne Gerätedatei als «/dev/loop0 (lost)»;
# pi-gen legt die Datei an, kommt aber mit dem Zusatz nicht zurecht
# shellcheck disable=SC2016 # $(…) gehört in den Text von pi-gen, nicht in diese Shell
sed -i.orig 's|loopdev="$(losetup -f)"|loopdev="$(losetup -f \| cut -d" " -f1)"|' "$pigen/scripts/common"

dateien="$pigen/stage-arvling/00-arvling/files"
ziel="$dateien/arvling"
mkdir -p "$ziel/src/arvling_box"
cp "$repo"/src/arvling_box/*.py "$ziel/src/arvling_box/"
cp -r "$repo/announcements" "$ziel/"
cp "$repo/pi/reader_test.py" "$ziel/"
cp "$repo/pi/arvling-box.service" "$repo/pi/arvling-einrichtung.service" "$repo/pi/arvling-box.env" "$dateien/"
version="${ARVLING_VERSION:-$(date +%Y-%m-%d)}"  # die CI setzt es aus dem Tag (v2027.01.15 → 2027.01.15)
echo "$version" > "$ziel/VERSION"

# FIRST_USER_PASS verlangt pi-gen, damit der Benutzer pi ohne Assistenten beim ersten Start bleibt. Das Passwort
# ist zufällig, niemand kennt es, und 01-run.sh sperrt es am Ende wieder.
cat > "$bau/config" <<KONFIG
IMG_NAME=arvling-box
IMG_FILENAME=arvling-box-$version
ARCHIVE_FILENAME=arvling-box-$version
RELEASE=trixie
TARGET_HOSTNAME=arvling-box
FIRST_USER_NAME=pi
FIRST_USER_PASS=$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')
DISABLE_FIRST_BOOT_USER_RENAME=1
ENABLE_SSH=1
WPA_COUNTRY=CH
LOCALE_DEFAULT=de_CH.UTF-8
KEYBOARD_KEYMAP=ch
KEYBOARD_LAYOUT="German (Switzerland)"
TIMEZONE_DEFAULT=Europe/Zurich
STAGE_LIST="stage0 stage1 stage2 stage-arvling"
DEPLOY_COMPRESSION=xz
KONFIG
# Hinter einem Proxy: apt und pip im Image gehen über ihn
if [ -n "${http_proxy:-}" ]; then
	echo "APT_PROXY=$http_proxy" >> "$bau/config"
	echo "export ARVLING_PROXY=$http_proxy" >> "$bau/config"
fi

docker rm -v pigen_work >/dev/null 2>&1 || true
(cd "$pigen" && ./build-docker.sh -c "$bau/config")
mv "$pigen"/deploy/arvling-box-"$version"*.img.xz "$bau/"
ls -lh "$bau"/arvling-box-"$version"*.img.xz
