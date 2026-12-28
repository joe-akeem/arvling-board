# 8. Test a reader behind the multiplexer

The four wires to the multiplexer stay where they are. The reader gets its power from the Pi, now with 5 V, and sends its data to the multiplexer.

1. Switch the Pi off (`sudo poweroff`), wait until the green LED stops blinking, and unplug it.
2. **Power:** two wires from the reader's 4-pin header to the Pi.

    | Reader | Pi |
    | --- | --- |
    | VCC | pin 4 (5 V) |
    | GND | pin 6 |

    The wires to the multiplexer are already in the back row, on pins 1, 3, 5 and 9. Pin 4 is in the front row right in front of pin 3 (the second wire from the right), pin 6 right next to it in front of pin 5.

3. **Data:** two wires from the reader to the multiplexer.

    | Reader | Multiplexer |
    | --- | --- |
    | SDA | SD0 |
    | SCL | SC0 |

    SD0 and SC0 are in the same row as the wires to the Pi, at the other end.

    <figure markdown>
      ![Front left the black multiplexer, on the right a red reader with its red LED on, behind them the Pi. On the multiplexer four wires to the Pi are on the right of the upper row, two wires to the reader on the left. On the reader's 4-pin header four wires: two to the multiplexer, two for power to the Pi's front row](../images/build/reader-at-multiplexer.webp){ width="720" }
      <figcaption>A reader behind the multiplexer: SDA and SCL on SD0 and SC0, VCC and GND directly at the Pi. The red LED on the reader is on.</figcaption>
    </figure>

4. Plug in the power, wait about a minute and connect with `ssh`. `i2cdetect -y 1` still only shows `70`: the Pi only sees the reader once a channel is selected on the multiplexer. The reader test does that with `--channels`:

    ```sh
    reader-test --channels 0
    ```

    Put a chip on and take it away again:

    ```text
    Channel 0: found PN532, firmware 1.6
    Place a tag on the reader (Ctrl+C to quit) ...
    Channel 0: placed 04:B7:F7:18:09:22:89 (39 ms)
    Channel 0: removed 04:B7:F7:18:09:22:89
    ```

!!! note
    Without `--channels 0` the test looks for a reader directly at the Pi and stops with «No I2C device at address: 0x24».
