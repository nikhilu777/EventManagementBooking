export function getSession() {
  const rawUser = sessionStorage.getItem("gather_user");
  let user = null;
  try {
    user = rawUser ? JSON.parse(rawUser) : null;
  } catch {
    sessionStorage.removeItem("gather_user");
  }
  return {
    token: sessionStorage.getItem("gather_access_token"),
    user,
  };
}

export function saveSession(payload) {
  sessionStorage.setItem("gather_access_token", payload.access_token);
  sessionStorage.setItem("gather_user", JSON.stringify(payload.user));
}

export function clearSession() {
  sessionStorage.removeItem("gather_access_token");
  sessionStorage.removeItem("gather_user");
}

export function requireAuth(session) {
  return Boolean(session.token && session.user);
}

export function requireAdmin(session) {
  return requireAuth(session) && session.user.role === "admin";
}
