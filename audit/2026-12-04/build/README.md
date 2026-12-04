# Construcción y servicios de aplicación

La referencia de este registro es el código de la etiqueta `v1.10.3` (`67444ea556b98819d42b33dc518e9d6279882e70`) y el contenido del manual en `c62e21134591aa186b99f117be779f0049476e7d`. Las rutas de las páginas parten de `src/content/docs/{en,es}/`. Las rutas Python parten de la raíz del núcleo. La rama de trabajo del usuario contiene otra edición; sus cambios y los de las versiones posteriores del núcleo quedan fuera de estas pruebas. El orden fue localización → validación → vistas → sesiones y autenticación → criptografía → HTTP → realtime → MCP.

## Localización

Se contrastaron la introducción y las tres páginas de cada idioma, los contratos, las fachadas y las cuatro clases concretas de `orionis/localization`. La prueba leyó del Markdown ambos juegos de recursos y controladores reales, los colocó en un proyecto temporal y utilizó `Application.withRouting`, `app.create()` y el transporte ASGI de HTTPX en proceso. En cada idioma pasaron ocho peticiones: `/hello/{es,en,fr}`, `/greeting/es`, `/reports/{es,en,fr}` y `/report-summary/es`. Se comprobaron los estados 200, 404 y 422, el texto de los mensajes, la cabecera de idioma y el HTML pluralizado. También se ejecutaron el servicio de notificación por contenedor y los seis servicios de mensajes del manual. La prueba de carga standalone usó JSON real y el constructor publicado. El nuevo ejemplo preservó literalmente `:name_full (Ada)`. Se corrigió el ancla de preparación del esqueleto Blank en español.

Todas las filas siguientes corresponden a los dos idiomas. En las filas con dos entradas, la implementación y el contrato o fachada comparten la capacidad. La suite de la etiqueta se ejecutó con `python -X utf8 -B reactor test --start-dir=tests/localization --no-panel --verbosity 1` en una exportación de Git. Pasaron 153 pruebas, sin omisiones. El intérprete del entorno bloqueado, Python 3.14.6 en Windows, importó el paquete desde esa exportación. Las pruebas no evaluaron permisos de enlaces simbólicos en otras plataformas.

| Símbolo o configuración | Superficie y página | Evidencia de comportamiento |
| --- | --- | --- |
| `support/facades/lang.py::Lang`, `localization/contracts/translator.py::ITranslator` (rutas bajo `orionis/`) | Aplicación · `localization/application-and-views` | Se usaron la fachada, el constructor y la inyección en métodos en las peticiones reales. |
| `localization/translator.py::Translator.get` | Aplicación · `localization/translating-content` | JSON, fallback, capitalización e interpolación literal ejecutados. |
| `Translator.has` | Aplicación · `localization/translating-content` | Fallback habilitado y deshabilitado en el ejemplo `TranslationStatus`. |
| `Translator.choice` | Aplicación · `localization/translating-content` | Coincidencia exacta, intervalo y selección posicional con `InventoryMessages`, `ReportMessages` e `ItemMessages`. |
| `Translator.missing` | Aplicación · `localization/translating-content` | Callback recibe clave e idioma, interpolación y restauración con `None`. |
| `Translator.setLocale`, `Translator.getLocale` | Aplicación · `localization` y `localization/translating-content` | Cambio y lectura con recursos temporales y suite de integración. |
| `Translator.availableLocales` | Aplicación · `localization/messages-and-locales` | Descubrimiento de `("en","es")` y suite del loader. |
| `Translator.reload`, `Translator.forget`, `Translator.flush` | Aplicación · `localization/messages-and-locales` | Invalidación diferida, retorno booleano y vaciado en suite y traductor standalone. |
| `localization/loader.py::TranslationLoader.load, availableLocales`, `contracts/loader.py::ITranslationLoader` | Extensión · `localization/messages-and-locales` | Carga de archivos agrupados, precedencia del archivo raíz y descubrimiento en `tests/localization/test_loader.py`. |
| `localization/repository.py::TranslationRepository.get, has, forget, flush, loadedLocales`, `contracts/repository.py::ITranslationRepository` | Extensión · `localization/messages-and-locales` | `tests/localization/test_repository.py` y `test_cache_limits.py` cubren caducidad negativa y expulsión. |
| `localization/manager.py::LocalizationManager.translator`, `contracts/manager.py::ILocalizationManager` | Extensión · `localization/messages-and-locales` | `tests/localization/test_manager.py`, `test_manager_concurrency.py` y servicio compartido consumido por la aplicación temporal. |
| `localization/provider.py::LocalizationProvider.register, boot` | Integración interna del provider nativo · `localization/application-and-views` | Registro real de contratos y fachada. Una aplicación usa el contrato resuelto. |
| `localization/exceptions.py::TranslationException, InvalidLocaleException, TranslationSyntaxException, TranslationFileNotFoundException` | Aplicación/extensión · `localization/messages-and-locales` | Jerarquía y ramas de carga en `test_exceptions.py`, `test_loader.py` y `test_loading_regressions.py`. |
| `localization/types.py::TranslationMap, MissingKeyHandler` | Extensión · `localization/messages-and-locales`, `localization/translating-content` | Alias de diccionario y callback visibles en los contratos. `LocaleCache` describe la representación para consumidores de tipos. tests/localization/test_types.py exige ese alias publicado. El repositorio mantiene privada la caché concreta. |
| `localization/validators.py::validate_locale` | A · `localization/messages-and-locales` | Se ejecutó el import documentado y se comprobó que la función conserva la grafía de un código válido y lanza `InvalidLocaleException` para entradas inválidas. La guía publicada de 1.10.3 ya mostraba este uso. [Evidencia](../ambiguas/servicios.tsv) |
| `foundation/config/app/entities/app.py::App.locale, fallback_locale, language_path`; `APP_LOCALE, APP_FALLBACK_LOCALE, APP_LANGUAGE_PATH` | Configuración · `localization/messages-and-locales` | Lectura de `config/app.py` y `LocalizationManager`, resolución desde la raíz temporal. |
| `view/globals/` → `trans, __, choice, locale, locales` | Aplicación · `localization/application-and-views` | `/reports/es`, `/reports/en` y `tests/localization/test_integration.py` ejercitan Jinja con el provider real. |

