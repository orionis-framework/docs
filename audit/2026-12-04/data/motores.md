# Transacciones reales en PostgreSQL, MySQL y SQL Server

El 4 de diciembre de 2026 se ejecutó el bloque `transfer` publicado en español y en inglés contra tres motores locales. Pasaron las seis combinaciones de idioma y motor. Las consultas finales confirmaron que la transferencia válida quedó registrada y que el intento posterior hacia una cuenta inexistente conservó los saldos.

| Motor informado por el servidor | Driver en ejecución | Conexión de la última prueba | EN | ES |
| --- | --- | --- | --- | --- |
| PostgreSQL 14.5, Windows x64 | asyncpg 0.32.0, SQLAlchemy 2.1.8 | `127.0.0.1:25089` | Commit y rollback | Commit y rollback |
| MySQL Community Server 8.0.30, Windows x64 | aiomysql 0.3.2, SQLAlchemy 2.1.8 | `127.0.0.1:25088` | Commit y rollback | Commit y rollback |
| SQL Server 2019 LocalDB 15.0.4382.1 | `sqlserver` mediante aioodbc, ODBC Driver 17 for SQL Server | Instancia LocalDB temporal, autenticación integrada de Windows, `tempdb` | Commit y rollback | Commit y rollback |

El intérprete fue Python 3.14.6 del entorno sincronizado con el lock de v1.10.3. Se comprobó que `orionis.__file__` apuntaba a la exportación local de `67444ea556b98819d42b33dc518e9d6279882e70` y que `orionis.metadata.VERSION == "1.10.3"`. La base de las guías fue `c62e21134591aa186b99f117be779f0049476e7d`.

## Cruce entre guía y API en PostgreSQL y MySQL

| Guía en los dos idiomas | Entrada pública y fuente bajo `orionis/` | Evidencia |
| --- | --- | --- |
| `database/configuration`, secciones MySQL y PostgreSQL | `foundation/config/database/entities/{mysql,pgsql,connections,database}.py`, `foundation/application.py::Application.withConfigDatabase` | Se pasaron host, puerto entero, nombre de base, usuario y contraseña efímeros a `PGSQL` o `MySQL`. Se registró la entidad en `Connections`, se eligió el driver predeterminado antes de `app.create()` y se esperó `app.boot()`. |
| `database/connections`, selección por operación, y `database/db-facade` | `support/facades/db.py::DB` y `database/contracts/connection_manager.py::IConnectionManager.disconnect` | `DB.getDefaultName()` devolvió el nombre elegido. `DB.select("SELECT id,balance FROM accounts WHERE id=:id", {"id": 1}, name=driver)` devolvió la fila insertada. La prueba terminó con `await manager.disconnect(driver)`. |
| `database/transactions`, gestor de contexto asíncrono | `DB.transaction()`, `DB.execute(sql, bindings)`; `database/connection.py` | Cada traducción se leyó del Markdown, se extrajo el único bloque Python que declara `async def transfer(`, se compiló y se ejecutó sin sustituir las llamadas a la base ni el cuerpo del ejemplo. |
| `database/query-builder`, lectura de filas | `DB.connection(driver).table("accounts").select("id","balance").orderBy("id").get()` | El constructor nombrado leyó las dos filas posteriores al commit. Una consulta SQL posterior al rollback mostró exactamente los mismos saldos. |

Los archivos principales del ejemplo son [transactions.md en inglés](../../../src/content/docs/en/database/transactions.md) y [transactions.md en español](../../../src/content/docs/es/database/transactions.md).

## Datos y resultados de PostgreSQL y MySQL

Dentro de un proyecto temporal, la prueba autentica al usuario creado para la verificación y compara `SELECT VERSION()` y `SELECT CURRENT_USER` con la instancia prevista. En cada base nueva crea `accounts (id INTEGER PRIMARY KEY, balance INTEGER NOT NULL)`. Antes de ejecutar el segundo idioma se reinician solo las filas de esa tabla desechable.

