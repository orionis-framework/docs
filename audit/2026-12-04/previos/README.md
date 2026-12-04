# Revisión individual de los bloques con evidencia previa

La revisión abarca 3.022 bloques de nueve módulos de Orionis 1.10.3, con 1.511 ejemplos por idioma. La lista se fijó antes de editar las páginas. Cada fila conserva el selector anterior, los símbolos que se habían observado en ese bloque cuando los había, el ordinal, la línea y la huella del código. El expediente final añade la observación individual, el resultado, la ubicación actual y la huella posterior. [Lista inicial](iniciales.tsv) · [Expediente por bloque](verificaciones.tsv) · [Inventario general](../ejemplos.tsv)

## Resultados por módulo

Se ejecutaron 2.984 bloques y se comprobaron 38 declaraciones. Cada idioma aporta 1.492 ejecuciones y 19 declaraciones. Los 3.022 bloques tienen un resultado individual. Ninguno quedó parcial o bloqueado.

| Módulo | Bloques por idioma | Ejecutados EN + ES | Declaraciones EN + ES |
| --- | ---: | ---: | ---: |
| Console | 115 | 230 | 0 |
| Database | 122 | 210 | 34 |
| Faker | 688 | 1.376 | 0 |
| Getting started | 3 | 6 | 0 |
| HTTP client | 9 | 18 | 0 |
| Logging | 2 | 4 | 0 |
| Testing | 13 | 22 | 4 |
| Utilities | 510 | 1.020 | 0 |
| Validation | 49 | 98 | 0 |
| **Total** | **1.511** | **2.984** | **38** |

Las 38 declaraciones comprenden 34 ejemplos declarativos de base de datos y cuatro bloques de pruebas. En estos últimos se comprobó la configuración cargada y que el método de plantilla se omite mediante `skipTest`. Los cambios modificaron diez bloques Python y el texto de seis pares de páginas. [Desglose descargable](modulos.tsv)

## Alcance de las pruebas

- **Faker.** Se ejecutaron los bloques que preparan las fábricas y se invocaron los métodos de ambos catálogos con Faker 40.54.0. El expediente identifica el locale utilizado, la comparación del valor o de sus propiedades con el proveedor nativo y la disponibilidad comprobada. Se comprobó la disponibilidad en los 110 locales del catálogo instalado y se hicieron llamadas en 53 de ellos. Para los 23 métodos con diferencias regionales se ejercitaron los 56 grupos de firmas publicados en cada idioma. La generación de imágenes y XML utilizó las dependencias opcionales indicadas al final. [Resultados de Faker](faker.tsv)
- **Utilidades.** Se ejecutaron las aserciones publicadas y se comprobaron los efectos de los bloques de reflexión, incluidas las clases, instancias, módulos y archivos que preparan ejemplos posteriores. Los controladores y el exportador se resolvieron en el contenedor de una aplicación temporal. [Resultados de utilidades](utilidades.tsv)
- **Base de datos y validación.** Las consultas se contrastaron con resultados independientes en SQLite. Las declaraciones de columnas se compararon con el SQL generado para SQLite, MySQL, PostgreSQL, SQL Server y Oracle. En validación, cada uno de los 49 controladores por idioma recibió una petición válida y otra inválida. Se comprobaron la respuesta satisfactoria y el campo, la regla y el mensaje del error 422. [Resultados de datos y validación](datos_validacion.tsv)
- **Consola.** Cada alternativa se registró por separado en la agenda, con UTC como zona de la prueba. Se examinó la entidad real y se calcularon vencimientos. Los calendarios se cotejaron también al cambiar de mes, y los atajos de hora recibieron argumentos distintos de los publicados. Se probó la precedencia del retardo aleatorio de la tarea y de la configuración global, tanto en las entidades como en trabajos registrados en APScheduler. [Resultados de consola y operación](operacion.tsv) · [Prueba del retardo](jitter.py)
- **Cliente HTTP, pruebas, inicio rápido y logging.** El transporte de prueba registró verbo, URL, cuerpo y cabeceras de las recetas HTTP, incluidos los dos caminos de `send()`. El motor de pruebas de Orionis ejecutó los módulos literales de las guías en copias temporales de la plantilla Blank, commit `ce85880200c99768451c79b4e4c886ac345cffed`. El expediente conserva los estados `PASSED` y `SKIPPED` de cada método. Se envió una petición ASGI a `/greeting` y otra a `/reports/status`, donde también se comprobó la escritura en el log diario. [Resultados por bloque](operacion.tsv)

