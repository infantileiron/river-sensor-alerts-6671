from collections import Counter

from .freshness import code, confidence, integer, term, window


def evaluate(query, records, policy, context):
    reach = code(query.get('reach'), '河段')
    minute = integer(query.get('minute'), '查询分钟')
    kind = term(query.get('text', ''))
    topic = policy['aliases'].get(kind, kind)
    minimum = integer(policy['minimum'], '最低可信度', 1, 100)
    current = window(records, reach, minute, policy)
    installed = {row['id']: row for row in records if row.get('kind') == 'sensor' and row['reach'] == reach}
    results, excluded = [], Counter()
    for alert in records:
        if alert.get('kind') != 'alert' or not alert['public'] or reach != alert['reach']:
            continue
        if topic and topic != alert['topic'] and kind not in term(alert['title']):
            continue
        sensor = installed.get(alert['station'])
        quality = confidence(alert, sensor, current, minute, minimum)
        if isinstance(quality, str):
            excluded[quality] += 1
            continue
        results.append({'id': alert['id'], 'title': alert['title'], 'station': sensor['id'],
                        'sensor_epoch': sensor['epoch'], 'observed': alert['observed'], 'quality': quality,
                        'value_mm': alert['value_mm'], 'elapsed': minute - alert['observed']})
    results.sort(key=lambda item: (-item['quality'], item['elapsed'], item['id']))
    return {'items': results, 'excluded': dict(excluded), 'storm': current.storm, 'maximum_age': current.age}
