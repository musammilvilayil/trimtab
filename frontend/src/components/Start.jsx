import marker from "../styles/marks/marker.svg";

/** The strokes that colour in the place for the next step. */
const STROKES = [
  "M16 36C190 27 410 43 588 31",
  "M5 91C210 84 400 98 597 87",
  "M19 147C220 139 430 152 582 143",
  "M7 202C240 194 410 208 595 199",
  "M14 257C200 252 420 264 586 254",
  "M4 312C230 303 420 318 594 309",
  "M17 366C210 360 400 372 578 362",
];

/** What the app is for, next to a highlighted place for the next step. */
export default function Start({ over = false, children, ...place }) {
  return (
    <section className="start">
      <div>
        <h1>
          How much of your table does TabPFN <mark>really need?</mark>
        </h1>
        <p className="lead">
          TabPFN is an AI model that learns from a table. This app crosses out the columns it can do without, and shows the reasons behind every prediction.
        </p>
      </div>
      <div className={over ? "drop over" : "drop"} {...place}>
        <svg viewBox="0 0 600 400" preserveAspectRatio="none" aria-hidden="true">
          {STROKES.map((d) => (
            <path key={d} d={d} />
          ))}
        </svg>
        <img src={marker} alt="" />
        {children}
      </div>
    </section>
  );
}
