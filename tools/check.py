"""Read-only preflight. Never download or execute upstream packages here."""
import os
from release import DEST, current, api, key, snapshot


def main():
    data = snapshot()
    releases = api(DEST, "releases?per_page=20")
    latest = next((r for r in releases if not r["draft"] and not r["prerelease"]), None)
    needed = not current(data, latest)
    print("New or incomplete bundle" if needed else "Already current", key(data))
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            print("needed=" + str(needed).lower(), file=out)


if __name__ == "__main__":
    main()
