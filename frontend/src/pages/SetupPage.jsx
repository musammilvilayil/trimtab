import { useState } from "react";
import { useNavigate, useOutletContext } from "react-router";

import { api, isActive, useLoad } from "../api.js";
import { useTip } from "../components/Tip.jsx";
import { Word } from "../components/Words.jsx";
import { count, percent, plural, value } from "../format.js";
import { useTitle } from "../title.js";

const EFFORTS = {
  quick: { name: "Quick look", about: "Checks 8 predictions. A few minutes on a laptop." },
  standard: { name: "Standard", about: "Checks 16 predictions with twice the samples. Several times slower." },
  thorough: { name: "Thorough", about: "Checks 40 predictions, for results you want to publish. Needs a GPU." },
};

/** The browser can only point at a wrong value when it can be seen. */
const reveal = (event) => (event.currentTarget.closest("details").open = true);

const small = (text) => text[0].toLowerCase() + text.slice(1);
const missing = (column, rows) => (column.missing ? `${percent(column.missing / rows)} missing` : "nothing missing");

/** What is in a column: a small histogram for numbers, the most common values for text. */
function Values({ column, about = () => null }) {
  if (column.kind === "number") {
    const most = Math.max(...column.counts, 1);
    const width = (column.high - column.low) / column.counts.length;
    return (
      <span className="bars">
        {column.counts.map((n, i) => (
          <span key={i} {...about(`${value(column.low + i * width)} to ${value(column.low + (i + 1) * width)}: ${plural(n, "row")}`)}>
            <i style={{ height: `${(n / most) * 100}%` }} />
          </span>
        ))}
      </span>
    );
  }
  return (
    <span className="common">
      {column.values
        .slice(0, 3)
        .map(([name]) => name)
        .join(", ")}
      {column.distinct > 3 && ` and ${column.distinct - 3} more`}
    </span>
  );
}

