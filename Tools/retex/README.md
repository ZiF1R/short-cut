# retex — visual refresh tools (cover-art palette)

Pipeline used for the `feat/update-ui` visual redesign. All tools are
offline (no Unity needed) and idempotent.

- `ase.py` — minimal Aseprite reader/writer. Keeps chunk layout byte-conservative
  (only pixel payloads and sizes are rewritten) so Unity's Aseprite importer
  keeps accepting the files.
- `repalette.py` — remaps every tile `.aseprite` to the banner palette
  (copper -> green, board -> dark floor, red/blue accents) and redraws
  `path-ground` with the subtle grid. `--preview` writes a before/after
  montage to `%TEMP%/opencode/retex_preview.png`.
- `entities.py` — regenerates Player / ShortCircuit / Finish PNGs
  (charge orb, hazard spark, finish pad).
- `add_volume.py` — inserts a Global Volume (bloom profile) into every
  scene, enables menu-camera post-processing, sets camera clear colors.
- `tune_fx.py` — brightens TracePulses and the player trail.
- `preview.py` — composes a level scene PNG from the tilemaps + entities:
  `python preview.py Level_2_3 out.png`

Target palette (from `Tools/cover_gen_3d.py`): floor #0c1814, grid #1a3a2e,
walls #22a870, edges #aaffd2, charge #78fffa, hazard #ff4646, finish #46ff9c.
