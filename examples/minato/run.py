"""Build the recorded example from numeric measurements, review notes and script."""
import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from review import read_json, write_report
from report_data import make_round
from examples.minato.read_hud import COLUMNS, HP, runs


def minimax(spec):
    """Two plies, from blue's perspective. No replay outcome is an input."""
    choices = []
    best = float('-inf')
    for move in spec['choices']:
        replies = move['responses']
        floor = min(reply['utility'] for reply in replies)
        # Compute all floors for audit. Also show where alpha-beta could stop.
        cutoff = next((i for i, r in enumerate(replies[:-1], 1)
                       if r['utility'] <= best), None)
        choices.append(dict(move, floor=floor, canStopAfterReply=cutoff))
        best = max(best, floor)
    return dict(spec, choices=choices, value=best,
                recommendation=' / '.join(c['move'] for c in choices if c['floor'] == best))


def stamp(seconds, srt=False):
    t = round(seconds * 1000)
    base = f'{t//60000:02}:{t//1000%60:02}'
    if srt:
        return f'00:{base},{t%1000:03}'
    return base + (f'.{t%1000:03}'.rstrip('0') if t % 1000 else '')


def export_script(story, output):
    cues, lines = [], []
    end = 0
    for scene in story:
        if scene['start'] != end or scene['end'] != end + scene['duration']:
            raise ValueError(f"时间线不连续 {scene['name']}")
        end = scene['end']
        lines.append(stamp(scene['start']) + '　' + scene['vo'])
        for frame, text in scene['captions']:
            t = frame / 30
            if not scene['start'] <= t < end or (cues and t <= cues[-1][0]):
                raise ValueError(f'字幕时序错误 {frame}')
            cues.append((t, text))
    title = '《ASTRA 6.3 教你怎么打火影》\n我这颗丸子，到底该不该冲？'
    script = '\n\n'.join([title] + lines)
    subs = [f'{i}\n{stamp(t, True)} --> {stamp(stop, True)}\n{text}'
            for i, ((t, text), (stop, _)) in enumerate(zip(cues, cues[1:] + [(end, '')]), 1)]
    (output/'narration.txt').write_text(script + '\n', encoding='utf-8')
    (output/'captions.srt').write_text('\n\n'.join(subs) + '\n', encoding='utf-8')
    reader = (HERE/'reader.tpl').read_text(encoding='utf-8')
    data = json.dumps(story, ensure_ascii=False).replace('<', '\\u003c')
    (output/'reader.html').write_text(reader.replace('__STORY__', data), encoding='utf-8')


def build(output, readings=HERE):
    options, = read_json(HERE/'rounds.json')
    check = read_json(readings/'mask-check.json')
    with (readings/'measurements.csv').open(encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source)
        if next(reader) != COLUMNS:
            raise ValueError('请使用本例 read_hud.py 生成的 CSV')
        rows = [[float(x) for x in row] for row in reader]
    times = [row[0] for row in rows]
    if (not times or len(times) != check['frames'] or check['different_frames'] != 0
            or any(t >= u for t, u in zip(times, times[1:]))
            or times[0] != check['first'] or times[-1] != check['last']
            or any(len(r) != len(COLUMNS) for r in rows)
            or runs(rows) != check['matches'] or [r['value'] for r in runs(rows)] != [12, 15, 17]):
        raise ValueError('当前读数与本局自检不符。其他录像请用 review.py 重新分析。')
    hp = {s: [round(r[i] / (box[2] - box[0]), 5) for r in rows]
          for i, (s, box) in enumerate(zip('AB', HP), 1)}
    data = dict(config=dict(start=options['start'], end=options['end'], dials=options['hud']['dials']),
                times=times, hp=hp, combatAnalysis=dict(actions=[], damage=[]), segments=[])
    result = make_round(data, options, 1)
    result['resultsPath'] = 'measurements.csv'
    packet = read_json(HERE/'review-input.json')
    for event in packet['actions']:
        ids = event['outgoingIds'] + event['closeOrderIds']
        detail = '附近的掉血记录 ' + '、'.join(ids) if ids else '未匹配到明确的对手掉血记录'
        result['tracks']['actions'].append(dict(
            time=event['time'], side=event['side'], slot=event['slot'], grade='color',
            origin='通用引擎测量 · ' + event['eventId'], title=event['kind'],
            result=detail + '。图标变化需要结合录像复核。'))
    decision = minimax(read_json(HERE/'choices.json'))
    if decision['time'] != result['trees'][0]['time']:
        raise ValueError('实战和推演必须从同一时刻开始')
    result['example'] = dict(
        slots=['红 · 替身', '红 · 秘卷', '红 · 一技能', '红 · 二技能', '蓝 · 二技能',
               '蓝 · 一技能', '蓝 · 秘卷', '蓝 · 替身', '蓝 · 通灵'],
        rows=[[int(r[1]), int(r[2]), int(r[-2]), *r[3:-2]] for r in rows], decision=decision)
    output.mkdir(exist_ok=True, parents=True)
    export_script(read_json(HERE/'story.json'), output)
    if output.resolve() != HERE:
        shutil.copy2(HERE/'review-input.json', output/'review-input.json')
    for name in ['mask-check.json', 'measurements.csv']:
        if (readings/name).resolve() != (output/name).resolve():
            shutil.copy2(readings/name, output/name)
    (output/'decision.json').write_text(json.dumps(decision, ensure_ascii=False, indent=2) + '\n',
                                        encoding='utf-8')
    write_report([result], output)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'out/minato')
    parser.add_argument('--readings', type=Path, default=HERE, help='本局复测读数所在目录')
    args = parser.parse_args()
    try:
        build(args.output, args.readings)
    except (OSError, ValueError) as error:
        parser.exit(2, f'{error}\n')
    print((args.output/'index.html').resolve())
