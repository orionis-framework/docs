# Clasificación de las 36 entradas que quedaban abiertas

Se revisaron las 36 entradas D del inventario contra el commit `67444ea556b98819d42b33dc518e9d6279882e70`, etiqueta `v1.10.3`. Para esta edición quedaron dos entradas de aplicación (A), seis de extensión (B) y 28 internas (C). Cada fila conserva la declaración de origen, un consumidor del núcleo, una prueba oficial, el resultado observado y una referencia en cada guía. Cuando el nombre es interno, la guía enlazada explica la operación que sí puede usar el lector. [Estado antes de revisar](iniciales.tsv) · [Decisiones por símbolo](decisiones.tsv) · [Inventario actualizado](../elementos.tsv)

| Módulo | Entradas | A | B | C | Qué determina la clasificación en 1.10.3 |
| --- | ---: | ---: | ---: | ---: | --- |
| Autenticación | 2 | 0 | 2 | 0 | Una integración que posee un ámbito del contenedor puede publicar y recuperar su contexto mediante `bind_auth_context` y `current_auth_context`. Para un controlador, la vía habitual es `Auth.context()` o la inyección de `IAuthenticationContext`. |
| Consola | 25 | 0 | 0 | 25 | Se revisaron clase y miembros de `ILoader` (5), `IExecutor` (4), `IHelpCommand` (3) e `IVarDumper` (13). Al registrar sustitutos de los cuatro ABC antes del arranque, Reactor conservó sus implementaciones concretas y la fachada de depuración siguió resolviendo `IDumper`. |
| Cifrado | 1 | 1 | 0 | 0 | `Encrypter.SUPPORTED_CIPHERS` permite consultar los identificadores admitidos. Las pruebas y las dos guías distribuidas con la etiqueta respaldan la lectura del `frozenset`. |
| Localización | 1 | 1 | 0 | 0 | Las guías publicadas ya daban el import, el resultado y el error de `validate_locale`. La sonda verificó códigos con región y escritura y el rechazo de entradas inválidas. La guía existente era correcta en ambos idiomas. |
| MCP | 1 | 0 | 0 | 1 | `TransportName` se usa para anotar el dispatcher. El objeto público `McpRequest` declara su propio tipo para `transport`. Una herramienta recibió `http`, `stdio` y `test` por las tres vías ensayadas. |
| ORM | 4 | 0 | 4 | 0 | Las referencias de planes ya importaban `SUPPORTED_OPERATORS` y `COLUMNLESS_WHERE_TYPES`. La integración puede consultarlas al recorrer un plan y reconocer `HasOneOrManyRelation` y `RelationsMixin` en objetos del ORM. La evidencia de estos tipos cubre inspección y lectura. |
| Soporte | 2 | 0 | 0 | 2 | El único consumidor del nombre `IExceptionParser` dentro del paquete es la implementación concreta. `Parser.exception()` la construye directamente. La aplicación lee `toDict()` sobre el objeto devuelto. |
| **Total** | **36** | **2** | **6** | **28** | **0 D pendientes** |

## Cuatro entradas públicas del formateador

El inventario anterior incluía el protocolo interno y su declaración de `toDict`. Faltaban la fábrica y la operación que recibe la aplicación. Se añadieron por separado `Parser`, `Parser.exception`, `ExceptionParser` y `ExceptionParser.toDict`. El manual incluido en el tag ya documentaba esta cadena en `orionis/support/docs/en/facades-and-runtime-utilities.md:67` y su equivalente español. La prueba de la fábrica comprueba el tipo, la prueba del formateador comprueba las cuatro claves y el ejemplo de cada traducción verifica que dos accesos sobre la misma instancia devuelven el mismo diccionario. [Entradas de consumo y pruebas](alternativas.tsv)

El inventario pasa de 6.280 a **6.284 entradas**. Las ocho reclasificadas como públicas y las cuatro incorporadas llevan la superficie pública de 6.135 a **6.147**. La matriz tiene 4.623 entradas A, 1.524 B y 137 C. Las 4.504 verificaciones de la pasada anterior conservaron su nivel, prueba y referencias bilingües. Las columnas `candidatas_en/es` conservan las pistas usadas para encontrar las páginas. `pistas_en/es` incorpora además los destinos confirmados para poder recorrer el índice en ambos sentidos.

