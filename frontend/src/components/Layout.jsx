import { Fragment, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Link, Navigate, NavLink, Outlet, useLocation, useMatch, useOutletContext, useParams } from "react-router";

import { useFollow, useLoad } from "../api.js";
import { plural } from "../format.js";
import DoorPage from "../pages/DoorPage.jsx";
import { Me, useSession } from "../session.js";

export default function Layout() {
  const { pathname } = useLocation();
  const { person, first, ended, error, enter, leave } = useSession();
  const [bar, setBar] = useState(null); // where an open table puts its name and steps
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <header className="top">
        <Link to="/" className="brand">
          TrimTab
        </Link>
        <div className="open-table" ref={setBar} />
        {person && (
          <nav className="choices who" aria-label="Account">
            {person.role === "admin" && <NavLink to="/people">People</NavLink>}
            <NavLink to="/account">{person.name}</NavLink>
          </nav>
        )}
      </header>
      <main id="main">
        {person ? (
          <Me value={{ ...person, leave }}>
            {/* Another person or role starts afresh, because they see other tables. */}
            <Fragment key={person.id + person.role}>
              <Outlet context={bar} />
            </Fragment>
          </Me>
        ) : person === null ? (
          <DoorPage key={first ? "first" : "door"} first={first} ended={ended} enter={enter} />
        ) : (
          error && (
            <div className="page">
              <p className="problem">{error}</p>
            </div>
          )
        )}
      </main>
      <footer className="foot">
        <a href="https://github.com/PriorLabs/TabPFN">Built with PriorLabs-TabPFN</a>
        <span>Your tables stay on the computer that runs this app.</span>
      </footer>
    </>
  );
}

const jobOf = (body) => body?.job;

/** The name of the table and the three steps. Loads what all three steps need. */
export function TableLayout() {
  const { id } = useParams();
  const bar = useOutletContext();
  const table = useLoad(`/datasets/${id}`);
  const analysis = useFollow(`/datasets/${id}/analysis`, jobOf);
  const setUp = useMatch("/tables/:id");

  if (table.error) {
    return (
      <div className="page">
        <h1>{table.error}</h1>
        <p>
          <Link to="/">Back to the tables</Link>
        </p>
      </div>
    );
  }
  if (!table.data) return <p className="page soft">Loading the table</p>;

  const { change } = table.data;
  if (setUp && !change) return <Navigate to={`/tables/${id}/cut`} replace />;
  const started = Boolean(analysis.data?.job || analysis.data?.results);
  const step = (to, name, ready, hint) =>
    ready ? (
      <NavLink to={to} end>
        {name}
      </NavLink>
    ) : (
      <span aria-disabled="true" title={hint}>
        {name}
      </span>
    );
  return (
    <div className="page">
      {bar &&
        createPortal(
          <>
            <p>
              <strong>{table.data.name}</strong> {plural(table.data.rows, "row")}, {plural(table.data.columns.length, "column")}
            </p>
            <nav className="choices" aria-label="Steps">
              {change && step(`/tables/${id}`, "Set up", true)}
              {step(`/tables/${id}/cut`, "Result", started || !change, "Start the search first")}
              {step(`/tables/${id}/predictions`, "Predictions", Boolean(analysis.data?.results), "Ready when the search has finished")}
            </nav>
          </>,
          bar,
        )}
      <Outlet context={{ id, table: table.data, analysis: analysis.data, analysisError: analysis.error, follow: analysis.again }} />
    </div>
  );
}
