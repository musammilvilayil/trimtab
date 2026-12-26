import { useState } from "react";
import { Link, useOutletContext } from "react-router";

import { api, isActive } from "../api.js";
import Comparison from "../components/Comparison.jsx";
import Overall from "../components/Overall.jsx";
import Tabs from "../components/Tabs.jsx";
import Versions, { broken, lowest } from "../components/Versions.jsx";
import Words from "../components/Words.jsx";
import { count, percent, plural, rowsLeft, save, seconds, timeLeft, versionName } from "../format.js";
import { useTitle } from "../title.js";

const capital = (text) => text[0].toUpperCase() + text.slice(1);

function Finding({ versions, chosen, limits }) {
  const [whole, best] = [versions[0], versions[chosen]];
  if (chosen === 0) {
    return (
      <>
        <h1>
          This table <mark>can&rsquo;t be cut</mark>
        </h1>
        <p className="lead">
          Even a cut to {versionName(versions[2], whole)} went too far: {broken(versions[2], lowest(versions, limits))}.
        </p>
      </>
    );
  }
  const columns = best.columns < whole.columns && `${best.columns} of ${whole.columns} columns`;
  const rows = rowsLeft(best.rows, whole.rows);
  return (
    <>
      <h1>
        {columns && <mark>{columns}</mark>}
        {columns && rows && " and "}
        {rows && <mark>{columns ? rows : capital(rows)}</mark>} are enough
      </h1>
      <p className="lead">Without the rest, TabPFN answers about as well, for mostly the same reasons, and faster.</p>
    </>
  );
}

/** The three things a cut is about, each next to what the whole table gives. */
function Facts({ versions, chosen, sizes }) {
  const [whole, again] = versions;
  const best = versions[chosen];
  const cut = chosen > 0;
  const right = (v) => Math.round(v.test.accuracy * sizes.test);
  const before = (whole.seconds + again.seconds) / 2; // the whole table was measured twice
  return (
    <dl className="facts">
      <div>
        <dt>{percent((cut ? best : again).same_reasons)}</dt>
        <dd>
          of the reasons stay the same
          <small>{cut ? `${percent(again.same_reasons)} when nothing is cut and TabPFN runs again` : "when nothing is cut and TabPFN runs again"}</small>
        </dd>
      </div>
      <div>
        <dt>
          {right(best)} of {sizes.test}
        </dt>
        <dd>
          answers are right
          {cut && <small>{right(whole)} with the whole table</small>}
        </dd>
      </div>
      <div>
        <dt>{seconds(cut ? best.seconds : before)}</dt>
        <dd>
          to explain a prediction
          {cut && <small>{seconds(before)} with the whole table</small>}
        </dd>
      </div>
    </dl>
  );
}

/** The table on paper: used columns are highlighted, the others crossed out. The bar shows how many rows are used. */
function Marked({ everything, version, allRows }) {
  return (
    <div className="marked">
      <Words names={everything} kept={version.column_names} label={`${version.columns} of ${plural(everything.length, "column")} used`} />
      <p className="rows">
        <span aria-hidden="true">
          <i style={{ width: `${(version.rows / allRows) * 100}%` }} />
        </span>
        {version.rows === allRows ? `All ${count(allRows)} rows it learns from` : `${count(version.rows)} of the ${count(allRows)} rows it learns from`}
      </p>
    </div>
  );
}

function Checked({ table, results }) {
  const { sizes, cost, computer } = results;
  const unit = computer.includes("GPU") && !computer.includes("no GPU") ? "computing" : "processor";
  return (
    <>
      <h2>How the result was checked</h2>
      <ol className="lead">
        <li>TabPFN learned from {plural(sizes.learn, "row")}.</li>
        <li>
          Every cut was judged on {count(sizes.check)} other rows. {sizes.explained} of them were explained, with {sizes.samples} SHAP samples each.
        </li>
        <li>The final scores come from {count(sizes.test)} more rows, which played no part in the cuts.</li>
      </ol>
      <p className="lead">
        The search took {seconds(cost.check)} of {unit} time.
        {cost.pays_off_after && ` It pays for itself after ${plural(cost.pays_off_after, "explained prediction")}.`}
        {sizes.unlabelled > 0 && ` ${plural(sizes.unlabelled, "row")} had no answer and were left out.`}
      </p>
      <div className="actions">
        <button type="button" className="button quiet" onClick={() => window.print()}>
          Print or save as PDF
        </button>
        <button type="button" className="button quiet" onClick={() => save(`${table.name} results.json`, JSON.stringify(results, null, 2), "application/json")}>
          Download the numbers (JSON)
        </button>
      </div>
    </>
  );
}

