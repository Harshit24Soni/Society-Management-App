# React Frontend Components

This document contains the foundational React component code for the requested modules. In adherence to the architecture plan, these components utilize **Zustand** for auth state, **React Query** for data fetching, and **Vanilla CSS** (via external stylesheets or CSS modules) for styling.

---

## 1. Login Page (`src/pages/Auth/Login.jsx`)

The Login page handles authentication, captures the JWT from the backend, and stores the user context in the global Zustand store.

```jsx
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../../store/useAuthStore';
import api from '../../services/api'; // Axios instance pointing to FastAPI
import './Login.css'; // Vanilla CSS

export default function Login() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  const login = useAuthStore((state) => state.login);
  const navigate = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      // FastAPI expects x-www-form-urlencoded for OAuth2 token login
      const formData = new URLSearchParams();
      formData.append('username', username);
      formData.append('password', password);

      const response = await api.post('/auth/login', formData);
      const { access_token } = response.data;
      
      // Fetch user profile securely
      const profileRes = await api.get('/auth/me', {
        headers: { Authorization: `Bearer ${access_token}` }
      });
      
      // Store in Zustand global state
      login(profileRes.data, access_token);
      
      // Navigate based on RBAC role
      const role = profileRes.data.role.toLowerCase();
      navigate(`/${role}/dashboard`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid username or password');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-container">
      <div className="login-card">
        <h2>Society Portal Login</h2>
        {error && <div className="error-alert">{error}</div>}
        
        <form onSubmit={handleLogin} className="login-form">
          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input 
              id="username" type="text" required
              value={username} onChange={(e) => setUsername(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input 
              id="password" type="password" required
              value={password} onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" disabled={isLoading} className="btn-primary">
            {isLoading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}
```

---

## 2. Admin Dashboard (`src/pages/Admin/Dashboard.jsx`)

The Dashboard fetches aggregated KPIs. In a real app, this would use a dedicated `/api/v1/statistics` endpoint or aggregate the react-query caches.

```jsx
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import api from '../../services/api';
import './Dashboard.css';

function StatCard({ title, value, loading, icon }) {
  return (
    <div className="stat-card">
      <div className="stat-icon">{icon}</div>
      <div className="stat-info">
        <h3>{title}</h3>
        <p className="stat-value">{loading ? '...' : value}</p>
      </div>
    </div>
  );
}

export default function AdminDashboard() {
  // Fetching mock KPIs for dashboard
  const { data: stats, isLoading } = useQuery({
    queryKey: ['admin-stats'],
    queryFn: async () => {
      // In production, build an aggregate endpoint on FastAPI
      const [users, bills] = await Promise.all([
        api.get('/users'),
        api.get('/billings?status=PENDING')
      ]);
      return {
        totalMembers: users.data.filter(u => u.role === 'MEMBER').length,
        totalStaff: users.data.filter(u => u.role === 'STAFF').length,
        unpaidBills: bills.data.length,
        societyFund: 154200.00 // Placeholder for aggregated sum
      };
    }
  });

  return (
    <div className="dashboard-container">
      <header className="page-header">
        <h1>Admin Dashboard</h1>
      </header>
      
      <div className="stats-grid">
        <StatCard title="Total Members" value={stats?.totalMembers} loading={isLoading} icon="👥" />
        <StatCard title="Total Staff" value={stats?.totalStaff} loading={isLoading} icon="🛡️" />
        <StatCard title="Unpaid Bills" value={stats?.unpaidBills} loading={isLoading} icon="📄" />
        <StatCard title="Society Fund (₹)" value={stats?.societyFund} loading={isLoading} icon="💰" />
      </div>

      <div className="dashboard-widgets">
        {/* Placeholder for Registry Table or Recent Announcements Widget */}
        <div className="widget-panel">
          <h3>Recent System Activity</h3>
          <p className="empty-state">No recent activity to display.</p>
        </div>
      </div>
    </div>
  );
}
```

---

## 3. User Management (`src/features/users/UserList.jsx`)

Displays the paginated directory of users. Reuses a standard `DataTable` component.

