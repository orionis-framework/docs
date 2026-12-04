"""Identidades y credenciales de corta vida dentro del SQLite vacío de la sonda."""

from pathlib import Path


async def seed():
    from bootstrap.app import app
    from database.schemas.users_v1 import USERS_V1
    from app.models.user import User
    from orionis.auth.authorization.registrar import PermissionRegistrar
    from orionis.auth.authorization.schema import build_authorization_tables
    from orionis.auth.tokens.schema import build_tokens_table
    from orionis.auth.passwords.schema import build_password_reset_table
    from orionis.auth.passwords.broker import PasswordBroker
    from orionis.auth.contracts.token_repository import IAccessTokenRepository
    from orionis.database.contracts.connection_manager import IConnectionManager
    from orionis.support.facades import Schema, Hash

    await app.boot()
    from orionis.support.facades import Storage

    await Storage.disk("local").put("reports/users.csv", b"id,name\n1,Ada\n")
    manager = await app.make(IConnectionManager)
    try:
        for desc in [
            USERS_V1,
            *build_authorization_tables(),
            build_tokens_table(app.config("auth.tokens.table")),
            build_password_reset_table(app.config("auth.passwords.table")),
        ]:
            await Schema.createFromDefinition(desc)
        hashed = await Hash.make("TestOnly-14Ada!")
        for i in range(1, 8):
            user = await User.create(
                {
                    "name": "Ada",
                    "email": (
                        "registered@example.com"
                        if i == 1
                        else (
                            "ada@example.com" if i == 2 else f"member{i}@example.test"
                        )
                    ),
                    "password": hashed,
                    "active": True,
                }
            )
        assert user.getAuthIdentifier() == 7
        issued = await (await app.make(PasswordBroker)).issue("ada@example.com")
        assert issued and len(issued[1]) == 43
        Path("recovery-token.txt").write_text(issued[1], "utf8")
        registrar = await app.make(PermissionRegistrar)
        await registrar.givePermissionTo(
            user, "reports.read", "articles.publish", "users.view", "users.update"
        )
        await registrar.assignRole(user, "editor")
        tokens = await app.make(IAccessTokenRepository)
        for key in ("read", "policy", "revoke"):
            token = await tokens.create(user, "audit-" + key, abilities=None)
            Path(key + "-token.txt").write_text(token.plain_text, "utf8")
    finally:
        await manager.disconnect()
        await app.aclose()
