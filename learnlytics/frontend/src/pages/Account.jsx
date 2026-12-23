import { useState } from "react";
import { api } from "../api";
import { Field, useAction } from "../ui";

export default function Account({ user }) {
  const [form, setForm] = useState({ current: "", new: "" });
  const action = useAction();
  const submit = (e) => {
    e.preventDefault();
    action.run(async () => { await api("/password", "POST", form); setForm({ current: "", new: "" }); }, "Password changed.");
  };
  return (
    <form className="card narrow" onSubmit={submit}>
      <h2>{user.name}</h2>
      <p className="muted">{user.email} · {user.role}</p>
      {action.notice}
      {[["current", "Current password"], ["new", "New password (8+ characters)"]].map(([key, label]) => (
        <Field key={key} label={label}>
          <input type="password" required value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
        </Field>
      ))}
      <button disabled={action.busy}>Change password</button>
    </form>
  );
}
