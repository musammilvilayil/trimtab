"""Signing in, and managing people. The rest of the web service asks here who is calling."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from . import people, store
from .people import Person, Role

COOKIE = "trimtab"


def signed_in(request: Request, response: Response) -> Person:
    # Pages from another program on this computer get the same cookies, because browsers ignore the port.
    if request.method != "GET" and request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        raise HTTPException(403, "This came from another website.")
    person = people.visitor(request.cookies.get(COOKIE))
    if not person:
        raise HTTPException(401, "Please sign in.")
    response.headers["Cache-Control"] = "no-store"  # the next person at this computer may see other tables
    return person


Me = Annotated[Person, Depends(signed_in)]


def admin(me: Me) -> None:
    if me.role != "admin":
        raise HTTPException(403, "Only an admin can do that.")


door = APIRouter(prefix="/api")  # the only things that work without signing in
api = APIRouter(prefix="/api", dependencies=[Depends(signed_in)])
staff = APIRouter(prefix="/api/people", dependencies=[Depends(admin)])

Password = Annotated[str, Field(max_length=people.LONGEST)]


class SignIn(BaseModel):
    name: str = Field(max_length=100)
    password: Password


class NewPassword(BaseModel):
    old: Password
    new: Password


class NewPerson(SignIn):
    role: Role


class Change(BaseModel):
    role: Role | None = None
    password: Password | None = None


def let_in(person: Person, request: Request, response: Response) -> Person:
    """The cookie ends when the browser is closed."""
    response.set_cookie(COOKIE, people.let_in(person), httponly=True, samesite="strict", secure=request.url.scheme == "https")
    return person


@door.get("/me")
def me(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    person = people.visitor(request.cookies.get(COOKIE))
    return {"person": person, "first": not person and people.nobody_yet()}


@door.post("/first-admin", status_code=201)
def first_admin(body: SignIn, request: Request, response: Response):
    return let_in(people.first_admin(body.name, body.password, [d["id"] for d in store.every()]), request, response)


@door.post("/sign-in")
def sign_in(body: SignIn, request: Request, response: Response):
    return let_in(people.check(body.name, body.password), request, response)


@door.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response):
    people.sign_out(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE)


@api.put("/me/password", status_code=204)
def change_own_password(body: NewPassword, me: Me, request: Request):
    people.change_own_password(me, body.old, body.new, request.cookies[COOKIE])


@staff.get("")
def everyone():
    return people.everyone()


@staff.post("", status_code=201)
def add(body: NewPerson):
    return people.add(body.name, body.role, body.password)


@staff.patch("/{id}", status_code=204)
def change(id: str, body: Change, me: Me):
    people.change(id, body.role, body.password, me)


@staff.delete("/{id}", status_code=204)
def remove(id: str, me: Me):
    people.remove(id, me)
