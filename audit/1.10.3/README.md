# Auditoría del manual de Orionis Framework 1.10.3

El manual se contrastó con **Orionis 1.10.3**, la distribución estable de PyPI y la release pública de GitHub al 1 de diciembre de 2026. El tag y la punta de `1.x` se resolvieron por separado a `67444ea556b98819d42b33dc518e9d6279882e70`. La fuente para repetir la revisión es el tag. El sitio de partida, `orionis-framework/docs@a3fa9e4`, anunciaba **1.10.0** en la introducción y en la instalación, aunque ya mostraba perfiles HTTP añadidos en 1.10.3. [Paquete](https://pypi.org/project/orionis/1.10.3/) · [Código de referencia](https://github.com/orionis-framework/framework/tree/v1.10.3/orionis) · [Manual de partida](https://github.com/orionis-framework/docs/tree/a3fa9e4)

## Inventario y matrices de seguimiento

El [inventario de la distribución](inventory.md) identifica los 27 paquetes de primer nivel y 733 exportaciones declaradas en 129 inicializadores. Cuenta las reexportaciones por ruta. El catálogo del sitio contiene 233 páginas de manual y dos recursos de contribución por idioma. Se conservaron las rutas públicas en inglés y en español.

| Alcance | Evidencia de la revisión |
| --- | --- |
| Aplicación, contenedor, tareas de fondo, Reactor, planificación, entorno, utilidades, concurrencia, introspección y fechas | [Matriz de plataforma](platform.md) |
| HTTP, peticiones salientes, autenticación, sesiones, tiempo real, MCP, esquemas, validación y vistas | [Matriz web](web.md) |
| Base de datos, ORM, caché, almacenamiento, colas, correo, hash y cifrado | [Matriz de datos y servicios](data.md) |
| Instalación, errores, localización, logs, pruebas, datos de ejemplo, despliegue y contribución | Matriz de esta página |

| Módulo o funcionalidad | Documentación actual | Problema detectado | Evidencia en el código | Prioridad | Corrección necesaria | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| Versión, instalación, esqueleto Blank | `getting-started`, instalación, arquitectura | La guía fijaba 1.10.0 y el primer comando fallaba al leer la plantilla de entorno. La alternativa manual copiaba el mismo archivo ausente. | [Esqueleto comprobado](https://github.com/orionis-framework/skeleton/tree/ce85880200c99768451c79b4e4c886ac345cffed) · [versión](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/metadata/framework.py) | P0 | Empezar por Git, uv, la referencia real, una clave privada y dos pruebas desde un proyecto vacío. Mantener la referencia del asistente con sus requisitos. | Corregido y ejecutado en Windows. Se verificaron las siete ramas para distinguir el defecto del instalador de la instalación de Orionis. |
| Primer controlador, DI y salud | `getting-started/quick-start`, `deployment/health-and-default-responses` | La guía enviaba al principiante a la raíz HTTP del stack Blank, donde todavía no existe una página. | [Router](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/http/routes/router.py) · [rutas del esqueleto](https://github.com/orionis-framework/skeleton/blob/ce85880200c99768451c79b4e4c886ac345cffed/bootstrap/app.py) | P0 | Comprobar `/up`, registrar `/greeting` con su controlador y leer `message` desde otra terminal. | Verificado con Reactor, Granian y peticiones HTTP por loopback en ambos idiomas. |
| Excepciones, `Catch`, informes y presentación | `exceptions` y sus tres guías | El ejemplo sin servidor dependía de un servicio sin definir y de un `await` sin contexto. El aviso de obsolescencia hacía referencia a la versión anterior. | [Runtime de informes](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/failure/runtime.py) · [handler](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/failure/base/handler.py) · [pruebas de Catch](https://github.com/orionis-framework/framework/blob/v1.10.3/tests/failure/test_catch.py) | P1 | Mostrar una operación con un error reproducible, entrega al hook y cierre de la aplicación. Separar los incidentes de los errores de bootstrap. | Script ES/EN ejecutado en el proyecto instalado. Se comprobó el recibo de entrega. |
| Traducciones, `Lang`, `ITranslator` y Jinja | `localization` y sus tres guías | El esqueleto incluía dos JSON vacíos. El primer ejemplo de traducción devolvía HTTP 500 incluso con sus archivos de mensajes correctos. | [Cargador](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/localization/loader.py) · [pruebas](https://github.com/orionis-framework/framework/blob/v1.10.3/tests/localization/test_integration.py) | P0 | Inicializar exclusivamente archivos vacíos, conservar mensajes existentes y verificar traducción, pluralización y selección por petición. | Reproducido y corregido en las guías. Probados saludos, DI, vista HTML en español y 404 para un idioma no admitido por el ejemplo. |
| Logging, `Log`, `ILogger`, canales, rotación y cierre | `logging` y sus tres guías | Se debía contrastar el efecto del ejemplo más allá de la respuesta JSON del controlador. | [Logger](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/logging/logger.py) · [rotación](https://github.com/orionis-framework/framework/blob/v1.10.3/tests/logging/test_rotation_regressions.py) | P2 | Verificar el nivel, el identificador de ruta y el registro escrito. Contrastar el ciclo de vida con las pruebas publicadas. | Se ejecutaron los fragmentos de configuración y cálculo del sufijo de rotación. Una petición real dejó el identificador esperado en el archivo de log tras el cierre. |
| Faker y factories | `faker` y los seis índices A–Z | El primer ejemplo necesitaba un modelo de otra guía. Los índices citaban un lockfile anterior. | [Fake](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/orm/factories/fake.py) · [stub](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/orm/factories/fake.pyi) · [lockfile](https://github.com/orionis-framework/framework/blob/v1.10.3/uv.lock) | P1 | Dar un ejemplo en memoria, distinguir generación de persistencia y comprobar los ejemplos regionales con Faker 40.54.0. | Ejecutados el ejemplo introductorio y los 682 ejemplos de proveedores por idioma, incluidas las ramas documentadas para dependencias opcionales. |
| Pruebas, `TestCase`, fachada `Test`, descubrimiento, inyección e informes | `testing` y sus cuatro guías | La salida redirigida de Reactor podía fallar por codificación en Windows. La descripción del procesador podía interpretarse como API de aplicación. | [TestCase](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/test/cases/case.py) · [runner](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/test/executors/runner.py) | P1 | Documentar UTF-8 al redirigir y distinguir el CLI/informe JSON de los objetos internos. | Pasaron las dos pruebas iniciales del esqueleto. Después, para cada idioma, Reactor descubrió 15 casos de precio, decoradores e inyección. Pasaron 12 y se omitieron tres según sus decoradores. Se reprodujo el fallo de salida en cp1252 y se verificó UTF-8. |
| Despliegue, ASGI/RSGI, Granian, proxies y supervisión | `deployment` y sus cinco guías | El servidor de desarrollo, las sondas de salud y la publicación con proxy tienen requisitos diferentes. | [Arranque y ciclo de vida](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/foundation/application.py) · [configuración de serve](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/console/commands/serve/launch.py) | P1 | Verificar comandos, opciones, archivos, directorio de trabajo y respuesta de salud. | Dockerfile construido y contenedor Linux consultado por loopback con HTTP 200. Compose validado y ambos XML de servicios Windows analizados por idioma. La instalación de servicios de sistema, DNS y TLS público quedó en revisión estática. |
| Contribución y despliegue del manual | `contribute/guide` y página de colaboradores | El repositorio de documentación faltaba en la tabla y ambas páginas enviaban propuestas a una rama del framework que no existía en el remoto. | [Repositorio de documentación](https://github.com/orionis-framework/docs) · [workflow](../../.github/workflows/deploy.yml) | P2 | Distinguir la rama estable del framework del destino del sitio y enlazar los comandos del proyecto. | Ramas remotas y workflow comprobados. El estado de publicación se verifica por commit y por contenido servido. |

## Incidencias de implementación observadas

- **Instalador 1.1.0 y esqueletos actuales.** La creación no interactiva de Blank salió con código 2 al buscar `.env.example` o `env.example`. Los siete árboles remotos proporcionaban `.env.reference`. La instalación manual publicada en la guía se comprobó con el esqueleto Blank y el paquete estable de PyPI.
- **Archivos de idioma vacíos del esqueleto Blank.** `resources/lang/en.json` y `es.json` eran archivos de cero bytes. El cargador falló con `TranslationSyntaxException` en una petición real. Inicializar los archivos vacíos con `{}` permitió utilizar las traducciones de los subdirectorios sin cambiar el código del framework.
- **Salida de Reactor en Windows.** En una salida redirigida que utiliza cp1252, la representación de símbolos de estado puede lanzar `UnicodeEncodeError`. El mismo test pasó con UTF-8.
- **Configuración SMTP desde `.env`.** Se reprodujo un `TypeError` al declarar por separado una URL, un usuario o una contraseña como `""`, y al escribir `MAIL_ENCRYPTION=none`. El lector de entorno convierte esas entradas en `None`. La [guía de configuración](../../src/content/docs/es/mail/configuration.md) explica cómo omitir las credenciales opcionales y cómo forzar el tipo cadena cuando el servidor acepta correo local sin cifrar.

## Resultados de la validación

| Comprobación | Resultado observado |
| --- | --- |
| Ejemplos Python del manual completo | 5.718 fragmentos analizados, 5.652 imports explícitos y 3.760 firmas de llamadas comprobadas contra el tag, sin errores detectados por el verificador. |
| Primera aplicación | Instalación de Blank desde cero en Windows, clave de aplicación, pruebas nativas y de la guía, rutas HTTP, respuestas JSON/HTML, archivos de log, traducciones e informe de excepción. Se ejecutaron los ejemplos EN y ES. El contenedor Linux del manual respondió con HTTP 200 en `/up`. |
| Fechas y plataforma | Se comprobaron las 51 firmas de `DateTime`, las 24 exportaciones de fachadas y los 72 comandos de Reactor en ambos idiomas. Pasaron 203 pruebas seleccionadas del tag en Windows. El [detalle de plataforma](platform.md) identifica los bloques ejecutados. |
| HTTP, validación y servicios | El [detalle web](web.md) registra las peticiones ASGI, los ocho métodos del cliente saliente probados con transporte simulado, sesiones, vistas, tiempo real y MCP. El [detalle de datos](data.md) incluye SQLite y las instancias temporales de PostgreSQL, MySQL, Oracle, SQL Server, Redis, Memcached y SMTP/TLS local. |
| Datos de ejemplo | Se ejecutaron los 682 ejemplos de los proveedores de Faker en cada idioma, con las versiones de la distribución documentada. |
| Sitio | Pasaron las 31 pruebas del repositorio. Astro generó 471 páginas. La validación posterior comprobó 470 páginas localizadas, 3.844 enlaces internos, traducciones, anclas, sitemap e índice de búsqueda. |
| Navegación | Con Chromium se abrió la instalación desde el inicio y se encontró la guía de fechas mediante el menú en ambos idiomas, a 390 y 1.440 píxeles. Se comprobaron el selector de idioma, el menú móvil, las metadescripciones y la ausencia de errores de página y desbordamiento horizontal. |

Los verificadores de datos, web, plataforma y Faker pasaron también en Linux con Python 3.14.6, el paquete de PyPI 1.10.3 y las dependencias de su lockfile. Las cifras por área pueden incluir los mismos fragmentos examinados por el verificador global. La columna de estado de cada matriz indica cuáles se ejecutaron.

Durante la instalación limpia del sitio, npm informó de 24 alertas en el árbol de dependencias fijado por el repositorio, incluidas 16 de gravedad alta y una crítica. El lockfile utilizado es el de la rama de publicación. La evaluación y actualización de esas dependencias queda pendiente.

## Estado de publicación al 1 de diciembre de 2026

El [workflow de GitHub Pages](../../.github/workflows/deploy.yml) se activa con un push a `master` en `orionis-framework/docs`. Durante la auditoría, la protección de esa rama exigía una pull request y permitía una excepción administrativa. El flujo autorizado requería un push directo respetando esa protección, por lo que la revisión quedó en commits locales. El [último despliegue comprobado](https://github.com/orionis-framework/docs/actions/runs/46780486286) correspondía a `a3fa9e4`. La introducción pública todavía anunciaba 1.10.0 en ambos idiomas.

## Repetir las comprobaciones

Para los verificadores de Python usa un entorno con Python 3.14 y las dependencias bloqueadas de `v1.10.3`. Ejecuta los comandos desde este repositorio. El primer verificador necesita un checkout del tag sin cambios en el código de Orionis. El recorrido de instalación necesita Git, uv, acceso a GitHub/PyPI y puertos de loopback. Cada idioma usa su propia aplicación temporal.

Antes de ejecutar los comandos, activa UTF-8 para Python y sus procesos hijos. En PowerShell usa `$env:PYTHONUTF8 = '1'`. En Bash o Zsh usa `export PYTHONUTF8=1`. Esto también permite guardar la salida de Reactor en un archivo en Windows.

```shell
python -B audit/1.10.3/check_examples.py ../framework
python -B audit/1.10.3/check_first_app.py
python -B audit/1.10.3/check_faker.py
python -B audit/1.10.3/platform_examples.py
python -B audit/1.10.3/verify_data.py en
python -B audit/1.10.3/verify_data.py es
python -B audit/1.10.3/check_web_examples.py en
python -B audit/1.10.3/check_web_examples.py es
npm ci
npm run docs:test
npm run docs:validate
npm run build
```

El análisis global comprueba sintaxis, imports explícitos de Orionis y firmas de llamadas directas resolubles, incluidas las fachadas con stub. No equivale a ejecutar un fragmento. Las matrices registran por separado los flujos ejecutados, las pruebas con dobles, la revisión de código y las dependencias externas. El resultado de Astro comprueba HTML, anclas, traducciones y enlaces internos. La verificación pública de un cambio requiere que el commit esté en la rama de despliegue y que el sitio sirva ese contenido.
