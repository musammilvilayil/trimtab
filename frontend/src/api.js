import { useCallback, useEffect, useState } from "react";

const NO_ANSWER = "The app isn't answering. Check that it is still running on this computer.";

let signedOut = () => {};

/** Sets what happens when the server doesn't know (any more) who is using this browser. */
export const onSignedOut = (handler) => (signedOut = handler);

/** Calls the server. Throws an Error with a message that can be shown to the user. */
export async function api(path, { method = "GET", json, file } = {}) {
  const options = { method };
  if (json !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(json);
  }
  if (file) {
    options.body = new FormData();
    options.body.append("file", file);
  }
  let response;
  try {
    response = await fetch(`/api${path}`, options);
  } catch {
    throw new Error(NO_ANSWER);
  }
  if (response.status === 204) return null;
  if (response.status === 401) signedOut();
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(typeof body?.detail === "string" ? body.detail : response.status >= 500 ? NO_ANSWER : "Something went wrong. Please try again.");
  }
  return body;
}

export const isActive = (job) => job?.state === "waiting" || job?.state === "running";

/** Loads something once, and again after `reload()`. */
export function useLoad(path) {
  const [state, setState] = useState({ data: null, error: null });
  const [turn, setTurn] = useState(0);
  useEffect(() => {
    if (!path) return undefined;
    let current = true;
    api(path).then(
      (data) => current && setState({ data, error: null }),
      (error) => current && setState({ data: null, error: error.message }),
    );
    return () => {
      current = false;
    };
  }, [path, turn]);
  const reload = useCallback(() => setTurn((t) => t + 1), []);
  return { ...state, reload };
}

/** Sends a change. Knows whether it is still on its way, and what went wrong. */
export function useSend() {
  const [state, setState] = useState({ busy: false, error: null });
  async function send(path, options, done) {
    setState({ busy: true, error: null });
    let answer;
    try {
      answer = await api(path, options);
    } catch (problem) {
      setState({ busy: false, error: problem.message });
      return;
    }
    setState({ busy: false, error: null });
    done(answer);
  }
  return { ...state, send };
}

const NOTHING = { data: null, error: null };

/** Follows a job until it ends. `read` gets the job out of the answer. */
export function useFollow(path, read = (body) => body, every = 1000) {
  const [state, setState] = useState({ path, ...NOTHING });
  const [turn, setTurn] = useState(0);
  useEffect(() => {
    setState({ path, ...NOTHING });
    if (!path) return undefined;
    let current = true;
    let timer;
    async function check() {
      try {
        const data = await api(path);
        if (!current) return;
        setState({ path, data, error: null });
        if (isActive(read(data))) timer = setTimeout(check, every);
      } catch (error) {
        if (!current) return;
        setState((s) => ({ ...s, error: error.message }));
        timer = setTimeout(check, 4000);
      }
    }
    check();
    return () => {
      current = false;
      clearTimeout(timer);
    };
    // `read` never changes for one path.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, every, turn]);
  const again = useCallback(() => setTurn((t) => t + 1), []);
  // The effect above only runs after the page is drawn. Without this check, the last job's answer would flash up under the new one.
  const { data, error } = state.path === path ? state : NOTHING;
  return { data, error, again };
}
