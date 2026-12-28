# 2. Prepare the reader

1. Solder the 4-pin header from the pack to the four holes labelled **GND, VCC, SDA, SCL**. Insert it from the side with the big black chip and solder on the back; the pins point outwards, away from the reader. On the back the same holes are labelled GND, VCC, TXD and RXD: TXD is SDA, RXD is SCL.

2. From the 8-pin header you only need the two pins **VCC and GND**. Through them every reader will later pass the power on to the next one. Break two pins off the header, insert them from the chip side as well and solder them on the back. The pins point inwards over the board, so the reader fits into the castle ruin later. The last reader of the chain wouldn't need them. Solder them onto every reader anyway, then any reader can replace any other.

    <figure markdown>
      ![Red PN532 V3 reader from the chip side: on the left the 4-pin header with GND, VCC, SDA and SCL, pins pointing sideways. At the top only VCC and GND of the 8-pin row are fitted, the two pins bent inwards over the board. Bottom left the switch](../images/build/reader-headers.webp){ width="480" }
      <figcaption>Left the 4-pin header (GND, VCC, SDA, SCL), pins pointing outwards. At the top only VCC and GND of the 8-pin row, pins pointing inwards over the board. Bottom left the switch, here set to I2C.</figcaption>
    </figure>

3. Measure with the multimeter, without power, in continuity mode (beeper) or in the 200 Ω range. VCC of the 8-pin header to VCC of the 4-pin header must beep or show almost 0 Ω, GND to GND too. VCC to GND, on the other hand, must not be close to 0 Ω, otherwise there's a solder bridge somewhere. The red LED on the reader may glow faintly while you measure: the multimeter sends a small test current through it, that's harmless.

4. Set the small switch next to the table «HSU, I2C, SPI» to **I2C**: lever 1 ON, lever 2 off. There's often a protective film over the levers that has to come off first.

    <figure markdown>
      ![The reader's small switch, with ON printed on the left: lever 1 at the bottom is on the left at ON, lever 2 at the top is on the right. Above it the table HSU, I2C, SPI upside down](../images/build/reader-switch-i2c.webp){ width="300" }
      <figcaption>Set to I2C: lever 1 (bottom) towards «ON», lever 2 (top) away from it. The table above is upside down; the I2C row says «1 0».</figcaption>
    </figure>
