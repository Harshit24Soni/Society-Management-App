# Society Management System — Business Logic & Data Flow

This document details the exact business operations, validation rules, data flows, and hidden logic running inside the legacy PHP application. This serves as the blueprint for implementing the modern FastAPI backend.

---

## 1. Authentication & Session Flow
The application has no concept of JWTs or role mapping tables. It purely checks passwords in plain text sequentially across three distinct tables.

### Data Flow
1. **Input**: `username`, `password` via POST.
2. **Processing ([session.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/Includes/session.php))**:
   - Strip slashes and `mysqli_real_escape_string`.
   - **Query 1**: Check `member` table. If match → Set session as `member`. Redirect to member dashboard.
   - **Query 2**: Check `admin` table. If match → Set session as `admin`. Redirect to admin dashboard.
   - **Query 3**: Check `staff` table. If match → Set session as `staff`. Redirect to staff dashboard.
3. **Hidden Logic**:
   - Passwords are in **plain text**.
   - If a duplicate username exists in `member` and `admin`, the script processes sequentially but redirection happens immediately.
   - The session sets `$_SESSION['logged'] = true`, `$_SESSION['username']`, and `$_SESSION['account']` (which dictates the role).

---

## 2. Billing Module Logic
The core of the application. Calculates variable monthly charges based on utility consumption, plus a fixed flat fee.

### Context & Entities
- [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76): The header record (total amount, payment status).
- `bills`: The line-item records (3 types hardcoded: `1` = Rent, `2` = Electricity, `3` = Water).

### Operations
1. **Fetch Previous Details ([get_prev_details.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/get_prev_details.php))**
   - When Admin selects a month/member, system finds the **most recent bill prior to the selected date**.
   - Extracts previous `consumption` and `reading` for Electricity (type 2) and Water (type 3).
   - If no previous bill exists, `previous_consumption` defaults to 0.
   - Hidden logic: Extracts `rate` from previous bill to use as current rate, or falls back to `$_SESSION['sys']['electricity_rate']` (which incidentally is **never set** in the source code; it defaults to NULL/0 if no previous bill exists).

2. **Calculate New Bill ([billing.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/billing.php) frontend logic)**
   - **Input**: Current Electricity Consumption, Current Water Consumption.
   - **Processing**:
     - `current_reading = current_consumption - previous_consumption`
     - `electricity_amount = current_reading × electricity_rate`
     - `water_amount = current_reading × water_rate`
     - `total_due = monthly_rent + electricity_amount + water_amount` (Monthly rent is hardcoded/defaulted to `0` in some files, but seed data shows values like 3000-5000).
   - **Validation**: No negative consumption allowed (`cons > 0 ? cons : 0`).

3. **Save Bill (`admin_class.php -> save_billing()`)**
   - Performs 1 `INSERT` into [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76).
   - Performs a loop over `amount[]`, doing 3 `INSERT`s into `bills` (rent, electricity, water).

4. **Process Payment (`admin_class.php -> save_payment()`)**
   - **Input**: `amount_payed`, `id`.
   - **Processing**: `amount_change` calculated in frontend.
   - **Hidden Logic**: Updates [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) table setting `status = 1`. Does not check if `amount_payed >= total_amount` on the backend (only JS alerts on frontend).

---

## 3. Announcements Module Logic
Broadcast system for the admin to send messages.

### Operations
1. **Create ([create.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/create.php))**
   - **Input**: `name` (Title) and `message` (Body).
   - **Data Flow**: Direct `INSERT into announcement (announcement_subject, announcement_text)`. Automatically gets `announcement_status = 0` and timestamp in DB.
   - **Validation**:
     - Frontend validation checked length (`title < 10`, `message <= 140`) but this JS is **commented out** in [admin_annou.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/admin_annou.php)!
     - Backend has **no validation** currently.

2. **Retrieve ([connection.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php))**
   - Uses `PDO` (not `mysqli` like the rest of the app).
   - Fetches all announcements ordered by `created_at DESC`.

---

## 4. User/Member Management Logic
CRUD for members and staff relies on the same pattern.

### Operations
1. **Save User (`admin_class.php -> save_user()`)**
   - **Input**: `email`, `username`, `password`, `id` (optional).
   - **Validation**: Checks if `username` already exists using `Select * from member where username = '$username' and id !='$id'`. Returns `2` (error) if duplicate.
   - **Data Flow**: If `id` is empty, `INSERT`. If `id` exists, `UPDATE`.
   - **Hidden Logic**: The SQL concatenates `password = '($password)'` where the literal string includes parentheses! E.g., if you type `12345`, it goes to DB as [(12345)](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/staff/Dashboard/admin_class.php#8-48). This is a severe bug in the legacy PHP codebase for Staff/Member updates.

2. **Delete User (`admin_class.php -> delete_user()`)**
   - Simple `DELETE FROM table WHERE id = X`. No cascading deletes (orphan records left in [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76)).

---

## 5. Visitor Registry Logic (Staff Console)
Tracks visitors entering the premises.

### Operations
1. **Save Visitor ([admin_class.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php) in staff directory)**
   - **Input**: `person_name`.
   - **Validation**: Checks if `person_name` already exists today? No, it just checks `where person_name = '$person_name'`. Because it has a `UNIQUE` constraint in DB, **the same person cannot enter the building twice ever!**
   - **Hidden Logic**: The SQL query string builder in [save_user](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/staff/Dashboard/admin_class.php#24-41) is broken: `$data .= ", person_name = '$person_name' ";` with an empty initial `$data`. It evaluates to `INSERT INTO registry set , person_name = 'X'`, which results in a syntax error unless handled carefully by MySQL quirks.
   - **Missing Logic**: The DB schema mentions `Out_Time`, but the frontend and backend have absolutely no provisions for marking a visitor as having left the premises.

---

## 6. Business Validation Rules (To enforce in new stack)

When migrating to FastAPI + Pydantic, we must enforce the rules the old application *tried* to do, while fixing its massive bugs:

1. **Authentication:**
   - Instead of 3 tables, use **1 User table** with a `role_id` or `role` enum (`ADMIN`, `MEMBER`, `STAFF`).
   - Passwords **MUST** be hashed with bcrypt.

2. **Billing:**
   - Validate `member_id` exists.
   - `billing_date` must represent a unique month-year per member.
   - Require `current_consumption >= previous_consumption`.
   - Prevent updating a bill that has `status == Paid`.
   - Payment endpoint should validate `amount_paid >= total_amount` on the backend.

3. **Announcements:**
   - Enforce proper string bounds: Subject (max 255 chars), Body (min length).

4. **Registry:**
   - Remove `UNIQUE` constraint on visitor names.
   - Add explicit `entry_time` and `exit_time` tracking.

5. **Reference Integrity:**
   - Ensure deleting a Member cascadingly handles their Bills (or soft-deletes the member).
