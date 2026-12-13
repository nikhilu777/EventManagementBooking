export class ApiError extends Error {
  constructor(message, status = 0, payload = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

export async function api(path, options = {}) {
  const token = sessionStorage.getItem("gather_access_token");
  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };
  if (options.body !== undefined && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(path, { ...options, headers });
  } catch {
    throw new ApiError("We could not reach the server. Check your connection and try again.", 0);
  }

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) {
      sessionStorage.removeItem("gather_access_token");
      sessionStorage.removeItem("gather_user");
    }
    const message = payload.message || payload.msg || {
      403: "You do not have permission to perform this action.",
      404: "The requested resource could not be found.",
      500: "The server encountered an unexpected problem.",
    }[response.status] || "Something went wrong. Please try again.";
    throw new ApiError(message, response.status, payload);
  }
  return payload;
}
