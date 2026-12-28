---
title: "Faker: proveedores Q–T"
description: "Firmas, parámetros, locales y ejemplos de los proveedores Q-T."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Esta referencia de Q-T cubre **145 nombres**. El catálogo completo tiene **695 nombres**, con 688 métodos de proveedores tipados (707 declaraciones con sobrecargas) y 7 auxiliares dinámicos del backend. Las firmas tipadas proceden de **Orionis 1.21.0**. Las firmas en ejecución y la disponibilidad se comprobaron con **Faker 40.83.0** en 111 locales.

En una factory existente, usa `self.fake`; en un servicio, usa un generador `Fake` propio como el [preview del proyecto actual](/es/faker#generar-datos-desde-un-servicio-y-controlador-actuales). Los ejemplos de cada entrada usan `SampleFactory` solo como alias del fixture de comprobación. Conserva el locale explícito de la entrada y elige proveedores disponibles en tu backend instalado. No necesitas crear ese modelo, ejecutar migraciones ni instalar otra versión para usar Faker en tu aplicación.

## Índice del catálogo

[A-D](/es/faker/reference/a-d) · [E-H](/es/faker/reference/e-h) · [I-L](/es/faker/reference/i-l) · [M-P](/es/faker/reference/m-p) · [Q-T](/es/faker/reference/q-t) · [U-Z](/es/faker/reference/u-z)

<a id="faker-randomchoices"></a>

## `randomChoices`


Selecciona `length` elementos con reemplazo: pueden repetirse. Un `OrderedDict` permite proporcionar pesos relativos.

Contrato tipado de Orionis:

```text
def randomChoices(elements: Collection[T] | OrderedDict[T, float], length: int | None=...) -> Sequence[T]
def randomChoices(*, length: int | None=...) -> Sequence[str]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomChoices(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c'), length: int | None = None) -> Sequence[~T]
```

| Parámetro | Propósito |
| --- | --- |
| `elements` | Población de valores; OrderedDict puede representar pesos. |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomChoices(elements=("draft", "published"), length=4)
print(type(value).__name__, value)
```

<a id="faker-randomcompanyacronym"></a>

## `randomCompanyAcronym`

`randomCompanyAcronym` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomCompanyAcronym() -> str
```

Firma real para `es_ES` (Faker 40.83.0):

```text
fake.randomCompanyAcronym() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.83.0. Locales de ejemplo: `es_ES`, `en_PH`, `es`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.randomCompanyAcronym()
print(type(value).__name__, value)
```

<a id="faker-randomcompanyadjective"></a>

## `randomCompanyAdjective`

`randomCompanyAdjective` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomCompanyAdjective() -> str
```

Firma real para `es_ES` (Faker 40.83.0):

```text
fake.randomCompanyAdjective() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.83.0. Locales de ejemplo: `es_ES`, `en_PH`, `es`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.randomCompanyAdjective()
print(type(value).__name__, value)
```

<a id="faker-randomcompanynounchain"></a>

## `randomCompanyNounChain`

`randomCompanyNounChain` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomCompanyNounChain() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.randomCompanyNounChain() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.randomCompanyNounChain()
print(type(value).__name__, value)
```

<a id="faker-randomcompanyproduct"></a>

## `randomCompanyProduct`

`randomCompanyProduct` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomCompanyProduct() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.randomCompanyProduct() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.randomCompanyProduct()
print(type(value).__name__, value)
```

<a id="faker-randomdigit"></a>

## `randomDigit`


Devuelve un dígito entero entre 0 y 9, incluidos.

Contrato tipado de Orionis:

```text
def randomDigit() -> int
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomDigit() -> int
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigit()
print(type(value).__name__, value)
```

<a id="faker-randomdigitabovetwo"></a>

## `randomDigitAboveTwo`


Devuelve un dígito entero entre 2 y 9; incluye el 2 a pesar del nombre del método.

Contrato tipado de Orionis:

```text
def randomDigitAboveTwo() -> int
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomDigitAboveTwo() -> int
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitAboveTwo()
print(type(value).__name__, value)
```

<a id="faker-randomdigitnotnull"></a>

## `randomDigitNotNull`


Devuelve un dígito entero distinto de cero, entre 1 y 9.

Contrato tipado de Orionis:

```text
def randomDigitNotNull() -> int
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomDigitNotNull() -> int
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitNotNull()
print(type(value).__name__, value)
```

<a id="faker-randomdigitnotnullorempty"></a>

## `randomDigitNotNullOrEmpty`


Devuelve un dígito entre 1 y 9 o una cadena vacía. La cadena vacía se selecciona con probabilidad del 50%; el resultado no siempre es entero.

Contrato tipado de Orionis:

```text
def randomDigitNotNullOrEmpty() -> int | str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomDigitNotNullOrEmpty() -> int | str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitNotNullOrEmpty()
print(type(value).__name__, value)
```

<a id="faker-randomdigitorempty"></a>

## `randomDigitOrEmpty`


Devuelve un dígito entre 0 y 9 o una cadena vacía, con probabilidad del 50% para la cadena vacía.

Contrato tipado de Orionis:

```text
def randomDigitOrEmpty() -> int | str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomDigitOrEmpty() -> int | str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitOrEmpty()
print(type(value).__name__, value)
```

<a id="faker-randomelement"></a>

## `randomElement`

Selecciona un elemento de la población; OrderedDict admite pesos. Sin población usa los valores predeterminados del proveedor.

Contrato tipado de Orionis:

```text
def randomElement(elements: Collection[T] | OrderedDict[T, float]) -> T
def randomElement() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomElement(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c')) -> ~T
```

| Parámetro | Propósito |
| --- | --- |
| `elements` | Población de valores; OrderedDict puede representar pesos. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomElement()
print(type(value).__name__, value)
```

<a id="faker-randomelements"></a>

## `randomElements`


Selecciona una lista de la población indicada. `unique=True` evita reemplazos; de lo contrario pueden repetirse elementos. Sin longitud explícita, el backend elige una longitud.

Contrato tipado de Orionis:

```text
def randomElements(elements: Collection[T] | OrderedDict[T, float], length: int | None=..., unique: bool=..., use_weighting: bool | None=...) -> Sequence[T]
def randomElements(*, length: int | None=..., unique: bool=..., use_weighting: bool | None=...) -> Sequence[str]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomElements(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c'), length: int | None = None, unique: bool = False, use_weighting: bool | None = None) -> Sequence[~T]
```

| Parámetro | Propósito |
| --- | --- |
| `elements` | Población de valores; OrderedDict puede representar pesos. |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |
| `unique` | Solicita selección sin valores repetidos dentro de esta llamada. |
| `use_weighting` | Activa ponderación donde el proveedor la soporta. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomElements(elements=("draft", "published", "archived"), length=2, unique=True)
print(type(value).__name__, value)
```

<a id="faker-randomgoodserviceadjective"></a>

## `randomGoodServiceAdjective`

`randomGoodServiceAdjective` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomGoodServiceAdjective() -> str
```

Firma real para `fil_PH` (Faker 40.83.0):

```text
fake.randomGoodServiceAdjective() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomGoodServiceAdjective()
print(type(value).__name__, value)
```

<a id="faker-randomgoodserviceadjectivechain"></a>

## `randomGoodServiceAdjectiveChain`

`randomGoodServiceAdjectiveChain` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomGoodServiceAdjectiveChain() -> str
```

Firma real para `fil_PH` (Faker 40.83.0):

```text
fake.randomGoodServiceAdjectiveChain() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomGoodServiceAdjectiveChain()
print(type(value).__name__, value)
```

<a id="faker-randomint"></a>

## `randomInt`


Devuelve un entero de `range(min, max + 1, step)`: solo se alcanza `max` si coincide con un paso que comienza en `min`. Utiliza el generador seudoaleatorio con semilla, no un generador criptográfico.

Contrato tipado de Orionis:

```text
def randomInt(min: int=..., max: int=..., step: int=...) -> int
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomInt(min: int = 0, max: int = 9999, step: int = 1) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `min` | Límite inferior inclusivo. |
| `max` | Límite superior inclusivo. |
| `step` | Paso de la selección entera. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomInt(min=10, max=30, step=5)
print(type(value).__name__, value)
```

<a id="faker-randomizenbelements"></a>

## `randomizeNbElements`


Varía una cantidad alrededor de `number`: el rango predeterminado es 60–140%. `le`/`ge` limitan la cantidad a como máximo/mínimo `number`; `min`/`max` aplican límites finales. Si `le` y `ge` son verdaderos, devuelve `number` directamente e ignora esos límites.

Contrato tipado de Orionis:

```text
def randomizeNbElements(number: int=..., le: bool=..., ge: bool=..., min: int | None=..., max: int | None=...) -> int
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomizeNbElements(number: int = 10, le: bool = False, ge: bool = False, min: int | None = None, max: int | None = None) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `number` | Cantidad de referencia sobre la que varía randomizeNbElements. |
| `le` | Impide resultados mayores que number en randomizeNbElements. |
| `ge` | Impide resultados menores que number en randomizeNbElements. |
| `min` | Límite inferior inclusivo. |
| `max` | Límite superior inclusivo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomizeNbElements(number=10, min=1, max=20)
print(type(value).__name__, value)
```

<a id="faker-randomletter"></a>

## `randomLetter`


Devuelve una letra ASCII entre a–z o A–Z.

Contrato tipado de Orionis:

```text
def randomLetter() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomLetter() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomLetter()
print(type(value).__name__, value)
```

<a id="faker-randomletters"></a>

## `randomLetters`


Devuelve una lista con `length` letras ASCII. A diferencia de `randomLetter`, devuelve una secuencia.

Contrato tipado de Orionis:

```text
def randomLetters(length: int=...) -> Sequence[str]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomLetters(length: int = 16) -> Sequence[str]
```

| Parámetro | Propósito |
| --- | --- |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomLetters()
print(type(value).__name__, value)
```

<a id="faker-randomlowercaseletter"></a>

## `randomLowercaseLetter`


Devuelve una letra ASCII minúscula entre a y z.

Contrato tipado de Orionis:

```text
def randomLowercaseLetter() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomLowercaseLetter() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomLowercaseLetter()
print(type(value).__name__, value)
```

<a id="faker-randomnamecomplements"></a>

## `randomNameComplements`

`randomNameComplements` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomNameComplements() -> str
```

Firma real para `es_ES` (Faker 40.83.0):

```text
fake.randomNameComplements() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.randomNameComplements()
print(type(value).__name__, value)
```

<a id="faker-randomnounishgoodtrait"></a>

## `randomNounIshGoodTrait`

`randomNounIshGoodTrait` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomNounIshGoodTrait() -> str
```

Firma real para `fil_PH` (Faker 40.83.0):

```text
fake.randomNounIshGoodTrait() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomNounIshGoodTrait()
print(type(value).__name__, value)
```

<a id="faker-randomnumber"></a>

## `randomNumber`


Genera un entero no negativo de hasta `digits` dígitos. `fix_len=True` exige la cantidad exacta; un entero no conserva ceros iniciales.

Contrato tipado de Orionis:

```text
def randomNumber(digits: int | None=..., fix_len: bool=...) -> int
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomNumber(digits: int | None = None, fix_len: bool = False) -> int
```

| Parámetro | Propósito |
| --- | --- |
| `digits` | Número de dígitos del resultado. |
| `fix_len` | Exige la longitud de dígitos exacta. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomNumber(digits=4, fix_len=True)
print(type(value).__name__, value)
```

<a id="faker-randomobjectname"></a>

## `randomObjectName`

`randomObjectName` genera valores y estructuras auxiliares de prueba; la forma de retorno depende del método.

Contrato tipado de Orionis:

```text
def randomObjectName() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.randomObjectName() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.randomObjectName()
print(type(value).__name__, value)
```

<a id="faker-randomobjectofconcern"></a>

## `randomObjectOfConcern`

`randomObjectOfConcern` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def randomObjectOfConcern() -> str
```

Firma real para `fil_PH` (Faker 40.83.0):

```text
fake.randomObjectOfConcern() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomObjectOfConcern()
print(type(value).__name__, value)
```

<a id="faker-randomsample"></a>

## `randomSample`


Selecciona una muestra sin reemplazo. Pedir más elementos que la población disponible produce `ValueError`.

Contrato tipado de Orionis:

```text
def randomSample(elements: Collection[T] | OrderedDict[T, float], length: int | None=...) -> Sequence[T]
def randomSample(*, length: int | None=...) -> Sequence[str]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomSample(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c'), length: int | None = None) -> Sequence[~T]
```

| Parámetro | Propósito |
| --- | --- |
| `elements` | Población de valores; OrderedDict puede representar pesos. |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomSample(elements=("draft", "published", "archived"), length=2)
print(type(value).__name__, value)
```

<a id="faker-randomuppercaseletter"></a>

## `randomUppercaseLetter`


Devuelve una letra ASCII mayúscula entre A y Z.

Contrato tipado de Orionis:

```text
def randomUppercaseLetter() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.randomUppercaseLetter() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomUppercaseLetter()
print(type(value).__name__, value)
```

<a id="faker-rcsnumber"></a>

## `rcsNumber`

`rcsNumber` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def rcsNumber(city: str=..., letter: str=..., siren: str=...) -> str
```

Firma real para `fr_CH` (Faker 40.83.0):

```text
fake.rcsNumber(city: str = '', letter: str = '', siren: str = '') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `city` | Ciudad usada en el número de registro mercantil. |
| `letter` | Letra utilizada en el registro mercantil simulado. |
| `siren` | SIREN incorporado al registro mercantil RCS. |

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.rcsNumber()
print(type(value).__name__, value)
```

<a id="faker-rdnumber"></a>

## `rdNumber`

`rdNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def rdNumber() -> str
```

Firma real para `en_NZ` (Faker 40.83.0):

```text
fake.rdNumber() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.rdNumber()
print(type(value).__name__, value)
```

<a id="faker-realcityname"></a>

## `realCityName`

`realCityName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def realCityName() -> str
```

Firma real para `hu_HU` (Faker 40.83.0):

```text
fake.realCityName() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `hu_HU`.

```python
fake = SampleFactory(locale="hu_HU", seed=7).fake
value = fake.realCityName()
print(type(value).__name__, value)
```

<a id="faker-region"></a>

## `region`

`region` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def region() -> str
```

Firma real para `es_ES` (Faker 40.83.0):

```text
fake.region() -> str
```

Disponibilidad comprobada: 8 locales en Faker 40.83.0. Locales de ejemplo: `es_ES`, `el_GR`, `es`, `es_CL`, `fr_FR`, `pl_PL`, `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.region()
print(type(value).__name__, value)
```

<a id="faker-regioncode"></a>

## `regionCode`

`regionCode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def regionCode() -> str
```

Firma real para `es_CL` (Faker 40.83.0):

```text
fake.regionCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.regionCode()
print(type(value).__name__, value)
```

<a id="faker-registrationnumber"></a>

## `registrationNumber`

Genera un número de matrícula de vehículo de India para un registro de prueba.

Contrato tipado de Orionis:

```text
def registrationNumber() -> str
```

Firma real para `en_IN`:

```text
fake.registrationNumber() -> str
```

Disponibilidad verificada: 1 locale. Locale de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.registrationNumber()
print(type(value).__name__, value)
```

<a id="faker-regon"></a>

## `regon`


Genera un número polaco de registro empresarial (REGON) de prueba, no un nombre de empresa.

Contrato tipado de Orionis:

```text
def regon() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.regon() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.regon()
print(type(value).__name__, value)
```

<a id="faker-rfc"></a>

## `rfc`

`rfc` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def rfc(natural: bool=...) -> str
```

Firma real para `es_MX` (Faker 40.83.0):

```text
fake.rfc(natural: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `natural` | Selecciona RFC de persona natural en lugar de persona jurídica. |

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.rfc()
print(type(value).__name__, value)
```

<a id="faker-rg"></a>

## `rg`

`rg` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def rg() -> str
```

Firma real para `pt_BR` (Faker 40.83.0):

```text
fake.rg() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.rg()
print(type(value).__name__, value)
```

<a id="faker-rgbcolor"></a>

## `rgbColor`


Devuelve canales RGB separados por comas como texto, por ejemplo `255,0,0`; no es una tupla de valores de canal.

Contrato tipado de Orionis:

```text
def rgbColor() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.rgbColor() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.rgbColor()
print(type(value).__name__, value)
```

<a id="faker-rgbcsscolor"></a>

## `rgbCssColor`


Devuelve una cadena de color CSS `rgb(...)` para un valor de estilo de prueba.

Contrato tipado de Orionis:

```text
def rgbCssColor() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.rgbCssColor() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.rgbCssColor()
print(type(value).__name__, value)
```

<a id="faker-rif"></a>

## `rif`

Genera un identificador venezolano de registro de información fiscal (RIF) de prueba. `rif_type` elige el prefijo del contribuyente (`V`, `E`, `J`, `P` o `G`); `None` permite que el proveedor lo seleccione. Los prefijos inválidos producen `ValueError`.

Contrato tipado de Orionis:

```text
def rif(rif_type: str | None=...) -> str
```

Firma real para `es_VE` (Faker 40.83.0):

```text
fake.rif(rif_type: str | None = None) -> str
```

Disponibilidad comprobada: 1 locale en Faker 40.83.0. Locale de ejemplo: `es_VE`.

```python
fake = SampleFactory(locale="es_VE", seed=7).fake
value = fake.rif(rif_type="J")
print(type(value).__name__, value)
```

<a id="faker-ripeid"></a>

## `ripeId`

`ripeId` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ripeId() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.ripeId() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ripeId()
print(type(value).__name__, value)
```

<a id="faker-road"></a>

## `road`

`road` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def road() -> str
```

Firma real para `ko_KR` (Faker 40.83.0):

```text
fake.road() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.road()
print(type(value).__name__, value)
```

<a id="faker-roadaddress"></a>

## `roadAddress`

`roadAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def roadAddress() -> str
```

Firma real para `ko_KR` (Faker 40.83.0):

```text
fake.roadAddress() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.roadAddress()
print(type(value).__name__, value)
```

<a id="faker-roadname"></a>

## `roadName`

`roadName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def roadName() -> str
```

Firma real para `es_CL` (Faker 40.83.0):

```text
fake.roadName() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `es_CL`, `ko_KR`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.roadName()
print(type(value).__name__, value)
```

<a id="faker-roadnumber"></a>

## `roadNumber`

`roadNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def roadNumber() -> str
```

Firma real para `ko_KR` (Faker 40.83.0):

```text
fake.roadNumber() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.roadNumber()
print(type(value).__name__, value)
```

<a id="faker-roadsuffix"></a>

## `roadSuffix`

`roadSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def roadSuffix() -> str
```

Firma real para `ko_KR` (Faker 40.83.0):

```text
fake.roadSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.roadSuffix()
print(type(value).__name__, value)
```

<a id="faker-romanizedname"></a>

## `romanizedName`

`romanizedName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def romanizedName() -> str
```

Firma real para `ja_JP` (Faker 40.83.0):

```text
fake.romanizedName() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `ja_JP`, `zh_CN`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.romanizedName()
print(type(value).__name__, value)
```

<a id="faker-romanizednamefemale"></a>

## `romanizedNameFemale`

`romanizedNameFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def romanizedNameFemale() -> str
```

Firma real para `ja_JP` (Faker 40.83.0):

```text
fake.romanizedNameFemale() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `ja_JP`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.romanizedNameFemale()
print(type(value).__name__, value)
```

<a id="faker-romanizednamemale"></a>

## `romanizedNameMale`

`romanizedNameMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def romanizedNameMale() -> str
```

Firma real para `ja_JP` (Faker 40.83.0):

```text
fake.romanizedNameMale() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `ja_JP`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.romanizedNameMale()
print(type(value).__name__, value)
```

<a id="faker-rtocode"></a>

## `rtoCode`

Genera el código de una oficina regional de transporte de India.

Contrato tipado de Orionis:

```text
def rtoCode() -> str
```

Firma real para `en_IN`:

```text
fake.rtoCode() -> str
```

Disponibilidad verificada: 1 locale. Locale de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.rtoCode()
print(type(value).__name__, value)
```

<a id="faker-rut"></a>

## `rut`

`rut` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def rut(min: int=..., max: int=...) -> str
```

Firma real para `es_CL` (Faker 40.83.0):

```text
fake.rut(min: int = 10, max: int = 99999999) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `min` | Límite inferior inclusivo. |
| `max` | Límite superior inclusivo. |

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.rut()
print(type(value).__name__, value)
```

<a id="faker-rvnr"></a>

## `rvnr`

`rvnr` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def rvnr(birthdate: datetime.date | None=...) -> str
```

Firma real para `de_DE` (Faker 40.83.0):

```text
fake.rvnr(birthdate: datetime.date | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `birthdate` | Fecha de nacimiento usada al construir el identificador. |

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.rvnr()
print(type(value).__name__, value)
```

<a id="faker-safari"></a>

## `safari`

`safari` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def safari() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.safari() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safari()
print(type(value).__name__, value)
```

<a id="faker-safecolorname"></a>

## `safeColorName`

`safeColorName` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def safeColorName() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.safeColorName() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeColorName()
print(type(value).__name__, value)
```

<a id="faker-safedomainname"></a>

## `safeDomainName`


Selecciona un dominio reservado example.com, example.net o example.org. A diferencia de un dominio generado arbitrariamente, están previstos para ejemplos de documentación.

Contrato tipado de Orionis:

```text
def safeDomainName() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.safeDomainName() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeDomainName()
print(type(value).__name__, value)
```

<a id="faker-safeemail"></a>

## `safeEmail`


Genera un email con los dominios reservados example.com, example.net o example.org. Devuelve texto; no envía correo ni registra una cuenta.

Contrato tipado de Orionis:

```text
def safeEmail() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.safeEmail() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeEmail()
print(type(value).__name__, value)
```

<a id="faker-safehexcolor"></a>

## `safeHexColor`

`safeHexColor` genera colores y sus representaciones para datos de interfaz.

Contrato tipado de Orionis:

```text
def safeHexColor() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.safeHexColor() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeHexColor()
print(type(value).__name__, value)
```

<a id="faker-sbn9"></a>

## `sbn9`

`sbn9` genera códigos de libros para catálogos.

Contrato tipado de Orionis:

```text
def sbn9(separator: str=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.sbn9(separator: str = '-') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `separator` | Separador textual del formato. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sbn9()
print(type(value).__name__, value)
```

<a id="faker-secondaryaddress"></a>

## `secondaryAddress`

`secondaryAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def secondaryAddress() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.secondaryAddress() -> str
```

Disponibilidad comprobada: 65 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.secondaryAddress()
print(type(value).__name__, value)
```

<a id="faker-sectionnumber"></a>

## `sectionNumber`

`sectionNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def sectionNumber() -> str
```

Firma real para `zh_TW` (Faker 40.83.0):

```text
fake.sectionNumber() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `zh_TW`, `zu_ZA`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.sectionNumber()
print(type(value).__name__, value)
```

<a id="faker-sentence"></a>

## `sentence`

`sentence` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def sentence(nb_words: int=..., variable_nb_words: bool=..., ext_word_list: Sequence[str] | None=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.sentence(nb_words: int = 6, variable_nb_words: bool = True, ext_word_list: Sequence[str] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `nb_words` | Número objetivo de palabras. |
| `variable_nb_words` | Permite variar el número objetivo de palabras. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sentence()
print(type(value).__name__, value)
```

<a id="faker-sentences"></a>

## `sentences`

`sentences` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def sentences(nb: int=..., ext_word_list: Sequence[str] | None=...) -> list[str]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.sentences(nb: int = 3, ext_word_list: Sequence[str] | None = None) -> List[str]
```

| Parámetro | Propósito |
| --- | --- |
| `nb` | Cantidad de resultados solicitados. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sentences()
print(type(value).__name__, value)
```

<a id="faker-serialnumber"></a>

## `serialNumber`

`serialNumber` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def serialNumber() -> str
```

Firma real para `ja_JP` (Faker 40.83.0):

```text
fake.serialNumber() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.serialNumber()
print(type(value).__name__, value)
```

<a id="faker-seriescode"></a>

## `seriesCode`

Genera la serie de dos letras de una matrícula de India.

Contrato tipado de Orionis:

```text
def seriesCode() -> str
```

Firma real para `en_IN`:

```text
fake.seriesCode() -> str
```

Disponibilidad verificada: 1 locale. Locale de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.seriesCode()
print(type(value).__name__, value)
```

<a id="faker-servicephonenumber"></a>

## `servicePhoneNumber`

`servicePhoneNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def servicePhoneNumber() -> str
```

Firma real para `ar_AE` (Faker 40.83.0):

```text
fake.servicePhoneNumber() -> str
```

Disponibilidad comprobada: 4 locales en Faker 40.83.0. Locales de ejemplo: `ar_AE`, `ar_JO`, `ar_PS`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.servicePhoneNumber()
print(type(value).__name__, value)
```

<a id="faker-setarguments"></a>

## `setArguments`

Configura un argumento (group, argument, value) o reemplaza un grupo pasando dict como segundo argumento, aunque la anotación nativa declare str. Retorna None; otro tipo de argumento produce ValueError.

Helper accesible por el despacho dinámico de la fachada; no está declarado en `_ProviderMethods`.

Firma real para `en_US` (Faker 40.83.0):

```text
fake.setArguments(group: str, argument: str, value: Any | None = None) -> None
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
fake.setArguments("small", "min_value", 1)
fake.setArguments("small", "max_value", 3)
value = fake.parse("{{pyint:small}}")
print(type(value).__name__, value)
```

<a id="faker-settlement"></a>

## `settlement`

`settlement` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def settlement() -> str
```

Firma real para `az_AZ` (Faker 40.83.0):

```text
fake.settlement() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.settlement()
print(type(value).__name__, value)
```

<a id="faker-settlementsuffix"></a>

## `settlementSuffix`

`settlementSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def settlementSuffix() -> str
```

Firma real para `az_AZ` (Faker 40.83.0):

```text
fake.settlementSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.settlementSuffix()
print(type(value).__name__, value)
```

<a id="faker-sha1"></a>

## `sha1`

Digest SHA-1 de datos aleatorios para fixtures; no es hashing de contraseñas.

Contrato tipado de Orionis:

```text
def sha1() -> str
def sha1(raw_output: Literal[True]) -> bytes
def sha1(raw_output: Literal[False]) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.sha1(raw_output: bool = False) -> bytes | str
```

| Parámetro | Propósito |
| --- | --- |
| `raw_output` | Solicita la representación binaria/nativa en vez del texto habitual. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sha1()
print(type(value).__name__, value)
```

<a id="faker-sha256"></a>

## `sha256`

Digest SHA-256 de datos aleatorios para fixtures; no es hashing de contraseñas.

Contrato tipado de Orionis:

```text
def sha256() -> str
def sha256(raw_output: Literal[True]) -> bytes
def sha256(raw_output: Literal[False]) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.sha256(raw_output: bool = False) -> bytes | str
```

| Parámetro | Propósito |
| --- | --- |
| `raw_output` | Solicita la representación binaria/nativa en vez del texto habitual. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sha256()
print(type(value).__name__, value)
```

<a id="faker-simpleprofile"></a>

## `simpleProfile`


Genera un diccionario básico con usuario, nombre, sexo, dirección, email y fecha de nacimiento. No crea un usuario de Orionis ni una identidad autenticada.

Contrato tipado de Orionis:

```text
def simpleProfile(sex: Literal['M', 'F', 'X'] | None=...) -> dict[str, str | datetime.date | Literal['M', 'F', 'X']]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.simpleProfile(sex: Literal['M', 'F', 'X'] | None = None) -> Dict[str, str | datetime.date | Literal['M', 'F', 'X']]
```

| Parámetro | Propósito |
| --- | --- |
| `sex` | Selección de sexo según los valores locales admitidos. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.simpleProfile()
print(type(value).__name__, value)
```

<a id="faker-singleseriescode"></a>

## `singleSeriesCode`

Genera la serie de una letra de una matrícula de India.

Contrato tipado de Orionis:

```text
def singleSeriesCode() -> str
```

Firma real para `en_IN`:

```text
fake.singleSeriesCode() -> str
```

Disponibilidad verificada: 1 locale. Locale de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.singleSeriesCode()
print(type(value).__name__, value)
```

<a id="faker-siren"></a>

## `siren`


Genera un número francés de registro empresarial SIREN de nueve dígitos con el formato del proveedor.

Contrato tipado de Orionis:

```text
def siren() -> str
```

Firma real para `fr_CH` (Faker 40.83.0):

```text
fake.siren() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.siren()
print(type(value).__name__, value)
```

<a id="faker-siret"></a>

## `siret`


Genera un identificador francés de establecimiento SIRET de catorce dígitos, combinando componentes de SIREN y establecimiento.

Contrato tipado de Orionis:

```text
def siret(max_sequential_digits: int=...) -> str
```

Firma real para `fr_CH` (Faker 40.83.0):

```text
fake.siret(max_sequential_digits: int = 2) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `max_sequential_digits` | Máximo de dígitos secuenciales SIRET, entre 1 y 4; un valor inválido se normaliza a 2. |

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.siret()
print(type(value).__name__, value)
```

<a id="faker-slug"></a>

## `slug`

`slug` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def slug(value: str | None=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.slug(value: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `value` | Texto de origen que se normalizará como slug. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.slug()
print(type(value).__name__, value)
```

<a id="faker-smartmobilenumber"></a>

## `smartMobileNumber`

`smartMobileNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def smartMobileNumber() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.smartMobileNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.smartMobileNumber()
print(type(value).__name__, value)
```

<a id="faker-smartmobilenumberprefix"></a>

## `smartMobileNumberPrefix`

`smartMobileNumberPrefix` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def smartMobileNumberPrefix() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.smartMobileNumberPrefix() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.smartMobileNumberPrefix()
print(type(value).__name__, value)
```

<a id="faker-snils"></a>

## `snils`


Genera un identificador ruso de seguro social SNILS de prueba, no un nombre de empresa.

Contrato tipado de Orionis:

```text
def snils() -> str
```

Firma real para `ru_RU` (Faker 40.83.0):

```text
fake.snils() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.snils()
print(type(value).__name__, value)
```

<a id="faker-spaceobjectname"></a>

## `spaceObjectName`


Selecciona el nombre localizado de un objeto celeste como texto.

Contrato tipado de Orionis:

```text
def spaceObjectName() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.spaceObjectName() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.spaceObjectName()
print(type(value).__name__, value)
```

<a id="faker-specialcode"></a>

## `specialCode`

`specialCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def specialCode() -> str
```

Firma real para `es_CL` (Faker 40.83.0):

```text
fake.specialCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.specialCode()
print(type(value).__name__, value)
```

<a id="faker-ssn"></a>

## `ssn`

`ssn` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def ssn(taxpayer_identification_number_type: str=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.ssn(taxpayer_identification_number_type: str = 'SSN') -> str
```

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` y 45 más:

```text
fake.ssn(taxpayer_identification_number_type: str = 'SSN') -> str
```

`es_CO`, `es_ES`, `ar_DZ`, `az_AZ`, `bg_BG`, `bn_BD` y 45 más:

```text
fake.ssn() -> str
```

`de_AT`:

```text
fake.ssn(birthdate: datetime.date | None = None) -> str
```

`et_EE`:

```text
fake.ssn(min_age: int = 16, max_age: int = 90) -> str
```

`fi_FI`:

```text
fake.ssn(min_age: int = 0, max_age: int = 105, artificial: bool = False) -> str
```

`hu_HU`, `no_NO`:

```text
fake.ssn(dob: str | None = None, gender: Literal['M', 'F', 'X'] | None = None) -> str
```

`lv_LV`:

```text
fake.ssn(min_age: int = 0, max_age: int = 105) -> str
```

`sv_SE`:

```text
fake.ssn(min_age: int = 18, max_age: int = 90, long: bool = False, dash: bool = True) -> str
```

`uk_UA`:

```text
fake.ssn(birthday: str | None = None, gender: Literal['M', 'F', 'X'] | None = None) -> str
```

`zh_CN`:

```text
fake.ssn(min_age: int = 18, max_age: int = 90, gender: Literal['M', 'F', 'X'] | None = None, area_code: str = '') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `taxpayer_identification_number_type` | Tipo de identificador fiscal que genera el locale; en en_US el predeterminado es SSN. |
| `birthdate` | Fecha de nacimiento usada al construir el identificador. |
| `min_age` | Edad mínima del titular del identificador local. |
| `max_age` | Edad máxima del titular del identificador local. |
| `artificial` | Selecciona el indicador artificial del identificador cuando el locale lo permite. |
| `dob` | Fecha de nacimiento utilizada para formar el identificador local. |
| `gender` | Selección de género según los valores locales admitidos. |
| `long` | Solicita la variante larga del identificador local. |
| `dash` | Incluye guion en la representación del identificador. |
| `birthday` | Fecha de nacimiento de referencia para el pasaporte. |
| `area_code` | Código de área utilizado para formar el identificador local. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ssn()
print(type(value).__name__, value)
```

<a id="faker-sss"></a>

## `sss`

`sss` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def sss() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.sss() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.sss()
print(type(value).__name__, value)
```

<a id="faker-standalonebuildingnumber"></a>

## `standaloneBuildingNumber`

`standaloneBuildingNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def standaloneBuildingNumber() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.standaloneBuildingNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.standaloneBuildingNumber()
print(type(value).__name__, value)
```

<a id="faker-standardlicenseplate"></a>

## `standardLicensePlate`

Genera una matrícula de India con el formato estándar.

Contrato tipado de Orionis:

```text
def standardLicensePlate() -> str
```

Firma real para `en_IN`:

```text
fake.standardLicensePlate() -> str
```

Disponibilidad verificada: 1 locale. Locale de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.standardLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-startdigit"></a>

## `startDigit`

`startDigit` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def startDigit() -> str
```

Firma real para `az_AZ` (Faker 40.83.0):

```text
fake.startDigit() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.startDigit()
print(type(value).__name__, value)
```

<a id="faker-state"></a>

## `state`

`state` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def state() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.state() -> str
```

Disponibilidad comprobada: 73 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.state()
print(type(value).__name__, value)
```

<a id="faker-stateabbr"></a>

## `stateAbbr`

`stateAbbr` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def stateAbbr(include_territories: bool=..., include_freely_associated_states: bool=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.stateAbbr(include_territories: bool = True, include_freely_associated_states: bool = True) -> str
```

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` y 40 más:

```text
fake.stateAbbr(include_territories: bool = True, include_freely_associated_states: bool = True) -> str
```

`en_AU`, `es_MX`, `hy_AM`, `id_ID`, `it_IT`, `pt_BR` y 2 más:

```text
fake.stateAbbr() -> str
```

| Parámetro | Propósito |
| --- | --- |
| `include_territories` | Incluye territorios estadounidenses en la selección. |
| `include_freely_associated_states` | Incluye estados en libre asociación en el conjunto de estados. |

Disponibilidad comprobada: 54 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.stateAbbr()
print(type(value).__name__, value)
```

<a id="faker-statecode"></a>

## `stateCode`

Genera el código de un estado o territorio de India para matricular un vehículo.

Contrato tipado de Orionis:

```text
def stateCode() -> str
```

Firma real para `en_IN`:

```text
fake.stateCode() -> str
```

Disponibilidad verificada: 1 locale. Locale de ejemplo: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.stateCode()
print(type(value).__name__, value)
```

<a id="faker-statename"></a>

## `stateName`

`stateName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def stateName() -> str
```

Firma real para `es_ES` (Faker 40.83.0):

```text
fake.stateName() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.stateName()
print(type(value).__name__, value)
```

<a id="faker-street"></a>

## `street`

`street` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def street() -> str
```

Firma real para `az_AZ` (Faker 40.83.0):

```text
fake.street() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.83.0. Locales de ejemplo: `az_AZ`, `el_GR`, `hy_AM`, `id_ID`, `vi_VN`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.street()
print(type(value).__name__, value)
```

<a id="faker-streetaddress"></a>

## `streetAddress`

`streetAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetAddress() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.streetAddress() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.streetAddress()
print(type(value).__name__, value)
```

<a id="faker-streetaddresswithcounty"></a>

## `streetAddressWithCounty`

`streetAddressWithCounty` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetAddressWithCounty() -> str
```

Firma real para `hu_HU` (Faker 40.83.0):

```text
fake.streetAddressWithCounty() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `hu_HU`.

```python
fake = SampleFactory(locale="hu_HU", seed=7).fake
value = fake.streetAddressWithCounty()
print(type(value).__name__, value)
```

<a id="faker-streetmunicipality"></a>

## `streetMunicipality`

`streetMunicipality` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetMunicipality() -> str
```

Firma real para `es_AR` (Faker 40.83.0):

```text
fake.streetMunicipality() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.streetMunicipality()
print(type(value).__name__, value)
```

<a id="faker-streetname"></a>

## `streetName`

`streetName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetName() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.streetName() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.streetName()
print(type(value).__name__, value)
```

<a id="faker-streetnameadjectivefeminine"></a>

## `streetNameAdjectiveFeminine`

`streetNameAdjectiveFeminine` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetNameAdjectiveFeminine() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.streetNameAdjectiveFeminine() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetNameAdjectiveFeminine()
print(type(value).__name__, value)
```

<a id="faker-streetnamesuffix"></a>

## `streetNameSuffix`

`streetNameSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetNameSuffix() -> str
```

Firma real para `zh_TW` (Faker 40.83.0):

```text
fake.streetNameSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `zh_TW`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.streetNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-streetnameuniversal"></a>

## `streetNameUniversal`

`streetNameUniversal` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetNameUniversal() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.streetNameUniversal() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetNameUniversal()
print(type(value).__name__, value)
```

<a id="faker-streetprefix"></a>

## `streetPrefix`

`streetPrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefix() -> str
```

Firma real para `es_CO` (Faker 40.83.0):

```text
fake.streetPrefix() -> str
```

Disponibilidad comprobada: 24 locales en Faker 40.83.0. Locales de ejemplo: `es_CO`, `es_ES`, `ar_DZ`, `el_GR`, `en_MS`, `es`, `es_AR`, `es_CL`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.streetPrefix()
print(type(value).__name__, value)
```

<a id="faker-streetprefixfeminine"></a>

## `streetPrefixFeminine`

`streetPrefixFeminine` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefixFeminine() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixFeminine() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixFeminine()
print(type(value).__name__, value)
```

<a id="faker-streetprefixfeminineshort"></a>

## `streetPrefixFeminineShort`

`streetPrefixFeminineShort` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefixFeminineShort() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixFeminineShort() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixFeminineShort()
print(type(value).__name__, value)
```

<a id="faker-streetprefixlong"></a>

## `streetPrefixLong`

`streetPrefixLong` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefixLong() -> str
```

Firma real para `el_GR` (Faker 40.83.0):

```text
fake.streetPrefixLong() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `el_GR`, `id_ID`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.streetPrefixLong()
print(type(value).__name__, value)
```

<a id="faker-streetprefixmasculine"></a>

## `streetPrefixMasculine`

`streetPrefixMasculine` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefixMasculine() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixMasculine() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixMasculine()
print(type(value).__name__, value)
```

<a id="faker-streetprefixmasculineshort"></a>

## `streetPrefixMasculineShort`

`streetPrefixMasculineShort` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefixMasculineShort() -> str
```

Firma real para `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixMasculineShort() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixMasculineShort()
print(type(value).__name__, value)
```

<a id="faker-streetprefixshort"></a>

## `streetPrefixShort`

`streetPrefixShort` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetPrefixShort() -> str
```

Firma real para `el_GR` (Faker 40.83.0):

```text
fake.streetPrefixShort() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `el_GR`, `id_ID`, `pl_PL`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.streetPrefixShort()
print(type(value).__name__, value)
```

<a id="faker-streetprocer"></a>

## `streetProcer`

`streetProcer` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetProcer() -> str
```

Firma real para `es_AR` (Faker 40.83.0):

```text
fake.streetProcer() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.streetProcer()
print(type(value).__name__, value)
```

<a id="faker-streetprovince"></a>

## `streetProvince`

`streetProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetProvince() -> str
```

Firma real para `es_AR` (Faker 40.83.0):

```text
fake.streetProvince() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.streetProvince()
print(type(value).__name__, value)
```

<a id="faker-streetsuffix"></a>

## `streetSuffix`

`streetSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetSuffix() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.streetSuffix() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.streetSuffix()
print(type(value).__name__, value)
```

<a id="faker-streetsuffixlong"></a>

## `streetSuffixLong`

`streetSuffixLong` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetSuffixLong() -> str
```

Firma real para `cs_CZ` (Faker 40.83.0):

```text
fake.streetSuffixLong() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.83.0. Locales de ejemplo: `cs_CZ`, `de`, `de_AT`, `de_DE`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.streetSuffixLong()
print(type(value).__name__, value)
```

<a id="faker-streetsuffixshort"></a>

## `streetSuffixShort`

`streetSuffixShort` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetSuffixShort() -> str
```

Firma real para `cs_CZ` (Faker 40.83.0):

```text
fake.streetSuffixShort() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.83.0. Locales de ejemplo: `cs_CZ`, `de`, `de_AT`, `de_DE`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.streetSuffixShort()
print(type(value).__name__, value)
```

<a id="faker-streettitle"></a>

## `streetTitle`

`streetTitle` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def streetTitle() -> str
```

Firma real para `he_IL` (Faker 40.83.0):

```text
fake.streetTitle() -> str
```

Disponibilidad comprobada: 4 locales en Faker 40.83.0. Locales de ejemplo: `he_IL`, `ka_GE`, `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="he_IL", seed=7).fake
value = fake.streetTitle()
print(type(value).__name__, value)
```

<a id="faker-subdivisionblocknumber"></a>

## `subdivisionBlockNumber`

`subdivisionBlockNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subdivisionBlockNumber() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.subdivisionBlockNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionBlockNumber()
print(type(value).__name__, value)
```

<a id="faker-subdivisionlotnumber"></a>

## `subdivisionLotNumber`

`subdivisionLotNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subdivisionLotNumber() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.subdivisionLotNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionLotNumber()
print(type(value).__name__, value)
```

<a id="faker-subdivisionname"></a>

## `subdivisionName`

`subdivisionName` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subdivisionName() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.subdivisionName() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionName()
print(type(value).__name__, value)
```

<a id="faker-subdivisionnamesuffix"></a>

## `subdivisionNameSuffix`

`subdivisionNameSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subdivisionNameSuffix() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.subdivisionNameSuffix() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-subdivisionunitnumber"></a>

## `subdivisionUnitNumber`

`subdivisionUnitNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subdivisionUnitNumber() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.subdivisionUnitNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionUnitNumber()
print(type(value).__name__, value)
```

<a id="faker-substreet"></a>

## `subStreet`

`subStreet` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subStreet() -> str
```

Firma real para `vi_VN` (Faker 40.83.0):

```text
fake.subStreet() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.subStreet()
print(type(value).__name__, value)
```

<a id="faker-substreetprefix"></a>

## `subStreetPrefix`

`subStreetPrefix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def subStreetPrefix() -> str
```

Firma real para `vi_VN` (Faker 40.83.0):

```text
fake.subStreetPrefix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.subStreetPrefix()
print(type(value).__name__, value)
```

<a id="faker-suffix"></a>

## `suffix`

`suffix` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def suffix() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.suffix() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffix()
print(type(value).__name__, value)
```

<a id="faker-suffixfemale"></a>

## `suffixFemale`

`suffixFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def suffixFemale() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.suffixFemale() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffixFemale()
print(type(value).__name__, value)
```

<a id="faker-suffixmale"></a>

## `suffixMale`

`suffixMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def suffixMale() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.suffixMale() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffixMale()
print(type(value).__name__, value)
```

<a id="faker-suffixnonbinary"></a>

## `suffixNonbinary`

`suffixNonbinary` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def suffixNonbinary() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.suffixNonbinary() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffixNonbinary()
print(type(value).__name__, value)
```

<a id="faker-sunmobilenumber"></a>

## `sunMobileNumber`

`sunMobileNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def sunMobileNumber() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.sunMobileNumber() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.sunMobileNumber()
print(type(value).__name__, value)
```

<a id="faker-sunmobilenumberprefix"></a>

## `sunMobileNumberPrefix`

`sunMobileNumberPrefix` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def sunMobileNumberPrefix() -> str
```

Firma real para `en_PH` (Faker 40.83.0):

```text
fake.sunMobileNumberPrefix() -> str
```

Disponibilidad comprobada: 3 locales en Faker 40.83.0. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.sunMobileNumberPrefix()
print(type(value).__name__, value)
```

<a id="faker-swift"></a>

## `swift`

`swift` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def swift(length: int | None=..., primary: bool=..., use_dataset: bool=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.swift(length: int | None = None, primary: bool = False, use_dataset: bool = False) -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 104 más:

```text
fake.swift(length: int | None = None, primary: bool = False, use_dataset: bool = False) -> str
```

`bn_BD`:

```text
fake.swift(length: int | None = None, primary: bool = False, use_dataset: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |
| `primary` | En SWIFT de 11 caracteres usa la sede principal con sufijo XXX. |
| `use_dataset` | Utiliza códigos SWIFT del dataset local si existen; si faltan genera componentes aleatorios. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.swift()
print(type(value).__name__, value)
```

<a id="faker-swift11"></a>

## `swift11`

`swift11` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def swift11(primary: bool=..., use_dataset: bool=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.swift11(primary: bool = False, use_dataset: bool = False) -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 104 más:

```text
fake.swift11(primary: bool = False, use_dataset: bool = False) -> str
```

`bn_BD`:

```text
fake.swift11(primary: bool = False, use_dataset: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `primary` | En SWIFT de 11 caracteres usa la sede principal con sufijo XXX. |
| `use_dataset` | Utiliza códigos SWIFT del dataset local si existen; si faltan genera componentes aleatorios. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.swift11()
print(type(value).__name__, value)
```

<a id="faker-swift8"></a>

## `swift8`

`swift8` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def swift8(use_dataset: bool=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.swift8(use_dataset: bool = False) -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 104 más:

```text
fake.swift8(use_dataset: bool = False) -> str
```

`bn_BD`:

```text
fake.swift8(use_dataset: bool = True) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `use_dataset` | Utiliza códigos SWIFT del dataset local si existen; si faltan genera componentes aleatorios. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.swift8()
print(type(value).__name__, value)
```

<a id="faker-tambon"></a>

## `tambon`

`tambon` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def tambon() -> str
```

Firma real para `th_TH` (Faker 40.83.0):

```text
fake.tambon() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.tambon()
print(type(value).__name__, value)
```

<a id="faker-tar"></a>

## `tar`

Genera bytes de un archivo TAR en memoria, con tamaño/número de archivos y compresión configurables. No escribe al disco.

Contrato tipado de Orionis:

```text
def tar(uncompressed_size: int=..., num_files: int=..., min_file_size: int=..., compression: str | None=...) -> bytes
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.tar(uncompressed_size: int = 65536, num_files: int = 1, min_file_size: int = 4096, compression: str | None = None) -> bytes
```

| Parámetro | Propósito |
| --- | --- |
| `uncompressed_size` | Tamaño total sin comprimir en bytes. |
| `num_files` | Número de archivos dentro del contenedor. |
| `min_file_size` | Tamaño mínimo en bytes por archivo. |
| `compression` | Algoritmo nativo de compresión o None. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.tar(uncompressed_size=128, min_file_size=64, num_files=1)
print(type(value).__name__, len(value))
```

<a id="faker-telephonenumber"></a>

## `telephoneNumber`

`telephoneNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def telephoneNumber() -> str
```

Firma real para `ar_AE` (Faker 40.83.0):

```text
fake.telephoneNumber() -> str
```

Disponibilidad comprobada: 5 locales en Faker 40.83.0. Locales de ejemplo: `ar_AE`, `ar_DZ`, `ar_JO`, `ar_PS`, `fr_DZ`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.telephoneNumber()
print(type(value).__name__, value)
```

<a id="faker-telephoneprovidercode"></a>

## `telephoneProviderCode`

`telephoneProviderCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def telephoneProviderCode() -> str
```

Firma real para `ar_AE` (Faker 40.83.0):

```text
fake.telephoneProviderCode() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ar_AE`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.telephoneProviderCode()
print(type(value).__name__, value)
```

<a id="faker-tereoending"></a>

## `teReoEnding`

`teReoEnding` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def teReoEnding() -> str
```

Firma real para `en_NZ` (Faker 40.83.0):

```text
fake.teReoEnding() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.teReoEnding()
print(type(value).__name__, value)
```

<a id="faker-tereofirst"></a>

## `teReoFirst`

`teReoFirst` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def teReoFirst() -> str
```

Firma real para `en_NZ` (Faker 40.83.0):

```text
fake.teReoFirst() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.teReoFirst()
print(type(value).__name__, value)
```

<a id="faker-tereopart"></a>

## `teReoPart`

`teReoPart` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def teReoPart() -> str
```

Firma real para `en_NZ` (Faker 40.83.0):

```text
fake.teReoPart() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.teReoPart()
print(type(value).__name__, value)
```

<a id="faker-text"></a>

## `text`

`text` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def text(max_nb_chars: int=..., ext_word_list: Sequence[str] | None=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.text(max_nb_chars: int = 200, ext_word_list: Sequence[str] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `max_nb_chars` | Máximo de caracteres del texto solicitado. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.text(max_nb_chars=80)
print(type(value).__name__, value)
```

<a id="faker-texts"></a>

## `texts`

`texts` genera texto simulado para contenido y formularios.

Contrato tipado de Orionis:

```text
def texts(nb_texts: int=..., max_nb_chars: int=..., ext_word_list: Sequence[str] | None=...) -> list[str]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.texts(nb_texts: int = 3, max_nb_chars: int = 200, ext_word_list: Sequence[str] | None = None) -> List[str]
```

| Parámetro | Propósito |
| --- | --- |
| `nb_texts` | Número de textos a devolver. |
| `max_nb_chars` | Máximo de caracteres del texto solicitado. |
| `ext_word_list` | Vocabulario alternativo o None para el nativo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.texts(nb_texts=2, max_nb_chars=80)
print(type(value).__name__, value)
```

<a id="faker-time"></a>

## `time`

`time` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def time(pattern: str=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.time(pattern: str = '%H:%M:%S', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

Variantes reales por locale:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` y 103 más:

```text
fake.time(pattern: str = '%H:%M:%S', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

`th`, `th_TH`:

```text
fake.time(pattern: str = '%H:%M:%S', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, thai_digit: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `pattern` | Patrón de formato aceptado por el proveedor. |
| `end_datetime` | Límite final datetime del intervalo. |
| `thai_digit` | Usa dígitos tailandeses en la representación del proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.time()
print(type(value).__name__, value)
```

<a id="faker-timedelta"></a>

## `timeDelta`


Genera una duración `datetime.timedelta` dentro del extremo seleccionado. Representa tiempo transcurrido, no una fecha ni una zona horaria.

Contrato tipado de Orionis:

```text
def timeDelta(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.timedelta
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.timeDelta(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.timedelta
```

| Parámetro | Propósito |
| --- | --- |
| `end_datetime` | Límite final datetime del intervalo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.timeDelta()
print(type(value).__name__, value)
```

<a id="faker-timeobject"></a>

## `timeObject`


Genera un objeto `datetime.time` para una hora del día. Utiliza `time` si necesitas texto formateado.

Contrato tipado de Orionis:

```text
def timeObject(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.time
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.timeObject(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.time
```

| Parámetro | Propósito |
| --- | --- |
| `end_datetime` | Límite final datetime del intervalo. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.timeObject()
print(type(value).__name__, value)
```

<a id="faker-timeseries"></a>

## `timeSeries`

Genera un iterador de pares (datetime, valor). El ejemplo lo consume con list y usa precision en segundos para acotar los puntos.

Contrato tipado de Orionis:

```text
def timeSeries(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., precision: float | None=..., distrib: Callable[[datetime.datetime], float] | None=..., tzinfo: datetime.tzinfo | None=...) -> Iterator[tuple[datetime.datetime, Any]]
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.timeSeries(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30d', end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'now', precision: float | None = None, distrib: Callable[[datetime.datetime], float] | None = None, tzinfo: datetime.tzinfo | None = None) -> Iterator[Tuple[datetime.datetime, Any]]
```

| Parámetro | Propósito |
| --- | --- |
| `start_date` | Extremo inicial: fecha/hora, intervalo relativo o formato admitido por el proveedor. |
| `end_date` | Extremo final de fecha/hora o intervalo relativo. |
| `precision` | Intervalo de puntos de la serie temporal en segundos. |
| `distrib` | Callable que calcula el valor para cada datetime. |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC, datetime

fake = SampleFactory(locale="en_US", seed=7).fake
value = list(fake.timeSeries(start_date=datetime(2026, 1, 1, tzinfo=UTC), end_date=datetime(2026, 1, 3, tzinfo=UTC), precision=86400, tzinfo=UTC))
print(type(value).__name__, value)
```

<a id="faker-timezone"></a>

## `timezone`


Selecciona el nombre de una zona horaria IANA como texto. No cambia la configuración de la aplicación ni convierte un datetime existente.

Contrato tipado de Orionis:

```text
def timezone() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.timezone() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.timezone()
print(type(value).__name__, value)
```

<a id="faker-tin"></a>

## `tin`

`tin` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def tin() -> str
```

Firma real para `el_GR` (Faker 40.83.0):

```text
fake.tin() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `el_GR`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.tin()
print(type(value).__name__, value)
```

<a id="faker-tld"></a>

## `tld`

`tld` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def tld() -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.tld() -> str
```

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.tld()
print(type(value).__name__, value)
```

<a id="faker-tollnumber"></a>

## `tollNumber`

`tollNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def tollNumber() -> str
```

Firma real para `ar_AE` (Faker 40.83.0):

```text
fake.tollNumber() -> str
```

Disponibilidad comprobada: 2 locales en Faker 40.83.0. Locales de ejemplo: `ar_AE`, `ar_PS`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.tollNumber()
print(type(value).__name__, value)
```

<a id="faker-town"></a>

## `town`

`town` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def town() -> str
```

Firma real para `bn_BD` (Faker 40.83.0):

```text
fake.town() -> str
```

Disponibilidad comprobada: 4 locales en Faker 40.83.0. Locales de ejemplo: `bn_BD`, `en_BD`, `ja_JP`, `ko_KR`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.town()
print(type(value).__name__, value)
```

<a id="faker-townsuffix"></a>

## `townSuffix`

`townSuffix` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def townSuffix() -> str
```

Firma real para `ko_KR` (Faker 40.83.0):

```text
fake.townSuffix() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.townSuffix()
print(type(value).__name__, value)
```

<a id="faker-traditionalmonthname"></a>

## `traditionalMonthName`

`traditionalMonthName` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def traditionalMonthName() -> str
```

Firma real para `ja_JP` (Faker 40.83.0):

```text
fake.traditionalMonthName() -> str
```

Disponibilidad comprobada: 1 locales en Faker 40.83.0. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.traditionalMonthName()
print(type(value).__name__, value)
```

<a id="faker-tsv"></a>

## `tsv`


Genera filas de texto separadas por tabulaciones, con cabeceras opcionales y formatos de columna basados en proveedores. Devuelve texto sin escribir un archivo.

Contrato tipado de Orionis:

```text
def tsv(header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=...) -> str
```

Firma real para `en_US` (Faker 40.83.0):

```text
fake.tsv(header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `header` | Encabezados de columnas o None para omitirlos. |
| `data_columns` | Definición de estructura, columnas o tokens generadores. |
| `num_rows` | Cantidad de filas de datos serializados. |
| `include_row_ids` | Añade identificador secuencial de fila. |

Disponibilidad comprobada: 111 locales en Faker 40.83.0. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.tsv(num_rows=2)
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
