# FastAPI Enhancements: Error Handling, Logging, Pagination & Filtering

This document details how to implement cross-cutting concerns (errors, logging, pagination, filtering, and validation) into the FastAPI architecture defined in previous steps, ensuring production readiness.

---

## 1. Global Error Handling

Instead of writing `try/except` blocks in every single router, we use FastAPI's exception handlers and custom exceptions to centralize error formatting.

### Custom Exceptions (`app/core/exceptions.py`)
```python
from fastapi import HTTPException, status

class NotFoundException(HTTPException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

class BusinessLogicException(HTTPException):
    def __init__(self, detail: str, code: str = "BUSINESS_RULE_VIOLATION"):
        # We can pass custom error codes to help the React frontend translate errors
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail={"code": code, "message": detail})
```

### Global Handlers (`app/main.py`)
```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import BusinessLogicException

app = FastAPI()

@app.exception_handler(BusinessLogicException)
async def business_logic_exception_handler(request: Request, exc: BusinessLogicException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )

@app.exception_handler(IntegrityError)
async def sqlalchemy_integrity_error_handler(request: Request, exc: IntegrityError):
    # Catch DB-level uniqueness constraint violations (e.g. duplicate email) globally!
    return JSONResponse(
        status_code=409,
        content={"error": {"code": "CONFLICT", "message": "A database constraint was violated (e.g. duplicate entry)."}}
    )
```

**Integration Example (Service Layer):**
```python
# app/services/billing_service.py
def process_payment(db: Session, billing_id: UUID, amount_paid: float):
    bill = db.query(Billing).filter(Billing.id == billing_id).first()
    if not bill:
        raise NotFoundException("Bill not found")
    
    if amount_paid < bill.total_amount:
        # Throws explicitly handled 400 error!
        raise BusinessLogicException("Amount paid cannot be less than the total due.", code="INSUFFICIENT_PAYMENT")
```

---

## 2. Structured Logging

We will replace the standard Python `logging` module with **Loguru** for structured, asynchronous JSON logging that Datadog or ELK can parse easily.

### Setup (`app/core/logger.py`)
```python
import sys
from loguru import logger

# Remove default handler and configure structured JSON
logger.remove()
logger.add(sys.stdout, serialize=True, level="INFO")

def get_logger(module_name: str):
    return logger.bind(module=module_name)
```

**Integration Example (Router Layer):**
```python
# app/api/v1/registry.py
from app.core.logger import get_logger
log = get_logger(__name__)

@router.post("/entry")
def log_visitor_entry(registry_in: RegistryCreate, db: Session = Depends(get_db)):
    log.info("New visitor entry recorded.", extra={"visitor_name": registry_in.person_name})
    return registry_service.log_entry(db, registry_in)
```

---

## 3. Pagination & 4. Filtering

For endpoints like Member Directories and Billing Histories, returning all rows is dangerous. We will use the lightweight `fastapi-pagination` library and manual SQLAlchemy filtering.

### Integration Example (`app/api/v1/users.py`)

1. **Install Library**: `pip install fastapi-pagination`
2. **Update Router**:

```python
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi_pagination import Page, paginate, add_pagination
from sqlalchemy.orm import Session
from app.models.user import User, UserRole

router = APIRouter(prefix="/api/v1/users")

@router.get("", response_model=Page[UserResponse])
def read_users(
    # Filtering query parameters
    role: Optional[UserRole] = Query(None, description="Filter by user role"),
    search: Optional[str] = Query(None, description="Search by username or email"),
    db: Session = Depends(get_db)
):
    query = db.query(User)
    
    # 1. Apply Filtering Dynamically
    if role:
        query = query.filter(User.role == role)
    if search:
        search_term = f"%{search}%"
        # Using SQLAlchemy OR for searching multi-columns
        query = query.filter((User.username.ilike(search_term)) | (User.email.ilike(search_term)))
    
    # 2. Execute Query
    users = query.all()
    
    # 3. Apply Pagination (automatically handles ?page=1&size=50)
    return paginate(users)

# Must wrap the router or app to inject the response manipulation
add_pagination(router)
```

---

## 5. Advanced Validation

While Pydantic natively handles type validation (e.g., ensuring an Email is formatted correctly), cross-field validation requires `@model_validator`.

### Integration Example (`app/schemas/billing_schema.py`)

Here we integrate a complex business rule: If a user is registering an electricity reading, the `current_reading` MUST be strictly greater than or equal to the `previous_reading`.

```python
from pydantic import BaseModel, condecimal, model_validator
from typing import Optional
from app.models.billing import BillType

class BillItemCreate(BaseModel):
    type: BillType
    rate: condecimal(max_digits=10, decimal_places=2)
    previous_reading: int
    current_reading: int

    @model_validator(mode='after')
    def check_readings(self) -> 'BillItemCreate':
        # Cross-field validation: current reading must not be lower than previous!
        if self.current_reading < self.previous_reading:
            raise ValueError("Current reading cannot be lower than the previous reading.")
        
        # We can even pre-calculate consumption in the schema layer before it hits the DB!
        self.consumption = self.current_reading - self.previous_reading
        return self
```

Now, if a user sends a payload where `previous_reading: 100` and `current_reading: 50`, **FastAPI automatically blocks the request with a `422 Unprocessable Entity`** before your router or service code ever runs!
