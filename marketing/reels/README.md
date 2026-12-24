# Aster reels

Vertical videos (1080 × 1920, 24 fps, H.264 + AAC) built in Blender from Python scripts.

| Script | Reel | Length |
| --- | --- | --- |
| `r01_windows.py` | Everyone sees you from a different window | 9.25 s |
| `r05_bigger.py` | You're bigger in their eyes (shots `A` and `B`) | 10 s |
| `r07_scrapbook.py` | I said INFJ / My friends said ENFP | 9.5 s |

The look is drawn manga, not shaded 3D. Blender renders only the raw layers (flat
colour, one hard light, depth, normals, object ids) and the drawing happens after:

- `bl.py`: shared flowers, people, materials, keyframes and layer rendering.
- `npr.py`: the drawing. Pen lines that are redrawn every few frames, hard shadow
  shapes, screentone, hatching, painted colour, clouds, paper, balloons, speed lines.
- `finish.py`: per-reel settings, lettering, panel, balloons, logo ending, sound and
  encoding. Wording for reels 1 and 5 lives here, so it can change without rendering
  again. The scrapbook's words are paper in the scene, so those need a new render.
- `music.py`: the music and sound effects, synthesised from scratch.

## Run

Rendered frames, fonts and videos stay out of Git. Put them in any folder:

```bash
export WORK=/path/to/work                     # holds venv/, fonts/, frames/, out/
python3.13 -m venv $WORK/venv
$WORK/venv/bin/pip install "bpy==5.2.6" numpy scipy numba pillow opencv-python-headless OpenEXR

export SPP=4 PCT=100                                      # about 6 s a frame on 4 cores
./run.sh r07_scrapbook.py still 1 85 199                  # quick checks, then finish.py r07 85 199
./run.sh r07_scrapbook.py anim 1 228 2                    # stop-motion: every 2nd frame
./run.sh r01_windows.py anim 1 222 1
SHOT=A ./run.sh r05_bigger.py anim 1 66 1
SHOT=B ./run.sh r05_bigger.py anim 1 174 1
$WORK/venv/bin/python music.py
$WORK/venv/bin/python finish.py r07                       # r01, r05, r07 -> out/*.mp4
$WORK/venv/bin/python finish.py r05 40 186                # stills only -> out/prev_*.jpg

./run.sh r07_scrapbook.py blend $WORK/scrapbook.blend     # open the scene in Blender
```

`anim` skips frames that already exist, so an interrupted render can be resumed. Delete
old frames after changing a scene. Run one render at a time: several at once are slower.
Frames are 20 to 45 MB each, so allow about 16 GB.

Fonts in `$WORK/fonts` (all from Google Fonts, SIL OFL): `caveat`, `newsreader`,
`newsreader-i`, `nunito`, `nunito-b`, `rozha` (DM Serif Display), `league` (League
Gothic), `playfair`, `inter-b`, each as `<name>.ttf`.
