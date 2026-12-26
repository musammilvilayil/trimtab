"""Who may use the app: accounts, roles and passwords, and who may see which table. All in one small SQLite file."""

import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
import unicodedata
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

from .config import PEOPLE

Role = Literal["admin", "user", "viewer"]

SHORTEST, LONGEST = 8, 200  # characters in a password
SIGNED_IN = 12 * 60 * 60  # seconds until someone has to sign in again
TRIES, PAUSE = 5, 60  # wrong passwords for one name, and the seconds to wait after them
COST = (2**15, 8, 3)  # of checking a password with scrypt: n, r and p. About half a second on a laptop.

SCHEMA = (
    "CREATE TABLE people (id TEXT PRIMARY KEY, name TEXT NOT NULL, key TEXT NOT NULL UNIQUE, role TEXT NOT NULL, password TEXT NOT NULL, added TEXT NOT NULL)",
    "CREATE TABLE visits (token TEXT PRIMARY KEY, person TEXT NOT NULL REFERENCES people ON DELETE CASCADE, until REAL NOT NULL)",
    "CREATE TABLE owners (dataset TEXT PRIMARY KEY, person TEXT NOT NULL REFERENCES people ON DELETE CASCADE)",
    "CREATE TABLE shares (dataset TEXT, person TEXT REFERENCES people ON DELETE CASCADE, PRIMARY KEY (dataset, person))",
)


class Refused(Exception):
    """Something that isn't possible, with the reason in words for the person who tried it."""

    def __init__(self, reason: str, status: int = 422):
        super().__init__(reason)
        self.status = status


@dataclass(frozen=True)
class Person:
    id: str
    name: str
    role: Role


@contextmanager
def database() -> Iterator[sqlite3.Connection]:
    """The changes inside one `with` are saved together, or not at all."""
    PEOPLE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(PEOPLE, isolation_level=None)
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("BEGIN IMMEDIATE")
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            for statement in SCHEMA:
                db.execute(statement)
            db.execute("PRAGMA user_version = 1")
        yield db
        db.execute("COMMIT")
    finally:
        db.close()  # takes back whatever was not committed


# Names and passwords


def plain(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).split())


def scramble(password: str, salt: bytes | None = None, cost: tuple[int, int, int] | None = None) -> str:
    """What is kept of a password: enough to check it, not enough to read it."""
    salt, (n, r, p) = salt or secrets.token_bytes(16), cost or COST
    found = hashlib.scrypt(unicodedata.normalize("NFKC", password).encode(), salt=salt, n=n, r=r, p=p, maxmem=2**26)
    return f"{n} {r} {p} {salt.hex()} {found.hex()}"


def matches(password: str, kept: str) -> bool:
    n, r, p, salt, _ = kept.split()
    return hmac.compare_digest(scramble(password, bytes.fromhex(salt), (int(n), int(r), int(p))), kept)


def new_password(password: str) -> str:
    if not SHORTEST <= len(password) <= LONGEST:
        raise Refused(f"The password needs at least {SHORTEST} characters.")
    return scramble(password)


def insert(db: sqlite3.Connection, name: str, role: Role, kept: str) -> Person:
    person = Person(secrets.token_hex(6), plain(name), role)
    if not 1 <= len(person.name) <= 40:
        raise Refused("Give a name with at most 40 characters.")
    try:
        now = datetime.now(timezone.utc).isoformat()
        db.execute("INSERT INTO people VALUES (?, ?, ?, ?, ?, ?)", (person.id, person.name, person.name.casefold(), role, kept, now))
    except sqlite3.IntegrityError:
        raise Refused(f"There is already an account called {person.name}.", 409) from None
    return person


# Signing in

wrong: dict[str, tuple[int, float]] = {}  # for each name: the wrong passwords in a row, and when the last one was
wrong_lock = threading.Lock()


def nobody_yet() -> bool:
    with database() as db:
        return db.execute("SELECT 1 FROM people").fetchone() is None


def first_admin(name: str, password: str, datasets: Iterable[str]) -> Person:
    """The first account. The tables that are here already become theirs."""
    kept = new_password(password)
    with database() as db:
        if db.execute("SELECT 1 FROM people").fetchone():
            raise Refused("There is an admin already. Reload this page to sign in.", 409)
        person = insert(db, name, "admin", kept)
        db.executemany("INSERT OR REPLACE INTO owners VALUES (?, ?)", [(dataset, person.id) for dataset in datasets])
    return person


def check(name: str, password: str) -> Person:
    """The account with this name, if the password is right."""
    key, now = plain(name).casefold(), time.monotonic()
    with wrong_lock:
        for old in [k for k, (_, last) in wrong.items() if now - last > PAUSE]:
            del wrong[old]
        tries = wrong.get(key, (0, now))[0]
        if tries >= TRIES:
            raise Refused("Too many wrong passwords. Wait a minute, then try again.", 429)
        wrong[key] = (tries + 1, now)  # counted before it is checked, so that many tries at once don't slip through
    with database() as db:
        found = db.execute("SELECT id, name, role, password FROM people WHERE key = ?", (key,)).fetchone()
    # A name that doesn't exist takes just as long, so the wait gives nothing away.
    kept = found[3] if found else " ".join(map(str, COST)) + f" {'0' * 32} {'0' * 128}"
    if not matches(password, kept) or not found:
        raise Refused("The name or the password is wrong.")
    with wrong_lock:
        wrong.pop(key, None)
    return Person(*found[:3])


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def let_in(person: Person) -> str:
    """A token for the browser. The app itself only keeps its digest."""
    token, now = secrets.token_urlsafe(32), time.time()
    with database() as db:
        db.execute("DELETE FROM visits WHERE until < ?", (now,))
        db.execute("INSERT INTO visits VALUES (?, ?, ?)", (digest(token), person.id, now + SIGNED_IN))
    return token


