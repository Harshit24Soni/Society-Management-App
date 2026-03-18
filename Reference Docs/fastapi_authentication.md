# FastAPI Authentication & RBAC

This document details the implementation of the modern authentication system, replacing the legacy PHP plain-text session system with secure JWTs (JSON Web Tokens) and strict Role-Based Access Control (RBAC).

---

## 1. Authentication Folder Structure

The authentication logic will be distributed across the following files to maintain separation of concerns:

```text
backend/app/
├── core/
│   ├── security.py          # Password hashing (bcrypt) & JWT creation
│   └── dependencies.py      # FastAPI Depends: get_current_user, require_role
├── services/
│   └── auth_service.py      # Login logic, credentials validation
└── api/v1/
    └── auth.py              # API router endpoints (/login, /me)
```

---

## 2. API Endpoints

| Method | Endpoint | Description | Access Level |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Accepts `username` and `password` via OAuth2 password form. Returns a JWT access token. | **Public** |
| `GET` | `/api/v1/auth/me` | Returns the profile of the currently authenticated user based on the JWT. | **Any Authenticated User** |
| `POST` | `/api/v1/auth/register` | Registers a new member. Hashes the password before saving to DB. | **Public or Admin** (Depending on society policy) |

---

## 3. Code Structure

### A. Password Hashing & JWT Generation (`core/security.py`)
We will use `passlib` with the `bcrypt` algorithm for password hashing, and `python-jose` for JWT signing and validation.

```python
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import jwt
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    # Uses the secret key from environment variables
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt
```

### B. Role-Based Access Control Dependencies (`core/dependencies.py`)
FastAPI's dependency injection system makes it trivial to secure endpoints. We will create a base `get_current_user` dependency, and higher-order dependencies like `get_current_admin`.

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import TokenData
from app.database.session import get_db
from app.models.user import User, UserRole

# This defines the Swagger UI login endpoint natively
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.username == token_data.username).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return user

# --- RBAC DEPENDENCIES ---

def get_current_active_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="The user doesn't have enough privileges")
    return current_user

def get_current_active_staff(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in [UserRole.STAFF, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="The user doesn't have enough privileges")
    return current_user
```

### C. Authentication Router (`api/v1/auth.py`)
The router wires up the HTTP request to the service layer, returning the standard OAuth2 token response.

```python
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.services.auth_service import authenticate_user
from app.core.security import create_access_token
from app.schemas.token import Token
from app.schemas.user_schema import UserResponse
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter()

@router.post("/login", response_model=Token)
def login_for_access_token(
    db: Session = Depends(get_db), 
    form_data: OAuth2PasswordRequestForm = Depends()
):
    """
    OAuth2 compatible token login, required for FastAPI dependency injection and Swagger UI.
    """
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # We embed both the username and the role in the JWT payload
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role.value}
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
def read_users_me(current_user: User = Depends(get_current_user)):
    """
    Returns the currently logged in user profile.
    """
    return current_user
```

---

## 4. How RBAC Protects Other Endpoints

Now that the dependencies are set up, securing the rest of the application is a one-liner on any endpoint.

For example, to secure the Billing Generation endpoint (which only Admins can do):

```python
@router.post("/billings", response_model=BillingResponse)
def generate_monthly_bill(
    bill_in: BillingCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin) # <-- RBAC Lock!
):
    # This block will ONLY execute if the user holds a valid JWT with role == ADMIN
    return billing_service.create_bill(db, bill_in)
```