```jsx
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import api from '../../services/api';
import './UserManagement.css';

export default function UserList() {
  // Uses React Query for state management and caching
  const { data, isLoading, error } = useQuery({
    queryKey: ['users'],
    queryFn: () => api.get('/users').then(res => res.data)
  });

  if (isLoading) return <div className="loader">Loading members...</div>;
  if (error) return <div className="error">Failed to load users: {error.message}</div>;

  return (
    <div className="users-page">
      <div className="users-header">
        <h2>Society Members Directory</h2>
        <button className="btn-primary">Add New Member</button>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Username</th>
            <th>Email</th>
            <th>Role</th>
            <th>Phone</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {data.map(user => (
             <tr key={user.id}>
               <td>{user.username}</td>
               <td>{user.email}</td>
               <td><span className={`badge badge-${user.role.toLowerCase()}`}>{user.role}</span></td>
               <td>{user.phone || 'N/A'}</td>
               <td>{user.is_active ? 'Active' : 'Inactive'}</td>
               <td>
                 <button className="btn-icon">Edit</button>
                 <button className="btn-icon btn-danger">Delete</button>
               </td>
             </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

---

## 4. Maintenance / Billing (`src/features/billing/BillingList.jsx`)

Renders a list of bills with the ability to trigger a "Generate Bill" modal.

```jsx
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import api from '../../services/api';
import './Billing.css';

export default function BillingList() {
  const { data: bills, isLoading } = useQuery({
    queryKey: ['billings'],
    queryFn: () => api.get('/billings').then(res => res.data)
  });

  if (isLoading) return <div className="loader">Loading bills...</div>;

  const formatCurrency = (amount) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(amount);

  return (
    <div className="billing-page">
      <div className="billing-header">
        <h2>Maintenance Billing</h2>
        <button className="btn-primary">Generate New Bill</button>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Invoice No.</th>
            <th>Month</th>
            <th>Member ID</th>
            <th>Status</th>
            <th>Total Amount</th>
            <th>Amount Paid</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {bills?.map(bill => (
             <tr key={bill.id}>
               <td>{bill.invoice_number || 'TBD'}</td>
               <td>{bill.billing_month}</td>
               <td>{bill.member_id.substring(0, 8)}...</td>
               <td>
                 <span className={`badge status-${bill.status.toLowerCase()}`}>
                   {bill.status}
                 </span>
               </td>
               <td>{formatCurrency(bill.total_amount)}</td>
               <td>{formatCurrency(bill.amount_paid)}</td>
               <td className="actions-cell">
                 <button className="btn-secondary">View</button>
                 {bill.status !== 'PAID' && (
                   <button className="btn-success">Pay</button>
                 )}
               </td>
             </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

---

## 5. Notices / Announcements (`src/features/announcements/NoticeBoard.jsx`)

A visual grid layout for society notices. Used by both Members and Admins, but the "New Notice" button is hidden based on Role.

```jsx
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import api from '../../services/api';
import { useAuthStore } from '../../store/useAuthStore';
import './Announcements.css';

export default function NoticeBoard() {
  const user = useAuthStore(state => state.user);
  
  const { data: notices, isLoading } = useQuery({
    queryKey: ['announcements'],
    queryFn: () => api.get('/announcements').then(res => res.data)
  });

  if (isLoading) return <div className="loader">Loading notices...</div>;

  return (
    <div className="notice-board">
      <div className="notice-header">
        <h2>Society Notice Board</h2>
        {user?.role === 'ADMIN' && (
          <button className="btn-primary">Post New Notice</button>
        )}
      </div>

      <div className="notices-grid">
        {notices?.length === 0 ? (
          <p className="empty-state">There are no active announcements.</p>
        ) : (
          notices.map(notice => (
            <div key={notice.id} className="notice-card">
              <div className="notice-card-header">
                <h3>{notice.subject}</h3>
                <span className="notice-date">
                  {new Date(notice.created_at).toLocaleDateString()}
                </span>
              </div>
              <div className="notice-card-body">
                 <p>{notice.body}</p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
```
