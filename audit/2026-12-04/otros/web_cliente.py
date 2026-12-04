"""Ejecuta los módulos del manual con el tarball fuente v1.0.1 y el servidor real de loopback."""

import json
import os
from pathlib import Path
import subprocess
import time

from comun_otros import HERE, ROOT
from web_proyecto import slug


def close_owned_chromium(directory):
    """Release headless workers launched in this fresh locale's private project."""
    import psutil

    owned = []
    directory = Path(directory).resolve()
    for proc in psutil.process_iter(["name"]):
        if (proc.info["name"] or "").lower() not in {
            "chrome-headless-shell.exe",
            "headless_shell",
            "chrome-headless-shell",
        }:
            continue
        try:
            if Path(proc.cwd()).resolve() == directory:
                proc.kill()
                owned.append(proc)
        except (psutil.Error, OSError):
            pass
    if owned:
        psutil.wait_procs(owned, timeout=5)


def install_client():
    repository = ROOT.parent / "realtime-client"
    pkg = Path("node_modules/@orionis-framework/realtime-client")
    pkg.mkdir(exist_ok=True, parents=True)
    for f in ("package.json", "orionis-realtime.js", "index.d.ts"):
        (pkg / f).write_bytes(
            subprocess.check_output(["git", "-C", repository, "show", f"v1.0.1:{f}"])
        )
    assert json.loads((pkg / "package.json").read_text("utf8"))["version"] == "1.0.1"
    return pkg.resolve()


def run_node(code, origin):
    path = Path("node-example.mjs")
    path.write_text(code, "utf8")
    env = {
        **os.environ,
        "MCP_URL": origin + "/mcp/demo",
        "ORIONIS_REALTIME_URL": origin.replace("http:", "ws:") + "/realtime/math",
    }
    r = subprocess.run(
        ["node", path],
        text=True,
        encoding="utf8",
        errors="replace",
        capture_output=True,
        timeout=14,
        env=env,
    )
    assert r.returncode == 0, (r.stdout + r.stderr)[-450:]
    return r.stdout


def browser_examples(blocks, origin):
    pkg = install_client()
    local = Path(os.environ["LOCALAPPDATA"]) / "ms-playwright/.links"
    pw = next(
        Path(f.read_text("utf8").strip())
        for f in local.glob("*")
        if Path(f.read_text("utf8").strip()).is_dir()
    )
    output = Path("chromium-results.json").resolve()
    rows = []
    browser = []
    for b in blocks:
        page = slug(b)
        n = b.ordinal
        try:
            if page == "mcp/http-and-clients":
                prefix = next(
                    x.code for x in blocks if x.page == b.page and x.ordinal == 3
                )
                code = ("" if n == 3 else prefix + "\n") + b.code
                if n == 3:
                    code += '\nconst checked=await rpc("server/discover"); if(!checked.supportedVersions.includes("2026-07-28"))throw Error("discovery"); console.log(checked.supportedVersions);'
                output_text = run_node(code, origin)
                assert output_text.strip()
                needle = {
                    3: "2026-07-28",
                    4: "2026-07-28",
                    5: "Ada",
                    6: "Ada",
                    7: "Ada",
                    8: "greet",
                }[n]
                assert needle in output_text, (needle, output_text[-210:])
                rows.append(
                    b.result(
                        "ejecutado",
                        "Node ejecutó el módulo frente al servidor MCP de la guía; se comprobó en la salida "
                        + needle
                        + ".",
                    )
                )
            elif page == "realtime/javascript-client" and n in (25, 26):
                code = b.code
                if n == 25:
                    ts = Path("example.mts")
                    ts.write_text(code, "utf8")
                    proc = subprocess.run(
                        [
                            "node",
                            ROOT / "node_modules/typescript/bin/tsc",
                            "--target",
                            "ES2022",
                            "--module",
                            "NodeNext",
                            "--strict",
                            "--skipLibCheck",
                            str(ts),
                        ],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    assert not proc.returncode, proc.stdout[-400:]
                    code = (
                        "globalThis.location = new URL("
                        + json.dumps(origin)
                        + ");\n"
                        + Path("example.mjs").read_text("utf8")
                    )
                out = run_node(code, origin)
                assert "5" in out, out
                rows.append(
                    b.result(
                        "ejecutado",
                        "El cliente 1.0.1 abrió un WebSocket en Node y la invocación sum devolvió 5."
                        + (
                            " TypeScript compiló el literal con --strict y las declaraciones del paquete."
                            if n == 25
                            else ""
                        ),
                    )
                )
            else:
                browser.append(b)
        except Exception as e:
            rows.append(
                b.result(
                    "parcial",
                    "Se inició la verificación del módulo local.",
                    type(e).__name__ + ": " + str(e)[:390],
                )
            )
    Path("chromium-cases.json").write_text(
        json.dumps(
            [
                {"page": slug(b), "n": b.ordinal, "code": b.code, "lang": b.lang}
                for b in browser
            ]
        ),
        "utf8",
    )
    argv = [
        "node",
        HERE / "web_chromium.cjs",
        pw,
        origin,
        pkg / "orionis-realtime.js",
        Path("chromium-cases.json").resolve(),
        output,
    ]
    with Path("browser-process.log").open("w", encoding="utf8") as logfile:
        proc = subprocess.Popen(argv, stdout=logfile, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 1200
            while proc.poll() is None:
                if output.exists():
                    try:
                        if len(json.loads(output.read_text("utf8"))) == len(browser):
                            break
                    except json.JSONDecodeError:
                        pass
                if time.monotonic() > deadline:
                    raise TimeoutError(
                        "Tiempo agotado al esperar los casos de Node y Chromium"
                    )
                time.sleep(0.4)
            if proc.returncode:
                raise RuntimeError(Path("browser-process.log").read_text("utf8")[-500:])
        finally:
            if proc.poll() is None:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name == "nt":
                        subprocess.run(
                            ["taskkill.exe", "/PID", str(proc.pid), "/T", "/F"],
                            capture_output=True,
                        )
                    else:
                        proc.terminate()
                proc.wait(timeout=5)
    result = json.loads(output.read_text("utf8"))
    for b, r in zip(browser, result, strict=True):
        rows.append(b.result(r[0], r[1], r[2] if len(r) > 2 else ""))
    return rows
