#!/bin/bash -e
# Box-Dienst, Einrichtung über den Hotspot und Testskript der Leser ins Image (pi/image/README.md).
# files/arvling/ füllt bauen.sh aus dem Repo.

install -d "${ROOTFS_DIR}/opt/arvling"
cp -r files/arvling/. "${ROOTFS_DIR}/opt/arvling/"
install -m 644 files/arvling-box.service files/arvling-einrichtung.service "${ROOTFS_DIR}/etc/systemd/system/"
install -m 600 files/arvling-box.env "${ROOTFS_DIR}/etc/arvling-box.env"
install -m 755 files/reader-test "${ROOTFS_DIR}/usr/local/bin/reader-test"
# Captive Portal: im Hotspot zeigt jede Adresse auf die Box, dann öffnet das Handy die Einrichtungsseite
install -d "${ROOTFS_DIR}/etc/NetworkManager/dnsmasq-shared.d"
install -m 644 files/captive-portal.conf "${ROOTFS_DIR}/etc/NetworkManager/dnsmasq-shared.d/arvling.conf"

# I2C ein (wie raspi-config nonint do_i2c 0)
sed -i 's/^#\?dtparam=i2c_arm=.*/dtparam=i2c_arm=on/' "${ROOTFS_DIR}/boot/firmware/config.txt"
grep -q '^dtparam=i2c_arm=on' "${ROOTFS_DIR}/boot/firmware/config.txt" \
	|| echo 'dtparam=i2c_arm=on' >> "${ROOTFS_DIR}/boot/firmware/config.txt"
grep -q '^i2c-dev' "${ROOTFS_DIR}/etc/modules" || echo 'i2c-dev' >> "${ROOTFS_DIR}/etc/modules"

# Sound through the amplifier MAX98357A on I2S (GPIO 18, 19, 21). Headphone jack and HDMI sound off, so the
# amplifier is the only sound card; asound.conf makes it the default with volume in software
sed -i 's/^dtparam=audio=on/dtparam=audio=off/' "${ROOTFS_DIR}/boot/firmware/config.txt"
sed -i 's/^dtoverlay=vc4-kms-v3d$/dtoverlay=vc4-kms-v3d,noaudio/' "${ROOTFS_DIR}/boot/firmware/config.txt"
grep -q '^dtoverlay=max98357a' "${ROOTFS_DIR}/boot/firmware/config.txt" \
	|| echo 'dtoverlay=max98357a' >> "${ROOTFS_DIR}/boot/firmware/config.txt"
install -m 644 files/asound.conf "${ROOTFS_DIR}/etc/asound.conf"

on_chroot << EOF
id arvling >/dev/null 2>&1 || useradd --system --groups audio,i2c,gpio --home-dir /opt/arvling arvling
python3 -m venv --system-site-packages /opt/arvling/venv
/opt/arvling/venv/bin/pip install --no-cache-dir ${ARVLING_PROXY:+--proxy $ARVLING_PROXY} adafruit-blinka adafruit-circuitpython-pn532 adafruit-circuitpython-tca9548a
chown -R arvling:arvling /opt/arvling
systemctl enable arvling-box arvling-einrichtung
# Kein Standardpasswort: pi bekommt eines über die Einrichtungsseite oder den Imager
usermod --pass='*' ${FIRST_USER_NAME}
EOF
