from __future__ import annotations
from aiogram import Dispatcher

from .user_start   import router as user_start_router
from .user_balance import router as user_balance_router
from .user_catalog import router as user_catalog_router
from .user_history import router as user_history_router
from .user_help    import router as user_help_router
from .user_redeem  import router as user_redeem_router   # ← добавили

from .common       import router as common_router

from .admin_users   import router as admin_users_router
from .admin_stats   import router as admin_stats_router
from .admin_rewards import router as admin_rewards_router
from .admin_redeems import router as admin_redeems_router
from .admin_codes   import router as admin_codes_router

def register_handlers(dp: Dispatcher) -> None:
    dp.include_router(user_start_router)
    dp.include_router(user_balance_router)
    dp.include_router(user_catalog_router)
    dp.include_router(user_history_router)
    dp.include_router(user_help_router)
    dp.include_router(user_redeem_router)   # ← добавили

    dp.include_router(common_router)

    dp.include_router(admin_users_router)
    dp.include_router(admin_stats_router)
    dp.include_router(admin_rewards_router)
    dp.include_router(admin_redeems_router)
    dp.include_router(admin_codes_router)
