import { Routes, Route, Navigate, NavLink } from "react-router-dom";
import { useAuth } from "./auth";
import { MOCK } from "./api";
import Login from "./pages/Login";
import Choose from "./pages/Choose";
import Plant from "./pages/Plant";
import Dashboard from "./pages/Dashboard";

const home = u => (u.role === "CITIZEN" ? "/choose" : "/dash");

function Guard({ roles, children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to={home(user)} replace />;
  return children;
}

function Layout({ children }) {
  const { user, logout } = useAuth();
  const links = user.role === "CITIZEN"
    ? [["/choose", "Choose trees"], ["/plant", "Plant and inspect"]]
    : [["/dash", "Officer dashboard"]];
  return (
    <div className="wrap">
      <header>
        <div>
          <h1>Panvel tree plantation</h1>
          <p className="sub">{user.name} · {user.role === "CITIZEN" ? "Citizen" : "Officer"}{MOCK ? " · sample data" : ""}</p>
        </div>
        <nav>
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} className={({ isActive }) => (isActive ? "on" : "")}><button>{label}</button></NavLink>
          ))}
          <button onClick={logout}>Log out</button>
        </nav>
      </header>
      {children}
    </div>
  );
}

const Page = ({ roles, children }) => <Guard roles={roles}><Layout>{children}</Layout></Guard>;

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to={home(user)} replace /> : <Login />} />
      <Route path="/choose" element={<Page roles={["CITIZEN"]}><Choose /></Page>} />
      <Route path="/plant" element={<Page roles={["CITIZEN"]}><Plant /></Page>} />
      <Route path="/dash" element={<Page roles={["OFFICER", "ADMIN"]}><Dashboard /></Page>} />
      <Route path="*" element={<Navigate to={user ? home(user) : "/login"} replace />} />
    </Routes>
  );
}
