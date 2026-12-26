import { useState } from "react";

import { useSend } from "../api.js";
import Password from "../components/Password.jsx";
import Start from "../components/Start.jsx";
import { useTitle } from "../title.js";

/** Signing in. The very first person makes the admin account here. */
export default function DoorPage({ first, ended, enter }) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const { busy, error, send } = useSend();
  useTitle(first ? "The first account" : "Sign in");

  function submit(event) {
    event.preventDefault();
    send(first ? "/first-admin" : "/sign-in", { method: "POST", json: { name, password } }, enter);
  }

  return (
    <div className="page">
      <Start>
        <form className="door" onSubmit={submit}>
          <h2>{first ? "Make the first account" : "Sign in"}</h2>
          {first && <p>It is for you, the admin. You can add the other people afterwards.</p>}
          {ended && !error && <p className="note">You were signed out. Sign in to go on.</p>}
          {error && (
            <p className="problem" role="alert">
              {error}
            </p>
          )}
          <label className="field">
            <span>{first ? "Your name" : "Name"}</span>
            <input autoComplete="username" autoCapitalize="words" maxLength={40} required autoFocus value={name} onChange={(event) => setName(event.target.value)} />
          </label>
          <Password label="Password" hint={first ? "At least 8 characters. Remember it well." : undefined} fresh={first} value={password} onChange={setPassword} />
          <button className="button" disabled={busy}>
            {first ? "Make the account" : "Sign in"}
          </button>
          {!first && <p>No account yet, or forgot the password? Ask an admin.</p>}
        </form>
      </Start>
    </div>
  );
}
