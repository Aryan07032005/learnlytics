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
        <div className="hero">
          <h2>Welcome, {user.name}</h2>
          <p>{student ? "Track your progress and see what to revise next." : "See how your students are performing."}</p>
        </div>
        {student && data.summary.courses === 0 && (
          <p className="notice success">Your account is ready. Ask your admin to enrol you in a course to see materials and tests.</p>
        )}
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
                {r.materials.map((m) => (
                  <span key={m.id}>
                    <a href={`#/courses/${r.course_id}/${r.topic_id}/${m.id}`}>{m.title}</a>
                    {m.file_name && <a href={`/api/materials/${m.id}/file`}>Download file</a>}
                    {m.url && <a href={m.url} target="_blank" rel="noreferrer">Open link</a>}
                  </span>
                ))}
              </div>
            ))}
          </section>
        )}
        {student && (
          <section className="card">
            <h3>Progress over time</h3>
            {!data.progress.length ? <p className="muted">Your released test scores will appear here.</p> : (
              <div className="columns">
                {data.progress.map((r) => (
                  <a key={r.attempt_id} href={`#/attempt/${r.attempt_id}`} title={r.assessment}>
                    <b>{Math.round(r.percent)}%</b>
                    <div className="column"><div className={r.passed ? "" : "low"} style={{ height: r.percent + "%" }} /></div>
                    <span>{r.assessment}</span>
                  </a>
                ))}
              </div>
            )}
          </section>
        )}
        <section className="card">
          <h3>Topic-wise performance</h3>
          <TopicBars topics={data.topics} />
        </section>
        {!student && (
          <section className="card">
            <h3>Hardest questions</h3>
            <Table rows={data.hard_questions} empty="No submissions yet." columns={[
              ["Course", (r) => r.course], ["Question", (r) => <span className="wrap">{r.text}</span>],
              ["Correct", (r) => Math.round(r.percent) + "%"], ["Attempts", (r) => r.attempts]]} />
          </section>
        )}
        {!student && (
          <section className="card">
            <h3>Students who could use support (average below 50%)</h3>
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
