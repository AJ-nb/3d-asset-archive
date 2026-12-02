"""Export every validated horizontal section as a true-scale standalone SVG."""
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
DEST = EVIDENCE / "sections-svg-1mm.zip"
NUMBER = r"-?\d+\.\d{5}"
COMMAND = re.compile(rf"M({NUMBER}) ({NUMBER})L({NUMBER}) ({NUMBER})")
SEGMENT = struct.Struct("<ffff")
LAYER_HEADER = struct.Struct("<iI")
SVG = "{http://www.w3.org/2000/svg}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def layers(report):
    digest = hashlib.sha256()
    source = EVIDENCE / report["archive"]["file"]
    with gzip.open(source, "rb") as data:
        def take(count):
            block = data.read(count)
            require(len(block) == count, "Unexpected end of binary archive")
            digest.update(block)
            return block

        require(take(8) == b"X7SLICE1", "Invalid binary archive signature")
        total, = struct.unpack("<I", take(4))
        require(total == report["layers"], "Binary layer count disagrees with validation report")
        for i in range(total):
            y, count = LAYER_HEADER.unpack(take(8))
            require(y == report["firstYmm"] + i, f"Missing or out-of-order layer at record {i}")
            yield y, count, take(count * SEGMENT.size)
        require(data.read(1) == b"", "Unexpected trailing binary data")
    require(digest.hexdigest() == report["archive"]["uncompressedSha256"], "Input archive digest mismatch")


def name(y):
    return f"Y{y:04d}mm.svg"


def canvas(report):
    b = report["worldBoundsMm"]
    x = math.floor(b["minX"]) - 5
    z = math.floor(b["minZ"]) - 5
    width = math.ceil(b["maxX"]) + 5 - x
    height = math.ceil(b["maxZ"]) + 5 - z
    return f"{x} {z} {width} {height}", f"{width}mm", f"{height}mm"


def write_zip(target, report, drawing, index):
    view_box, width, height = drawing
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for y, count, raw in layers(report):
            require(index.get(y) == count, f"CSV line count mismatch at {y} mm")
            path = "".join(f"M{x0:.5f} {z0:.5f}L{x1:.5f} {z1:.5f}"
                           for x0, z0, x1, z1 in SEGMENT.iter_unpack(raw))
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" width="{width}" height="{height}">'
                   f'<title>黑白调 X7 Max · 水平截面 Y = {y} mm</title>'
                   '<desc>Digital model section in millimetres. +X is right; front (+Z) is down. '
                   'All layers share one coordinate frame and true-scale viewport.</desc>'
                   f'<path d="{path}" fill="none" stroke="#164957" stroke-width="0.35" stroke-linecap="round"/></svg>')
            # A fixed timestamp keeps regenerated archives reproducible.
            member = ZipInfo(name(y), date_time=(1980, 1, 1, 0, 0, 0))
            archive.writestr(member, svg.encode("utf-8"), compress_type=ZIP_DEFLATED, compresslevel=6)


def verify_zip(target, report, drawing, index):
    seen, segment_total, max_roundoff = 0, 0, 0.0
    with ZipFile(target) as archive:
        require(archive.testzip() is None, "ZIP CRC verification failed")
        require(archive.namelist() == [name(y) for y in sorted(index)], "ZIP member list mismatch")
        for y, count, raw in layers(report):
            root = ET.fromstring(archive.read(name(y)))
            require(root.tag == SVG + "svg", "Incorrect SVG root")
            require(tuple(root.attrib[k] for k in ["viewBox", "width", "height"]) == drawing, "Canvas mismatch")
            path = root.find(SVG + "path").attrib["d"]
            end, verified = 0, 0
            for match, original in zip(COMMAND.finditer(path), SEGMENT.iter_unpack(raw), strict=True):
                require(match.start() == end, "Unexpected path data")
                max_roundoff = max(max_roundoff, *(abs(float(v) - expected) for v, expected in zip(match.groups(), original)))
                end = match.end()
                verified += 1
            require(end == len(path) and verified == count == index[y], f"SVG segment count mismatch at {y} mm")
            segment_total += verified
            seen += 1
    require(seen == report["layers"] and segment_total == report["totalTraceSegments"], "Final counts mismatch")
    require(max_roundoff <= 0.0000050001, "SVG coordinates exceed five-decimal rounding tolerance")
    return {"layers": seen, "segments": segment_total, "zipCRC": "pass",
            "maxSvgRoundingVsBinaryMm": max_roundoff, "commonViewBox": drawing[0]}


def main():
    report = json.loads((EVIDENCE / "validation.json").read_text(encoding="utf-8"))
    with (EVIDENCE / "section-index.csv").open(encoding="utf-8", newline="") as file:
        index = {int(row["y_mm"]): int(row["segments"]) for row in csv.DictReader(file)}
    require(len(index) == report["layers"], "CSV layer count disagrees with validation report")
    drawing = canvas(report)
    with tempfile.TemporaryDirectory(dir=EVIDENCE) as temp:
        target = Path(temp) / DEST.name
        write_zip(target, report, drawing, index)
        result = verify_zip(target, report, drawing, index)
        target.replace(DEST)
    result["bytes"] = DEST.stat().st_size
    result["zipSha256"] = hashlib.sha256(DEST.read_bytes()).hexdigest()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
