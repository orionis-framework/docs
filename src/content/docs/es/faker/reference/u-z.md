---
title: "Faker: proveedores U–Z"
description: "Firmas, parámetros, locales y ejemplos de los proveedores U-Z."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Esta página cubre **43 nombres** del rango U-Z. El catálogo completo incluye **675 métodos de proveedores tipados (694 firmas con sobrecargas)**, **7 helpers del backend** y **6 proveedores adicionales disponibles en ejecución**. Las declaraciones tipadas pertenecen a Orionis **1.16.0** y se derivaron de Faker 40.43.0. Las firmas concretas y la disponibilidad se volvieron a comprobar con **Faker 40.69.0 en sus 111 locales**. El backend puede evolucionar independientemente de Orionis: estos detalles de ejecución son una referencia de esa versión, no una garantía sobre cualquier versión de la dependencia.

En una factory existente, usa `self.fake`; en un servicio, usa un generador `Fake` propio como el [preview del proyecto actual](/es/faker#generar-datos-desde-un-servicio-y-controlador-actuales). Los ejemplos de cada entrada usan `SampleFactory` solo como alias del fixture de comprobación. Conserva el locale explícito de la entrada y elige proveedores disponibles en tu backend instalado. No necesitas crear ese modelo, ejecutar migraciones ni instalar otra versión para usar Faker en tu aplicación.

## Índice del catálogo

[A-D](/es/faker/reference/a-d) · [E-H](/es/faker/reference/e-h) · [I-L](/es/faker/reference/i-l) · [M-P](/es/faker/reference/m-p) · [Q-T](/es/faker/reference/q-t) · [U-Z](/es/faker/reference/u-z)

<a id="faker-uid"></a>

## `uid`


Genera un identificador suizo de empresa UID/IDE de nueve dígitos con el formato del locale seleccionado.

Contrato tipado de Orionis:

```text
def uid() -> str
```

Firma real para `fr_CH` (Faker 40.69.0):

```text
fake.uid() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `fr_CH`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.uid()
print(type(value).__name__, value)
```

<a id="faker-umid"></a>

## `umid`

`umid` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def umid() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.umid() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.umid()
print(type(value).__name__, value)
```

<a id="faker-unionterritory"></a>

## `unionTerritory`

`unionTerritory` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def unionTerritory() -> str
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.unionTerritory() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.unionTerritory()
print(type(value).__name__, value)
```

<a id="faker-unixdevice"></a>

## `unixDevice`

`unixDevice` genera nombres, rutas y tipos de archivo ficticios; no crea archivos en disco.

Contrato tipado de Orionis:

```text
def unixDevice(prefix: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.unixDevice(prefix: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `prefix` | Prefijo de la cadena generada. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.unixDevice()
print(type(value).__name__, value)
```

<a id="faker-unixpartition"></a>

## `unixPartition`

`unixPartition` genera nombres, rutas y tipos de archivo ficticios; no crea archivos en disco.

Contrato tipado de Orionis:

```text
def unixPartition(prefix: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.unixPartition(prefix: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `prefix` | Prefijo de la cadena generada. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.unixPartition()
print(type(value).__name__, value)
```

<a id="faker-unixtime"></a>

## `unixTime`


Genera segundos Unix epoch enteros entre los extremos seleccionados. Es un timestamp numérico, no una fecha formateada como texto.

Contrato tipado de Orionis:

```text
def unixTime(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> float
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.unixTime(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> float
```

| Parámetro | Propósito |
| --- | --- |
| `end_datetime` | Límite final datetime del intervalo. |
| `start_datetime` | Límite inicial datetime del intervalo. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.unixTime()
print(type(value).__name__, value)
```

<a id="faker-upca"></a>

## `upcA`

`upcA` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def upcA(upc_ae_mode: bool=..., base: str | None=..., number_system_digit: int | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.upcA(upc_ae_mode: bool = False, base: str | None = None, number_system_digit: int | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `upc_ae_mode` | Genera UPC-A con equivalente UPC-E; activa el uso de base y number_system_digit. |
| `base` | Base de seis dígitos para la conversión UPC-A/UPC-E; un valor no admisible puede generar otra base. |
| `number_system_digit` | Dígito del sistema UPC: 0 o 1. |

Disponibilidad comprobada: 108 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`, `ar_EG`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.upcA()
print(type(value).__name__, value)
```

<a id="faker-upce"></a>

## `upcE`

`upcE` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def upcE(base: str | None=..., number_system_digit: int | None=..., safe_mode: bool=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.upcE(base: str | None = None, number_system_digit: int | None = None, safe_mode: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `base` | Base de seis dígitos para la conversión UPC-A/UPC-E; un valor no admisible puede generar otra base. |
| `number_system_digit` | Dígito del sistema UPC: 0 o 1. |
| `safe_mode` | Exige conversión reversible de UPC-E a UPC-A y de vuelta. |

Disponibilidad comprobada: 108 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`, `ar_EG`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.upcE()
print(type(value).__name__, value)
```

<a id="faker-uri"></a>

## `uri`

`uri` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def uri(schemes: list[str] | None=..., deep: int | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uri(schemes: List[str] | None = None, deep: int | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `schemes` | Esquemas de URL permitidos. |
| `deep` | Profundidad de segmentos de la ruta URI. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uri()
print(type(value).__name__, value)
```

<a id="faker-uriextension"></a>

## `uriExtension`

`uriExtension` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def uriExtension() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uriExtension() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uriExtension()
print(type(value).__name__, value)
```

<a id="faker-uripage"></a>

## `uriPage`

`uriPage` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def uriPage() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uriPage() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uriPage()
print(type(value).__name__, value)
```

<a id="faker-uripath"></a>

## `uriPath`

`uriPath` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def uriPath(deep: int | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uriPath(deep: int | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `deep` | Profundidad de segmentos de la ruta URI. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uriPath()
print(type(value).__name__, value)
```

<a id="faker-url"></a>

## `url`

`url` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def url(schemes: list[str] | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.url(schemes: List[str] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `schemes` | Esquemas de URL permitidos. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.url()
print(type(value).__name__, value)
```

<a id="faker-useragent"></a>

## `userAgent`

`userAgent` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def userAgent() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.userAgent() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.userAgent()
print(type(value).__name__, value)
```

<a id="faker-username"></a>

## `userName`

`userName` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def userName() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.userName() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.userName()
print(type(value).__name__, value)
```

<a id="faker-uuid1"></a>

## `uuid1`


Genera un UUID versión 1 y aplica `cast_to` (texto por defecto). En Faker 40.69.0 su timestamp, nodo y secuencia de reloj provienen del generador con semilla; su campo temporal es ficticio, no el reloj actual.

Contrato tipado de Orionis:

```text
def uuid1() -> str
def uuid1(cast_to: None) -> UUID
def uuid1(cast_to: Callable[[UUID], str]) -> str
def uuid1(cast_to: Callable[[UUID], bytes]) -> bytes
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uuid1(cast_to: Callable[[uuid.UUID], str] | Callable[[uuid.UUID], bytes] | None = <class 'str'>) -> bytes | str | uuid.UUID
```

| Parámetro | Propósito |
| --- | --- |
| `cast_to` | Tipo de representación final del UUID, como str o UUID. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uuid1()
print(type(value).__name__, value)
```

<a id="faker-uuid4"></a>

## `uuid4`


Genera un UUID versión 4 y aplica `cast_to` (texto por defecto). Pasa `cast_to=None` para conservar un objeto UUID. El generador con semilla de Faker es para pruebas, no para tokens de seguridad de producción.

Contrato tipado de Orionis:

```text
def uuid4() -> str
def uuid4(cast_to: None) -> UUID
def uuid4(cast_to: Callable[[UUID], str]) -> str
def uuid4(cast_to: Callable[[UUID], bytes]) -> bytes
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uuid4(cast_to: Callable[[uuid.UUID], str] | Callable[[uuid.UUID], bytes] | None = <class 'str'>) -> bytes | str | uuid.UUID
```

| Parámetro | Propósito |
| --- | --- |
| `cast_to` | Tipo de representación final del UUID, como str o UUID. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uuid4()
print(type(value).__name__, value)
```

<a id="faker-uuid7"></a>

## `uuid7`


Genera la estructura UUID versión 7 y aplica `cast_to` (texto por defecto). Faker 40.69.0 extrae timestamp y bits aleatorios del generador con semilla: las llamadas consecutivas no garantizan orden cronológico creciente.

Contrato tipado de Orionis:

```text
def uuid7() -> str
def uuid7(cast_to: None) -> UUID
def uuid7(cast_to: Callable[[UUID], str]) -> str
def uuid7(cast_to: Callable[[UUID], bytes]) -> bytes
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.uuid7(cast_to: Callable[[uuid.UUID], str] | Callable[[uuid.UUID], bytes] | None = <class 'str'>) -> bytes | str | uuid.UUID
```

| Parámetro | Propósito |
| --- | --- |
| `cast_to` | Tipo de representación final del UUID, como str o UUID. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uuid7()
print(type(value).__name__, value)
```

<a id="faker-vatid"></a>

## `vatId`

`vatId` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def vatId() -> str
```

Firma real para `es_ES` (Faker 40.69.0):

```text
fake.vatId() -> str
```

Variantes reales por locale:

`es_ES`, `bg_BG`, `cs_CZ`, `de`, `de_AT`, `de_CH` y 30 más:

```text
fake.vatId() -> str
```

`el_GR`:

```text
fake.vatId(prefix: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `prefix` | Prefijo de la cadena generada. |

Disponibilidad comprobada: 37 locales en Faker 40.69.0. Locales de ejemplo: `es_ES`, `bg_BG`, `cs_CZ`, `de`, `de_AT`, `de_CH`, `de_DE`, `dk_DK`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.vatId()
print(type(value).__name__, value)
```

<a id="faker-vehiclecategory"></a>

## `vehicleCategory`

`vehicleCategory` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def vehicleCategory() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.vehicleCategory() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.vehicleCategory()
print(type(value).__name__, value)
```

<a id="faker-vehiclecategoryletter"></a>

## `vehicleCategoryLetter`

`vehicleCategoryLetter` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def vehicleCategoryLetter() -> str
```

Firma real para `bn_BD` (Faker 40.69.0):

```text
fake.vehicleCategoryLetter() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.vehicleCategoryLetter()
print(type(value).__name__, value)
```

<a id="faker-vehiclecategorynumber"></a>

## `vehicleCategoryNumber`

`vehicleCategoryNumber` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def vehicleCategoryNumber() -> str
```

Firma real para `bn_BD` (Faker 40.69.0):

```text
fake.vehicleCategoryNumber() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.vehicleCategoryNumber()
print(type(value).__name__, value)
```

<a id="faker-vehicleserialnumber"></a>

## `vehicleSerialNumber`

`vehicleSerialNumber` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def vehicleSerialNumber() -> str
```

Firma real para `bn_BD` (Faker 40.69.0):

```text
fake.vehicleSerialNumber() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.vehicleSerialNumber()
print(type(value).__name__, value)
```

<a id="faker-vibuildingnumberformat"></a>

## `viBuildingNumberFormat`

`viBuildingNumberFormat` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def viBuildingNumberFormat() -> str
```

Firma real para `vi_VN` (Faker 40.69.0):

```text
fake.viBuildingNumberFormat() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.viBuildingNumberFormat()
print(type(value).__name__, value)
```

<a id="faker-village"></a>

## `village`

`village` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def village() -> str
```

Firma real para `az_AZ` (Faker 40.69.0):

```text
fake.village() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `az_AZ`, `hy_AM`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.village()
print(type(value).__name__, value)
```

<a id="faker-villageprefix"></a>

## `villagePrefix`

`villagePrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def villagePrefix() -> str
```

Firma real para `hy_AM` (Faker 40.69.0):

```text
fake.villagePrefix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `hy_AM`.

```python
fake = SampleFactory(locale="hy_AM", seed=7).fake
value = fake.villagePrefix()
print(type(value).__name__, value)
```

<a id="faker-villagesuffix"></a>

## `villageSuffix`

`villageSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def villageSuffix() -> str
```

Firma real para `az_AZ` (Faker 40.69.0):

```text
fake.villageSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.villageSuffix()
print(type(value).__name__, value)
```

<a id="faker-vin"></a>

## `vin`

`vin` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def vin() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.vin() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.vin()
print(type(value).__name__, value)
```

<a id="faker-visayasprovince"></a>

## `visayasProvince`

`visayasProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def visayasProvince() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.visayasProvince() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.visayasProvince()
print(type(value).__name__, value)
```

<a id="faker-visayasprovinceaddress"></a>

## `visayasProvinceAddress`

`visayasProvinceAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def visayasProvinceAddress() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.visayasProvinceAddress() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.visayasProvinceAddress()
print(type(value).__name__, value)
```

<a id="faker-visayasprovincepostcode"></a>

## `visayasProvincePostcode`

`visayasProvincePostcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def visayasProvincePostcode() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.visayasProvincePostcode() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.visayasProvincePostcode()
print(type(value).__name__, value)
```

<a id="faker-wilaya"></a>

## `wilaya`

`wilaya` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def wilaya() -> str
```

Firma real para `ar_DZ` (Faker 40.69.0):

```text
fake.wilaya() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ar_DZ`, `fr_DZ`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.wilaya()
print(type(value).__name__, value)
```

<a id="faker-windowsplatformtoken"></a>

## `windowsPlatformToken`

`windowsPlatformToken` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def windowsPlatformToken() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.windowsPlatformToken() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.windowsPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-word"></a>

## `word`

`word` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def word(part_of_speech: str | None=..., ext_word_list: Sequence[str] | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.word(part_of_speech: str | None = None, ext_word_list: Sequence[str] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `part_of_speech` | Categoría gramatical del vocabulario cuando el locale la soporta. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.word()
print(type(value).__name__, value)
```

<a id="faker-words"></a>

## `words`

`words` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def words(nb: int=..., ext_word_list: list[str] | None=..., part_of_speech: str | None=..., unique: bool=...) -> list[str]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.words(nb: int = 3, ext_word_list: List[str] | None = None, part_of_speech: str | None = None, unique: bool = False) -> List[str]
```

| Parámetro | Propósito |
| --- | --- |
| `nb` | Cantidad de resultados solicitados. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |
| `part_of_speech` | Categoría gramatical del vocabulario cuando el locale la soporta. |
| `unique` | Solicita selección sin valores repetidos dentro de esta llamada. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.words()
print(type(value).__name__, value)
```

<a id="faker-xml"></a>

## `xml`

Genera texto XML y requiere xmltodict. Sin esa dependencia lanza faker.exceptions.UnsupportedFeature. Usa nb_elements y los tipos permitidos para controlar su estructura.

Contrato tipado de Orionis:

```text
def xml(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.xml(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `nb_elements` | Cantidad de elementos a generar. |
| `variable_nb_elements` | Permite variar la cantidad alrededor del objetivo. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

El ejemplo captura la ausencia de la dependencia; instala `Pillow` para imagen o `xmltodict` para XML en el entorno donde necesites ese proveedor.

```python
from faker.exceptions import UnsupportedFeature

fake = SampleFactory(locale="en_US", seed=7).fake
try:
    value = fake.xml(nb_elements=2)
except UnsupportedFeature:
    value = None
print(type(value).__name__, value)
```


Para generar XML en lugar de tomar la alternativa controlada, instala la dependencia opcional del backend con `uv add xmltodict` y repite el script. Orionis no la exige para otros proveedores Faker.

<a id="faker-year"></a>

## `year`

`year` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def year() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.year() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.year()
print(type(value).__name__, value)
```

<a id="faker-zip"></a>

## `zip`

Genera bytes de un archivo ZIP en memoria. No escribe un archivo; num_files, min_file_size y uncompressed_size deben ser positivos y compatibles.

Contrato tipado de Orionis:

```text
def zip(uncompressed_size: int=..., num_files: int=..., min_file_size: int=..., compression: str | None=...) -> bytes
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.zip(uncompressed_size: int = 65536, num_files: int = 1, min_file_size: int = 4096, compression: str | None = None) -> bytes
```

| Parámetro | Propósito |
| --- | --- |
| `uncompressed_size` | Tamaño total sin comprimir en bytes. |
| `num_files` | Número de archivos dentro del contenedor. |
| `min_file_size` | Tamaño mínimo en bytes por archivo. |
| `compression` | Algoritmo nativo de compresión o None. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zip(uncompressed_size=128, min_file_size=64, num_files=1)
print(type(value).__name__, len(value))
```

<a id="faker-zipcode"></a>

## `zipcode`

`zipcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def zipcode() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.zipcode() -> str
```

Disponibilidad comprobada: 48 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zipcode()
print(type(value).__name__, value)
```

<a id="faker-zipcodeinarmy"></a>

## `zipcodeInArmy`

`zipcodeInArmy` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def zipcodeInArmy() -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.zipcodeInArmy() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.zipcodeInArmy()
print(type(value).__name__, value)
```

<a id="faker-zipcodeinmilitary"></a>

## `zipcodeInMilitary`

`zipcodeInMilitary` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def zipcodeInMilitary() -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.zipcodeInMilitary() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.zipcodeInMilitary()
print(type(value).__name__, value)
```

<a id="faker-zipcodeinstate"></a>

## `zipcodeInState`

`zipcodeInState` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def zipcodeInState(state_abbr: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.zipcodeInState(state_abbr: str | None = None) -> str
```

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` y 40 más:

```text
fake.zipcodeInState(state_abbr: str | None = None) -> str
```

`en_IN`:

```text
fake.zipcodeInState(state_abbr: str | None = None, include_union_territories: bool = False) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `state_abbr` | Abreviatura del estado para restringir el resultado local. |
| `include_union_territories` | Incluye territorios de la Unión en códigos postales de India. |

Disponibilidad comprobada: 47 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zipcodeInState()
print(type(value).__name__, value)
```

<a id="faker-zipcodeplus4"></a>

## `zipcodePlus4`

`zipcodePlus4` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def zipcodePlus4() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.zipcodePlus4() -> str
```

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zipcodePlus4()
print(type(value).__name__, value)
```

## Preparar los ejemplos

**Runner CLI opcional.** Copia este módulo solo si quieres ejecutar sin adaptar cada entrada literal del catálogo; su modelo es metadata de prueba, no un modelo que requiera tu aplicación.

Utiliza la [preparación del proyecto Faker](/es/faker#faker-demo) y guarda este módulo completo como `app/console/commands/docs_faker_reference_command.py` en su raíz. Se ejecuta como comando de la aplicación actual, sin requerir una nueva base de datos, migraciones ni un `ProductFactory` existente. El modelo solo aporta los metadatos requeridos por la factory; estos fragmentos no llaman `make()` ni `create()`.

Cada entrada incluye los imports de datetime adicionales que necesita. Cópialos al grupo de imports del módulo; dentro de `handle()`, sustituye las tres instrucciones de muestra por las instrucciones ejecutables de la entrada, conservando la indentación. La plantilla no importa nombres datetime sin utilizarlos.

```python
"""Generate catalog values inside the current application without writing records."""

from typing import ClassVar
from orionis.orm import Integer, Model, String
from orionis.orm.factories import Factory
from orionis.console.base import BaseCommand


class SampleRecord(Model):
    """Describe the in-memory model required by the sample factory."""

    id = Integer().primary().autoIncrement()
    value = String(180)
    timestamps: ClassVar[bool] = False
    fillable: ClassVar[list[str]] = ["value"]


class SampleFactory(Factory[SampleRecord]):
    """Supply a typed Faker instance without creating database rows."""

    model = SampleRecord

    def definition(self) -> dict[str, object]:
        """Build the sample model's assignable attributes.

        Returns
        -------
        dict of str to object
            One generated word for the declared value column.
        """
        return {"value": self.fake.word()}


class DocsFakerReferenceCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:faker-reference"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        fake = SampleFactory(locale="en_US", seed=7).fake
        value = fake.word()
        # Print only synthetic demonstration results through the CLI output stream.
        print(type(value).__name__, value)  # noqa: T201
        return 0
```

Ejecútalo desde la raíz del proyecto:

```shell
uv run orionis docs:faker-reference
```

La salida comienza con `str`, seguido de una palabra generada. Para ejecutar una entrada, conserva los imports y las dos clases y **reemplaza las líneas finales de `fake`, `value` y `print` por todo el bloque Python de esa entrada**. Su locale explícito forma parte del ejemplo: cambiarlo puede alterar métodos disponibles, formatos, parámetros y tipos devueltos. En `tar`/`zip`, el número final es la longitud de los bytes generados, sin volcar el contenido del archivo.

Estas llamadas son síncronas: no agregues `await`. Cada ejemplo inicia una factory independiente con semilla `7`. La misma semilla reproduce la secuencia solo con igual versión de dependencias, locale y entradas; las fechas relativas al reloj y los conjuntos sin orden requieren cuidado adicional; el comportamiento de UUID se describe para la versión registrada del backend. Los identificadores y contactos generados pueden coincidir con valores reales y deben mantenerse como datos de prueba.

Cada entrada separa el **contrato tipado de Orionis** de la **firma real del backend**. `...` en un valor predeterminado tipado significa que el stub no registra ese valor; no debes pasarlo como argumento. Las variantes por locale muestran diferencias concretas. Los métodos usan camelCase y los argumentos conservan nombres nativos como `nb_elements` y `start_date`.

Los tipos `T`/`TEnum` conservan el tipo del valor o Enum recibido; `Optional` admite `None` y `Literal` restringe valores. Contenedores, `Decimal`, fechas, objetos UUID y bytes conservan sus tipos de Python: revisa `type(value)` antes de asignarlos a un modelo o codificarlos como JSON. `unique` necesita argumentos hashables. El backend registrado normaliza resultados dict/list/set compatibles para compararlos, pero las estructuras anidadas no compatibles todavía pueden producir `TypeError`. No garantiza unicidad SQL. La [guía de uso](/es/faker) explica opcionales, unicidad y extensión.

Los extractos temporales del comando pasan `UTC` explícitamente si el proveedor nativo admite `tzinfo`. En una aplicación iniciada, omitir ese argumento en un proveedor temporal nativo utiliza `app.timezone`; `None` explícito conserva el comportamiento naive/nativo del backend. Los argumentos inválidos y las dependencias opcionales ausentes propagan sus excepciones. Un locale sin un método produce `AttributeError`: una declaración tipada no lo hace disponible en todos los locales.
