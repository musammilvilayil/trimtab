import { useEffect, useRef, useState } from "react";
import { useOutletContext } from "react-router";

import { api, useFollow, useLoad } from "../api.js";
import Reasons from "../components/Reasons.jsx";
import { count, percent, plural, save, toCsv, value } from "../format.js";
import { useTitle } from "../title.js";

const PAGE = 100;
const SOURCES = { test: "Test rows", file: "New file", typed: "Type in a row" };

const isRight = (row) => row.answer === row.actual;

/** The two columns that move the predictions most. They tell the rows in the list apart. */
function keyColumns({ columns, values }) {
  const effect = columns.map((_, c) => values.reduce((sum, row) => sum + row[c].reduce((all, v) => all + Math.abs(v), 0), 0));
  return columns
    .map((name, c) => ({ name, effect: effect[c] }))
    .sort((a, b) => b.effect - a.effect)
    .slice(0, 2)
    .map((column) => column.name);
}

function download(data, name) {
  const tested = data.rows.some((row) => "actual" in row);
  const head = [...data.columns, "Predicted", "Confidence", ...data.classes.map((c) => `Chance of ${c}`), ...(tested ? ["Right answer"] : [])];
  const body = data.rows.map((row) => [
    ...data.columns.map((c) => row.values[c]),
    row.answer,
    row.confidence.toFixed(4),
    ...row.chances,
    ...(tested ? [row.actual] : []),
  ]);
  save(`${name} predictions.csv`, toCsv([head, ...body]), "text/csv");
}

