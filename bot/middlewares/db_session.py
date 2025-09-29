# bot/middlewares/db_session.py
from __future__ import annotations

from typing import Any, Callable, Dict, Awaitable, AsyncIterator
from aiogram import BaseMiddleware
from sqlalchemy.ext.asyncio import AsyncSession


class DbSessionMiddleware(BaseMiddleware):
    """Кладёт `AsyncSession` в data['session'] как контекстную сессию."""

    def __init__(self, session_factory: Callable[[], AsyncIterator[AsyncSession]]) -> None:
        super().__init__()
        self.session_factory = session_factory

    async def __call__(
        self,
        handler: Callable[[Dict[str, Any], Any], Awaitable[Any]],
        event: Any,
        data: Dict[str, Any],
    ) -> Any:
        async with self.session_factory() as session:  # type: ignore[arg-type]
            data["session"] = session
            return await handler(event, data)
