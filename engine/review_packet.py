"""Compact, local GPT handoff. Keep observed evidence separate from later notes."""
import json


def select(row, keys):
    return {k: row[k] for k in keys if k in row}


def packet(data, timers=()):
    config = data['config']
    combat = data['combatAnalysis']
    return {
        'unit': '原片秒数，A 左表盘，B 右表盘。drop 表示填充比例减少量。',
        'range': [config['start'], config['end']],
        'slots': {side: list(slots) for side, slots in config['dials'].items()},
        'actions': [select(a, ('eventId', 'time', 'side', 'slot', 'kind', 'outgoingIds',
                              'closeOrderIds', 'incomingIds', 'continuationDamageIds',
                              'targetQualityIds', 'truncated')) for a in combat['actions']],
        'damage': [select(d, ('eventId', 'time', 'end', 'side', 'drop', 'candidateIds',
                             'closeOrderIds', 'oppositeDamageIds', 'continuationIds'))
                   for d in combat['damage']],
        'timers': [select(t, ('time', 'side', 'slot', 'kind', 'value')) for t in timers],
        'onsets': [select(c, ('id', 'start', 'end', 'victim', 'damageEventIds',
                             'classification', 'priority')) for c in data['onsetAnalysis']['candidates']],
        'warnings': [select(e, ('id', 'side', 'start', 'end', 'label')) for e in data['events']
                     if e['type'] == '质量提示'],
    }


def write_packet(folder, data, timers=()):
    text = json.dumps(packet(data, timers), ensure_ascii=False, indent=2, allow_nan=False)
    (folder/'review-input.json').write_text(text + '\n', encoding='utf-8')
