"""Build the presentation contact sheet, responsive web images and numerical image checks."""
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'stills'
WEB = OUT / 'web'
WEB.mkdir(exist_ok=True)

PLATES = [
    ('01-Hero', '横版主视觉', (2400, 1500)),
    ('02-Hero-portrait', '竖版主视觉', (1440, 1800)),
    ('03-Docked-reference', '回仓接驳 / 正视', (1800, 1350)),
    ('04-Arm-and-rollers', '右拖布外摆 / 底部机构', (1900, 1450)),
    ('05-Optical-window', '前部光学窗 / 透明上盖', (1850, 1120)),
    ('08-Wash-deck', '基站内部 / 洗盘布局', (1650, 1050)),
    ('06-Pair-transparent', '透明整套 / RGBA', (1900, 1450)),
]


def zero_string(stream):
    result = bytearray()
    while True:
        byte = stream.read(1)
        if not byte:
            raise EOFError('Unexpected end of EXR header')
        if byte == b'\0':
            return result.decode('ascii')
        result.extend(byte)


def exr_header(path):
    with path.open('rb') as stream:
        assert struct.unpack('<I', stream.read(4))[0] == 20000630
        version = struct.unpack('<I', stream.read(4))[0]
        attributes = {}
        while key := zero_string(stream):
            kind = zero_string(stream)
            length = struct.unpack('<I', stream.read(4))[0]
            attributes[key] = (kind, stream.read(length))
    channels = []
    types = set()
    payload = io.BytesIO(attributes['channels'][1])
    while channel := zero_string(payload):
        pixel_type, _, _, _ = struct.unpack('<i4sii', payload.read(16))
        channels.append(channel)
        types.add({0: 'uint32', 1: 'float16', 2: 'float32'}[pixel_type])
    window = struct.unpack('<iiii', attributes['dataWindow'][1])
    required = ['Combined', 'Depth', 'Normal', 'Diffuse Color', 'Diffuse Direct', 'Diffuse Indirect',
                'Glossy Color', 'Glossy Direct', 'Glossy Indirect',
                'Transmission Color', 'Transmission Direct', 'Transmission Indirect']
    groups = sorted({channel.rsplit('.', 1)[0].split('.')[-1] for channel in channels})
    assert all(name in groups for name in required), groups
    assert window == (0, 0, 1407, 879), window
    result = {'size_px': [window[2] + 1, window[3] + 1], 'version': version,
              'storage': sorted(types), 'bytes': path.stat().st_size, 'groups': groups, 'channels': channels}
    try:
        import OpenEXR
    except ImportError:
        return result
    raw = OpenEXR.File(str(path), separate_channels=True).channels()
    assert sorted(raw) == sorted(channels)
    values = {}
    for name, channel in raw.items():
        plane = channel.pixels
        assert plane.shape == (880, 1408)
        assert bool(np.isfinite(plane).all()), name
        values[name] = [float(plane.min()), float(plane.max())]
    for name, span in values.items():
        if name.endswith(('Combined.R', 'Depth.Z', 'Normal.X')):
            assert span[1] > span[0], name
    result['pixel_decode'] = {'library': f'OpenEXR {OpenEXR.__version__}', 'all_samples_finite': True,
                              'min_max': values}
    return result


def font(name, size):
    return ImageFont.truetype(str(Path('C:/Windows/Fonts') / name), size)


def signature(name):
    return hashlib.sha256((ROOT / 'scripts' / name).read_bytes()).hexdigest()


