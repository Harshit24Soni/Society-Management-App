from typing import List, Optional
import uuid
from sqlalchemy.dialects.postgresql import UUID
import enum
from datetime import date, datetime
from sqlalchemy import String, ForeignKey, Enum as SQLEnum, Numeric, Date, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.models.base import Base
from decimal import Decimal
from sqlalchemy import UniqueConstraint

class BillingStatus(str, enum.Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    OVERDUE = "OVERDUE"

class BillType(str, enum.Enum):
    RENT = "RENT"
    ELECTRICITY = "ELECTRICITY"
    WATER = "WATER"
    OTHER = "OTHER"

class Billing(Base):
    __tablename__ = "billings"

    __table_args__ = (
        UniqueConstraint('member_id', 'billing_month', name='uq_member_billing_month'),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    billing_month: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[BillingStatus] = mapped_column(SQLEnum(BillingStatus, name="billing_status"), default=BillingStatus.PENDING, nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0.00, nullable=False)
    amount_change: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0.00, nullable=False)
    invoice_number: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    member = relationship("User", back_populates="billings", lazy="selectin")
    items = relationship("BillItem", back_populates="billing", cascade="all, delete-orphan", lazy="selectin")

class BillItem(Base):
    __tablename__ = "bill_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    billing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("billings.id", ondelete="CASCADE"), nullable=False)
    type: Mapped[BillType] = mapped_column(SQLEnum(BillType, name="bill_type"), nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    previous_reading: Mapped[Optional[int]] = mapped_column(nullable=True)
    current_reading: Mapped[Optional[int]] = mapped_column(nullable=True)
    consumption: Mapped[Optional[int]] = mapped_column(nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    billing: Mapped["Billing"] = relationship("Billing", back_populates="items")
