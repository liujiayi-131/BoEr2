#!/usr/bin/env python3
"""Compute aspect-ratio-preserving dimensions (contain) or crop box (cover) for an image
into a target container, optionally producing a fitted/cropped image file.

Usage:
    python3 fit_image.py --image fig.png --width 7.5 --height 4.5 --mode contain
    python3 fit_image.py --image fig.png --width 7.5 --height 4.5 --mode cover --out fig_crop.png

Prints target width/height (inches) and, for cover, the crop box in the source image.
For cover, --out writes a cropped PNG/JPEG via PIL. Exits nonzero on error.
"""
import argparse
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--width", type=float, required=True, help="container width in inches")
    ap.add_argument("--height", type=float, required=True, help="container height in inches")
    ap.add_argument("--mode", choices=["contain", "cover"], default="contain")
    ap.add_argument("--out", default=None, help="write fitted/cropped image (cover only)")
    args = ap.parse_args()

    if not os.path.exists(args.image):
        print("ERROR: image not found: %s" % args.image, file=sys.stderr)
        sys.exit(1)

    try:
        from PIL import Image
    except ImportError:
        print("ERROR: Pillow is required. Install with: pip install Pillow", file=sys.stderr)
        sys.exit(2)

    im = Image.open(args.image)
    w, h = im.size
    if w <= 0 or h <= 0:
        print("ERROR: invalid image dimensions", file=sys.stderr)
        sys.exit(1)

    src_ratio = w / h
    box_ratio = args.width / args.height

    if args.mode == "contain":
        # scale so the whole image fits inside the box
        if src_ratio >= box_ratio:
            out_w, out_h = args.width, args.width / src_ratio
        else:
            out_w, out_h = args.height * src_ratio, args.height
        print(json_out := {
            "mode": "contain", "source_px": [w, h],
            "target_in": [round(out_w, 3), round(out_h, 3)], "crop_box": None,
        })
    else:  # cover: fill the box, crop overflow (center crop)
        if src_ratio >= box_ratio:
            crop_h = h
            crop_w = int(h * box_ratio)
        else:
            crop_w = w
            crop_h = int(w / box_ratio)
        left = (w - crop_w) // 2
        top = (h - crop_h) // 2
        box = (left, top, left + crop_w, top + crop_h)
        print(json_out := {
            "mode": "cover", "source_px": [w, h],
            "target_in": [args.width, args.height], "crop_box": list(box),
        })
        if args.out:
            im.crop(box).save(args.out)
            print("Wrote cropped image -> %s" % args.out)

    sys.stdout.flush()


if __name__ == "__main__":
    main()
