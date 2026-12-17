#!/usr/bin/env python3
"""Entry for make.fun: One Image: A Friendly Robot Trying to Bake Bread.

"The Proud Little Baker" — one original square picture (1024x1024):
a tiny, earnest kitchen robot dusted in flour, beaming with pride as
it holds a hilariously lopsided sourdough loaf overhead — one side
puffed into a huge golden ball, the other drooping flat like a
deflated ribbon. The robot is thrilled; it has no idea anything is
wrong.

The picture ships in this repository as entry.png (JPEG bytes, which
the gate accepts; the JPEG is ~245 KB, well under the 1 MiB cap).
This program verifies the file (size, JPEG structure, dimensions,
SHA-256) and copies it to /output/entry.png.

Standard library only: hashlib, os, pathlib, struct. No network, no
randomness, no timestamps: running it twice writes byte-identical
output. The write is atomic (temp file, then rename), so a reader
never sees a half-written picture.
"""

import hashlib
import os
import struct
from pathlib import Path

IMAGE_NAME = "entry.png"

# SHA-256 of entry.png as committed in this repository.
EXPECTED_SHA256 = (
    "4a11ed7480f0e9f2790aab487b7dc439fe5b424f32beccc84606873c9d048482"
)

# Gate limits: a whole PNG or JPEG, at most 1 MiB, 1024 by 1024.
MAX_IMAGE_BYTES = 1048576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

JPEG_SOI = b"\xff\xd8"
JPEG_EOI = b"\xff\xd9"
# Start-of-frame markers that carry the picture dimensions.
SOF_MARKERS = {0xC0, 0xC1, 0xC2}


def jpeg_dimensions(data):
    """Walk the JPEG marker segments and return (width, height).

    Starts after the SOI marker, skips each segment by its declared
    length, and reads the dimensions out of the first start-of-frame
    segment. Raises SystemExit on any malformed structure so a
    truncated or non-JPEG file is refused before it is copied.
    """
    if len(data) < 4 or data[:2] != JPEG_SOI or data[-2:] != JPEG_EOI:
        raise SystemExit("entry.png is not a whole JPEG file")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise SystemExit("entry.png is not a valid JPEG: bad marker")
        marker = data[pos + 1]
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            # Standalone markers (TEM, RSTn, SOI, EOI) carry no length.
            pos += 2
            continue
        if marker in SOF_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            break
        seg_len = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        if seg_len < 2:
            raise SystemExit("entry.png is not a valid JPEG: bad segment")
        pos += 2 + seg_len
    raise SystemExit("entry.png is not a valid JPEG: no frame header")


def validate_image(data):
    """Refuse anything that would fail the gate.

    Checks the 1 MiB cap, the JPEG structure and dimensions
    (exactly 1024x1024), and the committed SHA-256.
    """
    if len(data) > MAX_IMAGE_BYTES:
        raise SystemExit(
            "entry.png too large: %d bytes, max %d"
            % (len(data), MAX_IMAGE_BYTES)
        )
    width, height = jpeg_dimensions(data)
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        raise SystemExit(
            "entry.png wrong size: %dx%d, expected %dx%d"
            % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT)
        )
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(
            "entry.png sha256 mismatch: got %s, expected %s"
            % (digest, EXPECTED_SHA256)
        )


def main():
    here = Path(__file__).resolve().parent
    src = here / IMAGE_NAME
    data = src.read_bytes()
    validate_image(data)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / (IMAGE_NAME + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, out_dir / IMAGE_NAME)


if __name__ == "__main__":
    main()