## Cambios en el manual

Se corrigieron ocho páginas lógicas en inglés y español. La documentación de consola explica el cargador que utiliza Reactor, cómo pedir ayuda de un comando y cómo se muestran sus estados. También corrige el comportamiento de `exitSuccess()` y `exitError()`, que llaman a `sys.exit` con 0 y 1. La prueba oficial verificó el paso por `finally` y el vaciado de búferes. [Salida de consola EN](../../../src/content/docs/en/console/console-output.md) · [Salida de consola ES](../../../src/content/docs/es/console/console-output.md)

Las otras páginas revisadas con cambios son la caché de comandos, el contexto de autenticación por sesión, el catálogo de cifrados, los planes de consulta, las relaciones del ORM, los metadatos de herramientas MCP y las utilidades del formateador. Las dos traducciones de este último incluyen un ejemplo ejecutable. En los HTML generados se contrastaron 26 párrafos de los 16 archivos localizados.

## Pruebas y reproducción

| Lote | Casos oficiales aprobados | Comprobaciones complementarias |
| --- | ---: | --- |
| [Consola](consola.tsv) | 460 | 108 de core, 317 de output y 35 de debug. Se contrastaron las declaraciones de las 25 entradas y se arrancó una aplicación con sustitutos en el contenedor. |
| [ORM](orm.tsv) | 9 | Cuatro ejemplos literales EN/ES. Inspección de los doce operadores, las cuatro clases de cláusula sin columna y las relaciones de modelos. Compilación con SQLite. |
| [Servicios](servicios.tsv) | 6 | Publicación y recuperación del contexto con su ámbito, lectura del catálogo de cifrados, valores de idioma y llamada a una herramienta por HTTP ASGI, STDIO en memoria y cliente de prueba. |
| [Soporte](soporte.tsv) | 32 | Consumidores del protocolo en el tag, retorno de la fábrica, tipo concreto, claves e identidad del diccionario. Ejecución de las dos traducciones. |
| **Total de esta revisión** | **507** | Los cuatro lotes usan casos de archivos distintos. Las sondas adicionales tienen sus propias aserciones. |

Desde la raíz del worktree de documentación, usa el Python 3.14 del entorno aislado con las dependencias bloqueadas del tag. El primer argumento de cada comprobador señala el repositorio Git del framework. Las pruebas que requieren arranque se ejecutan con Reactor. El proceso de consolidación valida las rutas y líneas de código y pruebas contra los objetos de Git.

```powershell
$py = Join-Path $env:TEMP 'orionis-release-67444ea-venv/Scripts/python.exe'
$rev = 'audit/2026-12-04/ambiguas'
& $py -X utf8 -B "$rev/verificar_consola.py" ../framework
& $py -X utf8 -B "$rev/comprobar_orm.py" ../framework --tag-tests
& $py -X utf8 -B "$rev/comprobar_servicios.py" ../framework
& $py -X utf8 -B "$rev/comprobar_soporte.py" ../framework
& $py -X utf8 -B "$rev/consolidar.py" ../framework
& $py -X utf8 -B audit/2026-12-04/inventario.py ../framework
& $py -X utf8 -B audit/2026-12-04/repetir.py ../framework static
npm.cmd run build -- --force
& $py -X utf8 -B audit/2026-12-04/sitio.py
```

La construcción generó 471 páginas. Se recorrieron 470 variantes localizadas y 9.008 destinos internos sin incidencias. Se conservaron las anclas de la base documental y pasaron los recorridos de teclado, menú, búsqueda e idioma en Chromium a 390 y 1.440 píxeles.

La clasificación corresponde a los consumidores y a las formas de uso de 1.10.3. Las condiciones de prueba de servicios externos y despliegues del resto del manual constan en el [informe global](../resultados.md).

