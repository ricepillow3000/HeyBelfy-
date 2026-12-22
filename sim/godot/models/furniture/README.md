# Furniture kit

Made by `sim/blender/make_furniture.py` (my own work, built from simple shapes). `sim/python/tests/test_furniture.py` checks every piece's size within 1 cm; books and figures only have to stay inside their shelf.

How Godot places each piece, one rule each:

- Y is up, width runs along X, depth runs along Z.
- `-Z` points at the piece's `wall` in homes.json (written by Pod 12's homes.py, HB-115). For the chair that is its desk's wall, so the chair faces the desk.
- The `origin` is the middle of the piece's footprint, on the floor.
- `books`, `figures`, `monitor`, `keyboard` and `lamp` share their host's origin, so give them the host's transform. They already sit in place: books in the `bookshelf`, figures in the `figure_shelf`, monitor and keyboard on the desk top at 0.75 m, lamp on the nightstand top at 0.55 m.
- `rug` is 1 x 1 m: scale it to its rect.
- `poster`, `wall_art`, `coat_hooks` and `towel_rail` have their origin at the middle of their bottom edge, on the wall: lift each to the height you want.
- Belfy's physics never reads these files. Her boxes come from homes.py.

Sizes (width x depth x height, meters) and where they come from:

| piece | size | source |
|---|---|---|
| `bed` | 1.05 x 2.09 x 1.00 | IKEA MALM bed frame, high, 90x200: https://www.ikea.com/eg/en/p/malm-bed-frame-high-white-00249487/ |
| `nightstand` | 0.40 x 0.48 x 0.55 | IKEA MALM chest of 2 drawers: https://www.ikea.com/ie/en/p/malm-chest-of-2-drawers-white-80214549/ |
| `desk` | 1.05 x 0.50 x 0.75 | IKEA MICKE desk: https://www.ikea.com/de/en/p/micke-desk-white-s09903014/ |
| `chair` | 0.62 x 0.60 x 1.29 | IKEA MARKUS office chair, lowest height: https://www.ikea.com/de/en/p/markus-office-chair-vissle-dark-grey-70261150/ (homes.py still gives it a 0.70 x 0.70 box until Pod 12's HB-131, so it sits centered in that box) |
| `bookshelf` | 0.80 x 0.28 x 2.02 | IKEA BILLY 80x28x202: https://www.ikea.com/gb/en/p/billy-bookcase-white-00263850/ |
| `dresser` | 1.60 x 0.48 x 0.78 | IKEA MALM chest of 6 drawers: https://www.ikea.com/ie/en/p/malm-chest-of-6-drawers-white-60403584/ |
| `pc_tower` | 0.23 x 0.45 x 0.466 | Corsair 4000D mid tower, 230 x 453 x 466 mm (corsair.com 4000D page) |
| `figure_shelf` | 0.40 x 0.28 x 2.02 | IKEA BILLY 40x28x202: https://www.ikea.com/ee/en/p/billy-bookcase-white-50263838/ |
| `monitor` | 0.539 x 0.182 x 0.364 | Dell P2425H with stand, lowest: https://www.dell.com/en-hr/shop/dell-monitors/dell-24-monitor-p2425h/spd/p2425h-monitor |
| `keyboard` | 0.45 x 0.155 x 0.024 | a full-size keyboard (Logitech K120 size from a search result, not a spec page) |
| `lamp` | 0.127 x 0.127 x 0.229 | IKEA SPETSBOJ table lamp: https://www.ikea.com/us/en/p/spetsboj-table-lamp-dimmable-white-70589119/ |
| `books` | each 0.129 deep, 0.197 tall | a Penguin Classics paperback: https://www.penguin.co.uk/books/55632/dracula-by-stoker-bram/9780141439846 |
| `figures` | each about 0.10 tall | small figures are about 100 mm: https://www.goodsmile.com/en/product/8865 (my figures are my own designs) |
| `poster` | 0.50 x 0.01 x 0.70 | 50x70 cm, close to A2: https://www.ikea.com/gb/en/rooms/living-room/how-to/finding-the-right-picture-frame-pubb930a400/ |
| `wall_art` | 0.52 x 0.02 x 0.72 | IKEA KNOPPANG frame 50x70 (frame 52 x 72 cm, depth 2 cm): https://www.ikea.com/fi/en/p/knoppaeng-frame-black-70387140. Mount with the bottom edge at 1.09 m (picture center 57 in, https://www.framebridge.com/blog/how-to-hang-your-art), it sticks out 0.02 m |
| `coat_hooks` | 0.60 x 0.04 x 0.08 | IKEA TJUSIG wall rack 60 cm (length 60, depth 4, height 8 cm): https://www.ikea.com/ca/en/p/tjusig-wall-door-rack-with-knobs-white-70242656. Mount with the bottom edge at 1.48 m (5 ft center, https://www.hunker.com/13412449/the-height-on-a-wall-to-hang-a-coat-rack), it sticks out 0.04 m |
| `rug` | 1.00 x 1.00 x 0.02 | scaled to its rect in Godot |
| `daybed` | 1.99 x 1.05 x 0.83 | IKEA HEMNES daybed frame with 3 drawers, closed (drawer fronts face +Z, back panel on -Z): https://www.ikea.com/us/en/p/hemnes-daybed-frame-with-3-drawers-white-30349329/ |
| `guest_bed` | 1.50 x 1.99 x 1.00 | IKEA MALM bed frame, Full, headboard on -Z: https://www.ikea.com/us/en/p/malm-bed-frame-white-s69931603/ |
| `small_dresser` | 0.80 x 0.48 x 0.78 | IKEA MALM chest of 3 drawers, fronts face +Z: https://www.ikea.com/au/en/p/malm-chest-of-3-drawers-white-80617305/ |
| `side_table` | 0.55 x 0.55 x 0.45 | IKEA LACK side table: https://www.ikea.com/us/en/p/lack-side-table-white-30449908/ |
| `luggage_rack` | 0.756 x 0.381 x 0.489 | Flora Home folding luggage rack (IKEA has none): https://www.target.com/p/luggage-rack-white-flora-home/-/A-54616997 |
| `floor_mirror` | 0.78 x 0.06 x 1.96 | IKEA HOVET mirror, mirror face on +Z, back on -Z: https://www.ikea.com/us/en/p/hovet-mirror-aluminum-40507196/ |
| `reading_chair` | 0.68 x 0.82 x 1.00 | IKEA POANG armchair; it stands with its back to its wall, so its backrest is on -Z and its seat faces +Z, unlike the desk `chair`: https://www.ikea.com/us/en/p/poaeng-armchair-birch-veneer-knisa-black-s79305927/ |
| `twin_bed` | 1.12 x 1.99 x 1.00 | IKEA MALM bed frame, high, Twin (headboard 100 cm, footboard 38 cm, headboard on -Z, mattress 0.97 x 1.89): https://www.ikea.com/ca/en/p/malm-bed-frame-high-white-40249490/ |
| `wardrobe` | 0.78 x 0.50 x 1.90 | IKEA BRIMNES wardrobe with 2 doors, doors and knobs on +Z: https://www.ikea.com/gb/en/p/brimnes-wardrobe-with-2-doors-white-40400478/ |
| `toy_storage` | 0.99 x 0.44 x 0.56 | IKEA TROFAST storage combination, a frame plus 9 white boxes 42x30x10 (3 x 3), box fronts and handles toward +Z: https://www.ikea.com/de/en/p/trofast-storage-combination-with-boxes-white-white-s29574451 |
| `king_bed` | 2.089 x 2.111 x 1.00 | IKEA MALM bed frame, King, white (width 82 1/4 in, length 83 1/8 in, headboard 39 3/8 in, footboard 15 in, headboard on -Z, mattress 76 x 79 1/2 in = 1.93 x 2.02): https://www.ikea.com/us/en/p/malm-bed-frame-white-luroey-s49009481/ |
| `armchair` | 0.819 x 0.959 x 1.010 | IKEA STRANDMON wing chair (width 32 1/4 in, depth 37 3/4 in, height 39 3/4 in, seat height 17 3/4 in, seat cushion width 19 1/4 in = 0.489, depth 21 1/4 in = 0.540), winged back on -Z, its seat faces +Z: https://www.ikea.com/us/en/p/strandmon-wing-chair-nordvalla-dark-gray-90359829/ |
| `vanity` | 0.635 x 0.552 x 0.886 | IKEA HEMNES / ORRSJON vanity with sink, 25 in (width 25 in, depth 21 3/4 in, height 34 7/8 in, faucet sold separately), drawer fronts and pulls on +Z: https://www.ikea.com/us/en/p/hemnes-orrsjoen-bathroom-vanity-w-drawers-and-sink-gray-s89649359/ |
| `toilet` | 0.447 x 0.749 x 0.781 | Kohler Cimarron K-3609 (17-5/8 in wide, 29-1/2 in long, 30-3/4 in tall, rim 16-1/2 in = 0.419 m), tall tank on -Z, bowl reaches toward +Z. Place it with its back 0.022 m off the finished wall (the spec's 7/8 in at the wall; bowl front is 0.771 m from the wall): https://techcomm.kohler.com/techcomm/pdf/K-3609_spec_US-CA_Kohler_en.pdf |
| `bathtub` | 1.524 x 0.768 x 0.368 | Kohler Bellwether K-837 alcove bath (60 in x 30-1/4 in, 14 in apron height = 0.356 m, 14-1/2 in overall), apron on +Z, the higher back edge (tile flange) on -Z: https://techcomm.kohler.com/techcomm/pdf/K-837_spec_US-CA_Kohler_en.pdf |
| `towel_rail` | 0.654 x 0.076 x 0.060 | Moen P5124 24 in towel bar (2.375 in post), posts on the wall, bar out on +Z. Mount with the bottom edge at 1.189 m (bar center 48 in = 1.219 m, https://www.bobvila.com/articles/towel-bar-height/ and This Old House, "48 inches is the ideal height", https://www.thisoldhouse.com/bathrooms/installing-a-towel-bar), it sticks out 0.076 m: https://assets.moen.com/shared/docs/product-specifications/p5118sp.pdf |
| `shower` | 1.524 x 0.914 x 1.956 | Sterling Accord 72270100 60x36 alcove shower (60 in, 36 in, 77 in, 3-1/2 in threshold = 0.089 m), walls on -Z, -X and +X, opening and curb on +Z, no glass door: https://techcomm.kohler.com/techcomm/pdf/72270100_spec_US-CA_Sterling_en.pdf |