## Correcciones bilingües

| Guía | Qué cambió y cómo se comprobó |
| --- | --- |
| Consultas con subconsultas | Los cuatro ejemplos de `EXISTS` y `NOT EXISTS` construían el objeto pero perdían la referencia a `p.category_id` al compilarlo. La proyección incluye ahora las columnas necesarias. Las dos variantes con `OR` tienen una condición anterior. Los cuatro resultados en SQLite se cotejaron con SQL independiente sobre filas que distinguen cada predicado. [EN](../../../src/content/docs/en/database/joins-and-subqueries.md) · [ES](../../../src/content/docs/es/database/joins-and-subqueries.md) |
| Frecuencias y configuración del planificador | Se precisó cómo 28 atajos `*At` transmiten los argumentos que reciben y cómo se aplica el retardo global cuando la tarea carece de un ajuste propio. Se comprobaron la muestra local cero, la positiva, el orden de configuración y los selectores que rechazan una muestra positiva. [Frecuencias EN](../../../src/content/docs/en/console/scheduler-frequencies.md) · [Frecuencias ES](../../../src/content/docs/es/console/scheduler-frequencies.md) · [Configuración EN](../../../src/content/docs/en/console/scheduler-configuration.md) · [Configuración ES](../../../src/content/docs/es/console/scheduler-configuration.md) |
| Faker | El ejemplo obtiene el proveedor de personas por su identificador `faker.providers.person`. Se documentó el efecto del generador aleatorio global sobre `cif()` en `es_ES`, el momento en que `passportDates()` fija la fecha predeterminada y la representación del callable `str` en las firmas de UUID. [Introducción EN](../../../src/content/docs/en/faker.md) · [Introducción ES](../../../src/content/docs/es/faker.md) · [Referencia M–P EN](../../../src/content/docs/en/faker/reference/m-p.md) · [Referencia M–P ES](../../../src/content/docs/es/faker/reference/m-p.md) · [Referencia U–Z EN](../../../src/content/docs/en/faker/reference/u-z.md) · [Referencia U–Z ES](../../../src/content/docs/es/faker/reference/u-z.md) |

## Reproducción

Las 5.734 huellas y posiciones del inventario coincidieron con ambas guías. Se conservaron las observaciones de los primeros 2.712 bloques y las referencias por símbolo de las revisiones anteriores. El sitio compiló 471 páginas. La comprobación de 9.008 destinos internos terminó sin incidencias y se conservaron las anclas originales. Chromium verificó navegación, búsqueda y cambio de idioma a 390 y 1.440 píxeles.

Ejecutar desde la raíz del worktree de documentación con el intérprete de la etiqueta `v1.10.3`, commit `67444ea556b98819d42b33dc518e9d6279882e70`, y con acceso a la exportación del tag que incluye sus pruebas. Los programas comprueban la versión instalada y los archivos del paquete contra Git. `$py` representa ese intérprete. `../framework` contiene la etiqueta y `../skeleton/skeleton-blank` contiene el commit de Blank. [Preparación del entorno](../README.md)

```powershell
$extras = Join-Path $env:TEMP 'orionis-previos-faker-opciones-67444ea'
uv pip install --python $py --target $extras Pillow==13.0.0 xmltodict==1.0.5
if ($LASTEXITCODE -ne 0) { throw "Falló la preparación de los extras de Faker" }
& $py -X utf8 -B audit/2026-12-04/previos/comprobar_faker.py ../framework --extras $extras
if ($LASTEXITCODE -ne 0) { throw "Falló el lote Faker" }
foreach ($lote in 'datos_validacion','operacion','utilidades') {
    & $py -X utf8 -B "audit/2026-12-04/previos/$lote.py" ../framework
    if ($LASTEXITCODE -ne 0) { throw "Falló el lote $lote" }
}
& $py -X utf8 -B audit/2026-12-04/ejecucion/consolidar.py --cohorte previos
if ($LASTEXITCODE -ne 0) { throw "Falló la consolidación" }
& $py -X utf8 -B audit/2026-12-04/inventario.py ../framework
```

En el inventario general, la columna `cohorte` toma el valor `previos` para esta revisión y `ejecucion` para la de los 2.712 bloques que antes solo tenían análisis estático. Las observaciones indican la entrada, el efecto y el entorno de cada prueba. En particular, un SQL compilado para un dialecto acredita la compilación, y una respuesta de `Http.fake` acredita el comportamiento del cliente con ese transporte. [Revisión de los 2.712 bloques](../ejecucion/README.md)

