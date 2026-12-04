"""Render the framework's 30 Jinja helpers and two filters with controlled inputs."""

import argparse
import asyncio
import csv
from datetime import date
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory

AUDIT = Path(__file__).resolve().parents[1]
PAGES = AUDIT.parents[1] / "src/content/docs"


async def check(output):
    from orionis import Application
    from orionis.metadata import VERSION
    from orionis.session.contracts.session import ISession
    from orionis.session.session import Session
    from orionis.view.contracts.environment import IViewEnvironment
    from orionis.view.exceptions import ViewRouteException

    assert VERSION == "1.10.3"
    root = Path.cwd()
    sys.path.insert(0, str(root))
    lang = root / "resources/lang"
    lang.mkdir(parents=True)
    (lang / "en.json").write_text(
        json.dumps({"hello": "Hi :name", "n": "{0} none|[1,*] :count reports"}), "utf-8"
    )
    app = Application(base_path=root)
    app.withConfigApp(key=secrets.token_bytes(32), cipher="AES-256-GCM", locale="en")
    app.create()
    await app.boot()
    result = []
    try:
        manager = await app.make(IViewEnvironment)
        engine = manager.getJinjaEnvironment()

        async def sample(name, template, expected, description, *, predicate=None):
            slug = "views/filters" if name in {"json", "markdown"} else "views/globals"
            for loc in ("en", "es"):
                body = (PAGES / loc / (slug + ".md")).read_text("utf-8")
                assert re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", body), (
                    name,
                    loc,
                )
            value = await engine.from_string(template).render_async()
            assert predicate(value) if predicate is not None else value == expected, (
                name,
                value,
                expected,
            )
            result.append(
                (
                    "Jinja " + name,
                    "plantilla renderizada con aserción",
                    description,
                    "en/" + slug,
                    "es/" + slug,
                )
            )

        await sample(
            "app",
            "{{ app().config('app.locale') }}",
            "en",
            "app() devuelve la aplicación inicializada y su locale configurado es en.",
        )
        await sample(
            "config",
            "{{ config('missing.key','fallback') }}",
            "fallback",
            "Clave ausente con valor de respaldo devuelve fallback.",
        )
        await sample(
            "cache",
            "{{ cache('web-missing-key', 17) }}",
            "17",
            "Lectura de clave sin valor devuelve 17, el respaldo indicado.",
        )
        await sample(
            "url",
            "{{ url('/report', n=2) }}",
            "/report?n=2",
            "Sin IRequest devuelve ruta relativa con query n=2.",
        )
        await sample(
            "secure_url",
            "{{ secure_url('/report', n=2) }}",
            "/report?n=2",
            "Sin host conserva la ruta relativa y la query.",
        )
        for name in ("asset", "secure_asset"):
            await sample(
                name,
                "{{ " + name + "('brand/logo.png', disk='public') }}",
                None,
                "Con disco público se genera una URL para brand/logo.png; se comprueba su ruta.",
                predicate=lambda value: value.endswith("/brand/logo.png"),
            )
        try:
            await engine.from_string("{{ route('unregistered-probe') }}").render_async()
        except ViewRouteException:
            result.append(
                (
                    "Jinja route",
                    "fallo de plantilla comprobado",
                    "Una ruta sin registro en el router lanzó ViewRouteException al renderizar.",
                    "en/views/globals",
                    "es/views/globals",
                )
            )
        else:
            raise AssertionError("Unknown named route should raise ViewRouteException")
        await sample(
            "request",
            "{{ request() is none }}",
            "True",
            "Sin solicitud HTTP activa, el helper devuelve None.",
        )
        await sample(
            "session",
            "{{ session() is none }}",
            "True",
            "Fuera de la sesión WEB devuelve None.",
        )
        await sample(
            "auth",
            "{{ auth().guest() }}",
            "True",
            "Sin identidad activa, la fachada devuelta informa guest().",
        )
        await sample(
            "old",
            "{{ old('email','fallback') }}",
            "fallback",
            "Sin datos previos, se devuelve el respaldo indicado.",
        )
        await sample(
            "flash",
            "{{ flash('notice','fallback') }}",
            "fallback",
            "Sin sesión, la clave flash ausente devuelve el respaldo.",
        )
        await sample(
            "errors",
            "{{ errors.any() }}:{{ errors.first('email') }}",
            "False:",
            "Fuera del ámbito WEB, any es False y first de una clave ausente es cadena vacía.",
        )
        app.instance(ISession, Session())
        await sample(
            "csrf_token",
            "{{ csrf_token() }}",
            "",
            "Con sesión disponible y sin token previo se obtiene texto vacío.",
        )
        await sample(
            "csrf_field",
            "{{ csrf_field() }}",
            None,
            "El campo contiene un input hidden con valor vacío cuando la sesión aún no tiene token.",
            predicate=lambda v: 'type="hidden"' in v and 'value=""' in v,
        )
        for name in ("trans", "__"):
            await sample(
                name,
                "{{ " + name + "('hello', locale='en', name='Ada') }}",
                "Hi Ada",
                "La plantilla lee el catálogo en inglés e interpola :name con Ada.",
            )
        await sample(
            "choice",
            "{{ choice('n', 2, locale='en') }}",
            "2 reports",
            "Para cantidad 2 selecciona [1,*] e interpola :count.",
        )
        await sample(
            "locale",
            "{{ locale() }}",
            "en",
            "Se obtiene el locale activo del traductor en.",
        )
        await sample(
            "locales",
            "{{ 'en' in locales() }}",
            "True",
            "El catálogo temporal en.json está entre los locales disponibles.",
        )
        await sample(
            "collect",
            "{{ collect('abc').count() }}",
            "1",
            "Una cadena cuenta como un único elemento en la colección resultante.",
        )
        await sample(
            "stringable",
            "{{ stringable('Hello Orionis').slug() }}",
            "hello-orionis",
            "La cadena envuelta produce el slug hello-orionis.",
        )
        await sample(
            "today",
            "{{ today().hour }}:{{ today().minute }}:{{ today().second }}",
            "0:0:0",
            "El inicio del día de la zona configurada presenta hora, minuto y segundo cero.",
        )
        await sample(
            "now",
            "{{ now().to_date_string() }}",
            None,
            "La fecha producida por now se puede interpretar como una fecha ISO.",
            predicate=lambda v: date.fromisoformat(v).isoformat() == v,
        )
        for name in ("encrypt", "decrypt"):
            await sample(
                name,
                "{{ decrypt(encrypt('report:7')) }}",
                "report:7",
                "Se recupera report:7 tras cifrar y descifrar con clave efímera.",
            )
        await sample(
            "dump",
            "{{ dump('sample-410') }}",
            None,
            "El volcado de plantilla contiene marcado HTML y el valor de la sonda.",
            predicate=lambda v: "sample-410" in v and "<" in v,
        )
        await sample(
            "framework_version",
            "{{ framework_version() }}",
            VERSION,
            "El valor renderizado coincide con orionis.metadata.VERSION de la etiqueta.",
        )
        await sample(
            "python_version",
            "{{ python_version() }}",
            None,
            "La versión renderizada empieza con el major.minor del intérprete real.",
            predicate=lambda v: v.startswith(
                f"{sys.version_info.major}.{sys.version_info.minor}"
            ),
        )
        await sample(
            "json",
            "{{ [1,2] | json }}",
            None,
            "El resultado renderizado se decodifica como la lista JSON [1,2].",
            predicate=lambda v: json.loads(v) == [1, 2],
        )
        await sample(
            "markdown",
            '{{ "**Ada**" | markdown }}',
            None,
            "El filtro produce HTML que Jinja escapa por defecto: se observa &lt;strong&gt;.",
            predicate=lambda v: "&lt;strong&gt;Ada&lt;/strong&gt;" in v,
        )
    finally:
        await app.aclose()
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerows(result)
    print(f"{len(result)} Jinja cases passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=lambda s: Path(s).resolve())
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    if args.fixture:
        asyncio.run(check(args.output))
    else:
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "SYSTEMROOT",
                "TEMP",
                "TMP",
                "USERPROFILE",
                "APPDATA",
                "LOCALAPPDATA",
                "COMSPEC",
            }
        }
        with TemporaryDirectory(prefix="orionis-web-jinja-") as tmp:
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    str(Path(__file__).resolve()),
                    str(args.output),
                    "--fixture",
                ],
                cwd=tmp,
                env=env,
                check=True,
            )
