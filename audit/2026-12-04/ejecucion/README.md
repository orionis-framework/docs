# Ejecución individual de los ejemplos Python de Orionis 1.10.3

El inventario anterior dejaba 2.712 bloques con análisis estático como única evidencia. Se fijó la lista antes de editar las guías y se probó el texto de cada traducción. Son 1.356 bloques en inglés y 1.356 en español, distribuidos en 195 páginas por idioma y 26 módulos. El núcleo corresponde al commit `67444ea556b98819d42b33dc518e9d6279882e70` de la etiqueta `v1.10.3`. [Lista inicial](iniciales.tsv) · [Verificaciones por bloque](verificaciones.tsv) · [Totales por módulo](modulos.tsv) La [segunda revisión](../previos/README.md) cubre los otros 3.022 bloques.

## Cómo leer el inventario

El identificador de un bloque es la página localizada y el ordinal de su bloque Python, empezando en uno. El expediente conserva las líneas y los SHA-256 del texto inicial y del actual, la observación, su condición si la hay y el programa que produjo el resultado. La misma observación se puede consultar junto al resto de los 5.734 ejemplos. [Inventario general de ejemplos](../ejemplos.tsv)

| Estado | Qué acredita |
| --- | --- |
| Ejecutado | Se observaron las operaciones mostradas con los datos indicados, por ejemplo el cuerpo de una respuesta, una aserción satisfecha, una transición en SQLite o el resultado de un método. |
| Declaración | El bloque ilustra una firma, importación, esquema, configuración, plantilla vacía o registro. La observación indica qué se cargó, construyó o cotejó. El registro de una ruta por sí solo acredita su presencia en el router. |
| Parcial | La evidencia identifica lo que llegó a ejecutarse y la condición de lo que faltó. |
| Bloqueado | La condición identifica el error o la dependencia que impidió alcanzar la operación documentada. |

## Cobertura por módulo

**2.162 bloques ejecutados y 550 declaraciones comprobadas.** En cada idioma se obtuvieron 1.081 ejecuciones y 275 declaraciones. Las 2.712 filas tienen resultado individual. Ninguna quedó parcial o bloqueada.

| Módulo | Bloques por idioma | Ejecutados EN + ES | Declaraciones EN + ES |
| --- | ---: | ---: | ---: |
| application | 83 | 134 | 32 |
| authentication | 51 | 52 | 50 |
| cache | 48 | 88 | 8 |
| console | 87 | 168 | 6 |
| contribute | 4 | 4 | 4 |
| cryptography | 18 | 28 | 8 |
| database | 143 | 278 | 8 |
| deployment | 3 | 4 | 2 |
| environment | 16 | 28 | 4 |
| exceptions | 7 | 14 | 0 |
| faker | 22 | 44 | 0 |
| getting-started | 6 | 12 | 0 |
| http | 68 | 110 | 26 |
| http-client | 44 | 80 | 8 |
| localization | 17 | 26 | 8 |
| logging | 21 | 36 | 6 |
| mail | 56 | 104 | 8 |
| mcp | 49 | 68 | 30 |
| orm | 181 | 360 | 2 |
| queues | 78 | 106 | 50 |
| realtime | 60 | 72 | 48 |
| sessions | 14 | 24 | 4 |
| storage | 54 | 98 | 10 |
| utilities | 129 | 92 | 166 |
| validation | 70 | 88 | 52 |
| views | 27 | 44 | 10 |
| **Total** | **1.356** | **2.162** | **550** |

Se modificaron seis bloques de código en total. Las precisiones de despliegue y SMTP afectan al texto que acompaña a sus ejemplos. [Desglose completo](modulos.tsv)

## Correcciones en ambas guías

El inventario general se volvió a contrastar con los 5.734 bloques actuales. Las 3.022 referencias de evidencia anteriores se conservaron y las 2.712 nuevas coinciden con sus huellas y posiciones. El sitio compiló 471 páginas. El recorrido de 9.008 destinos internos terminó con cero incidencias y se conservaron las anclas de la base. Chromium comprobó navegación, búsqueda y cambio de idioma a 390 y 1.440 píxeles.

