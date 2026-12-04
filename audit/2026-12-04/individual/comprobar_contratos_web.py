"""Cross-check callable shape against declared contracts and locate its bilingual guide."""

import argparse
import ast
from annotationlib import Format
import csv
import inspect
from collections import defaultdict
from functools import cache
from importlib import import_module
from pathlib import Path
import re

AUDIT = Path(__file__).resolve().parents[1]
PAGES = AUDIT.parents[1] / "src/content/docs"

# Restrict the owning guide so a matching name from a different service cannot select a page.
PAIRS = (
    (
        "auth",
        "IAuthManager",
        "AuthManager",
        "authentication/session-authentication authentication/authorization authentication/personal-access-tokens authentication/policies authentication/configuration-and-guards",
    ),
    ("auth", "IAuthorizable", "Authorizable", "authentication/authorization"),
    (
        "auth",
        "IAuthenticatable",
        "Authenticatable",
        "authentication/session-authentication authentication/configuration-and-guards",
    ),
    (
        "auth",
        "IAuthorizer",
        "Authorizer",
        "authentication/policies authentication/authorization",
    ),
    (
        "auth",
        "IAuthenticationContext",
        "AuthenticationContext",
        "authentication/session-authentication authentication/authorization",
    ),
    (
        "auth",
        "IAuthorizationSnapshot",
        "AuthorizationSnapshot",
        "authentication/authorization",
    ),
    (
        "auth",
        "IGuard",
        "SessionGuard TokenGuard",
        "authentication/configuration-and-guards authentication/session-authentication",
    ),
    (
        "auth",
        "ISessionGuard",
        "SessionGuard",
        "authentication/session-authentication authentication/configuration-and-guards",
    ),
    (
        "auth",
        "IIdentityProvider",
        "ModelIdentityProvider",
        "authentication/configuration-and-guards authentication/session-authentication",
    ),
    (
        "auth",
        "IPermissionRepository",
        "DatabasePermissionRepository",
        "authentication/authorization",
    ),
    ("auth", "IPolicy", "Policy", "authentication/policies"),
    (
        "auth",
        "IAccessTokenRepository",
        "AccessTokenRepository",
        "authentication/personal-access-tokens",
    ),
    ("http", "IHttpTransport", "FakeContext HttpxTransport", "http-client/runtime"),
    ("http", "IHttpManager", "HttpManager", "http-client/requests http-client/testing"),
    ("http", "IRequest", "Request", "http/requests"),
    ("http", "IResponse", "Response", "http/responses"),
    (
        "http",
        "IWebSocketTransport",
        "ASGIWebSocketTransport RSGIWebSocketTransport",
        "realtime/websocket",
    ),
    (
        "http",
        "TransportAdapter",
        "ASGITransportAdapter RSGITransportAdapter",
        "http/controllers",
    ),
    ("http", "IKernelHTTP", "KernelHTTP", "application/server-entrypoints"),
    ("http", "IBaseMiddleware", "BaseMiddleware", "http/middleware"),
    (
        "http",
        "IDefaultResponses",
        "DefaultResponses",
        "deployment/health-and-default-responses http/exceptions",
    ),
    ("http", "IBodyStream", "BodyStream", "http/requests"),
    ("http", "IFormData", "FormData", "http/requests"),
    ("http", "IMediaTypeRegistry", "MediaTypeRegistry", "http/requests"),
    ("http", "IUploadedFile", "UploadedFile", "http/requests"),
    (
        "http",
        "IRouter",
        "Router",
        "http/routing realtime/routing-and-lifecycle authentication/account-recovery",
    ),
    ("http", "IFluentRoute", "FluentRoute", "http/routing"),
    ("mcp", "IMcpEventBus", "InMemoryMcpEventBus", "mcp/advanced-workflows"),
    (
        "mcp",
        "IMcpManager",
        "McpManager",
        "mcp/servers-and-routes mcp/advanced-workflows mcp/stdio-and-configuration",
    ),
    (
        "realtime",
        "IConnectionManager",
        "ConnectionManager",
        "realtime/groups-and-deployment",
    ),
    (
        "session",
        "ISession",
        "Session",
        "sessions/state-and-flash sessions/configuration-and-security",
    ),
    (
        "session",
        "ISessionStore",
        "FileSessionStore MemorySessionStore",
        "sessions/stores-and-concurrency",
    ),
    (
        "localization",
        "ILocalizationManager",
        "LocalizationManager",
        "localization/messages-and-locales localization/translating-content",
    ),
    (
        "localization",
        "ITranslationLoader",
        "TranslationLoader",
        "localization/messages-and-locales",
    ),
    (
        "localization",
        "ITranslationRepository",
        "TranslationRepository",
        "localization/messages-and-locales",
    ),
    (
        "localization",
        "ITranslator",
        "Translator",
        "localization/translating-content localization/messages-and-locales localization/application-and-views",
    ),
    ("hashing", "IHashManager", "HashManager", "cryptography/hashing/password-storage"),
    (
        "hashing",
        "IHasher",
        "BcryptHasher Argon2Hasher HashManager",
        "cryptography/hashing/password-storage",
    ),
    (
        "encrypter",
        "IEncrypter",
        "Encrypter",
        "cryptography/encryption/encrypting-values",
    ),
    (
        "view",
        "IViewEnvironment",
        "ViewEnvironment",
        "views/providers-and-extensions views/configuration-and-cache",
    ),
    (
        "view",
        "IViewEngine",
        "Jinja2Engine",
        "views/rendering-templates views/configuration-and-cache views/providers-and-extensions",
    ),
    (
        "view",
        "IViewFactory",
        "ViewFactory",
        "views/rendering-templates views/providers-and-extensions",
    ),
    (
        "schemas",
        "IRule",
        "Rule",
        "validation/application-rules validation/validation-and-errors",
    ),
)