## Validación

La referencia de restricciones define 49 controladores, uno por nombre exportado en `orionis.schemas.constraints.__all__`. El comprobador compara ese conjunto con los encabezados y ejecuta ambos casos de cada controlador a través de la aplicación. Procesa los JSON de la página, dos peticiones multipart por cada una de las cuatro reglas de archivo, imágenes PNG generadas con dimensiones reales, el resolvedor del sistema para `localhost` y SQLite en un directorio temporal para `Unique`. Con el entorno bloqueado de la etiqueta, pasaron **98/98 respuestas por idioma** (49 respuestas 200 y 49 respuestas 422). Los controladores y los esquemas vienen del Markdown. El registro de cada método usa una ruta distinta para aislarlos dentro del mismo proceso. Los comandos `curl` no se ejecutaron desde una shell.

Para repetir la prueba de los 49 controladores, usa el comprobador `web` conservado en el historial y referenciado por el registro general. El validador complementario compara los nombres de las dos guías con el catálogo de exportaciones y repite los casos nuevos sobre nombres de campos, rutas JSON, traducciones y errores al renderizar.

```powershell
& $python -X utf8 -B audit/2026-12-04/repetir.py $repositorioNucleo web en
& $python -X utf8 -B audit/2026-12-04/repetir.py $repositorioNucleo web es
& $python -X utf8 -B audit/2026-12-04/build/comprobar_limites.py $fuentes
```

Además se ejecutó `Validator.validate({"displayName":"Ada"}, Contact)` con `class Contact(Schema, rename="camel")` y un campo `display_name: str`. `toDict()` produjo `{"display_name":"Ada"}`. Se aclaró esta diferencia en ambas guías `validation/declaring-schemas`. El código relevante es `orionis/schemas/{schema.py::Schema.toDict, validator.py::Schema.validate}`. La forma JSON esperada no se dedujo a partir del nombre Python.

## Autenticación

`orionis/http/default/controllers/profile_controller.py::ProfileController` importa `app.models.user.User` a nivel del módulo. En el ejemplo de aplicación del tag se ejecutó la importación y la comprobación de `resources/views/profile/index.html`. El resultado fue `ProfileController True`. Las páginas `authentication/session-authentication` ahora incluyen ese diagnóstico en inglés y español. La distribución aislada con una aplicación sin ese módulo no aporta el modelo del starter. La prueba de importación no verifica el cambio de contraseña ni el guard de sesión.


### Contratos y fachadas de autenticación

Se siguieron los bindings de `orionis/auth/provider.py`, sus constructores consumidores y los delegados de `orionis/auth/manager.py`. Los nombres abreviados de los contratos siguientes pertenecen a `orionis.auth.contracts`. Las páginas citadas tienen equivalentes EN y ES. Las llamadas por el gestor o la fachada que comparten una implementación figuran juntas.

