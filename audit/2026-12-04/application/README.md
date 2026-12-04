# Aplicación, introspección y contribuciones

Se revisaron 13 rutas de aplicación y contenedor, nueve de introspección y dos de contribución en ambos idiomas. Las páginas modificadas fueron `application`, `application/async`, `application/container/providers`, `utilities/introspection/instances`, `contribute/guide` y la página Astro `contribute/contributors`. Se conservan las URL existentes. La referencia para el comportamiento es el núcleo 1.10.3 (`67444ea5`), la documentación parte de `c62e2113` y las aplicaciones se construyeron sobre el Blank `ce858802`.

## Superficie por símbolo

[superficie.tsv](superficie.tsv) revisa 431 candidatos originalmente D del inventario. Cada fila contiene el símbolo completo, decisión, motivo y página que lo contextualiza en ambos idiomas. Las 431 referencias apuntan a archivos existentes en EN y ES. Las siete filas C conservan una página de contexto sobre el registro, sin presentar el almacenamiento privado como contrato para construir aplicaciones.

| Área | Elementos resueltos | Criterio y evidencia |
| --- | ---: | --- |
| `Loop` | 7 | Clase reexportada en `orionis.aio`. Se comprobó la creación, propiedad de las tareas y el cierre contra `orionis/aio/loop.py` y `orionis/failure/runtime.py`. |
| `Application` | 48 | Se cotejaron los nombres públicos definidos por la clase con `IApplication`. El accesor de clase `current()` es una entrada concreta documentada por separado. |
| `Directory` | 46 | Se contrastaron los métodos públicos con `IDirectory`, el punto de acceso de `Application.path()` y los directorios que usa el bootstrap. |
| Contenedor, proveedores y fachadas | 31 | Se identificaron contratos de registro y resolución, extensiones y los modelos `Binding` y `Lifetime` que usa internamente el registro. |
| Introspección | 299 | Se cotejaron las clases reexportadas y sus métodos con los contratos y las guías correspondientes. Los registros y campos de firmas se clasificaron por el resultado de descubrimiento que representan. `getAttributeDocstring` tiene pruebas y una implementación pública, aunque falta en la anotación de retorno de la fábrica. |

Resultado de este lote: 390 A, 34 B y 7 C. La clasificación refleja el papel y las pruebas disponibles para cada entrada. Las cifras de ejecución siguientes corresponden a suites y recorridos concretos y no equivalen a 431 ejecuciones individuales.

## Recorridos ejecutados

- **Inyección y proveedores.** Cuatro proyectos Blank temporales cargaron los controladores y las rutas extraídos del Markdown inglés y español, primero con el proveedor inmediato y después con el diferido. Se usó el entorno de la edición, un puerto libre de `127.0.0.1`, `APP_NAME=blog` y datos ficticios. Tras `GET /up`, los 12 GET de negocio devolvieron 200. `/app-info` devolvió `{"name":"blog","created":true}`, `/catalog` devolvió `{"products":["book","lamp"]}` por constructor y `/catalog-summary` devolvió `{"products":2}` por método. Se verificaron también el registro explícito del proveedor y la activación del diferido con `ICatalog`.
- **Propiedad de tareas.** Un bootstrap headless abrió una operación de observación y creó una tarea con `Loop.createTask` dentro y otra fuera de ella. Se esperó el inicio de ambas antes de invocar `await app.aclose()`. La tarea supervisada quedó cancelada y alcanzó su bloque `finally`. La segunda siguió pendiente hasta que el llamador la canceló y esperó expresamente. Se corrigió la afirmación en español que negaba la supervisión y se precisó en inglés cuándo ocurre.
- **Introspección.** Con la clase importable `ReportService` del ejemplo se comprobó que `ReflectionInstance(service).getAttributeDocstring("title")` y el objeto real devuelto por `Reflection.instance(service)` devuelven `str.__doc__`. El método falta en `IReflectionInstance`. El constructor concreto resuelve esta diferencia para código con verificación estática.
- **Contribución.** Se cotejaron comandos y plataformas con `.github/workflows/test.yml` del tag. Desde una copia temporal `ruff check ./orionis/ --statistics` terminó con código 0. El ejecutor acepta `--continue-on-error --windows-temp` y la comprobación independiente `python -B -m unittest tests.test_naming_conventions` dio cinco pruebas aprobadas. La guía indica cómo localizar la API de la edición para extensiones y distingue la configuración local de SonarLint. Las páginas de colaboradores se cotejaron con `src/utils/contributors.ts` y las cuatro fuentes que combina durante el build. No se enviaron cambios a GitHub ni se congelaron conteos dinámicos.

Las siguientes suites se ejecutaron en una exportación temporal del tag con el intérprete 3.14 de su entorno bloqueado. Para cada carpeta se usó `python -X utf8 -B reactor test --start-dir tests/<carpeta> --no-panel --verbosity 1`.

| Carpeta | Aprobadas | Omitidas | Fallidas |
| --- | ---: | ---: | ---: |
| `aio` | 74 | 2 (uvloop en Windows) | 0 |
| `container` | 264 | 0 | 0 |
| `foundation` | 255 | 0 | 0 |
| `introspection` | 792 | 0 | 0 |

Las pruebas directas cubren el servidor local, ciclo de vida, retorno concreto de reflexión y controles de contribución descritos arriba. La inspección de fuentes y las suites de regresión sustentan el resto de las filas. La ejecución nativa de `uvloop` requiere una plataforma compatible.
