---
title: "Transacciones y concurrencia"
description: "Commit, rollback, contextos async, savepoints, aislamiento, propiedad de tareas y cancelación."
editUrl: true
lastUpdated: false
---

Una transacción agrupa trabajo SQL en una conexión y en la tarea asyncio que la posee. La salida normal del contexto confirma los cambios; una excepción que sale del bloque revierte ese nivel y se propaga. Captura fuera del contexto cuyo trabajo debas descartar. Capturar dentro hace que una salida normal intente confirmar.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## Contexto y control manual

`async with db.transaction() as transaction` devuelve el contexto de transacción, no un builder ni una conexión física. Continúa utilizando `db`. No confirmes ni reviertas manualmente el mismo nivel que posee el contexto. El nivel raíz posee una conexión; los niveles anidados solicitan savepoints, no transacciones independientes. Redshift rechaza anidación.

Los métodos del gateway/fachada `beginTransaction(name=None)`, `commit(name=None)` y `rollback(name=None)` llevan `await` y devuelven `None`. Una `IConnection` directa empieza con `begin()`. Inicia antes del try del cuerpo: si falla el inicio no existe un nivel propio que deshacer. Sin nivel activo, confirmar o revertir lanza `TransactionException`. Tras fallar un commit, no presupongas que queda otro nivel para rollback.

La demostración usa `finally: rollback()` porque su preview nunca debe confirmarse. En un flujo que confirma, prefiere el contexto o captura `BaseException` alrededor del cuerpo, revierte y relanza, dejando commit en `else`. Los errores de limpieza no deben ocultar el fallo de negocio original.

```python
connection = manager.connection("docs_queries")
await connection.begin()
try:
    print(connection.inTransaction())  # True
    rows = await connection.select("SELECT id FROM products WHERE id = :id", {"id": 1})
    print(rows)
except BaseException:
    await connection.rollback()
    raise
else:
    await connection.commit()
```

## Misma conexión y misma tarea

Un gateway nombrado restringe sus llamadas, no todas las llamadas del bloque. Un `DB.table(...)` ajeno sin nombre sigue usando el predeterminado o la conexión de migración. Utiliza `db` coherentemente o el mismo nombre explícito en cada operación. No hay transacción distribuida entre conexiones nombradas.

Una tarea asyncio hija hereda contexto pero no la propiedad de la transacción activa. Consultar con ese estado heredado activo lanza `TransactionException`; `inTransaction()` solo es true en su tarea propietaria. No uses `gather()` o `create_task()` para compartirla. El ejemplo demuestra deliberadamente el rechazo; el trabajo real debe esperar secuencialmente en la tarea propietaria. SQLite en memoria serializa adquisiciones de su única conexión física.

## Aislamiento y cancelación

El aislamiento procede del backend/configuración: esta API no añade una política universal, reintentos de deadlock, parámetro de nombre de savepoint ni coordinador distribuido. SQLite omite bloqueos de fila y Redshift los rechaza. Crear tablas puede solicitar BEGIN IMMEDIATE en SQLite cuando posee una transacción temporal; eso no cambia una transacción existente del trabajo ordinario.

Adquirir una conexión sigue siendo cancelable. El control transaccional y la limpieza enviados esperan al trabajo del driver antes de propagar la cancelación; esto no detiene SQL instantáneamente en el servidor. Si COMMIT se envió, los cambios pueden persistir aunque se reciba `CancelledError`. Comprueba el resultado duradero mediante una identidad estable antes de reintentar.

## Efectos externos y DDL

Rollback SQL no retira correos, revierte archivos ni cancela operaciones HTTP externas. Una cola SQL participa solo si usa la misma conexión y tarea; Redis no comparte esa transacción. No hay una API general `afterCommit()` aquí.

DDL puede confirmar implícitamente o tener rollback/savepoints limitados. Envolver una migración en transacción no demuestra rollback estructural. Prueba sus fallos en el motor de destino: este capítulo comprueba transacciones de datos SQLite. Consulta [migraciones](/es/database/migrations).

`Transaction(connection)` implementa `ITransaction`: su entrada asíncrona abre un nivel y devuelve el contexto; la salida confirma o revierte sin suprimir la excepción del cuerpo. Si también falla rollback/limpieza mientras sale un error del cuerpo, los fallos secundarios se informan internamente con SQL/parámetros ocultos y el error del cuerpo sigue siendo principal.

<!-- Preserve established links to this chapter. -->
<a id="contexto-asíncrono"></a>
<a id="control-manual-equivalente"></a>
<a id="selección-de-conexión"></a>
<a id="savepoints-y-anidamiento"></a>
<a id="concurrencia-y-propiedad-de-tareas"></a>
<a id="transaction"></a>

## Comprobar rollback, savepoints y propiedad de la tarea

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Prepara el [helper de base aislada](/es/database/db-facade#query-demo-data). Este comando completo no crea registros duraderos de la aplicación. Muestra un rollback interno con confirmación externa, el rechazo de una tarea hija y rollback automático y manual.
Guarda `app/console/commands/transactions_demo_command.py`:

```python
"""Check db:transaction-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
import asyncio
from orionis.database import TransactionException


class DbTransactionDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:transaction-demo"
    description: str = "Run the isolated db:transaction-demo example."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Execute the documented example with an application-managed connection.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry supplied by the application container.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        async with query_demo_database(manager) as db:
            async with db.transaction():
                await db.table("notes").insert({"body": "outer"})
                try:
                    async with db.transaction():
                        await db.table("notes").insert({"body": "inner"})
                        message = "Discard inner preview"
                        raise ValueError(message)
                except ValueError:
                    pass
                try:
                    await asyncio.create_task(db.select("SELECT body FROM notes"))
                except TransactionException:
                    self.writeLine("child_rejected=True")
                else:
                    message = "A child used its parent's active transaction."
                    raise AssertionError(
                        message,
                    )
            self.writeLine(
                # Format diagnostic output around a bound SQL result; do not build SQL
                # here.
                f"after_savepoint={await db.select('SELECT body FROM notes')}",  # noqa: S608
            )
            try:
                async with db.transaction():
                    await db.table("products").where("id", 1).update({"stock": 0})
                    message = "Discard this stock preview"
                    raise ValueError(message)
            except ValueError:
                pass
            self.writeLine(
                (
                    "rollback_stock="
                    f"{await db.table('products').where('id', 1).value('stock')}"
                ),
            )
            await db.beginTransaction()
            try:
                await db.table("notes").insert({"body": "manual preview"})
            finally:
                await db.rollback()
            self.writeLine(f"after_manual_rollback={await db.table('notes').count()}")
        return 0
```

```shell
uv run orionis db:transaction-demo
```

Salida esperada:

```text
child_rejected=True
after_savepoint=[{'body': 'outer'}]
rollback_stock=5
after_manual_rollback=1
```

```mermaid
flowchart TD
    accTitle: Poseer y cerrar un nivel transaccional
    accDescr: La tarea propietaria ejecuta las sentencias; el contexto intenta commit al salir normalmente o rollback cuando sale una excepción.
    A["Entrar al contexto transaccional"] --> B["Poseer conexión o savepoint"]
    B --> C["Esperar sentencias en la tarea propietaria"]
    C --> D{"¿Sale una excepción?"}
    D -- No --> E["Esperar commit"]
    D -- Sí --> F["Esperar rollback y propagar"]
    E --> G["Liberar recursos cerrados"]
    F --> G
```