| Contrato y origen en `orionis/auth/` | Aplicación o extensión | Página y comprobación |
| --- | --- | --- |
| `IAuthenticatable.getAuthIdentifierName, getAuthIdentifier, getAuthPassword` (`contracts/authenticatable.py`), `IAuthorizable.getAuthorizableType, getAuthorizableId` (`contracts/authorizable.py`) | Contratos de los modelos. La aplicación puede emplear los mixins `Authenticatable` y `Authorizable`. El primer conjunto identifica y autentica. El segundo identifica al titular de una asignación de permisos. | `authentication/session-authentication`, `authentication/authorization`. Lectura del modelo `app.models.user.User` del tag y pruebas de los traits. |
| `IGuard.name, resolve` (`contracts/guard.py`); `ISessionGuard.attempt, login, logout` (`contracts/session_guard.py`) | `Auth.guard(name)` selecciona uno de los guards registrados. Para extensiones, `await guard.resolve(request)` devuelve `GuardResult` o `None`. El guard de sesión añade `attempt` y `logout` asíncronos, `login(request, identity)` síncrono. La operación de aplicación `Auth.login(identity)` es asíncrona y actualiza el contexto. | `authentication/configuration-and-guards`, `session-authentication`, `middleware`. Inspección de las dos clases en `guards/` y del registro construido por el gestor. Escribir un nombre en configuración no incorpora un backend. |
| `IIdentityProvider.retrieveById, retrieveByCredentials, validateCredentials, updateRememberToken` (`contracts/identity_provider.py`) | Extensión que los guards reciben del contenedor. Los dos primeros métodos buscan la identidad, el tercero comprueba credenciales y el cuarto permite, si se implementa, reemplazar el token recordado de forma condicional. Todos se esperan con `await`. | `authentication/configuration-and-guards`, `session-authentication`. Cuerpos de `identity/provider.py`, `guards/session_guard.py`, `guards/token_guard.py` y `remember.py`. |
| `IAuthorizer.can, canAny, canAll, hasRole, allows, registerPolicy` (`contracts/authorizer.py`); `IPolicy.before` (`contracts/policy.py`) | Extensión. El autorizador recibe el contexto en las consultas asíncronas. `Auth` entrega el contexto activo. El registro de políticas es síncrono. La policy de la aplicación decide sobre un recurso y su hook puede delegar. | `authentication/policies` ahora explica los argumentos explícitos. Se comprobaron las seis firmas con `inspect.signature`, `iscoroutinefunction` y el cuerpo de `authorization/authorizer.py`. |
| `IPermissionRepository.loadFor` (`contracts/permission_repository.py`); `IAuthorizationSnapshot.permissions, roles, abilities, can, hasRole` (`contracts/snapshot.py`) | Extensión de lectura e interfaz de consulta. `await loadFor(identity)` devuelve primero los permisos efectivos y después los roles, como dos `frozenset`. `PermissionRegistrar` administra las asignaciones. El repositorio predeterminado incluye en los permisos los heredados por rol. El snapshot incorpora los límites de la credencial para evaluar `can`. | `authentication/authorization`, `personal-access-tokens`. Se siguió `authorization/repository.py::loadFor` y `context/context.py` hasta la carga y construcción del snapshot. |
| `IAuthenticationContext.identity, guard, abilities, credentialId, isAuthenticated, isGuest, identifier, authorization` (`contracts/context.py`); `IAuthManager` (`contracts/manager.py`) | API de aplicación con ámbito de petición. El contexto ofrece identidad y credencial, y `await context.authorization()` resuelve el snapshot. La fachada `Auth` delega en el gestor. | `authentication/session-authentication`, `authorization`, `personal-access-tokens`. Registro scoped del contexto y singleton del gestor. |
| `IAccessTokenRepository.create, findByPlainText, touch, revoke, revokeAll, purgeExpired` (`contracts/token_repository.py`) | Contrato de almacenamiento y tareas de mantenimiento. La guía usa el repositorio para administración y la API del modelo para emitir credenciales. | `authentication/personal-access-tokens`. Contrato, binding del provider y pruebas en `tests/auth`. No se expusieron secretos. |

## Vistas, HTTP y transports

