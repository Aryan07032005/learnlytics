// Every call to the backend goes through here.
export async function api(path, method = "GET", body) {
  const isForm = body instanceof FormData;
  const headers = { "X-Requested-With": "fetch" };
  if (body && !isForm) headers["Content-Type"] = "application/json";
  const res = await fetch("/api" + path, {
    method, headers,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && path !== "/login" && path !== "/me") window.location.reload();
    throw new Error(data.error || "Request failed");
  }
  return data;
}

export const query = (params) =>
  "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null));
