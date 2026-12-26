import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router";

import { api, useLoad, useSend } from "../api.js";
import Icon from "../components/Icon.jsx";
import Sharing from "../components/Sharing.jsx";
import Start from "../components/Start.jsx";
import { count, plural, rowsLeft, when } from "../format.js";
import { useMe } from "../session.js";
import { useTitle } from "../title.js";

/** A table in small: one bar for each column, as tall as the rows that are needed. */
function Shape({ table }) {
  const [all, kept] = table.result?.columns ?? [table.columns - 1, 0];
  const share = table.result ? table.result.rows[1] / table.result.rows[0] : 0;
  return (
    <svg className="shape" viewBox={`0 0 ${all * 5} 30`} width={Math.min(all * 5, 110)} height="30" preserveAspectRatio="none" aria-hidden="true">
      {Array.from({ length: all }, (_, i) => (
        <g key={i} transform={`translate(${i * 5})`}>
          <rect width="3.5" height="30" />
          {i < kept && <rect className="needed" width="3.5" height={30 * share} />}
        </g>
      ))}
    </svg>
  );
}

function found(table) {
  if (table.running) return "Searching now";
  if (!table.result) return "Not searched yet";
  const [all, kept] = table.result.columns;
  const rows = rowsLeft(table.result.rows[1], table.result.rows[0]);
  if (all === kept) return rows ? `All columns, ${rows}` : "Everything is needed";
  return `${kept} of ${all} columns${rows ? `, ${rows}` : ""}`;
}

function sharedWith(names) {
  if (names.length > 2) return `Shared with ${names.length} viewers`;
  return names.length ? `Shared with ${names.join(" and ")}` : null;
}

/** One table in the list. Those who may change it can also share or delete it. */
function TableRow({ table, onChange }) {
  const [open, setOpen] = useState(null); // "sharing" or "leaving"
  const { busy, error, send } = useSend();
  const shared = sharedWith(table.shared);
  return (
    <li>
      <Link to={`/tables/${table.id}${table.result || table.running || !table.change ? "/cut" : ""}`}>
        <Shape table={table} />
        <span>
          <strong>{table.name}</strong>
          <small>
            {count(table.rows)} rows, {plural(table.columns, "column")}
          </small>
        </span>
        <span>
          {found(table)}
          <small>
            {when(table.added)}
            {table.owner && !table.mine && `, by ${table.owner}`}
          </small>
          {shared && <small>{shared}</small>}
        </span>
      </Link>
      {table.change && open !== "leaving" && (
        <>
          <button type="button" className="plain link" aria-expanded={open === "sharing"} onClick={() => setOpen(open ? null : "sharing")}>
            Share<span className="hidden"> {table.name}</span>
          </button>
          <button type="button" className="icon-button" aria-label={`Delete ${table.name}`} title="Delete" onClick={() => setOpen("leaving")}>
            <Icon name="bin" />
          </button>
        </>
      )}
      {open === "leaving" && (
        <span className="sure">
          <button type="button" className="button danger" disabled={busy} onClick={() => send(`/datasets/${table.id}`, { method: "DELETE" }, onChange)}>
            Delete
          </button>
          <button type="button" className="button quiet" onClick={() => setOpen(null)}>
            Keep
          </button>
        </span>
      )}
      {open === "sharing" && <Sharing table={table} onChange={onChange} />}
      {error && (
        <p className="problem" role="alert">
          {error}
        </p>
      )}
    </li>
  );
}

function Tables({ tables }) {
  return (
    <ul className="tables">
      {tables.data.map((table) => (
        <TableRow key={table.id} table={table} onChange={tables.reload} />
      ))}
    </ul>
  );
}

/** Viewers only see what others have shared with them. */
function ViewersHome({ tables }) {
  return (
    <div className="page">
      <section>
        <h1>Tables shared with you</h1>
        {tables.error && <p className="problem">{tables.error}</p>}
        {tables.data?.length === 0 && <p className="lead">There are none yet. Whoever added a table can share it with you, with the Share button next to it.</p>}
        {tables.data?.length > 0 && <Tables tables={tables} />}
      </section>
    </div>
  );
}

/** Where admins and users add a table. */
function MakersHome({ tables, admin }) {
  const go = useNavigate();
  const input = useRef(null);
  const examples = useLoad("/examples");
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null); // { about: "file" or the id of an example, text }
  const [over, setOver] = useState(false);

  async function add(what, request) {
    setBusy(what);
    setError(null);
    try {
      go(`/tables/${(await request()).id}`);
    } catch (problem) {
      setError({ about: what, text: problem.message });
      setBusy(null);
    }
  }
  const upload = (file) => file && add("file", () => api("/datasets", { method: "POST", file }));

  return (
    <div className="page">
      <Start
        over={over}
        onDragOver={(event) => {
          event.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(event) => {
          event.preventDefault();
          setOver(false);
          if (busy === null) upload(event.dataTransfer.files[0]);
        }}
      >
        <div>
          <h2>Drop a CSV file here</h2>
          <button type="button" className="button" disabled={busy !== null} onClick={() => input.current.click()}>
            {busy === "file" ? "Reading the file" : "Choose a file"}
          </button>
          <input ref={input} type="file" accept=".csv,.tsv,.txt,text/csv" hidden onChange={(event) => (upload(event.target.files[0]), (event.target.value = ""))} />
          {error?.about === "file" && (
            <p className="problem" role="alert">
              {error.text}
            </p>
          )}
          <p>At least 60 rows, with the column names in the first line. In Excel, use Save As and choose CSV.</p>
        </div>
      </Start>

      {error && error.about !== "file" && (
        <p className="problem" role="alert">
          {error.text}
        </p>
      )}

      <section>
        <h2>Or try an example</h2>
        {examples.error && <p className="problem">{examples.error}</p>}
        <ul className="examples">
          {examples.data?.map((example) => (
            <li key={example.id}>
              <button type="button" disabled={busy !== null} onClick={() => add(example.id, () => api(`/examples/${example.id}`, { method: "POST" }))}>
                <strong>{example.name}</strong>
                <span>{busy === example.id ? "Opening" : example.question}</span>
                <small>{example.about}</small>
              </button>
            </li>
          ))}
        </ul>
      </section>

      {tables.data?.length > 0 && (
        <section>
          <h2>{admin ? "All tables" : "Your tables"}</h2>
          <Tables tables={tables} />
        </section>
      )}
    </div>
  );
}

export default function HomePage() {
  const { role } = useMe();
  const tables = useLoad("/datasets");
  useTitle();
  return role === "viewer" ? <ViewersHome tables={tables} /> : <MakersHome tables={tables} admin={role === "admin"} />;
}
