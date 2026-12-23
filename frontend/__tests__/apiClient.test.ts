/// <reference types="jest" />
jest.mock('../src/services/supabase', () => ({
  supabase: { auth: { getSession: jest.fn() } },
}));

import { ApiError, parseApiResponse } from '../src/services/apiClient';

describe('apiClient helpers', () => {
  it('parses valid JSON response cleanly', async () => {
    const fakeResponse = {
      ok: true,
      status: 200,
      text: async () => JSON.stringify({ status: 'ok', count: 3 }),
    } as unknown as Response;

    const data = await parseApiResponse<{ status: string; count: number }>(fakeResponse);
    expect(data).toEqual({ status: 'ok', count: 3 });
  });

  it('throws ApiError with backend detail message on non-OK status', async () => {
    const fakeResponse = {
      ok: false,
      status: 403,
      text: async () => JSON.stringify({ detail: 'Not authorized to access this resource.' }),
    } as unknown as Response;

    await expect(parseApiResponse(fakeResponse)).rejects.toThrow(ApiError);
    await expect(parseApiResponse(fakeResponse)).rejects.toThrow(
      'Not authorized to access this resource.',
    );
  });
});
