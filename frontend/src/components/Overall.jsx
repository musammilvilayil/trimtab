import { useState } from "react";

import { plural, points, value } from "../format.js";
import { useTip } from "./Tip.jsx";

const SHOWN = 8;
const average = (list) => list.reduce((sum, v) => sum + v, 0) / list.length;
const shade = (level) => (level === null ? undefined : `color-mix(in oklab, var(--high) ${Math.round(level * 100)}%, var(--low))`);
const size = (x) => points(x).replace("+", "");

/** Moves dots that would cover each other up and down. */
function stack(positions) {
  const taken = new Map();
  return positions.map((x) => {
    const slot = Math.round(x / 2.4);
    const n = taken.get(slot) ?? 0;
    taken.set(slot, n + 1);
    return (n % 2 ? 1 : -1) * Math.ceil(n / 2) * 9;
  });
}

function Choice({ label, options, picked, onPick }) {
  return (
    <div className="choices" role="group" aria-label={label}>
      {options.map((name, i) => (
        <button key={name} type="button" aria-pressed={i === picked} onClick={() => onPick(i)}>
          {name}
        </button>
      ))}
    </div>
  );
}

/** How much each column moves the predictions: on average, or for every prediction that was explained. */
export default function Overall({ overall, classes }) {
  const [each, setEach] = useState(0);
  const [answer, setAnswer] = useState(classes.length - 1);
  const [all, setAll] = useState(false);
  const { box, tip, about } = useTip();
  const columns = overall.columns
    .map((name, c) => {
      const effects = overall.values.map((row) => row[c][answer]);
      return { name, c, effects, average: average(effects.map(Math.abs)) };
    })
    .sort((a, b) => b.average - a.average);
  const most = Math.max(columns[0].average, 0.001);
  const furthest = Math.max(...columns.flatMap((column) => column.effects.map(Math.abs)), 0.01) * 1.06;
  const shown = all ? columns : columns.slice(0, SHOWN);
  const without = shown.some(({ c }) => overall.levels.some((row) => row[c] === null));

  return (
    <>
      <h2>The column {columns[0].name} matters most</h2>
      <p className="lead">
        {each
          ? `Each dot is one of the ${plural(overall.rows.length, "prediction")} that were explained. The further it is from the middle, the more that column moved the prediction.`
          : `It moves the chance of ${classes[answer]} by ${size(columns[0].average)} percentage points on average, up or down.`}
      </p>
      <div className="chart-options">
        <Choice label="What to show" options={["On average", "Every prediction"]} picked={each} onPick={setEach} />
        {(each === 1 || classes.length > 2) && <Choice label="Answer to look at" options={classes} picked={answer} onPick={setAnswer} />}
      </div>
      <div className="tip-box" ref={box}>
        {tip}
        {each === 1 && (
          <div className="ends" aria-hidden="true">
            <span>Less likely {classes[answer]}</span>
            <span>More likely {classes[answer]}</span>
          </div>
        )}
        <ul className="chart">
          {shown.map(({ name, c, effects, average: mean }) => {
            if (!each) {
              return (
                <li key={name}>
                  <span className="chart-name">{name}</span>
                  <span className="chart-bar">
                    <i style={{ width: `${(mean / most) * 100}%` }} />
                  </span>
                  <span className="number">{size(mean)}</span>
                </li>
              );
            }
            const x = effects.map((e) => 50 + (e / furthest) * 50);
            const y = stack(x);
            const height = Math.max(34, 2 * Math.max(...y.map(Math.abs)) + 24);
            return (
              <li key={name}>
                <span className="chart-name">{name}</span>
                <svg className="dots" height={height} role="img" aria-label={`${name}: ${size(mean)} points on average`}>
                  <line x1="50%" x2="50%" y1="0" y2="100%" />
                  {effects.map((effect, i) => (
                    <circle
                      key={i}
                      cx={`${x[i]}%`}
                      cy={height / 2 + y[i]}
                      r="6"
                      fill={shade(overall.levels[i][c])}
                      className={overall.levels[i][c] === null ? "without" : undefined}
                      {...about(`${name} ${value(overall.rows[i][c])}: ${points(effect)} points for ${classes[answer]}`)}
                    />
                  ))}
                </svg>
                <span className="number">{size(mean)}</span>
              </li>
            );
          })}
        </ul>
      </div>
      {each === 1 && (
        <p className="key">
          Value in that column: <span>low</span> <i /> <span>high</span>
          {without && (
            <span className="without">
              <b /> text or missing
            </span>
          )}
        </p>
      )}
      {columns.length > SHOWN && (
        <button type="button" className="button quiet" onClick={() => setAll(!all)}>
          {all ? "Show fewer" : `Show all ${columns.length} columns`}
        </button>
      )}
    </>
  );
}
