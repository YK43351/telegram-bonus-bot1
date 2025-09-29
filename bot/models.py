"""Database models for the bonus bot.

The schema follows a ledger‑based approach: every change to a user's points balance is
recorded as an entry in the :class:`Transaction` table.  The current balance is the sum of
all transaction amounts for that user.  Codes represent one‑time bonuses associated with
physical QR labels.  Rewards represent prizes that users can redeem using their points.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    """A Telegram user participating in the loyalty programme."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transactions: Mapped[list[Transaction]] = relationship(
        "Transaction", back_populates="user", cascade="all, delete-orphan"
    )
    redemptions: Mapped[list[Redemption]] = relationship(
        "Redemption", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} telegram_id={self.telegram_id}>"


class CodeState(enum.Enum):
    new = "new"
    used = "used"
    revoked = "revoked"


class Code(Base):
    """A one‑time bonus code printed on a QR label."""

    __tablename__ = "codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    value: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[CodeState] = mapped_column(Enum(CodeState), default=CodeState.new, nullable=False)
    used_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user: Mapped[Optional[User]] = relationship("User", backref="codes_used", foreign_keys=[used_by])

    def __repr__(self) -> str:
        return f"<Code code={self.code} state={self.state}>"


class TransactionKind(enum.Enum):
    code_redeem = "code_redeem"
    refund = "refund"
    manual_adjust = "manual_adjust"
    reward_redeem = "reward_redeem"


class Transaction(Base):
    """Ledger entry representing a change to a user's points balance."""

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[TransactionKind] = mapped_column(Enum(TransactionKind), nullable=False)
    ref_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user: Mapped[User] = relationship("User", back_populates="transactions")

    def __repr__(self) -> str:
        return f"<Transaction user_id={self.user_id} amount={self.amount} kind={self.kind}>"


class Reward(Base):
    """A prize that can be redeemed using points."""

    __tablename__ = "rewards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    cost_points: Mapped[int] = mapped_column(Integer, nullable=False)
    stock: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    redemptions: Mapped[list[Redemption]] = relationship(
        "Redemption", back_populates="reward", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Reward id={self.id} title={self.title} cost={self.cost_points}>"


class RedemptionStatus(enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    fulfilled = "fulfilled"


class Redemption(Base):
    """A user's request to exchange points for a reward."""

    __tablename__ = "redemptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    reward_id: Mapped[int] = mapped_column(Integer, ForeignKey("rewards.id"), nullable=False)
    points_spent: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[RedemptionStatus] = mapped_column(Enum(RedemptionStatus), default=RedemptionStatus.pending, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user: Mapped[User] = relationship("User", back_populates="redemptions")
    reward: Mapped[Reward] = relationship("Reward", back_populates="redemptions")

    def __repr__(self) -> str:
        return f"<Redemption id={self.id} user_id={self.user_id} reward_id={self.reward_id} status={self.status}>"