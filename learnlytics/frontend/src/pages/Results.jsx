import { useState } from "react";
import { query } from "../api";
import { Badge, Loaded, Table, useData, formatDate } from "../ui";

export default function Results({ user }) {
  const [filter, setFilter] = useState({ q: "", course_id: "", outcome: "" });
  const courses = useData("/courses");
  const state = useData("/results" + query(filter));
  const set = (key) => (e) => setFilter({ ...filter, [key]: e.target.value });
  return (
    <section className="card">
      <h2>Results report</h2>
      <div className="row">
        <input placeholder="Search student or assessment" value={filter.q} onChange={set("q")} />
        <select value={filter.course_id} onChange={set("course_id")}>
          <option value="">All courses</option>
          {courses.data?.map((c) => <option key={c.id} value={c.id}>{c.code}</option>)}
        </select>
        <select value={filter.outcome} onChange={set("outcome")}>
          <option value="">Pass and fail</option><option value="pass">Passed</option><option value="fail">Failed</option>
        </select>
        <a className="button" href={"/api/results.csv" + query(filter)}>Download CSV</a>
        <button className="secondary" onClick={() => window.print()}>Print</button>
      </div>
      <Loaded state={state}>{(rows) => (
        <Table rows={rows} empty="No matching results." columns={[
          ...(user.role === "student" ? [] : [["Student", (r) => r.student]]),
          ["Course", (r) => r.course],
          ["Assessment", (r) => <a href={`#/attempt/${r.attempt_id}`}>{r.assessment}</a>],
          ["Score", (r) => r.score == null ? "–" : `${r.score}/${r.total}`],
          ["Percent", (r) => r.percent == null ? "–" : Math.round(r.percent) + "%"],
          ["Result", (r) => r.passed == null ? <Badge>Awaiting release</Badge>
            : <Badge tone={r.passed ? "good" : "bad"}>{r.passed ? "Pass" : "Fail"}</Badge>],
          ["Submitted", (r) => formatDate(r.submitted_at)],
        ]} />
      )}</Loaded>
    </section>
  );
}
