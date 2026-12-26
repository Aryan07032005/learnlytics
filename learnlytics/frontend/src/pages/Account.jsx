// Profile, my courses and password.
import { useState } from "react";
import { api } from "../api";
import { Badge, Field, Loaded, useAction, useData } from "../ui";

export default function Account({ user, onChange }) {
  const profile = useData("/account");
  const courses = useData("/courses");
  const [name, setName] = useState(user.name);
  const [form, setForm] = useState({ current: "", new: "" });
  const details = useAction();
  const password = useAction();

  const saveName = (e) => {
    e.preventDefault();
    details.run(async () => onChange(await api("/account", "PUT", { name })), "Profile updated.");
  };
  const savePassword = (e) => {
    e.preventDefault();
    password.run(async () => { await api("/password", "POST", form); setForm({ current: "", new: "" }); }, "Password changed.");
  };

  return (
    <>
      <section className="card row">
        <div className="avatar">{user.name.charAt(0).toUpperCase()}</div>
        <div>
          <h2>{user.name}</h2>
          <p className="muted">{user.email} · <Badge>{user.role}</Badge></p>
          <Loaded state={profile}>{(p) => <p className="muted">Member since {new Date(p.created_at).toLocaleDateString()}</p>}</Loaded>
        </div>
      </section>
      <section className="card">
        <h3>{user.role === "student" ? "My courses" : user.role === "instructor" ? "Courses I teach" : "All courses"}</h3>
        <Loaded state={courses}>{(list) => !list.length ? <p className="muted">No courses yet.</p> : (
          <ul>{list.map((c) => <li key={c.id}><a href={`#/courses/${c.id}`}>{c.code} · {c.title}</a></li>)}</ul>
        )}</Loaded>
      </section>
      <div className="grid">
        <form className="card" onSubmit={saveName}>
          <h3>Edit profile</h3>
          {details.notice}
          <Field label="Full name"><input required value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <button disabled={details.busy}>Save</button>
        </form>
        <form className="card" onSubmit={savePassword}>
          <h3>Change password</h3>
          {password.notice}
          {[["current", "Current password"], ["new", "New password (8+ characters)"]].map(([key, label]) => (
            <Field key={key} label={label}>
              <input type="password" required value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
            </Field>
          ))}
          <button disabled={password.busy}>Change password</button>
        </form>
      </div>
    </>
  );
}
