---
title: "Faker: proveedores A–D"
description: "Firmas, parámetros, locales y ejemplos de los proveedores A-D."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Esta referencia cubre **172 nombres públicos** del tramo A-D. Para Orionis **1.16.0**, el catálogo completo contiene **675 métodos de proveedor tipados** (**694 declaraciones con overloads**), **7 helpers del backend expuestos dinámicamente** y **6 proveedores adicionales disponibles solo en runtime**. La disponibilidad y los valores predeterminados concretos se comprobaron con **Faker 40.69.0 y sus 111 locales**. El archivo de tipos de Orionis se derivó originalmente de Faker 40.43.0: por eso se muestran por separado el contrato tipado y la firma instalada, sin asumir que siempre coinciden.

En una factory existente, usa `self.fake`; en un servicio, usa un generador `Fake` propio como el [preview del proyecto actual](/es/faker#generar-datos-desde-un-servicio-y-controlador-actuales). Los ejemplos de cada entrada usan `SampleFactory` solo como alias del fixture de comprobación. Conserva el locale explícito de la entrada y elige proveedores disponibles en tu backend instalado. No necesitas crear ese modelo, ejecutar migraciones ni instalar otra versión para usar Faker en tu aplicación.

## Índice del catálogo

[A-D](/es/faker/reference/a-d) · [E-H](/es/faker/reference/e-h) · [I-L](/es/faker/reference/i-l) · [M-P](/es/faker/reference/m-p) · [Q-T](/es/faker/reference/q-t) · [U-Z](/es/faker/reference/u-z)

<a id="faker-aadhaarid"></a>

## `aadhaarId`

`aadhaarId` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def aadhaarId() -> str
```

Firma real para `en_IN`:

```text
fake.aadhaarId() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.aadhaarId()
print(type(value).__name__, value)
```

<a id="faker-aba"></a>

## `aba`

`aba` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def aba() -> str
```

Firma real para `en_US`:

```text
fake.aba() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.aba()
print(type(value).__name__, value)
```

<a id="faker-academicprefix"></a>

## `academicPrefix`

`academicPrefix` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def academicPrefix() -> str
```

Firma real para `de_AT`:

```text
fake.academicPrefix() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `de_AT`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.academicPrefix()
print(type(value).__name__, value)
```

<a id="faker-academicsuffix"></a>

## `academicSuffix`

`academicSuffix` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def academicSuffix() -> str
```

Firma real para `de_AT`:

```text
fake.academicSuffix() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `de_AT`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.academicSuffix()
print(type(value).__name__, value)
```

<a id="faker-address"></a>

## `address`

`address` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def address() -> str
```

Firma real para `en_US`:

```text
fake.address() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.address()
print(type(value).__name__, value)
```

<a id="faker-addressdetail"></a>

## `addressDetail`

`addressDetail` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def addressDetail() -> str
```

Firma real para `ko_KR`:

```text
fake.addressDetail() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.addressDetail()
print(type(value).__name__, value)
```

<a id="faker-administrativeunit"></a>

## `administrativeUnit`

`administrativeUnit` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def administrativeUnit() -> str
```

Firma real para `en_US`:

```text
fake.administrativeUnit() -> str
```

Disponibilidad verificada: 105 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.administrativeUnit()
print(type(value).__name__, value)
```

<a id="faker-amphoe"></a>

## `amphoe`

`amphoe` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def amphoe() -> str
```

Firma real para `th_TH`:

```text
fake.amphoe() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.amphoe()
print(type(value).__name__, value)
```

<a id="faker-ampm"></a>

## `amPm`

`amPm` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def amPm() -> str
```

Firma real para `en_US`:

```text
fake.amPm() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.amPm()
print(type(value).__name__, value)
```

<a id="faker-androidplatformtoken"></a>

## `androidPlatformToken`

`androidPlatformToken` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def androidPlatformToken() -> str
```

Firma real para `en_US`:

```text
fake.androidPlatformToken() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.androidPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-apecode"></a>

## `apeCode`

`apeCode` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def apeCode(version: str | None=...) -> str
```

Firma real para `fr_CH`:

```text
fake.apeCode(version: str | None = 'naf-2003') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `version` | Versión del código APE; naf-2003 solicita el formato NAF 2003. |

Disponibilidad verificada: 2 locales. Locales de ejemplo: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.apeCode()
print(type(value).__name__, value)
```

<a id="faker-area2landlinenumber"></a>

## `area2LandlineNumber`

`area2LandlineNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def area2LandlineNumber() -> str
```

Firma real para `en_PH`:

```text
fake.area2LandlineNumber() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.area2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-areacode"></a>

## `areaCode`

`areaCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def areaCode() -> str
```

Firma real para `ar_AE`:

```text
fake.areaCode() -> str
```

Disponibilidad verificada: 10 locales. Locales de ejemplo: `ar_AE`, `ar_DZ`, `ar_JO`, `ar_PS`, `az_AZ`, `de_AT`, `en_AU`, `en_NZ`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.areaCode()
print(type(value).__name__, value)
```

<a id="faker-areacodewithoutseparator"></a>

## `areaCodeWithoutSeparator`

`areaCodeWithoutSeparator` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def areaCodeWithoutSeparator() -> str
```

Firma real para `fr_FR`:

```text
fake.areaCodeWithoutSeparator() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.areaCodeWithoutSeparator()
print(type(value).__name__, value)
```

<a id="faker-areacodewithseparator"></a>

## `areaCodeWithSeparator`

`areaCodeWithSeparator` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def areaCodeWithSeparator() -> str
```

Firma real para `fr_FR`:

```text
fake.areaCodeWithSeparator() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.areaCodeWithSeparator()
print(type(value).__name__, value)
```

<a id="faker-areaname"></a>

## `areaName`

`areaName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def areaName() -> str
```

Firma real para `bn_BD`:

```text
fake.areaName() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `bn_BD`, `en_BD`, `ja_JP`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.areaName()
print(type(value).__name__, value)
```

<a id="faker-asciicompanyemail"></a>

## `asciiCompanyEmail`

`asciiCompanyEmail` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def asciiCompanyEmail() -> str
```

Firma real para `en_US`:

```text
fake.asciiCompanyEmail() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiCompanyEmail()
print(type(value).__name__, value)
```

<a id="faker-asciiemail"></a>

## `asciiEmail`

`asciiEmail` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def asciiEmail() -> str
```

Firma real para `en_US`:

```text
fake.asciiEmail() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiEmail()
print(type(value).__name__, value)
```

<a id="faker-asciifreeemail"></a>

## `asciiFreeEmail`

`asciiFreeEmail` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def asciiFreeEmail() -> str
```

Firma real para `en_US`:

```text
fake.asciiFreeEmail() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiFreeEmail()
print(type(value).__name__, value)
```

<a id="faker-asciisafeemail"></a>

## `asciiSafeEmail`

`asciiSafeEmail` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def asciiSafeEmail() -> str
```

Firma real para `en_US`:

```text
fake.asciiSafeEmail() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiSafeEmail()
print(type(value).__name__, value)
```

<a id="faker-automobilelicenseplate"></a>

## `automobileLicensePlate`

`automobileLicensePlate` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def automobileLicensePlate() -> str
```

Firma real para `en_PH`:

```text
fake.automobileLicensePlate() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.automobileLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-autonomouscommunity"></a>

## `autonomousCommunity`

`autonomousCommunity` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def autonomousCommunity() -> str
```

Firma real para `es_ES`:

```text
fake.autonomousCommunity() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.autonomousCommunity()
print(type(value).__name__, value)
```

<a id="faker-bairro"></a>

## `bairro`

`bairro` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def bairro() -> str
```

Firma real para `pt_BR`:

```text
fake.bairro() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.bairro()
print(type(value).__name__, value)
```

<a id="faker-ban"></a>

## `ban`

`ban` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def ban() -> str
```

Firma real para `ja_JP`:

```text
fake.ban() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.ban()
print(type(value).__name__, value)
```

<a id="faker-bank"></a>

## `bank`

`bank` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def bank() -> str
```

Firma real para `en_US`:

```text
fake.bank() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bank()
print(type(value).__name__, value)
```

<a id="faker-bankcountry"></a>

## `bankCountry`

`bankCountry` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def bankCountry() -> str
```

Firma real para `en_US`:

```text
fake.bankCountry() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bankCountry()
print(type(value).__name__, value)
```

<a id="faker-basicphonenumber"></a>

## `basicPhoneNumber`

`basicPhoneNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def basicPhoneNumber() -> str
```

Firma real para `en_US`:

```text
fake.basicPhoneNumber() -> str
```

Disponibilidad verificada: 37 locales. Locales de ejemplo: `en_US`, `ar_AA`, `ar_BH`, `ar_EG`, `ar_SA`, `dk_DK`, `el_CY`, `en`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.basicPhoneNumber()
print(type(value).__name__, value)
```

<a id="faker-bayantelarea2landlinenumber"></a>

## `bayantelArea2LandlineNumber`

`bayantelArea2LandlineNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def bayantelArea2LandlineNumber() -> str
```

Firma real para `en_PH`:

```text
fake.bayantelArea2LandlineNumber() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.bayantelArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-bayantellandlineidentifier"></a>

## `bayantelLandlineIdentifier`

`bayantelLandlineIdentifier` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def bayantelLandlineIdentifier() -> str
```

Firma real para `en_PH`:

```text
fake.bayantelLandlineIdentifier() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.bayantelLandlineIdentifier()
print(type(value).__name__, value)
```

<a id="faker-bban"></a>

## `bban`

`bban` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def bban() -> str
```

Firma real para `en_US`:

```text
fake.bban() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bban()
print(type(value).__name__, value)
```

<a id="faker-bic"></a>

## `bic`

`bic` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def bic() -> str
```

Firma real para `ru_RU`:

```text
fake.bic() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.bic()
print(type(value).__name__, value)
```

<a id="faker-binary"></a>

## `binary`

`binary` genera valores y estructuras auxiliares de prueba; la forma de retorno depende del método.

Contrato tipado de Orionis:

```text
def binary(length: int=...) -> bytes
```

Firma real para `en_US`:

```text
fake.binary(length: int = 1048576) -> bytes
```

| Parámetro | Propósito |
| --- | --- |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.binary(length=16)
print(type(value).__name__, value)
```

<a id="faker-birthnumber"></a>

## `birthNumber`

`birthNumber` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def birthNumber() -> str
```

Firma real para `cs_CZ`:

```text
fake.birthNumber() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `cs_CZ`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.birthNumber()
print(type(value).__name__, value)
```

<a id="faker-boolean"></a>

## `boolean`

Booleano con porcentaje `chance_of_getting_true` de obtener True.

Contrato tipado de Orionis:

```text
def boolean(chance_of_getting_true: int=...) -> bool
```

Firma real para `en_US`:

```text
fake.boolean(chance_of_getting_true: int = 50) -> bool
```

| Parámetro | Propósito |
| --- | --- |
| `chance_of_getting_true` | Porcentaje de True (0 a 100). |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.boolean()
print(type(value).__name__, value)
```

<a id="faker-borough"></a>

## `borough`

`borough` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def borough() -> str
```

Firma real para `ko_KR`:

```text
fake.borough() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.borough()
print(type(value).__name__, value)
```

<a id="faker-bothify"></a>

## `bothify`

Sustituye marcadores numéricos y alfabéticos de una plantilla. Útil para referencias como SKU; `#` genera dígitos y `?` letras de `letters`.

Contrato tipado de Orionis:

```text
def bothify(text: str=..., letters: str=...) -> str
```

Firma real para `en_US`:

```text
fake.bothify(text: str = '## ??', letters: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `text` | Plantilla o texto que procesará el proveedor. |
| `letters` | Población de caracteres alfabéticos. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bothify()
print(type(value).__name__, value)
```

<a id="faker-brandsuffix"></a>

## `brandSuffix`

`brandSuffix` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def brandSuffix() -> str
```

Firma real para `ko_KR`:

```text
fake.brandSuffix() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.brandSuffix()
print(type(value).__name__, value)
```

<a id="faker-bs"></a>

## `bs`

`bs` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def bs() -> str
```

Firma real para `en_US`:

```text
fake.bs() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bs()
print(type(value).__name__, value)
```

<a id="faker-buildingdong"></a>

## `buildingDong`

`buildingDong` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingDong() -> str
```

Firma real para `ko_KR`:

```text
fake.buildingDong() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingDong()
print(type(value).__name__, value)
```

<a id="faker-buildingname"></a>

## `buildingName`

`buildingName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingName() -> str
```

Firma real para `bn_BD`:

```text
fake.buildingName() -> str
```

Disponibilidad verificada: 7 locales. Locales de ejemplo: `bn_BD`, `en_BD`, `en_PH`, `fil_PH`, `ja_JP`, `ko_KR`, `tl_PH`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.buildingName()
print(type(value).__name__, value)
```

<a id="faker-buildingnamesuffix"></a>

## `buildingNameSuffix`

`buildingNameSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingNameSuffix() -> str
```

Firma real para `en_PH`:

```text
fake.buildingNameSuffix() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.buildingNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-buildingnumber"></a>

## `buildingNumber`

`buildingNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingNumber() -> str
```

Firma real para `en_US`:

```text
fake.buildingNumber() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.buildingNumber()
print(type(value).__name__, value)
```

<a id="faker-buildingnumbersegregated"></a>

## `buildingNumberSegregated`

`buildingNumberSegregated` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingNumberSegregated() -> str
```

Firma real para `ko_KR`:

```text
fake.buildingNumberSegregated() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingNumberSegregated()
print(type(value).__name__, value)
```

<a id="faker-buildingnumberunderground"></a>

## `buildingNumberUnderground`

`buildingNumberUnderground` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingNumberUnderground() -> str
```

Firma real para `ko_KR`:

```text
fake.buildingNumberUnderground() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingNumberUnderground()
print(type(value).__name__, value)
```

<a id="faker-buildingprefix"></a>

## `buildingPrefix`

`buildingPrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingPrefix() -> str
```

Firma real para `en_MS`:

```text
fake.buildingPrefix() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `en_MS`, `ne_NP`.

```python
fake = SampleFactory(locale="en_MS", seed=7).fake
value = fake.buildingPrefix()
print(type(value).__name__, value)
```

<a id="faker-buildingsuffix"></a>

## `buildingSuffix`

`buildingSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingSuffix() -> str
```

Firma real para `ko_KR`:

```text
fake.buildingSuffix() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingSuffix()
print(type(value).__name__, value)
```

<a id="faker-buildingunitnumber"></a>

## `buildingUnitNumber`

`buildingUnitNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def buildingUnitNumber() -> str
```

Firma real para `en_PH`:

```text
fake.buildingUnitNumber() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.buildingUnitNumber()
print(type(value).__name__, value)
```

<a id="faker-businessesinn"></a>

## `businessesInn`

`businessesInn` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def businessesInn() -> str
```

Firma real para `ru_RU`:

```text
fake.businessesInn() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.businessesInn()
print(type(value).__name__, value)
```

<a id="faker-businessesogrn"></a>

## `businessesOgrn`

`businessesOgrn` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def businessesOgrn() -> str
```

Firma real para `ru_RU`:

```text
fake.businessesOgrn() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.businessesOgrn()
print(type(value).__name__, value)
```

<a id="faker-canton"></a>

## `canton`

`canton` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def canton() -> tuple[str, str]
```

Firma real para `de_CH`:

```text
fake.canton() -> Tuple[str, str]
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de_CH`, `fr_CH`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.canton()
print(type(value).__name__, value)
```

<a id="faker-cantoncode"></a>

## `cantonCode`

`cantonCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cantonCode() -> str
```

Firma real para `de_CH`:

```text
fake.cantonCode() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de_CH`, `fr_CH`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.cantonCode()
print(type(value).__name__, value)
```

<a id="faker-cantonname"></a>

## `cantonName`

`cantonName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cantonName() -> str
```

Firma real para `de_CH`:

```text
fake.cantonName() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de_CH`, `fr_CH`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.cantonName()
print(type(value).__name__, value)
```

<a id="faker-catchphrase"></a>

## `catchPhrase`

`catchPhrase` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def catchPhrase() -> str
```

Firma real para `en_US`:

```text
fake.catchPhrase() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.catchPhrase()
print(type(value).__name__, value)
```

<a id="faker-catchphraseattribute"></a>

## `catchPhraseAttribute`

`catchPhraseAttribute` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def catchPhraseAttribute() -> str
```

Firma real para `ar_DZ`:

```text
fake.catchPhraseAttribute() -> str
```

Disponibilidad verificada: 5 locales. Locales de ejemplo: `ar_DZ`, `fr_CH`, `fr_DZ`, `fr_FR`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.catchPhraseAttribute()
print(type(value).__name__, value)
```

<a id="faker-catchphrasenoun"></a>

## `catchPhraseNoun`

`catchPhraseNoun` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def catchPhraseNoun() -> str
```

Firma real para `ar_DZ`:

```text
fake.catchPhraseNoun() -> str
```

Disponibilidad verificada: 5 locales. Locales de ejemplo: `ar_DZ`, `fr_CH`, `fr_DZ`, `fr_FR`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.catchPhraseNoun()
print(type(value).__name__, value)
```

<a id="faker-catchphraseverb"></a>

## `catchPhraseVerb`

`catchPhraseVerb` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def catchPhraseVerb() -> str
```

Firma real para `ar_DZ`:

```text
fake.catchPhraseVerb() -> str
```

Disponibilidad verificada: 5 locales. Locales de ejemplo: `ar_DZ`, `fr_CH`, `fr_DZ`, `fr_FR`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.catchPhraseVerb()
print(type(value).__name__, value)
```

<a id="faker-cedula"></a>

## `cedula`

Genera el texto de una cédula venezolana para un fixture `es_VE`. `cedula_type="V"` selecciona una cédula venezolana y `"E"` una de extranjero; `None` elige entre ambas. Otro valor produce `ValueError`. El resultado es texto con formato, no una identidad verificada.

Proveedor disponible solo en runtime en el snapshot verificado de Faker 40.69.0; `_ProviderMethods` de Orionis 1.16.0 no declara este nombre. Un backend anterior puede producir `AttributeError`.

Firma real para `es_VE`:

```text
fake.cedula(cedula_type: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `cedula_type` | `"V"`, `"E"` o `None`; otros valores producen `ValueError`. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_VE`.

```python
fake = SampleFactory(locale="es_VE", seed=7).fake
value = fake.cedula(cedula_type="V")
print(type(value).__name__, value)
```

<a id="faker-cellphoneblock"></a>

## `cellphoneBlock`

`cellphoneBlock` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def cellphoneBlock() -> str
```

Firma real para `es_CL`:

```text
fake.cellphoneBlock() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.cellphoneBlock()
print(type(value).__name__, value)
```

<a id="faker-cellphonenumber"></a>

## `cellphoneNumber`

`cellphoneNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def cellphoneNumber() -> str
```

Firma real para `ar_AE`:

```text
fake.cellphoneNumber() -> str
```

Disponibilidad verificada: 10 locales. Locales de ejemplo: `ar_AE`, `ar_DZ`, `ar_JO`, `ar_PS`, `az_AZ`, `de_AT`, `de_CH`, `en_GB`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.cellphoneNumber()
print(type(value).__name__, value)
```

<a id="faker-cellphoneprovidercode"></a>

## `cellphoneProviderCode`

`cellphoneProviderCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def cellphoneProviderCode() -> str
```

Firma real para `ar_AE`:

```text
fake.cellphoneProviderCode() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ar_AE`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.cellphoneProviderCode()
print(type(value).__name__, value)
```

<a id="faker-century"></a>

## `century`

`century` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def century() -> str
```

Firma real para `en_US`:

```text
fake.century() -> str
```

`th`, `th_TH`:

```text
fake.century(thai_digit: bool = False, buddhist_era: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `thai_digit` | Usa dígitos tailandeses en la representación del proveedor. |
| `buddhist_era` | Usa la era budista para la representación de fecha del proveedor tailandés. |

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` y 102 más:

```text
fake.century() -> str
```

`th`, `th_TH`:

```text
fake.century(thai_digit: bool = False, buddhist_era: bool = True) -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.century()
print(type(value).__name__, value)
```

<a id="faker-checkingaccount"></a>

## `checkingAccount`

`checkingAccount` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def checkingAccount() -> str
```

Firma real para `ru_RU`:

```text
fake.checkingAccount() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.checkingAccount()
print(type(value).__name__, value)
```

<a id="faker-chome"></a>

## `chome`

`chome` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def chome() -> str
```

Firma real para `ja_JP`:

```text
fake.chome() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.chome()
print(type(value).__name__, value)
```

<a id="faker-chrome"></a>

## `chrome`

`chrome` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def chrome(version_from: int=..., version_to: int=..., build_from: int=..., build_to: int=...) -> str
```

Firma real para `en_US`:

```text
fake.chrome(version_from: int = 13, version_to: int = 63, build_from: int = 800, build_to: int = 899) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `version_from` | Versión inicial del navegador Chrome simulado. |
| `version_to` | Versión final del navegador Chrome simulado. |
| `build_from` | Límite inferior del número de build de Chrome simulado. |
| `build_to` | Límite superior del número de build de Chrome simulado. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.chrome()
print(type(value).__name__, value)
```

<a id="faker-cie"></a>

## `cie`

`cie` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def cie() -> str
```

Firma real para `it_IT`:

```text
fake.cie() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `it_IT`.

```python
fake = SampleFactory(locale="it_IT", seed=7).fake
value = fake.cie()
print(type(value).__name__, value)
```

<a id="faker-cif"></a>

## `cif`

`cif` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def cif() -> str
```

Firma real para `es_ES`:

```text
fake.cif() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.cif()
print(type(value).__name__, value)
```

<a id="faker-cin"></a>

## `cin`

`cin` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def cin() -> str
```

Firma real para `pt_BR`:

```text
fake.cin() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.cin()
print(type(value).__name__, value)
```

<a id="faker-city"></a>

## `city`

`city` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def city() -> str
```

Firma real para `en_US`:

```text
fake.city() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.city()
print(type(value).__name__, value)
```

<a id="faker-cityadjective"></a>

## `cityAdjective`

`cityAdjective` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityAdjective() -> str
```

Firma real para `es_MX`:

```text
fake.cityAdjective() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.cityAdjective()
print(type(value).__name__, value)
```

<a id="faker-cityname"></a>

## `cityName`

`cityName` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def cityName() -> str
```

Firma real para `bn_BD`:

```text
fake.cityName() -> str
```

Disponibilidad verificada: 30 locales. Locales de ejemplo: `bn_BD`, `cs_CZ`, `da_DK`, `de`, `de_AT`, `de_CH`, `de_DE`, `en_IN`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.cityName()
print(type(value).__name__, value)
```

<a id="faker-citynamesuffix"></a>

## `cityNameSuffix`

`cityNameSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityNameSuffix() -> str
```

Firma real para `zh_TW`:

```text
fake.cityNameSuffix() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `zh_TW`, `zu_ZA`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.cityNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-citypart"></a>

## `cityPart`

`cityPart` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityPart() -> str
```

Firma real para `hu_HU`:

```text
fake.cityPart() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `hu_HU`.

```python
fake = SampleFactory(locale="hu_HU", seed=7).fake
value = fake.cityPart()
print(type(value).__name__, value)
```

<a id="faker-cityprefix"></a>

## `cityPrefix`

`cityPrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityPrefix() -> str
```

Firma real para `en_US`:

```text
fake.cityPrefix() -> str
```

Disponibilidad verificada: 64 locales. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cityPrefix()
print(type(value).__name__, value)
```

<a id="faker-cityprefixabbr"></a>

## `cityPrefixAbbr`

`cityPrefixAbbr` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityPrefixAbbr() -> str
```

Firma real para `en_MS`:

```text
fake.cityPrefixAbbr() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `en_MS`.

```python
fake = SampleFactory(locale="en_MS", seed=7).fake
value = fake.cityPrefixAbbr()
print(type(value).__name__, value)
```

<a id="faker-citystate"></a>

## `cityState`

`cityState` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityState() -> str
```

Firma real para `en_MS`:

```text
fake.cityState() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `en_MS`.

```python
fake = SampleFactory(locale="en_MS", seed=7).fake
value = fake.cityState()
print(type(value).__name__, value)
```

<a id="faker-citysuffix"></a>

## `citySuffix`

`citySuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def citySuffix() -> str
```

Firma real para `en_US`:

```text
fake.citySuffix() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.citySuffix()
print(type(value).__name__, value)
```

<a id="faker-citywithpostcode"></a>

## `cityWithPostcode`

`cityWithPostcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def cityWithPostcode() -> str
```

Firma real para `cs_CZ`:

```text
fake.cityWithPostcode() -> str
```

Disponibilidad verificada: 6 locales. Locales de ejemplo: `cs_CZ`, `de`, `de_AT`, `de_DE`, `ro_RO`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.cityWithPostcode()
print(type(value).__name__, value)
```

<a id="faker-civilstatus"></a>

## `civilStatus`

`civilStatus` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def civilStatus() -> tuple[str, str]
```

Firma real para `de_DE`:

```text
fake.civilStatus() -> Tuple[str, str]
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.civilStatus()
print(type(value).__name__, value)
```

<a id="faker-civilstatuscode"></a>

## `civilStatusCode`

`civilStatusCode` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def civilStatusCode() -> str
```

Firma real para `de_DE`:

```text
fake.civilStatusCode() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.civilStatusCode()
print(type(value).__name__, value)
```

<a id="faker-civilstatusname"></a>

## `civilStatusName`

`civilStatusName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def civilStatusName() -> str
```

Firma real para `de_DE`:

```text
fake.civilStatusName() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.civilStatusName()
print(type(value).__name__, value)
```

<a id="faker-clabe"></a>

## `clabe`

`clabe` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def clabe(bank_code: int | None=...) -> str
```

Firma real para `es_MX`:

```text
fake.clabe(bank_code: int | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `bank_code` | Código bancario utilizado al generar CLABE. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.clabe()
print(type(value).__name__, value)
```

<a id="faker-classificationnumber"></a>

## `classificationNumber`

`classificationNumber` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def classificationNumber() -> str
```

Firma real para `ja_JP`:

```text
fake.classificationNumber() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.classificationNumber()
print(type(value).__name__, value)
```

<a id="faker-cnpj"></a>

## `cnpj`

`cnpj` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def cnpj(use_alphanumeric: bool=...) -> str
```

Firma real para `pt_BR`:

```text
fake.cnpj(use_alphanumeric: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `use_alphanumeric` | Permite el formato alfanumérico del identificador empresarial brasileño. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.cnpj()
print(type(value).__name__, value)
```

<a id="faker-color"></a>

## `color`

`color` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def color(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=..., color_format: str=...) -> str
```

Firma real para `en_US`:

```text
fake.color(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None, color_format: str = 'hex') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `hue` | Matiz o familia de color admitida por el proveedor. |
| `luminosity` | Categoría de luminosidad del color. |
| `color_format` | Representación del color (según proveedor). |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.color()
print(type(value).__name__, value)
```

<a id="faker-colorhsl"></a>

## `colorHsl`

`colorHsl` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def colorHsl(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[int, int, int]
```

Firma real para `en_US`:

```text
fake.colorHsl(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[int, int, int]
```

| Parámetro | Propósito |
| --- | --- |
| `hue` | Matiz o familia de color admitida por el proveedor. |
| `luminosity` | Categoría de luminosidad del color. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorHsl()
print(type(value).__name__, value)
```

<a id="faker-colorhsv"></a>

## `colorHsv`

`colorHsv` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def colorHsv(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[int, int, int]
```

Firma real para `en_US`:

```text
fake.colorHsv(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[int, int, int]
```

| Parámetro | Propósito |
| --- | --- |
| `hue` | Matiz o familia de color admitida por el proveedor. |
| `luminosity` | Categoría de luminosidad del color. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorHsv()
print(type(value).__name__, value)
```

<a id="faker-colorname"></a>

## `colorName`

`colorName` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def colorName() -> str
```

Firma real para `en_US`:

```text
fake.colorName() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorName()
print(type(value).__name__, value)
```

<a id="faker-colorrgb"></a>

## `colorRgb`

`colorRgb` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def colorRgb(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[int, int, int]
```

Firma real para `en_US`:

```text
fake.colorRgb(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[int, int, int]
```

| Parámetro | Propósito |
| --- | --- |
| `hue` | Matiz o familia de color admitida por el proveedor. |
| `luminosity` | Categoría de luminosidad del color. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorRgb()
print(type(value).__name__, value)
```

<a id="faker-colorrgbfloat"></a>

## `colorRgbFloat`

`colorRgbFloat` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def colorRgbFloat(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[float, float, float]
```

Firma real para `en_US`:

```text
fake.colorRgbFloat(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[float, float, float]
```

| Parámetro | Propósito |
| --- | --- |
| `hue` | Matiz o familia de color admitida por el proveedor. |
| `luminosity` | Categoría de luminosidad del color. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorRgbFloat()
print(type(value).__name__, value)
```

<a id="faker-commonstreetname"></a>

## `commonStreetName`

`commonStreetName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def commonStreetName() -> str
```

Firma real para `es_CL`:

```text
fake.commonStreetName() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.commonStreetName()
print(type(value).__name__, value)
```

<a id="faker-commune"></a>

## `commune`

`commune` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def commune() -> str
```

Firma real para `es_CL`:

```text
fake.commune() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `es_CL`, `vi_VN`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.commune()
print(type(value).__name__, value)
```

<a id="faker-communeandregion"></a>

## `communeAndRegion`

`communeAndRegion` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def communeAndRegion() -> str
```

Firma real para `es_CL`:

```text
fake.communeAndRegion() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.communeAndRegion()
print(type(value).__name__, value)
```

<a id="faker-communecode"></a>

## `communeCode`

`communeCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def communeCode() -> str
```

Firma real para `es_CL`:

```text
fake.communeCode() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.communeCode()
print(type(value).__name__, value)
```

<a id="faker-communename"></a>

## `communeName`

`communeName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def communeName() -> str
```

Firma real para `vi_VN`:

```text
fake.communeName() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.communeName()
print(type(value).__name__, value)
```

<a id="faker-communeprefix"></a>

## `communePrefix`

`communePrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def communePrefix() -> Any
```

Firma real para `vi_VN`:

```text
fake.communePrefix()
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.communePrefix()
print(type(value).__name__, value)
```

<a id="faker-company"></a>

## `company`

`company` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def company() -> str
```

Firma real para `en_US`:

```text
fake.company() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.company()
print(type(value).__name__, value)
```

<a id="faker-companybusinessid"></a>

## `companyBusinessId`

`companyBusinessId` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyBusinessId() -> str
```

Firma real para `fi_FI`:

```text
fake.companyBusinessId() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fi_FI`.

```python
fake = SampleFactory(locale="fi_FI", seed=7).fake
value = fake.companyBusinessId()
print(type(value).__name__, value)
```

<a id="faker-companycategory"></a>

## `companyCategory`

`companyCategory` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyCategory() -> str
```

Firma real para `ja_JP`:

```text
fake.companyCategory() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.companyCategory()
print(type(value).__name__, value)
```

<a id="faker-companycuit"></a>

## `companyCuit`

Genera un CUIT argentino de empresa con dígito verificador para un fixture `es_AR`. Es un formato de ejemplo, no una constancia de inscripción tributaria ni un identificador real garantizado como libre.

Proveedor disponible solo en runtime en el snapshot verificado de Faker 40.69.0; `_ProviderMethods` de Orionis 1.16.0 no declara este nombre. Un backend anterior puede producir `AttributeError`.

Firma real para `es_AR`:

```text
fake.companyCuit() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.companyCuit()
print(type(value).__name__, value)
```

<a id="faker-companyemail"></a>

## `companyEmail`

`companyEmail` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def companyEmail() -> str
```

Firma real para `en_US`:

```text
fake.companyEmail() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.companyEmail()
print(type(value).__name__, value)
```

<a id="faker-companyid"></a>

## `companyId`

`companyId` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyId(use_alphanumeric: bool=...) -> str
```

Firma real para `pt_BR`:

```text
fake.companyId(use_alphanumeric: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `use_alphanumeric` | Permite el formato alfanumérico del identificador empresarial brasileño. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.companyId()
print(type(value).__name__, value)
```

<a id="faker-companylimitedprefix"></a>

## `companyLimitedPrefix`

`companyLimitedPrefix` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyLimitedPrefix() -> str
```

Firma real para `th_TH`:

```text
fake.companyLimitedPrefix() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.companyLimitedPrefix()
print(type(value).__name__, value)
```

<a id="faker-companylimitedsuffix"></a>

## `companyLimitedSuffix`

`companyLimitedSuffix` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyLimitedSuffix() -> str
```

Firma real para `th_TH`:

```text
fake.companyLimitedSuffix() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.companyLimitedSuffix()
print(type(value).__name__, value)
```

<a id="faker-companynameword"></a>

## `companyNameWord`

`companyNameWord` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyNameWord() -> str
```

Firma real para `ko_KR`:

```text
fake.companyNameWord() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.companyNameWord()
print(type(value).__name__, value)
```

<a id="faker-companyprefix"></a>

## `companyPrefix`

`companyPrefix` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyPrefix() -> str
```

Firma real para `es_ES`:

```text
fake.companyPrefix() -> str
```

Disponibilidad verificada: 13 locales. Locales de ejemplo: `es_ES`, `es`, `es_CL`, `es_MX`, `id_ID`, `ja_JP`, `nl_NL`, `pl_PL`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.companyPrefix()
print(type(value).__name__, value)
```

<a id="faker-companyrut"></a>

## `companyRut`

`companyRut` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def companyRut() -> str
```

Firma real para `es_CL`:

```text
fake.companyRut() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.companyRut()
print(type(value).__name__, value)
```

<a id="faker-companysuffix"></a>

## `companySuffix`

`companySuffix` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companySuffix() -> str
```

Firma real para `en_US`:

```text
fake.companySuffix() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.companySuffix()
print(type(value).__name__, value)
```

<a id="faker-companytype"></a>

## `companyType`

`companyType` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyType() -> str
```

Firma real para `es_ES`:

```text
fake.companyType() -> str
```

Disponibilidad verificada: 5 locales. Locales de ejemplo: `es_ES`, `en_PH`, `es`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.companyType()
print(type(value).__name__, value)
```

<a id="faker-companyvat"></a>

## `companyVat`

`companyVat` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def companyVat() -> str
```

Firma real para `fi_FI`:

```text
fake.companyVat() -> str
```

`fr_CH`, `fr_FR`:

```text
fake.companyVat(siren: str = '') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `siren` | SIREN incorporado al registro mercantil RCS. |

Variantes reales por locale:

`fi_FI`, `it_IT`, `pl_PL`:

```text
fake.companyVat() -> str
```

`fr_CH`, `fr_FR`:

```text
fake.companyVat(siren: str = '') -> str
```

Disponibilidad verificada: 5 locales. Locales de ejemplo: `fi_FI`, `fr_CH`, `fr_FR`, `it_IT`, `pl_PL`.

```python
fake = SampleFactory(locale="fi_FI", seed=7).fake
value = fake.companyVat()
print(type(value).__name__, value)
```

<a id="faker-concelho"></a>

## `concelho`

`concelho` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def concelho() -> str
```

Firma real para `pt_PT`:

```text
fake.concelho() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.concelho()
print(type(value).__name__, value)
```

<a id="faker-coordinate"></a>

## `coordinate`

`coordinate` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def coordinate(center: float | None=..., radius: float | int=...) -> Decimal
```

Firma real para `en_US`:

```text
fake.coordinate(center: float | None = None, radius: float | int = 0.001) -> decimal.Decimal
```

| Parámetro | Propósito |
| --- | --- |
| `center` | Coordenada central alrededor de la que se genera el valor. |
| `radius` | Distancia máxima respecto a center de la coordenada simulada. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.coordinate()
print(type(value).__name__, value)
```

<a id="faker-correspondentaccount"></a>

## `correspondentAccount`

`correspondentAccount` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def correspondentAccount() -> str
```

Firma real para `ru_RU`:

```text
fake.correspondentAccount() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.correspondentAccount()
print(type(value).__name__, value)
```

<a id="faker-country"></a>

## `country`

`country` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def country() -> str
```

Firma real para `en_US`:

```text
fake.country() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.country()
print(type(value).__name__, value)
```

<a id="faker-countrycallingcode"></a>

## `countryCallingCode`

`countryCallingCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def countryCallingCode() -> str
```

Firma real para `en_US`:

```text
fake.countryCallingCode() -> str
```

Disponibilidad verificada: 108 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.countryCallingCode()
print(type(value).__name__, value)
```

<a id="faker-countrycode"></a>

## `countryCode`

`countryCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def countryCode(representation: str=...) -> str
```

Firma real para `en_US`:

```text
fake.countryCode(representation: str = 'alpha-2') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `representation` | Representación del código de país admitida por el proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.countryCode()
print(type(value).__name__, value)
```

<a id="faker-county"></a>

## `county`

`county` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def county() -> str
```

Firma real para `en_GB`:

```text
fake.county() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_GB`, `en_IE`, `hu_HU`.

```python
fake = SampleFactory(locale="en_GB", seed=7).fake
value = fake.county()
print(type(value).__name__, value)
```

<a id="faker-cpf"></a>

## `cpf`

`cpf` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def cpf() -> str
```

Firma real para `pt_BR`:

```text
fake.cpf() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.cpf()
print(type(value).__name__, value)
```

<a id="faker-creditcardexpire"></a>

## `creditCardExpire`

`creditCardExpire` genera formatos ficticios de tarjeta; no genera medios de pago utilizables.

Contrato tipado de Orionis:

```text
def creditCardExpire(start: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., date_format: str=...) -> str
```

Firma real para `en_US`:

```text
fake.creditCardExpire(start: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'now', end: datetime.date | datetime.datetime | datetime.timedelta | str | int = '+10y', date_format: str = '%m/%y') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `start` | Límite inicial de la fecha de vencimiento. |
| `end` | Límite final de la fecha de vencimiento. |
| `date_format` | Formato strftime del texto de fecha. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardExpire()
print(type(value).__name__, value)
```

<a id="faker-creditcardfull"></a>

## `creditCardFull`

`creditCardFull` genera formatos ficticios de tarjeta; no genera medios de pago utilizables.

Contrato tipado de Orionis:

```text
def creditCardFull(card_type: CardType | None=...) -> str
```

Firma real para `en_US`:

```text
fake.creditCardFull(card_type: ~CardType | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `card_type` | Categoría de tarjeta admitida por el proveedor nativo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardFull()
print(type(value).__name__, value)
```

<a id="faker-creditcardnumber"></a>

## `creditCardNumber`

`creditCardNumber` genera formatos ficticios de tarjeta; no genera medios de pago utilizables.

Contrato tipado de Orionis:

```text
def creditCardNumber(card_type: CardType | None=...) -> str
```

Firma real para `en_US`:

```text
fake.creditCardNumber(card_type: ~CardType | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `card_type` | Categoría de tarjeta admitida por el proveedor nativo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardNumber()
print(type(value).__name__, value)
```

<a id="faker-creditcardprovider"></a>

## `creditCardProvider`

`creditCardProvider` genera formatos ficticios de tarjeta; no genera medios de pago utilizables.

Contrato tipado de Orionis:

```text
def creditCardProvider(card_type: CardType | None=...) -> str
```

Firma real para `en_US`:

```text
fake.creditCardProvider(card_type: ~CardType | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `card_type` | Categoría de tarjeta admitida por el proveedor nativo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardProvider()
print(type(value).__name__, value)
```

<a id="faker-creditcardsecuritycode"></a>

## `creditCardSecurityCode`

`creditCardSecurityCode` genera formatos ficticios de tarjeta; no genera medios de pago utilizables.

Contrato tipado de Orionis:

```text
def creditCardSecurityCode(card_type: CardType | None=...) -> str
```

Firma real para `en_US`:

```text
fake.creditCardSecurityCode(card_type: ~CardType | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `card_type` | Categoría de tarjeta admitida por el proveedor nativo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardSecurityCode()
print(type(value).__name__, value)
```

<a id="faker-cryptocurrency"></a>

## `cryptocurrency`

`cryptocurrency` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def cryptocurrency() -> tuple[str, str]
```

Firma real para `en_US`:

```text
fake.cryptocurrency() -> Tuple[str, str]
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cryptocurrency()
print(type(value).__name__, value)
```

<a id="faker-cryptocurrencycode"></a>

## `cryptocurrencyCode`

`cryptocurrencyCode` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def cryptocurrencyCode() -> str
```

Firma real para `en_US`:

```text
fake.cryptocurrencyCode() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cryptocurrencyCode()
print(type(value).__name__, value)
```

<a id="faker-cryptocurrencyname"></a>

## `cryptocurrencyName`

`cryptocurrencyName` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def cryptocurrencyName() -> str
```

Firma real para `en_US`:

```text
fake.cryptocurrencyName() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cryptocurrencyName()
print(type(value).__name__, value)
```

<a id="faker-csv"></a>

## `csv`

Devuelve CSV en una cadena. data_columns usa tokens del parser nativo; num_rows controla las filas.

Contrato tipado de Orionis:

```text
def csv(header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=...) -> str
```

Firma real para `en_US`:

```text
fake.csv(header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `header` | Encabezados de columnas o None para omitirlos. |
| `data_columns` | Definición de estructura, columnas o tokens generadores. |
| `num_rows` | Cantidad de filas de datos serializados. |
| `include_row_ids` | Añade identificador secuencial de fila. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.csv(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-cuil"></a>

## `cuil`

Genera un CUIL argentino de persona con prefijo y dígito verificador. Úsalo en fixtures de formato `es_AR`; no identifica a un trabajador verificado.

Proveedor disponible solo en runtime en el snapshot verificado de Faker 40.69.0; `_ProviderMethods` de Orionis 1.16.0 no declara este nombre. Un backend anterior puede producir `AttributeError`.

Firma real para `es_AR`:

```text
fake.cuil() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.cuil()
print(type(value).__name__, value)
```

<a id="faker-cuit"></a>

## `cuit`

Genera un CUIT argentino de persona o empresa en `es_AR`. El proveedor selecciona entre los generadores de CUIL personal y CUIT de empresa. Produce texto de prueba, no una identidad tributaria operativa.

Proveedor disponible solo en runtime en el snapshot verificado de Faker 40.69.0; `_ProviderMethods` de Orionis 1.16.0 no declara este nombre. Un backend anterior puede producir `AttributeError`.

Firma real para `es_AR`:

```text
fake.cuit() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.cuit()
print(type(value).__name__, value)
```

<a id="faker-curp"></a>

## `curp`

`curp` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def curp() -> str
```

Firma real para `es_MX`:

```text
fake.curp() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.curp()
print(type(value).__name__, value)
```

<a id="faker-currency"></a>

## `currency`

`currency` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def currency() -> tuple[str, str]
```

Firma real para `en_US`:

```text
fake.currency() -> Tuple[str, str]
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currency()
print(type(value).__name__, value)
```

<a id="faker-currencycode"></a>

## `currencyCode`

`currencyCode` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def currencyCode() -> str
```

Firma real para `en_US`:

```text
fake.currencyCode() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currencyCode()
print(type(value).__name__, value)
```

<a id="faker-currencyname"></a>

## `currencyName`

`currencyName` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def currencyName() -> str
```

Firma real para `en_US`:

```text
fake.currencyName() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currencyName()
print(type(value).__name__, value)
```

<a id="faker-currencysymbol"></a>

## `currencySymbol`

`currencySymbol` genera nombres, símbolos y códigos monetarios para catálogos.

Contrato tipado de Orionis:

```text
def currencySymbol(code: str | None=...) -> str
```

Firma real para `en_US`:

```text
fake.currencySymbol(code: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `code` | Código de moneda del símbolo solicitado; None permite selección automática. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currencySymbol()
print(type(value).__name__, value)
```

<a id="faker-currentcountry"></a>

## `currentCountry`

`currentCountry` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def currentCountry() -> str
```

Firma real para `en_US`:

```text
fake.currentCountry() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currentCountry()
print(type(value).__name__, value)
```

<a id="faker-currentcountrycode"></a>

## `currentCountryCode`

`currentCountryCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def currentCountryCode() -> str
```

Firma real para `en_US`:

```text
fake.currentCountryCode() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currentCountryCode()
print(type(value).__name__, value)
```

<a id="faker-date"></a>

## `date`

`date` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def date(pattern: str=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> str
```

Firma real para `en_US`:

```text
fake.date(pattern: str = '%Y-%m-%d', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

`th`, `th_TH`:

```text
fake.date(pattern: str = '%-d %b %Y', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, thai_digit: bool = False, buddhist_era: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `pattern` | Patrón de formato aceptado por el proveedor. |
| `end_datetime` | Límite final datetime del intervalo. |
| `thai_digit` | Usa dígitos tailandeses en la representación del proveedor. |
| `buddhist_era` | Usa la era budista para la representación de fecha del proveedor tailandés. |

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` y 102 más:

```text
fake.date(pattern: str = '%Y-%m-%d', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

`th`, `th_TH`:

```text
fake.date(pattern: str = '%-d %b %Y', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, thai_digit: bool = False, buddhist_era: bool = True) -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.date()
print(type(value).__name__, value)
```

<a id="faker-datebetween"></a>

## `dateBetween`

`dateBetween` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30y', end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'today') -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `start_date` | Extremo inicial: fecha/hora, intervalo relativo o formato admitido por el proveedor. |
| `end_date` | Extremo final de fecha/hora o intervalo relativo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateBetween()
print(type(value).__name__, value)
```

<a id="faker-datebetweendates"></a>

## `dateBetweenDates`

`dateBetweenDates` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateBetweenDates(date_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., date_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateBetweenDates(date_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, date_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `date_start` | Fecha inicial del intervalo. |
| `date_end` | Fecha final del intervalo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateBetweenDates()
print(type(value).__name__, value)
```

<a id="faker-dateobject"></a>

## `dateObject`

`dateObject` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateObject(end_datetime: datetime.datetime | None=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateObject(end_datetime: datetime.datetime | None = None) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `end_datetime` | Límite final datetime del intervalo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateObject()
print(type(value).__name__, value)
```

<a id="faker-dateofbirth"></a>

## `dateOfBirth`

`dateOfBirth` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateOfBirth(tzinfo: datetime.tzinfo | None=..., minimum_age: int=..., maximum_age: int=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateOfBirth(tzinfo: datetime.tzinfo | None = None, minimum_age: int = 0, maximum_age: int = 115) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |
| `minimum_age` | Edad mínima para la fecha de nacimiento. |
| `maximum_age` | Edad máxima para la fecha de nacimiento. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateOfBirth(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datethiscentury"></a>

## `dateThisCentury`

`dateThisCentury` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateThisCentury(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateThisCentury(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `before_today` | Permite fechas anteriores a hoy dentro del periodo. |
| `after_today` | Permite fechas posteriores a hoy dentro del periodo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisCentury()
print(type(value).__name__, value)
```

<a id="faker-datethisdecade"></a>

## `dateThisDecade`

`dateThisDecade` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateThisDecade(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateThisDecade(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `before_today` | Permite fechas anteriores a hoy dentro del periodo. |
| `after_today` | Permite fechas posteriores a hoy dentro del periodo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisDecade()
print(type(value).__name__, value)
```

<a id="faker-datethismonth"></a>

## `dateThisMonth`

`dateThisMonth` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateThisMonth(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateThisMonth(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `before_today` | Permite fechas anteriores a hoy dentro del periodo. |
| `after_today` | Permite fechas posteriores a hoy dentro del periodo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisMonth()
print(type(value).__name__, value)
```

<a id="faker-datethisyear"></a>

## `dateThisYear`

`dateThisYear` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateThisYear(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Firma real para `en_US`:

```text
fake.dateThisYear(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parámetro | Propósito |
| --- | --- |
| `before_today` | Permite fechas anteriores a hoy dentro del periodo. |
| `after_today` | Permite fechas posteriores a hoy dentro del periodo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisYear()
print(type(value).__name__, value)
```

<a id="faker-datetime"></a>

## `dateTime`

`dateTime` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTime(tzinfo: datetime.tzinfo | None=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTime(tzinfo: datetime.tzinfo | None = None, end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |
| `end_datetime` | Límite final datetime del intervalo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTime(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimead"></a>

## `dateTimeAd`

`dateTimeAd` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeAd(tzinfo: datetime.tzinfo | None=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeAd(tzinfo: datetime.tzinfo | None = None, end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |
| `end_datetime` | Límite final datetime del intervalo. |
| `start_datetime` | Límite inicial datetime del intervalo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeAd(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimebetween"></a>

## `dateTimeBetween`

`dateTimeBetween` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30y', end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'now', tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `start_date` | Extremo inicial: fecha/hora, intervalo relativo o formato admitido por el proveedor. |
| `end_date` | Extremo final de fecha/hora o intervalo relativo. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeBetween(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimebetweendates"></a>

## `dateTimeBetweenDates`

`dateTimeBetweenDates` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeBetweenDates(datetime_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., datetime_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeBetweenDates(datetime_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, datetime_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `datetime_start` | Datetime inicial del intervalo. |
| `datetime_end` | Datetime final del intervalo. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeBetweenDates(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethiscentury"></a>

## `dateTimeThisCentury`

`dateTimeThisCentury` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeThisCentury(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeThisCentury(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `before_now` | Permite datetimes anteriores al momento actual dentro del periodo. |
| `after_now` | Permite datetimes posteriores al momento actual dentro del periodo. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisCentury(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethisdecade"></a>

## `dateTimeThisDecade`

`dateTimeThisDecade` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeThisDecade(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeThisDecade(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `before_now` | Permite datetimes anteriores al momento actual dentro del periodo. |
| `after_now` | Permite datetimes posteriores al momento actual dentro del periodo. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisDecade(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethismonth"></a>

## `dateTimeThisMonth`

`dateTimeThisMonth` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeThisMonth(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeThisMonth(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `before_now` | Permite datetimes anteriores al momento actual dentro del periodo. |
| `after_now` | Permite datetimes posteriores al momento actual dentro del periodo. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisMonth(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethisyear"></a>

## `dateTimeThisYear`

`dateTimeThisYear` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dateTimeThisYear(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Firma real para `en_US`:

```text
fake.dateTimeThisYear(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parámetro | Propósito |
| --- | --- |
| `before_now` | Permite datetimes anteriores al momento actual dentro del periodo. |
| `after_now` | Permite datetimes posteriores al momento actual dentro del periodo. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisYear(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-dayofmonth"></a>

## `dayOfMonth`

`dayOfMonth` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dayOfMonth() -> str
```

Firma real para `en_US`:

```text
fake.dayOfMonth() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dayOfMonth()
print(type(value).__name__, value)
```

<a id="faker-dayofweek"></a>

## `dayOfWeek`

`dayOfWeek` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dayOfWeek() -> str
```

Firma real para `en_US`:

```text
fake.dayOfWeek() -> str
```

`es_ES`, `az_AZ`, `cs_CZ`, `da_DK`, `de`, `de_AT`, `de_DE`, `el_GR`, `es`, `es_AR`, `es_CL`, `fil_PH`, `hy_AM`, `it_IT`, `ka_GE`, `nl_NL`, `pl_PL`, `pt_BR`, `pt_PT`, `ro_RO`, `sk_SK`, `tl_PH`, `tr_TR`, `vi_VN`:

```text
fake.dayOfWeek()
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dayOfWeek()
print(type(value).__name__, value)
```

<a id="faker-dayofweekinguj"></a>

## `dayOfWeekInGuj`

`dayOfWeekInGuj` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def dayOfWeekInGuj() -> str
```

Firma real para `gu_IN`:

```text
fake.dayOfWeekInGuj() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `gu_IN`.

```python
fake = SampleFactory(locale="gu_IN", seed=7).fake
value = fake.dayOfWeekInGuj()
print(type(value).__name__, value)
```

<a id="faker-delarguments"></a>

## `delArguments`

Borra un argumento o grupo de argumentos del parser. Grupo ausente devuelve None; argumento ausente en un grupo existente puede lanzar KeyError.

Helper accesible por el despacho dinámico de la fachada; no está declarado en `_ProviderMethods`.

Firma real para `en_US`:

```text
fake.delArguments(group: str, argument: str | None = None) -> Any
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
fake.setArguments("small", {"min_value": 1, "max_value": 3})
value = fake.delArguments("small", "max_value")
print(type(value).__name__, value)
```

<a id="faker-department"></a>

## `department`

`department` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def department() -> str
```

Firma real para `es_CO`:

```text
fake.department() -> str
```

`fr_FR`:

```text
fake.department() -> Tuple[str, str]
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `es_CO`, `fr_FR`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.department()
print(type(value).__name__, value)
```

<a id="faker-departmentcode"></a>

## `departmentCode`

`departmentCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def departmentCode() -> str
```

Firma real para `es_CO`:

```text
fake.departmentCode() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.departmentCode()
print(type(value).__name__, value)
```

<a id="faker-departmentname"></a>

## `departmentName`

`departmentName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def departmentName() -> str
```

Firma real para `fr_FR`:

```text
fake.departmentName() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.departmentName()
print(type(value).__name__, value)
```

<a id="faker-departmentnumber"></a>

## `departmentNumber`

`departmentNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def departmentNumber() -> str
```

Firma real para `fr_FR`:

```text
fake.departmentNumber() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.departmentNumber()
print(type(value).__name__, value)
```

<a id="faker-dga"></a>

## `dga`

`dga` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def dga(year: int | None=..., month: int | None=..., day: int | None=..., tld: str | None=..., length: int | None=...) -> str
```

Firma real para `en_US`:

```text
fake.dga(year: int | None = None, month: int | None = None, day: int | None = None, tld: str | None = None, length: int | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `year` | Año que genera o evalúa este proveedor. |
| `month` | Mes usado por el algoritmo de dominio simulado. |
| `day` | Día usado por el algoritmo de dominio simulado. |
| `tld` | Dominio de nivel superior para el dominio generado. |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dga()
print(type(value).__name__, value)
```

<a id="faker-dialingcode"></a>

## `dialingCode`

`dialingCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def dialingCode() -> str
```

Firma real para `de_AT`:

```text
fake.dialingCode() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de_AT`, `de_CH`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.dialingCode()
print(type(value).__name__, value)
```

<a id="faker-diplomaticlicenseplate"></a>

## `diplomaticLicensePlate`

`diplomaticLicensePlate` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def diplomaticLicensePlate() -> str
```

Firma real para `uk_UA`:

```text
fake.diplomaticLicensePlate() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.diplomaticLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-district"></a>

## `district`

`district` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def district() -> str
```

Firma real para `ar_PS`:

```text
fake.district() -> str
```

Disponibilidad verificada: 4 locales. Locales de ejemplo: `ar_PS`, `az_AZ`, `ne_NP`, `zh_CN`.

```python
fake = SampleFactory(locale="ar_PS", seed=7).fake
value = fake.district()
print(type(value).__name__, value)
```

<a id="faker-districtsuffix"></a>

## `districtSuffix`

`districtSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def districtSuffix() -> str
```

Firma real para `az_AZ`:

```text
fake.districtSuffix() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.districtSuffix()
print(type(value).__name__, value)
```

<a id="faker-distrito"></a>

## `distrito`

`distrito` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def distrito() -> str
```

Firma real para `pt_PT`:

```text
fake.distrito() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.distrito()
print(type(value).__name__, value)
```

<a id="faker-dkstreetname"></a>

## `dkStreetName`

`dkStreetName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def dkStreetName() -> str
```

Firma real para `da_DK`:

```text
fake.dkStreetName() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `da_DK`.

```python
fake = SampleFactory(locale="da_DK", seed=7).fake
value = fake.dkStreetName()
print(type(value).__name__, value)
```

<a id="faker-dni"></a>

## `dni`

Genera un número de DNI argentino como cadena en `es_AR`. Consérvalo como texto cuando el campo destino represente un identificador. Es un dato generado, sin validación de identidad ni unicidad global.

Proveedor disponible solo en runtime en el snapshot verificado de Faker 40.69.0; `_ProviderMethods` de Orionis 1.16.0 no declara este nombre. Un backend anterior puede producir `AttributeError`.

Firma real para `es_AR`:

```text
fake.dni() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.dni()
print(type(value).__name__, value)
```

<a id="faker-doi"></a>

## `doi`

`doi` genera identificadores DOI simulados para publicaciones de prueba.

Contrato tipado de Orionis:

```text
def doi() -> str
```

Firma real para `en_US`:

```text
fake.doi() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.doi()
print(type(value).__name__, value)
```

<a id="faker-domainname"></a>

## `domainName`

`domainName` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def domainName(levels: int=...) -> str
```

Firma real para `en_US`:

```text
fake.domainName(levels: int = 1) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `levels` | Número de niveles del dominio o hostname. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.domainName()
print(type(value).__name__, value)
```

<a id="faker-domainword"></a>

## `domainWord`

`domainWord` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def domainWord() -> str
```

Firma real para `en_US`:

```text
fake.domainWord() -> str
```

`zh_TW`:

```text
fake.domainWord()
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.domainWord()
print(type(value).__name__, value)
```

<a id="faker-dsv"></a>

## `dsv`

Devuelve valores delimitados en texto; dialect y fmtparams se pasan al escritor CSV.

Contrato tipado de Orionis:

```text
def dsv(dialect: str=..., header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=..., **fmtparams: Any) -> str
```

Firma real para `en_US`:

```text
fake.dsv(dialect: str = 'faker-csv', header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False, **fmtparams: Any) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `dialect` | Dialecto del escritor CSV. |
| `header` | Encabezados de columnas o None para omitirlos. |
| `data_columns` | Definición de estructura, columnas o tokens generadores. |
| `num_rows` | Cantidad de filas de datos serializados. |
| `include_row_ids` | Añade identificador secuencial de fila. |
| `fmtparams` | Opciones adicionales del escritor CSV nativo. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dsv(num_rows=2)
print(type(value).__name__, value)
```

## Preparar los ejemplos

**Runner CLI opcional.** Copia este módulo solo si quieres ejecutar sin adaptar cada entrada literal del catálogo; su modelo es metadata de prueba, no un modelo que requiera tu aplicación.

Usa la [aplicación actual con Faker](/es/faker#faker-demo) y conserva el backend instalado y su lockfile. El catálogo 40.69.0 es una referencia versionada, no una instrucción de sustituir la dependencia. Un locale identifica idioma/país, como `en_US` o `es_CO`; no es la zona horaria de la aplicación.

Guarda este **comando nativo completo** como `app/console/commands/docs_faker_reference_command.py` en la raíz del proyecto. El modelo solo aporta metadatos a la factory: no requiere tabla, conexión, migración, ruta HTTP ni arranque de la aplicación. Acceder a `factory.fake` no ejecuta `definition()` ni persiste modelos.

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

Ejecútalo desde esa raíz:

```shell
uv run orionis docs:faker-reference
```

La salida comienza con `str`, seguido de una palabra generada. Para ejecutar una entrada, reemplaza **solo las tres instrucciones de ejemplo dentro de `handle()`** (`fake`, `value` y `print`), conservando su sangría por su bloque Python completo; conserva imports, modelo y factory. Ejecuta otra vez el mismo comando. Cada entrada selecciona un locale compatible verificado y una semilla e imprime el tipo y el valor del resultado. El ejemplo de imágenes imprime el número de bytes en lugar del contenido binario. Las entradas son independientes: no requieren ejecutar fragmentos anteriores.

Cada entrada incluye los imports de datetime adicionales que necesita. Cópialos al grupo de imports del módulo; dentro de `handle()`, sustituye las tres instrucciones de muestra por las instrucciones ejecutables de la entrada, conservando la indentación. La plantilla no importa nombres datetime sin utilizarlos.

Los ejemplos temporales que aceptan `tzinfo` pasan `UTC` explícitamente para declarar su política temporal dentro del comando. En una aplicación iniciada, omitirlo utiliza la zona horaria de Orionis para proveedores temporales nativos; `tzinfo=None` solicita explícitamente el comportamiento naive/nativo del backend. Una semilla no congela el reloj: los rangos relativos y los proveedores basados en la fecha actual pueden cambiar otro día.

Cada entrada conserva el contrato tipado de Orionis y muestra defaults concretos para un locale, seguidos de otras variantes cuando existen. **`...` en una declaración tipada indica que el stub no especifica el valor predeterminado**; no es un argumento que debas pasar. Los métodos usan camelCase, mientras que los argumentos conservan sus nombres nativos. Un método ausente en un locale produce `AttributeError`; el fallback del constructor para locales no admitidos no añade un proveedor ausente.

Los tipos `T` y `TEnum` conservan el tipo de los valores/Enum recibidos. `Callable`, `Iterable`, `Sequence`, `Collection`, `Any`, `Decimal`, `UUID` y `datetime` describen resultados Python, no casts ORM ni codificación JSON automática. Convierte/codifica los valores deliberadamente al construir respuestas. Un nombre de archivo, URL o dirección generado es un dato: no crea archivos ni abre conexiones de red.

Los proveedores propagan sus errores de parámetros y formato. Generar imágenes requiere Pillow de forma opcional, y generar XML requiere xmltodict; instálalos solo al utilizar esos proveedores. La [guía de uso](/es/faker) explica las vistas unique/optional, la extensión y el uso en desarrollo. La unicidad se limita a la instancia y necesita argumentos de llamada hashables. El backend convierte resultados dict/list/set recursivamente para compararlos, pero otras estructuras anidadas no hashables aún pueden fallar. No sustituye una restricción de la base de datos. Estos ejemplos no acreditan que cada proveedor exista en todo locale ni que ningún identificador coincida con una persona real.
