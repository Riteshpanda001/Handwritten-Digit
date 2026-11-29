const RAW_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
export const BASE_URL = RAW_BASE_URL.replace(/\/+$/, '');

/**
 * Derives the interactive Swagger documentation URL from the API base URL.
 * E.g., 'https://backend.onrender.com/api/v1' -> 'https://backend.onrender.com/docs'
 */
export function getDocsUrl() {
  const rootUrl = BASE_URL.replace(/\/api(\/v\d+)?\/?$/i, '');
  return `${rootUrl}/docs`;
}

export async function request(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint}`;
  const headers = {
    ...(options.headers || {})
  };

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), options.timeout || 15000);

  try {
    const response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      let errorMsg = `Server error (${response.status})`;
      try {
        const errorData = await response.json();
        if (errorData.detail) {
          errorMsg = typeof errorData.detail === 'string' ? errorData.detail : JSON.stringify(errorData.detail);
        }
      } catch {
        // failed parsing json error response
      }
      const error = new Error(errorMsg);
      error.status = response.status;
      throw error;
    }

    // If 204 No Content
    if (response.status === 204) {
      return null;
    }

    return await response.json();
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === 'AbortError') {
      throw new Error('Request timed out. Please check your backend connection.', { cause: error });
    }
    throw error;
  }
}
