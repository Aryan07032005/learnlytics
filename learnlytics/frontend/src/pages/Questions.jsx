// Question bank: generate with AI, then review, edit, approve or reject.
import { useState } from "react";
import { api, query } from "../api";
import { Badge, Field, Loaded, useAction, useData } from "../ui";

const LEVELS = ["easy", "medium", "hard"];
const LevelSelect = (props) => <select {...props}>{LEVELS.map((l) => <option key={l}>{l}</option>)}</select>;
const TopicSelect = ({ topics, ...props }) => (
  <select required {...props}>
    <option value="" disabled>Choose a topic…</option>
    {topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
  </select>
);

function Generator({ course, onDone }) {
  const [form, setForm] = useState({ topic_id: "", difficulty: "medium", count: 5, material_id: "" });
  const materials = useData(`/courses/${course.id}/materials`);
  const action = useAction();
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const submit = (e) => {
    e.preventDefault();
    action.run(async () => {
      await api(`/courses/${course.id}/questions/generate`, "POST", { ...form, topic_id: Number(form.topic_id) });
      onDone();
    }, "Questions generated. Review them below and approve the good ones.");
  };
  return (
    <form className="card" onSubmit={submit}>
      <h3>Generate questions with AI</h3>
      {action.notice}
      <div className="grid">
        <Field label="Topic"><TopicSelect topics={course.topics} value={form.topic_id} onChange={set("topic_id")} /></Field>
        <Field label="Difficulty"><LevelSelect value={form.difficulty} onChange={set("difficulty")} /></Field>
        <Field label="How many (1–10)"><input type="number" min="1" max="10" value={form.count} onChange={set("count")} /></Field>
        <Field label="Base on material (optional)">
          <select value={form.material_id} onChange={set("material_id")}>
            <option value="">Topic only</option>
            {materials.data?.filter((m) => m.content_text).map((m) => <option key={m.id} value={m.id}>{m.title}</option>)}
          </select>
        </Field>
      </div>
      <button disabled={action.busy}>{action.busy ? "Generating… up to a minute" : "Generate"}</button>
    </form>
  );
}

function Editor({ course, question, onDone, onCancel }) {
  const [form, setForm] = useState(question);
  const action = useAction();
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const save = (e) => {
    e.preventDefault();
    action.run(async () => {
      const body = { ...form, topic_id: Number(form.topic_id) };
      await api(form.id ? `/questions/${form.id}` : `/courses/${course.id}/questions`, form.id ? "PUT" : "POST", body);
      onDone();
    });
  };
  return (
    <form className="card editing" onSubmit={save}>
      <h3>{form.id ? "Edit question" : "New question"}</h3>
      {action.notice}
      <Field label="Question"><textarea required value={form.text} onChange={set("text")} /></Field>
      <p className="muted">Select the radio button next to the correct option.</p>
      {form.options.map((option, i) => (
        <div className="row" key={i}>
          <input type="radio" name="correct" aria-label={`Option ${i + 1} is correct`}
            checked={form.correct_index === i} onChange={() => setForm({ ...form, correct_index: i })} />
          <input className="grow" required placeholder={`Option ${i + 1}`} value={option}
            onChange={(e) => setForm({ ...form, options: form.options.map((o, j) => j === i ? e.target.value : o) })} />
        </div>
      ))}
      <div className="grid">
        <Field label="Topic"><TopicSelect topics={course.topics} value={form.topic_id} onChange={set("topic_id")} /></Field>
        <Field label="Difficulty"><LevelSelect value={form.difficulty} onChange={set("difficulty")} /></Field>
      </div>
      <Field label="Explanation"><textarea value={form.explanation} onChange={set("explanation")} /></Field>
      <div className="row">
        <button disabled={action.busy}>Save question</button>
        <button type="button" className="secondary" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

const BLANK = { text: "", options: ["", "", "", ""], correct_index: 0, topic_id: "", difficulty: "medium", explanation: "" };
const TONES = { approved: "good", rejected: "bad", pending: "warn" };

export default function Questions({ course }) {
  const [filter, setFilter] = useState({ q: "", status: "", difficulty: "", topic_id: "" });
  const [editing, setEditing] = useState(null);
  const state = useData(`/courses/${course.id}/questions` + query(filter));
  const action = useAction();
  const set = (key) => (e) => setFilter({ ...filter, [key]: e.target.value });
  const review = (q, status) => action.run(async () => {
    await api(`/questions/${q.id}/review`, "POST", { status }); state.reload();
  });
  const saved = () => { setEditing(null); state.reload(); };
  return (
    <>
      <Generator course={course} onDone={state.reload} />
      <div className="row">
        <button onClick={() => setEditing(BLANK)}>Write a question</button>
        <input placeholder="Search questions" value={filter.q} onChange={set("q")} />
        <select value={filter.status} onChange={set("status")}>
          <option value="">Any status</option><option>pending</option><option>approved</option><option>rejected</option>
        </select>
        <select value={filter.difficulty} onChange={set("difficulty")}>
          <option value="">Any difficulty</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}
        </select>
        <select value={filter.topic_id} onChange={set("topic_id")}>
          <option value="">All topics</option>{course.topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select>
      </div>
      {action.notice}
      {editing && !editing.id && <Editor course={course} question={editing} onDone={saved} onCancel={() => setEditing(null)} />}
      <Loaded state={state}>{(questions) => (
        <>
          {!questions.length && <p className="muted">No questions found.</p>}
          {questions.map((q) => editing?.id === q.id
            ? <Editor key={q.id} course={course} question={editing} onDone={saved} onCancel={() => setEditing(null)} />
            : (
              <article className="card" key={q.id}>
                <p><Badge tone={TONES[q.status]}>{q.status}</Badge> <Badge>{q.topic}</Badge> <Badge>{q.difficulty}</Badge> <Badge>{q.source === "ai" ? "AI" : "Manual"}</Badge></p>
                <h4>{q.text}</h4>
                <ol type="A">{q.options.map((o, i) => <li key={i} className={i === q.correct_index ? "correct" : ""}>{o}{i === q.correct_index && " ✓"}</li>)}</ol>
                {q.explanation && <p className="muted">{q.explanation}</p>}
                {q.locked ? <p className="muted">Locked: used in a published assessment.</p> : (
                  <div className="row">
                    {q.status !== "approved" && <button disabled={action.busy} onClick={() => review(q, "approved")}>Approve</button>}
                    <button className="secondary" onClick={() => setEditing(q)}>Edit</button>
                    {q.status !== "rejected" && <button className="danger" disabled={action.busy} onClick={() => review(q, "rejected")}>Reject</button>}
                  </div>
                )}
              </article>
            ))}
        </>
      )}</Loaded>
    </>
  );
}
