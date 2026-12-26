// Sign in, student sign-up, and one-click demo logins.
import { useState } from "react";
import { api } from "../api";
import { Field, useAction } from "../ui";

const DEMO = [["Admin", "admin@demo.test", "Admin@123"], ["Instructor", "instructor@demo.test", "Teach@123"],
  ["Student", "student@demo.test", "Student@123"]];

export default function Login({ onLogin }) {
  const [signup, setSignup] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const action = useAction();
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const send = (path, data) => action.run(async () => {
    const user = await api(path, "POST", data);
    window.location.hash = "";
    onLogin(user);
  });
  const submit = (e) => { e.preventDefault(); send(signup ? "/register" : "/login", form); };
  return (
    <main className="auth">
      <div className="intro">
        <h2>Learn smarter.<br />See your progress.</h2>
        <ul>
          <li>AI-assisted tests, approved by instructors</li>
          <li>Automatic grading and topic-wise analysis</li>
          <li>Study recommendations for weak topics</li>
        </ul>
      </div>
      <div className="card">
        <h1>Learnlytics</h1>
        <p className="muted">{signup ? "Create your student account" : "Sign in to continue"}</p>
        <form onSubmit={submit}>
          {action.notice}
          {signup && <Field label="Full name"><input required value={form.name} onChange={set("name")} /></Field>}
          <Field label="Email"><input type="email" required value={form.email} onChange={set("email")} /></Field>
          <Field label={signup ? "Password (8+ characters)" : "Password"}>
            <input type="password" required minLength={signup ? 8 : undefined} value={form.password} onChange={set("password")} />
          </Field>
          <button type="submit" disabled={action.busy}>{action.busy ? "Please wait…" : signup ? "Create account" : "Sign in"}</button>
        </form>
        <p>{signup ? "Already have an account?" : "New student?"}{" "}
          <button className="link" onClick={() => setSignup(!signup)}>{signup ? "Sign in" : "Create an account"}</button></p>
        <div className="demo">
          <p className="muted">Try a demo account:</p>
          <div className="row">
            {DEMO.map(([label, email, password]) =>
              <button key={label} className="secondary" disabled={action.busy} onClick={() => send("/login", { email, password })}>{label}</button>)}
          </div>
        </div>
      </div>
    </main>
  );
}
