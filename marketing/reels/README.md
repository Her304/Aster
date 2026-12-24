# Aster reels

Vertical videos (1080 × 1920, 24 fps, H.264 + AAC) built in Blender from Python scripts.

| Script | Reel | Length |
| --- | --- | --- |
| `r01_windows.py` | Everyone sees you from a different window | 9.25 s |
| `r05_bigger.py` | You're bigger in their eyes (shots `A` and `B`) | 10 s |
| `r07_scrapbook.py` | I said INFJ / My friends said ENFP | 9.5 s |

- `bl.py`: shared flowers, materials, keyframes and rendering.
- `finish.py`: paint filter, type, logo ending, grain, sound and encoding. Wording
  for reels 1 and 5 lives here, so it can change without rendering again. The
  scrapbook's words are paper in the scene, so changing those means a new render.
- `music.py`: the music and sound effects, synthesised from scratch.

## Run

Rendered frames, fonts and videos stay out of Git. Put them in any folder:

```bash
export WORK=/path/to/work                     # holds venv/, fonts/, frames/, out/
python3.13 -m venv $WORK/venv
$WORK/venv/bin/pip install "bpy==5.2.6" numpy scipy pillow opencv-python-headless

PCT=35 SPP=16 ./run.sh r07_scrapbook.py still 1 85 200    # quick checks
./run.sh r07_scrapbook.py anim 1 228 2                    # stop-motion: every 2nd frame
SPP=20 PCT=75 ./run.sh r01_windows.py anim 1 222 1
SHOT=A SPP=28 PCT=75 ./run.sh r05_bigger.py anim 1 66 1
SHOT=B SPP=28 PCT=75 ./run.sh r05_bigger.py anim 1 174 1
$WORK/venv/bin/python music.py
$WORK/venv/bin/python finish.py r07                       # r01, r05, r07

./run.sh r07_scrapbook.py blend $WORK/scrapbook.blend     # open the scene in Blender
```

`anim` skips frames that already exist, so an interrupted render can be resumed.

Fonts in `$WORK/fonts` (all from Google Fonts, SIL OFL): `caveat`, `newsreader`,
`newsreader-i`, `nunito`, `nunito-b`, `rozha` (DM Serif Display), `league` (League
Gothic), `playfair`, `inter-b`, each as `<name>.ttf`.
