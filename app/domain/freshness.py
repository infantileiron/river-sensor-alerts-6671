from dataclasses import dataclass
import re
import unicodedata


KEY = re.compile(r'[^\W_][\w-]{0,39}\Z', re.ASCII)


def code(value, label):
    if not isinstance(value, str) or not KEY.fullmatch(value):
        raise ValueError(f'{label}编号无效')
    return value


def integer(value, label, low=0, high=10_000_000):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{label}应在 {low} 至 {high} 间')
    return value


def term(value):
    if not isinstance(value, str) or len(value) > 70:
        raise ValueError('公告主题应为最多 70 字的文本')
    return unicodedata.normalize('NFKC', value).strip().casefold()


@dataclass(frozen=True)
class Window:
    storm: str | None
    age: int


def window(records, reach, minute, policy):
    storms = [row for row in records if row.get('kind') == 'storm' and row['reach'] == reach and
              row['start'] <= minute < row['end']]
    if not storms:
        return Window(None, integer(policy['age']['calm'], '静水时效', 1, 1440))
    current = max(storms, key=lambda row: (row['start'], row['id']))
    return Window(current['id'], integer(policy['age']['storm'], '风雨时效', 1, 1440))


def confidence(alert, sensor, current, minute, minimum):
    if sensor is None or alert['epoch'] != sensor['epoch'] or alert['observed'] < sensor['installed']:
        return '设备代次失效'
    elapsed = minute - alert['observed']
    if elapsed < 0 or elapsed > current.age:
        return '观测超出时效'
    if alert['storm'] != current.storm:
        return '风雨轮次不符'
    quality = alert['confidence'] - elapsed // 4
    if quality < minimum:
        return '观测可信度不足'
    return quality
