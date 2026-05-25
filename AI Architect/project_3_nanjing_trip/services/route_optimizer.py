import math
from datetime import date, timedelta
from typing import Optional

from .attractions import HOME_BASE, get_attraction_by_id, get_all_attractions

# Dragon Boat Festival 2026 holiday window
DRAGON_BOAT_2026 = {date(2026, 6, 19), date(2026, 6, 20), date(2026, 6, 21)}

# Attractions that are always walkable together in one Zhongshan Park cluster
ZHONGSHAN_PARK_CLUSTER = {"mingxiaoling", "yinyuetai", "xiaohuo_chezhe", "yanquhu", "zijinshan_adventure", "meiling_palace"}
ZHONGSHAN_GATE_CLUSTER = {"zhongshaling", "nanjing_museum"}

# Areas that can be merged if small enough
MERGEABLE_PAIRS = [("城中区", "老城南")]


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _travel_time_min(from_loc: dict, to_loc: dict) -> int:
    km = _haversine_km(from_loc["lat"], from_loc["lng"], to_loc["lat"], to_loc["lng"])
    minutes = int((km / 30.0) * 60) + 5
    return max(10, minutes)


def _travel_time_from_home(attraction: dict) -> int:
    # Attractions east of lng 118.75 → car estimate (~30 min)
    # Attractions west of lng 118.75 → subway S3 (~40 min)
    if attraction["lng"] > 118.75:
        return 30
    return 40


def _time_to_minutes(t: str) -> int:
    h, m = map(int, t.split(":"))
    return h * 60 + m


def _minutes_to_time(minutes: int) -> str:
    h = minutes // 60
    m = minutes % 60
    return f"{h:02d}:{m:02d}"


def _group_attractions(selected: list[dict]) -> list[list[dict]]:
    """Group selected attractions into day buckets by area, max 4 per day."""
    area_buckets: dict[str, list] = {}
    for a in selected:
        area = a["area"]
        area_buckets.setdefault(area, []).append(a)

    days: list[list[dict]] = []

    for area, attrs in area_buckets.items():
        if area == "紫金山区":
            # Split into two clusters: park cluster and gate cluster
            park = [a for a in attrs if a["id"] in ZHONGSHAN_PARK_CLUSTER]
            gate = [a for a in attrs if a["id"] in ZHONGSHAN_GATE_CLUSTER]
            other = [a for a in attrs if a["id"] not in ZHONGSHAN_PARK_CLUSTER and a["id"] not in ZHONGSHAN_GATE_CLUSTER]
            # gate + other attractions go together (they're near the east gate)
            gate_day = gate + other
            if park:
                days.append(park)
            if gate_day:
                days.append(gate_day)
        else:
            # Split into chunks of max 4
            for i in range(0, len(attrs), 4):
                days.append(attrs[i:i + 4])

    # Merge small adjacent area days
    days = _merge_small_days(days, area_buckets)
    return days


def _merge_small_days(days: list[list[dict]], area_buckets: dict) -> list[list[dict]]:
    """Merge 城中区 + 老城南 if combined size <= 4 and both are small."""
    for area_a, area_b in MERGEABLE_PAIRS:
        bucket_a = area_buckets.get(area_a, [])
        bucket_b = area_buckets.get(area_b, [])
        if len(bucket_a) <= 2 and len(bucket_b) <= 2 and bucket_a and bucket_b:
            combined = bucket_a + bucket_b
            # Remove individual day buckets and replace with merged
            days = [d for d in days if not (_all_in(d, bucket_a) or _all_in(d, bucket_b))]
            days.append(combined)
    return days


def _all_in(day: list, bucket: list) -> bool:
    bucket_ids = {a["id"] for a in bucket}
    day_ids = {a["id"] for a in day}
    return bool(day_ids) and day_ids.issubset(bucket_ids)