export default function SetupPage() {
  const { id, table, analysis, follow } = useOutletContext();
  const go = useNavigate();
  const earlier = analysis?.results?.settings;
  const computer = useLoad("/computer").data;
  const words = useTip();
  const bars = useTip();
  const [target, setTarget] = useState(earlier?.target ?? table.target ?? "");
  const [used, setUsed] = useState(() => new Set(earlier?.columns ?? table.columns.filter((c) => c.use).map((c) => c.name)));
  const [effort, setEffort] = useState(earlier?.effort ?? "quick");
  const [limits, setLimits] = useState({
    auc: earlier?.auc ?? 0.01,
    f1: earlier?.f1 ?? 0.03,
    reasons: Math.round((earlier?.reasons ?? 0.1) * 100),
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  useTitle(table.name);

  const running = isActive(analysis?.job);
  const answers = table.columns.find((c) => c.name === target);
  const others = table.columns.filter((c) => c.name !== target);
  const chosen = others.filter((c) => used.has(c.name));
  const doubtful = others.filter((c) => c.note && !used.has(c.name));
  const learning = Math.round(table.rows * 0.6);

  function toggle(name) {
    const next = new Set(used);
    if (!next.delete(name)) next.add(name);
    setUsed(next);
  }

  async function start(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api(`/datasets/${id}/analysis`, {
        method: "POST",
        json: {
          target,
          columns: chosen.map((c) => c.name),
          effort,
          auc: Number(limits.auc),
          f1: Number(limits.f1),
          reasons: Number(limits.reasons) / 100,
        },
      });
      follow();
      go(`/tables/${id}/cut`);
    } catch (problem) {
      setError(problem.message);
      setBusy(false);
    }
  }

  const limit = (key, text, max, unit) => (
    <label className="limit-field">
      <span>{text}</span>
      <input
        type="number"
        min="0"
        max={max}
        step="any"
        value={limits[key]}
        onChange={(event) => setLimits({ ...limits, [key]: event.target.value })}
        onInvalid={reveal}
        required
      />
      <span>{unit}</span>
    </label>
  );

  return (
    <form className="set-up" onSubmit={start}>
      <section>
        <h1>
          <label htmlFor="target">What should TabPFN predict?</label>
        </h1>
        <div className="target">
          <select id="target" value={target} onChange={(event) => setTarget(event.target.value)} required>
            <option value="" disabled>
              Choose a column
            </option>
            {table.columns.map((c) => (
              <option key={c.name}>{c.name}</option>
            ))}
          </select>
          {answers?.kind === "text" && <p className="soft">{answers.values.map(([name, n]) => `${count(n)} ${name}`).join(", ")}</p>}
        </div>
      </section>

      <section>
        <h2>What may it learn from?</h2>
        <p className="soft">
          {chosen.length === others.length ? `All ${others.length} columns.` : `${chosen.length} of ${others.length} columns.`} Click a column to cross it out, or to use it
          again.
        </p>
        <div className="tip-box" ref={words.box}>
          {words.tip}
          <ul className="words" aria-label="Columns to learn from">
            {others.map((c) => (
              <li key={c.name}>
                <button
                  type="button"
                  aria-pressed={used.has(c.name)}
                  onClick={() => toggle(c.name)}
                  {...words.about(
                    <>
                      <Values column={c} />
                      {c.kind === "number" ? `${value(c.low)} to ${value(c.high)}, ` : `${plural(c.distinct, "different value")}, `}
                      {missing(c, table.rows)}
                    </>,
                  )}
                >
                  <Word used={used.has(c.name)}>{c.name}</Word>
                </button>
              </li>
            ))}
          </ul>
        </div>
        {doubtful.map((c) => (
          <p className="note" key={c.name}>
            <strong>{c.name}</strong> {small(c.note)}.
          </p>
        ))}
        <details>
          <summary>Look at the values in each column</summary>
          <div className="scroll tip-box" ref={bars.box}>
            {bars.tip}
            <table className="list columns">
              <thead>
                <tr>
                  <th scope="col">Column</th>
                  <th scope="col">Values</th>
                  <th scope="col">Missing</th>
                  <th scope="col">Different values</th>
                </tr>
              </thead>
              <tbody>
                {table.columns.map((column) => (
                  <tr key={column.name}>
                    <th scope="row">{column.name}</th>
                    <td>
                      <Values column={column} about={bars.about} />
                    </td>
                    <td className="number">{column.missing ? percent(column.missing / table.rows) : "none"}</td>
                    <td className="number">{count(column.distinct)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
        <details>
          <summary>Look at the first rows</summary>
          <div className="scroll">
            <table className="list preview">
              <thead>
                <tr>
                  {table.columns.map((c) => (
                    <th scope="col" key={c.name}>
                      {c.name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {table.preview.map((row, i) => (
                  <tr key={i}>
                    {table.columns.map((c) => (
                      <td key={c.name}>{value(row[c.name])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>

      <aside>
        <fieldset>
          <legend>How closely should the app check?</legend>
          {Object.entries(EFFORTS).map(([key, { name, about }]) => (
            <label className="choice" key={key}>
              <input type="radio" name="effort" checked={effort === key} onChange={() => setEffort(key)} />
              <span>
                <strong>{name}</strong>
                <small>{about}</small>
              </span>
            </label>
          ))}
        </fieldset>

        <details>
          <summary>Limits for a cut</summary>
          <p className="soft">A cut goes too far when, on top of the usual variation:</p>
          {limit("auc", "the ranking (AUC) falls by more than", 0.2)}
          {limit("f1", "the answers (F1) get worse by more than", 0.5)}
          {limit("reasons", "the reasons change by more than", 50, "%")}
          <p className="soft">The usual variation is what changes when nothing is cut and TabPFN simply runs again.</p>
        </details>

        {computer && learning > computer.rows && (
          <p className="note">
            TabPFN will learn from {count(computer.rows)} of the {count(learning)} rows set aside for learning. That is the most this computer can take
            {computer.rows < 10000 ? " without a GPU" : ""}.
          </p>
        )}
        {computer && chosen.length > computer.columns && (
          <p className="note">Only the {computer.columns} most useful columns will be compared. More would take too long on this computer.</p>
        )}
        {error && (
          <p className="problem" role="alert">
            {error}
          </p>
        )}
        <button className="button" disabled={busy || running}>
          {running ? "Already searching" : busy ? "Starting" : "Find the smallest table"}
        </button>
        {earlier && !running && <p className="soft">This replaces the earlier result.</p>}
      </aside>
    </form>
  );
}