1. Se insertaron `(1, 100)` y `(2, 20)` con parámetros enlazados y se comprobó que cada operación afectó una fila.
2. La consulta con el nombre explícito del driver y el argumento `{"id": 1}` devolvió `[{"id": 1, "balance": 100}]`.
3. Se esperó `transfer(1, 2, 30)`. El constructor de consultas devolvió `[{"id": 1, "balance": 70}, {"id": 2, "balance": 50}]`.
4. Se esperó `transfer(1, 99, 10)`. La función había debitado la cuenta 1 cuando el segundo `UPDATE` afectó cero filas. Se observó `ValueError("Target account missing")` fuera del bloque `async with`.
5. `await DB.select("SELECT id,balance FROM accounts ORDER BY id")` devolvió los saldos 70 y 50. Se constató así que el débito parcial se revirtió.

## Entorno de PostgreSQL y MySQL

Se usaron los ejecutables locales `C:\laragon\bin\postgresql\postgresql-14.5-1\bin` y `C:\laragon\bin\mysql\mysql-8.0.30-winx64\bin`. PostgreSQL se inicializó con `initdb -D <temporal> --encoding=UTF8 --locale=C --auth=scram-sha-256` y un usuario temporal. MySQL se inicializó con `mysqld --no-defaults --basedir=<instalación> --datadir=<temporal> --initialize-insecure`. Antes de aceptar peticiones de prueba, un archivo de inicialización asignó contraseñas nuevas, creó la base y limitó la cuenta de prueba al loopback. El cliente y el servidor MySQL ignoraron los archivos de opciones de Laragon. No se reutilizaron catálogos, servicios ni credenciales del equipo.

En la primera ejecución, la captura de la salida de `pg_ctl` retuvo un pipe abierto y la cuenta elegida para `mysqladmin shutdown` no tenía acceso por TCP. Se detuvieron los dos servidores de prueba. Para repetir el recorrido completo se dirigió la salida del arranque de PostgreSQL a un archivo y se permitió el apagado a la cuenta local creada para ese clúster MySQL temporal. Ambos recorridos repetidos terminaron con código 0, ejecutaron las cuatro combinaciones, cerraron las conexiones, detuvieron sus procesos y retiraron los directorios de datos. Se comprobó la ausencia de listeners en los cuatro puertos de ambas ejecuciones. No se instalaron servicios Windows.

## SQL Server 2019 LocalDB

Se creó y arrancó una instancia de LocalDB 15.0 con un nombre aleatorio tras comprobar que el nombre estaba libre. La sonda abrió `tempdb` con `Trusted_Connection=yes`, `Encrypt=no` y ODBC Driver 17. `SELECT SERVERPROPERTY('ProductVersion')` devolvió `15.0.4382.1`. En un proyecto temporal se arrancó Orionis 1.10.3, se añadió la conexión `docs_sql` con `IConnectionManager.addConnection` y se eligió con `setDefaultName`.

Para cada idioma se extrajo el bloque que declara `async def transfer(` de la guía de transacciones y se ejecutó su cuerpo literal. La tabla `accounts` de esa instancia comenzó con los saldos 100 y 50. `transfer(1, 2, 10)` completó la transferencia. Después, `transfer(1, 99, 5)` lanzó `ValueError` porque faltaba la cuenta 99. Una única lectura final por idioma, `DB.select("SELECT balance FROM accounts ORDER BY id")`, devolvió `[90, 60]` en ambos casos. Ese resultado confirma tanto el commit inicial como la reversión del segundo débito. Se eliminó la tabla después de cada idioma, se cerraron las conexiones y se detuvo y eliminó la instancia con `SqlLocalDB.exe`.

## Alcance pendiente

Quedan pendientes los savepoints, niveles de aislamiento, reintentos tras deadlocks, contención entre escritores, TLS remoto, réplicas, DDL de migraciones y ejecución de la transferencia contra Oracle y Redshift.

