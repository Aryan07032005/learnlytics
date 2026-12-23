// Taking a test (with server-based timer) and viewing the result afterwards.
import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { Badge, Loaded, Notice, useData } from "../ui";

function Timer({ seconds, onEnd }) {
  // The server says how long is left, so refreshing cannot reset the clock.
  const [end] = useState(() => Date.now() + seconds * 1000);
  const [left, setLeft] = useState(seconds);
  const done = useRef(false);
  useEffect(() => {
    const tick = () => {
      const s = Math.max(0, Math.round((end - Date.now()) / 1000));
      setLeft(s);
      if (s === 0 && !done.current) { done.current = true; setTimeout(onEnd, 1500); }
    };
    tick();
    const id = setInterval(tick, 500);
    return () => clearInterval(id);
  }, [end, onEnd]);
  return <div className={"timer" + (left < 60 ? " low" : "")} role="timer">
    Time left: {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}
  </div>;
}

function TakeTest({ attempt, reload }) {
  const [answers, setAnswers] = useState(() =>
    Object.fromEntries(attempt.questions.map((q) => [q.id, q.selected_index])));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const queue = useRef(Promise.resolve()); // saves run one after another, in click order

  const choose = (questionId, index) => {
    setAnswers((a) => ({ ...a, [questionId]: index }));
    queue.current = queue.current.then(() =>
      api(`/attempts/${attempt.id}/answer`, "PUT", { question_id: questionId, selected_index: index })
        .then(() => setError(""))
        .catch((e) => setError(`Answer not saved: ${e.message}. Please select it again.`)));
  };
  const submit = async () => {
    const unanswered = Object.values(answers).filter((v) => v == null).length;
    if (!window.confirm(unanswered ? `${unanswered} unanswered. Submit anyway?` : "Submit your answers?")) return;
    setBusy(true);
    await queue.current;
    try { await api(`/attempts/${attempt.id}/submit`, "POST"); } catch (e) { setError(e.message); }
    setBusy(false);
    reload();
  };
  return (
    <>
      <Timer seconds={attempt.remaining_seconds} onEnd={reload} />
      <h2>{attempt.title}</h2>
      <Notice error={error} />
      {attempt.questions.map((q, n) => (
        <fieldset className="card" key={q.id}>
          <legend>Question {n + 1}</legend>
          <p><b>{q.text}</b></p>
          {q.options.map((option, i) => (
            <label className="check" key={i}>
              <input type="radio" name={`q${q.id}`} checked={answers[q.id] === i} onChange={() => choose(q.id, i)} />
              {option}
            </label>
          ))}
        </fieldset>
      ))}
      <button disabled={busy} onClick={submit}>{busy ? "Submitting…" : "Submit assessment"}</button>
    </>
  );
}

function Review({ attempt }) {
  return (
    <>
      <h2>{attempt.title}</h2>
      {attempt.score == null ? (
        <section className="card"><h3>Submitted ✓</h3>
          <p>Your score and the correct answers appear after your instructor releases the results.</p></section>
      ) : (
        <section className="card">
          <h3>{attempt.score}/{attempt.total} · {Math.round(attempt.percent)}%{" "}
            <Badge tone={attempt.passed ? "good" : "bad"}>{attempt.passed ? "Passed" : "Not passed"}</Badge></h3>
          <p className="muted">Passing mark: {attempt.passing_percent}%</p>
        </section>
      )}
      {attempt.questions?.map((q, n) => (
        <article className="card" key={q.id}>
          <p><b>{n + 1}. {q.text}</b></p>
          <ul>{q.options.map((option, i) => (
            <li key={i} className={i === q.correct_index ? "correct" : i === q.selected_index ? "wrong" : ""}>
              {option}{i === q.correct_index && " ✓ correct"}{i === q.selected_index && " (chosen)"}
            </li>
          ))}</ul>
          {q.explanation && <p className="muted">{q.explanation}</p>}
        </article>
      ))}
    </>
  );
}

export default function Attempt({ id, user }) {
  const state = useData(`/attempts/${id}`);
  return (
    <Loaded state={state}>{(attempt) =>
      !attempt.submitted && user.role === "student"
        ? <TakeTest attempt={attempt} reload={state.reload} />
        : !attempt.submitted ? <p>This attempt is still in progress.</p>
          : <Review attempt={attempt} />}
    </Loaded>
  );
}