function Searching({ id, job, follow, change }) {
  const [stopping, setStopping] = useState(false);
  const { now, part = 0, seconds_left: left, step, versions = [], everything, limits } = job.progress;
  const explaining = step === "explaining" && now;
  const doing =
    job.state === "waiting"
      ? "Waiting for another table to finish"
      : explaining
        ? { whole: "Trying the whole table", again: "Trying the whole table once more" }[now.kind] ?? `Trying ${versionName(now, versions[0])}`
        : "Training the other models to compare with";

  async function stop() {
    setStopping(true);
    await api(`/datasets/${id}/analysis`, { method: "DELETE" }).catch(() => null);
    setStopping(false);
    follow();
  }

  return (
    <>
      <section aria-live="polite">
        <h1>Looking for the smallest table</h1>
        <p className="lead">
          {doing}. {explaining && `${timeLeft(left)}.`}
        </p>
        <progress value={explaining ? part : undefined} max="1" aria-label={doing} />
        {change && (
          <button type="button" className="button quiet" onClick={stop} disabled={stopping}>
            {stopping ? "Stopping" : "Stop"}
          </button>
        )}
      </section>
      {explaining && everything && <Marked everything={everything} version={now} allRows={versions[0]?.rows ?? now.rows} />}
      {versions.length > 0 && (
        <section>
          <h2>Tried so far</h2>
          <Versions versions={versions} limits={limits} chosen={null} everything={everything} />
        </section>
      )}
    </>
  );
}

export default function CutPage() {
  const { id, table, analysis, analysisError, follow } = useOutletContext();
  useTitle(table.name);

  if (!analysis) return <p className="soft">{analysisError ?? "Loading the result"}</p>;
  const { job, results } = analysis;
  if (isActive(job)) {
    return (
      <>
        {analysisError && <p className="problem">{analysisError}</p>}
        <Searching id={id} job={job} follow={follow} change={table.change} />
      </>
    );
  }
  if (!results) {
    return (
      <section>
        <h1>{job?.state === "failed" ? "The search didn’t finish" : job?.state === "stopped" ? "The search was stopped" : "Nothing to show yet"}</h1>
        {job?.error && <p className="problem">{job.error}</p>}
        {table.change ? (
          <Link className="button" to={`/tables/${id}`}>
            Go to set up
          </Link>
        ) : (
          <p className="lead">The result appears here after {table.mine || !table.owner ? "an admin" : table.owner} has run a search.</p>
        )}
      </section>
    );
  }

  const { versions, chosen, limits } = results;
  const everything = versions[0].column_names;
  return (
    <>
      {["failed", "stopped"].includes(job?.state) && (
        <p className="note">{job.state === "failed" ? `The last search didn’t finish: ${job.error}` : "The last search was stopped."} This is the earlier result.</p>
      )}
      <section>
        <Finding versions={versions} chosen={chosen} limits={limits} />
      </section>
      <div className="result">
        <Marked everything={everything} version={versions[chosen]} allRows={versions[0].rows} />
        <Facts versions={versions} chosen={chosen} sizes={results.sizes} />
      </div>
      <div className="actions">
        <Link className="button" to={`/tables/${id}/predictions`}>
          See the predictions
        </Link>
      </div>
      <Tabs
        label="More about this result"
        tabs={[
          { name: "What matters", content: <Overall overall={results.overall} classes={results.classes} /> },
          {
            name: "Cuts tried",
            content: (
              <>
                <h2>What happened at each cut</h2>
                <p className="lead">
                  A cut has to keep three things: the ranking, the right answers and the reasons.{" "}
                  <span className="on-screen">Click a row to see what was crossed out, and why it passed or not.</span>
                </p>
                <Versions versions={versions} limits={limits} chosen={chosen} everything={everything} />
              </>
            ),
          },
          { name: "Other models", content: <Comparison results={results} /> },
          { name: "How it was checked", content: <Checked table={table} results={results} /> },
        ]}
      />
    </>
  );
}
