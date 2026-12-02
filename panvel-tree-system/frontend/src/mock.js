// Sample data with the SAME shapes as the real API, so screens work without a backend.
// Demo logins: citizen@demo.in / officer@demo.in, password Demo1234
const wait = (v, ms = 350) => new Promise(r => setTimeout(() => r(structuredClone(v)), ms));
const fail = (m, ms = 350) => new Promise((_, j) => setTimeout(() => j(new Error(m)), ms));

const SP = [
  { id: 1, n: "Amba (mango)", s: "Mangifera indica", sc: 100, r: "Matches soil type: loamy; soil pH: 6.5 inside 5.5-7.5; rainfall inside range", soil: "Loamy", sun: "Full Sun", wat: "Moderate", d: [["Anthracnose", "Copper fungicide spray before flowering"], ["Powdery mildew", "Wettable sulphur spray"]], f: "Sample: well-rotted FYM at planting; balanced NPK in two splits a year" },
  { id: 2, n: "Kadamb", s: "Neolamarckia cadamba", sc: 100, r: "Matches soil type: loamy; soil pH: 6.5 inside 6.0-7.5; rainfall inside range", soil: "Loamy", sun: "Full Sun", wat: "Moderate", d: [["Leaf spot", "Remove affected leaves; neem oil spray"]], f: "Sample: compost 5-10 kg at planting; light NPK before monsoon" },
  { id: 3, n: "Deshi Badam", s: "Terminalia catappa", sc: 92, r: "Matches soil and pH. Near-miss: temperature", soil: "Loamy/sandy", sun: "Full Sun", wat: "Moderate", d: [["Leaf spot", "Neem oil spray"]], f: "Sample: FYM plus NPK 10:10:10 once a year" },
  { id: 4, n: "Bottle Palm", s: "Hyophorbe lagenicaulis", sc: 88, r: "Matches soil and pH. Sunlight one step off", soil: "Loamy", sun: "Partial to Full Sun", wat: "Moderate", d: [["Bud rot", "Remove infected tissue; Bordeaux paste"]], f: "Sample: palm fertilizer twice a year" },
];
const sq = (i, j) => [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1], [i, j]].map(([x, y]) => [73.0 + x * 0.02, 18.9 + y * 0.02]);
const wards = { type: "FeatureCollection", features: Array.from({ length: 20 }, (_, k) => ({ type: "Feature", properties: { ward_no: k + 1 }, geometry: { type: "MultiPolygon", coordinates: [[sq(k % 5, Math.floor(k / 5))]] } })) };
let seed = 7; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
const rows = Array.from({ length: 20 }, (_, i) => ({ ward_no: i + 1, ward: "Ward " + (i + 1), vacant: Math.round(rnd() * 6), allotted: Math.round(2 + rnd() * 5), planted: Math.round(3 + rnd() * 6), alive: Math.round(20 + rnd() * 40), diseased: Math.round(rnd() * 8), dead: Math.round(rnd() * 9) }));
rows.forEach(r => { const t = r.alive + r.diseased + r.dead; r.survival_rate_pct = +((r.alive + r.diseased) / t * 100).toFixed(1); });
let pending = [{ application_id: 21, user_id: 5, location_id: 3, ward_id: 14 }, { application_id: 22, user_id: 8, location_id: 9, ward_id: 17 }];
let site = null, plan = null, trees = [], n = 14, k = 0;
const scen = ["ok", "dis", "fail", "dead"];

