from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api import auth, bots, dashboard
from app.db.session import Base, engine


def create_app() -> FastAPI:
    app = FastAPI(title="AutoFlow API", version=__version__)

    Base.metadata.create_all(bind=engine)

    app.include_router(auth.router, prefix="/api")
    app.include_router(bots.router, prefix="/api")
    app.include_router(dashboard.router)

    static_dir = Path(__file__).resolve().parents[2] / "frontend" / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    return app


app = create_app()
