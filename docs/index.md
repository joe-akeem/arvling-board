# Build the Arvling game board

<iframe src="board/rune-circle.html" title="3D view of the rune circle with its electronics" style="width:100%;height:480px;border:0;border-radius:8px"></iframe>

*This is what you build: the rune circle, 300 mm across. Drag to rotate, scroll or pinch to zoom; «Rune circle see-through» shows the electronics inside. More about it on [the board](board.md) page.*

!!! warning "Under construction"
    We are writing this guide while we build the board ourselves. Each step appears here once we have done it. So far: the Raspberry Pi and all five NFC readers. Speaker, microphone, volume knob and the rune circle itself come next.

Arvling is a tabletop role-playing game for families with an AI game master, the *skald*. You place your figures, the *Arvlinge*, on the fields of a 3D-printed rune circle. A reader under every field recognises them by the NFC sticker in their base, and the skald tells the story from the fire in the middle. No screen at the table: just you, your figures and the dice.

This guide takes you from a bare Raspberry Pi to the finished rune circle: what to buy, print, solder and plug together until the skald speaks.

## What you need

- the parts on the [shopping list](shopping-list.md)
- a soldering iron and a multimeter
- a computer with a terminal (for `ssh`) and a phone with Wi-Fi
- later: a 3D printer with a build volume of at least 250 × 250 mm (we print on a Bambu Lab X1 Carbon)
- an account on [arvling.com](https://arvling.com) to play

## Steps

1. [Set up the Raspberry Pi](build/01-raspberry-pi.md)
2. [Prepare the reader](build/02-prepare-reader.md)
3. [Connect the reader](build/03-connect-reader.md)
4. [Read chips](build/04-read-chips.md)
5. [Check the voltage before the readers get 5 V](build/05-check-voltage.md)
6. [Solder the multiplexer](build/06-solder-multiplexer.md)
7. [Connect the multiplexer](build/07-connect-multiplexer.md)
8. [Test a reader behind the multiplexer](build/08-reader-behind-multiplexer.md)
9. [More readers: power through the chain](build/09-power-chain.md)

The board itself: [a rune circle](board.md), with a 3D view of the electronics inside.

Figures: [print, paint and play your own Arvlinge](figures.md).

Building your own board or server? The [protocol](protocol.md) describes how a board talks to the game server.

Words like *skald*, *field* or *multiplexer* are explained in the [glossary](glossary.md).

## Licence

This guide, its photos and the 3D models are licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): build, share and adapt them, but don't sell them. The software is under the Apache License 2.0. «Arvling» and the characters are trademarks. Details in the [repository](https://github.com/joe-akeem/arvling-board).
