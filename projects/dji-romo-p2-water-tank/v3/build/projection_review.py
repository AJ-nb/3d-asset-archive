"""Build the offline two-view comparison from the signed-off visual landmark report."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
NAMES = {
    'buttons_center': '双键中心', 'perforated_shield_center': '穿孔罩中心',
    'rear_dustbin_center': '集尘盒中心', 'ribbed_filter_insert_center': '滤芯中心',
    'right_striped_cover_center': '右侧条纹盖', 'right_orange_ring_center': '右侧橙环',
    'right_rear_disc_center': '右后圆盖', 'left_duct_screw': '左侧风道紧固点',
    'arc_left_end': '保险杠左端', 'arc_right_end': '保险杠右端',
    'upper_round_cap_center': '上部圆盖', 'upper_striped_inset_center': '上部格栅',
    'service_window_upper_left': '检修窗左上角', 'service_window_lower_right': '检修窗右下角',
    'bay_arch_center': '回仓拱口中心', 'left_charging_pad': '左侧触片',
    'right_charging_pad': '右侧触片', 'center_lower_port': '下部中央接口',
    'left_optical_patch_center': '左侧光学片', 'middle_optical_patch_center': '中部光学片',
    'right_optical_patch_center': '右侧光学片', 'window_release_center': '检修窗释放位'
}


def main():
    source = ROOT / 'qa/revision/geometry-fit-with-landmarks.json'
    views = json.loads(source.read_text(encoding='utf8'))['views']
    data = {}
    for key, view in views.items():
        x0, y0, x1, y1 = view['render_bbox_native']
        width = x1 - x0
        rows = []
        for name, point in view['visually_located_landmarks'].items():
            u, v = point['reference_bbox_uv']
            # Both projections share a centre and width. Their aspect ratios are retained.
            reference = [x0 + u * width, (y0 + y1) / 2 + (v - .5) * view['height_per_width_reference'] * width]
            rows.append(dict(name=NAMES[name], render=point['observed_neutral_pixel'],
                             reference=[round(val, 2) for val in reference], delta=point['offset_pct_of_product_width']))
        data[key] = dict(original=view['official_source'], rows=rows)
    template = (ROOT / 'build/projection_review.html').read_text(encoding='utf8')
    page = template.replace('/*PROJECTION_DATA*/null', json.dumps(data, ensure_ascii=False))
    (ROOT / 'review/shape-fit.html').write_text(page, encoding='utf8')


if __name__ == '__main__':
    main()
