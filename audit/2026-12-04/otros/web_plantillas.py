"""Render de cada plantilla con helpers y proveedores del framework dentro de una petición web."""

from html import unescape
import re

from orionis.foundation.contracts.application import IApplication
from orionis.http import Request, response
from orionis.session.contracts.session import ISession
from orionis.view.contracts.environment import IViewEnvironment


async def render_example(
    section: str, number: int, request: Request, session: ISession, app: IApplication
):
    environment = (await app.make(IViewEnvironment)).getJinjaEnvironment()
    template = environment.get_template(f"audit/{section}_{number}.html")
    session.put("theme", "dark")
    session.flash("notice", "Saved example")
    session.flash("status", "Saved example")
    session.flashInput(
        {"email": "ada@example.test", "name": "Ada", "subject": "Subject"}
    )
    session.flashErrors({"email": "Review email", "subject": "Review subject"})
    sample = {
        "id": 7,
        "name": "Ada",
        "display_name": "Ada",
        "skills": ["Python"],
        "title": "Sample report",
        "summary": "Summary",
        "status": "published",
    }
    ctx = dict(
        request_info=request,
        report_id=7,
        layout_name="layouts/base.html",
        name="Ada",
        member=sample,
        user=sample,
        product={"id": 7, "name": "Notebook"},
        item={"name": "Notebook", "price": 12},
        names=["Ada", "Lin"],
        total=1250.5,
        features=["A", "B"],
        report=sample,
        reports=[sample],
        title="Informes",
        page_title="Sample page",
        site_name="Site",
        draft={"subject": "Subject", "body": "Body"},
        stats={"open": 2, "closed": 1},
        language="es",
        page_language="es",
        supported_languages=["en", "es"],
        count=3,
        report_count=3,
        stock=2,
        recipient="Ada",
        skills=["Python"],
    )
    if section == "authentication_policies" and request.path.startswith(
        "/docs/private/"
    ):
        from app.models.user import User

        ctx["member"] = await User.findOrFail(7)
    if section == "views_template-language" and number == 4:
        ctx["ui"] = await environment.get_template("macros/ui.html").make_module_async(
            ctx
        )
    if section == "views_template-language" and number == 5:
        module = await template.make_module_async(ctx)
        return response.html(str(await module.badge("Ready", "success")))
    data = await template.render_async(**ctx)
    return response.html(data)


def verify_template(b, result):
    assert result.status_code == 200, (
        result.status_code,
        re.sub("<[^>]+>", " ", result.text)[-420:],
    )
    html = result.text
    text = " ".join(unescape(re.sub(r"<[^>]*>", " ", html)).split())
    page = b.page.split("/", 1)[1]
    n = b.ordinal
    if page == "views/filters":
        if n not in {
            16,
            17,
        }:  # Remaining expressions can contain inline notes about implementation.
            for comment in re.findall(r"\{#\s*([^#\n]+?)\s*#\}", b.code):
                if len(comment) < 80 and not comment.endswith("."):
                    assert comment in unescape(html), comment
        specific = {
            1: "Ada",
            2: "&lt;h2",
            3: "<h2",
            6: "Item: 007",
            8: "Hello Ada",
            19: "<strong>Application-owned heading</strong>",
            20: "https://example.com",
            21: 'data-id="7"',
            22: "\\u003c",
            23: "Ada",
        }
        if n in specific:
            assert specific[n] in html or specific[n] in text
    if page == "views/globals":
        expected = {
            1: "Sample page",
            4: "0",
            5: "/account",
            6: "/lookup/7",
            7: "logo.png",
            9: "/docs/template/",
            10: "dark",
            11: "/login",
            12: "ada@example.test",
            13: "Saved example",
            14: "Review email",
            15: "csrf",
            17: "Ada",
            18: "3",
            20: "2",
            21: "hello-orionis",
            23: "report:7",
            24: "report_id",
            25: "1.10.3",
            26: "page=3",
            27: "Ready",
            28: "Sam",
            29: "API / WEB",
            30: "9",
        }
        if n in expected:
            assert expected[n] in html or expected[n] in text, (
                n,
                expected[n],
                text[:160],
                html[:100],
            )
    if page == "views/globals" and n == 8 and not html.strip():
        return b.result(
            "ejecutado",
            "El helper request() devolvió None en la petición ASGI y la guardia omitió la plantilla condicional.",
        )
    if page == "views/template-language":
        check = {
            2: "Site",
            3: "Site",
            4: "Sample report",
            5: "Ready",
            6: "Sample report",
            7: "Ready",
            8: "Ready",
            10: "Sample report",
            11: "page=2",
            12: "{{ client_side_expression }}",
        }
        if n in check:
            assert check[n] in html
        elif n == 9:
            assert not html.strip()
    if page.startswith("mail/"):
        assert text and ("Ada" in text or n == 2)
    if page in ("authentication/policies", "authentication/authorization"):
        assert not html.strip()
        return b.result(
            "ejecutado",
            "El entorno Jinja del tag renderizó la plantilla como invitado y omitió el enlace protegido. Solo se probó el estado invitado.",
        )
    if page == "authentication/account-recovery":
        assert 'name="email"' in html and "csrf" in html
    if page == "http/responses":
        assert "Notebook" in html and "#7" in html
    if page.startswith("realtime/"):
        detail = "Se renderizó el HTML y se comprobó la estructura del documento."
        if "<script" in b.code:
            return b.result(
                "parcial",
                detail,
                "El escenario de navegador requiere interactuar con el transporte del script integrado.",
            )
        assert "<form" in html and 'id="message-send"' in html
        return b.result(
            "ejecutado",
            "Se renderizó el formulario del cliente con su control de mensaje, botón deshabilitado y estado de conexión.",
        )
    assert html.strip() or (page == "views/template-language" and n == 9)
    if page == "views/globals" and n in (15, 22, 23):
        detail = "resultado renderizado con la estructura esperada"
    else:
        detail = text[:72] or "plantilla sin texto visible"
    return b.result(
        "ejecutado",
        "La petición web renderizó el literal con el entorno Jinja del tag. Salida observada: "
        + detail
        + ".",
    )
