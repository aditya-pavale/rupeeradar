import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";

type Verdict = "BLOCK" | "REVIEW" | "CLEAR";
type Alert = { alert_id: number; amount: number; risk: number };
type Report = { alert_id: number; risk: number; verdict: Verdict; summary: string; citations: string[]; tools_used: string[]; guardrail_notes: string[] };
const COLOR: Record<Verdict, string> = { BLOCK: "#b00020", REVIEW: "#b36b00", CLEAR: "#1b7a3a" };

function App() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState("");
  useEffect(() => { fetch("/alerts").then(r => r.json()).then(setAlerts); }, []);
  const open = async (id: number) => {
    setBusy(true); setSaved(""); setReport(null);
    setReport(await (await fetch(`/investigate/${id}`, { method: "POST" })).json()); setBusy(false);
  };
  const decide = async (v: Verdict) => {
    if (!report) return;
    await fetch("/feedback", { method: "POST", headers: { "Content-Type": "application/json" },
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
createRoot(document.getElementById("root")!).render(<App />);
