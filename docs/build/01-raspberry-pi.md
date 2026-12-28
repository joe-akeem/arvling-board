# 1. Set up the Raspberry Pi

The Pi gets our image: Raspberry Pi OS Lite with everything the board needs. The readers are switched on, tools and the reader test are already installed, SSH is on. You set up Wi-Fi with your phone, just like on a finished board.

1. Download the image [arvling-box.img.xz](https://github.com/joe-akeem/arvling-board/releases/latest/download/arvling-box.img.xz) (about 600 MB) and open the [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Choose the device «Raspberry Pi 3», as operating system «Use custom» at the very bottom and the downloaded file, then the microSD card. If the Imager asks about custom settings, choose «No». To check that the file is intact, compare it with the SHA-256 [checksum](https://github.com/joe-akeem/arvling-board/releases/latest/download/arvling-box.img.xz.sha256).

    !!! note
        The link always gets the newest image. All versions with their changes are on the [releases page](https://github.com/joe-akeem/arvling-board/releases). To build the image yourself, see [pi/image](https://github.com/joe-akeem/arvling-board/tree/main/pi/image).

2. Put the card into the Pi and plug in the power. After about a minute the Pi opens its own Wi-Fi network: **Arvling-Runenkreis**. Connect your phone to it, and the setup page opens by itself. Otherwise open `http://10.42.0.1` in the phone's browser.

3. Choose your Wi-Fi and enter its password. The Pi 3 only knows 2.4 GHz: if your router shows two networks, take the one without «5G». Then open «Für Bastler» (for makers) and set a password for the user `pi`; without a password nobody can log in. Leave box ID and code empty. Tap «Verbinden» (connect).

    The setup page is in German for now.

4. The network «Arvling-Runenkreis» disappears and the Pi connects to yours. Wait about a minute, then in a terminal on your computer, with the password from before:

    ```sh
    ssh pi@arvling-box.local
    ```

5. If «Arvling-Runenkreis» is back after a minute, connecting didn't work, usually because of the password. Connect your phone again; the page tells you what went wrong. If the field for `pi` is missing there, the password is already set.
