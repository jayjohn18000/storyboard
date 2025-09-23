import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { CasesPage } from '../pages/cases/CasesPage';
import { baseApi } from '../store/api/baseApi';
import { casesApi } from '../store/api/casesApi';

// Mock fetch
global.fetch = jest.fn();

const createMockStore = () => configureStore({
  reducer: {
    [baseApi.reducerPath]: baseApi.reducer,
    [casesApi.reducerPath]: casesApi.reducer,
    user: {
      token: 'test-token',
      user: { id: '1', email: 'test@example.com' }
    }
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(baseApi.middleware, casesApi.middleware),
});

const renderWithProviders = (component: React.ReactElement) => {
  const store = createMockStore();
  return render(
    <Provider store={store}>
      {component}
    </Provider>
  );
};

describe('CasesPage Component', () => {
  beforeEach(() => {
    (fetch as jest.Mock).mockClear();
  });

  test('shows loading state initially', () => {
    (fetch as jest.Mock).mockImplementation(() => 
      new Promise(() => {}) // Never resolves to keep loading state
    );

    renderWithProviders(<CasesPage />);
    expect(screen.getByRole('status')).toBeInTheDocument();
  });

  test('shows error state when API fails', async () => {
    (fetch as jest.Mock).mockRejectedValue(new Error('API Error'));

    renderWithProviders(<CasesPage />);
    
    await waitFor(() => {
      expect(screen.getByText('Error loading cases')).toBeInTheDocument();
    });
  });

  test('displays cases when API succeeds', async () => {
    const mockCases = [
      {
        id: '1',
        title: 'Test Case',
        mode: 'sandbox',
        jurisdiction: 'Test Jurisdiction',
        status: 'active',
        created_at: '2024-01-01T00:00:00Z',
        updated_at: '2024-01-01T00:00:00Z',
        created_by: 'test-user',
        evidence_ids: [],
        storyboard_ids: [],
        render_ids: []
      }
    ];

    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => mockCases,
    });

    renderWithProviders(<CasesPage />);
    
    await waitFor(() => {
      expect(screen.getByText('Test Case')).toBeInTheDocument();
    });
  });
});