- **Utilidades.** Con la fachada de cifrado inicializada, `Stringable.encrypt()` y `decrypt()` devuelven una cadena. Se corrigieron el tipo de retorno y el uso de `await` en ambos ejemplos. [Inglés](../../../src/content/docs/en/utilities/helpers/stringable.md) · [Español](../../../src/content/docs/es/utilities/helpers/stringable.md)
- **Colas.** El ejemplo de apagado comprueba la señal antes de lanzar el trabajador. Si llegaba ya activa, `stop()` podía adelantarse a `run()` y el trabajador seguía esperando. Se probaron el cierre previo y el cierre durante el consumo. [Inglés](../../../src/content/docs/en/queues/execution-modes.md) · [Español](../../../src/content/docs/es/queues/execution-modes.md)
- **Despliegue.** El núcleo HTTP construye `DefaultResponses`. Se documentó cómo pasarlo al servicio con `app.build(DefaultResponses)` y cómo registrar la interfaz para resolverla por tipo. El ejemplo devolvió HTTP 503 en ambos idiomas. [Inglés](../../../src/content/docs/en/deployment/health-and-default-responses.md) · [Español](../../../src/content/docs/es/deployment/health-and-default-responses.md)
- **Correo.** Se precisó cuándo el transporte aplica el cifrado y la autenticación. La prueba envió dos mensajes MIME en orden mediante una sola conexión TCP a un receptor SMTP local, con un lote vacío como control. [Inglés](../../../src/content/docs/en/mail/transports-and-extensions.md) · [Español](../../../src/content/docs/es/mail/transports-and-extensions.md)

## Entornos y reproducción

Los programas extraen los bloques de las páginas en el momento de ejecutarlos. Usan el intérprete con el núcleo instalado desde el tag y comprueban su origen antes de lanzar las pruebas. Los proyectos, archivos, bases SQLite y mensajes son temporales. La configuración del intérprete y la ubicación del repositorio del núcleo se describen en el informe general. El recorrido web utiliza también las fixtures del árbol de pruebas del tag. [Preparación del entorno](../README.md) · [Recorrido web](web.md)

| Programa | Qué prueba |
| --- | --- |
| [Datos](datos.py) | ORM, base de datos y Faker. Contrasta datos y efectos de consultas, transacciones, fábricas y migraciones en SQLite. Los ejemplos de compilación comprueban el SQL que producen. El comando de la guía ejecuta 16 casos de prueba ORM en cada idioma. |
| [Plataforma](plataforma.py) | Aplicación, consola, entorno y utilidades. Invoca los cuerpos que realizan operaciones y contrasta los argumentos, firmas, hooks, registros y configuraciones que se presentan como declaraciones. |
| [Servicios](servicios.py) | Caché, correo, almacenamiento, cliente HTTP, colas, cifrado, logging, excepciones, despliegue, primeros pasos y contribución. Combina recursos locales, reservas reales de SQLite, MIME y un transporte HTTP de prueba con respuestas controladas. La URL temporal de almacenamiento se firma con el SDK S3 y credenciales sintéticas. |
| [Web](web.py) | Autenticación, HTTP, sesiones, localización, vistas, tiempo real, validación y MCP. Combina invocaciones directas con peticiones ASGI, plantillas, clientes y conexiones temporales. Las filas indican cuáles fueron solicitudes completas y cuáles fueron comprobaciones de contratos o llamadas directas. |

Desde la raíz del worktree documental, con `$py` apuntando al intérprete de 1.10.3 y `../framework` al repositorio que contiene la etiqueta, se puede reproducir la matriz completa.

```powershell
foreach ($lote in 'datos','plataforma','servicios','web') {
    & $py -X utf8 -B "audit/2026-12-04/ejecucion/$lote.py" ../framework
    if ($LASTEXITCODE -ne 0) { throw "Falló el lote $lote" }
}
& $py -X utf8 -B audit/2026-12-04/ejecucion/consolidar.py
if ($LASTEXITCODE -ne 0) { throw "Falló la validación de la cohorte y sus huellas" }
& $py -X utf8 -B audit/2026-12-04/inventario.py ../framework
```

El caso SMTP usa un intérprete con `aiosmtpd` 1.4.6. El caso de firma S3 usa `boto3`. Las condiciones de cada recorrido delimitan su alcance. Una respuesta de un proveedor HTTP simulado, una firma S3 generada localmente o un mensaje recibido en loopback acreditan operaciones diferentes de una entrega o lectura en un servicio externo. [Prueba de SMTP](servicios_smtp.py) · [Observaciones de los servicios](servicios_observar.py)

