import { useState } from "react";

import { percent, points, value } from "../format.js";
import Icon from "./Icon.jsx";
import { useTip } from "./Tip.jsx";

const SHOWN = 6;

const LEVELS = {
  settled: { icon: "check", name: "Settled" },
  partly: { icon: "part", name: "Partly settled" },
  unsettled: { icon: "cross", name: "Not settled" },
};

/** How much of the main reasons two runs share. Larger reasons count for more, exactly as in the server's stability score. */
function agreement(a, b, count) {
  const main = (reasons) => [...reasons].sort((x, y) => Math.abs(y.effect) - Math.abs(x.effect)).slice(0, count);
  const size = (reasons) => reasons.reduce((sum, r) => sum + Math.abs(r.effect), 0);
  const [first, second] = [main(a), main(b)];
  const both = (one, other) => one.filter((r) => other.some((o) => o.column === r.column && Math.sign(o.effect) === Math.sign(r.effect)));
  const all = size(first) + size(second);
  return all > 0 ? (size(both(first, second)) + size(both(second, first))) / all : 1;
}

const list = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`);

function Steadiness({ answer, running }) {
  if (!answer.finished) {
    return (
      <p className="steady" aria-live="polite">
        {running && answer.samples ? `Adding samples until the reasons settle: ${answer.samples} so far` : "Working out the reasons"}
      </p>
    );
  }
  const { icon, name } = LEVELS[answer.level];
  const close = answer.reasons.filter((r) => r.in_top > 0.15 && r.in_top < 0.85).map((r) => r.column);
  return (
    <div className={`steady ${answer.level}`} aria-live="polite">
      <strong>
        <Icon name={icon} /> {name}
      </strong>
      <p>
        Run twice, {percent(answer.stability)} of the main reasons came out the same.
        {answer.level !== "settled" && close.length > 1 && ` ${list(close)} are close in size, so their order can change.`}
        {answer.level === "unsettled" && " Don’t rely on the order of these reasons."}
      </p>
    </div>
  );
}

/** Why TabPFN gave this answer for one row, and how far to trust the reasons. */
export default function Reasons({ job, actual, last, onAgain }) {
  const [all, setAll] = useState(false);
  const { box, tip, about } = useTip();
  const answer = job?.progress;
  const running = job?.state === "waiting" || job?.state === "running";

  if (job?.state === "failed") return <p className="problem">{job.error}</p>;
  if (!answer?.answer) return <p className="soft">{job?.state === "waiting" ? "Waiting for the row before it" : "Getting TabPFN ready"}</p>;

  const reasons = [...(answer.reasons ?? [])].sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect));
  const shown = all ? reasons : reasons.slice(0, SHOWN);
  const from = Math.min(0, ...reasons.map((r) => r.low));
  const to = Math.max(0, ...reasons.map((r) => r.high), from + 0.01);
  const at = (v) => ((v - from) / (to - from)) * 100;

  return (
    <div className="reasons">
      <div className="answer">
        <h2>{answer.answer}</h2>
        <p>{percent(answer.confidence)} sure</p>
        {actual !== undefined && (
          <p className={actual === answer.answer ? "actual" : "actual wrong"}>
            <Icon name={actual === answer.answer ? "check" : "cross"} /> {actual === answer.answer ? "This is right" : `Wrong, the right answer is ${actual}`}
          </p>
        )}
      </div>
      {reasons.length > 0 && (
        <>
          <p>
            The chance of {answer.answer} is {percent(answer.usual)} on average. These values moved it to {percent(answer.confidence)}. The numbers are percentage points.
          </p>
          <div className="tip-box" ref={box}>
            {tip}
            <ol className="chart reason-list">
              {shown.map((r) => (
                <li
                  key={r.column}
                  tabIndex={0}
                  {...about(`${r.column} ${value(r.value)}: ${points(r.effect)} points, likely between ${points(r.low)} and ${points(r.high)}`)}
                >
                  <span className="chart-name">
                    {r.column} <b className={r.effect < 0 ? "against" : "for"}>{value(r.value)}</b>
                  </span>
                  <span className="reason-bar" aria-hidden="true">
                    <i className="zero" style={{ left: `${at(0)}%` }} />
                    <i
                      className={r.effect < 0 ? "against" : "for"}
                      style={{ left: `${at(Math.min(0, r.effect))}%`, width: `${(Math.abs(r.effect) / (to - from)) * 100}%` }}
                    />
                    <i className="spread" style={{ left: `${at(r.low)}%`, width: `${((r.high - r.low) / (to - from)) * 100}%` }} />
                  </span>
                  <span className="number">{points(r.effect)}</span>
                </li>
              ))}
            </ol>
          </div>
          <p className="key">
            <i className="for" /> <span>For {answer.answer}</span> <i className="against" /> <span>Against</span> <i className="spread" /> <span>Likely range</span>
          </p>
          <Steadiness answer={answer} running={running} />
          <div className="actions">
            {reasons.length > SHOWN && (
              <button type="button" className="button quiet small" onClick={() => setAll(!all)}>
                {all ? "Show the main ones" : `Show all ${reasons.length}`}
              </button>
            )}
            {!running && (
              <button type="button" className="button quiet small" onClick={() => onAgain(reasons)}>
                Run it again
              </button>
            )}
          </div>
          {answer.finished && last && (
            <p className="soft" aria-live="polite">
              Compared with the last run, {percent(agreement(last, reasons, answer.top))} of the main reasons came out the same.
            </p>
          )}
        </>
      )}
    </div>
  );
}
