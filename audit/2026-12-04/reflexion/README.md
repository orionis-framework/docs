# Contratos de reflexión y del contenedor

La [matriz del módulo](superficie.tsv) clasifica 250 declaraciones de contrato del núcleo `v1.10.3` (`67444ea`). Los métodos de las clases concretas, predicados de `Reflection`, objetos de descubrimiento y otros resultados del contenedor se habían revisado en [aplicación e introspección](../application/README.md). Aquí se sigue lo que el tipo de retorno promete a quien utiliza la fábrica y lo que recibe la aplicación por herencia.

## Fábricas y contratos de retorno

| Fábrica | Contrato | Métodos declarados | Comprobación sobre el objeto obtenido |
| --- | --- | ---: | --- |
| `Reflection.abstract` | `IReflectionAbstract` | 61 | `getClass()` devolvió la misma clase abstracta pasada a la fábrica. |
| `Reflection.callable` | `IReflectionCallable` | 10 | `getCallable()` devolvió el mismo método de Python pasado a la fábrica. |
| `Reflection.concrete` | `IReflectionConcrete` | 64 | `getClass()` devolvió la clase concreta original. |
| `Reflection.instance` | `IReflectionInstance[T]` | 65 | `getClass()` devolvió la clase de la instancia original. |
| `Reflection.module` | `IReflectionModule` | 28 | `getModule()` devolvió el mismo módulo que `importlib.import_module("orionis.metadata.framework")`. |

Se resolvió la anotación de cada fábrica con `typing.get_type_hints` y, para el retorno genérico, se comprobó el origen del tipo. En los cinco casos se verificó que el objeto entregado era de la clase concreta reexportada por `orionis.introspection` y satisfacía el contrato anotado. Las clases y los objetos usados en las cuatro primeras pruebas procedían de `tests/introspection/test_reflection.py`, un módulo importable.

Los 228 miembros del inventario coincidieron exactamente con el conjunto de métodos abstractos de los cinco contratos. Para cada uno se obtuvo la firma de la declaración y la implementación concreta con `inspect.signature(..., eval_str=True)` y se compararon sus representaciones, incluidos parámetros, valores por defecto y retorno. Se comprobó que el método en la implementación ya era concreto. Los cinco contratos y sus 228 métodos quedan clasificados como **A** porque constituyen los tipos y operaciones que las fábricas entregan al consumidor.

Para cada método se comprobó el ancla correspondiente a la implementación, de la forma `reflectionconcrete-method-getclassname`. Para cada contrato se comprobó el ancla de la fábrica, como `reflection-method-concrete`. Las **233 anclas por idioma** se encontraron en las fuentes de las guías y una sola vez como `id` en su HTML generado. Se cubrieron las dos rutas de [selección de fábrica en inglés](../../../src/content/docs/en/utilities/introspection/reflection.md) y [español](../../../src/content/docs/es/utilities/introspection/reflection.md), así como los cinco capítulos de implementación que enlazan.

La comprobación de firma y anclaje no ejecuta cada combinación de argumentos. Los cinco recorridos de la tabla sí ejercitaron las operaciones indicadas sobre objetos reales. `ReflectionInstance.getAttributeDocstring` está presente en la implementación y ausente de `IReflectionInstance`. El ensayo y la corrección bilingüe de ese caso están en el registro de aplicación enlazado arriba.

## Contenedor y proveedores

Las **12 entradas A** son `IContainer` y sus 11 métodos. `IApplication` extiende ese contrato, y la resolución de métodos de `Application` sitúa los 11 en `Container`. Se compararon las firmas públicas de la declaración y la implementación, excluido el receptor. Se enlazaron `beginScope` y `getCurrentScope` con la guía de ámbitos, y el registro, resolución e invocación con la guía del contenedor.

Las **cinco entradas B** son los dos contratos de extensión y sus tres operaciones. `withProviders` valida que las clases registradas implementen `IServiceProvider`. La aplicación llama a `register` y `boot` durante el ciclo de proveedores. En la vía diferida consulta `provides()`, definido por `IDeferrableProvider` e implementado por `DeferrableProvider`, para asociar servicios con sus proveedores.

En el entorno Python del tag, `reactor test` ejecutó las cinco suites `tests/introspection/{abstract,callables,concretes,instances,modules}/contracts`. Pasaron sus **20 casos**. En `tests/container/contracts` pasaron **16 casos**, incluidos los de fachada presentes en ese directorio. Estos son subconjuntos de las suites más amplias ya registradas en aplicación.

## Integridad de las matrices de clasificación

Antes de la incorporación de los registros de exportaciones y tipos, se cotejaron los seis lotes siguientes con [elementos.tsv](../elementos.tsv), las fuentes bilingües y el HTML del build local. Los totales de este corte se conservan como evidencia de esa comprobación. El [resumen global](../resultados.md) recoge la entrega posterior.

| Registro | Filas | A | B | C | D |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aplicación | 431 | 390 | 34 | 7 | 0 |
| Construcción | 820 | 509 | 271 | 37 | 3 |
| Datos | 979 | 492 | 469 | 14 | 4 |
| Operación | 110 | 52 | 58 | 0 | 0 |
| Plataforma | 918 | 766 | 119 | 6 | 27 |
| Reflexión | 250 | 245 | 5 | 0 | 0 |

Las 3.508 filas tuvieron claves diferentes y conocidas por el inventario, justificación y categoría coincidentes con el inventario consolidado y cuatro columnas válidas. Todas las filas A/B tenían página. Se localizaron 143 destinos de página en cada idioma. Las 106 asignaciones que incluyen un fragmento en la columna `página` remiten a 14 destinos diferentes, todos de operación. Cada fragmento tiene un ancla explícita en su fuente y un único `id` en su HTML en inglés y español. En reflexión la columna almacena la página común y las 233 anclas por idioma se comprobaron adicionalmente como se indica arriba.

Hay 64 filas C con una página de contexto, repartidas en 17 destinos, y siete D con contexto en cuatro destinos. Otras 27 D de plataforma quedan sin página. En construcción, las D con contexto pertenecen a `authentication/session-authentication` y `cryptography/encryption/encrypting-values`. En datos remiten a `database/query-plans` y `orm/relationships`. El mapa inverso de páginas recoge también estas asociaciones. Para calcular la cobertura de la API pública se debe filtrar por A/B y consultar por separado el nivel de comprobación.

