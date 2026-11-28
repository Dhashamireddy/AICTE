// All backend calls live here, so components never build URLs themselves.
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

/** An error from the backend, with a readable message and per-field messages. */
export class ApiError extends Error {
  constructor(message, status, fieldErrors = {}) {
    super(message);
    this.status = status;
    this.fieldErrors = fieldErrors; // e.g. { proposed_intake: "Input should be greater than 0" }
  }
}

function buildApiError(status, body) {
  // FastAPI validation errors (422): detail is a list like
  // [{ loc: ["body", "institution", "name"], msg: "..." }]
  if (status === 422 && Array.isArray(body?.detail)) {
    const fieldErrors = {};
    for (const item of body.detail) {
      const field = item.loc[item.loc.length - 1]; // last part of the path = the form field name
      fieldErrors[field] = item.msg;
    }
    return new ApiError("Please correct the highlighted fields.", status, fieldErrors);
  }
  // 404 / 409 errors: detail is a plain sentence
  if (typeof body?.detail === "string") {
    return new ApiError(body.detail, status);
  }
  return new ApiError(`Request failed (${status}).`, status);
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new ApiError("Could not reach the server. Is the backend running?", 0);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw buildApiError(response.status, body);
  }
  return response.json();
}

export const getHealth = () => request("/health");
export const getHandbooks = () => request("/handbooks");
export const getApplication = (id) => request(`/applications/${id}`);
export const createApplication = (payload) =>
  request("/applications", { method: "POST", body: JSON.stringify(payload) });