export const mock = {
  login: (email) => /^(citizen|officer)@demo\.in$/.test(email) ? wait({ token: "demo", role: email.startsWith("officer") ? "OFFICER" : "CITIZEN", name: email.split("@")[0] }) : fail("Use citizen@demo.in or officer@demo.in with password Demo1234"),
  signup: b => wait({ token: "demo", role: "CITIZEN", name: b.name }),
  mySites: () => wait(site ? [site] : [{ id: 1, name: "Sector 7 garden strip, Kharghar", ward_id: 14, capacity: 12, soil_ph: 6.5, soil_type: "Loamy", sunlight: "FULL", status: "ALLOTTED" }]),
  vacant: () => wait([]),
  apply: () => wait({ status: "PENDING" }),
  suggestions: () => wait({ capacity: 12, site: {}, suggestions: SP.map(s => ({ species_id: s.id, local_name: s.n, scientific_name: s.s, score: s.sc, reason: s.r })) }),
  species: id => { const s = SP.find(x => x.id === id); return wait({ id, local_name: s.n, scientific_name: s.s, soil_type: s.soil, sunlight: s.sun, water_need: s.wat, fertilizers: s.f, diseases: s.d.map(([name, cure]) => ({ name, cure })) }); },
  savePlan: (location_id, items) => { plan = { id: 1, location_id, planned: items.map(i => ({ species_id: i.species_id, local_name: SP.find(s => s.id === i.species_id).n, count: i.count, registered: 0 })) }; return wait({ plantation_id: 1, total_trees: items.reduce((a, b) => a + b.count, 0) }); },
  myPlantations: () => wait(plan ? [plan] : [{ id: 1, location_id: 1, planned: [{ species_id: 1, local_name: "Amba (mango)", count: 4, registered: 0 }, { species_id: 2, local_name: "Kadamb", count: 3, registered: 0 }] }]),
  myTrees: () => wait(trees),
  registerTree: form => {
    if (form.get("captured_live") !== "true") return fail("This photo has no GPS. Turn on location tagging, or tick “I took this photo here, just now”.");
    const code = "PNVL-TREE-" + String(++n).padStart(6, "0");
    trees.push({ id: n, tree_code: code, species: "Amba (mango)", status: "PLANTED" });
    return wait({ tree_id: n, tree_code: code, gps_source: "DEVICE", distance_m: 8.2 });
  },
  inspect: () => {
    const s = scen[k++ % 4];
    const base = { id: 100 + k, status: "ALIVE_HEALTHY", can_retry: false };
    if (s === "dis") return wait({ ...base, status: "DISEASED", disease_name: "Anthracnose", confidence: 0.74, cure: "Copper fungicide spray before flowering", fertilizers: SP[0].f, advice: { cause: "Humid weather and wet leaves.", fertilizer: ["Balanced NPK after treatment"], treatment_steps: ["Prune affected twigs", "Spray copper fungicide"], prevention: ["Keep the canopy open for airflow"], removal_criteria: "More than half the canopy affected after two treatments.", disclaimer: "AI-generated advice, confirm with a horticulture officer." } }, 900);
    if (s === "fail") return wait({ ...base, status: "ALIVE_HEALTHY", can_retry: true, friendly_error: "We couldn’t reach the plant-health service right now. Please try again." }, 900);
    if (s === "dead") return wait({ ...base, status: "DEAD" }, 900);
    return wait(base, 900);
  },
  retry: () => wait({ id: 103, status: "DISEASED", disease_name: "Leaf spot", confidence: 0.62, cure: null, fertilizers: SP[1].f, advice: null, can_retry: false }, 900),
  dashboard: () => {
    const t = { active_trees: 0, alive: 0, diseased: 0, dead: 0, not_inspected: 0 };
    rows.forEach(r => { t.alive += r.alive; t.diseased += r.diseased; t.dead += r.dead; });
    t.survival_rate_pct = +((t.alive + t.diseased) / (t.alive + t.diseased + t.dead) * 100).toFixed(1);
    return wait({ ward_status: rows, tree_health_by_ward: rows, health_totals: t, pending_applications: pending, species_distribution: SP.map((s, i) => ({ species: s.n, trees: 40 - i * 9 })), due_inspections: [{ tree_code: "PNVL-TREE-000014", species: "Amba (mango)", ward_no: 3, planted_on: "2026-07-30", last_inspection: null }] });
  },
  wards: () => wait(wards),
  approve: id => { pending = pending.filter(p => p.application_id !== id); return wait({ status: "APPROVED" }); },
  exportZip: () => wait(null).then(() => new Blob(["ward,vacant,allotted,planted\n" + rows.map(r => [r.ward_no, r.vacant, r.allotted, r.planted].join(",")).join("\n")], { type: "text/csv" })),
};