width, height = 2464, 1190
sheet = Image.new('RGB', (width, height), '#eeeee8')
draw = ImageDraw.Draw(sheet)
title_font, label_font, subtitle_font = font('simsun.ttc', 54), font('msyh.ttc', 24), font('msyh.ttc', 19)
numeral_font = font('arial.ttf', 25)
draw.text((46, 29), '净，自有章法。', font=title_font, fill='#193a3b')
draw.text((width - 47, 58), 'DJI ROMO P2   /   水箱版产品静帧', font=label_font, fill='#193a3b', anchor='rm')
draw.line((48, 112, width - 48, 112), fill='#b8c1b8', width=2)
margin, gap, box_w, box_h = 48, 18, 578, 405
checks = {}
for i, (stem, title, expected) in enumerate(PLATES):
    path = OUT / f'{stem}.png'
    x, y = margin + (i % 4) * (box_w + gap), 143 + (i // 4) * 508
    with Image.open(path) as original:
        original.load()
        assert original.size == expected, (path, original.size, expected)
        pix = np.asarray(original.convert('RGB'))
        selected = pix.reshape(-1, 3)
        record = {'size_px': list(original.size), 'mode': original.mode, 'bytes': path.stat().st_size}
        if original.mode == 'RGBA':
            alpha = original.getchannel('A')
            arr = np.asarray(alpha)
            mask = alpha.point(lambda n: 255 if n >= 16 else 0)
            bounds = mask.getbbox()
            assert bounds is not None
            left, top, right, bottom = bounds
            outer = [left, top, original.width - right, original.height - bottom]
            assert min(outer) >= 20, outer
            assert all(arr[a, b] == 0 for a in (0, -1) for b in (0, -1))
            record.update(alpha_box_over_15=list(bounds), frame_margins_px=outer,
                          alpha_zero_fraction=round(float((arr == 0).mean()), 6),
                          alpha_partial_fraction=round(float(((arr > 0) & (arr < 255)).mean()), 6))
            selected = pix[arr > 200]
        record['all_rgb_250_or_above_fraction'] = round(float((selected.min(axis=1) >= 250).mean()), 6)
        record['any_rgb_255_fraction'] = round(float((selected.max(axis=1) == 255).mean()), 6)
        record['max_channel_99_9_percentile'] = float(np.percentile(selected.max(axis=1), 99.9))
        checks[stem] = record
        if original.mode == 'RGB':
            web = original.copy()
            web.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            web.save(WEB / f'{stem}.webp', format='WEBP', quality=88, method=6)
        thumb = original.copy()
        thumb.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
        display = Image.new('RGB', (box_w, box_h), '#d7dad4')
        if original.mode == 'RGBA':
            grid = ImageDraw.Draw(display)
            for col in range(0, box_w, 22):
                for row in range(0, box_h, 22):
                    if (col // 22 + row // 22) % 2:
                        grid.rectangle((col, row, col + 21, row + 21), fill='#c3cbc5')
        place = ((box_w - thumb.width) // 2, (box_h - thumb.height) // 2)
        display.paste(thumb, place, thumb if thumb.mode == 'RGBA' else None)
        sheet.paste(display, (x, y))
    draw.text((x, y + box_h + 15), title, font=label_font, fill='#193a3b')
    draw.text((x, y + box_h + 51), f'{expected[0]} × {expected[1]}', font=subtitle_font, fill='#59706b')

exr = exr_header(OUT / '07-Hero-passes.exr')
x, y = margin + 3 * (box_w + gap), 651
draw.rectangle((x, y, x + box_w - 1, y + box_h - 1), fill='#153b3a')
draw.text((x + 33, y + 37), 'OpenEXR', font=numeral_font, fill='#d8e5d9')
draw.text((x + 33, y + 130), '分层合成', font=title_font, fill='#f2f3e9')
draw.text((x + 33, y + 225), 'Combined / Normal / Depth', font=numeral_font, fill='#d8e5d9')
draw.text((x + 33, y + 270), 'Diffuse / Glossy / Transmission', font=numeral_font, fill='#d8e5d9')
draw.text((x, y + box_h + 15), '横版主视觉 / 合成通道', font=label_font, fill='#193a3b')
draw.text((x, y + box_h + 51), f'1408 × 880   ·   {len(exr["channels"])} channels', font=subtitle_font, fill='#59706b')
sheet.save(OUT / 'Contact-sheet.jpg', quality=93, subsampling=0, optimize=True)

report = {'renderer': 'Cycles; AgX Medium High Contrast; OptiX on NVIDIA GeForce RTX 5070',
          'model_sources_sha256': {name: signature(name) for name in ('robot.py', 'station.py')},
          'stills': checks, 'openexr': exr,
          'scope': 'Public-reference visual reconstruction. Wash deck internal positions are production estimates.'}
(OUT / 'image-quality.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('Verified', len(checks), 'PNGs and', len(exr['channels']), 'OpenEXR channels.')
