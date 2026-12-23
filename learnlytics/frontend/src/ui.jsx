// Small reusable building blocks shared by every page.
import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

// Load data from the API; call reload() after changing something.
export function useData(path) {
  const [state, setState] = useState({ data: null, error: "" });
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let current = true; // ignore answers that arrive after the user moved on
    api(path)
      .then((data) => current && setState({ data, error: "" }))
      .catch((e) => current && setState({ data: null, error: e.message }));
    return () => { current = false; };
  }, [path, version]);
  return { ...state, reload: useCallback(() => setVersion((v) => v + 1), []) };
}

// Run a save/delete action: disables buttons while busy and shows errors.
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const run = async (work, success = "") => {
    setBusy(true); setError(""); setMessage("");
    try { await work(); setMessage(success); return true; }
    catch (e) { setError(e.message); return false; }
    finally { setBusy(false); }
  };
  return { busy, run, notice: <Notice error={error} message={message} /> };
}

export const Notice = ({ error, message }) =>
  error ? <p className="notice error" role="alert">{error}</p>
    : message ? <p className="notice success" role="status">{message}</p> : null;

export function Loaded({ state, children }) {
  if (state.error) return <Notice error={state.error} />;
  if (!state.data) return <p className="muted">Loading…</p>;
  return children(state.data);
}

export function Table({ columns, rows, empty = "Nothing to show yet." }) {
  if (!rows.length) return <p className="muted">{empty}</p>;
  return (
    <div className="scroll">
      <table>
        <thead><tr>{columns.map(([title]) => <th key={title}>{title}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id ?? row.attempt_id ?? i}>
              {columns.map(([title, render]) => <td key={title}>{render(row)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export const Field = ({ label, children }) => <label className="field"><span>{label}</span>{children}</label>;

export const Stat = ({ label, value }) => (
  <div className="card stat"><strong>{value ?? "–"}</strong><span>{label}</span></div>
);

export const Badge = ({ tone = "", children }) => <span className={"badge " + tone}>{children}</span>;

export const TopicBars = ({ topics }) =>
  !topics.length ? <p className="muted">No results yet.</p> : (
    <ul className="bars">
      {topics.map((t) => (
        <li key={t.topic_id}>
          <span>{t.course} · {t.topic}</span>
          <div className="bar"><div className={t.percent < 50 ? "low" : ""} style={{ width: t.percent + "%" }} /></div>
          <b>{Math.round(t.percent)}%</b>
        </li>
      ))}
    </ul>
  );

export const formatDate = (iso) => new Date(iso).toLocaleString();
