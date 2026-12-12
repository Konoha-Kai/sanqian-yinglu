"""复测本期录像中的 11 块取色区。没有原片时可直接阅读随包的 measurements.csv。"""
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np


# 原片 2400×1080，去掉左右各 240 px 后，坐标原点在中间 1920×1080 的左上角。
HP = [(38, 67, 375, 74), (1513, 67, 1844, 74)]
CENTERS = {
    'redSwap': 229, 'redSeal': 347, 'redOne': 471, 'redTwo': 591,
    'blueTwo': 1292, 'blueOne': 1412, 'blueSeal': 1528, 'blueSwap': 1648, 'blueSummon': 1776,
}
SLOTS = {name: (x-28, 201, x+28, 257) for name, x in CENTERS.items()}
BOXES = HP + list(SLOTS.values())
# 三个原片时刻经人工读数，仅用于匹配同一格飞雷神。没有通用数字识别或动作分类。
SAMPLES = {12: 106.323, 15: 106.778, 17: 107.448}
COLUMNS = ['pts', 'red_hp', 'blue_hp', *SLOTS, 'matched_digit', 'IoU']


def crop(frame, box):
    x, y, right, bottom = box
    return frame[y:bottom, x:right]


def keep_mask():
    mask = np.zeros((1080, 1920), np.uint8)
    for box in BOXES:
        crop(mask, box)[:] = 255
    return mask


def measure(frame):
    values = []
    for box in HP:
        b, g, r = cv2.split(crop(frame, box).astype(np.int16))
        red = (r > 172) & (r-b > 54) & (r-g > 48)
        values.append(int(np.sum(red.mean(axis=0) > .4)))
    for box in SLOTS.values():
        _, sat, val = cv2.split(cv2.cvtColor(crop(frame, box), cv2.COLOR_BGR2HSV))
        values.append(round(float(((sat > 72) & (val > 115)).mean()), 3))
    b, g, r = cv2.split(crop(frame, SLOTS['blueOne']).astype(np.int16))
    yellow = (r > 165) & (g > 114) & (g-b > 65) & (r-b > 100)
    return values, yellow


def frames(source):
    cap = cv2.VideoCapture(str(source))
    try:
        if not cap.isOpened():
            raise ValueError('无法打开录像')
        # 可变帧率。同一次解码同时取画面和显示时间，不用帧序号推算秒数。
        cap.set(cv2.CAP_PROP_POS_MSEC, 95000)
        last = -1
        while cap.grab():
            t = round(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000, 6)
            if t <= last:
                raise ValueError('解码器未给出递增的 PTS，请检查 OpenCV / FFmpeg 后端')
            last = t
            if t < 97:
                continue
            if t >= 142:
                break
            ok, image = cap.retrieve()
            if not ok or image.shape[:2] != (1080, 2400):
                raise ValueError('本案例要求 2400×1080 的原始布局，其他录像请用根目录 review.py')
            yield t, image[:, 240:2160]
    finally:
        cap.release()


def match(bits, templates):
    score, value = max((np.count_nonzero(bits & ref) / max(1, np.count_nonzero(bits | ref)), digit)
                       for digit, ref in templates.items())
    return (value if score > .8 else 0), round(score, 3)


def runs(rows):
    """只聚合这次换位窗口里的连续识别，不按读数的次数累计释放。"""
    groups = []
    for row in rows:
        t, digit = float(row[0]), int(row[-2])
        if not 105.4 <= t <= 108.2 or not digit:
            continue
        if not groups or digit != groups[-1]['value'] or t - groups[-1]['end'] > .07:
            groups.append(dict(start=t, value=digit, end=t, samples=1))
        else:
            groups[-1]['end'] = t
            groups[-1]['samples'] += 1
    return groups


def scan(source, output):
    mask = keep_mask()
    times, values, masks = [], [], []
    different = 0
    for t, frame in frames(source):
        a, y = measure(frame)
        b, z = measure(cv2.bitwise_and(frame, frame, mask=mask))
        different += int(a != b or not np.array_equal(y, z))
        times.append(t)
        values.append(b)
        masks.append(z)
    if not times or times[0] > 97.1 or times[-1] < 141.9:
        raise ValueError('录像未覆盖本期测量区间 97–142 秒')
    templates = {}
    for digit, ts in SAMPLES.items():
        i = min(range(len(times)), key=lambda j: abs(times[j]-ts))
        if abs(times[i]-ts) > .04 or np.count_nonzero(masks[i]) < 40:
            raise ValueError(f'{ts} 秒缺少已标注的黄字样本，请核对录像')
        templates[digit] = masks[i]
    rows = [[t, *v, *match(y, templates)] for t, v, y in zip(times, values, masks)]
    stats = dict(frames=len(rows), first=times[0], last=times[-1], pixels=int((mask>0).sum()),
                 area_percent=round(100*float((mask>0).mean()), 3), different_frames=different,
                 samples=SAMPLES, matches=runs(rows))
    output.mkdir(exist_ok=True, parents=True)
    with (output/'measurements.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS)
        w.writerows(rows)
    (output/'mask-check.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return stats


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, default=Path('out/scan'))
    args = parser.parse_args()
    try:
        print(json.dumps(scan(args.source, args.output), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'{exc}\n')
