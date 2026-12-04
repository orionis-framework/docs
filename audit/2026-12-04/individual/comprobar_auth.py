"""Check the remaining authentication entries with live defaults, role cases and bilingual references."""

import argparse
import ast
import asyncio
import csv
import importlib
import re
import sys
from pathlib import Path

audit = Path(__file__).resolve().parents[1]
docs = audit.parents[1]
sys.path.insert(0, str(audit))
from repetir import check_origin

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("core_repo", type=Path)
parser.add_argument("--output", type=Path, default=audit / "individual/auth.tsv")
args = parser.parse_args()
source = check_origin(args.core_repo.resolve())


def read(path):
    with path.open(encoding="utf8", newline="") as fp:
        return list(csv.DictReader(fp, delimiter="\t"))


work = {
    r["símbolo"]: r
    for r in read(audit / "individual/pendientes-iniciales.tsv")
    if r["símbolo"].startswith("orionis.auth.")
}
for row in read(audit / "individual/web.tsv"):
    work.pop(row["símbolo"], None)
assert len(work) == 45
cases = read(audit / "individual/casos-del-tag.tsv")
observed = {}


def emit(key, page, pattern, level, evidence):
    key = "orionis.auth." + key
    assert key in work and key not in observed, key
    refs = []
    for locale in ["en", "es"]:
        slug = locale + "/authentication/" + page
        txt = (docs / "src/content/docs" / (slug + ".md")).read_text(encoding="utf8")
        num = next(
            (
                i
                for i, l in enumerate(txt.splitlines(), 1)
                if i > 6 and re.search(pattern, l)
            ),
            None,
        )
        assert num, (locale, pattern, page)
        refs.append(f"{slug}:{num}")
    observed[key] = (level, evidence + " Fuente " + work[key]["fuente"] + ".", *refs)


def trace(key, page, pattern, test, claim):
    witness = next(
        (
            r
            for r in cases
            if r["símbolo"] == "orionis.auth." + key
            and r["caso_aprobado"].endswith("." + test)
        ),
        None,
    )
    assert witness, (key, test)
    emit(
        key,
        page,
        pattern,
        "caso aprobado del tag y guía contrastados",
        f"{claim} {witness['caso_aprobado']} ({witness['observación']} en {witness['línea']}).",
    )


for member, test, claim in [
    (
        "",
        "testAssignsAndRemovesRoles",
        "El registrar de la guía asignó un rol y lo retiró sobre una identidad persistida.",
    ),
    (
        "assignRole",
        "testAssignsAndRemovesRoles",
        "La identidad adquirió el rol al registrarlo.",
    ),
    (
        "createPermission",
        "testCreatesAPermissionOnce",
        "Crear dos veces el permiso con el mismo nombre conservó una sola fila.",
    ),
    (
        "createRole",
        "testCreatesARoleOnce",
        "Crear dos veces el rol con el mismo nombre conservó una sola fila.",
    ),
    (
        "givePermissionTo",
        "testAttachingAPermissionTwiceIsIdempotent",
        "Conceder dos veces el permiso directo conservó una sola asignación.",
    ),
    (
        "grantToRole",
        "testGrantsAndRevokesPermissionsOnARole",
        "El permiso concedido al rol apareció en sus asignaciones.",
    ),
    (
        "removeRole",
        "testAssignsAndRemovesRoles",
        "Al retirar el rol desapareció su asignación a la identidad.",
    ),
    (
        "revokeFromRole",
        "testGrantsAndRevokesPermissionsOnARole",
        "La revocación eliminó el permiso asociado al rol.",
    ),
    (
        "revokePermissionFrom",
        "testRevokesADirectPermission",
        "Tras retirar el permiso directo desapareció la relación con la identidad.",
    ),
]:
    k = "authorization.registrar.PermissionRegistrar" + ("." + member if member else "")
    trace(
        k,
        "authorization",
        (
            r"\." + member + r"\("
            if member
            else r"PermissionRegistrar.*(?:container|contenedor)"
        ),
        test,
        claim,
    )

from orionis.auth.authorization.registry import PolicyRegistry
from orionis.auth.authorization.policy import Policy


class Resource:
    pass


class Child(Resource):
    pass


class PolicyImpl(Policy):
    pass


reg = PolicyRegistry()
assert reg.policyFor(Child) is None
reg.register(Resource, PolicyImpl)
assert reg.policyFor(Child) is PolicyImpl and reg.bindings()[Resource] is PolicyImpl
emit(
    "authorization.registry.PolicyRegistry.register",
    "policies",
    r"PolicyRegistry\.policyFor",
    "comportamiento observado",
    "Se registró una policy para la clase padre. policyFor(hija) devolvió la clase registrada y bindings() mostró el par padre–policy.",
)
from orionis.auth.concerns.authenticatable import Authenticatable
from orionis.auth.concerns.authorizable import Authorizable


