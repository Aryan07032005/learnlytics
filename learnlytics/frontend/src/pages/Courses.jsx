import { useState } from "react";
import { api, query } from "../api";
import { Field, Loaded, useAction, useData } from "../ui";

const EMPTY = { code: "", title: "", description: "", instructor_id: "" };

function CourseForm({ initial, onDone }) {
  const [form, setForm] = useState(initial);
  const instructors = useData("/users?role=instructor");
  const action = useAction();
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const save = (e) => {
    e.preventDefault();
    action.run(async () => {
      await api(form.id ? `/courses/${form.id}` : "/courses", form.id ? "PUT" : "POST", form);
      setForm(EMPTY); onDone();
    }, "Course saved.");
  };
  return (
    <form className="card" onSubmit={save}>
      <h3>{initial.id ? "Edit course" : "Add course"}</h3>
      {action.notice}
      <div className="grid">
        <Field label="Code"><input required value={form.code} onChange={set("code")} /></Field>
        <Field label="Title"><input required value={form.title} onChange={set("title")} /></Field>
        <Field label="Instructor">
          <select value={form.instructor_id || ""} onChange={set("instructor_id")}>
            <option value="">Not assigned</option>
            {instructors.data?.filter((u) => u.is_active).map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
          </select>
        </Field>
      </div>
      <Field label="Description"><textarea value={form.description} onChange={set("description")} /></Field>
      <div className="row">
        <button disabled={action.busy}>Save course</button>
        {initial.id && <button type="button" className="secondary" onClick={onDone}>Cancel</button>}
      </div>
    </form>
  );
}

export default function Courses({ user }) {
  const [q, setQ] = useState("");
  const [editing, setEditing] = useState(null);
  const state = useData("/courses" + query({ q }));
  const action = useAction();
  const admin = user.role === "admin";
  const remove = (course) => window.confirm(`Delete ${course.code} with all its materials, tests and results?`) &&
    action.run(async () => { await api(`/courses/${course.id}`, "DELETE"); state.reload(); });
  return (
    <>
      {admin && <CourseForm key={editing?.id || "new"} initial={editing || EMPTY}
        onDone={() => { setEditing(null); state.reload(); }} />}
      <h2>Courses</h2>
      {action.notice}
      <input placeholder="Search courses" value={q} onChange={(e) => setQ(e.target.value)} />
      <Loaded state={state}>{(courses) => (
        <div className="grid">
          {!courses.length && <p className="muted">No courses found.</p>}
          {courses.map((c) => (
            <article className="card" key={c.id}>
              <h3><a href={`#/courses/${c.id}`}>{c.code} · {c.title}</a></h3>
              <p>{c.description}</p>
              <p className="muted">{c.instructor || "No instructor"} · {c.students} students</p>
              {admin && <div className="row">
                <button className="secondary" onClick={() => { setEditing(c); window.scrollTo(0, 0); }}>Edit</button>
                <button className="danger" onClick={() => remove(c)}>Delete</button>
              </div>}
            </article>
          ))}
        </div>
      )}</Loaded>
    </>
  );
}
