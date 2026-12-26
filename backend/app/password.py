"""`python -m app.password` gives someone a new password, for when no admin can sign in any more."""

from getpass import getpass

from . import people

accounts = people.everyone()
if not accounts:
    print("There are no accounts yet. Start the app to make the first one.")
else:
    print("Accounts:", ", ".join(f"{a['name']} ({a['role']})" for a in accounts))
    name = people.plain(input("Whose password should change? ")).casefold()
    found = [a for a in accounts if a["name"].casefold() == name]
    if not found:
        print("There is no account with this name.")
    else:
        try:
            people.set_password(found[0]["id"], getpass(f"New password, at least {people.SHORTEST} characters. It stays hidden while you type: "))
            print(f"Done. {found[0]['name']} can sign in with the new password.")
        except people.Refused as problem:
            print(problem)