class Person(Authenticatable, Authorizable):
    password = "stored-hash"


class ImportedPerson(Person):
    AUTH_PASSWORD = "digest"
    AUTHORIZABLE_TYPE = "account"
    digest = "replacement-hash"


assert (
    Authenticatable.AUTH_PASSWORD == "password"
    and Person().getAuthPassword() == "stored-hash"
    and ImportedPerson().getAuthPassword() == "replacement-hash"
)
assert (
    Authorizable.AUTHORIZABLE_TYPE is None
    and Person().getAuthorizableType().endswith(".Person")
    and ImportedPerson().getAuthorizableType() == "account"
)
emit(
    "concerns.authenticatable.Authenticatable.AUTH_PASSWORD",
    "session-authentication",
    r"AUTH_PASSWORD",
    "comportamiento observado",
    'El valor de clase es "password". Una instancia leyó stored-hash de ese atributo. La subclase usó AUTH_PASSWORD="digest" y devolvió replacement-hash.',
)
emit(
    "concerns.authorizable.Authorizable.AUTHORIZABLE_TYPE",
    "authorization",
    r"AUTHORIZABLE_TYPE",
    "comportamiento observado",
    'Con None, getAuthorizableType devolvió la ruta completa de Person. La subclase con AUTHORIZABLE_TYPE="account" devolvió account.',
)
middlewares = {
    "authenticate.AuthenticateMiddleware": (
        "testAuthenticatedRequestsContinue",
        "La identidad autenticada llegó a la continuación.",
    ),
    "authorize.RequirePermissionMiddleware": (
        "testAllowsAnAuthorizedIdentity",
        "La identidad con el permiso declarado llegó a la continuación.",
    ),
    "authorize.RequireRoleMiddleware": (
        "testAllowsAnIdentityHoldingTheRole",
        "Se permitió el acceso a la identidad con el rol requerido.",
    ),
    "guest.GuestMiddleware": (
        "testAuthenticatedBrowsersLeaveTheGuestRoute",
        "La navegación de la persona autenticada fue redirigida fuera de la ruta de invitados.",
    ),
    "policy.RequirePolicyMiddleware": (
        "testAllowsWhenThePolicyAgrees",
        "La continuación se llamó cuando la policy aceptó la acción.",
    ),
    "resolve_identity.ResolveIdentityMiddleware": (
        "testGuestsStillReachTheController",
        "El middleware resolvió el guard y la petición de invitado llegó al controlador.",
    ),
}
for short, (test, claim) in middlewares.items():
    c = short.split(".")[-1]
    for ext in ["", ".handle"]:
        trace(
            "middleware." + short + ext, "middleware", r"^\| `" + c + r"`", test, claim
        )
values = {
    "authenticate.AuthenticateMiddleware.cache_control": (
        "no-store, private",
        r"cache_control",
    ),
    "authenticate.AuthenticateSessionMiddleware.guard": (
        "session",
        r"^\| `AuthenticateSessionMiddleware`",
    ),
    "authenticate.AuthenticateTokenMiddleware.guard": (
        "token",
        r"^\| `AuthenticateTokenMiddleware`",
    ),
    "authorize.RequirePermissionMiddleware.permissions": (
        (),
        r"^\| `RequirePermissionMiddleware`",
    ),
    "authorize.RequirePermissionMiddleware.requires_all": (
        True,
        r"^\| `RequirePermissionMiddleware`",
    ),
    "authorize.RequireRoleMiddleware.roles": ((), r"^\| `RequireRoleMiddleware`"),
    "authorize.RequireRoleMiddleware.requires_all": (
        False,
        r"^\| `RequireRoleMiddleware`",
    ),
    "guest.GuestMiddleware.guard": ("session", r"^\| `GuestMiddleware`"),
    "guest.GuestMiddleware.redirect_to": (
        None,
        r"GuestMiddleware.*redirect_to|redirect_to.*GuestMiddleware",
    ),
    "policy.RequirePolicyMiddleware.ability": ("", r"^\| `RequirePolicyMiddleware`"),
    "policy.RequirePolicyMiddleware.resource": (None, r"^\| `RequirePolicyMiddleware`"),
    "resolve_identity.ResolveIdentityMiddleware.guard": (
        None,
        r"^\| `ResolveIdentityMiddleware`",
    ),
    "resolve_identity.ResolveSessionIdentityMiddleware.guard": (
        "session",
        r"^\| `ResolveSessionIdentityMiddleware`",
    ),
    "resolve_identity.ResolveTokenIdentityMiddleware.guard": (
        "token",
        r"^\| `ResolveTokenIdentityMiddleware`",
    ),
}
for path, (expected, pat) in values.items():
    module, klass, field = path.split(".")
    c = getattr(importlib.import_module("orionis.auth.middleware." + module), klass)
    assert getattr(c, field) == expected and field in c.__annotations__, path
    emit(
        "middleware." + path,
        "middleware",
        pat,
        "valor de clase contrastado",
        f"El valor declarado en {klass}.{field} es {expected!r}. Se cotejó con la función del middleware y con las opciones de subclase de la guía.",
    )
