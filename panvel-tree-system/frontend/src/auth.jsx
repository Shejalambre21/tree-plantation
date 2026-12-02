import { createContext, useContext, useState } from "react";
import { api } from "./api";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem("user") || "null"));
  const save = (r, fallbackName) => {
    localStorage.setItem("token", r.token);
    const u = { role: r.role, name: r.name || fallbackName };
    localStorage.setItem("user", JSON.stringify(u));
    setUser(u);
    return u;
  };
  const login = async (email, password) => save(await api.login(email, password));
  const signup = async body => save(await api.signup(body), body.name);
  const logout = () => { localStorage.clear(); setUser(null); };
  return <Ctx.Provider value={{ user, login, signup, logout }}>{children}</Ctx.Provider>;
}
