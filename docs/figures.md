# Figures: print, paint, play

Do you have a 3D printer? Then print your Arvlinge yourselves, paint them however you like and play with them on the rune circle or with a phone.

## Print

1. **Get the print file.** On [MakerWorld](https://makerworld.com/@arvling) every figure will have a ready-made profile for Bambu Lab printers (coming soon). For other printers download the STL there and open it in your slicer. You can also make the print files yourself from the source models in this repository: see [figures/](https://github.com/joe-akeem/arvling-board/tree/main/figures).
2. **Material.** PLA is enough. Grey or white filament is easiest to paint.
3. **Settings.** The figure stands on its base on the build plate. With 0.1 mm layer height faces and hands come out fine. Arms, weapons and beards need supports, ideally tree supports. The printer bridges the recess in the base without support.
4. **Remove the supports.** Carefully with small pliers; smooth the rest with a craft knife. Better left to adults.

| | |
| --- | --- |
| Size | 45 to 74 mm tall, depending on the Arvling |
| Base | Ø 37 mm, fits the fields of the rune circle |
| NFC sticker | NTAG215 or NTAG213, round, Ø 23 mm, one per figure |

## Paint

Fresh from the printer every Arvling is grey. Paint makes it yours: hair as colourful as you like, the cloak in your favourite colour. Afterwards no Arvling looks like another, and that's exactly how it should be.

1. **Prime.** A thin coat of grey or white primer makes the paint hold better. Spray primer only outdoors and only by adults.
2. **Base colours.** Thin acrylic paints with a little water and rather apply two thin coats than one thick one. Big areas first: skin, clothes, hair.
3. **Shadows.** A dark, runny paint (a wash) flows into the recesses. That makes folds, hair and face stand out.
4. **Highlights.** Lightly brush light paint over the edges with an almost dry brush. That's called dry brushing.
5. **Details last.** Eyes, buttons and gems with the finest brush or a toothpick.
6. **Protect.** Finally a matt varnish, so nothing rubs off while playing.

!!! tip
    For the little ones a thick brush and a few strong colours are enough. What matters is that it's their Arvling. A coloured rim on the base in the colour of the age group helps them find their Arvling quickly.

## Play

1. **Choose the Arvling.** Choose it on its character sheet on [arvling.com](https://arvling.com). It goes into your account and collects its experience there.
2. **Stick on the sticker.** Glue the NFC sticker into the round recess under the base. That way the Arvling stands straight and the sticker stays where it is.
3. **Put it down.** The first time on the game board or at the phone you're asked: «Which of your Arvlinge is this?» After that the game always recognises it.

## Enemy markers

In a fight it is easy to lose track of who you are fighting. Eight round markers lie on the table next to the game board. When a fight begins the skald says which enemy goes on which marker: «Three enemies. A goblin on marker 1. A goblin on marker 2. A wolf on marker 3.» When one falls, you hear «The goblin on marker 3 goes down» and take the marker away. There are no distances: the markers only show who is still there.

1. **Print.** Print `marker_slot_test.stl` first, a small strip with five slots from thin to thick (one dot under the thinnest, five under the thickest), and try your paper and cardboard. If they are too loose or too tight, change `SLOTS` in `markers.py` and generate the files again (see [figures/](https://github.com/joe-akeem/arvling-board/tree/main/figures)). Then print `markers_plate.stl` (all eight at once) or single `marker_1.stl` … `marker_8.stl`. PLA, 0.2 mm layers, no supports, the side with the big number down on the build plate.
2. **Draw.** Draw the enemies on thick paper or cardboard, about as wide as your hand, and cut them out with a strip at the bottom that goes into the slot. The slots run right through the marker, so the drawing may be wider than the marker.
3. **Or not.** If you don't want to draw, turn the marker over: the big number faces up. The 6 has a bar below it, so it can't be mistaken for a 9.

| | |
| --- | --- |
| Size | Ø 30 mm, 8 mm high (smaller than the Arvlinge, so enemies are easy to tell apart) |
| Slots | three, crossing in the middle, 5 mm deep: 0.8 mm for thick paper or photo card, 1.4 mm for thin cardboard, 2.2 mm for grey board |
| Numbers | big on the bottom, small twice on the side |
