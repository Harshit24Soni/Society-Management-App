# Modern Frontend Architecture: React

This document outlines the architecture, structure, and design principles for migrating the legacy jQuery/Bootstrap frontend to a modern, scalable React application using Vite.

---

## 1. Top-Level Folder Structure (Feature-Driven)

We will adopt a **Feature-Driven Architecture** mixed with standard React conventions. Instead of putting all components in one folder, components are grouped by their domain (Auth, Billing, Registry) to keep the codebase maintainable as it scales.

```text
frontend/
├── public/                 # Static assets (favicon, direct image paths)
├── src/
│   ├── assets/             # Images, fonts, global CSS/SCSS
│   ├── components/         # Global shared components (Buttons, Modals, Cards)
│   ├── features/           # Domain-specific modules
│   │   ├── auth/           # Login form, hooks, API calls
│   │   ├── billing/        # Bill generator form, list tables, hooks
│   │   ├── registry/       # Visitor log tables, entry forms
│   │   └── announcements/  # Notice board cards
│   ├── layouts/            # Page wrappers (AdminLayout, AuthLayout)
│   ├── pages/              # Route-level components (aggregates features)
│   ├── routes/             # React Router configuration and ProtectedRoutes
│   ├── services/           # Axios network clients / API interceptors
│   ├── store/              # Global state management configuration
│   ├── utils/              # Helper functions (date formatting, currency)
│   ├── App.jsx             # Root component
│   └── main.jsx            # React DOM render entry
├── package.json
└── vite.config.js          # Vite build configuration
```

---

## 2. Component Hierarchy

We will separate our React hierarchy into three distinct responsibilities:

1. **Pages (Macro)**: Found in `src/pages/`. These map 1:1 with URLs. They do *not* contain complex HTML. They simply fetch data (or trigger hooks) and render Layouts/Features.
2. **Features (Smart Components)**: Found in `src/features/`. These are domain-specific. For example, `GenerateBillForm.jsx` knows exactly how to query the FastAPI backend and validate electricity readings.
3. **UI Components (Dumb Components)**: Found in `src/components/`. Completely reusable. `PrimaryButton`, `DataTable`, `Modal`. They take props and emit events (`onClick`), but know nothing about API endpoints.

**Example Hierarchy for the Admin Billing Page:**
```text
<App>
  <AdminLayout>           (Provides Sidebar, Header, User Context)
    <BillingPage>         (Fetches bills, manages state filters)
      <PageHeader title="Maintenance Bills" />
      <BillingDataGrid bills={data} />
      <Modal isOpen={isCreateOpen}>
        <GenerateBillForm onSubmit={mutation.mutate} />
      </Modal>
    </BillingPage>
  </AdminLayout>
</App>
```

---

## 3. State Management Approach

To avoid "prop drilling" and massive Redux boilerplate, we will split state management into two tools:

### A. Server State: React Query (TanStack Query v5)
The vast majority of "state" in this app is just data fetched from the FastAPI backend (users, bills, announcements). 
- **Tool**: `react-query`
- **Why**: Features built-in caching, background refetching, pagination support, and loading/error states without writing custom `useEffect` hooks.

```javascript
// Example: features/billing/hooks/useBills.js
import { useQuery } from '@tanstack/react-query';
import backendApi from '@/services/api';

export const useBills = (memberId = null) => {
  return useQuery({
    queryKey: ['bills', memberId],
    queryFn: () => backendApi.get('/billings', { params: { member_id: memberId } }).then(res => res.data)
  });
};
```

### B. Global Client State: Zustand
For purely frontend global state (like "Is the sidebar open?", "What is the currently selected theme?", or storing the decoded JWT payload profile), we use Zustand.
- **Tool**: `zustand`
- **Why**: Extremely lightweight, hook-based, and zero boilerplate compared to Redux.

```javascript
// Example: store/useAuthStore.js
import { create } from 'zustand';

export const useAuthStore = create((set) => ({
  user: null,    // Contains { id, username, role }
  token: null,
  login: (userData, jwtToken) => set({ user: userData, token: jwtToken }),
  logout: () => set({ user: null, token: null }),
}));
```

---

## 4. Routing Plan (React Router v6)

We will use `react-router-dom` with a layout-based and Role-Based Access Control (RBAC) setup, mirroring the FastAPI backend security.

### Core Route Structure
```javascript
// src/routes/AppRouter.jsx
import { Routes, Route, Navigate } from 'react-router-dom';

<Routes>
  {/* Public Routes */}
  <Route element={<AuthLayout />}>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />
  </Route>

  {/* Protected Routes - ADMIN ONLY */}
  <Route element={<ProtectedRoute allowedRoles={['ADMIN']} />}>
    <Route element={<AdminLayout />}>
      <Route path="/admin/dashboard" element={<AdminDashboard />} />
      <Route path="/admin/billing" element={<BillingManagementPage />} />
      <Route path="/admin/users" element={<UserManagementPage />} />
    </Route>
  </Route>

  {/* Protected Routes - STAFF ONLY */}
  <Route element={<ProtectedRoute allowedRoles={['STAFF', 'ADMIN']} />}>
    <Route element={<StaffLayout />}>
      <Route path="/staff/registry" element={<RegistryPage />} />
    </Route>
  </Route>

  {/* Protected Routes - MEMBER ONLY */}
  <Route element={<ProtectedRoute allowedRoles={['MEMBER']} />}>
    <Route element={<MemberLayout />}>
      <Route path="/member/dashboard" element={<MemberDashboard />} />
      <Route path="/member/my-bills" element={<MyBillsPage />} />
    </Route>
  </Route>
  
  {/* Fallback */}
  <Route path="*" element={<Navigate to="/login" replace />} />
</Routes>
```

### The ProtectedRoute Wrapper
To enforce security before a component renders:
```javascript
// src/routes/ProtectedRoute.jsx
import { Navigate, Outlet } from 'react-router-dom';
import { useAuthStore } from '@/store/useAuthStore';

export const ProtectedRoute = ({ allowedRoles }) => {
  const { user, token } = useAuthStore();

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    // Redirect unauthorized users to a default safe page based on their role
    return <Navigate to={`/${user.role.toLowerCase()}/dashboard`} replace />;
  }

  return <Outlet />; // Render the child routes
};
```
