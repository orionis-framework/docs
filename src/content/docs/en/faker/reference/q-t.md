---
title: "Faker: providers Q–T"
description: "Signatures, parameters, locales and examples for providers Q-T."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


This Q-T reference covers **145 names**. The full catalog has **695 names**, including 688 typed provider methods (707 declarations with overloads) and 7 dynamic backend helpers. The typed signatures come from **Orionis 1.21.0**. Runtime signatures and availability were checked with **Faker 40.83.0** across 111 locales.

In an existing factory, use `self.fake`; in a service, use an owned `Fake` generator as in the [current project’s preview](/en/faker#generate-data-from-the-current-service-and-controller). Each entry uses `SampleFactory` only as a verification-fixture alias. Retain the entry’s explicit locale and choose providers available in the installed backend. Using Faker in the application requires no new model, migration or dependency version.

## Catalog index

[A-D](/en/faker/reference/a-d) · [E-H](/en/faker/reference/e-h) · [I-L](/en/faker/reference/i-l) · [M-P](/en/faker/reference/m-p) · [Q-T](/en/faker/reference/q-t) · [U-Z](/en/faker/reference/u-z)

<a id="faker-randomchoices"></a>

## `randomChoices`


Select `length` elements with replacement: results can repeat. An `OrderedDict` can supply relative weights.

Orionis typed contract:

```text
def randomChoices(elements: Collection[T] | OrderedDict[T, float], length: int | None=...) -> Sequence[T]
def randomChoices(*, length: int | None=...) -> Sequence[str]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomChoices(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c'), length: int | None = None) -> Sequence[~T]
```

| Parameter | Purpose |
| --- | --- |
| `elements` | Value population; OrderedDict can represent weights. |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomChoices(elements=("draft", "published"), length=4)
print(type(value).__name__, value)
```

<a id="faker-randomcompanyacronym"></a>

## `randomCompanyAcronym`

`randomCompanyAcronym` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomCompanyAcronym() -> str
```

Actual signature for `es_ES` (Faker 40.83.0):

```text
fake.randomCompanyAcronym() -> str
```

Verified availability: 5 locales in Faker 40.83.0. Example locales: `es_ES`, `en_PH`, `es`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.randomCompanyAcronym()
print(type(value).__name__, value)
```

<a id="faker-randomcompanyadjective"></a>

## `randomCompanyAdjective`

`randomCompanyAdjective` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomCompanyAdjective() -> str
```

Actual signature for `es_ES` (Faker 40.83.0):

```text
fake.randomCompanyAdjective() -> str
```

Verified availability: 5 locales in Faker 40.83.0. Example locales: `es_ES`, `en_PH`, `es`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.randomCompanyAdjective()
print(type(value).__name__, value)
```

<a id="faker-randomcompanynounchain"></a>

## `randomCompanyNounChain`

`randomCompanyNounChain` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomCompanyNounChain() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.randomCompanyNounChain() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.randomCompanyNounChain()
print(type(value).__name__, value)
```

<a id="faker-randomcompanyproduct"></a>

## `randomCompanyProduct`

`randomCompanyProduct` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomCompanyProduct() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.randomCompanyProduct() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.randomCompanyProduct()
print(type(value).__name__, value)
```

<a id="faker-randomdigit"></a>

## `randomDigit`


Return one integer digit from 0 through 9.

Orionis typed contract:

```text
def randomDigit() -> int
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomDigit() -> int
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigit()
print(type(value).__name__, value)
```

<a id="faker-randomdigitabovetwo"></a>

## `randomDigitAboveTwo`


Return one integer digit from 2 through 9, including 2 despite the method's name.

Orionis typed contract:

```text
def randomDigitAboveTwo() -> int
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomDigitAboveTwo() -> int
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitAboveTwo()
print(type(value).__name__, value)
```

<a id="faker-randomdigitnotnull"></a>

## `randomDigitNotNull`


Return one nonzero integer digit from 1 through 9.

Orionis typed contract:

```text
def randomDigitNotNull() -> int
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomDigitNotNull() -> int
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitNotNull()
print(type(value).__name__, value)
```

<a id="faker-randomdigitnotnullorempty"></a>

## `randomDigitNotNullOrEmpty`


Return a digit from 1 through 9 or an empty string. The empty string is selected with probability 50%, so the result is not always an integer.

Orionis typed contract:

```text
def randomDigitNotNullOrEmpty() -> int | str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomDigitNotNullOrEmpty() -> int | str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitNotNullOrEmpty()
print(type(value).__name__, value)
```

<a id="faker-randomdigitorempty"></a>

## `randomDigitOrEmpty`


Return a digit from 0 through 9 or an empty string, with probability 50% for the empty string.

Orionis typed contract:

```text
def randomDigitOrEmpty() -> int | str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomDigitOrEmpty() -> int | str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomDigitOrEmpty()
print(type(value).__name__, value)
```

<a id="faker-randomelement"></a>

## `randomElement`

Selects an element from the population; OrderedDict supports weights. Omission uses provider defaults.

Orionis typed contract:

```text
def randomElement(elements: Collection[T] | OrderedDict[T, float]) -> T
def randomElement() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomElement(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c')) -> ~T
```

| Parameter | Purpose |
| --- | --- |
| `elements` | Value population; OrderedDict can represent weights. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomElement()
print(type(value).__name__, value)
```

<a id="faker-randomelements"></a>

## `randomElements`


Select a list from the supplied population. `unique=True` prevents replacement; otherwise results can repeat. With no explicit length, the backend chooses a length.

Orionis typed contract:

```text
def randomElements(elements: Collection[T] | OrderedDict[T, float], length: int | None=..., unique: bool=..., use_weighting: bool | None=...) -> Sequence[T]
def randomElements(*, length: int | None=..., unique: bool=..., use_weighting: bool | None=...) -> Sequence[str]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomElements(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c'), length: int | None = None, unique: bool = False, use_weighting: bool | None = None) -> Sequence[~T]
```

| Parameter | Purpose |
| --- | --- |
| `elements` | Value population; OrderedDict can represent weights. |
| `length` | Value length/size; units depend on this provider. |
| `unique` | Requests nonrepeating selections within this call. |
| `use_weighting` | Enables weighting where supported. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomElements(elements=("draft", "published", "archived"), length=2, unique=True)
print(type(value).__name__, value)
```

<a id="faker-randomgoodserviceadjective"></a>

## `randomGoodServiceAdjective`

`randomGoodServiceAdjective` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomGoodServiceAdjective() -> str
```

Actual signature for `fil_PH` (Faker 40.83.0):

```text
fake.randomGoodServiceAdjective() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomGoodServiceAdjective()
print(type(value).__name__, value)
```

<a id="faker-randomgoodserviceadjectivechain"></a>

## `randomGoodServiceAdjectiveChain`

`randomGoodServiceAdjectiveChain` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomGoodServiceAdjectiveChain() -> str
```

Actual signature for `fil_PH` (Faker 40.83.0):

```text
fake.randomGoodServiceAdjectiveChain() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomGoodServiceAdjectiveChain()
print(type(value).__name__, value)
```

<a id="faker-randomint"></a>

## `randomInt`


Return an integer from `range(min, max + 1, step)`: `max` is only reachable when aligned with a step starting at `min`. It uses the seeded pseudo-random generator, not a cryptographic generator.

Orionis typed contract:

```text
def randomInt(min: int=..., max: int=..., step: int=...) -> int
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomInt(min: int = 0, max: int = 9999, step: int = 1) -> int
```

| Parameter | Purpose |
| --- | --- |
| `min` | Inclusive lower bound. |
| `max` | Inclusive upper bound. |
| `step` | Integer selection step. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomInt(min=10, max=30, step=5)
print(type(value).__name__, value)
```

<a id="faker-randomizenbelements"></a>

## `randomizeNbElements`


Randomize a count around `number`: by default the range is 60–140%. `le`/`ge` constrain the count to at most/at least `number`, and `min`/`max` apply final bounds. If both `le` and `ge` are true, it returns `number` directly and ignores those bounds.

Orionis typed contract:

```text
def randomizeNbElements(number: int=..., le: bool=..., ge: bool=..., min: int | None=..., max: int | None=...) -> int
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomizeNbElements(number: int = 10, le: bool = False, ge: bool = False, min: int | None = None, max: int | None = None) -> int
```

| Parameter | Purpose |
| --- | --- |
| `number` | Reference count varied by randomizeNbElements. |
| `le` | Prevents results above number in randomizeNbElements. |
| `ge` | Prevents results below number in randomizeNbElements. |
| `min` | Inclusive lower bound. |
| `max` | Inclusive upper bound. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomizeNbElements(number=10, min=1, max=20)
print(type(value).__name__, value)
```

<a id="faker-randomletter"></a>

## `randomLetter`


Return one ASCII letter from a–z or A–Z.

Orionis typed contract:

```text
def randomLetter() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomLetter() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomLetter()
print(type(value).__name__, value)
```

<a id="faker-randomletters"></a>

## `randomLetters`


Return a list containing `length` ASCII letters. Unlike `randomLetter`, this returns a sequence.

Orionis typed contract:

```text
def randomLetters(length: int=...) -> Sequence[str]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomLetters(length: int = 16) -> Sequence[str]
```

| Parameter | Purpose |
| --- | --- |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomLetters()
print(type(value).__name__, value)
```

<a id="faker-randomlowercaseletter"></a>

## `randomLowercaseLetter`


Return one lowercase ASCII letter from a through z.

Orionis typed contract:

```text
def randomLowercaseLetter() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomLowercaseLetter() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomLowercaseLetter()
print(type(value).__name__, value)
```

<a id="faker-randomnamecomplements"></a>

## `randomNameComplements`

`randomNameComplements` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomNameComplements() -> str
```

Actual signature for `es_ES` (Faker 40.83.0):

```text
fake.randomNameComplements() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.randomNameComplements()
print(type(value).__name__, value)
```

<a id="faker-randomnounishgoodtrait"></a>

## `randomNounIshGoodTrait`

`randomNounIshGoodTrait` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomNounIshGoodTrait() -> str
```

Actual signature for `fil_PH` (Faker 40.83.0):

```text
fake.randomNounIshGoodTrait() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomNounIshGoodTrait()
print(type(value).__name__, value)
```

<a id="faker-randomnumber"></a>

## `randomNumber`


Generate a nonnegative integer with up to `digits` digits. `fix_len=True` requires the exact digit count; leading zeros are not retained in an integer.

Orionis typed contract:

```text
def randomNumber(digits: int | None=..., fix_len: bool=...) -> int
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomNumber(digits: int | None = None, fix_len: bool = False) -> int
```

| Parameter | Purpose |
| --- | --- |
| `digits` | Number of result digits. |
| `fix_len` | Requires exact digit length. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomNumber(digits=4, fix_len=True)
print(type(value).__name__, value)
```

<a id="faker-randomobjectname"></a>

## `randomObjectName`

`randomObjectName` generates auxiliary test values and structures; return shape depends on the method.

Orionis typed contract:

```text
def randomObjectName() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.randomObjectName() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.randomObjectName()
print(type(value).__name__, value)
```

<a id="faker-randomobjectofconcern"></a>

## `randomObjectOfConcern`

`randomObjectOfConcern` generates company names and expressions for test entities.

Orionis typed contract:

```text
def randomObjectOfConcern() -> str
```

Actual signature for `fil_PH` (Faker 40.83.0):

```text
fake.randomObjectOfConcern() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="fil_PH", seed=7).fake
value = fake.randomObjectOfConcern()
print(type(value).__name__, value)
```

<a id="faker-randomsample"></a>

## `randomSample`


Select a sample without replacement. Requesting more items than the available population raises `ValueError`.

Orionis typed contract:

```text
def randomSample(elements: Collection[T] | OrderedDict[T, float], length: int | None=...) -> Sequence[T]
def randomSample(*, length: int | None=...) -> Sequence[str]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomSample(elements: Collection[~T] | collections.OrderedDict[~T, float] = ('a', 'b', 'c'), length: int | None = None) -> Sequence[~T]
```

| Parameter | Purpose |
| --- | --- |
| `elements` | Value population; OrderedDict can represent weights. |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomSample(elements=("draft", "published", "archived"), length=2)
print(type(value).__name__, value)
```

<a id="faker-randomuppercaseletter"></a>

## `randomUppercaseLetter`


Return one uppercase ASCII letter from A through Z.

Orionis typed contract:

```text
def randomUppercaseLetter() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.randomUppercaseLetter() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.randomUppercaseLetter()
print(type(value).__name__, value)
```

<a id="faker-rcsnumber"></a>

## `rcsNumber`

`rcsNumber` generates company names and expressions for test entities.

Orionis typed contract:

```text
def rcsNumber(city: str=..., letter: str=..., siren: str=...) -> str
```

Actual signature for `fr_CH` (Faker 40.83.0):

```text
fake.rcsNumber(city: str = '', letter: str = '', siren: str = '') -> str
```

| Parameter | Purpose |
| --- | --- |
| `city` | City used in the company registry number. |
| `letter` | Letter used in the simulated company registry number. |
| `siren` | SIREN incorporated into the RCS registry number. |

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.rcsNumber()
print(type(value).__name__, value)
```

<a id="faker-rdnumber"></a>

## `rdNumber`

`rdNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def rdNumber() -> str
```

Actual signature for `en_NZ` (Faker 40.83.0):

```text
fake.rdNumber() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.rdNumber()
print(type(value).__name__, value)
```

<a id="faker-realcityname"></a>

## `realCityName`

`realCityName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def realCityName() -> str
```

Actual signature for `hu_HU` (Faker 40.83.0):

```text
fake.realCityName() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `hu_HU`.

```python
fake = SampleFactory(locale="hu_HU", seed=7).fake
value = fake.realCityName()
print(type(value).__name__, value)
```

<a id="faker-region"></a>

## `region`

`region` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def region() -> str
```

Actual signature for `es_ES` (Faker 40.83.0):

```text
fake.region() -> str
```

Verified availability: 8 locales in Faker 40.83.0. Example locales: `es_ES`, `el_GR`, `es`, `es_CL`, `fr_FR`, `pl_PL`, `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.region()
print(type(value).__name__, value)
```

<a id="faker-regioncode"></a>

## `regionCode`

`regionCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def regionCode() -> str
```

Actual signature for `es_CL` (Faker 40.83.0):

```text
fake.regionCode() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.regionCode()
print(type(value).__name__, value)
```

<a id="faker-registrationnumber"></a>

## `registrationNumber`

Generate an Indian vehicle registration number for a test record.

Orionis typed contract:

```text
def registrationNumber() -> str
```

Actual signature for `en_IN`:

```text
fake.registrationNumber() -> str
```

Verified availability: 1 locale. Example locale: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.registrationNumber()
print(type(value).__name__, value)
```

<a id="faker-regon"></a>

## `regon`


Generate a fictional Polish business registry number (REGON), not a company name.

Orionis typed contract:

```text
def regon() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.regon() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.regon()
print(type(value).__name__, value)
```

<a id="faker-rfc"></a>

## `rfc`

`rfc` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def rfc(natural: bool=...) -> str
```

Actual signature for `es_MX` (Faker 40.83.0):

```text
fake.rfc(natural: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `natural` | Selects a natural-person rather than legal-entity RFC. |

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.rfc()
print(type(value).__name__, value)
```

<a id="faker-rg"></a>

## `rg`

`rg` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def rg() -> str
```

Actual signature for `pt_BR` (Faker 40.83.0):

```text
fake.rg() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.rg()
print(type(value).__name__, value)
```

<a id="faker-rgbcolor"></a>

## `rgbColor`


Return comma-separated RGB channels as text, for example `255,0,0`; this is not a tuple of channel values.

Orionis typed contract:

```text
def rgbColor() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.rgbColor() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.rgbColor()
print(type(value).__name__, value)
```

<a id="faker-rgbcsscolor"></a>

## `rgbCssColor`


Return a CSS `rgb(...)` color string ready for a test style value.

Orionis typed contract:

```text
def rgbCssColor() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.rgbCssColor() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.rgbCssColor()
print(type(value).__name__, value)
```

<a id="faker-rif"></a>

## `rif`

Generate a fictional Venezuelan fiscal information registry identifier (RIF). `rif_type` selects the taxpayer prefix (`V`, `E`, `J`, `P` or `G`); `None` lets the provider select one. Invalid prefixes raise `ValueError`.

Orionis typed contract:

```text
def rif(rif_type: str | None=...) -> str
```

Actual signature for `es_VE` (Faker 40.83.0):

```text
fake.rif(rif_type: str | None = None) -> str
```

Verified availability: 1 locale in Faker 40.83.0. Example locale: `es_VE`.

```python
fake = SampleFactory(locale="es_VE", seed=7).fake
value = fake.rif(rif_type="J")
print(type(value).__name__, value)
```

<a id="faker-ripeid"></a>

## `ripeId`

`ripeId` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ripeId() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.ripeId() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ripeId()
print(type(value).__name__, value)
```

<a id="faker-road"></a>

## `road`

`road` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def road() -> str
```

Actual signature for `ko_KR` (Faker 40.83.0):

```text
fake.road() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.road()
print(type(value).__name__, value)
```

<a id="faker-roadaddress"></a>

## `roadAddress`

`roadAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def roadAddress() -> str
```

Actual signature for `ko_KR` (Faker 40.83.0):

```text
fake.roadAddress() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.roadAddress()
print(type(value).__name__, value)
```

<a id="faker-roadname"></a>

## `roadName`

`roadName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def roadName() -> str
```

Actual signature for `es_CL` (Faker 40.83.0):

```text
fake.roadName() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `es_CL`, `ko_KR`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.roadName()
print(type(value).__name__, value)
```

<a id="faker-roadnumber"></a>

## `roadNumber`

`roadNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def roadNumber() -> str
```

Actual signature for `ko_KR` (Faker 40.83.0):

```text
fake.roadNumber() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.roadNumber()
print(type(value).__name__, value)
```

<a id="faker-roadsuffix"></a>

## `roadSuffix`

`roadSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def roadSuffix() -> str
```

Actual signature for `ko_KR` (Faker 40.83.0):

```text
fake.roadSuffix() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.roadSuffix()
print(type(value).__name__, value)
```

<a id="faker-romanizedname"></a>

## `romanizedName`

`romanizedName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def romanizedName() -> str
```

Actual signature for `ja_JP` (Faker 40.83.0):

```text
fake.romanizedName() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `ja_JP`, `zh_CN`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.romanizedName()
print(type(value).__name__, value)
```

<a id="faker-romanizednamefemale"></a>

## `romanizedNameFemale`

`romanizedNameFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def romanizedNameFemale() -> str
```

Actual signature for `ja_JP` (Faker 40.83.0):

```text
fake.romanizedNameFemale() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `ja_JP`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.romanizedNameFemale()
print(type(value).__name__, value)
```

<a id="faker-romanizednamemale"></a>

## `romanizedNameMale`

`romanizedNameMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def romanizedNameMale() -> str
```

Actual signature for `ja_JP` (Faker 40.83.0):

```text
fake.romanizedNameMale() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `ja_JP`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.romanizedNameMale()
print(type(value).__name__, value)
```

<a id="faker-rtocode"></a>

## `rtoCode`

Generate a code for an Indian regional transport office.

Orionis typed contract:

```text
def rtoCode() -> str
```

Actual signature for `en_IN`:

```text
fake.rtoCode() -> str
```

Verified availability: 1 locale. Example locale: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.rtoCode()
print(type(value).__name__, value)
```

<a id="faker-rut"></a>

## `rut`

`rut` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def rut(min: int=..., max: int=...) -> str
```

Actual signature for `es_CL` (Faker 40.83.0):

```text
fake.rut(min: int = 10, max: int = 99999999) -> str
```

| Parameter | Purpose |
| --- | --- |
| `min` | Inclusive lower bound. |
| `max` | Inclusive upper bound. |

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.rut()
print(type(value).__name__, value)
```

<a id="faker-rvnr"></a>

## `rvnr`

`rvnr` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def rvnr(birthdate: datetime.date | None=...) -> str
```

Actual signature for `de_DE` (Faker 40.83.0):

```text
fake.rvnr(birthdate: datetime.date | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `birthdate` | Birth date used when constructing the identifier. |

Verified availability: 2 locales in Faker 40.83.0. Example locales: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.rvnr()
print(type(value).__name__, value)
```

<a id="faker-safari"></a>

## `safari`

`safari` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def safari() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.safari() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safari()
print(type(value).__name__, value)
```

<a id="faker-safecolorname"></a>

## `safeColorName`

`safeColorName` generates colors and representations for interface data.

Orionis typed contract:

```text
def safeColorName() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.safeColorName() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeColorName()
print(type(value).__name__, value)
```

<a id="faker-safedomainname"></a>

## `safeDomainName`


Select a reserved example.com, example.net or example.org domain. Unlike an arbitrary generated domain, these are intended for documentation examples.

Orionis typed contract:

```text
def safeDomainName() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.safeDomainName() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeDomainName()
print(type(value).__name__, value)
```

<a id="faker-safeemail"></a>

## `safeEmail`


Generate an email using the reserved example.com, example.net or example.org domains. It returns text and does not send mail or register an account.

Orionis typed contract:

```text
def safeEmail() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.safeEmail() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeEmail()
print(type(value).__name__, value)
```

<a id="faker-safehexcolor"></a>

## `safeHexColor`

`safeHexColor` generates colors and representations for interface data.

Orionis typed contract:

```text
def safeHexColor() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.safeHexColor() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.safeHexColor()
print(type(value).__name__, value)
```

<a id="faker-sbn9"></a>

## `sbn9`

`sbn9` generates book codes for catalogs.

Orionis typed contract:

```text
def sbn9(separator: str=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.sbn9(separator: str = '-') -> str
```

| Parameter | Purpose |
| --- | --- |
| `separator` | Textual format separator. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sbn9()
print(type(value).__name__, value)
```

<a id="faker-secondaryaddress"></a>

## `secondaryAddress`

`secondaryAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def secondaryAddress() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.secondaryAddress() -> str
```

Verified availability: 65 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.secondaryAddress()
print(type(value).__name__, value)
```

<a id="faker-sectionnumber"></a>

## `sectionNumber`

`sectionNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def sectionNumber() -> str
```

Actual signature for `zh_TW` (Faker 40.83.0):

```text
fake.sectionNumber() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `zh_TW`, `zu_ZA`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.sectionNumber()
print(type(value).__name__, value)
```

<a id="faker-sentence"></a>

## `sentence`

`sentence` generates placeholder text for content and forms.

Orionis typed contract:

```text
def sentence(nb_words: int=..., variable_nb_words: bool=..., ext_word_list: Sequence[str] | None=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.sentence(nb_words: int = 6, variable_nb_words: bool = True, ext_word_list: Sequence[str] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `nb_words` | Target word count. |
| `variable_nb_words` | Allows variation around target word count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sentence()
print(type(value).__name__, value)
```

<a id="faker-sentences"></a>

## `sentences`

`sentences` generates placeholder text for content and forms.

Orionis typed contract:

```text
def sentences(nb: int=..., ext_word_list: Sequence[str] | None=...) -> list[str]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.sentences(nb: int = 3, ext_word_list: Sequence[str] | None = None) -> List[str]
```

| Parameter | Purpose |
| --- | --- |
| `nb` | Requested result count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sentences()
print(type(value).__name__, value)
```

<a id="faker-serialnumber"></a>

## `serialNumber`

`serialNumber` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def serialNumber() -> str
```

Actual signature for `ja_JP` (Faker 40.83.0):

```text
fake.serialNumber() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.serialNumber()
print(type(value).__name__, value)
```

<a id="faker-seriescode"></a>

## `seriesCode`

Generate the two-letter series of an Indian vehicle plate.

Orionis typed contract:

```text
def seriesCode() -> str
```

Actual signature for `en_IN`:

```text
fake.seriesCode() -> str
```

Verified availability: 1 locale. Example locale: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.seriesCode()
print(type(value).__name__, value)
```

<a id="faker-servicephonenumber"></a>

## `servicePhoneNumber`

`servicePhoneNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def servicePhoneNumber() -> str
```

Actual signature for `ar_AE` (Faker 40.83.0):

```text
fake.servicePhoneNumber() -> str
```

Verified availability: 4 locales in Faker 40.83.0. Example locales: `ar_AE`, `ar_JO`, `ar_PS`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.servicePhoneNumber()
print(type(value).__name__, value)
```

<a id="faker-setarguments"></a>

## `setArguments`

Configures one argument (group, argument, value), or replaces a group with a dict as the second argument despite its native str annotation. Returns None; other argument types raise ValueError.

Helper accessible through dynamic facade dispatch; not declared in `_ProviderMethods`.

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.setArguments(group: str, argument: str, value: Any | None = None) -> None
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
fake.setArguments("small", "min_value", 1)
fake.setArguments("small", "max_value", 3)
value = fake.parse("{{pyint:small}}")
print(type(value).__name__, value)
```

<a id="faker-settlement"></a>

## `settlement`

`settlement` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def settlement() -> str
```

Actual signature for `az_AZ` (Faker 40.83.0):

```text
fake.settlement() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.settlement()
print(type(value).__name__, value)
```

<a id="faker-settlementsuffix"></a>

## `settlementSuffix`

`settlementSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def settlementSuffix() -> str
```

Actual signature for `az_AZ` (Faker 40.83.0):

```text
fake.settlementSuffix() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.settlementSuffix()
print(type(value).__name__, value)
```

<a id="faker-sha1"></a>

## `sha1`

SHA-1 digest of random data for fixtures; not password hashing.

Orionis typed contract:

```text
def sha1() -> str
def sha1(raw_output: Literal[True]) -> bytes
def sha1(raw_output: Literal[False]) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.sha1(raw_output: bool = False) -> bytes | str
```

| Parameter | Purpose |
| --- | --- |
| `raw_output` | Requests binary/native output rather than usual text. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sha1()
print(type(value).__name__, value)
```

<a id="faker-sha256"></a>

## `sha256`

SHA-256 digest of random data for fixtures; not password hashing.

Orionis typed contract:

```text
def sha256() -> str
def sha256(raw_output: Literal[True]) -> bytes
def sha256(raw_output: Literal[False]) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.sha256(raw_output: bool = False) -> bytes | str
```

| Parameter | Purpose |
| --- | --- |
| `raw_output` | Requests binary/native output rather than usual text. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.sha256()
print(type(value).__name__, value)
```

<a id="faker-simpleprofile"></a>

## `simpleProfile`


Generate a dictionary with a basic username, name, sex, address, email and birthdate. It does not create an Orionis user or authentication identity.

Orionis typed contract:

```text
def simpleProfile(sex: Literal['M', 'F', 'X'] | None=...) -> dict[str, str | datetime.date | Literal['M', 'F', 'X']]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.simpleProfile(sex: Literal['M', 'F', 'X'] | None = None) -> Dict[str, str | datetime.date | Literal['M', 'F', 'X']]
```

| Parameter | Purpose |
| --- | --- |
| `sex` | Sex selection using supported locale-specific values. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.simpleProfile()
print(type(value).__name__, value)
```

<a id="faker-singleseriescode"></a>

## `singleSeriesCode`

Generate a one-letter series for an Indian vehicle plate.

Orionis typed contract:

```text
def singleSeriesCode() -> str
```

Actual signature for `en_IN`:

```text
fake.singleSeriesCode() -> str
```

Verified availability: 1 locale. Example locale: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.singleSeriesCode()
print(type(value).__name__, value)
```

<a id="faker-siren"></a>

## `siren`


Generate a fictional French nine-digit company registration number (SIREN) in the provider's format.

Orionis typed contract:

```text
def siren() -> str
```

Actual signature for `fr_CH` (Faker 40.83.0):

```text
fake.siren() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.siren()
print(type(value).__name__, value)
```

<a id="faker-siret"></a>

## `siret`


Generate a fictional French fourteen-digit establishment identifier (SIRET), combining SIREN and establishment components.

Orionis typed contract:

```text
def siret(max_sequential_digits: int=...) -> str
```

Actual signature for `fr_CH` (Faker 40.83.0):

```text
fake.siret(max_sequential_digits: int = 2) -> str
```

| Parameter | Purpose |
| --- | --- |
| `max_sequential_digits` | Maximum SIRET sequential digits, from 1 to 4; invalid values normalize to 2. |

Verified availability: 2 locales in Faker 40.83.0. Example locales: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.siret()
print(type(value).__name__, value)
```

<a id="faker-slug"></a>

## `slug`

`slug` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def slug(value: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.slug(value: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `value` | Source text normalized into a slug. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.slug()
print(type(value).__name__, value)
```

<a id="faker-smartmobilenumber"></a>

## `smartMobileNumber`

`smartMobileNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def smartMobileNumber() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.smartMobileNumber() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.smartMobileNumber()
print(type(value).__name__, value)
```

<a id="faker-smartmobilenumberprefix"></a>

## `smartMobileNumberPrefix`

`smartMobileNumberPrefix` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def smartMobileNumberPrefix() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.smartMobileNumberPrefix() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.smartMobileNumberPrefix()
print(type(value).__name__, value)
```

<a id="faker-snils"></a>

## `snils`


Generate a fictional Russian SNILS social insurance identifier, not a company name.

Orionis typed contract:

```text
def snils() -> str
```

Actual signature for `ru_RU` (Faker 40.83.0):

```text
fake.snils() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.snils()
print(type(value).__name__, value)
```

<a id="faker-spaceobjectname"></a>

## `spaceObjectName`


Select a localized name for a celestial object as text.

Orionis typed contract:

```text
def spaceObjectName() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.spaceObjectName() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.spaceObjectName()
print(type(value).__name__, value)
```

<a id="faker-specialcode"></a>

## `specialCode`

`specialCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def specialCode() -> str
```

Actual signature for `es_CL` (Faker 40.83.0):

```text
fake.specialCode() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.specialCode()
print(type(value).__name__, value)
```

<a id="faker-ssn"></a>

## `ssn`

`ssn` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def ssn(taxpayer_identification_number_type: str=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.ssn(taxpayer_identification_number_type: str = 'SSN') -> str
```

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` and 45 more:

```text
fake.ssn(taxpayer_identification_number_type: str = 'SSN') -> str
```

`es_CO`, `es_ES`, `ar_DZ`, `az_AZ`, `bg_BG`, `bn_BD` and 45 more:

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

| Parameter | Purpose |
| --- | --- |
| `taxpayer_identification_number_type` | Locale-specific taxpayer identifier kind; en_US defaults to SSN. |
| `birthdate` | Birth date used when constructing the identifier. |
| `min_age` | Minimum age of the localized identifier holder. |
| `max_age` | Maximum age of the localized identifier holder. |
| `artificial` | Selects the artificial identifier marker where supported by the locale. |
| `dob` | Birth date used to form the localized identifier. |
| `gender` | Gender selection using supported locale-specific values. |
| `long` | Requests the long localized identifier variant. |
| `dash` | Includes a hyphen in the identifier representation. |
| `birthday` | Reference birth date for the passport. |
| `area_code` | Area code used to form the localized identifier. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ssn()
print(type(value).__name__, value)
```

<a id="faker-sss"></a>

## `sss`

`sss` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def sss() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.sss() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.sss()
print(type(value).__name__, value)
```

<a id="faker-standalonebuildingnumber"></a>

## `standaloneBuildingNumber`

`standaloneBuildingNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def standaloneBuildingNumber() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.standaloneBuildingNumber() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.standaloneBuildingNumber()
print(type(value).__name__, value)
```

<a id="faker-standardlicenseplate"></a>

## `standardLicensePlate`

Generate an Indian vehicle plate in the standard format.

Orionis typed contract:

```text
def standardLicensePlate() -> str
```

Actual signature for `en_IN`:

```text
fake.standardLicensePlate() -> str
```

Verified availability: 1 locale. Example locale: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.standardLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-startdigit"></a>

## `startDigit`

`startDigit` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def startDigit() -> str
```

Actual signature for `az_AZ` (Faker 40.83.0):

```text
fake.startDigit() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.startDigit()
print(type(value).__name__, value)
```

<a id="faker-state"></a>

## `state`

`state` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def state() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.state() -> str
```

Verified availability: 73 locales in Faker 40.83.0. Example locales: `en_US`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.state()
print(type(value).__name__, value)
```

<a id="faker-stateabbr"></a>

## `stateAbbr`

`stateAbbr` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def stateAbbr(include_territories: bool=..., include_freely_associated_states: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.stateAbbr(include_territories: bool = True, include_freely_associated_states: bool = True) -> str
```

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` and 40 more:

```text
fake.stateAbbr(include_territories: bool = True, include_freely_associated_states: bool = True) -> str
```

`en_AU`, `es_MX`, `hy_AM`, `id_ID`, `it_IT`, `pt_BR` and 2 more:

```text
fake.stateAbbr() -> str
```

| Parameter | Purpose |
| --- | --- |
| `include_territories` | Includes US territories in selection. |
| `include_freely_associated_states` | Includes freely associated states in the state selection. |

Verified availability: 54 locales in Faker 40.83.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.stateAbbr()
print(type(value).__name__, value)
```

<a id="faker-statecode"></a>

## `stateCode`

Generate an Indian state or union territory code for a vehicle registration.

Orionis typed contract:

```text
def stateCode() -> str
```

Actual signature for `en_IN`:

```text
fake.stateCode() -> str
```

Verified availability: 1 locale. Example locale: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.stateCode()
print(type(value).__name__, value)
```

<a id="faker-statename"></a>

## `stateName`

`stateName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def stateName() -> str
```

Actual signature for `es_ES` (Faker 40.83.0):

```text
fake.stateName() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.stateName()
print(type(value).__name__, value)
```

<a id="faker-street"></a>

## `street`

`street` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def street() -> str
```

Actual signature for `az_AZ` (Faker 40.83.0):

```text
fake.street() -> str
```

Verified availability: 5 locales in Faker 40.83.0. Example locales: `az_AZ`, `el_GR`, `hy_AM`, `id_ID`, `vi_VN`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.street()
print(type(value).__name__, value)
```

<a id="faker-streetaddress"></a>

## `streetAddress`

`streetAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetAddress() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.streetAddress() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.streetAddress()
print(type(value).__name__, value)
```

<a id="faker-streetaddresswithcounty"></a>

## `streetAddressWithCounty`

`streetAddressWithCounty` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetAddressWithCounty() -> str
```

Actual signature for `hu_HU` (Faker 40.83.0):

```text
fake.streetAddressWithCounty() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `hu_HU`.

```python
fake = SampleFactory(locale="hu_HU", seed=7).fake
value = fake.streetAddressWithCounty()
print(type(value).__name__, value)
```

<a id="faker-streetmunicipality"></a>

## `streetMunicipality`

`streetMunicipality` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetMunicipality() -> str
```

Actual signature for `es_AR` (Faker 40.83.0):

```text
fake.streetMunicipality() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.streetMunicipality()
print(type(value).__name__, value)
```

<a id="faker-streetname"></a>

## `streetName`

`streetName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetName() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.streetName() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.streetName()
print(type(value).__name__, value)
```

<a id="faker-streetnameadjectivefeminine"></a>

## `streetNameAdjectiveFeminine`

`streetNameAdjectiveFeminine` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetNameAdjectiveFeminine() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.streetNameAdjectiveFeminine() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetNameAdjectiveFeminine()
print(type(value).__name__, value)
```

<a id="faker-streetnamesuffix"></a>

## `streetNameSuffix`

`streetNameSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetNameSuffix() -> str
```

Actual signature for `zh_TW` (Faker 40.83.0):

```text
fake.streetNameSuffix() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `zh_TW`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.streetNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-streetnameuniversal"></a>

## `streetNameUniversal`

`streetNameUniversal` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetNameUniversal() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.streetNameUniversal() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetNameUniversal()
print(type(value).__name__, value)
```

<a id="faker-streetprefix"></a>

## `streetPrefix`

`streetPrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefix() -> str
```

Actual signature for `es_CO` (Faker 40.83.0):

```text
fake.streetPrefix() -> str
```

Verified availability: 24 locales in Faker 40.83.0. Example locales: `es_CO`, `es_ES`, `ar_DZ`, `el_GR`, `en_MS`, `es`, `es_AR`, `es_CL`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.streetPrefix()
print(type(value).__name__, value)
```

<a id="faker-streetprefixfeminine"></a>

## `streetPrefixFeminine`

`streetPrefixFeminine` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefixFeminine() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixFeminine() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixFeminine()
print(type(value).__name__, value)
```

<a id="faker-streetprefixfeminineshort"></a>

## `streetPrefixFeminineShort`

`streetPrefixFeminineShort` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefixFeminineShort() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixFeminineShort() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixFeminineShort()
print(type(value).__name__, value)
```

<a id="faker-streetprefixlong"></a>

## `streetPrefixLong`

`streetPrefixLong` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefixLong() -> str
```

Actual signature for `el_GR` (Faker 40.83.0):

```text
fake.streetPrefixLong() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `el_GR`, `id_ID`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.streetPrefixLong()
print(type(value).__name__, value)
```

<a id="faker-streetprefixmasculine"></a>

## `streetPrefixMasculine`

`streetPrefixMasculine` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefixMasculine() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixMasculine() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixMasculine()
print(type(value).__name__, value)
```

<a id="faker-streetprefixmasculineshort"></a>

## `streetPrefixMasculineShort`

`streetPrefixMasculineShort` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefixMasculineShort() -> str
```

Actual signature for `pl_PL` (Faker 40.83.0):

```text
fake.streetPrefixMasculineShort() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.streetPrefixMasculineShort()
print(type(value).__name__, value)
```

<a id="faker-streetprefixshort"></a>

## `streetPrefixShort`

`streetPrefixShort` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetPrefixShort() -> str
```

Actual signature for `el_GR` (Faker 40.83.0):

```text
fake.streetPrefixShort() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `el_GR`, `id_ID`, `pl_PL`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.streetPrefixShort()
print(type(value).__name__, value)
```

<a id="faker-streetprocer"></a>

## `streetProcer`

`streetProcer` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetProcer() -> str
```

Actual signature for `es_AR` (Faker 40.83.0):

```text
fake.streetProcer() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.streetProcer()
print(type(value).__name__, value)
```

<a id="faker-streetprovince"></a>

## `streetProvince`

`streetProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetProvince() -> str
```

Actual signature for `es_AR` (Faker 40.83.0):

```text
fake.streetProvince() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.streetProvince()
print(type(value).__name__, value)
```

<a id="faker-streetsuffix"></a>

## `streetSuffix`

`streetSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetSuffix() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.streetSuffix() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.streetSuffix()
print(type(value).__name__, value)
```

<a id="faker-streetsuffixlong"></a>

## `streetSuffixLong`

`streetSuffixLong` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetSuffixLong() -> str
```

Actual signature for `cs_CZ` (Faker 40.83.0):

```text
fake.streetSuffixLong() -> str
```

Verified availability: 5 locales in Faker 40.83.0. Example locales: `cs_CZ`, `de`, `de_AT`, `de_DE`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.streetSuffixLong()
print(type(value).__name__, value)
```

<a id="faker-streetsuffixshort"></a>

## `streetSuffixShort`

`streetSuffixShort` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetSuffixShort() -> str
```

Actual signature for `cs_CZ` (Faker 40.83.0):

```text
fake.streetSuffixShort() -> str
```

Verified availability: 5 locales in Faker 40.83.0. Example locales: `cs_CZ`, `de`, `de_AT`, `de_DE`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.streetSuffixShort()
print(type(value).__name__, value)
```

<a id="faker-streettitle"></a>

## `streetTitle`

`streetTitle` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def streetTitle() -> str
```

Actual signature for `he_IL` (Faker 40.83.0):

```text
fake.streetTitle() -> str
```

Verified availability: 4 locales in Faker 40.83.0. Example locales: `he_IL`, `ka_GE`, `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="he_IL", seed=7).fake
value = fake.streetTitle()
print(type(value).__name__, value)
```

<a id="faker-subdivisionblocknumber"></a>

## `subdivisionBlockNumber`

`subdivisionBlockNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subdivisionBlockNumber() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.subdivisionBlockNumber() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionBlockNumber()
print(type(value).__name__, value)
```

<a id="faker-subdivisionlotnumber"></a>

## `subdivisionLotNumber`

`subdivisionLotNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subdivisionLotNumber() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.subdivisionLotNumber() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionLotNumber()
print(type(value).__name__, value)
```

<a id="faker-subdivisionname"></a>

## `subdivisionName`

`subdivisionName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subdivisionName() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.subdivisionName() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionName()
print(type(value).__name__, value)
```

<a id="faker-subdivisionnamesuffix"></a>

## `subdivisionNameSuffix`

`subdivisionNameSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subdivisionNameSuffix() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.subdivisionNameSuffix() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-subdivisionunitnumber"></a>

## `subdivisionUnitNumber`

`subdivisionUnitNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subdivisionUnitNumber() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.subdivisionUnitNumber() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.subdivisionUnitNumber()
print(type(value).__name__, value)
```

<a id="faker-substreet"></a>

## `subStreet`

`subStreet` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subStreet() -> str
```

Actual signature for `vi_VN` (Faker 40.83.0):

```text
fake.subStreet() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.subStreet()
print(type(value).__name__, value)
```

<a id="faker-substreetprefix"></a>

## `subStreetPrefix`

`subStreetPrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def subStreetPrefix() -> str
```

Actual signature for `vi_VN` (Faker 40.83.0):

```text
fake.subStreetPrefix() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.subStreetPrefix()
print(type(value).__name__, value)
```

<a id="faker-suffix"></a>

## `suffix`

`suffix` generates names and identity components for test profiles.

Orionis typed contract:

```text
def suffix() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.suffix() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffix()
print(type(value).__name__, value)
```

<a id="faker-suffixfemale"></a>

## `suffixFemale`

`suffixFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def suffixFemale() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.suffixFemale() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffixFemale()
print(type(value).__name__, value)
```

<a id="faker-suffixmale"></a>

## `suffixMale`

`suffixMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def suffixMale() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.suffixMale() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffixMale()
print(type(value).__name__, value)
```

<a id="faker-suffixnonbinary"></a>

## `suffixNonbinary`

`suffixNonbinary` generates names and identity components for test profiles.

Orionis typed contract:

```text
def suffixNonbinary() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.suffixNonbinary() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.suffixNonbinary()
print(type(value).__name__, value)
```

<a id="faker-sunmobilenumber"></a>

## `sunMobileNumber`

`sunMobileNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def sunMobileNumber() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.sunMobileNumber() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.sunMobileNumber()
print(type(value).__name__, value)
```

<a id="faker-sunmobilenumberprefix"></a>

## `sunMobileNumberPrefix`

`sunMobileNumberPrefix` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def sunMobileNumberPrefix() -> str
```

Actual signature for `en_PH` (Faker 40.83.0):

```text
fake.sunMobileNumberPrefix() -> str
```

Verified availability: 3 locales in Faker 40.83.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.sunMobileNumberPrefix()
print(type(value).__name__, value)
```

<a id="faker-swift"></a>

## `swift`

`swift` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def swift(length: int | None=..., primary: bool=..., use_dataset: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.swift(length: int | None = None, primary: bool = False, use_dataset: bool = False) -> str
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 104 more:

```text
fake.swift(length: int | None = None, primary: bool = False, use_dataset: bool = False) -> str
```

`bn_BD`:

```text
fake.swift(length: int | None = None, primary: bool = False, use_dataset: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `length` | Value length/size; units depend on this provider. |
| `primary` | For 11-character SWIFT selects the primary office with XXX suffix. |
| `use_dataset` | Uses local SWIFT dataset codes when available, otherwise random components. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.swift()
print(type(value).__name__, value)
```

<a id="faker-swift11"></a>

## `swift11`

`swift11` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def swift11(primary: bool=..., use_dataset: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.swift11(primary: bool = False, use_dataset: bool = False) -> str
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 104 more:

```text
fake.swift11(primary: bool = False, use_dataset: bool = False) -> str
```

`bn_BD`:

```text
fake.swift11(primary: bool = False, use_dataset: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `primary` | For 11-character SWIFT selects the primary office with XXX suffix. |
| `use_dataset` | Uses local SWIFT dataset codes when available, otherwise random components. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.swift11()
print(type(value).__name__, value)
```

<a id="faker-swift8"></a>

## `swift8`

`swift8` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def swift8(use_dataset: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.swift8(use_dataset: bool = False) -> str
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 104 more:

```text
fake.swift8(use_dataset: bool = False) -> str
```

`bn_BD`:

```text
fake.swift8(use_dataset: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `use_dataset` | Uses local SWIFT dataset codes when available, otherwise random components. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.swift8()
print(type(value).__name__, value)
```

<a id="faker-tambon"></a>

## `tambon`

`tambon` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def tambon() -> str
```

Actual signature for `th_TH` (Faker 40.83.0):

```text
fake.tambon() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.tambon()
print(type(value).__name__, value)
```

<a id="faker-tar"></a>

## `tar`

Generates TAR archive bytes in memory with configurable size/count/compression. Does not write to disk.

Orionis typed contract:

```text
def tar(uncompressed_size: int=..., num_files: int=..., min_file_size: int=..., compression: str | None=...) -> bytes
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.tar(uncompressed_size: int = 65536, num_files: int = 1, min_file_size: int = 4096, compression: str | None = None) -> bytes
```

| Parameter | Purpose |
| --- | --- |
| `uncompressed_size` | Total uncompressed size in bytes. |
| `num_files` | Number of files in the archive. |
| `min_file_size` | Minimum bytes per file. |
| `compression` | Native compression algorithm or None. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.tar(uncompressed_size=128, min_file_size=64, num_files=1)
print(type(value).__name__, len(value))
```

<a id="faker-telephonenumber"></a>

## `telephoneNumber`

`telephoneNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def telephoneNumber() -> str
```

Actual signature for `ar_AE` (Faker 40.83.0):

```text
fake.telephoneNumber() -> str
```

Verified availability: 5 locales in Faker 40.83.0. Example locales: `ar_AE`, `ar_DZ`, `ar_JO`, `ar_PS`, `fr_DZ`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.telephoneNumber()
print(type(value).__name__, value)
```

<a id="faker-telephoneprovidercode"></a>

## `telephoneProviderCode`

`telephoneProviderCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def telephoneProviderCode() -> str
```

Actual signature for `ar_AE` (Faker 40.83.0):

```text
fake.telephoneProviderCode() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ar_AE`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.telephoneProviderCode()
print(type(value).__name__, value)
```

<a id="faker-tereoending"></a>

## `teReoEnding`

`teReoEnding` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def teReoEnding() -> str
```

Actual signature for `en_NZ` (Faker 40.83.0):

```text
fake.teReoEnding() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.teReoEnding()
print(type(value).__name__, value)
```

<a id="faker-tereofirst"></a>

## `teReoFirst`

`teReoFirst` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def teReoFirst() -> str
```

Actual signature for `en_NZ` (Faker 40.83.0):

```text
fake.teReoFirst() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.teReoFirst()
print(type(value).__name__, value)
```

<a id="faker-tereopart"></a>

## `teReoPart`

`teReoPart` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def teReoPart() -> str
```

Actual signature for `en_NZ` (Faker 40.83.0):

```text
fake.teReoPart() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `en_NZ`.

```python
fake = SampleFactory(locale="en_NZ", seed=7).fake
value = fake.teReoPart()
print(type(value).__name__, value)
```

<a id="faker-text"></a>

## `text`

`text` generates placeholder text for content and forms.

Orionis typed contract:

```text
def text(max_nb_chars: int=..., ext_word_list: Sequence[str] | None=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.text(max_nb_chars: int = 200, ext_word_list: Sequence[str] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `max_nb_chars` | Maximum requested text character count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.text(max_nb_chars=80)
print(type(value).__name__, value)
```

<a id="faker-texts"></a>

## `texts`

`texts` generates placeholder text for content and forms.

Orionis typed contract:

```text
def texts(nb_texts: int=..., max_nb_chars: int=..., ext_word_list: Sequence[str] | None=...) -> list[str]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.texts(nb_texts: int = 3, max_nb_chars: int = 200, ext_word_list: Sequence[str] | None = None) -> List[str]
```

| Parameter | Purpose |
| --- | --- |
| `nb_texts` | Number of texts to return. |
| `max_nb_chars` | Maximum requested text character count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.texts(nb_texts=2, max_nb_chars=80)
print(type(value).__name__, value)
```

<a id="faker-time"></a>

## `time`

`time` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def time(pattern: str=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.time(pattern: str = '%H:%M:%S', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 103 more:

```text
fake.time(pattern: str = '%H:%M:%S', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

`th`, `th_TH`:

```text
fake.time(pattern: str = '%H:%M:%S', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, thai_digit: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `pattern` | Provider-supported formatting pattern. |
| `end_datetime` | Ending datetime interval boundary. |
| `thai_digit` | Uses Thai digits in provider output. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.time()
print(type(value).__name__, value)
```

<a id="faker-timedelta"></a>

## `timeDelta`


Generate a `datetime.timedelta` duration within the selected endpoint. It represents elapsed time rather than a date or timezone.

Orionis typed contract:

```text
def timeDelta(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.timedelta
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.timeDelta(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.timedelta
```

| Parameter | Purpose |
| --- | --- |
| `end_datetime` | Ending datetime interval boundary. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.timeDelta()
print(type(value).__name__, value)
```

<a id="faker-timeobject"></a>

## `timeObject`


Generate a `datetime.time` object for a time of day. Use `time` for formatted text instead.

Orionis typed contract:

```text
def timeObject(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.time
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.timeObject(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.time
```

| Parameter | Purpose |
| --- | --- |
| `end_datetime` | Ending datetime interval boundary. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.timeObject()
print(type(value).__name__, value)
```

<a id="faker-timeseries"></a>

## `timeSeries`

Generates an iterator of (datetime, value) pairs. The example consumes it with list and uses precision in seconds to bound point count.

Orionis typed contract:

```text
def timeSeries(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., precision: float | None=..., distrib: Callable[[datetime.datetime], float] | None=..., tzinfo: datetime.tzinfo | None=...) -> Iterator[tuple[datetime.datetime, Any]]
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.timeSeries(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30d', end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'now', precision: float | None = None, distrib: Callable[[datetime.datetime], float] | None = None, tzinfo: datetime.tzinfo | None = None) -> Iterator[Tuple[datetime.datetime, Any]]
```

| Parameter | Purpose |
| --- | --- |
| `start_date` | Start boundary: date/time, relative interval or provider-supported format. |
| `end_date` | End date/time boundary or relative interval. |
| `precision` | Time-series point interval in seconds. |
| `distrib` | Callable computing a value for each datetime. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC, datetime

fake = SampleFactory(locale="en_US", seed=7).fake
value = list(fake.timeSeries(start_date=datetime(2026, 1, 1, tzinfo=UTC), end_date=datetime(2026, 1, 3, tzinfo=UTC), precision=86400, tzinfo=UTC))
print(type(value).__name__, value)
```

<a id="faker-timezone"></a>

## `timezone`


Select an IANA timezone name as text. It does not change the application configuration or convert an existing datetime.

Orionis typed contract:

```text
def timezone() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.timezone() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.timezone()
print(type(value).__name__, value)
```

<a id="faker-tin"></a>

## `tin`

`tin` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def tin() -> str
```

Actual signature for `el_GR` (Faker 40.83.0):

```text
fake.tin() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `el_GR`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.tin()
print(type(value).__name__, value)
```

<a id="faker-tld"></a>

## `tld`

`tld` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def tld() -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.tld() -> str
```

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.tld()
print(type(value).__name__, value)
```

<a id="faker-tollnumber"></a>

## `tollNumber`

`tollNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def tollNumber() -> str
```

Actual signature for `ar_AE` (Faker 40.83.0):

```text
fake.tollNumber() -> str
```

Verified availability: 2 locales in Faker 40.83.0. Example locales: `ar_AE`, `ar_PS`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.tollNumber()
print(type(value).__name__, value)
```

<a id="faker-town"></a>

## `town`

`town` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def town() -> str
```

Actual signature for `bn_BD` (Faker 40.83.0):

```text
fake.town() -> str
```

Verified availability: 4 locales in Faker 40.83.0. Example locales: `bn_BD`, `en_BD`, `ja_JP`, `ko_KR`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.town()
print(type(value).__name__, value)
```

<a id="faker-townsuffix"></a>

## `townSuffix`

`townSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def townSuffix() -> str
```

Actual signature for `ko_KR` (Faker 40.83.0):

```text
fake.townSuffix() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.townSuffix()
print(type(value).__name__, value)
```

<a id="faker-traditionalmonthname"></a>

## `traditionalMonthName`

`traditionalMonthName` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def traditionalMonthName() -> str
```

Actual signature for `ja_JP` (Faker 40.83.0):

```text
fake.traditionalMonthName() -> str
```

Verified availability: 1 locales in Faker 40.83.0. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.traditionalMonthName()
print(type(value).__name__, value)
```

<a id="faker-tsv"></a>

## `tsv`


Generate tab-separated text rows, with optional headers and provider-based column formats. This returns text without writing a file.

Orionis typed contract:

```text
def tsv(header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.83.0):

```text
fake.tsv(header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `header` | Column headings or None to omit them. |
| `data_columns` | Structure, column or generator-token definition. |
| `num_rows` | Number of serialized data rows. |
| `include_row_ids` | Adds a sequential row identifier. |

Verified availability: 111 locales in Faker 40.83.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.tsv(num_rows=2)
print(type(value).__name__, value)
```

## Preparing examples

**Optional CLI runner.** Copy this module only to execute literal catalog entries without adapting them; its model is test metadata, not an application requirement.

Use the [Faker project setup](/en/faker#faker-demo), then save this complete module as `app/console/commands/docs_faker_reference_command.py` in that project's root. It runs in the current application command runtime without a new database, migration or existing `ProductFactory`. The model is only the factory's required metadata; none of these snippets calls `make()` or `create()`.

Each catalog entry includes the additional datetime imports it needs. Copy those imports into the module import group; inside `handle()`, replace only the three sample statements with the entry's executable statements, retaining their indentation. The template does not import unused datetime names.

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

Run it from the project root:

```shell
uv run orionis docs:faker-reference
```

The output starts with `str`, followed by a generated word. To run any entry below, keep the imports and both class definitions, then **replace the three example statements inside `handle()` (`fake`, `value` and `print`) with that entry's entire Python block, preserving indentation**. Its explicit locale is part of the example; changing it can change the available methods, formats, parameters and return types. For `tar`/`zip`, the final number is the generated byte length rather than a dump of archive contents.

These calls are synchronous: do not add `await`. Each example starts a separate factory seeded with `7`, so it has an independent generator. The same seed reproduces the same call sequence only with the same dependency version, locale and inputs; clock-relative dates and unordered sets need additional care; UUID behavior is described for the recorded backend version. Generated identifiers and contact data can coincide with real values and must remain test fixtures.

Each entry separates the **Orionis typed contract** from the **actual backend signature**. `...` in a typed default means the stub does not record that default; it is not a value to pass. Locale variants show concrete differences. Methods use camelCase, while arguments retain native names such as `nb_elements` and `start_date`.

Types `T`/`TEnum` preserve the supplied value or Enum type; `Optional` permits `None`, and `Literal` restricts values. Containers, `Decimal`, dates, UUID objects and bytes retain their Python types: inspect `type(value)` before assigning them to a model or encoding JSON. `unique` requires hashable call arguments. The recorded backend normalizes supported dict/list/set results for comparison, but unsupported nested structures can still raise `TypeError`. It does not guarantee SQL uniqueness. See the [usage guide](/en/faker) for optional values, uniqueness and extension.

The temporal excerpts inside the command explicitly pass `UTC` when a native provider accepts `tzinfo`. In a booted application, omitting that argument on a built-in temporal provider uses `app.timezone`; explicit `None` preserves the backend's naive/native behavior. Exceptions from invalid arguments or missing optional dependencies propagate. Selecting a locale without a method raises `AttributeError`; a typed declaration does not make it available in every locale.
