# Legacy Society Management System — Comprehensive Analysis

> **Source**: [DarkLord125/Society-Management-System](https://github.com/DarkLord125/Society-Management-System)
> **Database**: `hms` (MySQL / MariaDB 10.4.24)
> **PHP Version**: 7.4.29

---

## 1. Technologies Used & How They Interact

| Layer | Technology | Role |
|---|---|---|
| **Backend** | PHP 7.4 (procedural + minimal OOP) | Server-side rendering, DB queries, session management |
| **Database** | MySQL / MariaDB | Data storage via `mysqli` and sparse `PDO` |
| **Frontend** | HTML5, CSS3, vanilla JS, jQuery | UI rendering |
| **CSS Framework** | Bootstrap 4.5.2 (CDN + local) | Layout and forms |
| **Icons** | Boxicons 2.0.7, Font Awesome 5 | Iconography |
| **Calendar** | Evo Calendar (JS plugin) | Event calendar widget (in member/admin views) |
| **Slider** | Swiper.js 8 | Image carousel (Home Services page) |
| **Data Tables** | DataTables jQuery plugin | Sortable/searchable tables (billing, members) |
| **Date Picker** | Bootstrap Datepicker + jQuery DateTimePicker | Date input fields |
| **Select** | Select2 jQuery plugin | Enhanced dropdowns (member selection in billing) |
| **Chat** | Discord (external link) | Redirects to a Discord server |

### Architecture Pattern
- **Monolithic server-side rendered app** — Each PHP file produces a full HTML page
- **No REST API** — All data flows through PHP form `POST`/`GET` + AJAX to [ajax.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/members/Bill/ajax.php) endpoints
- **No frontend framework** — Pure jQuery DOM manipulation
- **Session-based auth** — `$_SESSION` with no tokens or middleware

---

## 2. User Roles & Permissions

| Role | Login Table | Session Key | Dashboard | Capabilities |
|---|---|---|---|---|
| **Admin** | `admin` | `$_SESSION['account'] = "admin"` | [admin/Dashboard/admin.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Dashboard/admin.php) | Full CRUD on all entities, create billing, manage payments, create announcements, view/manage members & staff |
| **Member** | `member` | `$_SESSION['account'] = "member"` | [members/Dashboard/member.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/members/Dashboard/member.php) | View-only dashboard (member count, staff count, unpaid bills), view announcements, view own bills, view neighbourhood, view members list |
| **Staff** | `staff` | `$_SESSION['account'] = "staff"` | [staff/Dashboard/staff.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/staff/Dashboard/staff.php) | **Registry management only** — add/view visitor entries; no access to billing, announcements, members |

> [!CAUTION]
> **Passwords are stored in PLAIN TEXT** in the database. There is no hashing whatsoever. The [session.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/Includes/session.php) checks `WHERE password = '$password'` directly.

> [!WARNING]
> **SQL Injection vulnerabilities** exist throughout. Most queries use string concatenation (`"WHERE username='$username'"`) without prepared statements. Only [register.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/register.php) uses `mysqli_prepare`.

---

## 3. Database Schema (7 Tables)

### `admin`
| Column | Type | Notes |
|---|---|---|
| `id` | INT AUTO_INCREMENT PK | |
| `username` | VARCHAR(50) UNIQUE | |
| `email` | VARCHAR(50) UNIQUE | |
| `password` | VARCHAR(255) | **Plain text** |
| `created_at` | DATETIME DEFAULT NOW | |

### `member`
| Column | Type | Notes |
|---|---|---|
| `id` | INT AUTO_INCREMENT PK | |
| `username` | VARCHAR(50) UNIQUE | Also used as "name" |
| `email` | VARCHAR(50) UNIQUE | |
| `password` | VARCHAR(255) | **Plain text** |
| `address` | VARCHAR(255) | |
| `phone` | INT(10) | Truncated for large numbers! |
| `created_at` | DATETIME DEFAULT NOW | |

### `staff`
| Column | Type | Notes |
|---|---|---|
| `id` | INT AUTO_INCREMENT PK | |
| `username` | VARCHAR(50) UNIQUE | |
| `email` | VARCHAR(50) UNIQUE | |
| `password` | VARCHAR(255) | **Plain text** |
| `created_at` | DATETIME DEFAULT NOW | |

### `billing`
| Column | Type | Notes |
|---|---|---|
| `id` | INT PK | **Not auto-increment** |
| `billing_date` | DATE DEFAULT NOW | |
| `member_id` | INT FK → member.id | |
| `status` | TINYINT(1) | 0 = pending, 1 = paid |
| `total_amount` | DOUBLE | |
| `amount_payed` | DOUBLE | |
| `amount_change` | DOUBLE | Change returned |
| `invoice` | VARCHAR(50) | Unused (always empty) |

### `bills` (line items)
| Column | Type | Notes |
|---|---|---|
| `id` | INT PK | **Not auto-increment** |
| `billing_id` | INT FK → billing.id | |
| `type` | TINYINT(1) | 1 = Block Rent, 2 = Electricity, 3 = Water |
| `reading` | INT | Current meter reading |
| `consumption` | INT | Cumulative consumption |
| `rate` | DOUBLE | Rate per unit (kW / m³) |
| `previous_reading` | INT | |
| `previous_consumption` | INT | |
| `amount` | DOUBLE | Calculated: reading × rate |
| `previous_amount` | DOUBLE | |

### [announcement](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php#11-17)
| Column | Type | Notes |
|---|---|---|
| `announcement_id` | INT AUTO_INCREMENT PK | |
| `announcement_subject` | VARCHAR(250) | |
| `announcement_text` | TEXT | |
| `announcement_status` | INT(1) | Unused (always 0) |
| `created_at` | DATE DEFAULT NOW | |

### `registry` (visitor log)
| Column | Type | Notes |
|---|---|---|
| `id` | INT AUTO_INCREMENT PK | |
| `person_name` | VARCHAR(50) UNIQUE | |
| `created_at` | DATETIME DEFAULT NOW | Used as "In Time" |

> [!NOTE]
> The schema in [hms.sql](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/hms.sql) defines `In_Time` and `Out_Time` columns, but the **actual deployed schema** in `hms .sql` only has `person_name` and `created_at`. There is no out-time tracking.

---

## 4. Folder Structure Explanation

```
HMS-2/
├── Includes/
│   ├── config.php           # DB connection (mysqli, hardcoded root/no password)
│   └── session.php          # Auth logic — checks POST credentials against 3 tables
├── home/
│   ├── home.php             # Public landing page (no auth required)
│   └── home.css
├── login.php                # Login form + redirect logic by role
├── register.php             # User registration (inserts into "users" — BROKEN, no "users" table)
├── logout.php               # Destroys session, redirects to login
├── style.css                # Login/register page styles
├── hms.sql                  # Clean schema DDL + seed data
├── hms .sql                 # Full phpMyAdmin dump (with indexes, auto-increments, more seed data)
│
├── admin/                   # ━━ ADMIN ROLE PAGES ━━
│   ├── Dashboard/           # Summary: member count, staff count, society fund, unpaid bills, registry table, members table
│   ├── Announcement/        # CRUD announcements (create via modal form + create.php, list via PDO Connection class)
│   ├── Bill/                # Full billing system with AJAX CRUD, electricity/water/rent calc, payment, print
│   │   ├── index.php        #   SPA-like shell (loads sub-pages via ?page=)
│   │   ├── billing.php      #   Billing list with DataTables
│   │   ├── manage_billing.php   # Create/edit billing form (member select + date)
│   │   ├── get_prev_details.php # AJAX: fetches previous periods, calculates electricity/water/rent amounts
│   │   ├── view_bill.php    #   View billing detail with Print + Pay buttons
│   │   ├── manage_payment.php   # Payment form (amount due, amount payed)
│   │   ├── print_bill.php   #   Print billing summary (barcode generation)
│   │   ├── ajax.php         #   AJAX endpoints: save_billing, delete_billing, save_payment
│   │   └── header.php       #   Shared CSS/JS includes (Bootstrap, DataTables, Select2, etc.)
│   ├── Members/             # Member CRUD + Staff sub-module
│   │   ├── index.php        #   SPA shell (loads memberlist.php by default)
│   │   ├── memberlist.php   #   DataTables list of all members
│   │   ├── manage_user.php  #   Add/edit member form
│   │   ├── ajax.php         #   AJAX: save_member, delete_member
│   │   └── staff/           #   Staff CRUD (similar pattern)
│   ├── Neighbourhood/       # Static page: hardcoded Google Maps iframes for police station, hospitals
│   ├── Event_calender/      # Static page: hardcoded event list (Lohri, Republic Day, Holi, etc.)
│   └── Home_Services/       # Static page: hardcoded service provider cards (security, packers)
│
├── members/                 # ━━ MEMBER ROLE PAGES (mirrors admin structure, read-only) ━━
│   ├── Dashboard/           # Same stats cards (member count, staff count, unpaid bills) + member list
│   ├── Announcement/        # View-only announcements
│   ├── Bill/                # View own bills (same billing UI without create/delete)
│   ├── Members/             # View-only member list
│   ├── Neighbourhood/       # Same static maps
│   ├── Event_calender/      # Same static events
│   └── Home_Services/       # Same static service cards
│
├── staff/                   # ━━ STAFF ROLE PAGES (minimal access) ━━
│   └── Dashboard/           # Registry CRUD only (add visitors, view visitor list)
│       ├── staff.php        # SPA shell (loads registrylist.php)
│       ├── registrylist.php # DataTables list of visitors
│       ├── manage_user.php  # Add visitor form
│       └── ajax.php         # AJAX: save_registry, delete_registry
│
├── css/                     # Evo Calendar CSS themes
├── js/                      # Evo Calendar JS
└── *.png, *.jpg             # Logo and placeholder images
```

---

## 5. Features/Modules Breakdown

### 5.1 Authentication & Session Management
- Single login page ([login.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/login.php)) for all 3 roles
- [session.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/Includes/session.php) sequentially queries `member`, `admin`, `staff` tables
- Session variables: `logged`, `username`, `account` (role), `uid`/`aid` (user ID)
- Every protected page includes [config.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/Includes/config.php) + [session.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/Includes/session.php) and checks `$logged == false`

### 5.2 Dashboard (Admin & Member)
- **KPI Cards**: Total Members, Total Staff, Society Fund (SUM of payments), Unpaid Bills count
- **Registry Table**: List of visitors (name + in-time) — **Admin only**
- **Members Table**: Email + Username list of all members
- Member dashboard is identical but **without** Society Fund card and **without** registry

### 5.3 Announcements
- **Admin**: Create (title + text via modal popup → [create.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/create.php) INSERT), View list (sorted by date DESC via PDO [Connection](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php#3-28) class)
- **Member**: Read-only list of announcements
- **Staff**: No access

### 5.4 Maintenance Billing (Most Complex Module)
- **Admin**: Full CRUD workflow:
  1. **Create**: Select member → Select billing month → System auto-fetches previous meter readings
  2. **Calculate**: Enter current electricity consumption + water consumption → JS calculates:
     - Electricity: [(current_consumption - prev_consumption) × rate_per_kW](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php#3-28)
     - Water: [(current_consumption - prev_consumption) × rate_per_m³](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/connection.php#3-28)
     - Monthly Rent: Fixed amount
     - Total = Rent + Electricity + Water
  3. **View**: Detailed bill breakdown with Print button
  4. **Pay**: Enter amount payed → calculates change → marks as "Paid"
  5. **Delete**: Remove billing record
  6. **Filter**: Filter billing list by month
- **Member**: View own bills (same detail view, no create/delete/pay)
- **Staff**: No access

### 5.5 Member Management
- **Admin**: Full CRUD (add, edit, delete members via AJAX + DataTables)
- **Member**: View-only member list
- **Staff**: No access

### 5.6 Staff Management
- **Admin**: Full CRUD (add, edit, delete staff via AJAX + DataTables)
- Member/Staff: No access (members can view staff list)

### 5.7 Visitor Registry
- **Staff only**: Add visitor name → `created_at` auto-records entry time
- **Admin**: View registry on dashboard (read-only)
- **Member**: No access

### 5.8 Neighbourhood (Static)
- Hardcoded Google Maps iframes for:
  - Police Station (Ghatkopar, Mumbai)
  - Hospitals (Nulife Hospital, Zynova Shalby Hospital)
- Shown identically to admin and member
- No CRUD — all data is in HTML

### 5.9 Events (Static)
- Hardcoded event list for 2022: Lohri, Makar Sankranti, Republic Day, Maha Shivratri, Holika Dahana, Holi
- No database table for events
- Shown identically to admin and member

### 5.10 Home Services (Static)
- Hardcoded service provider cards for Security staff and Packers & Movers
- No database table
- Shown identically to admin and member

### 5.11 Chat Box (External)
- Simply a link to a Discord server (`https://discord.gg/ytmJWCjyHZ`)
- No in-app chat functionality

---

## 6. End-to-End Workflows

### 6.1 Login → Admin Dashboard

```mermaid
sequenceDiagram
    actor User
    participant Login as login.php
    participant Session as session.php
    participant DB as MySQL (hms)
    participant Dashboard as admin/Dashboard/admin.php

    User->>Login: Enter username + password
    Login->>Session: POST credentials
    Session->>DB: SELECT * FROM admin WHERE username='x' AND password='y'
    DB-->>Session: Row found (count=1)
    Session->>Session: Set $_SESSION[logged, username, aid, account="admin"]
    Session-->>Login: header("Location: admin/Dashboard/admin.php")
    Login-->>Dashboard: Redirect
    Dashboard->>DB: SELECT COUNT(*) FROM member
    Dashboard->>DB: SELECT COUNT(*) FROM staff
    Dashboard->>DB: SELECT SUM(amount_payed) FROM billing
    Dashboard->>DB: SELECT COUNT(*) FROM billing WHERE status=0
    Dashboard->>DB: SELECT * FROM registry ORDER BY person_name
    Dashboard->>DB: SELECT * FROM member ORDER BY username
    Dashboard-->>User: Render dashboard with KPI cards + tables
```

### 6.2 Admin Creates a Bill

```mermaid
sequenceDiagram
    actor Admin
    participant BillList as billing.php
    participant BillForm as manage_billing.php
    participant PrevDet as get_prev_details.php
    participant Ajax as ajax.php
    participant DB as MySQL

    Admin->>BillList: Click "New" button
    BillList->>BillForm: Open modal (uni_modal)
    BillForm->>DB: SELECT * FROM member (populate dropdown)
    Admin->>BillForm: Select member + billing month
    BillForm->>PrevDet: AJAX POST (member_id, date)
    PrevDet->>DB: SELECT prev billing for member before date
    PrevDet->>DB: SELECT prev bills (electricity/water readings)
    PrevDet-->>BillForm: Return HTML with prev readings + rate fields
    Admin->>BillForm: Enter electricity consumption + water consumption
    Note over BillForm: JS calculates:<br/>electricity_amount = reading × rate<br/>water_amount = reading × rate<br/>total = rent + electricity + water
    Admin->>BillForm: Click Save
    BillForm->>Ajax: AJAX POST save_billing (all form data)
    Ajax->>DB: INSERT INTO billing + INSERT INTO bills (3 rows: rent, electricity, water)
    Ajax-->>BillForm: {status: 1}
    BillForm-->>Admin: Toast "Data successfully saved" → reload page
```

### 6.3 Admin Processes Payment

```mermaid
sequenceDiagram
    actor Admin
    participant ViewBill as view_bill.php
    participant Ajax as ajax.php
    participant DB as MySQL

    Admin->>ViewBill: Click "View" on a bill
    ViewBill->>DB: Load bill details + line items
    ViewBill-->>Admin: Show bill breakdown + Pay button
    Admin->>ViewBill: Click "Pay"
    ViewBill-->>Admin: Show payment form (amount due, amount payed fields)
    Admin->>ViewBill: Enter amount payed
    Note over ViewBill: JS calculates change = payed - due
    Admin->>ViewBill: Click Save
    ViewBill->>Ajax: AJAX POST save_payment (id, amount_payed, amount_change)
    Ajax->>DB: UPDATE billing SET status=1, amount_payed=X, amount_change=Y
    Ajax-->>Admin: Toast "Payment successfully posted" → reload
```

### 6.4 Staff Adds Visitor to Registry

```mermaid
sequenceDiagram
    actor Staff
    participant StaffDash as staff/Dashboard/staff.php
    participant RegForm as manage_user.php
    participant Ajax as ajax.php
    participant DB as MySQL

    Staff->>StaffDash: View registry list (DataTable)
    Staff->>StaffDash: Click "New" button
    StaffDash->>RegForm: Open modal (uni_modal)
    Staff->>RegForm: Enter person name
    Staff->>RegForm: Click Save
    RegForm->>Ajax: AJAX POST save_registry (person_name)
    Ajax->>DB: INSERT INTO registry (person_name)
    Ajax-->>Staff: Toast "Data successfully saved" → reload
```

### 6.5 Member Views Announcements

```mermaid
sequenceDiagram
    actor Member
    participant Annou as members/Announcement/member_annou.php
    participant Conn as connection.php (PDO)
    participant DB as MySQL

    Member->>Annou: Navigate to Announcements
    Annou->>Conn: $connection->getannouncements()
    Conn->>DB: SELECT * FROM announcement ORDER BY created_at DESC
    DB-->>Conn: Return rows
    Conn-->>Annou: Array of announcements
    Annou-->>Member: Render cards (date, subject, text)
```

---

## 7. Page-wise Breakdown

| # | Page | Role | Path | Functionality |
|---|---|---|---|---|
| 1 | **Landing** | Public | [home/home.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/home/home.php) | Static hero page with title "HMS is Housing Management System", Login link |
| 2 | **Login** | Public | [login.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/login.php) | Username + password form, redirects to role-specific dashboard |
| 3 | **Register** | Public | [register.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/register.php) | Username + password + confirm password (**BROKEN: references `users` table that doesn't exist**) |
| 4 | **Admin Dashboard** | Admin | [admin/Dashboard/admin.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Dashboard/admin.php) | KPI cards (members, staff, fund, unpaid) + registry table + members table |
| 5 | **Admin Announcements** | Admin | [admin/Announcement/admin_annou.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Announcement/admin_annou.php) | View + create announcements via modal |
| 6 | **Admin Billing** | Admin | [admin/Bill/index.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/index.php) | Full billing CRUD: list, create, edit, view, pay, delete, print, filter by month |
| 7 | **Admin Members** | Admin | [admin/Members/index.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Members/index.php) | Full member CRUD: list (DataTable), add, edit, delete |
| 8 | **Admin Staff** | Admin | `admin/Members/staff/index.php` | Full staff CRUD: list (DataTable), add, edit, delete |
| 9 | **Admin Neighbourhood** | Admin | [admin/Neighbourhood/admin_neigh.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Neighbourhood/admin_neigh.php) | Static Google Maps (police, hospitals) |
| 10 | **Admin Events** | Admin | [admin/Event_calender/admin_event.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Event_calender/admin_event.php) | Static event list (2022 festivals) |
| 11 | **Admin Home Services** | Admin | [admin/Home_Services/home_ser.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Home_Services/home_ser.php) | Static cards for security, packers & movers |
| 12 | **Member Dashboard** | Member | [members/Dashboard/member.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/members/Dashboard/member.php) | KPI cards (members, staff, unpaid) + members table |
| 13 | **Member Announcements** | Member | `members/Announcement/member_annou.php` | Read-only announcement list |
| 14 | **Member Billing** | Member | `members/Bill/index.php` | View own bills (view + print, no CRUD) |
| 15 | **Member Members List** | Member | `members/Members/index.php` | Read-only member list |
| 16 | **Member Staff List** | Member | `members/Members/staff/index.php` | Read-only staff list |
| 17 | **Member Neighbourhood** | Member | `members/Neighbourhood/member_neigh.php` | Same static Google Maps |
| 18 | **Member Events** | Member | `members/Event_calender/member_event.php` | Same static event list |
| 19 | **Member Home Services** | Member | `members/Home_Services/home_ser.php` | Same static service cards |
| 20 | **Staff Dashboard** | Staff | [staff/Dashboard/staff.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/staff/Dashboard/staff.php) | Registry list + add visitor |
| 21 | **Logout** | All | [logout.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/logout.php) | Destroy session → redirect to login |

---

## 8. Known Issues & Technical Debt

| # | Issue | Severity |
|---|---|---|
| 1 | **Plain-text passwords** — no hashing at all | 🔴 Critical |
| 2 | **SQL injection** — raw string concatenation in queries | 🔴 Critical |
| 3 | **[register.php](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/register.php) references `users` table** that does not exist in schema | 🔴 Broken |
| 4 | **File include vulnerability** — `index.php?page=` directly includes `$_GET['page'].'.php'` with no whitelist | 🔴 Critical |
| 5 | **No CSRF protection** on any form | 🟠 High |
| 6 | **Hardcoded DB credentials** (root with no password) | 🟠 High |
| 7 | **Massive code duplication** — sidebar HTML is copy-pasted in every single page | 🟡 Medium |
| 8 | **Hardcoded static data** — events, neighbourhood, home services are HTML, not database-driven | 🟡 Medium |
| 9 | **No foreign key constraints** in MySQL schema | 🟡 Medium |
| 10 | **Phone field uses INT(10)** — overflows for 10-digit numbers (stored as 2147483647) | 🟡 Medium |
| 11 | **Mixed DB drivers** — some files use `mysqli`, others use `PDO` | 🟢 Low |
| 12 | **No input validation** on most forms (XSS possible) | 🟠 High |

---

## 9. Summary: What This System Does

The **Society Management System (HMS)** is a residential housing society/apartment complex portal that:

1. **Manages residents** (members) — with name, email, phone, address
2. **Manages staff** — security guards, maintenance workers
3. **Generates monthly maintenance bills** — based on block rent + electricity consumption + water consumption, with meter reading tracking across billing periods
4. **Tracks bill payments** — amount paid, change, paid/unpaid status
5. **Posts announcements** — admin creates, all members can read
6. **Logs visitors** — staff records visitor entries by name and timestamp
7. **Shows nearby facilities** — hardcoded Google Maps for police stations & hospitals
8. **Shows society events** — hardcoded list of cultural events/holidays
9. **Lists service providers** — hardcoded security and packers & movers

The core business logic is centered around the **billing module**, which is the most feature-complete part of the system, tracking utility consumption over time and calculating monthly bills with previous-period comparisons.
