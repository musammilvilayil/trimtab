import { createContext, useContext, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";

import { api, onSignedOut } from "./api.js";

/** The three roles in words. What they may really do is decided by the server, in people.py. */
export const ROLES = {
  admin: {
    name: "Admin",
    about: "Sees and changes every table, and adds people.",
    you: "You are an admin. You see and change every table, and you add people.",
  },
  user: {
    name: "User",
    about: "Adds tables, and sees and changes only their own. For students.",
    you: "You are a user. You add tables, and you see and change your own.",
  },
  viewer: {
    name: "Viewer",
    about: "Sees the tables that are shared with them and tries predictions, but changes nothing. For teachers and examiners.",
    you: "You are a viewer. You see the tables that are shared with you and try predictions, but you change nothing.",
  },
};

export const Me = createContext(null);

/** The person who is signed in: { id, name, role }, and `leave` for after signing out. */
export const useMe = () => useContext(Me);

/** Who is using the app in this browser. Empty until the server has answered. */
export function useSession() {
  const go = useNavigate();
  const [session, setSession] = useState({});
  const turn = useRef(0); // goes up when someone signs in or out, so that an older answer is ignored

  useEffect(() => {
    async function look() {
      const asked = turn.current;
      let now;
      try {
        now = { error: null, ...(await api("/me")) };
      } catch (problem) {
        now = { error: problem.message };
      }
      if (asked === turn.current) setSession((s) => (JSON.stringify({ ...s, ...now }) === JSON.stringify(s) ? s : { ...s, ...now }));
    }
    look();
    onSignedOut(() => setSession((s) => ({ ...s, person: null, ended: Boolean(s.person ?? s.ended) })));
    // An admin may have changed the role in the meantime, or somebody else signed in on another tab.
    window.addEventListener("focus", look);
    return () => window.removeEventListener("focus", look);
  }, []);

  function enter(person) {
    turn.current += 1;
    setSession({ person });
  }

  function leave() {
    turn.current += 1;
    setSession({ person: null, first: false });
    go("/");
  }

  return { ...session, enter, leave };
}
