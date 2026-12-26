import { Link } from "react-router";

import { useTitle } from "../title.js";

export default function NotFoundPage() {
  useTitle("Page not found");
  return (
    <div className="page">
      <h1>There is no page here</h1>
      <p>
        <Link to="/">Back to the tables</Link>
      </p>
    </div>
  );
}
