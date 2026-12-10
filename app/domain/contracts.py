PROFILE = {
    'title': '源汀水情·公开测站公告', 'direction': '测站公告相关性与换表失效',
    'summary': '源汀水情站的 7 位值班员把上下游维护记录和公开水情合在同一检索入口。河堤巡查只领取与当前风雨轮次及设备代次一致的公告。',
    'object': '河段公开水情公告和采样测站', 'outcome': '含采样年龄、信心等级和设备版号的河段公告卡',
    'workflow': ['06:30 接收夜雨过境的两站摘要。', '06:40 搜索新湾河段水位并复核最新设备版本。',
                 '07:00 复查观测置信，隔离未挂牌记录。', '07:10 登记旧测站替换，旧设备公告立即停止推荐。',
                 '07:15 巡查员切到同河段的副测站公告。', '08:00 副站读数过期后保留明确的缺测原因。'],
}
POLICY = {'age': {'storm': 35, 'calm': 90}, 'minimum': 70, 'aliases': {'水位': 'stage', 'stage': 'stage', '流速': 'flow'}}
OTHER_POLICY = dict(POLICY, minimum=75)
RECORDS = [
    {'id': 'RA-101', 'kind': 'alert', 'title': '新湾桥位 水位', 'station': 'BRIDGE', 'epoch': 7,
     'topic': 'stage', 'reach': 'bend', 'storm': 'D37', 'observed': 401, 'confidence': 96, 'public': True, 'value_mm': 3140},
    {'id': 'RA-104', 'kind': 'alert', 'title': '新湾水尺 水位', 'station': 'WEIR', 'epoch': 3,
     'topic': 'stage', 'reach': 'bend', 'storm': 'D37', 'observed': 398, 'confidence': 88, 'public': True, 'value_mm': 3100},
    {'id': 'RA-105', 'kind': 'alert', 'title': '私用桥位 水位', 'station': 'BRIDGE', 'epoch': 7,
     'topic': 'stage', 'reach': 'bend', 'storm': 'D37', 'observed': 405, 'confidence': 100, 'public': False, 'value_mm': 3210},
    {'id': 'BRIDGE', 'kind': 'sensor', 'reach': 'bend', 'epoch': 7, 'installed': 362, 'serial': 'SN-707'},
    {'id': 'WEIR', 'kind': 'sensor', 'reach': 'bend', 'epoch': 3, 'installed': 130, 'serial': 'SN-501'},
    {'id': 'D37', 'kind': 'storm', 'reach': 'bend', 'start': 376, 'end': 447},
]
Q = {'text': '水位', 'reach': 'bend', 'minute': 407}
DEMOS = [(Q, 'RA-101'), (dict(Q, reach='delta'), None), (dict(Q, minute=500), None)]
COMMANDS = {'replace_sensor': '核对设备序号和换站时间，原子关闭旧设备公告。',
            'file_alert': '按现役设备及云团轮次签发一笔可查询的水情摘要。'}
