# Backend ORM Models and Validation Schemas

This document contains the complete SQLAlchemy 2.0 ORM models and Pydantic v2 schemas for the modern FastAPI backend.

---

## 1. SQLAlchemy ORM Models (`app/models/`)

These models define the actual database tables, column types, and relational loading behavior.

```python
# app/models/base.py
import uuid
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import uuid, TIMESTAMP

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy 2.0 models"""
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
```

```python
# app/models/user.py
import enum
from typing import List
from sqlalchemy import String, Boolean, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"
    STAFF = "STAFF"

class User(Base):
    __tablename__ = "users"

    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.MEMBER, nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(15))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    billings: Mapped[List["Billing"]] = relationship(back_populates="member", cascade="all, delete-orphan")
    announcements: Mapped[List["Announcement"]] = relationship(back_populates="author", cascade="all, delete-orphan")
    registry_entries: Mapped[List["Registry"]] = relationship(back_populates="recorded_by_user", cascade="all, delete-orphan")
```

```python
# app/models/billing.py
import enum
from typing import List
from datetime import date
from sqlalchemy import String, Numeric, Date, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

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
    __tablename__ = "billing"
    __table_args__ = (UniqueConstraint('member_id', 'billing_month', name='uq_member_billing_month'),)

    member_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    billing_month: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[BillingStatus] = mapped_column(Enum(BillingStatus), default=BillingStatus.PENDING, nullable=False)
    
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0.00)
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0.00)
    amount_change: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0.00)
    invoice_number: Mapped[str | None] = mapped_column(String(50), unique=True)

    # Relationships
    member: Mapped["User"] = relationship(back_populates="billings")
    line_items: Mapped[List["BillItem"]] = relationship("BillItem", back_populates="billing", cascade="all, delete-orphan")


class BillItem(Base):
    __tablename__ = "bills"

    billing_id: Mapped[str] = mapped_column(ForeignKey("billing.id", ondelete="CASCADE"), nullable=False)
    type: Mapped[BillType] = mapped_column(Enum(BillType), nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    previous_reading: Mapped[int] = mapped_column(default=0)
    current_reading: Mapped[int] = mapped_column(nullable=False)
    consumption: Mapped[int] = mapped_column(nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Relationships
    billing: Mapped["Billing"] = relationship(back_populates="line_items")
```

```python
# app/models/announcement.py
from sqlalchemy import String, Text, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Announcement(Base):
    __tablename__ = "announcements"

    subject: Mapped[str] = mapped_column(String(250), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    # Relationships
    author: Mapped["User"] = relationship(back_populates="announcements")
```

```python
# app/models/registry.py
from datetime import datetime
from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from .base import Base

class Registry(Base):
    __tablename__ = "registry"

    person_name: Mapped[str] = mapped_column(String(100), nullable=False)
    purpose: Mapped[str | None] = mapped_column(String(255))
    contact_number: Mapped[str | None] = mapped_column(String(15))
    
    entry_time: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    exit_time: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    recorded_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    # Relationships
    recorded_by_user: Mapped["User"] = relationship(back_populates="registry_entries")
```

---

## 2. Pydantic Validation Schemas (`app/schemas/`)

These schemas enforce data integrity on HTTP incoming requests (Create/Update) and control what data is exposed on HTTP outgoing responses (Response).

```python
# app/schemas/user_schema.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from uuid import uuid
from datetime import datetime
from app.models.user import UserRole

# Shared properties
class UserRole(BaseModel):
    username: str = Field(..., max_length=50)
    email: EmailStr
    role: UserRole = UserRole.MEMBER
    address: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=15)

# Properties to receive via API on creation
class UserCreate(UserRole):
    password: str = Field(..., min_length=8)

# Properties to receive via API on update
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=15)
    password: Optional[str] = Field(None, min_length=8)

# Properties returned by API (Notice we never return password_hash!)
class UserResponse(UserRole):
    id: UUID
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
```

```python
# app/schemas/billing_schema.py
from pydantic import BaseModel, condecimal
from typing import List, Optional
from uuid import uuid
from datetime import date, datetime
from app.models.billing import BillingStatus, BillType

# --- BILL ITEMS ---
class BillItemBase(BaseModel):
    type: BillType
    rate: condecimal(max_digits=10, decimal_places=2)
    previous_reading: int
    current_reading: int
    consumption: int
    amount: condecimal(max_digits=10, decimal_places=2)

class BillItemCreate(BillItemBase):
    pass

class BillItemResponse(BillItemBase):
    id: UUID
    
    class Config:
        from_attributes = True

# --- BILLING HEADER ---
class BillingBase(BaseModel):
    billing_month: date
    status: BillingStatus = BillingStatus.PENDING

class BillingCreate(BaseModel):
    member_id: UUID
    billing_month: date
    # Optional parameters for endpoints that calculate consumption
    electricity_reading: Optional[int] = None
    water_reading: Optional[int] = None

class BillingPaymentUpdate(BaseModel):
    amount_paid: condecimal(max_digits=10, decimal_places=2, ge=0)

class BillingResponse(BillingBase):
    id: UUID
    member_id: UUID
    total_amount: condecimal(max_digits=10, decimal_places=2)
    amount_paid: condecimal(max_digits=10, decimal_places=2)
    amount_change: condecimal(max_digits=10, decimal_places=2)
    invoice_number: Optional[str]
    created_at: datetime
    line_items: List[BillItemResponse] = []
    
    class Config:
        from_attributes = True
```

```python
# app/schemas/announcement_schema.py
from pydantic import BaseModel, Field
from typing import Optional
from uuid import uuid
from datetime import datetime

class AnnouncementBase(BaseModel):
    subject: str = Field(..., max_length=250)
    body: str = Field(..., min_length=5)
    is_active: bool = True

class AnnouncementCreate(AnnouncementBase):
    pass

class AnnouncementUpdate(BaseModel):
    subject: Optional[str] = Field(None, max_length=250)
    body: Optional[str] = Field(None, min_length=5)
    is_active: Optional[bool] = None

class AnnouncementResponse(AnnouncementBase):
    id: UUID
    created_by: Optional[UUID]
    created_at: datetime
    
    class Config:
        from_attributes = True
```

```python
# app/schemas/registry_schema.py
from pydantic import BaseModel, Field
from typing import Optional
from uuid import uuid
from datetime import datetime

class RegistryBase(BaseModel):
    person_name: str = Field(..., max_length=100)
    purpose: Optional[str] = Field(None, max_length=255)
    contact_number: Optional[str] = Field(None, max_length=15)

class RegistryCreate(RegistryBase):
    pass

class RegistryCheckout(BaseModel):
    # Only used to stamp the exit time
    exit_time: datetime

class RegistryResponse(RegistryBase):
    id: UUID
    entry_time: datetime
    exit_time: Optional[datetime]
    recorded_by: Optional[UUID]
    
    class Config:
        from_attributes = True

# app/schemas/token.py
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None
```
