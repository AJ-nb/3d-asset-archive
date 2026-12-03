"""Decode each delivery frame; collect technical receipts and review contact sheets."""
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
LENGTHS = (96, 96, 96, 120)


def decode(path, size):
    command = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-xerror', '-threads', '2',
        '-i', str(path), '-an', '-vf', f'scale={size[0]}:{size[1]}:flags=lanczos',
        '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'
    ]
    rgb = subprocess.run(command, check=True, capture_output=True).stdout
    return np.frombuffer(rgb, dtype=np.uint8).reshape(-1, size[1], size[0], 3)


def verify():
    report = {}
    visibility = json.loads((ROOT/'visibility.json').read_text())['shots']
    for layout in ('wide', 'vertical'):
        thumb = (320, 180) if layout == 'wide' else (180, 320)
        board = Image.new('RGB', (5*thumb[0], 4*(thumb[1]+22)), '#172231')
        captions = ImageDraw.Draw(board)
        for shot, expected_n in enumerate(LENGTHS, 1):
            name = f'v{shot}-{layout}'
            path = ROOT/f'{name}.mp4'
            cmd = ['ffprobe', '-v', 'error', '-of', 'json', '-show_streams', str(path)]
            streams = json.loads(subprocess.check_output(cmd))['streams']
            assert len(streams) == 1
            s = streams[0]
            dims = (s['width'], s['height'])
            assert dims == ((1920,1080) if layout == 'wide' else (1080,1920))
            assert s['codec_name'] == 'h264' and s['pix_fmt'] == 'yuv420p'
            assert s['r_frame_rate'] == '24/1' and s['color_space'] == 'bt709'
            frames = decode(path, thumb)
            assert len(frames) == int(s['nb_frames']) == expected_n
            assert abs(float(s['duration']) - expected_n/24)<.0001
            differences = np.abs(np.diff(frames.astype('int16'), axis=0)).mean(axis=(1,2,3))
            assert np.all(differences > 0)
            rows = visibility[name]['all_frames']
            for col,fraction in enumerate((0,.27,.43,.70,1)):
                i = round(fraction*(len(frames)-1))
                x = thumb[0]*col
                y = (thumb[1]+22)*(shot-1)
                board.paste(Image.fromarray(frames[i]), (x,y))
                captions.text((x+6, y+thumb[1]+4), f'{name.upper()}    {i+1:03}/{expected_n}', fill='#f4e8d4')
            report[name] = {
                'file': path.name, 'size_bytes': path.stat().st_size,
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'pixels': list(dims), 'codec': s['codec_name'], 'pixel_format': s['pix_fmt'],
                'matrix': s['color_space'], 'transfer': s['color_transfer'], 'primaries': s['color_primaries'],
                'fps': s['r_frame_rate'], 'decoded_frames': len(frames), 'duration_seconds': float(s['duration']),
                'audio_streams': 0, 'strict_decode': 'passed', 'identical_adjacent_review_frames': 0,
                'adjacent_rgb_mae_at_review_size': {
                    'median': round(float(np.median(differences)),3),
                    'max': round(float(differences.max()),3),
                    'max_transition_zero_based': int(differences.argmax())},
                'minimum_visible_skiff_fraction': min(r['visible_fraction'] for r in rows),
                'last_skiff_center_top_left': rows[-1]['center'],
                'last_skiff_extent_top_left': rows[-1]['bounds']}
            print(name, 'decoded',len(frames), 'motion median/peak', np.median(differences), differences.max(), flush=True)
        board.save(ROOT/f'continuity-{layout}.jpg',quality=91,subsampling=0)
    (ROOT/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


if __name__ == '__main__':
    verify()