| Sección del manual (EN y ES) | Comprobación ejecutada y nivel | Límite o decisión |
| --- | --- | --- |
| `views`, `views/providers-and-extensions` | Las dos primeras rutas de demostración se construyeron con el Markdown de cada idioma. ASGI devolvió 200, la lista de funcionalidades y el resultado esperado del filtro monetario, helper asíncrono y extensión de Jinja. `IViewEnvironment.addGlobal, addFilter, addTest, addExtension` son el contrato de extensión. | Los nombres registrados se consumen en las plantillas. El provider configura el entorno durante el arranque. |
| `views/configuration-and-cache`, `views/rendering-templates` | Una vista principal ausente produjo `ViewTemplateNotFoundException`. Un `include` requerido y un `extends` con dependencia ausente produjeron `ViewRenderException` y conservaron `jinja2.TemplateNotFound` como causa. Repetido EN/ES con `View.make`, `IViewFactory`, `PendingView` y `Jinja2Engine.render` reales. | Ambas guías corregidas. La suite cubre el motor y sus workers. La saturación no se intentó reproducir con usuarios o tráfico externo. |
| `sessions` y sus tres guías | Suite `tests/session` más ejemplo WEB de sesión, cookie, CSRF y flash por ASGI en el comprobador `web`. `contracts/session.py::ISession` ofrece operaciones de lectura y escritura síncronas. `contracts/store.py::ISessionStore` ofrece persistencia asíncrona. La guía `configuration-and-security` documenta las propiedades `dirty, isNew, invalidated, wantsRegenerate`. | Comportamiento local comprobado. La verificación de servicios persistentes compartidos por varios hosts sigue pendiente en infraestructura específica. Sin cambio de página por este punto. |
| `cryptography/encryption`, `cryptography/encryption/encrypting-values`; hashing y almacenamiento de contraseñas | `IEncrypter.encrypt, decrypt` y la fachada `Crypt` se probaron con una clave aleatoria de 32 bytes en un proyecto desechable. Se verificó que la cadena vacía falla y dos espacios se recuperan intactos. Las dos guías de cifrado de valores ahora distinguen estos casos. `tests/encrypter` y `tests/hashing` cubren el servicio y sus drivers. | Ningún secreto local se utilizó ni quedó registrado. No se cambiaron claves persistidas. |
| `http`, especialmente `http/requests` | `Request.queryParams.get/getAll`: el handler literal `inspect_request` procesó dos peticiones ASGI por idioma, con valor vacío/repetido y con clave omitida. `orionis/http/payload/estructures/query_params.py` conserva los valores vacíos. El comprobador `web` cubre además múltiples formatos de cuerpos y respuestas. | Añadido el ejemplo de omisión frente a cadena vacía. No hay garantía nueva para otros frameworks o proxies. |
| `http-client`, especialmente `http-client/responses` | `orionis/http/client/response.py::ClientResponse.json`: comprobados significado de `None` y `""`, y la diferencia entre `json("build.id")` y `json()["build.id"]` usando bytes JSON en una respuesta completa. | El ejemplo verifica decodificación. Los tests con `Http.fake` verifican el despacho y tratamiento local de solicitudes, no disponibilidad de ningún proveedor remoto. |
| `realtime`, `realtime/groups-and-deployment`, `realtime/javascript-client` | El contrato `orionis/realtime/contracts/connection.py::RealtimeConnectionLike` define `context, hub, protocol, ready, closing, sendEncoded, invoke`. La nueva tabla explica la relación con `IConnectionManager`, `manager.py` y `clients.py`. Se verificaron los exports y consumidores, y las integraciones de los dos runtimes. | La prueba de cliente usó el paquete fuente de `D:\WORKSPACE\ORIONIS_FRAMEWORK\realtime-client`, exportado de `v1.0.1` (`1803fabd66d0adc1a4034d45fc730b0bb5f9c538`), con los servidores Python 1.10.3 locales ASGI y RSGI. La distribución entre workers mediante un backplane externo sigue pendiente. |
| `mcp`, especialmente `mcp/testing` | El test de saludo de cada idioma y una herramienta temporal que devuelve `McpResponse.error("No greeting available")` se invocaron mediante `TestCase.mcp`, `McpTestClient.tool` y el dispatcher. Pasaron las cuatro pruebas. El contenido del error satisface `assertTextContains` y el mismo resultado hace fallar `assertOk`. | Guía de pruebas corregida en ambos idiomas. Ningún inspector, cliente LLM o servicio remoto intervino. |

