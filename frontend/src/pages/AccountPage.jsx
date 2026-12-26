import { useState } from "react";

import { useSend } from "../api.js";
import Password from "../components/Password.jsx";
import { ROLES, useMe } from "../session.js";
import { useTitle } from "../title.js";

export default function AccountPage() {
  const me = useMe();
  const [old, setOld] = useState("");
  const [fresh, setFresh] = useState("");
  const [done, setDone] = useState(false);
  const { busy, error, send } = useSend();
  const goodbye = useSend();
  useTitle("Your account");

  function submit(event) {
    event.preventDefault();
    setDone(false);
    send("/me/password", { method: "PUT", json: { old, new: fresh } }, () => {
      setOld("");
      setFresh("");
      setDone(true);
    });
  }

  return (
    <div className="page">
      <section>
        <h1>{me.name}</h1>
        <p className="lead">{ROLES[me.role].you}</p>
        {goodbye.error && (
          <p className="problem" role="alert">
            {goodbye.error}
          </p>
        )}
        <button type="button" className="button" disabled={goodbye.busy} onClick={() => goodbye.send("/sign-out", { method: "POST" }, me.leave)}>
          Sign out
        </button>
      </section>
      <form className="person-form" onSubmit={submit}>
        <h2>Change your password</h2>
        {error && (
          <p className="problem" role="alert">
            {error}
          </p>
        )}
        {done && (
          <p className="note" role="status">
            Your password is changed. If you were signed in somewhere else, you are signed out there.
          </p>
        )}
        <Password label="Password you have now" value={old} onChange={setOld} />
        <Password label="New password" hint="At least 8 characters." fresh value={fresh} onChange={setFresh} />
        <button className="button quiet" disabled={busy}>
          Change the password
        </button>
      </form>
    </div>
  );
}
