# Reproducir la comprobación individual de Web

`web.tsv` reúne 991 símbolos del inventario inicial. Para reproducirlo, use el entorno Python 3.14 con las dependencias del fichero de bloqueo y una copia completa de Orionis v1.10.3 instalada en modo editable. Las pruebas emplean los módulos `tests` del tag y, para la página del perfil, su aplicación de ejemplo `app.models.user`. El repositorio Git que se pasa como argumento debe contener el commit `67444ea556b98819d42b33dc518e9d6279882e70`. La documentación debe conservar el commit histórico referenciado en `repetir.py`.

Desde la raíz de esta documentación, con el entorno activado en PowerShell:

```powershell
$nuevo = Join-Path ([IO.Path]::GetTempPath()) ("orionis-web-" + [guid]::NewGuid() + ".tsv")
python -X utf8 -B audit/2026-12-04/individual/reconstruir_web.py D:\ruta\al\framework --output $nuevo
(Get-FileHash -Algorithm SHA256 $nuevo).Hash -eq (Get-FileHash -Algorithm SHA256 audit/2026-12-04/individual/web.tsv).Hash
python -X utf8 -B audit/2026-12-04/individual/consolidar.py --check-only
```

El primer paso usa un directorio de trabajo nuevo para todos sus resultados intermedios. Verifica el contenido Python del tag al ejecutar los ejemplos publicados de reglas EN y ES. Arranca las aplicaciones temporales para Jinja, recuperación de cuentas, criptografía, estado MCP y Hub. El registro de llamadas del cliente HTTP se ejercita con un transporte simulado y los eventos WebSocket se observan en un receptor ASGI en memoria.

| Filas | Nivel del TSV | Qué se verificó |
| ---: | --- | --- |
| 39 | Retornos y respuestas ASGI comprobados en EN/ES | Se observaron los retornos booleanos `True` y `False` de cada `enforce` en ambos idiomas. El ejemplo HTTP comprueba las respuestas 200 y 422. |
| 31 | Plantilla renderizada con aserción | El valor de un global o filtro satisfizo la expectativa especificada después de renderizar Jinja. |
| 1 | Fallo de plantilla comprobado | Se comprobó la excepción esperada al renderizar el caso de error registrado. |
| 59 | Implementación concreta del contrato comprobada | La implementación es subclase del contrato y Python permite instanciarla en cuanto a sus miembros abstractos. |
| 428 | Contrato e implementación comparados por firma | Se contrastaron modalidad, sincronía, parámetros, orden y valores predeterminados observables. La evidencia de estas filas se limita a la forma de llamada. |
| 71 | Aserción localizada en caso aprobado del tag | Cada fila cita un caso aprobado, el archivo, la línea y la expresión del test. El generador coteja el AST del tag con `casos-del-tag.tsv`; descarta llamadas ajenas a aserciones y comprobaciones de mera exportación o existencia. El alcance es el de la expresión registrada. |
| 362 | Resultado o representación verificados por aserción | Sondas individuales compararon valores, metadatos, tipos, respuestas, cabeceras, envíos o estados con expectativas concretas. Cada fila identifica el aspecto observado y sus condiciones. |

El generador aplica un orden estable de testigos y guarda una fila por símbolo. Consume `pendientes-iniciales.tsv`, `elementos.tsv`, `casos-del-tag.tsv`, la clasificación `build/superficie.tsv` y el contenido actual de las guías en ambos idiomas. `precisar_destinos_web.py` revisa al final los destinos EN/ES. Una ruta con número remite a una línea de la guía. Una ruta sin número remite al capítulo que trata la superficie. El texto de la columna `evidencia` delimita lo observado también en esas filas.

En la reproducción final, el SHA-256 del archivo nuevo y del registro de la auditoría fue `c7332b08d55f45c2157e1846d87bbc697947f39ee57c22e130261e11357b898f`. Se obtuvieron 648 filas con línea en ambos idiomas, 10 con línea en inglés y capítulo en español, y 333 con capítulo en ambos.
