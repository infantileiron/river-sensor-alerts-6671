from collections import Counter, defaultdict

from app import feedback, releases
from app.errors import BusinessError, Conflict
from app.jsoncodec import load


def _invalid(generation):
    return Conflict("Stored observations failed validation", details={"generation": generation})


def _observed_items(db, generation):
    exposure_items = {}
    rows = db.execute("SELECT id, ids FROM impressions WHERE generation=? ORDER BY id", (generation,))
    for row in rows:
        try:
            items = load(row["ids"])
        except BusinessError as error:
            raise _invalid(generation) from error
        if (not isinstance(items, list)
                or any(not isinstance(item, str) or not item.strip() or len(item) > 1024
                       or any(ord(letter) < 32 for letter in item) for item in items)
                or len(set(items)) != len(items)):
            raise _invalid(generation)
        exposure_items[row["id"]] = set(items)
    return exposure_items


def _response_counts(db, generation, exposures):
    responders = defaultdict(set)
    counts = Counter()
    rows = db.execute(
        "SELECT impression,item,event FROM responses JOIN impressions ON impressions.id=responses.impression "
        "WHERE impressions.generation=? ORDER BY impression,item,event", (generation,))
    for row in rows:
        key, item, event = row["impression"], row["item"], row["event"]
        if event not in feedback.EVENTS or item not in exposures[key]:
            raise _invalid(generation)
        responders[event].add(key)
        counts[event] += 1
    return counts, responders


def _rate(numerator, denominator):
    # 保留 9 位小数：1/2_000_001 这类低至约 5e-7 的比例若只留 6 位会被舍成 0.0，
    # 导致当班唯一一笔空查在空查率上“消失”。
    return round(numerator / denominator, 9) if denominator else None


def _per_million(numerator, denominator):
    # 交班口径：每百万笔中的空查数，末位保留 2 位（误差不超过 0.01 笔）。
    # 直接用原始整数计数换算，避免先截断比例再放大带来的精度损失。
    return round(numerator * 1_000_000 / denominator, 2) if denominator else None


def _summarize(db, release):
    generation = release["generation"]
    exposure_items = _observed_items(db, generation)
    counts, responders = _response_counts(db, generation, exposure_items)
    impressions = len(exposure_items)
    nonempty = sum(bool(exposed) for exposed in exposure_items.values())
    distinct = len({item for items in exposure_items.values() for item in items})
    return {"generation": generation, "impressions": impressions, "events": dict(counts),
            "exposures": sum(map(len, exposure_items.values())), "nonempty_impressions": nonempty,
            "distinct_exposed_items": distinct,
            "event_impression_rates": {event: _rate(len(responders[event]), nonempty)
                                       for event in sorted(feedback.EVENTS)},
            "empty_result_rate": _rate(impressions - nonempty, impressions),
            "empty_result_per_million": _per_million(impressions - nonempty, impressions)}


def _delta(current, previous):
    old_rates, new_rates = previous["event_impression_rates"], current["event_impression_rates"]
    return {
        "impressions": current["impressions"] - previous["impressions"],
        "exposures": current["exposures"] - previous["exposures"],
        "events": {event: current["events"].get(event, 0) - previous["events"].get(event, 0)
                   for event in sorted(feedback.EVENTS)},
        "event_impression_rates": {event: (round(new - old_rates[event], 6)
                                           if new is not None and old_rates[event] is not None else None)
                                   for event, new in new_rates.items()},
    }


def measurements(db, generation):
    release = releases.get_release(db, generation)
    current = _summarize(db, release)
    parent = release["parent"]
    previous = _summarize(db, releases.get_release(db, parent)) if parent is not None else None
    return {**current, "previous": previous, "delta": _delta(current, previous) if previous is not None else None}
