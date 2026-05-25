# Project 3 — 南京家庭旅游规划助手

## What This Is
A FastAPI web app for planning a family trip to Nanjing (June 9–25, 2026). The family stays in Jiangpu (north of Yangtze River). Two kids: 3 years old and 6 years old. The 3-year-old needs a guaranteed 90-minute nap block at 12:30 every day.

## How to Run
```bash
# From inside project_3_nanjing_trip/
.venv/bin/uvicorn main:app --reload
# Open http://localhost:8000
```

Note: `uv` is not in the shell PATH — always use `.venv/bin/` directly.

## Key Files

| File | Purpose |
|------|---------|
| `main.py` | FastAPI app, API endpoints, LLM tip pre-generation at startup |
| `services/attractions.py` | All 25 attraction records + HOME_BASE + AREAS list |
| `services/route_optimizer.py` | Day-grouping logic, greedy nearest-neighbor ordering, nap scheduling |
| `static/index.html` | Single-file frontend — all CSS and JS embedded |
| `.env` | Contains `SUPER_MIND_API_KEY` (OpenAI-compatible LLM) |

## Architecture

### Backend (`main.py`)
- `GET /` — serves `static/index.html`
- `GET /api/attractions` — returns all 25 attractions + home base + areas list
- `POST /api/optimize-route` — takes `selected_ids`, `trip_start_date`, `nap_time`; returns day plans + booking reminders
- `GET /api/attraction-tip/{id}` — returns pre-generated LLM tip from cache; returns `"正在生成中 ⏳"` if not ready yet
- On startup: `_pregenerate_all()` fires as a background task, calling LLM once per attraction with 1-second delay between calls (rate-limit protection). Tips are stored in `_tip_cache: dict[str, str]`.
- LLM: `AsyncOpenAI(base_url="https://space.ai-builders.com/backend/v1")`, model `gpt-5`

### Attraction Data (`services/attractions.py`)
Each attraction has these fields:
```python
{
  "id": str,              # snake_case unique ID
  "name": str,            # Chinese name
  "name_en": str,         # English name
  "tier": str,            # SSS | 星耀 | 钻石 | 黄金 | 白银 | 青铜
  "lat": float,
  "lng": float,
  "area": str,            # one of AREAS list
  "booking_status": str,  # "red" | "yellow" | "green"
  "price": int,           # in yuan (0 = free)
  "price_note": str,      # display string
  "hours_open": str,      # "HH:MM" or "全天"
  "hours_close": str,
  "booking_platform": str | None,
  "booking_days_ahead": int | None,
  "booking_note": str,
  "holiday_only": bool,   # True = only needs booking on public holidays
  "kid_friendly_note": str,
  "visit_duration_min": int,
  "indoor": bool,
  "nap_friendly": bool,
  "tags": list[str],
}
```

**Booking status meanings:**
- `red` = must book in advance (e.g. 南京博物院 7 days ahead)
- `yellow` = only needs booking on public holidays (e.g. 夫子庙 during Dragon Boat Festival)
- `green` = walk-in, no booking needed

**Dragon Boat Festival 2026:** June 19–21. `yellow` attractions need booking during this window.

**Home base:** Jiangpu station area (`lat: 32.065, lng: 118.625`)
- Travel to east-of-118.75 attractions: 30 min by car
- Travel to west-of-118.75 attractions: 40 min by subway (Line S3)

### Tier System (user's personal priority)
Maps to user-friendly labels in the UI:
| Tier | UI Label | Color |
|------|----------|-------|
| SSS | ⭐ 必去 | Gold |
| 星耀 | ⭐ 必去 | Gold |
| 钻石 | 💎 强烈推荐 | Blue |
| 黄金 | 👍 推荐 | Amber |
| 白银 | 🕐 有时间去 | Gray |
| 青铜 | 💭 可选 | Bronze |

**Current tier assignments (as of last update):**
- 必去 (SSS/星耀): 南京博物院, 红山动物园, 栖霞寺, 牛首山文化旅游区, 夫子庙, 老门东, 鸡鸣寺, 紫金山探险公园, 明孝陵, 南京城墙（中华门）
- 强烈推荐 (钻石): 台城
- 推荐 (黄金): 德基艺术博物馆, 朝天宫, 音乐台, 美龄宫, 玄武湖, 梧桐大道小火车, 莫愁湖, 大报恩寺, 狮子桥美食街
- 有时间去 (白银): (currently empty after reassignment — check file)
- 可选 (青铜): 中山陵, 南京总统府, 燕雀湖, 先锋书店, 南京海底世界

