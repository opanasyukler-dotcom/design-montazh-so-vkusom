#!/bin/bash
# The belly reels' clips: 1080x1920, 30 fps, no audio; her face blurred (YuNet, tools/face_blur.py) wherever she appears.
# usage: tools/make_belly_clips.sh <drive dir> <pub dir> <yunet.onnx>   (then: python3 tools/prep_belly_motion.py <drive dir> <models dir> <pub dir>)
set -e
D=$(realpath "$1"); P=$2; Y=$(realpath "$3"); T=$(dirname "$(realpath "$0")")
mkdir -p "$P"; cd "$P"
for f in 9039 9040 9041 9042 9048; do [ -f v$f.mp4 ] || ffmpeg -v error -y -i $D/IMG_$f.mov -an -vf "scale=1080:1920:flags=lanczos,fps=30" -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p v$f.mp4; done
[ -f v9029.mp4 ] || python3 $T/face_blur.py $D/IMG_9029.mov v9029.mp4 0 16.2 $Y --top 0.07 --noface 1
if [ ! -f v9030.mp4 ]; then   # the bend: the detector loses her head, so keyed blurs on top
  python3 $T/face_blur.py $D/IMG_9030.mov v9030_fb.mp4 0 32 $Y --top 0.09 --k 1.5 --maxw 300 --score 0.75
  python3 $T/extra_blur.py v9030_fb.mp4 v9030.mp4 $T/blur_keys_9030.json
fi
[ -f v9178.mp4 ] || python3 $T/face_blur.py $D/IMG_9178.mov v9178.mp4 28 44.5 $Y --maxw 400 --k 1.6
[ -f v9179.mp4 ] || python3 $T/face_blur.py $D/IMG_9179.mov v9179.mp4 36 80 $Y --maxw 400
[ -f v9435.mp4 ] || python3 $T/face_blur.py $D/IMG_9435.mov v9435.mp4 22 90 $Y --minw 24 --maxw 300 --k 1.75
[ -f v9436.mp4 ] || python3 $T/face_blur.py $D/IMG_9436.mov v9436.mp4 0 62 $Y --minw 24 --maxw 300 --k 1.4
echo VIDS_DONE
