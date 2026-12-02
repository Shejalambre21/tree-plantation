import { mock } from "./mock";

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const MOCK = import.meta.env.VITE_USE_MOCK === "true";

async function http(path, { method = "GET", json, form, blob } = {}) {
  const headers = {};
  const token = localStorage.getItem("token");
  if (token) headers.Authorization = "Bearer " + token;
  if (json) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(BASE + path, { method, headers, body: json ? JSON.stringify(json) : form });
  } catch {
    throw new Error("Can’t reach the server. Check that the backend is running.");
  }
  if (res.status === 401 && token) { localStorage.clear(); location.href = "/login"; }
  if (!res.ok) {
    let msg = "Something went wrong. Try again.";
    try { const d = await res.json(); msg = Array.isArray(d.detail) ? d.detail.map(x => x.msg).join(", ") : d.detail || msg; } catch {}
    throw new Error(msg);
  }
  return blob ? res.blob() : res.json();
}

const real = {
  login: (email, password) => http("/auth/login", { method: "POST", json: { email, password } }),
  signup: b => http("/auth/signup", { method: "POST", json: b }),
  mySites: () => http("/locations/mine"),
  vacant: () => http("/locations/vacant"),
  apply: location_id => http("/applications", { method: "POST", json: { location_id } }),
  suggestions: id => http(`/locations/${id}/suggestions`),
  species: id => http(`/species/${id}`),
  savePlan: (location_id, items) => http("/plantations", { method: "POST", json: { location_id, items } }),
  myPlantations: () => http("/plantations/mine"),
  myTrees: () => http("/trees"),
  registerTree: form => http("/trees/register", { method: "POST", form }),
  inspect: (id, form) => http(`/trees/${id}/inspections`, { method: "POST", form }),
  retry: id => http(`/inspections/${id}/retry`, { method: "POST" }),
  dashboard: () => http("/dashboard"),
  wards: () => http("/wards/geojson"),
  approve: id => http(`/applications/${id}/approve`, { method: "POST" }),
  exportZip: () => http("/dashboard/export", { blob: true }),
};

export const api = MOCK ? mock : real;
