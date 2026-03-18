# Legacy Database Schema Analysis

The legacy database (`hms`) consists of 7 tables. Because it uses the MyISAM/InnoDB storage engines without explicit `FOREIGN KEY` constraints defined in the schema script, the relationships are **implicit** (enforced only by application logic).

Below is the complete Extracted Schema, including Data Types, Constraints, and Relationships inferred from the SQL dumps ([hms.sql](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/hms.sql) and `hms .sql`) and the PHP application logic.

---

## Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    MEMBER ||--o{ BILLING : "receives"
    BILLING ||--|{ BILLS : "contains line items"
    
    ADMIN {
        int id PK
        varchar username UK
        varchar email UK
        varchar password
        datetime created_at
    }

    MEMBER {
        int id PK
        varchar username UK
        varchar email UK
        varchar password
        varchar address
        int phone
        datetime created_at
    }

    STAFF {
        int id PK
        varchar username UK
        varchar email UK
        varchar password
        datetime created_at
    }

    BILLING {
        int id PK
        date billing_date
        int member_id FK
        tinyint status "0=pending, 1=paid"
        double total_amount
        double amount_payed
        double amount_change
        varchar invoice
    }

    BILLS {
        int id PK
        int billing_id FK
        tinyint type "1=rent, 2=electricity, 3=water"
        int reading
        int consumption
        double rate
        int previous_reading
        int previous_consumption
        double amount
        double previous_amount
    }

    REGISTRY {
        int id PK
        varchar person_name UK
        datetime created_at
    }

    ANNOUNCEMENT {
        int announcement_id PK
        varchar announcement_subject
        text announcement_text
        int announcement_status
        date created_at
    }
```

---

## 1. `admin` (Administrators)

Stores system administrators who manage the society app.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `id` | `INT(11)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `username` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Login username |
| `email` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Admin email |
| `password` | `VARCHAR(255)` | `NOT NULL` | | Plain text password |
| `created_at` | `DATETIME` | | `CURRENT_TIMESTAMP` | Account creation time |

---

## 2. `member` (Society Residents)

Stores residents of the society.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `id` | `INT(11)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `username` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Login username (used as Name) |
| `email` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Member email |
| `password` | `VARCHAR(255)` | `NOT NULL` | | Plain text password |
| `address` | `VARCHAR(255)` | `NOT NULL` | | Flat / House address |
| `phone` | `INT(10)` | `DEFAULT NULL` | `NULL` | Phone integer (Note: Has overflow bug) |
| `created_at` | `DATETIME` | | `CURRENT_TIMESTAMP` | Account creation time |

**Relationships:**
- 1 Member has Many [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) records. (1:N)

---

## 3. `staff` (Society Workers)

Stores staff accounts (e.g., Security Guards) who manage the visitor registry.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `id` | `INT(11)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `username` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Login username |
| `email` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Staff email |
| `password` | `VARCHAR(255)` | `NOT NULL` | | Plain text password |
| `created_at` | `DATETIME` | | `CURRENT_TIMESTAMP` | Account creation time |

---

## 4. [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) (Monthly Bill Headers)

Stores the header record for a monthly maintenance bill.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `id` | `INT(30)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `billing_date` | `DATE` | `NOT NULL` | `CURRENT_TIMESTAMP` | Represents the month of the bill |
| `member_id` | `INT(30)` | `NOT NULL` | | Implicit **Foreign Key** to `member.id` |
| `status` | `TINYINT(1)` | `NOT NULL` | `0` | 0 = Pending/Unpaid, 1 = Paid |
| `total_amount` | `DOUBLE` | `NOT NULL` | | Grand total required |
| `amount_payed` | `DOUBLE` | `NOT NULL` | | Total tendered by member |
| `amount_change` | `DOUBLE` | `NOT NULL` | | Change returned to member |
| `invoice` | `VARCHAR(50)` | `NOT NULL` | | Unused string (always empty) |

**Relationships:**
- Many [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) records belong to 1 `member`.
- 1 [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) record has Many `bills` (line items). (1:N)

---

## 5. `bills` (Bill Line Items)

Stores the detailed utility readings and line items for a specific [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) header.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `id` | `INT(30)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `billing_id` | `INT(30)` | `NOT NULL` | | Implicit **Foreign Key** to `billing.id` |
| `type` | `TINYINT(1)` | `NOT NULL` | | 1 = Rent, 2 = Electricity, 3 = Water |
| `reading` | `INT(30)` | `NOT NULL` | | Calculated delta reading for this month |
| `consumption` | `INT(30)` | `NOT NULL` | | Cumulative meter reading |
| `rate` | `DOUBLE` | `NOT NULL` | | Flat rate multiplier per unit |
| `previous_reading` | `INT(30)` | `NOT NULL` | | Copied from previous month |
| `previous_consumption` | `INT(30)`| `NOT NULL` | | Copied from previous month |
| `amount` | `DOUBLE` | `NOT NULL` | | Computed `reading * rate` |
| `previous_amount` | `DOUBLE` | `NOT NULL` | | Copied from previous month |

**Relationships:**
- Many `bills` line items belong to 1 [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) record.

---

## 6. `registry` (Visitor Logs)

Stores visitor entry logs managed by `staff`.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `id` | `INT(11)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `person_name` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | | Name of the visitor (Unique constraint is a bug) |
| `created_at` | `DATETIME` | | `CURRENT_TIMESTAMP` | Effectively acts as the entry time log |

*(Note: There is an unused definition in [hms.sql](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/hms.sql) for `In_Time` and `Out_Time`, but the active table only uses `created_at`.)*

---

## 7. [announcement](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php#11-17) (Notice Board)

Stores broadcast messages created by `admin` and viewed by `member`.

| Column | Data Type | Modifiers / Constraints | Default Value | Description |
|---|---|---|---|---|
| `announcement_id` | `INT(11)` | `PRIMARY KEY`, `AUTO_INCREMENT` | | Unique Identifier |
| `announcement_subject` | `VARCHAR(250)`| `NOT NULL` | | Title of the notice |
| `announcement_text` | `TEXT` | `NOT NULL` | | Body message |
| `announcement_status` | `INT(1)` | `NOT NULL` | | Status (Always deployed as `0`) |
| `created_at` | `DATE` | | `CURRENT_TIMESTAMP` | Date notice was published |

---

## Missing Integrity Enforcements

1. **Foreign Keys:** There are no `FOREIGN KEY` constraints (e.g., `member_id` referencing `member.id`). This means deleting a user leaves orphaned bills.
2. **Cascading Deletes:** Not defined in the database. Handled manually (or forgotten) in PHP scripts.
3. **Data Type Overflow:** `phone` is `INT(10)`, which has a max value of `2147483647`. A 10-digit phone number starting with 9 will overflow. We must migrate this to `VARCHAR` or `BIGINT`.
4. **Unique Index Overreach:** `registry.person_name` is `UNIQUE`. If "John Doe" visits on Monday, another "John Doe" (or the same one) cannot visit on Tuesday.