### Route Optimizer (`services/route_optimizer.py`)
- Groups attractions by `area` into day buckets (max 4 per day)
- Special handling for 紫金山区: split into two clusters
  - `ZHONGSHAN_PARK_CLUSTER` = {mingxiaoling, yinyuetai, xiaohuo_chezhe, yanquhu, zijinshan_adventure, meiling_palace}
  - `ZHONGSHAN_GATE_CLUSTER` = {zhongshaling, nanjing_museum}
- Merges 城中区 + 老城南 if combined ≤ 4 attractions
- Within each day: greedy nearest-neighbor ordering
- **Nap block**: always inserted — either when clock reaches 12:30, or appended after all attractions if day ends early. Duration: 90 min. Note: "附近咖啡厅休息或车内小睡"
- Returns: `{ days: [...], unscheduled: [...], booking_reminders: [...] }`

### Frontend (`static/index.html`)
Three-panel layout: left sidebar (280px) + Leaflet map (center) + right schedule panel (340px).

**Left panel:**
- Booking filter: 全部 / 🔴必须预约 / 🟡节假日预约 / 🟢无需预约
- Tier filter: 全部级别 / ⭐必去 / 💎强烈推荐 / 👍推荐 / 🕐有时间去 / 💭可选
- Area dropdown: 紫金山区 / 城中区 / 老城南 / 城西区 / 北部 / 南部 / 栖霞区
- Checkboxes to select attractions; click name to fly to map marker

**Map:** Leaflet.js + OpenStreetMap (no API key). Circle markers colored by booking status. Route polyline drawn for selected day.

**Right panel:** Trip date + nap time config → "生成最优行程" button → booking reminders → day tabs → timeline.

**Popup:** Built by `buildPopup(attr)` — shows booking status badge, tier badge, hours, price, area, duration. Button: "📖 更多信息" calls `loadTip(attrId, btn)` which hits `/api/attraction-tip/{id}`.

**Key JS state variables:**
```javascript
allAttractions    // full list from API
selectedIds       // Set of selected attraction IDs
currentFilter     // booking filter: 'all'|'red'|'yellow'|'green'
currentArea       // area filter value
currentTier       // priority filter: 'all'|'必去'|'强烈推荐'|'推荐'|'有时间去'|'可选'
routeResult       // last optimize-route API response
activeDayIndex    // which day tab is shown
```

## Things to Know / Gotchas

1. **LLM tips take ~25 seconds to pre-generate** (25 attractions × 1s delay). If you click "更多信息" immediately after server start, it returns "正在生成中 ⏳". Wait ~30s and try again.

2. **HTML changes** take effect on browser refresh (served via FileResponse). **Python changes** trigger auto-reload if uvicorn is running with `--reload`.

3. **Port conflict**: if you see `[Errno 48] Address already in use`, run `lsof -ti :8000 | xargs kill -9` then restart.

4. **Tier filter and booking filter** are independent — both must pass for an attraction to show. `setFilter()` scopes to `#bookingFilterBar`, `setTierFilter()` scopes to `#tierFilterBar`.

5. **Adding a new attraction**: add the dict to `ATTRACTIONS` in `services/attractions.py`. If it's in 紫金山区 and belongs near the park cluster, add its `id` to `ZHONGSHAN_PARK_CLUSTER` in `route_optimizer.py`.

6. **Booking reminder logic**: `red` attractions get a deadline reminder N days before the visit date. `yellow` attractions only get a reminder if scheduled during Dragon Boat Festival (June 19–21, 2026).

## Possible Next Improvements
- Show kid-friendly notes (`kid_friendly_note` field) in the popup
- Add a "print / export" view for offline use
- Route optimizer: handle 城西区 attractions (朝天宫, 莫愁湖, 先锋书店) as a cluster
- Make nap time per-day configurable (some days might skip nap)
- Add lunch/dinner restaurant suggestions near each area
