"""Prepare a clean, pinned ipa2mac workspace and build Qidian locally."""
import argparse
import configparser
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
URL = "https://github.com/noname122021/ipa2mac.git"
BUNDLE = "m.qidian.QDReaderAppStore"
RECIPE = ROOT / "recipes" / (BUNDLE + "@5.9.488.ini")


def prepare(work):
    pin = (ROOT / "upstream/ipa2mac.lock").read_text().strip()
    if not re.fullmatch("[0-9a-f]{40}", pin):
        raise ValueError("上游提交格式错误")
    cache = BUILD / "ipa2mac.git"
    if not cache.exists():
        subprocess.run(["git", "init", "--bare", str(cache)], check=True)
    git = ["git", "--git-dir", str(cache)]
    if subprocess.run(git + ["cat-file", "-e", pin + "^{commit}"],
                      stderr=subprocess.DEVNULL).returncode:
        subprocess.run(git + ["fetch", "--depth=1", URL, pin], check=True)
    subprocess.run(git + ["--work-tree", str(work), "restore", "--source", pin,
                          "--worktree", "--", "engine"], cwd=work, check=True)
    # Isolate git apply from the parent repository and its path prefix.
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    for patch in sorted((ROOT / "patches/ipa2mac").glob("*.patch")):
        subprocess.run(["git", "apply", str(patch)], cwd=work, check=True)
        subprocess.run(["git", "apply", "--reverse", "--check", str(patch)], cwd=work, check=True)
    (work / "recipes").mkdir()
    shutil.copy2(RECIPE, work / "recipes")
    for module in (ROOT / "modules").glob("*.m"):
        shutil.copy2(module, work / "engine/modules")
    sys.path.insert(0, str(work / "engine"))
    import patch_app
    cfg = patch_app.load_recipe(str(RECIPE))
    path = patch_app.resolve_recipe(str(work / "recipes"), BUNDLE, cfg["tested_version"])
    mods = patch_app.collect_modules(cfg, str(work / "engine/modules"))
    recipe = configparser.ConfigParser()
    recipe.read(RECIPE, encoding="utf-8")
    expected = {k for k in recipe["shims"] if recipe.getboolean("shims", k)}
    if not path or cfg["bundle_id"] != BUNDLE or {Path(m).stem for m in mods} != expected:
        raise ValueError("配方或模块不完整")
    print("配方已就绪", Path(path).name, sorted(expected))
    return patch_app


def check_ipa(path):
    if path.suffix != ".ipa":
        raise ValueError("请输入 .ipa 文件")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if any(n.startswith("/") or ".." in n.split("/") for n in names):
            raise ValueError("IPA 路径异常")
        apps = {n.split("/")[1] for n in names if re.match(r"Payload/[^/]+\.app/", n)}
        if len(apps) != 1:
            raise ValueError("IPA 应只包含一个主应用")
        base = "Payload/" + apps.pop() + "/"
        info = plistlib.loads(z.read(base + "Info.plist"))
        version = info.get("CFBundleShortVersionString")
        if info.get("CFBundleIdentifier") != BUNDLE or RECIPE.name != f"{BUNDLE}@{version}.ini":
            raise ValueError("当前仅适配起点读书 5.9.488")
        exe = info["CFBundleExecutable"]
        if "/" in exe or base + exe not in names:
            raise ValueError("IPA 缺少主程序")
        return exe


def verify(app, exe):
    for binary in (app / exe, app / "libshim.dylib"):
        out = subprocess.check_output(["vtool", "-show-build", str(binary)], text=True)
        if "MACCATALYST" not in out.upper():
            raise ValueError(f"平台标记异常 {binary}")
    deps = subprocess.check_output(["otool", "-L", str(app / exe)], text=True)
    if "@executable_path/libshim.dylib" not in deps:
        raise ValueError("缺少 libshim 依赖")
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--check", action="store_true", help="仅验证引擎、补丁和配方")
    choice.add_argument("ipa", nargs="?", type=Path)
    args = parser.parse_args()
    if args.ipa:
        exe = check_ipa(args.ipa)
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            raise ValueError("构建需要 Apple Silicon Mac 和原生 arm64 Python")
        for tool in ("clang", "vtool", "lipo", "otool", "install_name_tool", "codesign", "xattr"):
            if not shutil.which(tool):
                raise ValueError(f"缺少工具 {tool}")
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        engine = prepare(Path(tmp))
        if args.check:
            return
        dist = ROOT / "dist"
        dist.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dist) as staging:
            app = Path(engine.patch_app(str(args.ipa.absolute()), staging))
            verify(app, exe)
            dest = dist / app.name
            if dest.exists():
                raise ValueError(f"请先移走已有产物 {dest}")
            app.rename(dest)
            print("已生成", dest)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        sys.exit(f"失败 {error}")
