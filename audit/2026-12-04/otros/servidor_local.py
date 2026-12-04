"""Start the guide's real HTTP routes and exercise them through a private TLS proxy."""

from contextlib import contextmanager
from io import BytesIO
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from zipfile import ZipFile
from comun_otros import ROOT, page_blocks
from comun import page_blocks as py
from repetir import git, historical
from reactor_otros import BLANK


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def execute(argv, base, env, timeout=60):
    p = subprocess.run(
        argv,
        cwd=base,
        env=env,
        capture_output=True,
        encoding="utf8",
        errors="replace",
        timeout=timeout,
    )
    if p.returncode:
        raise RuntimeError(
            " ".join(str(x) for x in argv[:4])
            + " rc="
            + str(p.returncode)
            + " "
            + (p.stderr or p.stdout)[-450:]
        )
    return p.stdout


def stop(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True
        )
    else:
        import signal

        os.killpg(proc.pid, signal.SIGTERM)
    proc.wait(timeout=20)


@contextmanager
def service(base, locale, reactor_argv=None):
    with ZipFile(
        BytesIO(
            git(
                ROOT.parent / "skeleton/skeleton-blank",
                "archive",
                "--format=zip",
                BLANK,
            )
        )
    ) as z:
        z.extractall(base)
    namespace = {}
    exec(historical("app_environment"), namespace)
    env = namespace["app_environment"]()
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf8")
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]

    def write(name, data):
        f = base / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(data, "utf8")

    cfg = (
        "APP_KEY="
        + "a" * 32
        + '\nCORS_ALLOW_ORIGINS=list:[]\nALLOWED_HOSTS=list:["localhost","127.0.0.1","app.example.com"]\n'
    )
    cfg += next(b.code for b in page_blocks(locale + "/mail") if b.lang == "dotenv")
    cfg += next(b.code for b in page_blocks(locale + "/storage") if b.lang == "dotenv")
    write(".env", cfg)
    mail = py(locale + "/mail")
    storage = py(locale + "/storage")
    exceptions = py(locale + "/exceptions/handling-exceptions")
    write("app/http/controllers/welcome_mail_controller.py", mail[0].code)
    write("app/http/controllers/report_controller.py", storage[1].code)
    write("app/exceptions/handler.py", exceptions[1].code)
    write(
        "routes/api.py",
        "\n".join(
            [
                mail[1].code,
                storage[2].code,
                exceptions[2].code,
                py(locale + "/deployment/reverse-proxies")[0].code,
            ]
        ),
    )
    hp = port()
    local = f"http://127.0.0.1:{hp}"
    args = [
        sys.executable,
        "-B",
        "-m",
        "granian",
        "--interface",
        "asgi",
        "--host",
        "127.0.0.1",
        "--port",
        str(hp),
        "--workers",
        "1",
        "--loop",
        "auto",
        "--no-reload",
        "--log-level",
        "info",
        "--static-path-mount",
        str(base / "storage/app/public"),
        "--static-path-route",
        "/static",
        "--static-path-dir-to-file",
        "index.html",
        "bootstrap.app:app",
    ]
    log = (base / "server.log").open("wb")
    if reactor_argv:
        args = [sys.executable, *reactor_argv[1:]]
        args[args.index("--port") + 1] = str(hp)
        args.extend(["--host", "127.0.0.1"])
    proc = subprocess.Popen(
        args,
        cwd=base,
        env=env,
        stdout=log,
        stderr=log,
        start_new_session=os.name != "nt",
    )
    try:
        curl = shutil.which("curl.exe" if os.name == "nt" else "curl")
        for _ in range(180):
            if proc.poll() is not None:
                raise RuntimeError(
                    (base / "server.log").read_text("utf8", errors="replace")[-1600:]
                )
            try:
                answer = execute(
                    [
                        curl,
                        "--noproxy",
                        "*",
                        "-fsS",
                        "-H",
                        "Accept: application/json",
                        local + "/up",
                    ],
                    base,
                    env,
                    4,
                )
                assert "Online" in answer
                break
            except (RuntimeError, subprocess.TimeoutExpired):
                time.sleep(0.25)
        else:
            raise RuntimeError(
                "Sin /up en Granian: "
                + (base / "server.log").read_text("utf8", errors="replace")[-600:]
            )
        yield env, local, curl
    finally:
        stop(proc)
        log.close()


@contextmanager
def proxy(base, locale, env, local):
    nginx = shutil.which("nginx")
    tlsport = port()
    plainport = port()
    b = next(x for x in page_blocks(locale + "/deployment/linux") if x.lang == "nginx")
    doc = b.code.replace("listen 80;", f"listen 127.0.0.1:{plainport};").replace(
        "listen 443 ssl;", f"listen 127.0.0.1:{tlsport} ssl;"
    )
    doc = (
        doc.replace("127.0.0.1:8000", local.split("//")[1])
        .replace("/etc/nginx/tls/orionis-fullchain.pem", "audit.crt")
        .replace("/etc/nginx/tls/orionis-privkey.pem", "audit.key")
    )
    # Both the certificate and key are generated for the private project only.
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    from datetime import datetime, timezone, timedelta

    now = datetime.now(timezone.utc)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "app.example.com")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=2))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("app.example.com")]), False
        )
        .sign(key, hashes.SHA256())
    )
    (base / "audit.crt").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (base / "audit.key").write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    (base / "logs").mkdir(exist_ok=True)
    (base / "temp").mkdir(exist_ok=True)
    (base / "nginx.conf").write_text(
        "daemon off; master_process off; events {} http {\n" + doc + "\n}", "utf8"
    )
    opts = [nginx, "-p", base.as_posix() + "/", "-c", "nginx.conf"]
    execute(opts + ["-t"], base, env)
    stream = (base / "nginx.log").open("wb")
    proc = subprocess.Popen(
        opts,
        cwd=base,
        env=env,
        stdout=stream,
        stderr=stream,
        start_new_session=os.name != "nt",
    )
    try:
        for _ in range(100):
            try:
                with socket.create_connection(("127.0.0.1", tlsport), timeout=0.25):
                    break
            except OSError:
                time.sleep(0.15)
        else:
            raise RuntimeError(
                (base / "logs/error.log").read_text(errors="replace")[-400:]
            )
        yield (
            [
                "--resolve",
                f"app.example.com:{tlsport}:127.0.0.1",
                "--cacert",
                str(base / "audit.crt"),
            ],
            f"https://app.example.com:{tlsport}",
        )
    finally:
        stop(proc)
        stream.close()


if __name__ == "__main__":
    import shlex
    from tempfile import TemporaryDirectory
    from comun_otros import HERE, save
    from repetir import check_origin

    check_origin(ROOT.parent / "framework")
    observations = []
    for locale in ("en", "es"):
        block = next(
            b
            for b in page_blocks(locale + "/deployment")
            if b.lang == "shell" and "serve --interface asgi --port" in b.code
        )
        with TemporaryDirectory(ignore_cleanup_errors=True) as directory:
            with service(Path(directory), locale, shlex.split(block.code)):
                observations.append(
                    block.result(
                        "ejecutado",
                        "Se inició reactor serve --interface asgi --log con puerto disponible y host de loopback. Granian completó el arranque, curl obtuvo HTTP 200 de /up y se detuvo el proceso de ensayo.",
                    )
                )
    save(HERE / "servidor.tsv", observations)
