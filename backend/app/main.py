from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import auth, rbac, stations, users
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
    return JSONResponse(
        status_code=422,
        content={"code": "validation_error", "message": "بيانات الطلب غير صحيحة"},
    )


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


app.include_router(stations.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(rbac.router)
