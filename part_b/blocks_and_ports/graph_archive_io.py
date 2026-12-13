"""Read graph archive metadata without unpacking the dataset."""

import struct
from pathlib import Path


def handoff_root(archive):
    """Return the prefix of the single handoff manifest, including any trailing slash."""
    manifests = [name for name in archive.namelist() if Path(name).name == "manifest.json"]
    if len(manifests) != 1:
        raise ValueError("Expected exactly one manifest.json in the handoff ZIP.")
    return manifests[0].removesuffix("manifest.json")


def image_scale(archive, path, long_side):
    """Convert PNG coordinates to the evaluation resolution using the IHDR dimensions."""
    with archive.open(path) as image:
        header = image.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Expected a PNG image for {path}.")
    width, height = struct.unpack(">II", header[16:24])
    if not width or not height:
        raise ValueError(f"Invalid PNG dimensions for {path}.")
    return long_side / max(width, height)