def _order_day(
    attractions: list[dict],
    day_date: date,
    nap_minutes: int,
) -> list[dict]:
    """Return ordered events for one day using greedy nearest-neighbor."""
    events = []
    current_loc = HOME_BASE
    clock = 8 * 60 + 30  # 08:30 departure from home
    unvisited = list(attractions)
    nap_inserted = False

    # First attraction travel from home
    if unvisited:
        # Sort all by travel time from home to find best start
        unvisited.sort(key=lambda a: _travel_time_from_home(a))
        first = unvisited.pop(0)
        travel = _travel_time_from_home(first)
        events.append({
            "type": "travel",
            "from": HOME_BASE["name"],
            "to": first["name"],
            "depart_time": _minutes_to_time(clock),
            "arrive_time": _minutes_to_time(clock + travel),
            "duration_min": travel,
            "transport": "地铁S3线" if first["lng"] <= 118.75 else "自驾",
        })
        clock += travel
        arrive_time = _minutes_to_time(clock)

        # Check if we need to insert nap before this attraction
        clock, nap_inserted, events = _maybe_insert_nap(
            clock, nap_minutes, nap_inserted, events
        )

        depart = clock + first["visit_duration_min"]
        events.append({
            "type": "attraction",
            "id": first["id"],
            "name": first["name"],
            "arrive_time": arrive_time if not nap_inserted or clock == _time_to_minutes(arrive_time) else _minutes_to_time(clock),
            "depart_time": _minutes_to_time(depart),
            "duration_min": first["visit_duration_min"],
            "booking_required": first["booking_status"] in ("red", "yellow"),
            "booking_status": first["booking_status"],
            "booking_note": first["booking_note"],
        })
        clock = depart
        current_loc = first

    # Remaining attractions: greedy nearest-neighbor
    while unvisited:
        # Check if there's time for any more
        if clock >= 17 * 60 + 30:
            break

        # Insert nap if needed
        clock, nap_inserted, events = _maybe_insert_nap(
            clock, nap_minutes, nap_inserted, events
        )

        # Find nearest unvisited
        next_attr = min(unvisited, key=lambda a: _travel_time_min(current_loc, a))
        travel = _travel_time_min(current_loc, next_attr)
        arrive = clock + travel
        depart = arrive + next_attr["visit_duration_min"]

        # Stop if would run too late
        if arrive >= 17 * 60 + 30:
            break

        events.append({
            "type": "travel",
            "from": current_loc["name"],
            "to": next_attr["name"],
            "depart_time": _minutes_to_time(clock),
            "arrive_time": _minutes_to_time(arrive),
            "duration_min": travel,
            "transport": "步行/景区接驳" if travel <= 15 else "自驾/打车",
        })
        clock = arrive

        # Check nap again after travel
        clock, nap_inserted, events = _maybe_insert_nap(
            clock, nap_minutes, nap_inserted, events
        )

        actual_depart = clock + next_attr["visit_duration_min"]
        events.append({
            "type": "attraction",
            "id": next_attr["id"],
            "name": next_attr["name"],
            "arrive_time": _minutes_to_time(clock),
            "depart_time": _minutes_to_time(actual_depart),
            "duration_min": next_attr["visit_duration_min"],
            "booking_required": next_attr["booking_status"] in ("red", "yellow"),
            "booking_status": next_attr["booking_status"],
            "booking_note": next_attr["booking_note"],
        })
        clock = actual_depart
        current_loc = next_attr
        unvisited.remove(next_attr)

    # Always insert nap if not yet done — 3-year-old needs it regardless of schedule length
    if not nap_inserted and len(attractions) > 0:
        nap_start = max(clock, nap_minutes)
        nap_end = nap_start + 90
        events.append({
            "type": "nap",
            "label": "午睡时间",
            "start_time": _minutes_to_time(nap_start),
            "end_time": _minutes_to_time(nap_end),
            "duration_min": 90,
            "note": "附近咖啡厅休息或车内小睡 (3岁宝宝午睡)",
        })
        clock = nap_end
        nap_inserted = True

    # Return home event
    return_travel = _travel_time_from_home({"lat": current_loc["lat"], "lng": current_loc["lng"]})
    events.append({
        "type": "return",
        "from": current_loc["name"],
        "to": HOME_BASE["name"],
        "depart_time": _minutes_to_time(clock),
        "arrive_time": _minutes_to_time(clock + return_travel),
        "duration_min": return_travel,
        "transport": "地铁/自驾",
    })

    return events


