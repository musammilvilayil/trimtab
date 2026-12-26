import { count, percent, score } from "../format.js";

const SCORES = [
  { key: "accuracy", name: "Right answers", show: percent, high: true, about: "Share of all answers that are right." },
  { key: "f1", name: "F1", show: score, high: true, about: "Right answers, with every group counting equally. It falls when a small group is missed." },
  { key: "auc", name: "AUC", show: score, high: true, about: "How well likely cases are ranked above unlikely ones. 0.5 is guessing, 1 is perfect." },
  { key: "brier", name: "Brier score", show: score, high: false, about: "How far the stated chances were from what happened. Lower is better." },
  { key: "calibration_error", name: "Calibration error", show: score, high: false, about: "Gap between how sure the model was and how often it was right. Lower is better." },
];

export default function Comparison({ results }) {
  const { versions, chosen, comparison, sizes } = results;
  const rows = [
    { name: "TabPFN, whole table", ours: true, ...versions[0].test },
    ...(chosen > 0 ? [{ name: "TabPFN, after the cut", ours: true, ...versions[chosen].test }] : []),
    ...comparison,
  ];
  const best = Object.fromEntries(
    SCORES.map(({ key, high, show }) => {
      const values = rows.map((row) => row[key]);
      return [key, show(high ? Math.max(...values) : Math.min(...values))];
    }),
  );
  return (
    <>
      <h2>Right answers on {count(sizes.test)} new rows</h2>
      <p className="lead">No model had seen these rows, and they played no part in the cuts. With this few rows, a small difference can be luck.</p>
      <ul className="chart">
        {rows.map((row) => (
          <li key={row.name}>
            <span className="chart-name">{row.name}</span>
            <span className="chart-bar">
              <i className={row.ours ? undefined : "other"} style={{ width: `${row.accuracy * 100}%` }} />
            </span>
            <span className="number">{Math.round(row.accuracy * sizes.test)}</span>
          </li>
        ))}
      </ul>
      <details>
        <summary>All scores</summary>
        <div className="scroll">
          <table className="list scores">
            <thead>
              <tr>
                <th scope="col">Model</th>
                {SCORES.map((s) => (
                  <th scope="col" key={s.key}>
                    {s.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.name}>
                  <th scope="row">{row.name}</th>
                  {SCORES.map(({ key, show }) => (
                    <td key={key} className={show(row[key]) === best[key] ? "number best" : "number"}>
                      {show(row[key])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="soft">The best score in each column is bold.</p>
        <dl className="terms">
          {SCORES.map((s) => (
            <div key={s.key}>
              <dt>{s.name}</dt>
              <dd>{s.about}</dd>
            </div>
          ))}
        </dl>
      </details>
    </>
  );
}
