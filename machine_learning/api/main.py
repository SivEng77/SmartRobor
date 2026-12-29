import json
import time

from fastapi import FastAPI, HTTPException

from api.dashboard import router as dashboard_router
from api.locations import router as locations_router
from api.schemas import RecommendationRequest
from api.v2 import install
from api.v3 import router as v3_router
from api.v4 import router as v4_router
from api.v5 import router as v5_router
from src.recommendation_engine import business_data, economic, smartrobor_recommend
from src.v7_7 import VERSION as APP_VERSION

app = FastAPI(
    title="SmartRobor AI",
    description="Cambodia Business Recommendation & Intelligent Business Planning System",
    version=APP_VERSION,
)


@app.get("/")
def home():

    return {
        "application": "SmartRobor AI",
        "version": "1.0.0",
        "status": "Running",
        "mode": "SIMULATION",
    }


@app.get("/health")
def health():

    return {"status": "healthy", "engine": "ready"}


@app.get("/categories")
def categories():

    data = business_data[["category", "business"]].drop_duplicates()

    return {"total": len(data), "categories": data.to_dict(orient="records")}


@app.get("/provinces")
def provinces():

    return {"total": len(economic), "provinces": economic["province"].tolist()}


@app.post("/recommend")
def recommend(request: RecommendationRequest):

    start = time.perf_counter()

    user = request.model_dump()

    valid_categories = set(business_data["category"])

    unknown = set(user["preferred_categories"]) - valid_categories

    if unknown:
        raise HTTPException(
            status_code=422, detail=f"Unknown categories: {sorted(unknown)}"
        )

    try:
        results = smartrobor_recommend(user)

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    records = json.loads(results.to_json(orient="records", force_ascii=False))

    elapsed = (time.perf_counter() - start) * 1000

    return {
        "status": "success",
        "mode": "SIMULATION",
        "currency": "USD",
        "total_recommendations": len(records),
        "execution_time_ms": round(elapsed, 2),
        "available_budget": (request.investment_budget - request.emergency_reserve),
        "recommendations": records,
        "notice": (
            "Financial estimates are simulated. "
            "Scores are not probabilities of success."
        ),
    }


app.include_router(v3_router)
app.include_router(locations_router)
app.include_router(dashboard_router)
install(app)
app.include_router(v4_router)

app.include_router(v5_router)

@app.middleware("http")
async def v5_timing(request,call_next):
    start=time.monotonic()
    response=await call_next(request)
    if request.url.path.startswith('/api/v5/'):
        response.headers['Server-Timing']=f'app;dur={(time.monotonic()-start)*1000:.2f}'
        response.headers['Cache-Control']='no-store'
    return response

from api.v6 import router as v6_router
from src.v6.memory import attach_session_cookie
app.include_router(v6_router)

@app.middleware("http")
async def v6_metadata(request, call_next):
    start=time.monotonic()
    response=await call_next(request)
    if request.url.path.startswith(('/api/v6/','/api/v6_5/')):
        response.headers.update({'Cache-Control':'no-store','X-Engine':'6.0','X-Provider':'deterministic','Server-Timing':f'app;dur={(time.monotonic()-start)*1000:.2f}'})
    attach_session_cookie(request, response)
    return response

from api import v65
app.include_router(v65.router)
app.middleware("http")(v65.limit)

from api import v66
app.include_router(v66.router)
app.middleware("http")(v66.middleware_v66)

from api import v7
app.include_router(v7.router)
app.middleware("http")(v7.middleware_v7)

from api import v71
app.include_router(v71.router)
app.middleware("http")(v71.middleware_v71)

from api import v72
app.include_router(v72.router)
app.middleware("http")(v72.middleware_v72)

from api import v73
app.include_router(v73.router)
app.middleware("http")(v73.middleware_v73)

from api import v75
app.include_router(v75.router)
app.middleware("http")(v75.middleware_v75)

from api import v76
app.include_router(v76.router)
app.middleware("http")(v76.middleware_v76)

from api import v77
app.include_router(v77.router)
app.middleware("http")(v77.middleware_v77)