def _maybe_insert_nap(
    clock: int, nap_minutes: int, nap_inserted: bool, events: list
) -> tuple[int, bool, list]:
    """Insert nap block if clock has reached nap time and nap not yet done."""
    if not nap_inserted and clock >= nap_minutes:
        nap_end = max(clock, nap_minutes) + 90  # 90-min nap
        events.append({
            "type": "nap",
            "label": "午睡时间",
            "start_time": _minutes_to_time(max(clock, nap_minutes)),
            "end_time": _minutes_to_time(nap_end),
            "duration_min": 90,
            "note": "附近咖啡厅休息或车内小睡 (3岁宝宝午睡)",
        })
        return nap_end, True, events
    return clock, nap_inserted, events


def _get_area_label(day_attractions: list[dict]) -> str:
    areas = list({a["area"] for a in day_attractions})
    return " + ".join(areas)


def _build_booking_reminders(
    days: list[dict], trip_start_date: date
) -> list[dict]:
    reminders = []
    for day_plan in days:
        day_date = date.fromisoformat(day_plan["date"])
        for event in day_plan["events"]:
            if event["type"] != "attraction":
                continue
            attr = get_attraction_by_id(event["id"])
            if not attr:
                continue
            if attr["booking_status"] == "red" and attr["booking_days_ahead"]:
                deadline = day_date - timedelta(days=attr["booking_days_ahead"])
                days_until_deadline = (deadline - trip_start_date).days
                reminders.append({
                    "attraction_name": attr["name"],
                    "attraction_id": attr["id"],
                    "scheduled_date": day_date.isoformat(),
                    "booking_deadline": deadline.isoformat(),
                    "days_ahead": attr["booking_days_ahead"],
                    "platform": attr["booking_platform"] or "官方渠道",
                    "booking_note": attr["booking_note"],
                    "urgent": days_until_deadline <= 3,
                })
            elif attr["booking_status"] == "yellow" and day_date in DRAGON_BOAT_2026:
                reminders.append({
                    "attraction_name": attr["name"],
                    "attraction_id": attr["id"],
                    "scheduled_date": day_date.isoformat(),
                    "booking_deadline": (day_date - timedelta(days=1)).isoformat(),
                    "days_ahead": 1,
                    "platform": "支付宝小程序",
                    "booking_note": f"{attr['name']}安排在端午节假日期间，需通过支付宝预约准入",
                    "urgent": True,
                })

    reminders.sort(key=lambda r: r["booking_deadline"])
    return reminders


def optimize_route(
    selected_ids: list[str],
    trip_start_date: str,
    nap_time: str = "12:30",
) -> dict:
    """Main entry point: returns day plans, unscheduled attractions, and booking reminders."""
    start = date.fromisoformat(trip_start_date)
    nap_minutes = _time_to_minutes(nap_time) if nap_time != "flexible" else 13 * 60

    # Resolve attraction objects
    selected = []
    unscheduled_ids = []
    for aid in selected_ids:
        attr = get_attraction_by_id(aid)
        if attr:
            selected.append(attr)
        else:
            unscheduled_ids.append(aid)

    if not selected:
        return {"days": [], "unscheduled": unscheduled_ids, "booking_reminders": []}

    # Group into day buckets
    day_buckets = _group_attractions(selected)

    # Schedule each day
    day_plans = []
    for i, bucket in enumerate(day_buckets):
        day_date = start + timedelta(days=i)
        events = _order_day(bucket, day_date, nap_minutes)
        day_plans.append({
            "day_number": i + 1,
            "date": day_date.isoformat(),
            "area": _get_area_label(bucket),
            "events": events,
        })

    booking_reminders = _build_booking_reminders(day_plans, start)

    return {
        "days": day_plans,
        "unscheduled": unscheduled_ids,
        "booking_reminders": booking_reminders,
    }
