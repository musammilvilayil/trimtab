/** A column name on the marked-up table: gone over with the highlighter when it is used, crossed out when it isn't. */
export function Word({ used, children }) {
  if (used) return <mark>{children}</mark>;
  return (
    <s>
      {children}
      <span className="hidden"> (crossed out)</span>
    </s>
  );
}

export default function Words({ names, kept, label }) {
  const used = new Set(kept);
  return (
    <ul className="words" aria-label={label}>
      {names.map((name, i) => (
        <li key={name} title={name} style={{ "--turn": i }}>
          <Word used={used.has(name)}>{name}</Word>
        </li>
      ))}
    </ul>
  );
}