def shape(obj):
    category = "método"
    if isinstance(obj, property):
        obj, category = obj.fget, "propiedad"
    elif isinstance(obj, (classmethod, staticmethod)):
        obj, category = obj.__func__, type(obj).__name__
    if not inspect.isfunction(obj):
        return None
    signature = inspect.signature(obj, eval_str=False, annotation_format=Format.STRING)
    signature = signature.replace(
        parameters=[
            p.replace(annotation=inspect.Parameter.empty)
            for p in signature.parameters.values()
        ],
        return_annotation=inspect.Signature.empty,
    )
    return category, inspect.iscoroutinefunction(obj), signature


@cache
def lines(locale, slug):
    return (PAGES / locale / (slug + ".md")).read_text("utf-8").splitlines()


def location(slugs, name, kind, owners):
    escaped = re.escape(name)
    if kind == "propiedad":
        pattern = rf"(?<!\w){escaped}(?!\w)"
    else:
        pattern = rf"(?<!\w){escaped}\s*\("
    for slug in slugs.split():
        found = []
        for locale in ("en", "es"):
            scored = []
            for nr, line in enumerate(lines(locale, slug), 1):
                if (
                    nr > 6
                    and re.search(pattern, line)
                    and not line.strip().startswith(("from ", "import "))
                ):
                    score = 2 * any(o + "." + name in line for o in owners) + int(
                        line.startswith("|") or "`" in line
                    )
                    scored.append((-score, nr))
            if not scored:
                break
            owned = [
                nr
                for score, nr in scored
                if any(o + "." + name in lines(locale, slug)[nr - 1] for o in owners)
            ]
            found.append(
                f"{locale}/{slug}:{min(owned)}" if owned else f"{locale}/{slug}"
            )
        if len(found) == 2:
            return found
    return None


def main(output):
    import orionis
    from orionis.metadata import VERSION

    assert VERSION == "1.10.3"
    root = Path(orionis.__file__).resolve().parent
    with (AUDIT / "individual/pendientes-iniciales.tsv").open(encoding="utf-8") as f:
        candidates = {r["símbolo"] for r in csv.DictReader(f, delimiter="\t")}
    modules = defaultdict(list)
    needed = {n for area, base, impls, pages in PAIRS for n in [base, *impls.split()]}
    for area in {pair[0] for pair in PAIRS}:
        for file in (root / area).rglob("*.py"):
            for node in ast.parse(file.read_text("utf-8-sig"), filename=str(file)).body:
                if isinstance(node, ast.ClassDef) and node.name in needed:
                    modules[area, node.name].append(
                        ".".join(file.relative_to(root.parent).with_suffix("").parts)
                    )

    def cls(area, name):
        options = modules[area, name]
        assert len(options) == 1, (area, name, options)
        return getattr(import_module(options[0]), name)

    results = {}
    for area, base, impls, slugs in PAIRS:
        abstract = cls(area, base)
        for impl_name in impls.split():
            implementation = cls(area, impl_name)
            if issubclass(implementation, abstract) and not inspect.isabstract(
                implementation
            ):
                for target in (abstract, implementation):
                    key = f"{target.__module__}.{target.__qualname__}"
                    refs = location(
                        slugs, target.__name__, "propiedad", (base, impl_name)
                    )
                    if refs and key in candidates and key not in results:
                        required = len(getattr(abstract, "__abstractmethods__", ()))
                        evidence = (
                            f"issubclass({impl_name}, {base}) es True. {impl_name} es concreta al "
                            f"evaluar inspect.isabstract y satisface los {required} miembros abstractos de {base}."
                        )
                        results[key] = [
                            key,
                            "implementación concreta del contrato comprobada",
                            evidence,
                            *refs,
                        ]
            for member in sorted(set(dir(abstract))):
                if member.startswith("_"):
                    continue
                model = shape(inspect.getattr_static(abstract, member))
                concrete = shape(inspect.getattr_static(implementation, member, None))
                if not model or model != concrete:
                    continue
                form, is_async, signature = model
                if getattr(
                    inspect.getattr_static(implementation, member),
                    "__isabstractmethod__",
                    False,
                ):
                    continue
                refs = location(slugs, member, form, (base, impl_name))
                if not refs:
                    continue
                for target in (abstract, implementation):
                    key = f"{target.__module__}.{target.__qualname__}.{member}"
                    if key not in candidates or key in results:
                        continue
                    description = (
                        f"{base} y {impl_name} exponen {member}{signature} como {form} "
                        f"{'asíncrono' if is_async else 'síncrono'}. inspect.getattr_static y signature verificaron modalidad, "
                        "orden, clases de parámetros y valores predeterminados. Se consigna la forma de llamada."
                    )
                    results[key] = [
                        key,
                        "contrato e implementación comparados por firma",
                        description,
                        *refs,
                    ]
    with output.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows(
            results[k] for k in sorted(results)
        )
    print(len(results), "firmas verificadas en ambos idiomas")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
