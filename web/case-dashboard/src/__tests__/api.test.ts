import { casesApi } from '../store/api/casesApi';
import { store } from '../store';

// Mock fetch
global.fetch = jest.fn();

describe('Cases API', () => {
  beforeEach(() => {
    (fetch as jest.Mock).mockClear();
  });

  test('getCases returns empty array when no cases exist', async () => {
    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => [],
    });

    const result = await store.dispatch(casesApi.endpoints.getCases.initiate());
    
    expect(result.data).toEqual([]);
    expect(fetch).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/cases',
      expect.objectContaining({
        headers: expect.objectContaining({
          'content-type': 'application/json',
        }),
      })
    );
  });

  test('getCases handles API errors', async () => {
    (fetch as jest.Mock).mockRejectedValueOnce(new Error('Network error'));

    const result = await store.dispatch(casesApi.endpoints.getCases.initiate());
    
    expect(result.error).toBeDefined();
  });

  test('createCase sends correct data', async () => {
    const newCase = {
      title: 'Test Case',
      mode: 'sandbox' as const,
      jurisdiction: 'Test Jurisdiction',
      description: 'Test description'
    };

    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: '1', ...newCase }),
    });

    await store.dispatch(casesApi.endpoints.createCase.initiate(newCase));
    
    expect(fetch).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/cases',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify(newCase),
      })
    );
  });
});
