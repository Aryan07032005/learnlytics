import { useState } from "react";
import { api, query } from "../api";
import { Field, Loaded, useAction, useData } from "../ui";

function AddMaterial({ course, onAdded, reloadCourse }) {
  const [topic, setTopic] = useState("");
  const action = useAction();
  const addTopic = () => action.run(async () => {
    await api(`/courses/${course.id}/topics`, "POST", { name: topic });
    setTopic(""); reloadCourse();
  }, "Topic added.");
  const upload = (e) => {
    e.preventDefault();
    const form = e.target;
    action.run(async () => {
      await api(`/courses/${course.id}/materials`, "POST", new FormData(form));
      form.reset(); onAdded();
    }, "Material added.");
  };
  return (
    <section className="card">
      <h3>Add a topic</h3>
      {action.notice}
      <div className="row">
        <input placeholder="New topic name" value={topic} onChange={(e) => setTopic(e.target.value)} />
        <button type="button" disabled={action.busy || !topic.trim()} onClick={addTopic}>Add topic</button>
      </div>
      <h3>Add learning material</h3>
      <form onSubmit={upload}>
        <div className="grid">
          <Field label="Title"><input name="title" required /></Field>
          <Field label="Topic">
            <select name="topic_id" required defaultValue="">
              <option value="" disabled>Choose…</option>
              {course.topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </Field>
          <Field label="File (PDF, TXT, MD · max 5 MB)"><input name="file" type="file" accept=".pdf,.txt,.md" /></Field>
          <Field label="Link (optional)"><input name="url" type="url" /></Field>
        </div>
        <Field label="Notes (optional)"><textarea name="content_text" rows="4" /></Field>
        <button disabled={action.busy}>Upload material</button>
      </form>
    </section>
  );
}

export default function Materials({ course, staff, reloadCourse, topicId, materialId }) {
  const [filter, setFilter] = useState({ q: "", topic_id: topicId || "" });
  const state = useData(`/courses/${course.id}/materials` + query(filter));
  const action = useAction();
  const remove = (m) => window.confirm(`Delete "${m.title}"?`) &&
    action.run(async () => { await api(`/materials/${m.id}`, "DELETE"); state.reload(); });
  return (
    <>
      {staff && <AddMaterial course={course} onAdded={state.reload} reloadCourse={reloadCourse} />}
      <div className="row">
        <input placeholder="Search materials" value={filter.q} onChange={(e) => setFilter({ ...filter, q: e.target.value })} />
        <select value={filter.topic_id} onChange={(e) => setFilter({ ...filter, topic_id: e.target.value })}>
          <option value="">All topics</option>
          {course.topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select>
      </div>
      {action.notice}
      <Loaded state={state}>{(items) => (
        <>
          {!items.length && <p className="muted">No materials found.</p>}
          {items.map((m) => (
            <article className="card" key={m.id}>
              <h3>{m.title}</h3>
              <p className="muted">{m.topic}</p>
              {m.content_text && <details open={String(m.id) === materialId}><summary>Read notes</summary><p className="pre">{m.content_text}</p></details>}
              <div className="row">
                {m.url && <a href={m.url} target="_blank" rel="noreferrer">Open link</a>}
                {m.file_name && <a href={`/api/materials/${m.id}/file`}>Download {m.file_name}</a>}
                {staff && <button className="danger" onClick={() => remove(m)}>Delete</button>}
              </div>
            </article>
          ))}
        </>
      )}</Loaded>
    </>
  );
}
