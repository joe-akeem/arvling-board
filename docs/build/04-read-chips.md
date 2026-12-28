# 4. Read chips

1. On the Pi, check whether it finds the reader:

    ```sh
    i2cdetect -y 1
    ```

    The table must show `24`. If it shows `--` everywhere, check the switch, the solder joints and the wires on SDA and SCL.

2. Start the reader test and put a sticker or the card flat on the reader:

    ```sh
    reader-test
    ```

    It looks something like this:

    ```text
    Reader: found PN532, firmware 1.6
    Place a tag on the reader (Ctrl+C to quit) ...
    Reader: placed 04:B7:F7:18:09:22:89 (38 ms)
    Reader: removed 04:B7:F7:18:09:22:89
    ```

    The number is the chip's UID, Arvling shows it the same way. NTAG stickers have 7 bytes and start with `04`; the cards that come with the readers have 4 bytes. A chip is recognised after 40 to 200 ms. If you want to see what the test does: [reader_test.py](https://github.com/joe-akeem/arvling-board/blob/main/pi/reader_test.py).

## Test all readers

Test every reader on its own before it is built in. Put a piece of tape with a number on each and note which reader recognised a chip. The Pi must always be off when you switch readers:

1. Stop the test with Ctrl+C.
2. Shut the Pi down and wait until the green LED on the Pi stops blinking. Then unplug it.

    ```sh
    sudo poweroff
    ```

3. Pull the four wires off the reader and plug them onto the next reader the same way (table in [step 3](03-connect-reader.md)).
4. Plug in the power, wait about a minute, connect with `ssh` again. Then as above `i2cdetect -y 1` (shows `24`) and `reader-test`; put a chip on and take it away.

!!! tip
    If reading stops with timeouts or «read error», the Pi can't keep up with the reader's clock. Add the line `dtparam=i2c_arm_baudrate=50000` with `sudo nano /boot/firmware/config.txt` and reboot (`sudo reboot`).
