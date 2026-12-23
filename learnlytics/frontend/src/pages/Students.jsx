import { useState } from "react";
import { api } from "../api";
import { Badge, Loaded, Table, useAction, useData } from "../ui";

export default function Students({ course, user }) {
  const state = useData(`/courses/${course.id}/students`);
  const [q, setQ] = useState("");
  const action = useAction();
  const toggle = (s) => action.run(async () => {
    await api(`/courses/${course.id}/students/${s.id}`, "PUT", { enrolled: !s.enrolled });
    state.reload();
  });
  return (
    <section className="card">
      {action.notice}
      <input placeholder="Search students" value={q} onChange={(e) => setQ(e.target.value)} />
      <Loaded state={state}>{(students) => (
        <Table rows={students.filter((s) => (s.name + s.email).toLowerCase().includes(q.toLowerCase()))} columns={[
          ["Name", (s) => s.name], ["Email", (s) => s.email],
          ["Status", (s) => <Badge tone={s.enrolled ? "good" : ""}>{s.enrolled ? "Enrolled" : "Not enrolled"}</Badge>],
          ...(user.role === "admin" ? [["", (s) =>
            <button className="secondary" disabled={action.busy} onClick={() => toggle(s)}>{s.enrolled ? "Remove" : "Enrol"}</button>]] : []),
        ]} />
      )}</Loaded>
    </section>
  );
}
