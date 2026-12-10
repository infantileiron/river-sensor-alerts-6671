from .freshness import code, integer, term, window


def sensor_for(records, value):
    station = code(value, '测站')
    row = next((item for item in records if item['id'] == station and item.get('kind') == 'sensor'), None)
    if row is None:
        raise ValueError('未登记的测站')
    return row


def replace(payload, records):
    row = sensor_for(records, payload.get('station'))
    recent = max((alert['observed'] for alert in records if alert.get('station') == row['id'] and
                  alert.get('kind') == 'alert' and alert['epoch'] == row['epoch']), default=row['installed'])
    at = integer(payload.get('minute'), '换设备时间', recent + 1)
    epoch = integer(payload.get('epoch'), '设备代次', 1)
    if epoch != row['epoch']:
        raise ValueError('设备代次已经变化')
    serial = code(payload.get('serial'), '设备序号')
    if any(item.get('serial') == serial for item in records):
        raise ValueError('设备序号仍在使用')
    changed = dict(row, installed=at, serial=serial, epoch=epoch + 1)
    return {'changes': [changed], 'response': {'station': row['id'], 'epoch': changed['epoch'], 'retired_serial': row['serial']}}


def file_alert(payload, records, policy):
    alert = code(payload.get('alert'), '公告')
    if any(row['id'] == alert for row in records):
        raise ValueError('公告号已使用')
    row = sensor_for(records, payload.get('station'))
    observed = integer(payload.get('observed'), '观测分钟', row['installed'])
    if payload.get('epoch') != row['epoch'] or type(payload.get('epoch')) is not int:
        raise ValueError('公告引用已退役设备')
    storm = window(records, row['reach'], observed, policy).storm
    if payload.get('storm') != storm:
        raise ValueError('公告引用的风雨轮次不能覆盖观测分钟')
    topic = term(payload.get('topic'))
    if topic not in set(policy['aliases'].values()):
        raise ValueError('未登记的观测主题')
    title = payload.get('title')
    if not term(title) or type(payload.get('public')) is not bool:
        raise ValueError('须填写公告标题及公开状态')
    current = {'id': alert, 'kind': 'alert', 'title': title, 'station': row['id'], 'epoch': row['epoch'],
               'topic': topic, 'reach': row['reach'], 'storm': storm, 'observed': observed,
               'confidence': integer(payload.get('confidence'), '观测置信', 0, 100), 'public': payload['public'],
               'value_mm': integer(payload.get('value_mm'), '毫米读数', 0, 50_000)}
    return {'changes': [current], 'response': {'alert': alert, 'storm': storm, 'observed': observed}}


def apply(command, payload, records, policy, context):
    if command == 'replace_sensor':
        return replace(payload, records)
    if command == 'file_alert':
        return file_alert(payload, records, policy)
    raise ValueError('未知测站操作')
