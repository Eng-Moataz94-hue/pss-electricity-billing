from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import billing, receipt_books, tamper_ledger, my, ops, reports, areas, auth, distribution_boxes, meters, rbac, stations, subscribers, subscriptions, tariffs, users
from app.core.config import settings
from app.exceptions.api import PSSException

app = FastAPI(title="PSS API", version="0.2.0")

origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(PSSException)
def pss_exception_handler(request: Request, exc: PSSException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message},
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [
        {"field": ".".join(str(part) for part in err.get("loc", []) if part != "body"), "message": err.get("msg", "")}
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"code": "validation_error", "message": "بيانات الطلب غير صحيحة", "details": details},
    )


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


app.include_router(stations.router)
app.include_router(areas.router)
app.include_router(distribution_boxes.router)
app.include_router(tariffs.router)
app.include_router(subscribers.router)
app.include_router(subscriptions.router)
app.include_router(meters.router)
app.include_router(billing.periods_router)
app.include_router(billing.readings_router)
app.include_router(billing.invoices_router)
app.include_router(billing.payments_router)
app.include_router(receipt_books.router)
app.include_router(tamper_ledger.router)
app.include_router(ops.complaints_router)
app.include_router(ops.issues_router)
app.include_router(ops.maintenance_router)
app.include_router(ops.alerts_router)
app.include_router(ops.notifications_router)
app.include_router(reports.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(rbac.router)
app.include_router(my.router)
