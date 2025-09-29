# landing/app.py
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Bonus Landing")

# Путь к папке с шаблонами (landing/templates)
BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Имя бота берём из переменной окружения (удобно для локалки/продакшена)
BOT_USERNAME = os.getenv("BOT_USERNAME", "astraBonusbot")  # замени при желании


@app.get("/health", response_class=PlainTextResponse)
async def health() -> str:
    """Пробный эндпоинт для проверки живости приложения."""
    return "ok"


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    """Простая заглушка главной страницы (без шаблона)."""
    return HTMLResponse(
        """
        <h1>Лендинг запущен ✅</h1>
        <p>Открой <code>/scan/ABC123</code> для теста.</p>
        """,
        status_code=200,
    )


@app.get("/scan/{code}", response_class=HTMLResponse)
async def scan_qr(request: Request, code: str) -> HTMLResponse:
    """
    Страница, на которую попадает пользователь после сканирования QR.
    Показывает кнопку перехода в Telegram c deep-link ?start={code}.
    """
    return templates.TemplateResponse(
        "scan.html",
        {
            "request": request,
            "code": code,
            "bot_username": BOT_USERNAME,
        },
    )
