"""Code redemption and balance utilities.

These helper functions encapsulate the core business logic of the bonus system: creating
users, redeeming codes, calculating balances, refunding codes and manual adjustments.  All
functions assume that the caller provides a valid database session.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import func, select, update
from sqlalchemy.exc import NoResultFound

from ..models import (
    Code,
    CodeState,
    Redemption,
    RedemptionStatus,
    Reward,
    Transaction,
    TransactionKind,
    User,
)


async def get_or_create_user(session, telegram_id: int, username: Optional[str]) -> User:
    """Fetch a user by Telegram ID or create a new one.

    Args:
        session: An active AsyncSession.
        telegram_id: The Telegram user ID.
        username: The user's username (may be ``None``).

    Returns:
        The existing or newly created :class:`User` instance.
    """
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id, username=username)
        session.add(user)
        await session.flush()  # assign primary key
    else:
        # update username if changed
        if username and user.username != username:
            user.username = username
    return user


async def get_user_balance(session, user_id: int) -> int:
    """Compute a user's current point balance as the sum of their transactions."""
    result = await session.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(Transaction.user_id == user_id)
    )
    total: int = result.scalar_one()
    return total


async def redeem_code(session, user: User, code_str: str) -> Tuple[bool, int, str]:
    """Attempt to redeem a single‑use code for a user.

    Args:
        session: Active database session.
        user: The user who is redeeming the code.
        code_str: The alphanumeric code printed on the QR label.

    Returns:
        A tuple ``(success, value, message)``.  ``success`` is ``True`` if the code was
        redeemed, ``value`` is the number of points added (0 on failure) and ``message``
        contains a human‑readable status.
    """
    # Lock the code row for update to avoid race conditions
    result = await session.execute(
        select(Code).where(Code.code == code_str).with_for_update()
    )
    code = result.scalar_one_or_none()
    if code is None:
        return False, 0, "Код не найден."
    if code.state != CodeState.new:
        return False, 0, "Этот код уже использован или аннулирован."
    # Mark as used
    code.state = CodeState.used
    code.used_by = user.id
    code.used_at = datetime.utcnow()
    # Create transaction
    txn = Transaction(
        user_id=user.id,
        amount=code.value,
        kind=TransactionKind.code_redeem,
        ref_code=code.code,
    )
    session.add(txn)
    return True, code.value, f"Начислено {code.value} баллов."


async def refund_code(
    session,
    code_str: str,
    amount: Optional[int] = None,
    reason: Optional[str] = None,
) -> Tuple[bool, str]:
    """Refund a previously redeemed code.

    Args:
        session: Active database session.
        code_str: The code to refund.
        amount: Amount of points to refund (defaults to code value).
        reason: Reason for the refund.

    Returns:
        Tuple ``(success, message)``.
    """
    # Fetch the code and check state
    result = await session.execute(select(Code).where(Code.code == code_str))
    code = result.scalar_one_or_none()
    if code is None:
        return False, "Код не найден."
    if code.state != CodeState.used:
        return False, "Этот код не был использован либо уже аннулирован."
    # Determine refund amount
    value = amount if amount is not None else code.value
    if value <= 0:
        return False, "Сумма возврата должна быть положительной."
    # Mark code as revoked
    code.state = CodeState.revoked
    # Create negative transaction
    txn = Transaction(
        user_id=code.used_by,
        amount=-value,
        kind=TransactionKind.refund,
        ref_code=code.code,
        reason=reason or "refund",
    )
    session.add(txn)
    return True, f"Возврат {value} баллов выполнен."


async def adjust_balance(
    session,
    user: User,
    amount: int,
    reason: Optional[str] = None,
) -> str:
    """Apply a manual adjustment to a user's balance.

    Positive amounts credit points; negative amounts debit points.  Adjustments are
    performed via the ledger by inserting a :class:`Transaction` of kind
    ``manual_adjust``.

    Args:
        session: Active database session.
        user: Target user.
        amount: The amount of points to adjust.
        reason: Optional reason.

    Returns:
        Confirmation message.
    """
    txn = Transaction(
        user_id=user.id,
        amount=amount,
        kind=TransactionKind.manual_adjust,
        reason=reason or "manual adjustment",
    )
    session.add(txn)
    if amount >= 0:
        return f"Начислено {amount} баллов."
    return f"Списано {abs(amount)} баллов."