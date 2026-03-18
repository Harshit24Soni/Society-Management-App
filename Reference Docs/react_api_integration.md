# React to FastAPI Integration: API Service Layer

This document outlines the architecture for connecting the React frontend to the FastAPI backend. It utilizes **Axios** as the HTTP client, features **Interceptors** for automatic token injection and error handling, and relies on **React Query (TanStack V5)** to manage background states.

---

## 1. Core Axios Configuration (`src/services/api.js`)

We use Axios Interceptors to ensure that every single HTTP request sent from the UI automatically attaches the user's JWT `access_token`. It also listens globally for `401 Unauthorized` responses (meaning the token expired) and automatically logs the user out.

```javascript
import axios from 'axios';
import { useAuthStore } from '../store/useAuthStore';

// Create a globally configured Axios instance
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

// 1. Request Interceptor: Attach the JWT token securely
api.interceptors.request.use(
  (config) => {
    // Read the token directly from Zustand state
    const token = useAuthStore.getState().token;
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 2. Response Interceptor: Global Error Handling
api.interceptors.response.use(
  (response) => {
    // Pass successful responses through unchanged
    return response;
  },
  (error) => {
    if (error.response) {
      // Token Expired / Invalid
      if (error.response.status === 401) {
        // Clear Zustand state instantly to trigger ProtectedRoute fallback
        useAuthStore.getState().logout();
        window.location.href = '/login';
      }
      
      // Global 403 Forbidden trap
      if (error.response.status === 403) {
        console.error("RBAC Violation: You don't have permission for this action.");
        // We could trigger a global Toast notification here
      }
    } else {
      console.error("Network Error: Could not reach the FastAPI backend.");
    }
    
    return Promise.reject(error);
  }
);

export default api;
```

---

## 2. API Service Layer Abstraction

Instead of making raw `api.get()` calls inside our UI components, we create Service classes for each domain. This makes it trivial to change endpoints or payloads in the future without touching the UI.

### Example: Billing Service (`src/services/billingService.js`)

```javascript
import api from './api';

class BillingService {
  /**
   * Fetch all bills, optionally filtered by the currently authenticated user
   */
  async getAllBills(memberId = null) {
    const params = memberId ? { member_id: memberId } : {};
    const response = await api.get('/billings', { params });
    return response.data;
  }

  /**
   * Generate a new maintenance bill
   */
  async generateBill(payload) {
    // payload matches BillingCreate Pydantic schema
    const response = await api.post('/billings/generate', payload);
    return response.data;
  }

  /**
   * Process a payment
   */
  async payBill(billingId, amountPaid) {
    const response = await api.patch(`/billings/${billingId}/pay`, {
      amount_paid: amountPaid
    });
    return response.data;
  }
}

export default new BillingService();
```

---

## 3. Handling Loading & Errors Reactively (React Query)

By connecting our Service Layer to React Query, the UI automatically gains `isLoading`, `isError`, and `error.message` props, completely eliminating the need for `useState` spaghetti.

### Custom Hook (`src/features/billing/hooks/useBilling.js`)

```javascript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import billingService from '../../../services/billingService';

// GET Hook
export const useBills = (memberId = null) => {
  return useQuery({
    queryKey: ['bills', memberId],
    queryFn: () => billingService.getAllBills(memberId),
    retry: 1, // Don't spam the server on failure
    staleTime: 5 * 60 * 1000 // Cache data for 5 minutes
  });
};

// POST Hook (Mutation)
export const useGenerateBill = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload) => billingService.generateBill(payload),
    onSuccess: () => {
      // Invalidate the cache to instantly refetch and update the UI table
      queryClient.invalidateQueries({ queryKey: ['bills'] });
    }
  });
};
```

---

## 4. Tying It All Together in the UI

Here is exactly how clean a UI Component becomes when utilizing this orchestrated API layer. All network, caching, loading, and error states are handled in the background.

```jsx
// src/features/billing/BillingDashboard.jsx
import React from 'react';
import { useBills, useGenerateBill } from './hooks/useBilling';

export default function BillingDashboard() {
  // 1. Fetching Data with normalized states
  const { data: bills, isLoading, isError, error } = useBills();
  
  // 2. Mutation for writing data
  const generateMutation = useGenerateBill();

  const handleCreateMockBill = () => {
    generateMutation.mutate({
      member_id: "uuid-goes-here",
      billing_month: "2023-11-01",
      electricity_reading: 1050,
      water_reading: 550
    }, {
      onSuccess: () => alert("Bill generated successfully backend!"),
      onError: (err) => alert(`Failed: ${err.response?.data?.error || err.message}`)
    });
  };

  // --- Automatic Semantic Loading States ---
  if (isLoading) return <div className="spinner">Fetching society invoices...</div>;
  
  // --- Standardized Error Fallback ---
  if (isError) return (
    <div className="alert-error">
      <strong>Unable to sync with server</strong>
      <p>{error.response?.data?.detail || "Make sure the FastAPI backend is running."}</p>
    </div>
  );

  return (
    <div className="billing-view">
      <header>
        <h2>Maintenance Bills</h2>
        <button 
          onClick={handleCreateMockBill} 
          disabled={generateMutation.isPending}
        >
          {generateMutation.isPending ? "Generating..." : "Generate New Bill"}
        </button>
      </header>

      {generateMutation.isError && (
        <div className="toast-error">
          Generation Failed: {generateMutation.error.response?.data?.error}
        </div>
      )}

      {/* Grid rendering skipped for brevity, `bills` array is guaranteed to exist here */}
      <BillingDataGrid bills={bills} />
    </div>
  );
}
```

### Why This Design is Superior to the Legacy PHP Stack:
1. **Globally Managed Auth**: The Axios Interceptor checks Token validity on *every* request, unlike PHP where session checks had to be manually `require_once`'d.
2. **Race-Condition Proof**: React Query guarantees that if we fire an update to generate a bill, the user list won't display stale data.
3. **Decoupled**: If the FastAPI URL changes from `/billings` to `/invoices`, we only update `billingService.js` once, and the UI never breaks.
