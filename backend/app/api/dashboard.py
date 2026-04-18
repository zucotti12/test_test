from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[3] / "frontend" / "templates"))

router = APIRouter(tags=["dashboard"])


@router.get("/", response_class=HTMLResponse)
def landing(request: Request) -> HTMLResponse:
    return TEMPLATES.TemplateResponse("landing.html", {"request": request})


@router.get("/app", response_class=HTMLResponse)
def app_shell(request: Request) -> HTMLResponse:
    return TEMPLATES.TemplateResponse("app.html", {"request": request})
