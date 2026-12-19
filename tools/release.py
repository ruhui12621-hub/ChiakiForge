"""Build on Windows. Read three upstream repositories, write only ChiakiForge."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import urllib.request
import zipfile

OWNER = "ruhui12621-hub"
DEST = OWNER + "/ChiakiForge"
PAD = OWNER + "/padforge"
CHI = OWNER + "/chiaki-ng-controller"
OBS = OWNER + "/obs-studio"
OUT = Path("dist")
BUNDLE = "ChiakiForge-Windows-x64.zip"


def api(repo, path):
    request = urllib.request.Request("https://api.github.com/repos/" + repo + "/" + path)
    if os.getenv("GH_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    with urllib.request.urlopen(request, timeout=40) as response:
        return json.load(response)


def pick(release, pattern):
    matches = [a for a in release["assets"] if re.fullmatch(pattern, a["name"])]
    if len(matches) != 1:
        raise ValueError("Expected one asset matching " + pattern)
    a = matches[0]
    if a["state"] != "uploaded" or not re.fullmatch(r"sha256:[0-9a-f]{64}", a["digest"] or ""):
        raise ValueError("Incomplete release or missing SHA-256")
    return {k: a[k] for k in ("id", "name", "size", "digest", "browser_download_url")}


def tag_commit(repo, tag):
    obj = api(repo, "git/ref/tags/" + tag)["object"]
    if obj["type"] == "tag":
        obj = api(repo, "git/tags/" + obj["sha"])["object"]
    if obj["type"] != "commit" or not re.fullmatch(r"[0-9a-f]{40}", obj["sha"]):
        raise ValueError("Expected a release commit for " + repo)
    return obj["sha"]


def snapshot():
    pad = api(PAD, "releases/latest")
    chi = api(CHI, "releases/tags/latest")
    obs = api(OBS, "releases/latest")
    if any(r.get("draft") or r.get("prerelease") for r in (pad, chi, obs)):
        raise ValueError("Expected three published, stable releases")
    if not re.fullmatch(r"[0-9A-Za-z._-]+", obs["tag_name"]):
        raise ValueError("Unexpected OBS version")
    version = pad["tag_name"]
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Unexpected PadForge version")
    return {
        "launcher": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "pad_tag": version, "chiaki_tag": chi["tag_name"],
        "obs_tag": obs["tag_name"],
        "obs_commit": tag_commit(OBS, obs["tag_name"]),
        "chiaki_commit": tag_commit(CHI, "latest"),
        "pad_commit": tag_commit(PAD, version),
        "obs": pick(obs, r"OBS-Studio-Windows-x64\.zip"),
        "pad": pick(pad, rf"PadForge-{re.escape(version)}-win-x64-lite\.zip"),
        "chiaki": pick(chi, r"chiaki-ng-Windows-x64\.zip"),
        "source": pick(chi, r"chiaki-ng-Windows-Source\.zip")
    }


def supports_owner(data):
    # During rollout either upstream can finish first. Check the exact release
    # sources instead of assuming chronological tags or using branch HEAD.
    import base64
    for repo, path, commit, marker in (
        (OBS, "frontend/widgets/OBSBasic.cpp", data["obs_commit"], b"StartChiakiController();"),
        (CHI, "gui/src/main.cpp", data["chiaki_commit"], b'"parent-pid"'),
        (CHI, "gui/src/qmlbackend.cpp", data["chiaki_commit"], b"QmlBackend::startObsConnection"),
    ):
        blob = api(repo, f"contents/{path}?ref={commit}")
        if marker not in base64.b64decode(blob["content"]):
            return False
    return True


def key(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:20]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url, path):
    subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                    "--proto", "=https", "--retry", "3", "--max-time", "900",
                    "--output", str(path), url], check=True)


def download(asset, repo):
    url = asset["browser_download_url"]
    if not url.startswith("https://github.com/" + repo + "/releases/download/"):
        raise ValueError("Unexpected release origin")
    path = OUT / asset["name"]
    if not path.exists():
        fetch(url, path)
    if path.stat().st_size != asset["size"] or "sha256:" + sha(path) != asset["digest"]:
        raise ValueError("Release changed or corrupt: " + path.name)
    return path


def unpack(archive, dest, exe):
    seen = set()
    with zipfile.ZipFile(archive) as z:
        if sum(x.file_size for x in z.infolist()) > 4 * 1024**3:
            raise ValueError("Unexpected expanded size")
        for entry in z.infolist():
            name = entry.filename
            path = PurePosixPath(name)
            if (not path.parts or path.is_absolute() or "\\" in name or ":" in name
                    or any(part in (".", "..") or part.endswith((" ", ".")) or
                           re.fullmatch(r"(?i)(con|aux|prn|nul|com\d|lpt\d)(\..*)?", part)
                           for part in path.parts)
                    or stat.S_ISLNK(entry.external_attr >> 16)
                    or str(path).casefold() in seen):
                raise ValueError("Unsafe or ambiguous archive entry: " + name)
            seen.add(str(path).casefold())
            target = dest.joinpath(*path.parts)
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    matches = [p for p in dest.rglob("*") if p.name.casefold() == exe.casefold() and p.is_file()]
    if len(matches) != 1:
        raise ValueError("Expected a unique " + exe)
    return matches[0]


def controller_source(source):
    archive = re.search(r"(?m)^Source archive: (chiaki-ng-windows-source-([a-f0-9]{40})-[0-9]+-[0-9]+\.zip)$", source)
    if not archive or f"Commit: https://github.com/{CHI}/tree/{archive[2]}" not in source.splitlines():
        raise ValueError("Missing controller build provenance")
    return archive


def build(data):
    base = OUT / "ChiakiForge"
    base.mkdir()
    pad = unpack(download(data["pad"], PAD), base / "PadForge", "PadForge.exe")
    chi = unpack(download(data["chiaki"], CHI), base / "Chiaki", "chiaki.exe")
    obs = unpack(download(data["obs"], OBS), base / "OBS", "obs64.exe")
    if not (obs.parent / "obs.dll").is_file():
        raise ValueError("Missing OBS runtime")
    source = (chi.parent / "SOURCE.txt").read_text(encoding="utf-8-sig")
    archive = controller_source(source)
    if archive[2] != data["chiaki_commit"]:
        raise ValueError("Chiaki binary differs from the tested commit")
    archived = pick(api(CHI, "releases/tags/windows-source-archive"), re.escape(archive[1]))
    if archived["digest"] != data["source"]["digest"]:
        raise ValueError("Chiaki binary/source mismatch. Retry after upstream finishes publishing.")
    for name in ["COPYING", "THIRD-PARTY-NOTICES.txt", "MODIFICATIONS.txt"]:
        if not (chi.parent / name).is_file():
            raise ValueError("Missing " + name)
    fetch("https://raw.githubusercontent.com/" + PAD + "/" + data["pad_commit"] + "/LICENSE",
          base / "PadForge-LICENSE.txt")
    shutil.copyfile("README.md", base / "README.md")
    shutil.copyfile("LICENSE", base / "Launcher-LICENSE.txt")
    hashes = {"Pad": sha(pad), "Chiaki": sha(chi), "Obs": sha(obs)}
    pins = OUT / "Pins.cs"
    pins.write_text("static class Pins {\n" + "".join(
        f'public const string {name} = "{h}";\n' for name, h in hashes.items()) + "}\n")
    launcher = base / "ChiakiForge.exe"
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([csc, "/nologo", "/platform:x64", "/optimize+", "/codepage:65001",
                    "/r:System.Management.dll", "/out:" + str(launcher), Path("src/Launcher.cs"), pins], check=True)
    subprocess.run([launcher, "--check"], check=True)
    manifest = {**data, "executables": {**hashes, "Launcher": sha(launcher)}}
    (base / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    bundle = OUT / BUNDLE
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(base.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(OUT))
    with zipfile.ZipFile(bundle) as z:
        if z.testzip():
            raise ValueError("Bundle CRC failure")
    return manifest


def gh(*args):
    subprocess.run(["gh", "release", *args, "--repo", DEST], check=True)


def current(data, release):
    if not release or "<!-- build:" + key(data) + " -->" not in (release["body"] or ""):
        return False
    assets = {a["name"]: a for a in release["assets"] if a["state"] == "uploaded" and a["size"] > 0}
    if BUNDLE not in assets or "SHA256SUMS.txt" not in assets:
        return False
    for name in ("pad", "chiaki", "source", "obs"):
        item = data[name]
        if assets.get(item["name"], {}).get("digest") != item["digest"]:
            return False
    return True


def require_tested(data, tested):
    if not tested or key(data) != tested:
        raise ValueError("Release inputs changed since the Windows integration test. Run sync again.")


def main():
    publish = sys.argv[1:] == ["--publish"]
    if publish and (os.getenv("GITHUB_REPOSITORY") != DEST or os.getenv("GITHUB_REF") != "refs/heads/main"):
        raise ValueError("Publishing restricted to ChiakiForge main")
    data = snapshot()
    fingerprint = key(data)
    marker = "<!-- build:" + fingerprint + " -->"
    if publish:
        require_tested(data, os.getenv("TESTED_KEY"))
        releases = api(DEST, "releases?per_page=20")
        latest = next((r for r in releases if not r["draft"] and not r["prerelease"]), None)
        if current(data, latest):
            print("Already current:", fingerprint)
            return
    OUT.mkdir(exist_ok=True)
    manifest = build(data)
    if not publish:
        return
    source = download(data["source"], CHI)
    files = [OUT / BUNDLE, OUT / data["pad"]["name"], OUT / data["chiaki"]["name"], source, OUT / data["obs"]["name"]]
    sums = OUT / "SHA256SUMS.txt"
    sums.write_text("".join(f"{sha(p)}  {p.name}\n" for p in files), encoding="ascii")
    files.append(sums)
    run = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
    tag = "build-" + run
    version, commit = data["pad_tag"], manifest["chiaki_commit"]
    notes = OUT / "notes.md"
    notes.write_text(f"""[下载完整启动包 / Download bundle](https://github.com/{DEST}/releases/download/{tag}/{BUNDLE})

完整解压后运行 ChiakiForge.exe，托盘启动 PadForge Lite 并打开 OBS。OBS 自动启动手柄版 Chiaki，退出最后一个关联 OBS 时请求已连接的 PS5 待机并退出 Chiaki。首次使用需完成驱动安装和主机配对。

连接主机后，在 OBS 单画面全屏投影中移动鼠标显示控制栏。左键拖动画面模拟触控板，PS 支持短按和长按。窗口投影和多画面投影不启用此功能。若已有旧版 OBS 或 Chiaki 正在运行，请先退出再启动整合包。

- [PadForge Lite {version}](https://github.com/{PAD}/releases/tag/{version}) · PadForge Contributors · CC BY-NC-SA 4.0
- [OBS Studio {data["obs_tag"]}](https://github.com/{OBS}/releases/tag/{data["obs_tag"]}) · [源码](https://github.com/{OBS}/tree/{data["obs_commit"]}) · GPL v2 or later
- [chiaki-ng-controller {commit[:8]}](https://github.com/{CHI}/tree/{commit}) · AGPL v3 with OpenSSL permission · [Matching source](https://github.com/{DEST}/releases/download/{tag}/{source.name})

原始 ZIP 未改动。各组件独立授权，详见包内许可文件。请勿将 GitHub 自动生成的源码包当作启动包。

{marker}""", encoding="utf-8")
    if snapshot() != data:
        raise ValueError("Upstream changed during packaging")
    gh("create", tag, "--draft", "--target", data["launcher"], "--title",
       f"ChiakiForge · PadForge Lite {version} + Chiaki Controller {commit[:8]} + OBS {data['obs_tag']}", "--notes-file", str(notes))
    gh("upload", tag, *map(str, files))
    release = next(r for r in api(DEST, "releases?per_page=20") if r["tag_name"] == tag)
    if {a["name"]: a["digest"] for a in release["assets"]} != {p.name: "sha256:" + sha(p) for p in files}:
        raise ValueError("Uploaded files do not match local checksums")
    if api(DEST, "commits/main")["sha"] != data["launcher"] or snapshot() != data:
        raise ValueError("Newer build available, leaving this release unpublished")
    gh("edit", tag, "--draft=false", "--latest")


if __name__ == "__main__":
    main()
