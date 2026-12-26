const PATHS = {
  check: "M4 10.500l4 4 8-9",
  cross: "M5 5l10 10M15 5L5 15",
  part: "M4 10h12",
  bin: "M4 5.500h12M8 5.500V3.500h4v2M5.500 5.500l.7 11h7.600l.7-11M8.500 8.500v5M11.500 8.500v5",
};

/** Give it a label when nothing beside it says the same in words. */
export default function Icon({ name, label }) {
  return (
    <svg className={`icon ${name}`} viewBox="0 0 20 20" {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}>
      <path d={PATHS[name]} />
    </svg>
  );
}