def visitor(token: str | None) -> Person | None:
    """Who this browser is signed in as. A new role counts from the next request on."""
    if not token:
        return None
    with database() as db:
        found = db.execute("SELECT people.id, name, role FROM visits JOIN people ON people.id = person WHERE token = ? AND until > ?", (digest(token), time.time())).fetchone()
    return Person(*found) if found else None


def sign_out(token: str | None) -> None:
    with database() as db:
        db.execute("DELETE FROM visits WHERE token = ?", (digest(token or ""),))


def put_password(db: sqlite3.Connection, id: str, kept: str, keep: str | None = None) -> None:
    """Signs the person out everywhere, except in the browser with the token `keep`."""
    if not db.execute("UPDATE people SET password = ? WHERE id = ?", (kept, id)).rowcount:
        raise Refused("This account no longer exists.", 404)
    db.execute("DELETE FROM visits WHERE person = ? AND token != ?", (id, digest(keep or "")))


def set_password(id: str, password: str, keep: str | None = None) -> None:
    kept = new_password(password)
    with database() as db:
        put_password(db, id, kept, keep)


def change_own_password(me: Person, old: str, new: str, token: str) -> None:
    try:
        check(me.name, old)
    except Refused as problem:
        raise Refused("That is not your current password.") if problem.status == 422 else problem from None
    set_password(me.id, new, keep=token)


# What admins do


def everyone() -> list[dict]:
    """In the order they were added."""
    with database() as db:
        found = db.execute("SELECT people.id, name, role, COUNT(dataset) FROM people LEFT JOIN owners ON person = people.id GROUP BY people.id ORDER BY added").fetchall()
    return [dict(zip(("id", "name", "role", "tables"), row)) for row in found]


def add(name: str, role: Role, password: str) -> Person:
    kept = new_password(password)
    with database() as db:
        return insert(db, name, role, kept)


def about_someone_else(db: sqlite3.Connection, id: str, by: Person) -> None:
    """Admins can't change their own role or remove themselves. So there is always one left, even when two of them try it on each other."""
    if id == by.id:
        raise Refused("Another admin has to do that for you.", 409)
    if not db.execute("SELECT 1 FROM people WHERE id = ? AND role = 'admin'", (by.id,)).fetchone():
        raise Refused("Only an admin can do that.", 403)
    if not db.execute("SELECT 1 FROM people WHERE id = ?", (id,)).fetchone():
        raise Refused("This account no longer exists.", 404)


def change(id: str, role: Role | None, password: str | None, by: Person) -> None:
    kept = None if password is None else new_password(password)
    with database() as db:
        about_someone_else(db, id, by)
        if role:
            db.execute("UPDATE people SET role = ? WHERE id = ?", (role, id))
            if role != "viewer":
                db.execute("DELETE FROM shares WHERE person = ?", (id,))
        if kept:
            put_password(db, id, kept)


def remove(id: str, by: Person) -> None:
    """Their tables stay, and go to the admin who removed them."""
    with database() as db:
        about_someone_else(db, id, by)
        db.execute("UPDATE owners SET person = ? WHERE person = ?", (by.id, id))
        db.execute("DELETE FROM people WHERE id = ?", (id,))


# Tables


def give(dataset: str, person: Person) -> None:
    with database() as db:
        db.execute("INSERT OR REPLACE INTO owners VALUES (?, ?)", (dataset, person.id))


def forget(dataset: str) -> None:
    with database() as db:
        db.execute("DELETE FROM owners WHERE dataset = ?", (dataset,))
        db.execute("DELETE FROM shares WHERE dataset = ?", (dataset,))


def rights(person: Person, datasets: Iterable[str]) -> dict[str, dict]:
    """The only place that decides who may do what with a table. Tables the person may not see are left out.

    Admins see and change every table. Users see and change their own. Viewers see what is shared with them, and what
    they added while they were a user, and change nothing.
    """
    with database() as db:
        owners = {dataset: owner for dataset, *owner in db.execute("SELECT dataset, people.id, name FROM owners JOIN people ON people.id = person")}
        shares: dict[str, dict] = {}
        for dataset, id, name in db.execute("SELECT dataset, people.id, name FROM shares JOIN people ON people.id = person ORDER BY added"):
            shares.setdefault(dataset, {})[id] = name
    found = {}
    for dataset in datasets:
        (owner, name), shared = owners.get(dataset, (None, None)), shares.get(dataset, {})
        mine = owner == person.id
        change = person.role == "admin" or (person.role == "user" and mine)
        if change or mine or (person.role == "viewer" and person.id in shared):
            found[dataset] = {"owner": name, "mine": mine, "change": change, "shared": list(shared.values()) if change else []}
    return found


def viewers(dataset: str) -> list[dict]:
    """Everyone the table can be shared with, and whether it is."""
    with database() as db:
        found = db.execute("SELECT id, name, EXISTS (SELECT 1 FROM shares WHERE dataset = ? AND person = people.id) FROM people WHERE role = 'viewer' ORDER BY added", (dataset,)).fetchall()
    return [{"id": id, "name": name, "sees": bool(sees)} for id, name, sees in found]


def share(dataset: str, viewer: str, sees: bool) -> None:
    with database() as db:
        db.execute("DELETE FROM shares WHERE dataset = ? AND person = ?", (dataset, viewer))
        if sees and not db.execute("INSERT INTO shares SELECT ?, id FROM people WHERE id = ? AND role = 'viewer'", (dataset, viewer)).rowcount:
            raise Refused("This person is not a viewer any more.", 409)
