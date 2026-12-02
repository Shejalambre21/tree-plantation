import { useState } from "react";
import { useAuth } from "../auth";
import { MOCK } from "../api";

// Same rules as the backend: phone 10-13 digits, password 8+ chars with a letter and a digit.
function check(f, signup) {
  const e = {};
  if (!/^\S+@\S+\.\S+$/.test(f.email)) e.email = "Enter a valid email address.";
  if (signup) {
    if (f.name.trim().length < 2) e.name = "Enter your full name.";
    if (!/^\+?\d{10,13}$/.test(f.phone)) e.phone = "Enter a phone number with 10 to 13 digits.";
    if (!(f.password.length >= 8 && /[A-Za-z]/.test(f.password) && /\d/.test(f.password)))
      e.password = "Use at least 8 characters with letters and digits.";
  } else if (!f.password) e.password = "Enter your password.";
  return e;
}

export default function Login() {
  const { login, signup } = useAuth();
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ name: "", email: "", phone: "", password: "" });
  const [errs, setErrs] = useState({});
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const set = k => e => setF({ ...f, [k]: e.target.value });
  const isSignup = mode === "signup";

  async function submit(e) {
    e.preventDefault();
    const v = check(f, isSignup);
    setErrs(v); setMsg("");
    if (Object.keys(v).length) return;
    setBusy(true);
    try { isSignup ? await signup(f) : await login(f.email, f.password); }
    catch (err) { setMsg(err.message); }
    setBusy(false);
  }

  const field = (k, label, type = "text") => (
    <>
      <label htmlFor={k}>{label}</label>
      <input id={k} type={type} value={f[k]} onChange={set(k)} autoComplete={k === "password" ? (isSignup ? "new-password" : "current-password") : k} />
      {errs[k] && <p className="fe">{errs[k]}</p>}
    </>
  );

  return (
    <div className="wrap login">
      <h1>Panvel tree plantation</h1>
      <p className="sub">{isSignup ? "Create your account" : "Log in to continue"}</p>
      <form className="card" onSubmit={submit} noValidate style={{ marginTop: 14 }}>
        {isSignup && field("name", "Full name")}
        {field("email", "Email", "email")}
        {isSignup && field("phone", "Phone", "tel")}
        {field("password", "Password", "password")}
        {msg && <div className="err" style={{ marginTop: 12 }}>{msg}</div>}
        <button className="pri" style={{ marginTop: 14, width: "100%" }} disabled={busy}>
          {busy ? "Please wait…" : isSignup ? "Create account" : "Log in"}
        </button>
        <p className="sm mu" style={{ marginBottom: 0 }}>
          {isSignup ? "Already registered?" : "New here?"}{" "}
          <a href="#" onClick={e => { e.preventDefault(); setMode(isSignup ? "login" : "signup"); setErrs({}); setMsg(""); }}>
            {isSignup ? "Log in" : "Create an account"}
          </a>
        </p>
      </form>
      {MOCK && <p className="note">Sample data mode. Log in as citizen@demo.in or officer@demo.in with password Demo1234.</p>}
    </div>
  );
}
