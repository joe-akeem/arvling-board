# Figures

The Arvlinge and the skalds as printable miniatures. The source models were made by us with [Meshy](https://www.meshy.ai) (image to 3D, from an image made with ChatGPT); `figuren.py` makes them ready to print.

| File | Contents |
|---|---|
| `*.stl` | Figures as they come out of Meshy, ideally after Remesh (triangle, fix, 100K). Without Remesh it works too: the script repairs broken edges and reduces to about 100 000 triangles, but face and small details get worse than with Meshy's Remesh |
| `figuren.py` | makes print-ready figures from them, into `druck/` |
| `markers.py` | makes the 8 enemy markers and a slot test strip, into `druck/` (see [Enemy markers](../docs/figures.md#enemy-markers)) |
| `web_modelle.py` | makes small GLB files (about 150 KB instead of 5 MB) from `druck/*.stl` for a 3D view in the browser, into `web/` (needs Node for `gltfpack`) |

`druck/` and `web/` are not in git; generate them:

```
uv run --no-project --with 'manifold3d<4' --with numpy --with trimesh --with scipy \
    --with shapely --with rtree --with networkx python figures/figuren.py
uv run --no-project --with 'manifold3d<4' --with numpy --with trimesh --with shapely \
    python figures/markers.py
uv run --no-project --with numpy --with trimesh python figures/web_modelle.py
```

Without arguments `figuren.py` processes all STL files in the folder, otherwise only the ones given.

## Overview

Two figures per age group and the skalds. They are the example characters of the game; you can play them on arvling.com.

| Age group | Figure | Species, class | Looks | Size incl. base |
|---|---|---|---|---|
| Knöpfe (4–6) | Funki | gnome, bard | fluffy orange hair, freckles, colourful patched minstrel jacket, harmonica | 50 mm |
| Knöpfe | Mimi | halfling, druid | brown curls with leaves, acorn hat, green cloak, barefoot, blossom staff, bag of glittering pebbles | 45 mm (the smallest on purpose) |
| Abenteurer (7–10) | Borin | dwarf, fighter | red-brown beard with bronze comb, helmet, round shield, battle axe | 50 mm, own base |
| Abenteurer | Seraina | human, wizard | girl with a dark braid over the shoulder, glasses with star lenses, blue star cloak, reading a book, staff on the ground | 55 mm |
| Helden (11–15) | Urs | goliath, barbarian | huge, grey stone skin with patterns, bald, fur cloak, two-handed axe resting on the ground, wooden marmot on the belt | 73.6 mm (the tallest) |
| Helden | Nala | tiefling, rogue | violet skin, horns curving back, tail around the ankle, hooded coat, rapier in its sheath, lockpicks | 60 mm |
| Veteranen (16+) | Lyra | elf, ranger | long silver hair, green cloak, longbow, falcon Kiri, glowing stone | 69 mm |
| Veteranen | Aurel | dragonborn, paladin | golden scales, dragon head, plate armour with a sun, shield on the back, longsword with the point on the ground | 70 mm |
| Skald | Adventure | – | seated: old storyteller king with white beard, crown, blue star robe, open book, narrow stone seat without armrests | 60 mm |
| Skald | Romance | – | seated like Adventure: bard with roses in her hair, golden circlet, book with a heart-shaped clasp; for adult players | 60 mm |
| Skald | Explicit | – | seated on a narrow stone seat with a high back: woman with long dark hair, crown of thorns, black eye mask, black gown and cloak, legs crossed, holding a book closed with a chain and padlock; for adult players | 60 mm |

The file from Meshy is named after the figure, lower case and without umlauts (`funki.stl`), skalds by their kind (`spielleiter_romanze.stl`); the print file in `druck/` has the same name.

## Image for Meshy

First create an image with ChatGPT, then the model in Meshy (Image to 3D), then Remesh (triangle, fix, 100K). So the figure prints well: whole figure from the front, neutral background, no base (`figuren.py` adds it), nothing thin sticking out. Weapons and bows close to the body or on the back, animals with folded wings, no flowing hair. A blade or a bow held out would be about 1 mm thin at 50 mm height and breaks easily.

Template, replace `<…>` per figure:

```
A full-body fantasy miniature figure of <name>, <species and class>,
for 3D printing as a 60 mm tabletop miniature.

Appearance: <appearance, without background>.

Pose: standing upright, feet slightly apart, both feet flat on the ground,
arms close to the body. Compact silhouette, no thin parts sticking out,
no flying hair or fluttering cloak. Weapons held close to the body or on the back.

Style: stylized like a painted tabletop miniature, clear forms, slightly
exaggerated proportions (head a bit larger), friendly.

Image: front view, full body from head to feet, centered, neutral light grey
background, soft even lighting, no base, no scenery, no text.
```

Example Lyra:

```
A full-body fantasy miniature figure of Lyra, an elf ranger of timeless beauty,
for 3D printing as a 60 mm tabletop miniature.

Appearance: long silver hair falling over her shoulders, pointed elven ears,
calm and curious expression. Green leather hooded cloak over fitted leather
armor, a glowing blue-green stone on a necklace. A longbow slung across her
back (not held out), a quiver of arrows. Her falcon Kiri sits close on her
shoulder, wings folded tight against its body, touching her head and cloak.

Pose: standing upright, feet slightly apart, both feet flat on the ground,
arms close to the body, one hand resting on the cloak. Compact silhouette,
no thin parts sticking out, no flying hair or fluttering cloak.

Style: stylized like a painted tabletop miniature, clear forms, slightly
exaggerated proportions (head a bit larger), friendly.

Image: front view, full body from head to feet, centered, neutral light grey
background, soft even lighting, no base, no scenery, no text.
```

Example Aurel (sword with the point on the ground and shield on the back, so nothing sticks out):

```
A full-body fantasy miniature figure of Aurel, a dragonborn paladin,
for 3D printing as a 70 mm tabletop miniature.

Appearance: tall, broad-shouldered humanoid dragon with golden scales and a
dragon head, short horns swept back close to the skull, serious but kind
eyes. Shining plate armor with a sun symbol on the breastplate, a short
cape hanging straight down his back. A small bell on his belt.

Pose: standing upright and calm, feet apart and flat on the ground. Both
hands resting on the pommel of a longsword whose point rests on the ground
in front of his feet (blade touching the ground, not held up). A round
shield strapped flat on his back. Compact silhouette, no thin parts
sticking out, no wings, no tail, no flowing cape.

Style: stylized like a painted tabletop miniature, clear forms, slightly
exaggerated proportions (head a bit larger), noble and friendly.

Image: front view, full body from head to feet, centered, neutral light grey
background, soft even lighting, no base, no scenery, no text.
```

Example skald Adventure. A throne with armrests gets too wide (the first attempt needed Ø 56 mm), so a narrow seat with the feet right in front of it:

```
A full-body fantasy miniature figure of the Game Master, a friendly old
storyteller king, for 3D printing as a 60 mm tabletop miniature.

Appearance: old man with a long white beard and kind, twinkling eyes,
a simple golden crown, a long hooded robe in deep blue with star patterns.
He holds a large open book upright against his chest with both hands,
a quill tucked behind one ear.

Pose: sitting upright on a small, narrow stone seat with a high, solid
back, no wider than his shoulders and without armrests. His knees are
close together, his feet side by side and flat on the ground directly in
front of the seat, his robe falling straight down to the ground between
them. Seen from above, seat, robe and feet together form a compact,
almost round shape. The whole figure including the seat is about half
as wide as it is tall. No thin parts sticking out, no staff, no wide
sleeves, no flowing robe.

Style: stylized like a painted tabletop miniature, clear forms, slightly
exaggerated proportions (head a bit larger), warm and welcoming.

Image: front view, full body including the whole seat, centered, neutral
light grey background, soft even lighting, no base, no scenery, no text.
```

For Romance, replace only «Appearance»:

```
Appearance: an elegant middle-aged woman, a bard and storyteller, with
long wavy hair woven with small roses, a delicate golden circlet, a long
gown with a rose pattern falling straight to the ground. She holds a
closed book with a heart-shaped clasp upright against her chest, a single
rose lying on top of it.
```

## What the script does

- **Base:** If the figure already has its own round base of at least Ø 28 mm, like the dwarf, it is kept, but scaled horizontally to Ø 37 mm like all other bases (Borin: Ø 37.2 → 37.0 mm); if it deviates by more than 5 %, the script warns. Otherwise the figure gets a base modelled on the dwarf's: Ø 37 mm, 4.5 mm high, slightly tapered, rounded top edge. On top there's cobblestone like on the dwarf's, inside a smooth rim: stones of about 6 mm with rounded corners and sloped top edges, 0.3–0.7 mm high, joints 0.7 mm wide (`PFLASTER`, `STEIN`, `FUGE`). Every figure gets its own pattern, the same on every run. The feet stand 0.9 mm deep in it. If the feet reach into the rounded edge (flat up to Ø 33.4 mm), the script gives a hint; they are still inside the base there (Urs). If they stick out beyond the base (Ø 35.8 mm), it warns; then make the figure smaller (`HOEHE_EIGEN`).
- **NFC sticker:** every base gets a recess of Ø 24 mm and 0.4 mm depth underneath. The sticker (Ø 23 mm) is glued in there, so the figure stands flat.
- The fields of the rune circle are Ø 40 mm, so a base up to Ø 38 mm fits.

## Size

Every figure including its base is scaled to 50 mm (`HOEHE`), as tall as the dwarf. Without its own base that means: figure 46.4 mm, of which 0.9 mm sit in the cobblestone, plus 4.5 mm base. Larger species may be taller: `HOEHE_EIGEN` has a total height per file, or `None` to keep the size from Meshy (Lyra, 69 mm); Aurel is 70 mm. The seated skalds are 60 mm (50 mm looked too small). The base stays at Ø 37 mm. Field centres on the board are at least 67 mm apart.

## Printing

The figure stands on its base on the plate, 0.1 mm layer height. Over the sticker recess the printer bridges 24 mm; an X1 Carbon manages that without support. Bambu Studio may add (tree) supports under arms, weapons and beards.

## Open

- Colour of the age group on the rim of the base
