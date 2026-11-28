// API Client for RetainIQ FastAPI Backend with Multi-User Authentication

const BASE_URL = import.meta.env.VITE_API_URL || '';

/**
 * Universal fetch wrapper that automatically attaches the JWT Bearer token
 * and handles authentication expiration/unauthorized errors.
 */
async function request(endpoint, options = {}) {
  const token = localStorage.getItem('retainiq_token');
  const headers = {
    ...options.headers,
  };

  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  // If body is not FormData, default to application/json
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    // If not already on auth endpoint, clear invalid session and signal app
    if (!endpoint.startsWith('/api/auth/login') && !endpoint.startsWith('/api/auth/signup')) {
      localStorage.removeItem('retainiq_token');
      localStorage.removeItem('retainiq_user');
      window.dispatchEvent(new Event('retainiq_auth_unauthorized'));
    }
  }

  return res;
}

export const api = {
  // --- AUTHENTICATION APIS ---
  async signup({ full_name, email, password, confirm_password }) {
    const res = await request('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ full_name, email, password, confirm_password }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || 'Failed to create account.');
    }
    return data;
  },

  async login({ email, password }) {
    const res = await request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || 'Invalid email or password.');
    }
    return data;
  },

  async getMe() {
    const res = await request('/api/auth/me');
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || 'Failed to authenticate session.');
    }
    return data;
  },

  async logout() {
    try {
      await request('/api/auth/logout', { method: 'POST' });
    } catch {
      // Ignored: client token removal is the primary auth clear
    } finally {
      localStorage.removeItem('retainiq_token');
      localStorage.removeItem('retainiq_user');
    }
  },

  async forgotPassword(email) {
    const res = await request('/api/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || 'Password reset request failed.');
    }
    return data;
  },

  // --- CORE ENGINE APIS ---
  async getHealth() {
    const res = await request('/api/health');
    if (!res.ok) throw new Error('Health check failed');
    return res.json();
  },

  async getDashboard() {
    const res = await request('/api/dashboard');
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to load customer overview');
    }
    return res.json();
  },

  async getCustomers({
    page = 1,
    pageSize = 25,
    search = '',
    segment = '',
    churnTier = '',
    minChurn,
    maxChurn,
    minClv,
    maxClv,
    minRecency,
    maxRecency,
    minFrequency,
    maxFrequency
  } = {}) {
    const params = new URLSearchParams();
    params.set('page', page);
    params.set('page_size', pageSize);
    if (search) params.set('search', search);
    if (segment && segment !== 'All') params.set('segment', segment);
    if (churnTier && churnTier !== 'All') params.set('churn_tier', churnTier);
    if (minChurn !== undefined && minChurn !== null && minChurn !== '') params.set('min_churn', minChurn);
    if (maxChurn !== undefined && maxChurn !== null && maxChurn !== '') params.set('max_churn', maxChurn);
    if (minClv !== undefined && minClv !== null && minClv !== '') params.set('min_clv', minClv);
    if (maxClv !== undefined && maxClv !== null && maxClv !== '') params.set('max_clv', maxClv);
    if (minRecency !== undefined && minRecency !== null && minRecency !== '') params.set('min_recency', minRecency);
    if (maxRecency !== undefined && maxRecency !== null && maxRecency !== '') params.set('max_recency', maxRecency);
    if (minFrequency !== undefined && minFrequency !== null && minFrequency !== '') params.set('min_frequency', minFrequency);
    if (maxFrequency !== undefined && maxFrequency !== null && maxFrequency !== '') params.set('max_frequency', maxFrequency);

    const res = await request(`/api/customers?${params.toString()}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to load customers');
    }
    return res.json();
  },

  async getCustomerDetail(customerId) {
    const res = await request(`/api/customers/${encodeURIComponent(customerId)}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Customer ${customerId} not found`);
    }
    return res.json();
  },

  async predictSingle(payload) {
    const res = await request('/api/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Simulation calculation failed');
    }
    return res.json();
  },

  async batchPredict(file, saveToDb = false) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('save_to_db', saveToDb);

    const res = await request('/api/batch-predict', {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Batch scoring failed');
    }
    return res.json();
  },

  async getHistory({ customerId = '', segment = '', page = 1, pageSize = 50 } = {}) {
    const params = new URLSearchParams();
    params.set('page', page);
    params.set('page_size', pageSize);
    if (customerId) params.set('customer_id', customerId);
    if (segment && segment !== 'All') params.set('segment', segment);

    const res = await request(`/api/history?${params.toString()}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to load prediction history');
    }
    return res.json();
  },

  async parseAiFilter(query) {
    const res = await request('/api/ai/filter', {
      method: 'POST',
      body: JSON.stringify({ query }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'AI Filter parsing failed');
    }
    return res.json();
  },

  async analyzeCustomerWithAi(customerId, features, prediction) {
    const res = await request('/api/ai/analyze-customer', {
      method: 'POST',
      body: JSON.stringify({
        customer_id: customerId,
        features,
        prediction
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'AI customer analysis failed');
    }
    return res.json();
  },

  async analyzePortfolioWithAi(summaryMetrics) {
    const res = await request('/api/ai/analyze-portfolio', {
      method: 'POST',
      body: JSON.stringify(summaryMetrics),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'AI portfolio analysis failed');
    }
    return res.json();
  }
};
