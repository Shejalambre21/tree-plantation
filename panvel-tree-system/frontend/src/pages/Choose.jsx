import { useEffect, useState } from "react";
import { api } from "../api";

export default function Choose() {
  const [site, setSite] = useState(undefined);   // undefined = loading, null = none allotted
  const [vacant, setVacant] = useState([]);
  const [sug, setSug] = useState([]);
  const [cap, setCap] = useState(0);
  const [cnt, setCnt] = useState({});
  const [open, setOpen] = useState(null);
  const [det, setDet] = useState(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    api.mySites().then(async s => {
      if (!s.length) { setSite(null); setVacant(await api.vacant()); return; }
      setSite(s[0]);
      const r = await api.suggestions(s[0].id);
      setSug(r.suggestions); setCap(r.capacity);
      if (r.suggestions[0]) setOpen(r.suggestions[0].species_id);
    }).catch(e => setErr(e.message));
  }, []);
  useEffect(() => { if (open) api.species(open).then(setDet).catch(() => setDet(null)); }, [open]);

  const used = Object.values(cnt).reduce((a, b) => a + b, 0);
  const bump = (id, d) => { setMsg(""); setCnt(c => ({ ...c, [id]: Math.max(0, (c[id] || 0) + d) })); };

  async function save() {
    setErr("");
    try {
      const items = Object.entries(cnt).filter(([, n]) => n > 0).map(([id, count]) => ({ species_id: +id, count }));
      await api.savePlan(site.id, items);
      setMsg("Selection saved. You can now register your planted trees.");
    } catch (e) { setErr(e.message); }
  }
  async function apply(id) {
    try { await api.apply(id); setMsg("Application sent. You’ll get a notification when it’s decided."); }
    catch (e) { setErr(e.message); }
  }

  if (site === undefined) return err ? <div className="err">{err}</div> : <p className="mu">Loading…</p>;
  if (site === null) return (
    <div className="card">
      <h2>You don’t have a site yet</h2>
      <p className="mu">Apply for one of the vacant locations. An officer will review your application.</p>
      {vacant.length === 0 && <p>No vacant locations right now. Check back later.</p>}
      {vacant.map(v => (
        <div key={v.id} className="row sp sp-item"><div><b>{v.name}</b><div className="sm mu">Ward {v.ward_id} · room for {v.capacity} trees</div></div>
          <button className="pri" onClick={() => apply(v.id)}>Apply</button></div>
      ))}
      {msg && <p className="ok">{msg}</p>}{err && <div className="err">{err}</div>}
    </div>
  );

  return (
    <div className="grid">
      <div>
        <div className="card">
          <h2>Your allotted site</h2>
          <div className="row sp"><div><b>{site.name}</b><div className="mu sm">Ward {site.ward_id} · {site.soil_type} · pH {site.soil_ph} · {site.sunlight === "FULL" ? "full sun" : "partial shade"}</div></div><span className="chip ok">Allotted</span></div>
          <div className="sm" style={{ margin: "10px 0 4px" }}>{used} of {cap} trees planned</div>
          <div className="bar"><i style={{ width: Math.min(100, (used / cap) * 100) + "%" }} /></div>
          {used > cap && <p className="bad">That is more than the site can hold. Remove {used - cap} trees.</p>}
        </div>
        <div className="card">
          <h2>Suggested trees</h2>
          <p className="mu sm" style={{ marginTop: 0 }}>Ranked by a rule-based score out of 100. Select a tree to see its details.</p>
          {sug.length === 0 && <p>No species match this site well enough.</p>}
          {sug.map(x => (
            <div key={x.species_id} className={"sp-item " + (open === x.species_id ? "sel" : "")}>
              <div className="row sp">
                <button style={{ border: 0, background: "none", padding: 0, fontWeight: 600, textAlign: "left" }} onClick={() => setOpen(x.species_id)}>{x.local_name}</button>
                <div className="row">
                  <button aria-label={"Fewer " + x.local_name} onClick={() => bump(x.species_id, -1)}>−</button>
                  <b>{cnt[x.species_id] || 0}</b>
                  <button aria-label={"More " + x.local_name} onClick={() => bump(x.species_id, 1)}>+</button>
                </div>
              </div>
              <div className="row" style={{ marginTop: 4 }}><div className="bar" style={{ flex: 1 }}><i style={{ width: x.score + "%" }} /></div><span className="sm">{x.score}</span></div>
            </div>
          ))}
          <div className="row" style={{ marginTop: 12 }}>
            <button className="pri" disabled={!used || used > cap} onClick={save}>Save selection</button>
            <span className="sm ok">{msg}</span>
          </div>
          {err && <div className="err" style={{ marginTop: 10 }}>{err}</div>}
        </div>
      </div>
      <div className="card">
        {!det ? <p className="mu">Select a tree to see its details.</p> : (
          <>
            <h2>{det.local_name}</h2><div className="mu sm">{det.scientific_name}</div>
            <p>{sug.find(s => s.species_id === open)?.reason}</p>
            <table><tbody>
              <tr><td>Soil</td><td>{det.soil_type}</td></tr>
              <tr><td>Sunlight</td><td>{det.sunlight}</td></tr>
              <tr><td>Water need</td><td>{det.water_need}</td></tr>
            </tbody></table>
            <h3 style={{ marginTop: 12 }}>Common diseases and cures</h3>
            <ul>{det.diseases.map(d => <li key={d.name}><b>{d.name}</b>: {d.cure}</li>)}</ul>
            <h3>Fertilizer</h3><p>{det.fertilizers}</p>
          </>
        )}
      </div>
    </div>
  );
}
