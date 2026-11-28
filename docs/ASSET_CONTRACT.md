# Ultimate Farmers — asset contract (shared by texture agent and code agent)

Mod id: `ultimatefarmers`. Minecraft 1.21.11, Fabric. Package: `com.ultimatefarmers`.
All textures are PNG, RGBA, in `src/main/resources/assets/ultimatefarmers/textures/`.
Only the texture agent writes PNG files; only the code agent writes everything else.

## Items — `textures/item/<name>.png`, 32x32
Food: `rice`, `strawberry`, `cabbage`, `blackberry`, `tomato`, `onion`, `corn`
Seeds / planting items: `rice_seeds`, `strawberry_bush`, `cabbage_seeds`, `blackberry_bush`,
`tomato_seeds`, `onion_seeds`, `corn_seeds`
Tool: `knife` (iron blade pointing up-right, wooden handle bottom-left, like vanilla swords)
Slices: `tomato_slices`, `cabbage_slices`, `onion_slices`
Dishes (served in a bowl): `vegetable_salad`, `berry_salad`, `vegetable_soup`, `tomato_soup`,
`onion_soup`, `corn_soup`, `rice_bowl`
Block items reuse block models (no separate texture needed): `cutting_board`, `cooking_pot`
(texture agent also provides `textures/item/cooking_pot.png` 32x32 as an inventory icon fallback).

## Crop blocks — `textures/block/<crop>_stage<N>.png`, 32x32, N = 0..3
Rendered with the vanilla `crop` (#) model or `cross` model, transparent background.
- `rice_stage0..3` (crop model; stage3 = golden grain heads)
- `cabbage_stage0..3` (crop model; stage3 = big green head)
- `tomato_stage0..3` (crop model; stage3 = vine with red tomatoes)
- `onion_stage0..3` (crop model; stage3 = green tops + visible white/purple bulbs)
- `corn_stage0..3` (cross model; tall stalk; stage3 = yellow cobs)
- `strawberry_bush_stage0..3` (cross model; stage3 = red strawberries)
- `blackberry_bush_stage0..3` (cross model; stage3 = dark purple berries)

## Cutting board — `textures/block/`, 32x32
`cutting_board_top`, `cutting_board_side` (light oak wood, board is 2px-high slab 14x14 wide in model)

## Cooking pot (3D model ~1.5x1.5 blocks) — `textures/block/`, 64x64, each texture is applied
to a whole face (UV 0..16), so each must tile/read well when stretched on one face:
`cooking_pot_side` (dark iron/copper pot wall with rivets), `cooking_pot_bottom`,
`cooking_pot_top_rim` (rim seen from above), `cooking_pot_inner` (inner wall, darker),
`cooking_pot_soup` (liquid surface, orange-ish broth), `cooking_pot_handle` (metal handle),
`cooking_pot_lid` (optional, lid top)

## GUI — `textures/gui/`, 256x256 sheets (Minecraft GUI convention, unused area transparent)
### `textures/gui/container/cooking_pot.png`
- Panel 176x166 at (0,0), vanilla-style grey container background with border.
- 6 ingredient slots (18x18 slot frames, inner 16x16 at +1) in a 3x2 grid, top-left slot
  frame at (29,16): x = 29, 47, 65; y = 16, 34.
- Bowl slot frame at (47, 56) (18x18) with faint bowl silhouette.
- Output slot: 26x26 big frame at (119, 30) (item drawn at 124,35).
- Progress arrow (empty) at (90, 34), 24x17.
- Filled progress arrow sprite at (176, 0), 24x17 (drawn left-to-right as it fills).
- Heat/fire icon empty at (93, 54) 14x14; lit flame sprite at (176, 17) 14x14.
- Player inventory 3x9 slot frames top-left at (7, 83), hotbar at (7, 141).
- Title area top-left; "Inventory" label at (8, 72).
### `textures/gui/farming_skills.png`
- Panel 230x200 at (0,0): parchment / wooden farm-themed background with border.
- Skill row frame sprite at (0, 200), 200x24 (used 3 times for 3 skills).
- Progress bar empty at (0, 224) 100x8; full (green) at (100, 224) 100x8.
- "Upgrade" button sprite normal at (200, 200) 20x20, hovered at (220, 200) 20x20,
  disabled at (200, 220) 20x20 (green plus sign).
- Skill icons 16x16 at y=240: green thumb (sapling/leaf) at (0,240), harvest (wheat) at (16,240),
  chef (pot/spoon) at (32,240).

## Mod icon
`src/main/resources/assets/ultimatefarmers/icon.png`, 128x128.
