import { useState } from "react";
import { api, query } from "../api";
import { Badge, Field, Loaded, Table, useAction, useData } from "../ui";

const EMPTY = { name: "", email: "", password: "", role: "student", is_active: true };

export default function Users() {
  const [filter, setFilter] = useState({ q: "", role: "" });
  const [form, setForm] = useState(EMPTY);
  const state = useData("/users" + query(filter));
  const action = useAction();
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const save = (e) => {
    e.preventDefault();
    action.run(async () => {
      await api(form.id ? `/users/${form.id}` : "/users", form.id ? "PUT" : "POST", form);
      setForm(EMPTY); state.reload();
    }, "Saved.");
  };

  return (
    <>
      <form className="card" onSubmit={save}>
        <h3>{form.id ? "Edit user" : "Add student, instructor or admin"}</h3>
        {action.notice}
        <div className="grid">
          <Field label="Name"><input required value={form.name} onChange={set("name")} /></Field>
          <Field label="Email"><input type="email" required value={form.email} onChange={set("email")} /></Field>
          <Field label={form.id ? "New password (optional)" : "Password"}>
            <input type="password" required={!form.id} minLength={8} value={form.password} onChange={set("password")} />
          </Field>
          <Field label="Role">
            <select value={form.role} disabled={!!form.id} onChange={set("role")}>
              <option value="student">Student</option><option value="instructor">Instructor</option><option value="admin">Admin</option>
            </select>
          </Field>
        </div>
        {form.id && <label className="check"><input type="checkbox" checked={form.is_active}
          onChange={(e) => setForm({ ...form, is_active: e.target.checked })} /> Account is active</label>}
        <div className="row">
          <button disabled={action.busy}>{form.id ? "Save changes" : "Add user"}</button>
          {form.id && <button type="button" className="secondary" onClick={() => setForm(EMPTY)}>Cancel</button>}
        </div>
      </form>
      <section className="card">
        <h3>Users</h3>
        <div className="row">
          <input placeholder="Search name or email" value={filter.q} onChange={(e) => setFilter({ ...filter, q: e.target.value })} />
          <select value={filter.role} onChange={(e) => setFilter({ ...filter, role: e.target.value })}>
            <option value="">All roles</option><option value="student">Students</option><option value="instructor">Instructors</option><option value="admin">Admins</option>
          </select>
        </div>
        <Loaded state={state}>{(users) => (
          <Table rows={users} columns={[
            ["Name", (u) => u.name], ["Email", (u) => u.email], ["Role", (u) => u.role],
            ["Status", (u) => <Badge tone={u.is_active ? "good" : "bad"}>{u.is_active ? "Active" : "Inactive"}</Badge>],
            ["", (u) => <button className="secondary" onClick={() => setForm({ ...u, password: "" })}>Edit</button>],
          ]} />
        )}</Loaded>
      </section>
    </>
  );
}
