"""Read-only preflight. Never download or execute upstream packages here."""
import os
from release import DEST, current, api, key, snapshot, supports_owner


def supports_menu(data):
    import base64
    from release import CHI
    tray = api(CHI, "contents/gui/include/controllertray.h?ref=" + data["chiaki_commit"])
    code = base64.b64decode(tray["content"])
    return b'#include "menuapi.h"' in code and b'menuApi.start(' in code and b'SetMenuState(' in code


def main():
    data = snapshot()
    releases = api(DEST, "releases?per_page=20")
    latest = next((r for r in releases if not r["draft"] and not r["prerelease"]), None)
    needed = not current(data, latest)
    if needed and not (supports_owner(data) and supports_menu(data)):
        print("Waiting for matching OBS and Chiaki controller releases")
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                print("needed=false", file=out)
        return
    print("New or incomplete bundle" if needed else "Already current", key(data))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            print("## " + ("Updates detected" if needed else "Already current"), file=out)
            for component in ("obs", "chiaki"):
                print(f"- {component}: {data[component+'_tag']} / {data[component+'_commit']}", file=out)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            print("fingerprint=" + key(data), file=out)
            for name in ("obs_commit", "chiaki_commit"):
                print(name + "=" + data[name], file=out)
            print("needed=" + str(needed).lower(), file=out)


if __name__ == "__main__":
    main()
