import { useId, useState } from "react";

/** A password that can be shown while it is typed. `fresh` is for a new one. */
export default function Password({ label, hint, fresh = false, required = true, value, onChange }) {
  const id = useId();
  const [shown, setShown] = useState(false);
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <span className="password">
        <input
          id={id}
          type={shown ? "text" : "password"}
          autoComplete={fresh ? "new-password" : "current-password"}
          aria-describedby={hint && `${id}-hint`}
          minLength={fresh ? 8 : undefined}
          maxLength={200}
          required={required}
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
        <button type="button" className="plain" aria-label={shown ? "Hide the password" : "Show the password"} onClick={() => setShown(!shown)}>
          {shown ? "Hide" : "Show"}
        </button>
      </span>
      {hint && <small id={`${id}-hint`}>{hint}</small>}
    </div>
  );
}
