import React from 'react';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import App from '../App';
import { baseApi } from '../store/api/baseApi';

// Mock store
const createMockStore = () => configureStore({
  reducer: {
    [baseApi.reducerPath]: baseApi.reducer,
    user: {
      token: 'test-token',
      user: { id: '1', email: 'test@example.com' }
    }
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(baseApi.middleware),
});

const renderWithProviders = (component: React.ReactElement) => {
  const store = createMockStore();
  return render(
    <Provider store={store}>
      <BrowserRouter>
        {component}
      </BrowserRouter>
    </Provider>
  );
};

describe('App Component', () => {
  test('renders without crashing', () => {
    renderWithProviders(<App />);
    expect(screen.getByText(/login/i)).toBeInTheDocument();
  });

  test('redirects to cases when authenticated', () => {
    // Mock localStorage
    Object.defineProperty(window, 'localStorage', {
      value: {
        getItem: jest.fn(() => 'test-token'),
      },
      writable: true,
    });

    renderWithProviders(<App />);
    // Should redirect to cases page
    expect(window.location.pathname).toBe('/cases');
  });
});
