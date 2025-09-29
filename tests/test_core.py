"""Core behaviour tests for the bonus bot.

These tests exercise the helper functions in :mod:`bot.utils.code_utils` to ensure that
codes cannot be redeemed more than once, balances are calculated correctly and refunds
reduce the balance.
"""

import pytest
from sqlalchemy import select, func

from bot.models import Code, CodeState, Transaction, TransactionKind, User
from bot.utils import (
    adjust_balance,
    get_or_create_user,
    get_user_balance,
    redeem_code,
    refund_code,
)


@pytest.mark.asyncio
async def test_code_redeem_once(session):
    # Prepare user and code
    user = User(telegram_id=123, username="tester")
    code = Code(code="TEST123", value=50)
    session.add_all([user, code])
    await session.commit()
    # First redemption succeeds
    success, value, msg = await redeem_code(session, user, "TEST123")
    assert success is True
    assert value == 50
    await session.commit()
    # Second redemption fails
    success2, value2, msg2 = await redeem_code(session, user, "TEST123")
    assert success2 is False
    assert value2 == 0
    # Ensure only one transaction exists and code state changed
    txn_count = await session.scalar(select(func.count(Transaction.id)))
    assert txn_count == 1
    assert code.state == CodeState.used


@pytest.mark.asyncio
async def test_balance_and_refund(session):
    # Prepare user and codes
    user = User(telegram_id=456, username="tester2")
    code1 = Code(code="C1", value=30)
    code2 = Code(code="C2", value=20)
    session.add_all([user, code1, code2])
    await session.commit()
    # Redeem two codes
    await redeem_code(session, user, "C1")
    await redeem_code(session, user, "C2")
    await session.commit()
    balance = await get_user_balance(session, user.id)
    assert balance == 50
    # Refund second code fully
    success, msg = await refund_code(session, "C2")
    assert success is True
    await session.commit()
    balance_after_refund = await get_user_balance(session, user.id)
    assert balance_after_refund == 30


@pytest.mark.asyncio
async def test_adjust_balance(session):
    # Prepare user
    user = User(telegram_id=789, username="tester3")
    session.add(user)
    await session.commit()
    # Adjust balance +100
    msg = await adjust_balance(session, user, 100, reason="bonus")
    assert "Начислено" in msg
    await session.commit()
    balance = await get_user_balance(session, user.id)
    assert balance == 100
    # Adjust balance -40
    msg2 = await adjust_balance(session, user, -40, reason="debit")
    assert "Списано" in msg2
    await session.commit()
    balance2 = await get_user_balance(session, user.id)
    assert balance2 == 60