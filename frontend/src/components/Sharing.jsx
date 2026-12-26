import { Link } from "react-router";

import { useLoad, useSend } from "../api.js";
import { useMe } from "../session.js";

/** Who may look at a table: all viewers, with a tick for those who can see it. */
export default function Sharing({ table, onChange }) {
  const me = useMe();
  const url = `/datasets/${table.id}/viewers`;
  const viewers = useLoad(url);
  const { busy, error, send } = useSend();
  const problem = error ?? viewers.error;

  function toggle({ id, sees }) {
    send(`${url}/${id}`, { method: sees ? "DELETE" : "PUT" }, () => {
      viewers.reload();
      onChange();
    });
  }

  return (
    <fieldset className="sharing">
      <legend>Who may look at {table.name}?</legend>
      {problem && (
        <p className="problem" role="alert">
          {problem}
        </p>
      )}
      {viewers.data?.map((viewer) => (
        <label className="choice" key={viewer.id}>
          <input type="checkbox" checked={viewer.sees} disabled={busy} onChange={() => toggle(viewer)} />
          <span>{viewer.name}</span>
        </label>
      ))}
      {viewers.data?.length === 0 && (
        <p>There are no viewers yet. {me.role === "admin" ? <Link to="/people">Add one on the People page.</Link> : "An admin can add them."}</p>
      )}
      {viewers.data?.length > 0 && <p className="soft">They see the result and try predictions, but can&rsquo;t change anything.</p>}
    </fieldset>
  );
}
