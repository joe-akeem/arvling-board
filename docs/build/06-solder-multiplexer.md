# 6. Solder the multiplexer

All readers have the same fixed address (`24`). So the Pi can tell them apart, each one hangs on its own channel of an I2C multiplexer. We use the TCA9548A, a small black board with eight channels. It gets 3.3 V from the Pi, so the data lines to the Pi stay at 3.3 V as well.

1. The multiplexer comes with two straight pin headers of 12 pins each. They go into the two outermost rows of holes along the long edges.
2. Insert them from the component side: the black plastic sits on this side, the pins point up, you solder on the bottom. In the board the multiplexer later sits on two posts, and the wires come onto the pins from above.
3. First solder only one pin at each end of a header. Then align the header straight and upright; if needed, briefly reheat the joint. Then solder the remaining pins, then the second header the same way. It's easiest if you put the headers into a breadboard or hold them with modelling clay.
4. Look at the bottom with a magnifier: there must be no solder between two pins. Then measure VIN to GND with the multimeter in continuity mode or the 200 Ω range. The value must not be close to 0 Ω and it must not beep.

The upper row is labelled **SC1, SD1, SC0, SD0, A2, A1, A0, RST, SCL, SDA, GND, VIN**. VIN, GND, SDA and SCL go to the Pi; SC0/SD0 and SC1/SD1 are channels 0 and 1. The lower row has channels 2 to 7. Leave A0, A1, A2 and RST unconnected; then the multiplexer has the address `70`.
