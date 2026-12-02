from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from .database import engine, Base
from . import models  # noqa: F401  (register tables)
from .routers import auth, locations, plantation, trees, dashboard

app = FastAPI(title="Panvel Tree Plantation System")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def init_db():
    with engine.begin() as c:
        c.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    Base.metadata.create_all(engine)       # prototype only - switch to Alembic for production


for r in (auth, locations, plantation, trees, dashboard):
    app.include_router(r.router)


@app.get("/health")
def health():
    return {"ok": True}
