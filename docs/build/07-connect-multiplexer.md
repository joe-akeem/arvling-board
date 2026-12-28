# 7. Connect the multiplexer

First only the multiplexer goes to the Pi, without readers. That way you see whether it's soldered correctly before more is attached.

1. Switch the Pi off (`sudo poweroff`) and unplug it. If a reader from the last test is still connected to the Pi, pull its wires off.
2. Connect the multiplexer with four female–female wires. All four pins are at the back, in the row with pin 1 (pin diagram in [step 3](03-connect-reader.md)); pin 7 stays free:

    | Multiplexer | Pi | Where |
    | --- | --- | --- |
    | VIN | pin 1 (3.3 V) | back, far right |
    | SDA | pin 3 (GPIO 2) | back, 2nd from the right |
    | SCL | pin 5 (GPIO 3) | back, 3rd from the right |
    | GND | pin 9 | back, 5th from the right |

    !!! danger "Careful"
        VIN goes to pin 1 with 3.3 V, not to pin 2 or 4 with 5 V.

    <figure markdown>
      ![Raspberry Pi 3 in its case, USB sockets on the left. Four wires sit at the right end of the back row of the pin header and lead to the multiplexer in front, a small black board labelled TCA9548A. Its upper row reads SC1, SD1, SC0, SD0, A2, A1, A0, RST, SCL, SDA, GND, VIN; the wires are on SCL, SDA, GND and VIN on the right. Lower row SD2 to SC7. The pins point up](../images/build/multiplexer-wired.webp){ width="560" }
      <figcaption>Only the multiplexer is connected: four wires from the right end of the back row to SCL, SDA, GND and VIN, on the far right of the multiplexer's upper row.</figcaption>
    </figure>

3. Compare the wires with the table once more, then plug in the power. Wait about a minute, connect with `ssh` and check whether the Pi finds the multiplexer:

    ```sh
    i2cdetect -y 1
    ```

    The table only shows `70`, `--` everywhere else:

    ```text
         0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
    00:                         -- -- -- -- -- -- -- --
    10: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    20: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    30: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    40: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    50: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    60: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
    70: 70 -- -- -- -- -- -- --
    ```

    If `70` is missing, check the wires and the solder joints on VIN, GND, SDA and SCL. If `24` shows up as well, a reader is still connected directly to the Pi.

!!! note
    After switching on, the board says that readers are missing. That's right, they aren't connected yet.
