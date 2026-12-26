import { useId, useRef, useState } from "react";

/** Shows one part of a page at a time. A printed page shows them all. */
export default function Tabs({ label, tabs }) {
  const [open, setOpen] = useState(0);
  const id = useId();
  const list = useRef(null);

  function move(event) {
    const to = { ArrowRight: open + 1, ArrowLeft: open - 1, Home: 0, End: tabs.length - 1 }[event.key];
    if (to === undefined) return;
    event.preventDefault();
    const next = (to + tabs.length) % tabs.length;
    setOpen(next);
    list.current.children[next].focus();
  }

  return (
    <div className="tabs">
      <div className="choices" role="tablist" aria-label={label} ref={list} onKeyDown={move}>
        {tabs.map(({ name }, i) => (
          <button
            key={name}
            type="button"
            role="tab"
            id={`${id}tab${i}`}
            aria-controls={`${id}panel${i}`}
            aria-selected={i === open}
            tabIndex={i === open ? 0 : -1}
            onClick={() => setOpen(i)}
          >
            {name}
          </button>
        ))}
      </div>
      {tabs.map(({ name, content }, i) => (
        <section key={name} role="tabpanel" id={`${id}panel${i}`} aria-labelledby={`${id}tab${i}`} hidden={i !== open}>
          {content}
        </section>
      ))}
    </div>
  );
}
