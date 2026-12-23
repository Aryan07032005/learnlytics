// Entry point: login state, navigation and which page to show.
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { api } from "./api";
import { useAction, Field } from "./ui";
import Dashboard from "./pages/Dashboard";
import Courses from "./pages/Courses";
import Course from "./pages/Course";
import Users from "./pages/Users";
import Results from "./pages/Results";
import Attempt from "./pages/Attempt";
import Account from "./pages/Account";

// Tiny router: the address after # decides the page, so refresh keeps your place.
function useRoute() {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const update = () => setHash(window.location.hash);
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return hash.replace(/^#\/?/, "").split("/");
}

function Login({ onLogin }) {
  const [form, setForm] = useState({ email: "", password: "" });
  const action = useAction();
  const submit = (e) => {
    e.preventDefault();
    action.run(async () => {
      const user = await api("/login", "POST", form);
      window.location.hash = "";
      onLogin(user);
    });
  };
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  return (
    <main className="login">
      <form className="card" onSubmit={submit}>
        <h1>Learnlytics</h1>
        <p className="muted">Student learning and performance analytics</p>
        {action.notice}
        <Field label="Email"><input type="email" required value={form.email} onChange={set("email")} /></Field>
        <Field label="Password"><input type="password" required value={form.password} onChange={set("password")} /></Field>
        <button disabled={action.busy}>{action.busy ? "Signing in…" : "Sign in"}</button>
      </form>
    </main>
  );
}

function App() {
  const [user, setUser] = useState(undefined); // undefined = still checking
  const [page, id] = useRoute();
  useEffect(() => { api("/me").then(setUser).catch(() => setUser(null)); }, []);
  if (user === undefined) return <p className="muted center">Loading… (a free server can take a minute to wake up)</p>;
  if (!user) return <Login onLogin={setUser} />;

  const links = [["", "Dashboard"], ["courses", "Courses"], ["results", "Results"],
    ...(user.role === "admin" ? [["users", "Users"]] : []), ["account", "Account"]];
  const logout = () => api("/logout", "POST").then(() => setUser(null));

  let view = <Dashboard user={user} />;
  if (page === "courses") view = id ? <Course key={id} id={id} user={user} /> : <Courses user={user} />;
  if (page === "results") view = <Results user={user} />;
  if (page === "users" && user.role === "admin") view = <Users />;
  if (page === "account") view = <Account user={user} />;
  if (page === "attempt") view = <Attempt key={id} id={id} user={user} />;

  return (
    <>
      <header>
        <strong>Learnlytics</strong>
        <nav>{links.map(([key, label]) =>
          <a key={label} href={"#/" + key} className={page === key ? "active" : ""}>{label}</a>)}</nav>
        <span className="who">{user.name} · {user.role}</span>
        <button className="secondary" onClick={logout}>Sign out</button>
      </header>
      <main>{view}</main>
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