/** All predictions in short. A wrong one is corrected like in a schoolbook: crossed out, with the right answer next to it. */
function Rows({ data, keys, picked, onPick, name }) {
  const [show, setShow] = useState("all");
  const [size, setSize] = useState(PAGE);
  const tested = "actual" in data.rows[0];
  let rows = data.rows.map((row, i) => ({ ...row, i }));
  if (show === "wrong") rows = rows.filter((row) => !isRight(row));
  if (show === "unsure") rows.sort((a, b) => a.confidence - b.confidence);

  return (
    <>
      <div className="list-bar">
        <label>
          Show{" "}
          <select value={show} onChange={(event) => setShow(event.target.value)}>
            <option value="all">all, in table order</option>
            <option value="unsure">least sure first</option>
            {tested && <option value="wrong">wrong ones only</option>}
          </select>
        </label>
        <button type="button" className="button quiet small" onClick={() => download(data, name)}>
          Download CSV
        </button>
      </div>
      <div className="scroll tall">
        <table className="list predictions">
          <thead>
            <tr>
              {!tested && <th scope="col">Row</th>}
              <th scope="col">Prediction</th>
              <th scope="col">How sure</th>
              {keys.map((c) => (
                <th scope="col" key={c}>
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, size).map((row) => (
              <tr key={row.i} className={picked === row.i ? "picked" : undefined} onClick={() => onPick(row)}>
                {!tested && <td className="number">{row.i + 1}</td>}
                <th scope="row">
                  <button type="button" className="plain" aria-pressed={picked === row.i}>
                    {!tested || isRight(row) ? (
                      row.answer
                    ) : (
                      <>
                        <s>{row.answer}</s> <span className="hidden">is wrong, the right answer is</span> <span className="pen">{row.actual}</span>
                      </>
                    )}
                  </button>
                </th>
                <td className="number">{percent(row.confidence)}</td>
                {keys.map((c) => (
                  <td key={c} className={typeof row.values[c] === "number" ? "number" : undefined}>
                    {value(row.values[c])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="soft">There are none.</p>}
        {rows.length > size && (
          <button type="button" className="button quiet small" onClick={() => setSize(size + PAGE)}>
            Show more
          </button>
        )}
      </div>
    </>
  );
}

function RowForm({ fields, onSubmit }) {
  const [row, setRow] = useState(() => Object.fromEntries(fields.map((f) => [f.name, String(f.usual ?? "")])));
  const set = (name, v) => setRow({ ...row, [name]: v });
  return (
    <form
      className="row-form"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(Object.fromEntries(fields.map((f) => [f.name, row[f.name] === "" ? null : f.kind === "number" ? Number(row[f.name]) : row[f.name]])));
      }}
    >
      <div className="fields">
        {fields.map((f) => (
          <label className="field" key={f.name}>
            <span>{f.name}</span>
            {f.kind === "number" ? (
              <>
                <input type="number" step="any" value={row[f.name]} onChange={(event) => set(f.name, event.target.value)} />
                <small>
                  In the table: {value(f.low)} to {value(f.high)}
                </small>
              </>
            ) : (
              <select value={row[f.name]} onChange={(event) => set(f.name, event.target.value)}>
                {f.values.map((v) => (
                  <option key={v}>{v}</option>
                ))}
                <option value="">Not known</option>
              </select>
            )}
          </label>
        ))}
      </div>
      <button className="button">Predict and explain</button>
    </form>
  );
}

/** What the page has to say about the rows on it. */
function Finding({ source, data, columns }) {
  if (source === "typed") {
    return (
      <>
        <h1>Try your own values</h1>
        <p className="lead">
          {columns.length === 1 ? "One value is" : `These ${columns.length} values are`} all TabPFN needs after the cut. They start at typical values. Leave a field empty if you
          don&rsquo;t know it.
        </p>
      </>
    );
  }
  if (source === "file") {
    return (
      <>
        <h1>{data ? plural(data.rows.length, "new prediction") : "Predict new rows"}</h1>
        <p className="lead">{data ? "Pick one to see the reasons." : `Upload a CSV file with these columns: ${columns.join(", ")}. Other columns are ignored.`}</p>
      </>
    );
  }
  return (
    <>
      <h1>
        {data ? (
          <>
            <mark>
              {count(data.rows.filter(isRight).length)} of {count(data.rows.length)}
            </mark>{" "}
            predictions are right
          </>
        ) : (
          "Predictions"
        )}
      </h1>
      <p className="lead">These rows were kept apart from the start, so TabPFN had never seen them. Pick one to see the reasons.</p>
    </>
  );
}

export default function PredictPage() {
  const { id, table, analysis } = useOutletContext();
  const ready = Boolean(analysis?.results);
  const [source, setSource] = useState("test");
  const test = useLoad(ready ? `/datasets/${id}/test-rows` : null);
  const form = useLoad(ready ? `/datasets/${id}/form` : null);
  const [upload, setUpload] = useState({ data: null, error: null, busy: false });
  const [picked, setPicked] = useState(null); // { source, i, values, actual }
  const [ask, setAsk] = useState({ job: null, last: null, error: null });
  const explanation = useFollow(ask.job ? `/explanations/${ask.job}` : null, undefined, 700);
  const panel = useRef(null);
  const input = useRef(null);
  const turn = useRef(0);
  useTitle(`${table.name}: predictions`);

  async function explain(values, last = null) {
    const mine = ++turn.current;
    if (ask.job) api(`/explanations/${ask.job}`, { method: "DELETE" }).catch(() => null);
    setAsk({ job: null, last, error: null });
    try {
      const { id: job } = await api(`/datasets/${id}/explanations`, { method: "POST", json: { row: values } });
      if (mine === turn.current) setAsk({ job, last, error: null });
    } catch (problem) {
      if (mine === turn.current) setAsk({ job: null, last: null, error: problem.message });
    }
  }

  function pick(next) {
    setPicked(next);
    explain(next.values);
    if (window.matchMedia("(max-width: 900px)").matches) setTimeout(() => panel.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  }

  // Start with a prediction already explained, so the page shows what it is for.
  // Loading the test rows can take a while: whoever asked for something else in the meantime keeps it.
  const first = test.data?.rows[0];
  useEffect(() => {
    if (first && turn.current === 0) {
      setPicked({ source: "test", i: 0, values: first.values, actual: first.actual });
      explain(first.values);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [first]);

  async function send(file) {
    if (!file) return;
    setUpload({ data: null, error: null, busy: true });
    try {
      setUpload({ data: await api(`/datasets/${id}/predictions`, { method: "POST", file }), error: null, busy: false });
    } catch (problem) {
      setUpload({ data: null, error: problem.message, busy: false });
    }
  }

  if (!ready) return <p className="soft">Predictions are ready when the search has finished.</p>;
  const { model, overall } = analysis.results;
  const data = { test: test.data, file: upload.data }[source];
  const shown = picked?.source === source ? picked : null; // the reasons always belong to the rows on the left
  const loading = shown && !ask.error && explanation.data?.state !== "failed" && !explanation.data?.progress.reasons;

  return (
    <>
      <div className="choices" role="group" aria-label="Rows to predict">
        {Object.entries(SOURCES).map(([key, name]) => (
          <button key={key} type="button" aria-pressed={source === key} onClick={() => setSource(key)}>
            {name}
          </button>
        ))}
      </div>
      <section>
        <Finding source={source} data={data} columns={model.columns} />
        {source === "file" && (
          <>
            <button type="button" className={upload.data ? "button quiet" : "button"} disabled={upload.busy} onClick={() => input.current.click()}>
              {upload.busy ? "Predicting" : upload.data ? "Choose another file" : "Choose a file"}
            </button>
            <input ref={input} type="file" accept=".csv,.tsv,.txt,text/csv" hidden onChange={(event) => (send(event.target.files[0]), (event.target.value = ""))} />
            {upload.error && (
              <p className="problem" role="alert">
                {upload.error}
              </p>
            )}
            {upload.data?.unread > 0 && (
              <p className="note">
                {plural(upload.data.unread, "value")} didn&rsquo;t match the original table and {upload.data.unread === 1 ? "was" : "were"} treated as missing.
              </p>
            )}
          </>
        )}
        {source === "test" && test.error && <p className="problem">{test.error}</p>}
        {source === "test" && !test.data && !test.error && <p className="soft">Getting TabPFN ready. The first time takes a little longer.</p>}
        {source === "typed" && !form.data && <p className="soft">{form.error ?? "Loading the form"}</p>}
      </section>
      {(data || (source === "typed" && form.data)) && (
        <div className={source === "typed" ? "split typed" : "split"}>
          <section>
            {source === "typed" ? (
              <RowForm fields={form.data} onSubmit={(values) => pick({ source, i: 0, values })} />
            ) : (
              <Rows
                key={source}
                data={data}
                keys={keyColumns(overall)}
                picked={shown?.i ?? null}
                name={table.name}
                onPick={(row) => pick({ source, i: row.i, values: row.values, actual: row.actual })}
              />
            )}
          </section>
          <aside className={loading ? "loading" : undefined} ref={panel} aria-label="Reasons">
            {!shown ? (
              <p className="soft">{source === "typed" ? "The prediction and its reasons appear here." : "Pick a prediction to see its reasons."}</p>
            ) : ask.error ? (
              <p className="problem">{ask.error}</p>
            ) : (
              <Reasons
                job={explanation.data ?? { state: "running", progress: {} }}
                actual={shown.actual}
                last={ask.last}
                onAgain={(reasons) => explain(shown.values, reasons)}
              />
            )}
          </aside>
        </div>
      )}
    </>
  );
}
