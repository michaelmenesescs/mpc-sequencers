# mpc-sequencers

MIDI-generator plugins for Akai's MPC OS standalone host (MPC Live / Live II / One / X / Key, Force —
32-bit ARM), plus the Elektron-style skin system they share. Three sequencers:

| plugin | what it is | pages | params |
|---|---|---|---|
| **ML-185** | 8-stage stage sequencer: per-stage pitch, pulses (1-8), gate mode (Off/Single/Multi/Hold), slide, accent; length, direction, rate, swing, gate length, scale, root, octave | PITCH / PULSES / GATES / SLD-ACC / PLAY / KEY | 53 |
| **snake** | cartesian sequencer: a 4×4 node grid played by two clocks (X and Y) along a snake path (rows, columns, spiral, zigzag), per-node pitch, gate and glide | PITCH A (1-8) / PITCH B (9-16) / GATES / GLIDES / CLOCK / KEY | 59 |
| **sting** | generative acid sequencer: seeded, deterministic 303-style patterns from density, chaos, accent and slide probabilities | MAIN / KEY | 17 |

Each is a VST2 plugin the MPC loads on a **plugin track**, and a *MIDI generator*: MPC ignores a VST's
MIDI output, so the plugin opens its own ALSA sequencer port and you point a MIDI track (or hardware)
at it. See "Routing" below.

## The screen follows the Q-Link page

That is the whole design rule here, and it is what makes these feel like hardware:

* every tab is cut into **Q-Link sub-pages** (`qlinks "PITCH" = pitch1,…,pitch8` in the layout), and each
  widget line carries `banks="PITCH"`, so only that page's row is drawn. The eight knobs under your hand
  always match what is on screen, at full size.
* values are MPC's live text (Roboto Medium, the face Akai's own skins use); labels are baked into the
  artwork in **Roboto Mono** so nothing falls back to the renderer's 5×7 bitmap font.
* controls are 56-96 px; rings, meters and keys are drawn by `tools/gen_assets.py`, not taken from the
  stock looks.

## Layout of this repo

```
ports/<id>/src/          the engine (MIT, SPDX header in each file)
ports/<id>/vst/vst.json  port definition: name, vendor, uid, version, sources, layout, art
ports/<id>/vst/params.json  the parameter list (index order = VST parameter order)
ports/<id>/vst/layout.el.conf  GENERATED: the Elektron skin layout (edit the generator, not this)
ports/<id>/vst/el/       GENERATED: knob rings, meters, keys
tools/gen_assets.py      draws the skin assets (rings, meters, numbered keys, SLD/ACC keys)
tools/gen_layout_*.py    writes each layout.el.conf
tools/skin_post.py       swaps the live text face to Roboto (run by gen_vst.py)
fonts/                   Roboto Mono (SIL OFL 1.1)
licenses/<id>/           the notices shipped inside each release zip as LICENSES/
```

## Building

Needs Docker and the [mpc-vst-plugins](https://github.com/open-mpc/mpc-vst-plugins) tools (wrapper,
`tools/gen_vst.py`, `tools/release.py`). It is not vendored here; point `MV` at a checkout.

```sh
MV=~/mpc-vst-plugins

# 1. assets + layout for a port, and the skin previews (page_N.png, one per Q-Link page)
python3 tools/gen_assets.py ports/ml185/vst/el ffb000
python3 tools/gen_layout_ml185.py
docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD":/w -v "$MV":/mv:ro -e SKIN_PREVIEW=/w/ports/ml185/vst/build/preview \
  -w /w/ports/ml185/vst mpc-vst-html-art python3 /mv/tools/gen_vst.py vst.json

# 2. compile + render the skin (armv7, Gen1 MPC/Force)
"$MV/tools/build_port.sh" ports/ml185/vst/vst.json armv7

# 3. package (current install.sh / uninstall.sh / plugin_list.awk templates + plugin.json)
python3 "$MV/tools/release.py" --so ports/ml185/vst/build/ml185.so \
  --skin "ports/ml185/vst/build/skin/Citizen Science - VST - ML-185" \
  --entry ports/ml185/vst/build/pluginlist-entry.xml \
  --version 1.2.0 --id ml-185 --repo michaelmenesescs/mpc-sequencers --license MIT \
  --extra licenses/ml185:LICENSES -o dist
```

An offline host test exists in the mpc-vst-plugins repo (`tools/test_port.sh <port>/vst/vst.json`), and
each port has a small simulator under `test/` that prints the notes it would send.

## Installing

Unzip, then copy `portable/Citizen Science - VST - <name>/` into `VST2 Plugins/` on a drive
(`/sdcard/VST2 Plugins` on the internal drive, `/media/<card>/VST2 Plugins` on a card) with External
Plugin Support on in Preferences → Enhancements, and restart MPC: no root shell needed on MPC OS
3.10.1+. On a card, MPC only picks the folder up if the card is inserted at boot. The zip's own
`install.sh` does the same from a root shell (stop MPC, copy, register, start MPC).

Note: installing into `/sdcard/Synths` instead of a `VST2 Plugins` folder loads the plugin but draws
**no skin** — the Synths folder has to be listed as a content location for that.

## Routing (why there is an ALSA port)

MPC ignores a VST's MIDI output, so a generator cannot simply emit notes on its own track. Each plugin
opens an ALSA sequencer client (`ML-185 <n>`, `snake <n>`, `sting <n>`) and you pick that as the input
of the track that should play the notes — that track can be an MPC instrument/synth plugin or, for
hardware, a MIDI track routed to the output port you want. Regenerating, seeds, rates and the rest are
ordinary parameters, so they automate.

## Licences

Engines and glue: **MIT**, see [LICENSE](LICENSE). Third-party parts (Roboto Mono under the SIL OFL 1.1,
the vendored MIT `Generator.hpp` in sting, and the wrapper/tools from mpc-vst-plugins) are listed in
[NOTICE.md](NOTICE.md); their notices ship inside every release zip under `LICENSES/`.

The three plugins reimplement ideas from hardware and Max for Live devices; no Max patches or vendor
firmware are used or copied. Not affiliated with Akai, inMusic or Ableton.
