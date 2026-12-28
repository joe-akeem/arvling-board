# 9. More readers: power through the chain

The Pi's 5 V pins aren't enough for five readers. So every reader passes the power on to the next one, through the two pins VCC and GND on its 8-pin header ([step 2](02-prepare-reader.md)). Add the readers one at a time and test every time. The first reader stays as it is.

1. Switch the Pi off (`sudo poweroff`), wait until the green LED stops blinking, and unplug it.
2. **Power:** two wires from the first reader to the second.

    | First reader, 8-pin header | Second reader, 4-pin header |
    | --- | --- |
    | VCC | VCC |
    | GND | GND |

3. **Data:** two wires from the second reader to the multiplexer.

    | Second reader | Multiplexer |
    | --- | --- |
    | SDA | SD1 |
    | SCL | SC1 |

    SD1 and SC1 are at the very end of the row, right next to SD0 and SC0.

    <figure markdown>
      ![On the left the black multiplexer, next to it two red readers, both with their red LED on, at the top the Pi. Two wires lead from VCC and GND of the first reader's 8-pin header to the second reader's 4-pin header. A yellow and a green wire lead from SDA and SCL of the second reader to the multiplexer](../images/build/reader-chain.webp){ width="720" }
      <figcaption>Two readers: the first passes the power on to the second through VCC and GND of its 8-pin header. The second one's data go to SD1 and SC1. Both LEDs are on.</figcaption>
    </figure>

4. Plug in the power. Now **both** red LEDs light up. Wait about a minute, connect with `ssh` and test both channels:

    ```sh
    reader-test --channels 0,1
    ```

    Put a chip on both readers in turn and take it away again. Every reader reports with its channel:

    ```text
    Channel 1: placed 04:B7:F7:18:09:22:89 (45 ms)
    Channel 1: removed 04:B7:F7:18:09:22:89
    Channel 0: placed 04:B7:F7:18:09:22:89 (46 ms)
    Channel 0: removed 04:B7:F7:18:09:22:89
    ```

The remaining readers the same way: power from the previous reader's 8-pin header, data to the next channel, and in the test list all channels up to that one. Every reader belongs to a field of the castle ruin; field 1 is the skald's:

| Field | Multiplexer | Test |
| --- | --- | --- |
| 1 | SD0, SC0 | `reader-test --channels 0` |
| 2 | SD1, SC1 | `reader-test --channels 0,1` |
| 3 | SD2, SC2 | `reader-test --channels 0,1,2` |
| 4 | SD3, SC3 | `reader-test --channels 0,1,2,3` |
| 5 | SD4, SC4 | `reader-test --channels 0,1,2,3,4` |

!!! note
    In `i2cdetect -y 1` the `1` is the number of the Pi's I2C bus and always stays the same. The multiplexer's channels only exist in `reader-test`. A round with five readers takes up to 1 s, because every reader waits 0.2 s for a chip.

## What's next

Next come speaker, microphone and volume knob, and finally the castle ruin that holds the readers under the fields. Each step appears here once we've done it.
