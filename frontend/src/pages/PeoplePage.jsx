import { useId, useState } from "react";

import { useLoad, useSend } from "../api.js";
import Password from "../components/Password.jsx";
import { plural } from "../format.js";
import { ROLES, useMe } from "../session.js";
import { useTitle } from "../title.js";

function RoleChoice({ value, onChange }) {
  const group = useId();
  return (
    <fieldset>
      <legend>Role</legend>
      {Object.entries(ROLES).map(([role, { name, about }]) => (
        <label className="choice" key={role}>
          <input type="radio" name={group} checked={value === role} onChange={() => onChange(role)} />
          <span>
            <strong>{name}</strong>
            <small>{about}</small>
          </span>
        </label>
      ))}
    </fieldset>
  );
}

const Problem = ({ text }) =>
  text && (
    <p className="problem" role="alert">
      {text}
    </p>
  );

/** A new role, a new password, or goodbye. */
function Change({ person, onDone, onClose }) {
  const [role, setRole] = useState(person.role);
  const [password, setPassword] = useState("");
  const [leaving, setLeaving] = useState(false);
  const { busy, error, send } = useSend();
  const url = `/people/${person.id}`;

  function submit(event) {
    event.preventDefault();
    if (role === person.role && !password) return onClose();
    const news = [
      role !== person.role && `${person.name} is now ${role === "viewer" ? "a viewer" : role === "user" ? "a user" : "an admin"}.`,
      password && `${person.name} has a new password. Pass it on, because they have to sign in again.`,
    ];
    return send(url, { method: "PATCH", json: { role, password: password || undefined } }, () => onDone(news.filter(Boolean).join(" ")));
  }

  return (
    <form className="person-form" onSubmit={submit} aria-label={`Change ${person.name}`}>
      <Problem text={error} />
      <RoleChoice value={role} onChange={setRole} />
      <Password label="New password" hint="Leave it empty to keep the old one." fresh required={false} value={password} onChange={setPassword} />
      <div className="actions">
        <button className="button" disabled={busy}>
          Save
        </button>
        <button type="button" className="button quiet" onClick={onClose}>
          Cancel
        </button>
      </div>
      {leaving ? (
        <div className="note">
          <p>
            Remove {person.name}?{person.tables > 0 && ` Their ${plural(person.tables, "table")} will be yours.`}
          </p>
          <div className="actions">
            <button type="button" className="button danger small" disabled={busy} onClick={() => send(url, { method: "DELETE" }, () => onDone(`${person.name} is removed.`))}>
              Remove
            </button>
            <button type="button" className="button quiet small" onClick={() => setLeaving(false)}>
              Keep
            </button>
          </div>
        </div>
      ) : (
        <button type="button" className="plain link" onClick={() => setLeaving(true)}>
          Remove {person.name}
        </button>
      )}
    </form>
  );
}

function Add({ onDone }) {
  const [name, setName] = useState("");
  const [role, setRole] = useState("user");
  const [password, setPassword] = useState("");
  const { busy, error, send } = useSend();

  function submit(event) {
    event.preventDefault();
    send("/people", { method: "POST", json: { name, role, password } }, (person) => {
      setName("");
      setPassword("");
      onDone(`${person.name} is added. Tell them the name and the password, so that they can sign in.`);
    });
  }

  return (
    <form className="person-form" onSubmit={submit}>
      <h2>Add someone</h2>
      <Problem text={error} />
      <label className="field">
        <span>Name</span>
        <input autoComplete="off" autoCapitalize="words" maxLength={40} required value={name} onChange={(event) => setName(event.target.value)} />
      </label>
      <RoleChoice value={role} onChange={setRole} />
      <Password label="First password" hint="At least 8 characters. They can change it later." fresh value={password} onChange={setPassword} />
      <button className="button" disabled={busy}>
        Add
      </button>
    </form>
  );
}

export default function PeoplePage() {
  const me = useMe();
  const people = useLoad("/people");
  const [open, setOpen] = useState(null);
  const [news, setNews] = useState(null);
  useTitle("People");

  function done(text) {
    setOpen(null);
    setNews(text);
    people.reload();
  }

  if (people.error) {
    return (
      <div className="page">
        <h1>People</h1>
        <Problem text={people.error} />
      </div>
    );
  }
  return (
    <div className="page beside">
      <section>
        <h1>People</h1>
        <p className="news" role="status">
          {news && <span className="note">{news}</span>}
        </p>
        <ul className="people">
          {people.data?.map((person) => (
            <li key={person.id}>
              <span>
                <strong>{person.name}</strong>
                <small>
                  {ROLES[person.role].name}
                  {person.tables > 0 && `, ${plural(person.tables, "table")}`}
                </small>
              </span>
              {person.id === me.id ? (
                <span className="soft">This is you</span>
              ) : (
                <button type="button" className="button quiet small" aria-expanded={open === person.id} onClick={() => setOpen(open === person.id ? null : person.id)}>
                  Change<span className="hidden"> {person.name}</span>
                </button>
              )}
              {open === person.id && <Change person={person} onDone={done} onClose={() => setOpen(null)} />}
            </li>
          ))}
        </ul>
      </section>
      <Add onDone={done} />
    </div>
  );
}
