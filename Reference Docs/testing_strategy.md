# Testing Strategy

To ensure parity with the legacy PHP system while guaranteeing high reliability, we will implement a multi-layered testing strategy across the stack.

---

## 1. Backend Testing Strategy (FastAPI)

For the backend, we use **`pytest`** alongside FastAPI's **`TestClient`**. This allows us to write integration tests that spin up the app, hit endpoints, and check responses against an isolated test database.

### Tools
- **Framework**: `pytest`
- **Client**: `httpx` and `fastapi.testclient.TestClient`
- **Database**: We configure a separate PostgreSQL database (e.g., `test_society_db`) that drops and recreates tables between test sessions to guarantee a clean state.

### Sample Test Case: Billing Validation
*Tests the business rule that `amount_paid` must equal `total_amount` to be updated properly.*

```python
# backend/tests/test_billing.py
import pytest
from app.models.billing import BillingStatus

def test_process_payment_insufficient_funds(client, test_db, admin_token_headers):
    # 1. Setup: Create a mock bill in the DB
    response = client.post(
        "/api/v1/billings/generate",
        headers=admin_token_headers,
        json={
            "member_id": "mock-uuid-member",
            "billing_month": "2023-11-01",
            "electricity_reading": 100,
            "water_reading": 50
        }
    )
    bill_id = response.json()["id"]
    total_amount = response.json()["total_amount"] # e.g., 5000.00
    
    # 2. Execution: Attempt to pay less than the total amount
    pay_response = client.patch(
        f"/api/v1/billings/{bill_id}/pay",
        headers=admin_token_headers,
        json={"amount_paid": total_amount - 100} # Paying $100 less
    )
    
    # 3. Assertion: Should return 400 Bad Request
    assert pay_response.status_code == 400
    assert pay_response.json()["error"]["code"] == "INSUFFICIENT_PAYMENT"
```

---

## 2. Frontend Testing Strategy (React)

For the React frontend, we use **Vitest** (a modern, Vite-native alternative to Jest) and **React Testing Library (RTL)** to test how components render and interact with the user.

### Tools
- **Runner**: `vitest`
- **UI Testing**: `@testing-library/react` and `@testing-library/user-event`
- **Mocking**: `msw` (Mock Service Worker) to intercept Axios requests and return fake FastAPI responses without needing a real backend.

### Sample Test Case: Login Flow Validation
*Tests that the UI displays errors from the backend gracefully.*

```javascript
// frontend/src/pages/Auth/__tests__/Login.test.jsx
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BrowserRouter } from 'react-router-dom';
import Login from '../Login';
import { server, rest } from '../../../../tests/mocks/server';

describe('Login Component', () => {
  it('displays error message on invalid credentials', async () => {
    // 1. Setup: MSW intercepts the POST request and returns a 401
    server.use(
      rest.post('/api/v1/auth/login', (req, res, ctx) => {
        return res(ctx.status(401), ctx.json({ detail: 'Incorrect username or password' }));
      })
    );

    // 2. Render
    render(
      <BrowserRouter>
        <Login />
      </BrowserRouter>
    );

    // 3. Execution: Fill out form and click submit
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/username/i), 'wronguser');
    await user.type(screen.getByLabelText(/password/i), 'wrongpass');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    // 4. Assertion: The error message from the backend should appear in the DOM
    expect(await screen.findByText(/Incorrect username or password/i)).toBeInTheDocument();
  });
});
```

---

## 3. End-to-End API Testing Strategy (Postman)

While Pytest handles developer-level testing, **Postman Collections** serve as our QA/Integration testing artifact. This proves the API contract is solid and runnable by frontend engineers.

### Tools
- **Platform**: Postman App / Newman (CLI)
- **Environment**: Define a Postman Environment containing variables: `{{base_url}}` (http://localhost:8000), `{{admin_token}}`, and `{{member_id}}`.

### Structuring the Postman Collection
We group requests logically:
```text
Society Management API (Collection)
├── Authentication
│   ├── POST Login (Tests: Saves token to {{admin_token}})
│   └── GET Me (Tests: Status 200, role is valid)
├── Users
│   └── GET All Users (Tests: Response is array)
└── Billing
    ├── POST Generate Bill
    ├── GET List Bills
    └── PATCH Pay Bill (Tests: Checks amount_change calculation)
```

### Sample Postman Test Script: Generate Bill
Attached to the "Generate Bill" request inside Postman. This parses the JSON response and runs validation logic.

```javascript
// Pre-request Script (Sets up test data)
pm.environment.set("current_month", "2023-11-01");

// --------------------------------------------------

// Tests (Executed after the request returns)
pm.test("Status code is 201 Created", function () {
    pm.response.to.have.status(201);
});

pm.test("Bill total is calculated correctly", function () {
    var jsonData = pm.response.json();
    
    // Assert the response contains the newly generated UUID
    pm.expect(jsonData).to.have.property('id');
    
    // Assert total amount is a valid number greater than 0
    pm.expect(parseFloat(jsonData.total_amount)).to.be.above(0);
    
    // Validate line items were generated properly
    pm.expect(jsonData.line_items).to.be.an('array').that.is.not.empty;
    pm.expect(jsonData.status).to.eql("PENDING");
});
```

### Automation via Newman
In CI/CD (e.g., GitHub Actions), we'll run the Postman collection against the deployed backend using Newman:
```bash
newman run Society_API_Collection.json -e Local_Environment.json
```
