import { Fragment, useState } from "react";

import { percent, plural, score, seconds, versionName } from "../format.js";
import Icon from "./Icon.jsx";
import Words from "./Words.jsx";

/** What every cut has to keep. */
const CHECKS = [
  { key: "auc", ok: "auc_ok", name: "Ranking", short: "AUC", show: score },
  { key: "f1", ok: "f1_ok", name: "Answers", short: "F1", show: score },
  { key: "same_reasons", ok: "reasons_ok", name: "Same reasons", short: null, show: percent },
];

const list = (parts) => (parts.length < 2 ? parts.join("") : `${parts.slice(0, -1).join(", ")} and ${parts.at(-1)}`);

/** How low a cut may go: the chosen limits, on top of what already changes when the whole table is run twice. */
export function lowest([whole, again], limits) {
  if (!again) return null;
  return {
    auc: Math.min(whole.auc, again.auc) - limits.auc,
    f1: Math.min(whole.f1, again.f1) - limits.f1,
    same_reasons: again.same_reasons - limits.reasons,
  };
}

export const passed = (v) => CHECKS.every(({ ok }) => v[ok] !== false);

/** Which of the three things a cut didn't keep, in words. */
export function broken(v, low) {
  const [ranking, answers, reasons] = CHECKS.map(({ ok }) => v[ok] === false);
  return list(
    [
      ranking && `the AUC fell to ${score(v.auc)}, below ${score(low.auc)}`,
      answers && `the F1 fell to ${score(v.f1)}, below ${score(low.f1)}`,
      reasons && `only ${percent(v.same_reasons)} of the reasons stayed the same, not ${percent(low.same_reasons)}`,
    ].filter(Boolean),
  );
}

function explain(v, low, isChosen, isLast) {
  if (v.kind === "whole") return isChosen ? "Nothing was cut. No smaller version was good enough." : "Nothing was cut. Every other version is compared with this one.";
  if (v.kind === "again")
    return "Nothing was cut here either. TabPFN only ran a second time with other random numbers. What changed is the usual variation. A cut may go a little further, down to the limits above.";
  if (passed(v)) return `This cut kept the ranking, the right answers and the reasons.${isChosen ? " It is the smallest version that did." : isLast ? "" : " A smaller one did too."}`;
  const sameAnswers = v.auc_ok && v.f1_ok ? " Its answers are as good as before, so checking only those would have let it through." : "";
  return `This cut went too far: ${broken(v, low)}.${sameAnswers}`;
}

/** How far each number could have moved with other rows. */
function range(v, whole) {
  const auc = `AUC ${score(whole.auc + v.auc_change_low)} to ${score(Math.min(1, whole.auc + v.auc_change_high))}`;
  const f1 = `F1 ${score(whole.f1 + v.f1_change_low)} to ${score(Math.min(1, whole.f1 + v.f1_change_high))}`;
  return `Likely range with other rows: ${auc}, ${f1}, same reasons ${percent(v.same_low)} to ${percent(v.same_high)}.`;
}

function verdict(v, chosen) {
  if (chosen) return { icon: "check", text: "Kept" };
  if (v.kind === "whole") return { text: "Start" };
  if (v.kind === "again") return { text: "Usual variation" };
  return passed(v) ? { icon: "check", text: "Passed" } : { icon: "cross", text: "Too far" };
}

/** Every version of the table that was tried. Opening one shows what it kept and why it passed or not. */
export default function Versions({ versions, limits, chosen, everything }) {
  const [open, setOpen] = useState(null);
  const whole = versions[0];
  const low = lowest(versions, limits);
  return (
    <div className="scroll">
      <table className="list versions">
        <thead>
          <tr>
            <th scope="col">Table used</th>
            {CHECKS.map(({ key, name, short, show }) => (
              <th scope="col" key={key}>
                {name} {short && `(${short})`}
                {low && <small>at least {show(low[key])}</small>}
              </th>
            ))}
            <th scope="col">Time for one</th>
            <th scope="col">Result</th>
          </tr>
        </thead>
        <tbody>
          {versions.map((v, i) => {
            const { icon, text } = verdict(v, i === chosen);
            return (
              <Fragment key={i}>
                <tr className={[i === chosen && "kept", open === i && "open"].filter(Boolean).join(" ") || undefined} onClick={() => setOpen(open === i ? null : i)}>
                  <th scope="row">
                    <button type="button" className="plain" aria-expanded={open === i}>
                      {versionName(v, whole)}
                    </button>
                  </th>
                  {CHECKS.map(({ key, ok, name, show }) => (
                    <td key={key} className={v[ok] === false ? "number failed" : "number"} data-label={name}>
                      {show(v[key])} {v[ok] !== undefined && <Icon name={v[ok] ? "check" : "cross"} label={v[ok] ? "good enough" : "too low"} />}
                    </td>
                  ))}
                  <td className="number" data-label="Time for one">
                    {seconds(v.seconds)}
                  </td>
                  <td className="verdict">
                    {icon && <Icon name={icon} />} {text}
                  </td>
                </tr>
                {open === i && (
                  <tr className="more">
                    <td colSpan="6">
                      <p>{explain(v, low, i === chosen, i === versions.length - 1)}</p>
                      {i > 0 && <p className="soft">{range(v, whole)}</p>}
                      {v.columns < everything.length && <Words names={everything} kept={v.column_names} label={`${plural(v.columns, "column")} used`} />}
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
