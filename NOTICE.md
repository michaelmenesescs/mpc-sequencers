# Third-party components and attribution

## Code

| part | licence | notes |
|---|---|---|
| `ports/*/src/engine.*` — ML-185, snake, sting engines | MIT, © 2026 Michael Meneses (Citizen Science) | SPDX header in each file |
| `ports/sting/src/dsp/Generator.hpp` | MIT, © 2026 Vulpes79 | vendored from [mattsp1290/acid-generator](https://github.com/mattsp1290/acid-generator) at `795b1fcf7e359b95ad41b649de71e8d5c9144468` (2026-02-11); upstream licence unmodified in `ports/sting/src/dsp/LICENSE-MIT`, also shipped in the release zip |
| `fonts/RobotoMono[wght].ttf` | SIL Open Font License 1.1 | [Google Fonts / Roboto Mono Project Authors](https://github.com/googlefonts/robotomono); `fonts/OFL-RobotoMono.txt`. Only used to draw the baked skin labels — the glyphs are rasterised into the skin's PNGs |
| Roboto (live values) | — | not shipped: MPC draws live parameter text itself, with the Roboto faces Akai embeds in MPC OS |
| VST2 wrapper, skin generator, packager (`tools/build_port.sh` path via mpc-vst-plugins) | MIT, © 2026 sd88me | [open-mpc/mpc-vst-plugins](https://github.com/open-mpc/mpc-vst-plugins) at the commit pinned in the build notes; used unmodified |

## Design attribution (no code taken)

- **ML-185** is an original 8-stage stage sequencer in the style of the classic M185 / Metropolis stage
  sequencer. Neither the hardware nor any of its firmware or code is used.
- **snake** is a clean-room implementation of the *idea* of [MDD Snake](https://maxforlive.com/library/device/4771/mdd-snake)
  (Maxime Dangles), itself a take on the Make Noise René cartesian sequencer. No Max for Live patch,
  device or code is used or copied; the interaction model was reimplemented from documented behaviour.
- **sting** is a clean-room implementation of the *idea* of [STING by Skinnerbox](https://maxforlive.com/library/device/4260/sting-by-skinnerbox)
  (Iftah Gabbai): a seeded, deterministic 303-style pattern generator. No Max patch is used or copied.
  Its generation core is the MIT acid-generator above, which is itself explicitly Sting-inspired.

The names "ML-185", "snake" and "sting" are the names of these Citizen Science plugins. "Metropolis",
"René", "MDD Snake", "STING", "Skinnerbox", "Ableton Move", "Schwung", "MPC", "Force" and "Akai" belong
to their owners; this project is not affiliated with or endorsed by any of them.
