import { Badge, Loaded, Stat, Table, TopicBars, useData, formatDate } from "../ui";

const LABELS = {
  courses: "Courses", students: "Students", instructors: "Instructors", submissions: "Submissions",
  average_percent: "Average score %", pass_rate: "Pass rate %",
};

export default function Dashboard({ user }) {
  const state = useData("/dashboard");
  const student = user.role === "student";
  return (
    <Loaded state={state}>{(data) => (
      <>
        <h2>Welcome, {user.name}</h2>
        <div className="grid">
          {Object.entries(data.summary).map(([key, value]) => <Stat key={key} label={LABELS[key]} value={value} />)}
        </div>
        {student && (
          <section className="card">
            <h3>Recommended for you</h3>
            {!data.recommendations.length && <p className="muted">No weak topics. Recommendations appear when a topic score is below 50%.</p>}
            {data.recommendations.map((r) => (
              <div className="recommend" key={r.topic_id}>
                <p>{r.message}</p>
                {r.materials.map((m) => <a key={m.id} href={`#/courses/${r.course_id}`}>{m.title}</a>)}
              </div>
            ))}
          </section>
        )}
        <section className="card">
          <h3>Topic-wise performance</h3>
          <TopicBars topics={data.topics} />
        </section>
        {!student && (
          <section className="card">
            <h3>Students needing attention (average below 50%)</h3>
            <Table rows={data.at_risk} empty="No students are below 50%." columns={[
              ["Student", (r) => r.student], ["Email", (r) => r.email], ["Average %", (r) => r.average]]} />
          </section>
        )}
        <section className="card">
          <h3>Recent results</h3>
          <Table rows={data.recent} columns={[
            ...(student ? [] : [["Student", (r) => r.student]]),
            ["Course", (r) => r.course],
            ["Assessment", (r) => <a href={`#/attempt/${r.attempt_id}`}>{r.assessment}</a>],
            ["Score", (r) => r.percent == null ? <Badge>Awaiting release</Badge>
              : <Badge tone={r.passed ? "good" : "bad"}>{r.score}/{r.total} ({Math.round(r.percent)}%)</Badge>],
            ["Submitted", (r) => formatDate(r.submitted_at)],
          ]} />
        </section>
      </>
    )}</Loaded>
  );
}
