import asyncio
import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI
from pydantic import BaseModel

from services.attractions import AREAS, get_all_attractions, get_attraction_by_id, HOME_BASE
from services.route_optimizer import optimize_route

load_dotenv()

app = FastAPI(title="南京家庭旅游规划助手")

static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

SUPER_MIND_API_KEY = os.getenv("SUPER_MIND_API_KEY", "")
llm_client: Optional[AsyncOpenAI] = None
if SUPER_MIND_API_KEY:
    llm_client = AsyncOpenAI(
        base_url="https://space.ai-builders.com/backend/v1",
        api_key=SUPER_MIND_API_KEY,
    )

_tip_cache: dict[str, str] = {}


async def _generate_and_cache_tip(attraction_id: str) -> None:
    if attraction_id in _tip_cache or not llm_client:
        return
    attr = get_attraction_by_id(attraction_id)
    if not attr:
        return
    prompt = (
        f"请用简单有趣的中文介绍{attr['name']}，分四部分回答：\n"
        f"1. 【这里有什么出名】1-2句话说明最著名的特色或历史。\n"
        f"2. 【怎么跟3岁小朋友说】用非常简单童趣的语言（像讲故事一样）解释，2-3句话。\n"
        f"3. 【怎么跟6岁小朋友说】稍多细节，引发好奇心，2-3句话。\n"
        f"4. 【旅行小贴士】针对带3岁和6岁孩子的家庭，给出2-3条实用建议，包括：\n"
        f"   - 建议游览时长（结合景点规模和孩子体力）\n"
        f"   - 最佳游览时段（避开人流、天气或体力考虑）\n"
        f"   - 带小孩需要注意的事项（如是否推婴儿车方便、有无午休场所、餐饮、停车等）\n"
        f"语气亲切活泼，每部分用对应标题开头，不要多余解释。"
    )
    try:
        response = await llm_client.chat.completions.create(
            model="gpt-5",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        tip = (response.choices[0].message.content or "").strip()
        if not tip:
            print(f"[TIP] Empty response for {attraction_id}. Full response: {response}")
        _tip_cache[attraction_id] = tip
        print(f"[TIP] Cached tip for {attr['name']}")
    except Exception as e:
        print(f"[TIP ERROR] {attraction_id}: {e}")
        _tip_cache[attraction_id] = ""  # mark attempted so we don't retry


async def _pregenerate_all() -> None:
    attractions = get_all_attractions()
    print(f"[STARTUP] Pre-generating tips for {len(attractions)} attractions in background")
    for attr in attractions:
        await _generate_and_cache_tip(attr["id"])
        await asyncio.sleep(1)
    print("[STARTUP] All tips pre-generated.")


@app.on_event("startup")
async def startup_event() -> None:
    if llm_client:
        asyncio.create_task(_pregenerate_all())


@app.get("/")
async def read_root():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found. Please create static/index.html"}


@app.get("/api/attractions")
async def get_attractions():
    return {
        "attractions": get_all_attractions(),
        "home_base": HOME_BASE,
        "areas": AREAS,
    }


class OptimizeRequest(BaseModel):
    selected_ids: list[str]
    trip_start_date: str = "2026-06-09"
    nap_time: str = "12:30"


@app.post("/api/optimize-route")
async def api_optimize_route(req: OptimizeRequest):
    if not req.selected_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个景点")
    result = optimize_route(
        selected_ids=req.selected_ids,
        trip_start_date=req.trip_start_date,
        nap_time=req.nap_time,
    )
    return result


@app.get("/api/attraction-tip/{attraction_id}")
async def get_attraction_tip(attraction_id: str):
    if not get_attraction_by_id(attraction_id):
        raise HTTPException(status_code=404, detail="景点不存在")
    if not SUPER_MIND_API_KEY:
        return {"tip": "（需要配置 SUPER_MIND_API_KEY 才能获取AI建议）", "ready": False}
    tip = _tip_cache.get(attraction_id)
    if tip is None:
        return {"tip": "正在生成中，请稍后再试 ⏳", "ready": False}
    if not tip:
        return {"tip": "暂时无法加载更多信息", "ready": False}
    return {"tip": tip, "ready": True}
