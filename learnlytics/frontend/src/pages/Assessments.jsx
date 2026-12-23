import { useState } from "react";
import { api } from "../api";
import { Badge, Field, Loaded, useAction, useData } from "../ui";

function AssessmentForm({ course, initial, onDone }) {
  const [form, setForm] = useState(initial);
  const bank = useData(`/courses/${course.id}/questions?status=approved`);
  const action = useAction();
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const toggle = (id) => setForm({ ...form, question_ids: form.question_ids.includes(id)
    ? form.question_ids.filter((x) => x !== id) : [...form.question_ids, id] });
  const save = (e) => {
    e.preventDefault();
    action.run(async () => {
      await api(form.id ? `/assessments/${form.id}` : `/courses/${course.id}/assessments`, form.id ? "PUT" : "POST", form);
      onDone();
    });
  };
  return (
    <form className="card editing" onSubmit={save}>
      <h3>{form.id ? "Edit assessment" : "New assessment"}</h3>
      {action.notice}
      <div className="grid">
        <Field label="Title"><input required value={form.title} onChange={set("title")} /></Field>
        <Field label="Duration (minutes)"><input type="number" min="1" max="300" required value={form.duration_minutes} onChange={set("duration_minutes")} /></Field>
        <Field label="Passing %"><input type="number" min="0" max="100" required value={form.passing_percent} onChange={set("passing_percent")} /></Field>
      </div>
      <p><b>{form.question_ids.length}</b> questions selected (only approved questions are listed)</p>
      <div className="picker">
        <Loaded state={bank}>{(questions) => questions.map((q) => (
          <label className="check" key={q.id}>
            <input type="checkbox" checked={form.question_ids.includes(q.id)} onChange={() => toggle(q.id)} />
            {q.text} <span className="muted">({q.topic}, {q.difficulty})</span>
          </label>
        ))}</Loaded>
      </div>
      <div className="row">
        <button disabled={action.busy}>Save draft</button>
        <button type="button" className="secondary" onClick={onDone}>Cancel</button>
      </div>
    </form>
  );
}

const BLANK = { title: "", duration_minutes: 15, passing_percent: 50, question_ids: [] };

export default function Assessments({ course, staff }) {
  const state = useData(`/courses/${course.id}/assessments`);
  const [editing, setEditing] = useState(null);
  const action = useAction();
  const send = (path, method, body, question) => (!question || window.confirm(question)) &&
    action.run(async () => { await api(path, method, body); state.reload(); });
  const start = (a) => window.confirm(`Start "${a.title}"? You have ${a.duration_minutes} minutes and one attempt.`) &&
    action.run(async () => {
      const attempt = await api(`/assessments/${a.id}/start`, "POST");
      window.location.hash = `/attempt/${attempt.id}`;
    });
  return (
    <>
      {staff && !editing && <button onClick={() => setEditing(BLANK)}>New assessment</button>}
      {editing && <AssessmentForm key={editing.id || "new"} course={course} initial={editing}
        onDone={() => { setEditing(null); state.reload(); }} />}
      {action.notice}
      <Loaded state={state}>{(items) => (
        <>
          {!items.length && <p className="muted">No assessments yet.</p>}
          {items.map((a) => (
            <article className="card" key={a.id}>
              <h3>{a.title}</h3>
              <p className="muted">{a.question_count} questions · {a.duration_minutes} min · pass at {a.passing_percent}%
                {staff && ` · ${a.attempt_count} attempts`}</p>
              <p>
                <Badge tone={a.is_published ? "good" : "warn"}>{a.is_published ? "Published" : "Draft"}</Badge>{" "}
                {a.results_released && <Badge tone="good">Results released (closed)</Badge>}
              </p>
              {staff ? (
                <div className="row">
                  {!a.is_published && <>
                    <button onClick={() => send(`/assessments/${a.id}/publish`, "POST", { published: true })}>Publish</button>
                    <button className="secondary" onClick={() => action.run(async () => setEditing(await api(`/assessments/${a.id}`)))}>Edit</button>
                  </>}
                  {a.is_published && !a.results_released && <>
                    <button onClick={() => send(`/assessments/${a.id}/release`, "POST", {},
                      "Release results? Students will see answers and the assessment will close. This cannot be undone.")}>Release results</button>
                    {!a.attempt_count && <button className="secondary" onClick={() => send(`/assessments/${a.id}/publish`, "POST", { published: false })}>Unpublish</button>}
                  </>}
                  {!a.attempt_count && <button className="danger" onClick={() => send(`/assessments/${a.id}`, "DELETE", undefined, "Delete this assessment?")}>Delete</button>}
                </div>
              ) : (
                <div className="row">
                  {!a.attempt_id && !a.results_released && <button onClick={() => start(a)}>Start</button>}
                  {a.attempt_id && !a.submitted_at && <a className="button" href={`#/attempt/${a.attempt_id}`}>Resume</a>}
                  {a.submitted_at && <a className="button" href={`#/attempt/${a.attempt_id}`}>View result</a>}
                  {!a.attempt_id && a.results_released && <span className="muted">Closed</span>}
                </div>
              )}
            </article>
          ))}
        </>
      )}</Loaded>
    </>
  );
}
