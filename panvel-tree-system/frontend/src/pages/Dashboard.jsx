import { useEffect, useState } from "react";
import { api } from "../api";

// Projects GeoJSON ward polygons onto an SVG (no map library needed).
function WardMap({ geo, health }) {
  const pts = [];
  const rings = f => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates);
  geo.features.forEach(f => rings(f).forEach(p => p.forEach(r => r.forEach(c => pts.push(c)))));
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const k = Math.min(480 / (x1 - x0), 380 / (y1 - y0));
  const P = c => [10 + (c[0] - x0) * k, 10 + (y1 - c[1]) * k];
  const surv = Object.fromEntries(health.map(h => [h.ward_no, h.survival_rate_pct]));
  return (
    <>
      <svg viewBox="0 0 500 400" role="img" aria-label="Ward map coloured by survival rate" style={{ width: "100%", height: "auto", display: "block" }}>
        {geo.features.map(f => {
          const no = f.properties.ward_no, s = surv[no];
          const col = s == null ? "var(--ln)" : s >= 90 ? "var(--gr)" : s >= 80 ? "var(--am)" : "var(--lat)";
          const d = rings(f).map(p => p.map(r => "M" + r.map(c => P(c).join(",")).join("L") + "Z").join("")).join("");
          const c0 = rings(f)[0][0].map(P);
          const cx = c0.reduce((a, p) => a + p[0], 0) / c0.length, cy = c0.reduce((a, p) => a + p[1], 0) / c0.length;
          return <g key={no}><path d={d} fill={col} fillRule="evenodd" stroke="var(--sf)" strokeWidth="2"><title>{`Ward ${no}: ${s ?? "no"} % survival`}</title></path><text x={cx} y={cy} textAnchor="middle">{no}</text></g>;
        })}
      </svg>
      <div className="row sm mu"><span className="ok">■ 90% and above</span><span className="dis">■ 80–89%</span><span className="bad">■ below 80%</span></div>
    </>
  );
}

export default function Dashboard() {
  const [d, setD] = useState(null);
  const [geo, setGeo] = useState(null);
  const [err, setErr] = useState("");
  const load = () => api.dashboard().then(setD).catch(e => setErr(e.message));
  useEffect(() => { load(); api.wards().then(setGeo).catch(() => {}); }, []);

  async function approve(id) { try { await api.approve(id); load(); } catch (e) { setErr(e.message); } }
  async function exportAll() {
    try {
      const blob = await api.exportZip();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = "panvel_dashboard_reports.zip"; a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { setErr(e.message); }
  }

  if (!d) return err ? <div className="err">{err}</div> : <p className="mu">Loading…</p>;
  const t = d.health_totals, maxSp = Math.max(1, ...d.species_distribution.map(s => s.trees));
  return (
    <>
      {err && <div className="err" style={{ marginBottom: 12 }}>{err}</div>}
      <div className="card">
        <div className="stats">
          <div className="stat"><b className="ok">{t.alive}</b>Alive and healthy</div>
          <div className="stat"><b className="dis">{t.diseased}</b>Diseased</div>
          <div className="stat"><b className="dd">{t.dead}</b>Dead</div>
          <div className="stat"><b>{t.survival_rate_pct ?? "–"}%</b>Survival rate</div>
        </div>
        <p className="note" style={{ marginBottom: 0 }}>Survival = living inspected trees ÷ all inspected trees. Trees not yet inspected are left out.</p>
      </div>
      <div className="grid">
        <div className="card"><h2>Survival by ward</h2>{geo ? <WardMap geo={geo} health={d.tree_health_by_ward} /> : <p className="mu">Ward boundaries are not loaded yet.</p>}</div>
        <div>
          <div className="card"><h2>Pending applications</h2>
            {d.pending_applications.length === 0 && <span className="mu">No pending applications.</span>}
            {d.pending_applications.map(p => (
              <div key={p.application_id} className="row sp sp-item"><div><b>Application {p.application_id}</b><div className="sm mu">Applicant {p.user_id} · ward {p.ward_id ?? "–"}</div></div>
                <button className="pri" onClick={() => approve(p.application_id)}>Approve</button></div>
            ))}
          </div>
          <div className="card"><h2>Inspections due</h2>
            {d.due_inspections.length === 0 && <span className="mu">Nothing due.</span>}
            {d.due_inspections.map(i => <div key={i.tree_code} className="sp-item"><b>{i.tree_code}</b> <span className="mu">{i.species}, ward {i.ward_no}</span><div className="sm mu">{i.last_inspection ? "last inspected " + String(i.last_inspection).slice(0, 10) : "planted " + i.planted_on + ", not inspected"}</div></div>)}
          </div>
          <div className="card"><h2>Species planted</h2>
            {d.species_distribution.map(s => <div key={s.species} className="sp-item"><div className="row sp"><span>{s.species}</span><b>{s.trees}</b></div><div className="bar"><i style={{ width: (s.trees / maxSp) * 100 + "%" }} /></div></div>)}
          </div>
        </div>
      </div>
      <div className="card">
        <div className="row sp"><h2 style={{ margin: 0 }}>Ward status</h2><button onClick={exportAll}>Export CSV reports</button></div>
        <div className="tw"><table>
          <thead><tr><th>Ward</th><th>Vacant</th><th>Allotted</th><th>Planted</th><th>Alive</th><th>Diseased</th><th>Dead</th><th>Survival</th></tr></thead>
          <tbody>{d.ward_status.map(w => { const h = d.tree_health_by_ward.find(x => x.ward_no === w.ward_no) || {}; return (
            <tr key={w.ward_no}><td>{w.ward_no}</td><td>{w.vacant}</td><td>{w.allotted}</td><td>{w.planted}</td><td>{h.alive ?? 0}</td><td>{h.diseased ?? 0}</td><td>{h.dead ?? 0}</td><td>{h.survival_rate_pct ?? "–"}%</td></tr>); })}</tbody>
        </table></div>
      </div>
    </>
  );
}
