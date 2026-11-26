#!/usr/bin/env python3
"""skin_post for the Citizen Science sequencers: the live text MPC draws (values, readouts) in Roboto Medium.

shadow_skin.py writes every live Label as "Titillium Web" SemiBold. MPC embeds Roboto too (Akai's own skins use it with
the Regular and Medium styles), and Roboto reads better at a distance on the device, so swap the face here.
Values stay upper case. Run by gen_vst.py as `python3 skin_post.py <skin dir>` (vst.json "skin_post").
"""
import json
import os
import sys


def walk(o, n):
    if isinstance(o, dict):
        f = o.get("font")
        if isinstance(f, dict) and f.get("name") == "Titillium Web":
            f["name"] = "Roboto"
            f["style"] = "Medium" if f.get("style") in ("SemiBold", "Bold", "Medium") else "Regular"
            n[0] += 1
        for v in o.values():
            walk(v, n)
    elif isinstance(o, list):
        for v in o:
            walk(v, n)


skin = sys.argv[1]
path = os.path.join(skin, "Plugin Skins", "TUI.json")
if not os.path.exists(path):
    path = os.path.join(skin, "TUI.json")
d = json.load(open(path))
n = [0]
walk(d, n)
json.dump(d, open(path, "w"), indent=1)
print("skin_post: %d live text label(s) -> Roboto" % n[0])
