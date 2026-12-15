import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";

type Verdict = "BLOCK" | "REVIEW" | "CLEAR";
type Alert = { alert_id: number; amount: number; risk: number };
type Report = { alert_id: number; risk: number; verdict: Verdict; summary: string; citations: string[]; tools_used: string[]; guardrail_notes: string[] };
const COLOR: Record<Verdict, string> = { BLOCK: "#b00020", REVIEW: "#b36b00", CLEAR: "#1b7a3a" };

function Login({ onToken }: { onToken: (t: string) => void }) {
  const [user, setUser] = useState(""); const [pw, setPw] = useState(""); const [err, setErr] = useState("");
  const login = async (signup: boolean) => {
    setErr("");
    if (signup) {
      const r = await fetch("/api/signup", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username: user, password: pw }) });
      if (!r.ok && r.status !== 409) { setErr("Sign-up failed: username 3-32 letters/digits, password 8+ characters"); return; }
    }
    const r = await fetch("/api/login", { method: "POST", body: new URLSearchParams({ username: user, password: pw }) });
    if (!r.ok) { setErr("Wrong username or password"); return; }
    onToken((await r.json()).access_token);
  };
  return (
    <div style={{ maxWidth: 320, margin: "15vh auto", font: "15px system-ui", display: "grid", gap: 8 }}>
      <h2>RupeeRadar Fraud Copilot</h2>
      <input placeholder="username" value={user} onChange={e => setUser(e.target.value)} />
      <input placeholder="password" type="password" value={pw} onChange={e => setPw(e.target.value)} />
      <button onClick={() => login(false)}>Sign in</button>
      <button onClick={() => login(true)}>Create analyst account</button>
      <div style={{ color: "#b00020" }}>{err}</div>
    </div>);
}

function Copilot({ token }: { token: string }) {
  const auth = { Authorization: `Bearer ${token}` };
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState("");
  useEffect(() => { fetch("/alerts", { headers: auth }).then(r => r.json()).then(setAlerts); }, []);
  const open = async (id: number) => {
    setBusy(true); setSaved(""); setReport(null);
    setReport(await (await fetch(`/investigate/${id}`, { method: "POST", headers: auth })).json()); setBusy(false);
  };
  const decide = async (v: Verdict) => {
    if (!report) return;
    await fetch("/feedback", { method: "POST", headers: { ...auth, "Content-Type": "application/json" },
      body: JSON.stringify({ alert_id: report.alert_id, copilot_verdict: report.verdict, analyst_verdict: v }) });
    setSaved(`Saved your decision: ${v}`);
  };
  return (
    <div style={{ display: "grid", gridTemplateColumns: "300px 1fr", height: "100vh", font: "15px system-ui" }}>
      <div style={{ overflow: "auto", borderRight: "1px solid #ddd" }}>
        {alerts.map(a => <div key={a.alert_id} onClick={() => open(a.alert_id)} style={{ padding: "10px 14px", borderBottom: "1px solid #eee", cursor: "pointer" }}>
          <b>#{a.alert_id}</b> ₹{a.amount.toFixed(0)} · risk {a.risk}</div>)}
      </div>
      <div style={{ padding: 24, overflow: "auto" }}>
        {busy && "Investigating…"}
        {!busy && !report && "Select an alert to investigate."}
        {report && <>
          <h2>Alert #{report.alert_id} · model risk {report.risk}</h2>
          <div style={{ fontSize: 28, fontWeight: 700, color: COLOR[report.verdict] }}>{report.verdict}</div>
          <p>{report.summary}</p>
          <p><b>Citations:</b> {report.citations.join(", ") || "none"} · <b>Tools:</b> {report.tools_used.join(", ")}</p>
          {report.guardrail_notes.map(n => <div key={n} style={{ background: "#fff4e5", padding: "8px 12px", borderRadius: 6, margin: "6px 0" }}>{n}</div>)}
          <p>Your decision (the copilot only recommends):</p>
          {(["BLOCK", "REVIEW", "CLEAR"] as Verdict[]).map(v => <button key={v} onClick={() => decide(v)} style={{ padding: "8px 14px", marginRight: 6 }}>{v}</button>)}
          <p>{saved}</p>
        </>}
      </div>
    </div>);
}
function App() {
  const [token, setToken] = useState("");  // kept in memory only, never in localStorage
  return token ? <Copilot token={token} /> : <Login onToken={setToken} />;
}
createRoot(document.getElementById("root")!).render(<App />);