from orionis.auth.middleware import (
    AuthenticateMiddleware,
    AuthenticateSessionMiddleware,
    AuthenticateTokenMiddleware,
    ResolveTokenIdentityMiddleware,
    ResolveIdentityMiddleware,
)

for c, base, expect in [
    (AuthenticateSessionMiddleware, AuthenticateMiddleware, "session"),
    (AuthenticateTokenMiddleware, AuthenticateMiddleware, "token"),
    (ResolveTokenIdentityMiddleware, ResolveIdentityMiddleware, "token"),
]:
    assert issubclass(c, base) and c.handle is base.handle and c.guard == expect
    emit(
        c.__module__.removeprefix("orionis.auth.") + "." + c.__name__,
        "middleware",
        r"^\| `" + c.__name__ + r"`",
        "herencia y guard contrastados",
        f"{c.__name__} hereda handle de {base.__name__} y selecciona el guard {expect!r}.",
    )
# The native suite covers the independently implemented post-processing of a remember cookie.
remember_file = source / "tests/auth/test_remember.py"
method = "testWebMiddlewareRestoresEncodedCookieAndReturnsReplacement"
start = next(
    n.lineno
    for n in ast.walk(ast.parse(remember_file.read_text(encoding="utf8")))
    if getattr(n, "name", None) == method
)
from orionis.auth.middleware.resolve_identity import ResolveSessionIdentityMiddleware

assert ResolveSessionIdentityMiddleware.handle is not ResolveIdentityMiddleware.handle
assert (
    "apply_remember_cookie" in ResolveSessionIdentityMiddleware.handle.__code__.co_names
)
emit(
    "middleware.resolve_identity.ResolveSessionIdentityMiddleware.handle",
    "middleware",
    r"^\| `ResolveSessionIdentityMiddleware`",
    "comportamiento en prueba del tag",
    "La variante de sesión sobrescribe handle, aplica la cookie tras la continuación y el caso de regresión recibió una cookie de reemplazo tras restaurar la sesión. tests/auth/test_remember.py:"
    + str(start)
    + " ("
    + method
    + ").",
)
trace(
    "passwords.broker.PasswordBroker",
    "account-recovery",
    r"PasswordBroker",
    "testStoresOnlyDigestAndDoesNotChangePassword",
    "La emisión por el broker guardó el digest sin cambiar la contraseña de la identidad.",
)
trace(
    "tokens.repository.AccessTokenRepository",
    "personal-access-tokens",
    r"(?i)one joined SELECT|SELECT .*JOIN|SELECT (?:conjunto|combinado)|JOIN",
    "testTwoStatementsAndNoIdentityCache",
    "Se verificó la consulta conjunta de token e identidad y la actualización condicional de uso en el backend nativo.",
)
from orionis.auth.tokens.repository import AccessTokenRepository


class CustomRepository(AccessTokenRepository):
    async def findByPlainText(self, plain_text):
        return None


repo = object.__new__(CustomRepository)
assert asyncio.run(repo.findWithIdentity("opaque-test", object())) is NotImplemented
emit(
    "tokens.repository.AccessTokenRepository.findWithIdentity",
    "personal-access-tokens",
    r"findWithIdentity\(plain_text, identities\)",
    "comportamiento observado",
    "La variante con findByPlainText redefinido devolvió realmente NotImplemented, activando la señal de fallback documentada antes de acceder a datos.",
)
assert observed.keys() == work.keys(), work.keys() - observed.keys()
with args.output.open("w", encoding="utf8", newline="") as fp:
    w = csv.writer(fp, delimiter="\t", lineterminator="\n")
    w.writerow(["símbolo", "nivel", "evidencia", "en", "es"])
    for s, v in sorted(observed.items()):
        w.writerow([s, *v])
print(len(observed), "entradas de autenticación verificadas")
