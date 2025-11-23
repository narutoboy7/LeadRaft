from fastapi import FastAPI
from app.api import routes, auth, users, orgs, saved_searches, exports, billing, webhooks, api_keys, stats, autocomplete, admin, quotas_api
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(
    title="LeadRaft API",
    description="LeadRaft - Lead Database Platform API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Initialize Prometheus metrics instrumentation
instrumentator = Instrumentator(
    should_group_status_codes=False,
    should_ignore_untemplated=True,
    should_respect_env_var=True,
    should_instrument_requests_inprogress=True,
    excluded_handlers=["/metrics", "/health"],
    env_var_name="ENABLE_METRICS",
    inprogress_name="http_requests_inprogress",
    inprogress_labels=True,
)
instrumentator.instrument(app).expose(app, include_in_schema=False, endpoint="/metrics")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router, prefix="/api", tags=["Search"])
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(orgs.router, prefix="/api/orgs", tags=["Organizations"])
app.include_router(saved_searches.router, prefix="/api/saved-searches", tags=["Saved Searches"])
app.include_router(exports.router, prefix="/api/exports", tags=["Exports"])
app.include_router(billing.router, prefix="/api/billing", tags=["Billing"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["Webhooks"])
app.include_router(api_keys.router, prefix="/api/api-keys", tags=["API Keys"])
app.include_router(stats.router, prefix="/api/stats", tags=["Statistics"])
app.include_router(autocomplete.router, prefix="/api", tags=["Autocomplete"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(quotas_api.router, prefix="/api", tags=["Quotas"])

@app.get("/health")
async def health_check():
    """Health check endpoint for Docker and monitoring"""
    return {"status": "healthy", "service": "leadraft-api"}