El archivo web histórico presenta la matriz de los otros ejemplos y referencias de estos capítulos. Se comprobó con Git que ninguno de los Markdown EN/ES de estas secciones había cambiado entre `7367c730829aa2faf6ab04917c94d57f1dcb546c` y la base `c62e211`. La reproducción actual de ejemplos se registra aparte de los casos de revisión estática del informe anterior. [Matriz web del mismo tag](https://github.com/orionis-framework/docs/blob/7367c730829aa2faf6ab04917c94d57f1dcb546c/audit/1.10.3/web.md)

### Pruebas del tag en Windows

Se ejecutó `python -X utf8 -B reactor test --start-dir=tests/<área> --no-panel --verbosity 1` desde la exportación Git, verificando origen e identidad de la versión. Los diez procesos terminaron con código 0. Se excluyó el endpoint opcional de Redis del entorno para impedir accesos a servicios externos del equipo.

| Área | Aprobadas | Omitidas |
| --- | ---: | ---: |
| localization | 153 | 0 |
| schemas | 588 | 0 |
| view | 199 | 0 |
| session | 260 | 0 |
| auth | 385 | 0 |
| encrypter | 59 | 0 |
| hashing | 178 | 0 |
| http (incluye cliente) | 1049 | 4 |
| realtime | 96 | 0 |
| mcp | 194 | 0 |
| Total | 3161 | 4 |

Las cuatro omisiones son de `tests/http/layer/store/test_redis_rate_limit_integration.py::TestRedisRateLimitIntegration` y dependen de `ORIONIS_HTTP_REDIS_HOST`:

- `testConcurrentClientsShareExactlyOneQuota`
- `testIndependentProcessesShareOneQuota`
- `testWindowExpiresAndRecreatedStoreRetainsQuota`
- `testWrongKeyTypeRaisesWithoutOverwritingState`

Las cuatro pasaron después contra Redis 5.0.14.1 en loopback. Las dos ejecuciones juntas cubren los 3.165 casos de la tabla. El informe de [colas y limitación HTTP](../automation/README.md) conserva la orden y las condiciones de la segunda ejecución.

Desde la exportación temporal del cliente JavaScript, `node --test "test/*.test.js"` pasó 46 de 46 y `node --test test/integration/framework.test.js` pasó 14 de 14 con Node 22.22.1. Para la segunda orden se indicaron `ORIONIS_FRAMEWORK_PATH` (exportación Python de la etiqueta) y `ORIONIS_PYTHON` (intérprete del lock). El servidor se ejecutó en el loopback y un puerto temporal. Estas pruebas ejercitan el cliente de Node. El uso de este cliente dentro de una SPA desplegada, SSE bajo un proxy de producción o MCP con un agente remoto no se verificó.

## Clasificación de la superficie

La [revisión por símbolo](superficie.tsv) comprende 803 candidatos iniciales de autenticación, validación, vistas, localización, hashing, cifrado, HTTP, realtime y MCP. Para esos 803, el resultado actual es 510 accesos de aplicación, 256 de extensión y 37 internos. La lectura del catálogo `Encrypter.SUPPORTED_CIPHERS` es pública. `bind_auth_context` y `current_auth_context` permiten integrar ámbitos de autenticación. Las 17 decisiones incorporadas después a esta misma matriz corresponden a contratos de extensión, para un total de 820 entradas. [Resolución individual](../ambiguas/servicios.tsv)

El registro incluye además 17 entradas que ya pertenecían a B y precisaban evidencia individual en ambas lenguas, para un total de 820. En `http/controllers` se documentaron los diez métodos de `TransportAdapter` y el opt-in de `IHttpEndpointPolicy.monitor_disconnects`. Se ejercitaron los diez métodos con los adaptadores ASGI y RSGI, y se comprobaron los valores del scope original y los del devuelto por `getScope()`. Para `http-client/runtime` se importó `IHttpTransport` desde su ruta pública y se pasó un `PreparedRequest` a `FakeContext.open()`, con verificación de estado, dos cabeceras de igual nombre, bytes y posterior cierre. En `deployment/health-and-default-responses` se contrastaron `IDefaultResponses.asset` y `dump` con su implementación y con sus llamadas desde el kernel.

En el entorno del lock se reejecutó `reactor test --start-dir=<archivo> --verbosity=1 --no-panel` para `tests/http/adapters/test_rsgi_client.py`, `test_rsgi_headers.py` en el mismo directorio, `tests/http/client/test_httpx_transport.py`, `tests/http/client/test_runtime.py`, `tests/http/test_debug_dumper.py`, `tests/http/test_kernel.py`, `tests/http/default/test_response_cache.py` y `tests/mcp/transport/test_disconnect.py`. Los ocho archivos terminaron con código 0. Son repeticiones de la batería de la tabla.

