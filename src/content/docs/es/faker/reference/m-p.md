---
title: "Faker: proveedores M–P"
description: "Firmas, parámetros, locales y ejemplos de los proveedores M-P."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Esta página cubre **151 nombres** del rango M-P. El catálogo completo incluye **675 métodos de proveedores tipados (694 firmas con sobrecargas)**, **7 helpers del backend** y **6 proveedores adicionales disponibles en ejecución**. Las declaraciones tipadas pertenecen a Orionis **1.16.0** y se derivaron de Faker 40.43.0. Las firmas concretas y la disponibilidad se volvieron a comprobar con **Faker 40.69.0 en sus 111 locales**. El backend puede evolucionar independientemente de Orionis: estos detalles de ejecución son una referencia de esa versión, no una garantía sobre cualquier versión de la dependencia.

En una factory existente, usa `self.fake`; en un servicio, usa un generador `Fake` propio como el [preview del proyecto actual](/es/faker#generar-datos-desde-un-servicio-y-controlador-actuales). Los ejemplos de cada entrada usan `SampleFactory` solo como alias del fixture de comprobación. Conserva el locale explícito de la entrada y elige proveedores disponibles en tu backend instalado. No necesitas crear ese modelo, ejecutar migraciones ni instalar otra versión para usar Faker en tu aplicación.

## Índice del catálogo

[A-D](/es/faker/reference/a-d) · [E-H](/es/faker/reference/e-h) · [I-L](/es/faker/reference/i-l) · [M-P](/es/faker/reference/m-p) · [Q-T](/es/faker/reference/q-t) · [U-Z](/es/faker/reference/u-z)

<a id="faker-macaddress"></a>

## `macAddress`

`macAddress` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def macAddress(multicast: bool=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.macAddress(multicast: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `multicast` | Controla el bit multicast de la dirección MAC. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.macAddress()
print(type(value).__name__, value)
```

<a id="faker-macplatformtoken"></a>

## `macPlatformToken`

`macPlatformToken` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def macPlatformToken() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.macPlatformToken() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.macPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-macprocessor"></a>

## `macProcessor`

`macProcessor` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def macProcessor() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.macProcessor() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.macProcessor()
print(type(value).__name__, value)
```

<a id="faker-md5"></a>

## `md5`

Digest MD5 de datos aleatorios para fixtures; no sustituye la fachada Hash para contraseñas.

Contrato tipado de Orionis:

```text
def md5() -> str
def md5(raw_output: Literal[True]) -> bytes
def md5(raw_output: Literal[False]) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.md5(raw_output: bool = False) -> bytes | str
```

| Parámetro | Propósito |
| --- | --- |
| `raw_output` | Solicita la representación binaria/nativa en vez del texto habitual. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.md5()
print(type(value).__name__, value)
```

<a id="faker-metromanilaaddress"></a>

## `metroManilaAddress`

`metroManilaAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def metroManilaAddress() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.metroManilaAddress() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.metroManilaAddress()
print(type(value).__name__, value)
```

<a id="faker-metromanilalgu"></a>

## `metroManilaLgu`

`metroManilaLgu` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def metroManilaLgu() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.metroManilaLgu() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.metroManilaLgu()
print(type(value).__name__, value)
```

<a id="faker-metromanilapostcode"></a>

## `metroManilaPostcode`

`metroManilaPostcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def metroManilaPostcode() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.metroManilaPostcode() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.metroManilaPostcode()
print(type(value).__name__, value)
```

<a id="faker-metropolitancity"></a>

## `metropolitanCity`

`metropolitanCity` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def metropolitanCity() -> str
```

Firma real para `ko_KR` (Faker 40.69.0):

```text
fake.metropolitanCity() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.metropolitanCity()
print(type(value).__name__, value)
```

<a id="faker-middlename"></a>

## `middleName`

`middleName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def middleName() -> str
```

Firma real para `is_IS` (Faker 40.69.0):

```text
fake.middleName() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.69.0. Locales de ejemplo: `is_IS`, `or_IN`, `ru_RU`, `uk_UA`, `vi_VN`.

```python
fake = SampleFactory(locale="is_IS", seed=7).fake
value = fake.middleName()
print(type(value).__name__, value)
```

<a id="faker-middlenamefemale"></a>

## `middleNameFemale`

`middleNameFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def middleNameFemale() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.middleNameFemale() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.middleNameFemale()
print(type(value).__name__, value)
```

<a id="faker-middlenamemale"></a>

## `middleNameMale`

`middleNameMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def middleNameMale() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.middleNameMale() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.middleNameMale()
print(type(value).__name__, value)
```

<a id="faker-militaryapo"></a>

## `militaryApo`

`militaryApo` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def militaryApo() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.militaryApo() -> str
```

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryApo()
print(type(value).__name__, value)
```

<a id="faker-militarydpo"></a>

## `militaryDpo`

`militaryDpo` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def militaryDpo() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.militaryDpo() -> str
```

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryDpo()
print(type(value).__name__, value)
```

<a id="faker-militaryship"></a>

## `militaryShip`

`militaryShip` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def militaryShip() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.militaryShip() -> str
```

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryShip()
print(type(value).__name__, value)
```

<a id="faker-militarystate"></a>

## `militaryState`

`militaryState` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def militaryState() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.militaryState() -> str
```

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryState()
print(type(value).__name__, value)
```

<a id="faker-mimetype"></a>

## `mimeType`

`mimeType` genera nombres, rutas y tipos de archivo ficticios; no crea archivos en disco.

Contrato tipado de Orionis:

```text
def mimeType(category: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.mimeType(category: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `category` | Categoría de datos del proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.mimeType()
print(type(value).__name__, value)
```

<a id="faker-mindanaoprovince"></a>

## `mindanaoProvince`

`mindanaoProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def mindanaoProvince() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.mindanaoProvince() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mindanaoProvince()
print(type(value).__name__, value)
```

<a id="faker-mindanaoprovinceaddress"></a>

## `mindanaoProvinceAddress`

`mindanaoProvinceAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def mindanaoProvinceAddress() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.mindanaoProvinceAddress() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mindanaoProvinceAddress()
print(type(value).__name__, value)
```

<a id="faker-mindanaoprovincepostcode"></a>

## `mindanaoProvincePostcode`

`mindanaoProvincePostcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def mindanaoProvincePostcode() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.mindanaoProvincePostcode() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mindanaoProvincePostcode()
print(type(value).__name__, value)
```

<a id="faker-minguoyear"></a>

## `minguoYear`

`minguoYear` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def minguoYear() -> str
```

Firma real para `zh_TW` (Faker 40.69.0):

```text
fake.minguoYear() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `zh_TW`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.minguoYear()
print(type(value).__name__, value)
```

<a id="faker-miscarea2landlinenumber"></a>

## `miscArea2LandlineNumber`

`miscArea2LandlineNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def miscArea2LandlineNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.miscArea2LandlineNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.miscArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-misclandlineidentifier"></a>

## `miscLandlineIdentifier`

`miscLandlineIdentifier` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def miscLandlineIdentifier() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.miscLandlineIdentifier() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.miscLandlineIdentifier()
print(type(value).__name__, value)
```

<a id="faker-mobilenumber"></a>

## `mobileNumber`

`mobileNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def mobileNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.mobileNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mobileNumber()
print(type(value).__name__, value)
```

<a id="faker-mobileoperator"></a>

## `mobileOperator`

`mobileOperator` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def mobileOperator() -> str
```

Firma real para `ar_DZ` (Faker 40.69.0):

```text
fake.mobileOperator() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ar_DZ`, `fr_DZ`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.mobileOperator()
print(type(value).__name__, value)
```

<a id="faker-month"></a>

## `month`

`month` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def month() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.month() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.month()
print(type(value).__name__, value)
```

<a id="faker-monthinguj"></a>

## `monthInGuj`

`monthInGuj` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def monthInGuj() -> str
```

Firma real para `gu_IN` (Faker 40.69.0):

```text
fake.monthInGuj() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `gu_IN`.

```python
fake = SampleFactory(locale="gu_IN", seed=7).fake
value = fake.monthInGuj()
print(type(value).__name__, value)
```

<a id="faker-monthname"></a>

## `monthName`

`monthName` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def monthName() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.monthName() -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH` y 81 más:

```text
fake.monthName() -> str
```

`es_ES`, `az_AZ`, `cs_CZ`, `da_DK`, `de`, `de_AT` y 18 más:

```text
fake.monthName()
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.monthName()
print(type(value).__name__, value)
```

<a id="faker-monthnameinguj"></a>

## `monthNameInGuj`

`monthNameInGuj` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def monthNameInGuj() -> str
```

Firma real para `gu_IN` (Faker 40.69.0):

```text
fake.monthNameInGuj() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `gu_IN`.

```python
fake = SampleFactory(locale="gu_IN", seed=7).fake
value = fake.monthNameInGuj()
print(type(value).__name__, value)
```

<a id="faker-motorcyclelicenseplate"></a>

## `motorcycleLicensePlate`

`motorcycleLicensePlate` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def motorcycleLicensePlate() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.motorcycleLicensePlate() -> str
```

Disponibilidad comprobada: 4 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `es_MX`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.motorcycleLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-motorcyclelicenseplatecdmx"></a>

## `motorcycleLicensePlateCdmx`

`motorcycleLicensePlateCdmx` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def motorcycleLicensePlateCdmx() -> str
```

Firma real para `es_MX` (Faker 40.69.0):

```text
fake.motorcycleLicensePlateCdmx() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.motorcycleLicensePlateCdmx()
print(type(value).__name__, value)
```

<a id="faker-motorcyclelicenseplatenational"></a>

## `motorcycleLicensePlateNational`

`motorcycleLicensePlateNational` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def motorcycleLicensePlateNational() -> str
```

Firma real para `es_MX` (Faker 40.69.0):

```text
fake.motorcycleLicensePlateNational() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.motorcycleLicensePlateNational()
print(type(value).__name__, value)
```

<a id="faker-mountainname"></a>

## `mountainName`


Selecciona el nombre localizado de una montaña como texto.

Contrato tipado de Orionis:

```text
def mountainName() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.mountainName() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mountainName()
print(type(value).__name__, value)
```

<a id="faker-msisdn"></a>

## `msisdn`

`msisdn` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def msisdn() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.msisdn() -> str
```

Disponibilidad comprobada: 108 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.msisdn()
print(type(value).__name__, value)
```

<a id="faker-municipality"></a>

## `municipality`

`municipality` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def municipality() -> str
```

Firma real para `es_CO` (Faker 40.69.0):

```text
fake.municipality() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `es_CO`, `es_AR`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.municipality()
print(type(value).__name__, value)
```

<a id="faker-municipalitycode"></a>

## `municipalityCode`

`municipalityCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def municipalityCode() -> str
```

Firma real para `es_CO` (Faker 40.69.0):

```text
fake.municipalityCode() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `es_CO`, `es_AR`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.municipalityCode()
print(type(value).__name__, value)
```

<a id="faker-name"></a>

## `name`

`name` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def name() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.name() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.name()
print(type(value).__name__, value)
```

<a id="faker-namefemale"></a>

## `nameFemale`

`nameFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def nameFemale() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.nameFemale() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nameFemale()
print(type(value).__name__, value)
```

<a id="faker-namemale"></a>

## `nameMale`

`nameMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def nameMale() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.nameMale() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nameMale()
print(type(value).__name__, value)
```

<a id="faker-namenonbinary"></a>

## `nameNonbinary`

`nameNonbinary` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def nameNonbinary() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.nameNonbinary() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nameNonbinary()
print(type(value).__name__, value)
```

<a id="faker-nationality"></a>

## `nationality`


Devuelve una etiqueta de nacionalidad localizada, no coordenadas ni un objeto geográfico.

Contrato tipado de Orionis:

```text
def nationality() -> str
```

Firma real para `pt_PT` (Faker 40.69.0):

```text
fake.nationality() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.nationality()
print(type(value).__name__, value)
```

<a id="faker-naturalpersonnit"></a>

## `naturalPersonNit`

`naturalPersonNit` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def naturalPersonNit() -> str
```

Firma real para `es_CO` (Faker 40.69.0):

```text
fake.naturalPersonNit() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.naturalPersonNit()
print(type(value).__name__, value)
```

<a id="faker-naturalpersonnitwithcheckdigit"></a>

## `naturalPersonNitWithCheckDigit`

`naturalPersonNitWithCheckDigit` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def naturalPersonNitWithCheckDigit() -> str
```

Firma real para `es_CO` (Faker 40.69.0):

```text
fake.naturalPersonNitWithCheckDigit() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.naturalPersonNitWithCheckDigit()
print(type(value).__name__, value)
```

<a id="faker-neighborhood"></a>

## `neighborhood`

`neighborhood` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def neighborhood() -> str
```

Firma real para `pt_BR` (Faker 40.69.0):

```text
fake.neighborhood() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.neighborhood()
print(type(value).__name__, value)
```

<a id="faker-nichandle"></a>

## `nicHandle`

`nicHandle` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def nicHandle(suffix: str=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.nicHandle(suffix: str = 'FAKE') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `suffix` | Sufijo de la cadena generada. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nicHandle()
print(type(value).__name__, value)
```

<a id="faker-nichandles"></a>

## `nicHandles`

`nicHandles` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def nicHandles(count: int=..., suffix: str=...) -> list[str]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.nicHandles(count: int = 1, suffix: str = '????') -> List[str]
```

| Parámetro | Propósito |
| --- | --- |
| `count` | Cantidad de elementos o estructuras que produce el proveedor. |
| `suffix` | Sufijo de la cadena generada. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nicHandles()
print(type(value).__name__, value)
```

<a id="faker-nie"></a>

## `nie`

`nie` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def nie() -> str
```

Firma real para `es_ES` (Faker 40.69.0):

```text
fake.nie() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.nie()
print(type(value).__name__, value)
```

<a id="faker-nif"></a>

## `nif`

`nif` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def nif() -> str
```

Firma real para `es_ES` (Faker 40.69.0):

```text
fake.nif() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.nif()
print(type(value).__name__, value)
```

<a id="faker-nip"></a>

## `nip`


Genera un número de identificación tributaria polaco (NIP) de prueba, incluido su dígito de control.

Contrato tipado de Orionis:

```text
def nip() -> str
```

Firma real para `pl_PL` (Faker 40.69.0):

```text
fake.nip() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.nip()
print(type(value).__name__, value)
```

<a id="faker-nonarea2landlineareacode"></a>

## `nonArea2LandlineAreaCode`

`nonArea2LandlineAreaCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def nonArea2LandlineAreaCode() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.nonArea2LandlineAreaCode() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.nonArea2LandlineAreaCode()
print(type(value).__name__, value)
```

<a id="faker-nonarea2landlinenumber"></a>

## `nonArea2LandlineNumber`

`nonArea2LandlineNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def nonArea2LandlineNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.nonArea2LandlineNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.nonArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-nonprofitprefix"></a>

## `nonprofitPrefix`

`nonprofitPrefix` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def nonprofitPrefix() -> str
```

Firma real para `th_TH` (Faker 40.69.0):

```text
fake.nonprofitPrefix() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.nonprofitPrefix()
print(type(value).__name__, value)
```

<a id="faker-nuip"></a>

## `nuip`

`nuip` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def nuip() -> str
```

Firma real para `es_CO` (Faker 40.69.0):

```text
fake.nuip() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.nuip()
print(type(value).__name__, value)
```

<a id="faker-nullboolean"></a>

## `nullBoolean`


Devuelve `None`, `True` o `False`, cada uno con la misma probabilidad.

Contrato tipado de Orionis:

```text
def nullBoolean() -> bool | None
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.nullBoolean() -> bool | None
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nullBoolean()
print(type(value).__name__, value)
```

<a id="faker-numberedstreet"></a>

## `numberedStreet`

`numberedStreet` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def numberedStreet() -> str
```

Firma real para `vi_VN` (Faker 40.69.0):

```text
fake.numberedStreet() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.numberedStreet()
print(type(value).__name__, value)
```

<a id="faker-numerify"></a>

## `numerify`


Reemplaza `#` por un dígito 0–9, `%` por 1–9, `$` por 2–9, `!` por un dígito o cadena vacía y `@` por un dígito no nulo o cadena vacía. Los demás caracteres se conservan.

Contrato tipado de Orionis:

```text
def numerify(text: str=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.numerify(text: str = '###') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `text` | Plantilla o texto que procesará el proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.numerify()
print(type(value).__name__, value)
```

<a id="faker-nuss"></a>

## `nuss`

`nuss` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def nuss(company: bool=...) -> str
```

Firma real para `es_ES` (Faker 40.69.0):

```text
fake.nuss(company: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `company` | Genera NUSS de empresa cuando está activo. |

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.nuss()
print(type(value).__name__, value)
```

<a id="faker-oldpostalcode"></a>

## `oldPostalCode`

`oldPostalCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def oldPostalCode() -> str
```

Firma real para `ko_KR` (Faker 40.69.0):

```text
fake.oldPostalCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.oldPostalCode()
print(type(value).__name__, value)
```

<a id="faker-opera"></a>

## `opera`

`opera` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def opera() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.opera() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.opera()
print(type(value).__name__, value)
```

<a id="faker-operatorid"></a>

## `operatorId`

`operatorId` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def operatorId() -> str
```

Firma real para `ar_JO` (Faker 40.69.0):

```text
fake.operatorId() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ar_JO`.

```python
fake = SampleFactory(locale="ar_JO", seed=7).fake
value = fake.operatorId()
print(type(value).__name__, value)
```

<a id="faker-ordinalfloornumber"></a>

## `ordinalFloorNumber`

`ordinalFloorNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def ordinalFloorNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.ordinalFloorNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.ordinalFloorNumber()
print(type(value).__name__, value)
```

<a id="faker-ordinalstreetnumber"></a>

## `ordinalStreetNumber`

`ordinalStreetNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def ordinalStreetNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.ordinalStreetNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.ordinalStreetNumber()
print(type(value).__name__, value)
```

<a id="faker-organdvatid"></a>

## `orgAndVatId`

`orgAndVatId` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def orgAndVatId(long: bool=..., dash: bool=...) -> tuple[str, str]
```

Firma real para `sv_SE` (Faker 40.69.0):

```text
fake.orgAndVatId(long: bool = False, dash: bool = True) -> Tuple[str, str]
```

| Parámetro | Propósito |
| --- | --- |
| `long` | Solicita la variante larga del identificador local. |
| `dash` | Incluye guion en la representación del identificador. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `sv_SE`.

```python
fake = SampleFactory(locale="sv_SE", seed=7).fake
value = fake.orgAndVatId()
print(type(value).__name__, value)
```

<a id="faker-orgid"></a>

## `orgId`

`orgId` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def orgId(long: bool=..., dash: bool=...) -> str
```

Firma real para `sv_SE` (Faker 40.69.0):

```text
fake.orgId(long: bool = False, dash: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `long` | Solicita la variante larga del identificador local. |
| `dash` | Incluye guion en la representación del identificador. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `sv_SE`.

```python
fake = SampleFactory(locale="sv_SE", seed=7).fake
value = fake.orgId()
print(type(value).__name__, value)
```

<a id="faker-pagibig"></a>

## `pagibig`

`pagibig` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def pagibig() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.pagibig() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.pagibig()
print(type(value).__name__, value)
```

<a id="faker-pan"></a>

## `pan`

`pan` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def pan() -> str
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.pan() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pan()
print(type(value).__name__, value)
```

<a id="faker-paragraph"></a>

## `paragraph`

`paragraph` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def paragraph(nb_sentences: int=..., variable_nb_sentences: bool=..., ext_word_list: Sequence[str] | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.paragraph(nb_sentences: int = 3, variable_nb_sentences: bool = True, ext_word_list: Sequence[str] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `nb_sentences` | Número objetivo de oraciones. |
| `variable_nb_sentences` | Permite variar el número objetivo de oraciones. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.paragraph()
print(type(value).__name__, value)
```

<a id="faker-paragraphs"></a>

## `paragraphs`

`paragraphs` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def paragraphs(nb: int=..., ext_word_list: Sequence[str] | None=...) -> list[str]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.paragraphs(nb: int = 3, ext_word_list: Sequence[str] | None = None) -> List[str]
```

| Parámetro | Propósito |
| --- | --- |
| `nb` | Cantidad de resultados solicitados. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.paragraphs()
print(type(value).__name__, value)
```

<a id="faker-parse"></a>

## `parse`

Sustituye tokens {{proveedor}} y grupos {{proveedor:grupo}}. Dentro de los tokens se usan nombres NATIVOS del backend, como first_name; el método Python de la fachada sigue siendo camelCase. Un token inexistente produce AttributeError.

Helper accesible por el despacho dinámico de la fachada; no está declarado en `_ProviderMethods`.

Firma real para `en_US` (Faker 40.69.0):

```text
fake.parse(text: str) -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
fake.setArguments("small", {"min_value": 1, "max_value": 3})
value = fake.parse("{{first_name}} / {{pyint:small}}")
print(type(value).__name__, value)
```

<a id="faker-partitionedbuildingnumber"></a>

## `partitionedBuildingNumber`

`partitionedBuildingNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def partitionedBuildingNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.partitionedBuildingNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.partitionedBuildingNumber()
print(type(value).__name__, value)
```

<a id="faker-passportdates"></a>

## `passportDates`


Genera fechas de nacimiento, expedición y vencimiento formateadas para un pasaporte de prueba; devuelve texto, no tres objetos date.

Contrato tipado de Orionis:

```text
def passportDates(birthday: datetime.date=...) -> tuple[str, str, str]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.passportDates(birthday: datetime.date = datetime.date(2026, 12, 15)) -> Tuple[str, str, str]
```

| Parámetro | Propósito |
| --- | --- |
| `birthday` | Fecha de nacimiento de referencia para el pasaporte. |

Disponibilidad comprobada: 107 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportDates()
print(type(value).__name__, value)
```

<a id="faker-passportdob"></a>

## `passportDob`

`passportDob` genera formatos de pasaporte ficticios para fixtures; no documentos válidos de viaje.

Contrato tipado de Orionis:

```text
def passportDob() -> datetime.date
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.passportDob() -> datetime.date
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportDob()
print(type(value).__name__, value)
```

<a id="faker-passportfull"></a>

## `passportFull`


Genera un bloque de texto formateado de un pasaporte de prueba, con su titular, número y fechas.

Contrato tipado de Orionis:

```text
def passportFull() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.passportFull() -> str
```

Disponibilidad comprobada: 107 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportFull()
print(type(value).__name__, value)
```

<a id="faker-passportgender"></a>

## `passportGender`

`passportGender` genera formatos de pasaporte ficticios para fixtures; no documentos válidos de viaje.

Contrato tipado de Orionis:

```text
def passportGender(seed: int=...) -> Literal['M', 'F', 'X']
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.passportGender(seed: int = 0) -> Literal['M', 'F', 'X']
```

| Parámetro | Propósito |
| --- | --- |
| `seed` | Semilla específica aceptada por este proveedor. |

Disponibilidad comprobada: 107 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportGender()
print(type(value).__name__, value)
```

<a id="faker-passportnumber"></a>

## `passportNumber`

`passportNumber` genera formatos de pasaporte ficticios para fixtures; no documentos válidos de viaje.

Contrato tipado de Orionis:

```text
def passportNumber() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.passportNumber() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportNumber()
print(type(value).__name__, value)
```

<a id="faker-passportowner"></a>

## `passportOwner`

`passportOwner` genera formatos de pasaporte ficticios para fixtures; no documentos válidos de viaje.

Contrato tipado de Orionis:

```text
def passportOwner(gender: Literal['M', 'F', 'X']=...) -> tuple[str, str]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.passportOwner(gender: Literal['M', 'F', 'X'] = 'X') -> Tuple[str, str]
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 104 más:

```text
fake.passportOwner(gender: Literal['M', 'F', 'X'] = 'X') -> Tuple[str, str]
```

`ru_RU`:

```text
fake.passportOwner(gender: Literal['M', 'F', 'X'] = 'M') -> Tuple[str, str]
```

| Parámetro | Propósito |
| --- | --- |
| `gender` | Selección de género según los valores locales admitidos. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportOwner()
print(type(value).__name__, value)
```

<a id="faker-password"></a>

## `password`

Genera una contraseña ficticia con clases de caracteres configurables para fixtures; no calcula un hash de autenticación.

Contrato tipado de Orionis:

```text
def password(length: int=..., special_chars: bool=..., digits: bool=..., upper_case: bool=..., lower_case: bool=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.password(length: int = 10, special_chars: bool = True, digits: bool = True, upper_case: bool = True, lower_case: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |
| `special_chars` | Incluye caracteres especiales en la contraseña ficticia. |
| `digits` | Número de dígitos del resultado. |
| `upper_case` | Incluye letras mayúsculas entre los caracteres de contraseña. |
| `lower_case` | Incluye letras minúsculas entre los caracteres de contraseña. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.password(length=16)
print(type(value).__name__, value)
```

<a id="faker-pastdate"></a>

## `pastDate`

`pastDate` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def pastDate(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., tzinfo: datetime.tzinfo | None=...) -> datetime.date
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pastDate(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30d', tzinfo: datetime.tzinfo | None = None) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `start_date` | Extremo inicial: fecha/hora, intervalo relativo o formato admitido por el proveedor. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pastDate(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-pastdatetime"></a>

## `pastDatetime`

`pastDatetime` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def pastDatetime(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pastDatetime(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30d', tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `start_date` | Extremo inicial: fecha/hora, intervalo relativo o formato admitido por el proveedor. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pastDatetime(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-personrut"></a>

## `personRut`

`personRut` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def personRut() -> str
```

Firma real para `es_CL` (Faker 40.69.0):

```text
fake.personRut() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.personRut()
print(type(value).__name__, value)
```

<a id="faker-pesel"></a>

## `pesel`


Genera un identificador polaco de población PESEL de prueba. Los argumentos de fecha y género controlan sus componentes codificados.

Contrato tipado de Orionis:

```text
def pesel(date_of_birth: datetime.datetime | None=..., sex: str | None=...) -> str
```

Firma real para `pl_PL` (Faker 40.69.0):

```text
fake.pesel(date_of_birth: datetime.datetime | None = None, sex: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `date_of_birth` | Fecha de nacimiento usada para construir el identificador. |
| `sex` | Selección de sexo según los valores locales admitidos. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pesel()
print(type(value).__name__, value)
```

<a id="faker-peselcomputecheckdigit"></a>

## `peselComputeCheckDigit`

Calcula el dígito de control PESEL a partir de la cadena de dígitos inicial; no genera el identificador completo.

Contrato tipado de Orionis:

```text
def peselComputeCheckDigit(pesel: str) -> int
```

Firma real para `pl_PL` (Faker 40.69.0):

```text
fake.peselComputeCheckDigit(pesel: str) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `pesel` | Dígitos iniciales PESEL para calcular su control. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.peselComputeCheckDigit(pesel="4405140145")
print(type(value).__name__, value)
```

<a id="faker-philhealth"></a>

## `philhealth`

`philhealth` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def philhealth() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.philhealth() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.philhealth()
print(type(value).__name__, value)
```

<a id="faker-phonenumber"></a>

## `phoneNumber`

`phoneNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def phoneNumber() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.phoneNumber() -> str
```

Disponibilidad comprobada: 108 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.phoneNumber()
print(type(value).__name__, value)
```

<a id="faker-phonenumberprefix"></a>

## `phonenumberPrefix`

`phonenumberPrefix` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def phonenumberPrefix() -> int
```

Firma real para `zh_CN` (Faker 40.69.0):

```text
fake.phonenumberPrefix() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `zh_CN`.

```python
fake = SampleFactory(locale="zh_CN", seed=7).fake
value = fake.phonenumberPrefix()
print(type(value).__name__, value)
```

<a id="faker-pincodeinarmy"></a>

## `pincodeInArmy`

`pincodeInArmy` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def pincodeInArmy() -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.pincodeInArmy() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pincodeInArmy()
print(type(value).__name__, value)
```

<a id="faker-pincodeinmilitary"></a>

## `pincodeInMilitary`

`pincodeInMilitary` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def pincodeInMilitary() -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.pincodeInMilitary() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pincodeInMilitary()
print(type(value).__name__, value)
```

<a id="faker-pincodeinstate"></a>

## `pincodeInState`

`pincodeInState` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def pincodeInState(state_abbr: str | None=..., include_union_territories: bool=...) -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.pincodeInState(state_abbr: str | None = None, include_union_territories: bool = False) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `state_abbr` | Abreviatura del estado para restringir el resultado local. |
| `include_union_territories` | Incluye territorios de la Unión en códigos postales de India. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pincodeInState()
print(type(value).__name__, value)
```

<a id="faker-placename"></a>

## `placeName`

`placeName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def placeName() -> str
```

Firma real para `pt_PT` (Faker 40.69.0):

```text
fake.placeName() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.placeName()
print(type(value).__name__, value)
```

<a id="faker-plantname"></a>

## `plantName`


Selecciona el nombre localizado de una planta como texto.

Contrato tipado de Orionis:

```text
def plantName() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.plantName() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.plantName()
print(type(value).__name__, value)
```

<a id="faker-plantstreetname"></a>

## `plantStreetName`

`plantStreetName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def plantStreetName() -> str
```

Firma real para `es_CL` (Faker 40.69.0):

```text
fake.plantStreetName() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.plantStreetName()
print(type(value).__name__, value)
```

<a id="faker-plateletter"></a>

## `plateLetter`

`plateLetter` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateLetter() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.plateLetter() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateLetter()
print(type(value).__name__, value)
```

<a id="faker-plateletterprefix"></a>

## `plateLetterPrefix`

`plateLetterPrefix` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateLetterPrefix(region_name: str | None=...) -> str
```

Firma real para `uk_UA` (Faker 40.69.0):

```text
fake.plateLetterPrefix(region_name: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `region_name` | Nombre de la región usado para formar la matrícula local. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.plateLetterPrefix()
print(type(value).__name__, value)
```

<a id="faker-platelettersuffix"></a>

## `plateLetterSuffix`

`plateLetterSuffix` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateLetterSuffix() -> str
```

Firma real para `uk_UA` (Faker 40.69.0):

```text
fake.plateLetterSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.plateLetterSuffix()
print(type(value).__name__, value)
```

<a id="faker-platenumber"></a>

## `plateNumber`

`plateNumber` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateNumber() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.plateNumber() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateNumber()
print(type(value).__name__, value)
```

<a id="faker-platenumberextra"></a>

## `plateNumberExtra`

`plateNumberExtra` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateNumberExtra() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.plateNumberExtra() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateNumberExtra()
print(type(value).__name__, value)
```

<a id="faker-platenumberspecial"></a>

## `plateNumberSpecial`

`plateNumberSpecial` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateNumberSpecial() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.plateNumberSpecial() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateNumberSpecial()
print(type(value).__name__, value)
```

<a id="faker-plateregioncode"></a>

## `plateRegionCode`

`plateRegionCode` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateRegionCode(region_name: str | None=...) -> str
```

Firma real para `uk_UA` (Faker 40.69.0):

```text
fake.plateRegionCode(region_name: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `region_name` | Nombre de la región usado para formar la matrícula local. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.plateRegionCode()
print(type(value).__name__, value)
```

<a id="faker-platesuffix"></a>

## `plateSuffix`

`plateSuffix` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def plateSuffix() -> str
```

Firma real para `ru_RU` (Faker 40.69.0):

```text
fake.plateSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateSuffix()
print(type(value).__name__, value)
```

<a id="faker-pldtarea2landlinenumber"></a>

## `pldtArea2LandlineNumber`

`pldtArea2LandlineNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def pldtArea2LandlineNumber() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.pldtArea2LandlineNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.pldtArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-policeid"></a>

## `policeId`

`policeId` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def policeId() -> str
```

Firma real para `el_GR` (Faker 40.69.0):

```text
fake.policeId() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `el_GR`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.policeId()
print(type(value).__name__, value)
```

<a id="faker-portnumber"></a>

## `portNumber`

`portNumber` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def portNumber(is_system: bool=..., is_user: bool=..., is_dynamic: bool=...) -> int
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.portNumber(is_system: bool = False, is_user: bool = False, is_dynamic: bool = False) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `is_system` | Selecciona puertos de sistema o bien conocidos. |
| `is_user` | Selecciona puertos de usuario o registrados. |
| `is_dynamic` | Selecciona puertos dinámicos/privados/efímeros. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.portNumber()
print(type(value).__name__, value)
```

<a id="faker-postal-code"></a>

## `postalCode`

`postalCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postalCode() -> str
```

Firma real para `ko_KR` (Faker 40.69.0):

```text
fake.postalCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.postalCode()
print(type(value).__name__, value)
```

<a id="faker-postalcodeletter"></a>

## `postalCodeLetter`

`postalCodeLetter` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postalCodeLetter() -> str
```

Firma real para `en_CA` (Faker 40.69.0):

```text
fake.postalCodeLetter() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.postalCodeLetter()
print(type(value).__name__, value)
```

<a id="faker-postalcode"></a>

## `postalcode`

`postalcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postalcode() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.postalcode() -> str
```

Disponibilidad comprobada: 50 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postalcode()
print(type(value).__name__, value)
```

<a id="faker-postalcodeinprovince"></a>

## `postalcodeInProvince`

`postalcodeInProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postalcodeInProvince(province_abbr: str | None=...) -> str
```

Firma real para `en_CA` (Faker 40.69.0):

```text
fake.postalcodeInProvince(province_abbr: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `province_abbr` | Abreviatura de provincia admitida por el locale. |

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.postalcodeInProvince()
print(type(value).__name__, value)
```

<a id="faker-postalcodeinstate"></a>

## `postalcodeInState`

`postalcodeInState` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postalcodeInState(state_abbr: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.postalcodeInState(state_abbr: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `state_abbr` | Abreviatura del estado para restringir el resultado local. |

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postalcodeInState()
print(type(value).__name__, value)
```

<a id="faker-postalcodeplus4"></a>

## `postalcodePlus4`

`postalcodePlus4` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postalcodePlus4() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.postalcodePlus4() -> str
```

Disponibilidad comprobada: 46 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postalcodePlus4()
print(type(value).__name__, value)
```

<a id="faker-postcode"></a>

## `postcode`

`postcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postcode() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.postcode() -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 104 más:

```text
fake.postcode() -> str
```

`pt_BR`:

```text
fake.postcode(formatted: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `formatted` | Controla el formato de presentación del código postal en el locale que lo soporta. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postcode()
print(type(value).__name__, value)
```

<a id="faker-postcodecityprovince"></a>

## `postcodeCityProvince`

`postcodeCityProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postcodeCityProvince() -> str
```

Firma real para `it_IT` (Faker 40.69.0):

```text
fake.postcodeCityProvince() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `it_IT`.

```python
fake = SampleFactory(locale="it_IT", seed=7).fake
value = fake.postcodeCityProvince()
print(type(value).__name__, value)
```

<a id="faker-postcodeinarmy"></a>

## `postcodeInArmy`

`postcodeInArmy` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postcodeInArmy() -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.postcodeInArmy() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.postcodeInArmy()
print(type(value).__name__, value)
```

<a id="faker-postcodeinmilitary"></a>

## `postcodeInMilitary`

`postcodeInMilitary` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postcodeInMilitary() -> int
```

Firma real para `en_IN` (Faker 40.69.0):

```text
fake.postcodeInMilitary() -> int
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.postcodeInMilitary()
print(type(value).__name__, value)
```

<a id="faker-postcodeinprovince"></a>

## `postcodeInProvince`

`postcodeInProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postcodeInProvince(province_abbr: str | None=...) -> str
```

Firma real para `en_CA` (Faker 40.69.0):

```text
fake.postcodeInProvince(province_abbr: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `province_abbr` | Abreviatura de provincia admitida por el locale. |

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.postcodeInProvince()
print(type(value).__name__, value)
```

<a id="faker-postcodeinstate"></a>

## `postcodeInState`

`postcodeInState` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def postcodeInState(state_abbr: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.postcodeInState(state_abbr: str | None = None) -> str
```

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` y 43 más:

```text
fake.postcodeInState(state_abbr: str | None = None) -> str
```

`en_IN`:

```text
fake.postcodeInState(state_abbr: str | None = None, include_union_territories: bool = False) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `state_abbr` | Abreviatura del estado para restringir el resultado local. |
| `include_union_territories` | Incluye territorios de la Unión en códigos postales de India. |

Disponibilidad comprobada: 50 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postcodeInState()
print(type(value).__name__, value)
```

<a id="faker-prefecture"></a>

## `prefecture`

`prefecture` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def prefecture() -> str
```

Firma real para `ja_JP` (Faker 40.69.0):

```text
fake.prefecture() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.prefecture()
print(type(value).__name__, value)
```

<a id="faker-prefix"></a>

## `prefix`

`prefix` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def prefix() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.prefix() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefix()
print(type(value).__name__, value)
```

<a id="faker-prefixfemale"></a>

## `prefixFemale`

`prefixFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def prefixFemale() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.prefixFemale() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefixFemale()
print(type(value).__name__, value)
```

<a id="faker-prefixmale"></a>

## `prefixMale`

`prefixMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def prefixMale() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.prefixMale() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefixMale()
print(type(value).__name__, value)
```

<a id="faker-prefixnonbinary"></a>

## `prefixNonbinary`

`prefixNonbinary` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def prefixNonbinary() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.prefixNonbinary() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefixNonbinary()
print(type(value).__name__, value)
```

<a id="faker-pricetag"></a>

## `pricetag`


Genera una etiqueta de precio con notación monetaria localizada. El resultado es texto, no una cantidad numérica ni un código de moneda.

Contrato tipado de Orionis:

```text
def pricetag() -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pricetag() -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 96 más:

```text
fake.pricetag() -> str
```

`az_AZ`, `da_DK`, `de`, `de_CH`, `de_DE`, `en_CA` y 3 más:

```text
fake.pricetag()
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pricetag()
print(type(value).__name__, value)
```

<a id="faker-profile"></a>

## `profile`


Genera un diccionario de perfil compuesto con datos personales, de contacto y ubicación. `fields` selecciona claves; los valores pueden incluir fechas y objetos numéricos que necesitan conversión JSON explícita.

Contrato tipado de Orionis:

```text
def profile(fields: list[str] | None=..., sex: Literal['M', 'F', 'X'] | None=...) -> dict[str, str | tuple[Decimal, Decimal] | list[str] | datetime.date]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.profile(fields: List[str] | None = None, sex: Literal['M', 'F', 'X'] | None = None) -> Dict[str, str | Tuple[decimal.Decimal, decimal.Decimal] | List[str] | datetime.date]
```

| Parámetro | Propósito |
| --- | --- |
| `fields` | Nombres de campos que se incluirán en el perfil. |
| `sex` | Selección de sexo según los valores locales admitidos. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.profile()
print(type(value).__name__, value)
```

<a id="faker-protocollicenseplate"></a>

## `protocolLicensePlate`

`protocolLicensePlate` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def protocolLicensePlate() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.protocolLicensePlate() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.protocolLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-provider"></a>

## `provider`

Busca un proveedor por su identificador __provider__, sin distinguir mayúsculas, o devuelve None. Recibir un objeto nativo no lo registra ni añade métodos.

Helper accesible por el despacho dinámico de la fachada; no está declarado en `_ProviderMethods`.

Firma real para `en_US` (Faker 40.69.0):

```text
fake.provider(name: str) -> ForwardRef('BaseProvider') | None
```

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.provider("person")
print(type(value).__name__, value)
```

<a id="faker-providercode"></a>

## `providerCode`

`providerCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def providerCode() -> str
```

Firma real para `ar_PS` (Faker 40.69.0):

```text
fake.providerCode() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `ar_PS`, `az_AZ`.

```python
fake = SampleFactory(locale="ar_PS", seed=7).fake
value = fake.providerCode()
print(type(value).__name__, value)
```

<a id="faker-province"></a>

## `province`

`province` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def province() -> str
```

Firma real para `en_CA` (Faker 40.69.0):

```text
fake.province() -> str
```

Variantes reales por locale:

`en_CA`, `en_PH`, `es_AR`, `es_CL`, `fil_PH`, `fr_CA` y 9 más:

```text
fake.province() -> str
```

`vi_VN`:

```text
fake.province()
```

Disponibilidad comprobada: 16 locales en Faker 40.69.0. Locales de ejemplo: `en_CA`, `en_PH`, `es_AR`, `es_CL`, `fil_PH`, `fr_CA`, `ko_KR`, `ne_NP`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.province()
print(type(value).__name__, value)
```

<a id="faker-provinceabbr"></a>

## `provinceAbbr`

`provinceAbbr` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def provinceAbbr() -> str
```

Firma real para `en_CA` (Faker 40.69.0):

```text
fake.provinceAbbr() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.69.0. Locales de ejemplo: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.provinceAbbr()
print(type(value).__name__, value)
```

<a id="faker-provincecode"></a>

## `provinceCode`

`provinceCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def provinceCode() -> str
```

Firma real para `es_CL` (Faker 40.69.0):

```text
fake.provinceCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.provinceCode()
print(type(value).__name__, value)
```

<a id="faker-provincelgu"></a>

## `provinceLgu`

`provinceLgu` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def provinceLgu() -> str
```

Firma real para `en_PH` (Faker 40.69.0):

```text
fake.provinceLgu() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.69.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.provinceLgu()
print(type(value).__name__, value)
```

<a id="faker-provincename"></a>

## `provinceName`

`provinceName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def provinceName() -> str
```

Firma real para `vi_VN` (Faker 40.69.0):

```text
fake.provinceName() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.provinceName()
print(type(value).__name__, value)
```

<a id="faker-provinceprefix"></a>

## `provincePrefix`

`provincePrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def provincePrefix() -> str
```

Firma real para `vi_VN` (Faker 40.69.0):

```text
fake.provincePrefix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.provincePrefix()
print(type(value).__name__, value)
```

<a id="faker-provincescode"></a>

## `provincesCode`

`provincesCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def provincesCode() -> str
```

Firma real para `es_AR` (Faker 40.69.0):

```text
fake.provincesCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.provincesCode()
print(type(value).__name__, value)
```

<a id="faker-psv"></a>

## `psv`


Genera filas de texto separadas por barras (`|`), con cabeceras opcionales y formatos de columna basados en proveedores. Devuelve texto sin escribir un archivo.

Contrato tipado de Orionis:

```text
def psv(header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.psv(header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `header` | Encabezados de columnas o None para omitirlos. |
| `data_columns` | Definición de estructura, columnas o tokens generadores. |
| `num_rows` | Cantidad de filas de datos serializados. |
| `include_row_ids` | Añade identificador secuencial de fila. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.psv(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-publictransportlicenseplate"></a>

## `publicTransportLicensePlate`

`publicTransportLicensePlate` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def publicTransportLicensePlate() -> str
```

Firma real para `es_MX` (Faker 40.69.0):

```text
fake.publicTransportLicensePlate() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.publicTransportLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-publictransportlicenseplatelettered"></a>

## `publicTransportLicensePlateLettered`

`publicTransportLicensePlateLettered` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def publicTransportLicensePlateLettered() -> str
```

Firma real para `es_MX` (Faker 40.69.0):

```text
fake.publicTransportLicensePlateLettered() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.publicTransportLicensePlateLettered()
print(type(value).__name__, value)
```

<a id="faker-publictransportlicenseplatenumbered"></a>

## `publicTransportLicensePlateNumbered`

`publicTransportLicensePlateNumbered` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def publicTransportLicensePlateNumbered() -> str
```

Firma real para `es_MX` (Faker 40.69.0):

```text
fake.publicTransportLicensePlateNumbered() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.publicTransportLicensePlateNumbered()
print(type(value).__name__, value)
```

<a id="faker-pwzdoctor"></a>

## `pwzDoctor`

`pwzDoctor` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def pwzDoctor() -> str
```

Firma real para `pl_PL` (Faker 40.69.0):

```text
fake.pwzDoctor() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pwzDoctor()
print(type(value).__name__, value)
```

<a id="faker-pwzdoctorcomputecheckdigit"></a>

## `pwzDoctorComputeCheckDigit`

Calcula el dígito de control del identificador médico polaco a partir de la secuencia de dígitos.

Contrato tipado de Orionis:

```text
def pwzDoctorComputeCheckDigit(x: Sequence[int]) -> int
```

Firma real para `pl_PL` (Faker 40.69.0):

```text
fake.pwzDoctorComputeCheckDigit(x: Sequence[int]) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `x` | Secuencia de dígitos para calcular el control. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pwzDoctorComputeCheckDigit(x=[1, 2, 3, 4, 5, 6])
print(type(value).__name__, value)
```

<a id="faker-pwznurse"></a>

## `pwzNurse`

`pwzNurse` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def pwzNurse(kind: str=...) -> str
```

Firma real para `pl_PL` (Faker 40.69.0):

```text
fake.pwzNurse(kind: str = 'nurse') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `kind` | Clase de profesional de enfermería del identificador PWZ; por defecto nurse. |

Disponibilidad comprobada: 1 locales en Faker 40.69.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pwzNurse()
print(type(value).__name__, value)
```

<a id="faker-pybool"></a>

## `pybool`

Booleano con `truth_probability` entre 0 y 100.

Contrato tipado de Orionis:

```text
def pybool(truth_probability: int=...) -> bool
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pybool(truth_probability: int = 50) -> bool
```

| Parámetro | Propósito |
| --- | --- |
| `truth_probability` | Porcentaje de True (0 a 100). |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pybool()
print(type(value).__name__, value)
```

<a id="faker-pydecimal"></a>

## `pydecimal`


Genera un `decimal.Decimal` con dígitos enteros/fraccionarios, signo y límites opcionales. Conserva el tipo Decimal: no es una etiqueta de precio formateada ni un float.

Contrato tipado de Orionis:

```text
def pydecimal(left_digits: int | None=..., right_digits: int | None=..., positive: bool | None=..., min_value: float | int | Decimal | None=..., max_value: float | int | Decimal | None=...) -> Decimal
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pydecimal(left_digits: int | None = None, right_digits: int | None = None, positive: bool | None = None, min_value: float | int | decimal.Decimal | None = None, max_value: float | int | decimal.Decimal | None = None) -> decimal.Decimal
```

| Parámetro | Propósito |
| --- | --- |
| `left_digits` | Cantidad de dígitos a la izquierda del separador decimal. |
| `right_digits` | Cantidad de dígitos fraccionarios. |
| `positive` | Restringe el signo cuando no es None. |
| `min_value` | Valor numérico mínimo permitido. |
| `max_value` | Valor numérico máximo permitido. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pydecimal(left_digits=3, right_digits=2, positive=True)
print(type(value).__name__, value)
```

<a id="faker-pydict"></a>

## `pydict`


Genera un diccionario cuyos valores utilizan los tipos/proveedores de Python permitidos. `variable_nb_elements` varía la cantidad solicitada; los valores pueden necesitar conversión JSON explícita.

Contrato tipado de Orionis:

```text
def pydict(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> dict[Any, Any]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pydict(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Dict[Any, Any]
```

| Parámetro | Propósito |
| --- | --- |
| `nb_elements` | Cantidad de elementos a generar. |
| `variable_nb_elements` | Permite variar la cantidad alrededor del objetivo. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pydict()
print(type(value).__name__, value)
```

<a id="faker-pyfloat"></a>

## `pyfloat`


Genera un float de Python con controles de dígitos, signo y rango. La representación binaria no garantiza aritmética monetaria decimal exacta; utiliza `pydecimal` cuando el ejemplo requiera Decimal.

Contrato tipado de Orionis:

```text
def pyfloat(left_digits: int | None=..., right_digits: int | None=..., positive: bool | None=..., min_value: float | int | None=..., max_value: float | int | None=...) -> float
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pyfloat(left_digits: int | None = None, right_digits: int | None = None, positive: bool | None = None, min_value: float | int | None = None, max_value: float | int | None = None) -> float
```

| Parámetro | Propósito |
| --- | --- |
| `left_digits` | Cantidad de dígitos a la izquierda del separador decimal. |
| `right_digits` | Cantidad de dígitos fraccionarios. |
| `positive` | Restringe el signo cuando no es None. |
| `min_value` | Valor numérico mínimo permitido. |
| `max_value` | Valor numérico máximo permitido. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyfloat(left_digits=2, right_digits=2, positive=True)
print(type(value).__name__, value)
```

<a id="faker-pyint"></a>

## `pyint`


Genera un entero con `min_value`, `max_value` y `step`. Estos argumentos tienen nombres diferentes a `min`/`max` de `randomInt`.

Contrato tipado de Orionis:

```text
def pyint(min_value: int=..., max_value: int=..., step: int=...) -> int
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pyint(min_value: int = 0, max_value: int = 9999, step: int = 1) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `min_value` | Valor numérico mínimo permitido. |
| `max_value` | Valor numérico máximo permitido. |
| `step` | Paso de la selección entera. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyint()
print(type(value).__name__, value)
```

<a id="faker-pyiterable"></a>

## `pyiterable`


Elige una lista, tupla o conjunto generado. El contenedor devuelto varía: revisa su tipo en lugar de asumir una lista o un generador lazy.

Contrato tipado de Orionis:

```text
def pyiterable(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> Iterable[Any]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pyiterable(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Iterable[Any]
```

| Parámetro | Propósito |
| --- | --- |
| `nb_elements` | Cantidad de elementos a generar. |
| `variable_nb_elements` | Permite variar la cantidad alrededor del objetivo. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyiterable()
print(type(value).__name__, value)
```

<a id="faker-pylist"></a>

## `pylist`


Genera una lista con tipos de valores y cantidad de elementos configurables. Desactiva `variable_nb_elements` si necesitas conservar la cantidad solicitada.

Contrato tipado de Orionis:

```text
def pylist(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> list[Any]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pylist(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> List[Any]
```

| Parámetro | Propósito |
| --- | --- |
| `nb_elements` | Cantidad de elementos a generar. |
| `variable_nb_elements` | Permite variar la cantidad alrededor del objetivo. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pylist()
print(type(value).__name__, value)
```

<a id="faker-pyobject"></a>

## `pyobject`


Genera un objeto del tipo Python compatible solicitado o elige uno si `object_type=None`. Revisa el resultado: puede ser un escalar, contenedor o None.

Contrato tipado de Orionis:

```text
def pyobject(object_type: type[bool | str | float | int | tuple | set | list | Iterable | dict] | None=...) -> bool | str | float | int | tuple | set | list | Iterable | dict | None
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pyobject(object_type: Type[bool | str | float | int | tuple | set | list | Iterable | dict] | None = None) -> bool | str | float | int | tuple | set | list | Iterable | dict | None
```

| Parámetro | Propósito |
| --- | --- |
| `object_type` | Tipo Python del objeto que se generará. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyobject()
print(type(value).__name__, value)
```

<a id="faker-pyset"></a>

## `pyset`


Genera un conjunto que elimina valores repetidos y no tiene un orden de iteración definido. Su tamaño final puede ser menor que la cantidad de valores muestreados.

Contrato tipado de Orionis:

```text
def pyset(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> set[Any]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pyset(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Set[Any]
```

| Parámetro | Propósito |
| --- | --- |
| `nb_elements` | Cantidad de elementos a generar. |
| `variable_nb_elements` | Permite variar la cantidad alrededor del objetivo. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyset()
print(type(value).__name__, value)
```

<a id="faker-pystr"></a>

## `pystr`

`pystr` genera valores y contenedores Python para preparar atributos de prueba.

Contrato tipado de Orionis:

```text
def pystr(min_chars: int | None=..., max_chars: int=..., prefix: str=..., suffix: str=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pystr(min_chars: int | None = None, max_chars: int = 20, prefix: str = '', suffix: str = '') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `min_chars` | Longitud mínima de la cadena. |
| `max_chars` | Longitud máxima de la cadena. |
| `prefix` | Prefijo de la cadena generada. |
| `suffix` | Sufijo de la cadena generada. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pystr(min_chars=6, max_chars=12)
print(type(value).__name__, value)
```

<a id="faker-pystrformat"></a>

## `pystrFormat`


Expande `?`, marcadores numéricos y tokens nativos `{{provider}}` en una plantilla de texto. Los tokens como `random_int` conservan snake_case nativo aunque la llamada de la fachada sea camelCase.

Contrato tipado de Orionis:

```text
def pystrFormat(string_format: str=..., letters: str=...) -> str
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pystrFormat(string_format: str = '?#-###{{random_int}}{{random_letter}}', letters: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `string_format` | Plantilla con tokens para generar texto formateado. |
| `letters` | Población de caracteres alfabéticos. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pystrFormat()
print(type(value).__name__, value)
```

<a id="faker-pystruct"></a>

## `pystruct`


Devuelve una tupla de tres elementos con una lista generada y dos diccionarios. `count` controla las estructuras producidas; no es un único diccionario plano.

Contrato tipado de Orionis:

```text
def pystruct(count: int=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> tuple[list, dict, dict]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pystruct(count: int = 10, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Tuple[List, Dict, Dict]
```

| Parámetro | Propósito |
| --- | --- |
| `count` | Cantidad de elementos o estructuras que produce el proveedor. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pystruct()
print(type(value).__name__, value)
```

<a id="faker-pytimezone"></a>

## `pytimezone`


Genera un objeto de zona horaria que implementa `datetime.tzinfo` mediante el proveedor de zonas del backend. No devuelve una fecha ni cambia `app.timezone`; los argumentos reenviados pertenecen a ese proveedor.

Contrato tipado de Orionis:

```text
def pytimezone(*args: Any, **kwargs: Any) -> datetime.tzinfo | None
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pytimezone(*args: Any, **kwargs: Any) -> datetime.tzinfo | None
```

| Parámetro | Propósito |
| --- | --- |
| `args` | Argumentos posicionales de los tipos Python generados. |
| `kwargs` | Argumentos keyword de los tipos Python generados. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pytimezone()
print(type(value).__name__, value)
```

<a id="faker-pytuple"></a>

## `pytuple`


Genera una tupla con tipos de valores y cantidad de elementos configurables. El contenedor es inmutable, aunque sus valores anidados pueden ser mutables.

Contrato tipado de Orionis:

```text
def pytuple(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> tuple[Any, ...]
```

Firma real para `en_US` (Faker 40.69.0):

```text
fake.pytuple(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Tuple[Any, ...]
```

| Parámetro | Propósito |
| --- | --- |
| `nb_elements` | Cantidad de elementos a generar. |
| `variable_nb_elements` | Permite variar la cantidad alrededor del objetivo. |
| `value_types` | Tipos Python de los valores generados. |
| `allowed_types` | Tipos Python que puede elegir el contenedor. |

Disponibilidad comprobada: 111 locales en Faker 40.69.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pytuple()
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
