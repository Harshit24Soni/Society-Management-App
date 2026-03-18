# Modernized PostgreSQL Database Schema

## 1. Architectural Improvements & Normalization

The legacy MySQL database had several critical flaws that are addressed in this modernized PostgreSQL schema:

1. **User Consolidation**: Instead of three separate tables (`admin`, `member`, `staff`), all users are merged into a single `users` table with an `ENUM` role constraint. This DRYs up the auth flow, prevents overlapping emails, and drastically simplifies the FastAPI endpoints.
2. **Proper Data Types**:
   - `INT(10)` phone numbers (which overflowed for 10-digit Indian numbers) are now `VARCHAR(15)`.
   - `DATETIME` is upgraded to PostgreSQL's `TIMESTAMPTZ` (Timestamp with Time Zone) for accurate audit trails.
   - Primary Keys are upgraded to `UUID`s for better security and horizontal scalability compared to sequential integers.
3. **Password Security**: Added a `password_hash` column structure to replace the plain-text `password` field.
4. **Data Integrity (Foreign Keys)**: Explicit `FOREIGN KEY` constraints with `ON DELETE CASCADEl` rules ensure [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) records don't become orphaned if a user is deleted.
5. **Visitor Registry Fix**: The legacy system enforced a `UNIQUE` constraint on `person_name`, meaning a visitor could only visit once forever. This is removed. We also added an explicit `exit_time` column.
6. **Billing Extensibility**: The hardcoded `TINYINT` types for bills (Rent, Electricity, Water) are upgraded to an `ENUM` to make it strictly typed.

---

## 2. PostgreSQL Schema Script

```sql
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- -----------------------------------------------------
-- ENUMS
-- -----------------------------------------------------
CREATE TYPE user_role AS ENUM ('ADMIN', 'MEMBER', 'STAFF');
CREATE TYPE bill_type AS ENUM ('RENT', 'ELECTRICITY', 'WATER', 'OTHER');
CREATE TYPE billing_status AS ENUM ('PENDING', 'PAID', 'OVERDUE');

-- -----------------------------------------------------
-- Table: users (Consolidated Admin, Member, Staff)
-- -----------------------------------------------------
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    role user_role NOT NULL DEFAULT 'MEMBER',
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    address VARCHAR(255),
    phone VARCHAR(15),       -- Fixed integer overflow issue
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------
-- Table: billing (Monthly Invoices)
-- -----------------------------------------------------
CREATE TABLE billing (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    member_id UUID NOT NULL,
    billing_month DATE NOT NULL,          -- The 'YYYY-MM-01' representing the bill cycle
    status billing_status NOT NULL DEFAULT 'PENDING',
    total_amount NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    amount_paid NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    amount_change NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    invoice_number VARCHAR(50) UNIQUE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_billing_member FOREIGN KEY (member_id) 
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT uq_member_billing_month UNIQUE(member_id, billing_month) -- One bill per user per month
);

-- -----------------------------------------------------
-- Table: bills (Line Items for Utility/Rent)
-- -----------------------------------------------------
CREATE TABLE bills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    billing_id UUID NOT NULL,
    type bill_type NOT NULL,
    rate NUMERIC(10, 2) NOT NULL,         -- Rate per unit (kW, m³)
    previous_reading INTEGER NOT NULL DEFAULT 0,
    current_reading INTEGER NOT NULL,     -- The actual meter reading
    consumption INTEGER NOT NULL,         -- (current_reading - previous_reading)
    amount NUMERIC(10, 2) NOT NULL,       -- Calculated amount (consumption * rate)
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_bill_item_billing FOREIGN KEY (billing_id) 
        REFERENCES billing(id) ON DELETE CASCADE
);

-- -----------------------------------------------------
-- Table: registry (Visitor Logs)
-- -----------------------------------------------------
CREATE TABLE registry (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    person_name VARCHAR(100) NOT NULL,    -- Removed UNIQUE constraint to allow repeat visits
    purpose VARCHAR(255),                 -- Added context for the visit
    contact_number VARCHAR(15),           -- Added tracking capability
    entry_time TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    exit_time TIMESTAMPTZ,                -- New: Track when visitor leaves
    recorded_by UUID,                     -- Tracks which staff member added the entry
    
    CONSTRAINT fk_registry_staff FOREIGN KEY (recorded_by)
        REFERENCES users(id) ON DELETE SET NULL
);

-- -----------------------------------------------------
-- Table: announcements (Notice Board)
-- -----------------------------------------------------
CREATE TABLE announcements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject VARCHAR(250) NOT NULL,
    body TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by UUID,                      -- Track which admin created it
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_announcement_author FOREIGN KEY (created_by)
        REFERENCES users(id) ON DELETE SET NULL
);

-- -----------------------------------------------------
-- Triggers for 'updated_at' auto-refresh
-- -----------------------------------------------------
CREATE OR REPLACE FUNCTION trigger_set_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_timestamp_users
BEFORE UPDATE ON users
FOR EACH ROW EXECUTE PROCEDURE trigger_set_timestamp();

CREATE TRIGGER set_timestamp_billing
BEFORE UPDATE ON billing
FOR EACH ROW EXECUTE PROCEDURE trigger_set_timestamp();

CREATE TRIGGER set_timestamp_announcements
BEFORE UPDATE ON announcements
FOR EACH ROW EXECUTE PROCEDURE trigger_set_timestamp();
```

---

## 3. ER Diagram Explanation

*If we visualize the new schema connections, the relationships are highly structured:*

1. **`users` Table (The Core Authority)**
   - Acts as the central entity for all physical humans interacting with the portal.
   - Holds credentials (`password_hash`), profile info (`address`, `phone`), and authorization level (`role`).
   - Replaces the 3 disjointed admin/member/staff tables from the legacy system.
   
2. **`users` (Member) 1 : N [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76)**
   - A single member gets many monthly invoices.
   - Enforced by `fk_billing_member`.
   - Constrained by `UNIQUE(member_id, billing_month)`: A member can legally only receive *one* master invoice per calendar month.
   - If the user is deleted, their billing records are safely erased automatically (`ON DELETE CASCADE`).

3. **[billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) 1 : N `bills` (Line Items)**
   - A single invoice header ([billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76)) connects to multiple line items (Rent, Electricity, Water).
   - Enforced by `fk_bill_item_billing`.
   - Calculates the distinct charges that roll up into `billing.total_amount`.

4. **`users` (Staff) 1 : N `registry` (Visitors)**
   - A visitor log is created by a staff member.
   - Enforced by `fk_registry_staff`.
   - Now correctly tracks `person_name` without throwing errors when the same guest visits multiple times, and logs their `entry_time` and `exit_time`.

5. **`users` (Admin) 1 : N [announcements](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php#11-17)**
   - An administrator authors a public notice.
   - Enforced by `fk_announcement_author`.
   - Provides clear auditing on *who* published the alert.
