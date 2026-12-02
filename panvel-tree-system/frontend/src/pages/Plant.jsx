import { useEffect, useState } from "react";
import { api } from "../api";

const here = () => new Promise((ok, no) => {
  if (!navigator.geolocation) return no(new Error("This browser can’t share location."));
  navigator.geolocation.getCurrentPosition(p => ok(p.coords),
    () => no(new Error("Couldn’t read your location. Allow location access and try again.")),
    { enableHighAccuracy: true, timeout: 15000 });
});

// Adds the photo + location fields the backend expects.
async function photoForm(file, live) {
  const f = new FormData();
  f.append("photo", file);
  if (live) {
    const c = await here();
    f.append("lat", c.latitude); f.append("lon", c.longitude); f.append("captured_live", "true");
  }
  return f;
}

function Result({ r, onRetry }) {
  if (r.can_retry) return (
    <div><div className="err"><b>{r.friendly_error}</b><br />Your photo is saved.</div>
      <p><button className="pri" onClick={onRetry}>Retry</button></p></div>
  );
  const chip = { ALIVE_HEALTHY: ["ok", "Alive and healthy"], DISEASED: ["dis", "Diseased"], DEAD: ["dd", "Dead"] }[r.status] || ["", r.status];
  return (
    <div>
      <span className={"chip " + chip[0]}>{chip[1]}</span>
      {r.status === "DEAD" && <p>The tree is archived and removed from active counts and the map. The spot is free for replanting.</p>}
      {r.status === "ALIVE_HEALTHY" && <p className="sm mu">No disease found.</p>}
      {r.disease_name && <p><b>{r.disease_name}</b> <span className="mu">(Pl@ntNet, {Math.round(r.confidence * 100)}% confidence)</span></p>}
      {r.status === "DISEASED" && <>
        {r.cure && <><h3>Cure</h3><p>{r.cure}</p></>}
        {r.fertilizers && <><h3>Required fertilizer</h3><p>{r.fertilizers}</p></>}
        {r.advice && <>
          <h3>Advice</h3>
          <ul>
            <li><b>Cause:</b> {r.advice.cause}</li>
            {r.advice.fertilizer?.length > 0 && <li><b>Fertilizer:</b> {r.advice.fertilizer.join("; ")}</li>}
            <li><b>Treatment:</b> {r.advice.treatment_steps?.join("; ")}</li>
            <li><b>Prevention:</b> {r.advice.prevention?.join("; ")}</li>
            <li><b>Remove the tree when:</b> {r.advice.removal_criteria}</li>
          </ul>
          <div className="warn sm">AI-generated advice, confirm with a horticulture officer.</div>
        </>}
      </>}
    </div>
  );
}

function Register() {
  const [plans, setPlans] = useState([]);
  const [sp, setSp] = useState("");
  const [file, setFile] = useState(null);
  const [live, setLive] = useState(false);
  const [out, setOut] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.myPlantations().then(p => { setPlans(p); const f = p[0]?.planned.find(i => i.registered < i.count); if (f) setSp(String(f.species_id)); }).catch(e => setOut({ err: e.message })); }, []);
  const plan = plans[0];

  async function submit(e) {
    e.preventDefault(); setBusy(true); setOut(null);
    try {
      const f = await photoForm(file, live);
      f.append("plantation_id", plan.id); f.append("species_id", sp);
      const r = await api.registerTree(f);
      setOut({ ok: r });
      setPlans(await api.myPlantations());
    } catch (e2) { setOut({ err: e2.message }); }
    setBusy(false);
  }

  if (!plan) return <div className="card"><h2>Register a planted tree</h2><p className="mu">Save a tree selection first, then register each tree you plant.</p>{out?.err && <div className="err">{out.err}</div>}</div>;
  return (
    <form className="card" onSubmit={submit}>
      <h2>Register a planted tree</h2>
      <p className="mu sm" style={{ marginTop: 0 }}>One photo per tree. The photo must carry GPS and be within 20 m of your site.</p>
      <label htmlFor="sp">Species</label>
      <select id="sp" value={sp} onChange={e => setSp(e.target.value)}>
        {plan.planned.map(i => <option key={i.species_id} value={i.species_id} disabled={i.registered >= i.count}>{i.local_name} ({i.registered} of {i.count} planted)</option>)}
      </select>
      <label htmlFor="ph">Photo (JPG or PNG, up to 10 MB)</label>
      <input id="ph" type="file" accept="image/jpeg,image/png" onChange={e => setFile(e.target.files[0])} />
      <label className="row" style={{ marginTop: 10 }}><input type="checkbox" checked={live} onChange={e => setLive(e.target.checked)} /> I took this photo here, just now (use my phone’s location)</label>
      <button className="pri" style={{ marginTop: 12 }} disabled={!file || !sp || busy}>{busy ? "Checking location…" : "Register tree"}</button>
      {out?.ok && <p className="ok"><b>Registered as {out.ok.tree_code}</b><br /><span className="sm mu">{out.ok.distance_m} m from your site.</span></p>}
      {out?.err && <div className="err" style={{ marginTop: 12 }}>{out.err}</div>}
    </form>
  );
}

function Inspect() {
  const [trees, setTrees] = useState([]);
  const [id, setId] = useState("");
  const [src, setSrc] = useState("GROUND");
  const [file, setFile] = useState(null);
  const [live, setLive] = useState(false);
  const [res, setRes] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.myTrees().then(t => { setTrees(t); if (t[0]) setId(String(t[0].id)); }).catch(e => setErr(e.message)); }, []);

  const run = fn => async () => {
    setBusy(true); setErr("");
    try { setRes(await fn()); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const submit = run(async () => { const f = await photoForm(file, live); f.append("source", src); return api.inspect(id, f); });

  return (
    <div className="card">
      <h2>Inspect a tree</h2>
      <p className="mu sm" style={{ marginTop: 0 }}>Take a fresh photo 3 to 6 months after planting. Every inspection is kept in the tree’s history.</p>
      {trees.length === 0 ? <p className="mu">You have no registered trees yet.</p> : <>
        <label htmlFor="tr">Tree</label>
        <select id="tr" value={id} onChange={e => setId(e.target.value)}>{trees.map(t => <option key={t.id} value={t.id}>{t.tree_code} · {t.species}</option>)}</select>
        <label htmlFor="src">Photo type</label>
        <select id="src" value={src} onChange={e => setSrc(e.target.value)}><option value="GROUND">Close-up (best for disease detection)</option><option value="DRONE">Drone or aerial</option></select>
        <label htmlFor="ip">Photo</label>
        <input id="ip" type="file" accept="image/jpeg,image/png" onChange={e => setFile(e.target.files[0])} />
        <label className="row" style={{ marginTop: 10 }}><input type="checkbox" checked={live} onChange={e => setLive(e.target.checked)} /> I took this photo here, just now</label>
        <button className="pri" style={{ marginTop: 12 }} disabled={!file || !id || busy} onClick={submit}>{busy ? "Analysing…" : "Check tree health"}</button>
      </>}
      {err && <div className="err" style={{ marginTop: 12 }}>{err}</div>}
      {res && <div style={{ marginTop: 14 }}><Result r={res} onRetry={run(() => api.retry(res.id))} /></div>}
    </div>
  );
}

export default function Plant() {
  return <div className="grid"><Register /><Inspect /></div>;
}
