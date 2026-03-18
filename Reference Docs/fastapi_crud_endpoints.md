# FastAPI RESTful CRUD Endpoints

This document outlines the API layer design (Routers) for the backend application. It adheres strictly to modern REST conventions. The data payloads (Pydantic schemas) have been defined previously.

> **Note on "Complaints":** The legacy PHP system did not have a complaints module in its database schema or PHP files. We will omit it from the initial translation to maintain 1:1 functional parity, but it can be easily added later using these same patterns.

---

## 1. Users & Members Router (`api/v1/users.py`)
This router handles creation and management of all users (Admins, Staff, and Members).

```python
from typing import List
from uuid import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.user_schema import UserCreate, UserUpdate, UserResponse
from app.core.dependencies import get_current_active_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/v1/users", tags=["Users"])

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserCreate, 
    db: Session = Depends(get_db), 
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Create a new user (Member, Staff, or Admin)."""
    # ... calls UserService.create()
    pass

@router.get("", response_model=List[UserResponse])
def read_users(
    skip: int = 0, limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """(All Roles) List all users. Used for the Member Directory."""
    # ... calls UserService.get_all()
    pass

@router.get("/{user_id}", response_model=UserResponse)
def read_user(
    user_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """(All Roles) Get specific user profile."""
    # ... calls UserService.get_by_id()
    pass

@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID, 
    user_in: UserUpdate, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Update user details like address or phone."""
    # ... calls UserService.update()
    pass

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: UUID, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Delete a user."""
    # ... calls UserService.delete()
    pass
```

---

## 2. Maintenance & Billing Router (`api/v1/billings.py`)
This handles the most critical logic: generating monthly maintenance bills and logging payments.

```python
from typing import List
from uuid import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.billing_schema import BillingCreate, BillingResponse, BillingPaymentUpdate
from app.core.dependencies import get_current_active_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/v1/billings", tags=["Billing"])

@router.post("/generate", response_model=BillingResponse, status_code=status.HTTP_201_CREATED)
def generate_bill(
    bill_in: BillingCreate, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """
    (Admin Only) Calculates electricity and water amounts from meter readings, 
    adds rent, and generates the final invoice.
    """
    # ... calls BillingService.generate_monthly_bill()
    pass

@router.get("", response_model=List[BillingResponse])
def list_bills(
    member_id: UUID | None = None,
    month: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    (All Roles) List bills. Members can only see their own bills. 
    Admins can filter by member_id or month.
    """
    # ... calls BillingService.list_bills_for_user()
    pass

@router.get("/{billing_id}", response_model=BillingResponse)
def get_bill(
    billing_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """(All Roles) Get full detail of a specific invoice."""
    # ... calls BillingService.get_bill_detail()
    pass

@router.patch("/{billing_id}/pay", response_model=BillingResponse)
def register_payment(
    billing_id: UUID, 
    payment_in: BillingPaymentUpdate, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Process payment and calculate change returned."""
    # ... calls BillingService.process_payment()
    pass

@router.delete("/{billing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bill(
    billing_id: UUID, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Revert an accidentally generated bill."""
    # ... calls BillingService.delete_bill()
    pass
```

---

## 3. Notices/Announcements Router (`api/v1/announcements.py`)
Maintains the society notice board.

```python
from typing import List
from uuid import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.announcement_schema import AnnouncementCreate, AnnouncementUpdate, AnnouncementResponse
from app.core.dependencies import get_current_active_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/v1/announcements", tags=["Announcements"])

@router.post("", response_model=AnnouncementResponse, status_code=status.HTTP_201_CREATED)
def create_announcement(
    notice_in: AnnouncementCreate, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Post a new announcement to the board."""
    # ... calls AnnouncementService.create()
    pass

@router.get("", response_model=List[AnnouncementResponse])
def get_announcements(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """(All Roles) Read all active announcements."""
    # ... calls AnnouncementService.get_active()
    pass

@router.patch("/{announcement_id}", response_model=AnnouncementResponse)
def update_announcement(
    announcement_id: UUID, 
    notice_in: AnnouncementUpdate, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin)
):
    """(Admin Only) Edit a typo in an announcement or deactivate it."""
    # ... calls AnnouncementService.update()
    pass
```

---

## 4. Visitor Registry Router (`api/v1/registry.py`)
Manages the entry and exit logs of visitors.

```python
from typing import List
from uuid import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.registry_schema import RegistryCreate, RegistryCheckout, RegistryResponse
from app.core.dependencies import get_current_active_staff, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/v1/registry", tags=["Registry"])

@router.post("/entry", response_model=RegistryResponse, status_code=status.HTTP_201_CREATED)
def log_visitor_entry(
    registry_in: RegistryCreate, 
    db: Session = Depends(get_db),
    current_staff: User = Depends(get_current_active_staff)
):
    """(Staff/Admin Only) Record a new visitor entering the premises."""
    # ... calls RegistryService.log_entry()
    pass

@router.patch("/{registry_id}/exit", response_model=RegistryResponse)
def log_visitor_exit(
    registry_id: UUID, 
    checkout_in: RegistryCheckout, 
    db: Session = Depends(get_db),
    current_staff: User = Depends(get_current_active_staff)
):
    """(Staff/Admin Only) Record when the visitor leaves the premises."""
    # ... calls RegistryService.log_exit()
    pass

@router.get("", response_model=List[RegistryResponse])
def get_visitor_logs(
    date: str | None = None,
    db: Session = Depends(get_db),
    current_staff: User = Depends(get_current_active_staff)
):
    """(Staff/Admin Only) View logs for today or a specific date."""
    # ... calls RegistryService.get_logs()
    pass
```
