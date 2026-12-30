---
title: "Stringable"
description: "Complete Stringable reference: 148 methods, immutable strings, Unicode, regex, callbacks, conversions and service-backed encryption."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

Normalize a title where an existing service receives it: `Stringable(title).trim().slug().value()` produces a plain slug while retaining the original text. The complete [InventoryReport service](/en/utilities/workflows/collections-and-strings#quick-start) applies this to loaded product names, and its [HTTP controller](/en/utilities#utilities-controller) calls that service from the running application. Keep uniqueness checks in the application's persistence rules; creating a slug does not reserve it.

Use `Stringable` to transform text immutably; retain the result of each transformation.

`Stringable` is an immutable subclass of Python `str` that adds fluent text transformations. Import it from the curated package or its defining module:

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable
from orionis.support.types.stringable import Stringable as ModuleStringable

assert Stringable is ModuleStringable
assert Stringable("  Café Orionis  ").trim().slug() == "cafe-orionis"
```

This reference covers all **148 methods declared by the class**: 146 public methods and the implemented `__getitem__`/`__str__` protocols. The class declares no properties, custom constructor, class methods or static methods. APIs inherited unchanged from `str` are explained below rather than counted as additional Orionis methods. No random-string, UUID-generation or ULID-generation method is declared; `isUuid` and `isUlid` only inspect existing text.

<a id="stringable-constructor"></a>

**Construction — `Stringable(object="")` / `Stringable(bytes, encoding="utf-8", errors="strict")`**

Construction is inherited from `str`: an omitted object produces empty text; other objects use their string representation. Bytes without an encoding become their representation, whereas bytes plus an encoding are decoded. Invalid construction/decoding arguments propagate Python `TypeError`, `LookupError` or `UnicodeDecodeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable() == ""
assert Stringable(42) == "42"
assert Stringable(None) == "None"
assert Stringable(b"hello") == "b'hello'"
assert Stringable(b"caf\xc3\xa9", encoding="utf-8") == "café"
```

A transformation does not change the source value: keep its return value. Most text transformations return a new Stringable. `tap` returns the original instance, and `when` may return the original or a branch's existing Stringable. Predicates, counts, parsing/list methods and conversions return their documented ordinary Python types. `encrypt`/`decrypt` delegate verbatim and have special awaitable/return-type behavior explained in their entries.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

original = Stringable("hello")
changed = original.upper()
assert original == "hello"
assert changed == "HELLO"
assert changed is not original
assert isinstance(original, str)
assert len(original) == 5
assert "ell" in original
assert list(original) == ["h", "e", "l", "l", "o"]
assert type(next(iter(original))) is str
assert type(original + "!") is str
assert type(original * 2) is str
assert type(original.strip()) is str
assert {original: 1}["hello"] == 1
```

Indexing is explicitly overridden and remains Stringable; inherited concatenation, multiplication, iteration, `join`, `strip` and many other `str` operations can return ordinary strings. Equality, ordering, formatting, hashing, containment and truth testing use string semantics. There is no item assignment or mutable instance dictionary (`__slots__ = ()`). Unicode operations generally count code points, not bytes or user-perceived graphemes.

Method signatures below preserve actual parameter names, keyword-only `*`, annotations and defaults. The implementation is the authority when an annotation differs from runtime behavior. Examples are independent Python snippets; assertions state the expected result. Python/standard-library errors are allowed to propagate unless a method explicitly wraps them. As in Python, bool is an int subclass, so many integer checks accept True/False.

## Direct values and dependency injection

Construct Stringable where the input value is available. A type annotation does not supply request text, read an environment variable, or normalize input automatically. For reusable application behavior, inject a service which creates the wrapper inside its operation. The running application's container can resolve that service for an action or another consumer; the optional command at the end verifies the same service construction.

Use the current handler's injected application when explicit construction needs `app.build()`, or supply ordinary values directly to the service operation. An annotation does not hydrate external input. The optional command at the end illustrates an isolated container check, rather than a required production integration.

Explicit instance binding is possible when the data value is intentionally fixed for that container/scope; it does not connect the type to arbitrary incoming text. See [service bindings and invocation](/en/application/container/bindings-and-invocation) for lifetimes. `toDate` uses the standalone DateTime timezone configuration; encryption uses the configured `IEncrypter` service through Crypt.

```python
from orionis.support.types import Stringable


async def build_label(app):
    label = await app.build(Stringable, "Report 2026")
    return label.value()
```

## Values, construction and Python protocols

<a id="stringable-method-value"></a>

**`value() -> str`**

Return a plain `str`, useful at an API boundary where chaining ends.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert type(Stringable("hello").value()) is str
assert Stringable("hello").value() == "hello"
```

<a id="stringable-method-length"></a>

**`length() -> int`**

Count Unicode code points with `len`; this is neither the UTF-8 byte size nor the number of displayed grapheme clusters.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("é").length() == 1
assert Stringable("é").length() == 2
```

<a id="stringable-method-getitem"></a>

**`__getitem__(key: int | slice) -> Stringable`**

Indexing and slicing both return `Stringable`, preserving chaining. Negative indexes and slice steps follow Python; an out-of-range index raises `IndexError`, an invalid key raises `TypeError`, and a zero slice step raises `ValueError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

s = Stringable("hello")
assert s[-1] == "o"
assert isinstance(s[-1], Stringable)
assert s[1:4].upper() == "ELL"
assert s[::-1] == "olleh"
```

<a id="stringable-method-str"></a>

**`__str__() -> str`**

The `str(s)` protocol returns an ordinary `str`; equality, ordering, hashing and truth testing remain inherited string behavior.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

s = Stringable("hello")
assert str(s) == "hello"
assert type(str(s)) is str
assert s == "hello"
assert hash(s) == hash("hello")
```

<a id="stringable-method-jsonserialize"></a>

**`jsonSerialize() -> str`**

Return the plain string value, without JSON encoding. Python `json.dumps` already recognizes this `str` subclass; it does not call this method as a serialization hook.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable
import json

s = Stringable("hello")
assert s.jsonSerialize() == "hello"
assert type(s.jsonSerialize()) is str
assert json.dumps(s) == '"hello"'
```

<a id="stringable-method-tointeger"></a>

**`toInteger(base: int=10) -> int`**

Delegate to `int(self, base)`, default base 10; base 0 detects a prefix and bases 2–36 are supported by Python. Invalid text or base raises `ValueError` with added context; incompatible base types raise `TypeError`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("ff").toInteger(16) == 255
assert Stringable("0x10").toInteger(0) == 16
```

<a id="stringable-method-tofloat"></a>

**`toFloat() -> float`**

Parse with Python `float`, including its supported exponent, infinity and NaN spellings. Invalid text raises `ValueError` with conversion context.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("1.25e2").toFloat() == 125.0
```

<a id="stringable-method-toboolean"></a>

**`toBoolean() -> bool`**

Strip surrounding whitespace, lowercase, then return true only for `1`, `true`, `on` or `yes`. All other values are false; this differs from `bool(s)`, which checks only emptiness.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable(" YES ").toBoolean() is True
assert Stringable("false").toBoolean() is False
assert bool(Stringable("false")) is True
```

<a id="stringable-method-todate"></a>

**`toDate(format_str: str | None='%Y-%m-%d') -> datetime`**

A format containing a day without a year uses 1900. Include the year to parse leap days, for example `Stringable("29/02/2024").toDate("%d/%m/%Y")`.

Parses with `datetime.strptime`, using `%Y-%m-%d` by default. Passing `None` uses `datetime.fromisoformat`. Naive values receive `DateTime.getZoneInfo()` without changing wall-clock fields; an explicit input offset is preserved. Returns a timezone-aware standard `datetime`. An invalid date or format raises `ValueError`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable
from orionis.support.facades.datetime import DateTime

d = Stringable("2026-10-23").toDate()
assert (d.year, d.month, d.day) == (2026, 10, 23)
assert d.tzinfo is not None
assert d.astimezone(DateTime.getZoneInfo()).hour == 0
assert Stringable("23/10/2026").toDate("%d/%m/%Y").day == 23
```

## Search, boundaries and offsets

<a id="stringable-method-after"></a>

**`after(search: str) -> Stringable`**

Return the portion after the first literal occurrence; a missing search leaves the value unchanged. An empty search returns the whole value. Search must be compatible with Python string search or `TypeError` is raised.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a/b/c").after("/") == "b/c"
assert Stringable("abc").after("x") == "abc"
assert Stringable("abc").after("") == "abc"
```

<a id="stringable-method-afterlast"></a>

**`afterLast(search: str) -> Stringable`**

Search from the right and return what follows the final occurrence; missing search preserves the value. An empty search matches the end and returns an empty `Stringable`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a/b/c").afterLast("/") == "c"
assert Stringable("abc").afterLast("") == ""
```

<a id="stringable-method-before"></a>

**`before(search: str) -> Stringable`**

Return the portion before the first literal occurrence; missing search preserves the value and an empty search returns empty.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a/b/c").before("/") == "a"
assert Stringable("abc").before("x") == "abc"
assert Stringable("abc").before("") == ""
```

<a id="stringable-method-beforelast"></a>

**`beforeLast(search: str) -> Stringable`**

Return the portion before the final literal occurrence. Missing search preserves the value; an empty search matches the end, preserving the whole value.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a/b/c").beforeLast("/") == "a/b"
assert Stringable("abc").beforeLast("") == "abc"
```

<a id="stringable-method-between"></a>

**`between(from_str: str, to_str: str) -> Stringable`**

Find the first opening delimiter and the first closing delimiter after it. Return empty if either is absent; invalid delimiter types raise `TypeError`. It does not match nested delimiters.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("[a][b]").between("[", "]") == "a"
assert Stringable("[a").between("[", "]") == ""
```

<a id="stringable-method-betweenfirst"></a>

**`betweenFirst(from_str: str, to_str: str) -> Stringable`**

Currently performs exactly the same first-pair extraction as `between`, including the empty result for missing delimiters and `TypeError` for non-string delimiters.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("[a][b]").betweenFirst("[", "]") == "a"
```

<a id="stringable-method-contains"></a>

**`contains(needles: str | Iterable[str], *, ignore_case: bool=False) -> bool`**

Test whether any literal needle occurs. Accept a string or iterable; an empty iterable returns false. `ignore_case=True` uses `lower()`, not Unicode case folding. Invalid outer types raise `TypeError`; elements are not prevalidated, so invalid elements may raise `TypeError` or `AttributeError` when reached.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello world").contains(["absent", "WORLD"], ignore_case=True)
assert Stringable("hello").contains([]) is False
```

<a id="stringable-method-containsall"></a>

**`containsAll(needles: list[str], *, ignore_case: bool=False) -> bool`**

Require a nonempty `list[str]` and test every substring. Non-list or non-string items raise `TypeError`; an empty list raises `ValueError`. For two or more needles, `ignore_case` must be bool; the one-item shortcut delegates to `contains` and currently skips that validation.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello world").containsAll(["HELLO", "WORLD"], ignore_case=True)
assert not Stringable("hello").containsAll(["hello", "world"])
```

<a id="stringable-method-doesntcontain"></a>

**`doesntContain(needles: str | list[str], *, ignore_case: bool=False) -> bool`**

Negate an any-needle containment test. Unlike `contains`, require a string or list of strings and a bool `ignore_case`; invalid arguments raise `TypeError`. An empty list returns true.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello").doesntContain("WORLD", ignore_case=True)
assert not Stringable("Hello").doesntContain(["HELLO"], ignore_case=True)
```

<a id="stringable-method-startswith"></a>

**`startsWith(needles: str | list[str]) -> bool`**

Return true if any prefix matches, case sensitively. Require a string or list of strings (`TypeError` otherwise). Empty lists return false; an empty prefix matches every string.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello.py").startsWith(["hi", "hello"])
assert not Stringable("hello").startsWith([])
```

<a id="stringable-method-endswith"></a>

**`endsWith(needles: str | Iterable[str]) -> bool`**

Return true if any suffix matches, case sensitively. Accept a string or iterable, so tuples and generators work. An invalid outer type raises `TypeError`; reached invalid elements fail through `str.endswith`. An empty iterable returns false.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello.py").endsWith((".txt", ".py"))
assert not Stringable("hello").endsWith([])
```

<a id="stringable-method-doesntstartwith"></a>

**`doesntStartWith(needles: str | list[str]) -> bool`**

Negate the prefix-any test; require a string or list containing only strings (`TypeError` otherwise). An empty list returns true.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").doesntStartWith(["bye", "hi"])
```

<a id="stringable-method-doesntendwith"></a>

**`doesntEndWith(needles: str | list[str]) -> bool`**

Negate `endsWith` after stricter string-or-list and element validation (`TypeError` for invalid input). An empty list returns true.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello.py").doesntEndWith([".txt", ".md"])
```

<a id="stringable-method-exactly"></a>

**`exactly(value: str) -> bool`**

Compare the entire value case sensitively; require a string, otherwise raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").exactly("hello")
assert not Stringable("hello").exactly("Hello")
```

<a id="stringable-method-position"></a>

**`position(needle: str, offset: int=0, encoding: str | None=None) -> int | bool`**

Return the first zero-based position at or after `offset`, or the singleton `False` when absent. Use `is False` to distinguish absence from index 0. Negative offsets follow `str.find`. `encoding` is type-checked but unused. Wrong needle, offset or encoding types raise `TypeError`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("ababa").position("a", 1, encoding="utf-8") == 2
assert Stringable("abc").position("x") is False
assert Stringable("abc").position("a") == 0
```

<a id="stringable-method-charat"></a>

**`charAt(index: int) -> str | bool`**

Return a plain one-character `str` at an integer index, including negative indexes; return `False` if out of bounds. Non-integer indexes raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").charAt(-1) == "o"
assert Stringable("hello").charAt(99) is False
```

<a id="stringable-method-offsetexists"></a>

**`offsetExists(offset: int) -> bool`**

Check whether an integer index can be accessed, including negative indexes. Invalid index types and out-of-range indexes return false. Booleans are accepted as integer indexes, following `isinstance(True, int)`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hi").offsetExists(-1)
assert not Stringable("hi").offsetExists(2)
assert not Stringable("hi").offsetExists("0")
```

<a id="stringable-method-offsetget"></a>

**`offsetGet(offset: int) -> str`**

Return a plain `str` character for an integer offset. Negative offsets work; invalid types raise `TypeError` and out-of-range offsets raise `IndexError`. Use indexing when the result should remain `Stringable`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hi").offsetGet(-1) == "i"
assert type(Stringable("hi").offsetGet(0)) is str
```

```python
needles = ["daily", "report"]
print(all(needle in "daily report" for needle in needles))
```

## Case, names and Unicode

<a id="stringable-method-lower"></a>

**`lower() -> Stringable`**

Apply Python Unicode lowercase conversion and return `Stringable`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("HÉLLO").lower() == "héllo"
```

<a id="stringable-method-upper"></a>

**`upper() -> Stringable`**

Apply Python Unicode uppercase conversion; a character may expand into multiple characters.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("straße").upper() == "STRASSE"
```

<a id="stringable-method-swapcase"></a>

**`swapCase() -> Stringable`**

Invert the case of each cased character using Python Unicode rules.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello 1!").swapCase() == "hELLO 1!"
```

<a id="stringable-method-convertcase"></a>

**`convertCase(mode: int | None=None) -> Stringable`**

Use case folding for mode `None`, 0, or any unrecognized integer; 1 means uppercase, 2 lowercase, and 3 title case. A non-integer, non-None mode raises `TypeError`. Case folding can expand Unicode characters.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Straße").convertCase() == "strasse"
assert Stringable("hello world").convertCase(3) == "Hello World"
assert Stringable("ABC").convertCase(99) == "abc"
```

<a id="stringable-method-camel"></a>

**`camel() -> Stringable`**

Split underscores, hyphens and whitespace, lowercase the first word, then capitalize and join the rest. Existing camel-case boundaries are not split; each later word is lowercased after its first character.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("HELLO_world-name").camel() == "helloWorldName"
assert Stringable("helloWorld").camel() == "helloworld"
```

<a id="stringable-method-kebab"></a>

**`kebab() -> Stringable`**

Insert a hyphen only at an ASCII lowercase/digit-to-uppercase boundary, replace underscores/whitespace, collapse hyphens, lowercase and strip edge hyphens. Acronyms are not split into words.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("helloWorld_name").kebab() == "hello-world-name"
assert Stringable("HTTPServer").kebab() == "httpserver"
```

<a id="stringable-method-snake"></a>

**`snake(delimiter: str='_') -> Stringable`**

Converts ASCII lowercase/digit-to-uppercase boundaries, whitespace and hyphens using the literal delimiter, then lowercases. Repeated complete delimiters collapse; edge trimming treats delimiter characters as a set. An empty delimiter joins words without a separator. Other incompatible arguments propagate Python/regex errors.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("helloWorld name").snake() == "hello_world_name"
assert Stringable("helloWorld").snake(".") == "hello.world"
```

<a id="stringable-method-studly"></a>

**`studly() -> Stringable`**

Split whitespace, underscores and hyphens, capitalize each word and join. This uses `capitalize`, so existing internal capitals become lowercase.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello_world-name").studly() == "HelloWorldName"
assert Stringable("HTTPServer").studly() == "Httpserver"
```

<a id="stringable-method-pascal"></a>

**`pascal() -> Stringable`**

Alias implemented by calling `studly`; it has the same separators and capitalization behavior.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello_world").pascal() == "HelloWorld"
```

<a id="stringable-method-slug"></a>

**`slug(separator: str='-', dictionary: dict[str, str] | None=None) -> Stringable`**

Applies dictionary substitutions (default `{"@": "at"}`), converts through `ascii`, removes punctuation except hyphens, replaces whitespace/underscores with the literal separator, lowercases and trims separator characters. Passing `{}` disables substitutions. An empty separator joins words. Existing hyphens remain when choosing another separator. Invalid separator/dictionary types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Café @ Home!").slug() == "cafe-at-home"
assert Stringable("A-B C").slug("_") == "a-b_c"
assert Stringable("a@b").slug(dictionary={}) == "ab"
```

<a id="stringable-method-title"></a>

**`title() -> Stringable`**

Use Python `str.title`, including its punctuation-based word boundaries; it is not the same algorithm as `headline` or `apa`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello world").title() == "Hello World"
assert Stringable("they're").title() == "They'Re"
```

<a id="stringable-method-headline"></a>

**`headline() -> Stringable`**

Extract Unicode `\b\w+\b` tokens, capitalize each and join with single spaces. Punctuation is discarded, but underscores remain inside tokens and camel boundaries are not split.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello, WORLD!").headline() == "Hello World"
assert Stringable("hello_world").headline() == "Hello_world"
```

<a id="stringable-method-apa"></a>

**`apa() -> Stringable`**

Split on whitespace and capitalize the first/last word, all words of length at least four, and other words outside the small English stopword set. Interior short stopwords remain lowercase. This is a simple rule, not a full publishing style engine.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a tale of ice and fire").apa() == "A Tale of Ice and Fire"
```

<a id="stringable-method-ucfirst"></a>

**`ucfirst() -> Stringable`**

Uppercase only the first Unicode code point and preserve the rest; empty input stays empty.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hELLO").ucfirst() == "HELLO"
assert Stringable("").ucfirst() == ""
```

<a id="stringable-method-lcfirst"></a>

**`lcfirst() -> Stringable`**

Lowercase only the first Unicode code point and preserve the rest; empty input stays empty.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("HELLO").lcfirst() == "hELLO"
```

<a id="stringable-method-ascii"></a>

**`ascii() -> Stringable`**

Normalize with Unicode NFKD, then encode ASCII while ignoring non-ASCII characters. Diacritics can disappear; unsupported scripts and symbols are dropped rather than linguistically transliterated.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("café 日本語").ascii() == "cafe "
```

<a id="stringable-method-transliterate"></a>

**`transliterate(unknown: str='?', *, strict: bool=False) -> Stringable`**

NFKD plus ASCII dropping by default, like `ascii`. With `strict=True`, replace each non-ASCII code point in the normalized form with `unknown`, including combining accents. Require a one-character string and bool strict flag (`TypeError` otherwise).

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("café 日本").transliterate() == "cafe "
assert Stringable("café 日本").transliterate("?", strict=True) == "cafe? ??"
```

## Composition, trimming and padding

<a id="stringable-method-append"></a>

**`append(*values: str) -> Stringable`**

Concatenate zero or more strings after the value in argument order. Non-string arguments raise `TypeError`; the original value is never modified.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

s = Stringable("hello")
assert s.append(" ", "world") == "hello world"
assert s == "hello"
```

<a id="stringable-method-prepend"></a>

**`prepend(*values: str) -> Stringable`**

Concatenate zero or more strings before the value in argument order, rather than reversing the arguments. A non-string argument raises `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("world").prepend("hello", " ") == "hello world"
```

<a id="stringable-method-newline"></a>

**`newLine(count: int=1) -> Stringable`**

Append `count` line-feed (`\n`) characters, default one. It uses string multiplication directly: zero and negative counts add nothing; a non-integer count raises `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("x").newLine(2) == "x\n\n"
assert Stringable("x").newLine(-1) == "x"
```

<a id="stringable-method-repeat"></a>

**`repeat(times: int) -> Stringable`**

Return the value repeated a nonnegative integer number of times. A negative count or non-integer count raises `ValueError`; zero yields empty. Booleans pass the integer check.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("ab").repeat(3) == "ababab"
assert Stringable("ab").repeat(0) == ""
```

<a id="stringable-method-reverse"></a>

**`reverse() -> Stringable`**

Reverse Unicode code points using a slice. Combining marks and multi-code-point emoji are reversed individually.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("abc").reverse() == "cba"
assert Stringable("é").reverse() == "́e"
```

<a id="stringable-method-trim"></a>

**`trim(characters: str | None=None) -> Stringable`**

Remove characters from both ends. `None` removes Python whitespace; an explicit string is a set of individual characters, not a complete prefix/suffix. Other argument types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("xyhelloyx").trim("xy") == "hello"
```

<a id="stringable-method-ltrim"></a>

**`ltrim(characters: str | None=None) -> Stringable`**

Remove characters from the left end. `None` removes Python whitespace; an explicit string is a set of individual characters, not a complete prefix/suffix. Other argument types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("  hello  ").ltrim() == "hello  "
```

<a id="stringable-method-rtrim"></a>

**`rtrim(characters: str | None=None) -> Stringable`**

Remove characters from the right end. `None` removes Python whitespace; an explicit string is a set of individual characters, not a complete prefix/suffix. Other argument types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("  hello  ").rtrim() == "  hello"
```

<a id="stringable-method-lstrip"></a>

**`lStrip(chars: str | None=None) -> Stringable`**

Remove characters from the left end. `None` removes Python whitespace; an explicit string is a set of individual characters, not a complete prefix/suffix. Other argument types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("xyhelloxy").lStrip("xy") == "helloxy"
```

<a id="stringable-method-rstrip"></a>

**`rStrip(chars: str | None=None) -> Stringable`**

Remove characters from the right end. `None` removes Python whitespace; an explicit string is a set of individual characters, not a complete prefix/suffix. Other argument types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("xyhelloxy").rStrip("xy") == "xyhello"
```

<a id="stringable-method-squish"></a>

**`squish() -> Stringable`**

Collapse every run of Unicode regex whitespace to one ASCII space, then strip whitespace at both ends.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("  hello\t\n world  ").squish() == "hello world"
```

<a id="stringable-method-deduplicate"></a>

**`deduplicate(character: str=' ') -> Stringable`**

Collapses consecutive copies of one literal character, including a backslash. The default is a space. A non-string or a string whose length is not one raises `ValueError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a---b--c").deduplicate("-") == "a-b-c"
assert Stringable("a  b").deduplicate() == "a b"
```

<a id="stringable-method-start"></a>

**`start(prefix: str) -> Stringable`**

Add a literal prefix only if the value does not already start with it. Existing repeated prefixes remain as they are; invalid prefix types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("path").start("/") == "/path"
assert Stringable("//path").start("/") == "//path"
```

<a id="stringable-method-finish"></a>

**`finish(cap: str) -> Stringable`**

Add a literal ending only if the value does not already end with it. Existing repeated endings are not collapsed; invalid cap types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("path").finish("/") == "path/"
assert Stringable("path//").finish("/") == "path//"
```

<a id="stringable-method-chopstart"></a>

**`chopStart(needle: str | list[str]) -> Stringable`**

Remove the first matching prefix from a string or iterable of candidates, then stop. Candidate order matters and only one prefix is removed. Invalid outer input raises `TypeError`; invalid reached elements fail through `startswith`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("foobar").chopStart(["foo", "foobar"]) == "bar"
assert Stringable("hello").chopStart("x") == "hello"
```

<a id="stringable-method-chopend"></a>

**`chopEnd(needle: str | list[str]) -> Stringable`**

Removes the first matching suffix from a string or iterable of candidate strings. Only one suffix is removed; an empty candidate leaves the value unchanged. Invalid input can raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("file.tar.gz").chopEnd([".gz", ".tar.gz"]) == "file.tar"
assert Stringable("hello").chopEnd("") == "hello"
```

<a id="stringable-method-wrap"></a>

**`wrap(before: str, after: str | None=None) -> Stringable`**

Surround the value with `before` and `after`; `after=None` reuses `before`. Wrong argument types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("name").wrap("[", "]") == "[name]"
assert Stringable("name").wrap("*") == "*name*"
```

<a id="stringable-method-unwrap"></a>

**`unwrap(before: str, after: str | None=None) -> Stringable`**

Remove one matching prefix and one matching suffix independently; it does not require a complete pair. `after=None` reuses `before`; wrong types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("[name]").unwrap("[", "]") == "name"
assert Stringable("[name").unwrap("[", "]") == "name"
```

<a id="stringable-method-padleft"></a>

**`padLeft(length: int, pad: str=' ') -> Stringable`**

Pad toward the left to a minimum total code-point length; repeat and truncate the pad string as necessary. Already long values stay unchanged. Require a nonnegative integer length and a nonempty string pad (`ValueError` otherwise). For `padBoth`, an odd extra character goes on the right.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("x").padLeft(6, "ab") == "ababax"
```

<a id="stringable-method-padright"></a>

**`padRight(length: int, pad: str=' ') -> Stringable`**

Pad toward the right to a minimum total code-point length; repeat and truncate the pad string as necessary. Already long values stay unchanged. Require a nonnegative integer length and a nonempty string pad (`ValueError` otherwise). For `padBoth`, an odd extra character goes on the right.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("x").padRight(6, "ab") == "xababa"
```

<a id="stringable-method-padboth"></a>

**`padBoth(length: int, pad: str=' ') -> Stringable`**

Pad toward the both sides to a minimum total code-point length; repeat and truncate the pad string as necessary. Already long values stay unchanged. Require a nonnegative integer length and a nonempty string pad (`ValueError` otherwise). For `padBoth`, an odd extra character goes on the right.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("x").padBoth(6, "ab") == "abxaba"
```

<a id="stringable-method-zfill"></a>

**`zFill(width: int) -> Stringable`**

Pad with ASCII zeros to a minimum width, placing zeros after a leading sign. Require nonnegative integer width (`ValueError` otherwise); values already at least that wide remain unchanged.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("-42").zFill(6) == "-00042"
```

## Slices, masking and excerpts

<a id="stringable-method-take"></a>

**`take(limit: int) -> Stringable`**

Take the first `limit` code points when nonnegative, or the last `abs(limit)` when negative. Zero gives empty; a non-integer raises `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("abcdef").take(3) == "abc"
assert Stringable("abcdef").take(-2) == "ef"
```

<a id="stringable-method-substr"></a>

**`substr(start: int, length: int | None=None) -> Stringable`**

Slice from `start`, optionally to `start + length`; this is Python slicing, including negative indexes, clipping and possibly empty results. A negative length is not a PHP-style trim from the end. Wrong start/length types raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("abcdef").substr(2, 3) == "cde"
assert Stringable("abcdef").substr(-2) == "ef"
assert Stringable("abcdef").substr(2, -1) == ""
```

<a id="stringable-method-mask"></a>

**`mask(character: str, index: int, length: int | None=None) -> Stringable`**

Replace a range with repetitions of one character. Negative indexes count from the end and clamp at zero; omitted length masks through the end, while negative length leaves that many trailing characters visible. Require one mask character (`ValueError`) and integer index/optional length (`TypeError`). Indexes beyond the end preserve the value.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("123456789").mask("*", 2, -2) == "12*****89"
assert Stringable("123456").mask("*", -3) == "123***"
```

<a id="stringable-method-limit"></a>

**`limit(limit: int=100, end: str='...', *, preserve_words: bool=False) -> Stringable`**

If longer than `limit`, take a code-point prefix and append `end`; the suffix is additional to the limit. `preserve_words=True` cuts back to the final ASCII space in the prefix when its position is positive; it may still split a long word with no space. Nonnegative integer limit is required (`ValueError`); end must be str and preserve_words bool (`TypeError`).

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello world").limit(8) == "hello wo..."
assert Stringable("hello world").limit(8, "!", preserve_words=True) == "hello!"
```

<a id="stringable-method-excerpt"></a>

**`excerpt(phrase: str='', options: dict | None=None) -> str | None`**

Return plain `str` around the first case-insensitive literal phrase or `None` if absent. Options default to `radius=100` code points on each side and `omission="..."`; an empty phrase takes the first `2 * radius` characters. Invalid phrase/options types raise `TypeError`; option values are not validated and may fail during arithmetic/slicing.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("01234HELLO56789").excerpt("hello", {"radius": 2, "omission": "~"})
    == "~34HELLO56~"
)
assert Stringable("hello").excerpt("missing") is None
assert Stringable("abcdef").excerpt(options={"radius": 2}) == "abcd..."
```

<a id="stringable-method-words"></a>

**`words(words: int=100, end: str='...') -> Stringable`**

Limit whitespace-separated words, default 100, appending `end` only when truncated. A truncated value is joined with single spaces; a value within the limit retains its original whitespace. Zero produces just the ending for nonempty word content. Invalid word count raises `ValueError`; non-string ending raises `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("one  two three").words(2, "!") == "one two!"
assert Stringable("one  two").words(2) == "one  two"
```

<a id="stringable-method-wordcount"></a>

**`wordCount(characters: str | None=None) -> int`**

Count whitespace-separated words after stripping. If `characters` is truthy, treat each of its characters as an additional separator, not as a character whitelist. Invalid argument types raise `TypeError`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("one,two;three").wordCount(",;") == 3
assert Stringable("   ").wordCount() == 0
```

<a id="stringable-method-wordwrap"></a>

**`wordWrap(characters: int=75, break_str: str='\n', *, cut_long_words: bool=False) -> Stringable`**

Use `textwrap.fill` at width `characters` (75 by default), then replace its line feeds with `break_str`. Long words are preserved unless `cut_long_words=True`; hyphen breaks remain enabled in both modes and whitespace can be normalized. Invalid widths or arguments propagate Python errors such as `ValueError` for width zero.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("one two three").wordWrap(7, "|") == "one two|three"
assert Stringable("abcdef").wordWrap(3, "|", cut_long_words=True) == "abc|def"
```

## Replacement and removal

<a id="stringable-method-replace"></a>

**`replace(search: str | Iterable[str], replace: str | Iterable[str], count: SupportsIndex = -1, *, case_sensitive: bool = True) -> Stringable`**

Applies equally sized search/replacement pairs sequentially; later pairs see earlier results. Strings become one-item lists. A length mismatch raises `ValueError`; replacements are not broadcast. Both case-sensitive and case-insensitive modes use literal replacement text, including backslashes. `case_sensitive=False` uses `re.IGNORECASE` for matching.

The optional third positional argument, `count`, limits replacements **per pair**. Zero leaves the text unchanged. A negative value (the default is `-1`) replaces all matches.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("ab").replace(["a", "b"], ["b", "c"]) == "cc"
assert Stringable("Hello HELLO").replace("hello", "hi", case_sensitive=False) == "hi hi"
sample = Stringable("aa bb")
assert sample.replace("a", "x", 0) == "aa bb"
assert sample.replace(["a", "b"], ["x", "y"], 1) == "xa yb"
assert sample.replace("a", "x", -1) == "xx bb"
```

<a id="stringable-method-replacearray"></a>

**`replaceArray(search: str, replace: list[str]) -> Stringable`**

Consumes matches from the original text in order, assigning one replacement to each. Inserted text is not searched again. A shortage leaves later matches unchanged and surplus values are unused. Search must be a string and replacements a list of strings; otherwise `TypeError` is raised.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("? + ? = ?").replaceArray("?", ["1", "2"]) == "1 + 2 = ?"
```

<a id="stringable-method-replacefirst"></a>

**`replaceFirst(search: str, replace: str) -> Stringable`**

Replace one first literal occurrence, leaving the value unchanged if absent. Both arguments must be strings (`TypeError` otherwise); empty search inserts at the start.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a-a-a").replaceFirst("a", "x") == "x-a-a"
```

<a id="stringable-method-replacelast"></a>

**`replaceLast(search: str, replace: str) -> Stringable`**

Replace only the last literal occurrence; a missing search preserves the value. String arguments are required (`TypeError` otherwise); empty search inserts at the end.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a-a-a").replaceLast("a", "x") == "a-a-x"
```

<a id="stringable-method-replacestart"></a>

**`replaceStart(search: str, replace: str) -> Stringable`**

Replace the literal search only when it is a prefix. Both arguments must be strings (`TypeError` otherwise). Empty search prepends the replacement.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("pre-name-pre").replaceStart("pre", "new") == "new-name-pre"
```

<a id="stringable-method-replaceend"></a>

**`replaceEnd(search: str, replace: str) -> Stringable`**

Replaces a literal suffix. Both arguments must be strings or `TypeError` is raised. An empty search appends the replacement to the original value.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("pre-name-pre").replaceEnd("pre", "new") == "pre-name-new"
assert Stringable("abc").replaceEnd("", "X") == "abcX"
```

<a id="stringable-method-replacematches"></a>

**`replaceMatches(pattern: str | list[str], replace: str | Callable, limit: int=-1) -> Stringable`**

Applies a regex or list of regexes sequentially. String replacements support backreferences; callbacks receive `re.Match` and return strings. `limit=-1` replaces all, `0` leaves the original unchanged and positive limits apply per pattern. Values below `-1` raise `ValueError`. Invalid argument types raise `TypeError`; regex errors propagate.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("a1 b22").replaceMatches("\\d+", lambda m: str(int(m.group()) * 2))
    == "a2 b44"
)
assert Stringable("a1 b2").replaceMatches("\\d", "X", 1) == "aX b2"
```

<a id="stringable-method-remove"></a>

**`remove(search: str | list[str], *, case_sensitive: bool=True) -> Stringable`**

Remove literal searches in sequence. A string or list of strings is required (`TypeError` otherwise). `case_sensitive=False` uses escaped searches with `re.IGNORECASE`; the flag itself is tested for truthiness rather than validated as bool.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello WORLD").remove(["hello", "world"], case_sensitive=False) == " "
```

<a id="stringable-method-swap"></a>

**`swap(map_dict: dict[str, str]) -> Stringable`**

Apply a dictionary of literal replacements in insertion order. Replacements cascade; this is not a simultaneous character translation. Non-dict inputs or non-string keys/values raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("ab").swap({"a": "b", "b": "c"}) == "cc"
```

<a id="stringable-method-substrcount"></a>

**`substrCount(needle: str, offset: int=0, length: int | None=None) -> int`**

Count non-overlapping literal occurrences in `self[offset:]` or `self[offset:offset + length]`. Python slicing defines negative offsets/lengths and clipping; an empty needle counts boundaries. Wrong needle/offset/length types raise `TypeError`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("aaaaa").substrCount("aa") == 2
assert Stringable("ab-ab-ab").substrCount("ab", 3, 5) == 2
```

<a id="stringable-method-substrreplace"></a>

**`substrReplace(replace: str | list[str], offset: int | list[int]=0, length: int | list[int] | None=None) -> Stringable`**

Apply replacements one at a time against the evolving result. Scalars become lists; a shorter offset list repeats its last offset. Omitted `length` inserts rather than replacing through the end; a shorter length list also makes remaining operations insert. Negative offsets count from the current end. Empty lists, negative lengths, list lengths exceeding the replacement count, and out-of-bounds offsets raise `ValueError`; wrong types/elements raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("abcdef").substrReplace("X", 2, 3) == "abXf"
assert Stringable("abc").substrReplace("X", 1) == "aXbc"
assert Stringable("abcd").substrReplace(["X", "Y"], [1, -1], [1, 1]) == "aXcY"
```

## Regular expressions, splitting and parsing

<a id="stringable-method-match"></a>

**`match(pattern: str) -> Stringable`**

Use `re.search` and return the entire first match, not the first capture group. Return empty `Stringable` on no match. Require a string pattern (`TypeError`); invalid syntax raises `re.PatternError`. Use inline flags such as `(?i)` when needed.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("item=42").match("item=(\\d+)") == "item=42"
assert Stringable("abc").match("\\d+") == ""
```

<a id="stringable-method-matchall"></a>

**`matchAll(pattern: str) -> list[str]`**

Return `re.findall` results: full matches without groups, strings with one capture group, tuples with several groups. Consequently the annotated `list[str]` is not the only actual shape. No matches return `[]`; non-string patterns raise `TypeError` and invalid patterns raise `re.PatternError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a1 b2").matchAll("([a-z])(\\d)") == [("a", "1"), ("b", "2")]
assert Stringable("a1 b2").matchAll("\\d") == ["1", "2"]
```

<a id="stringable-method-ismatch"></a>

**`isMatch(pattern: str | list[str]) -> bool`**

Checks whether any supplied regex matches anywhere. A string or iterable is accepted; iterables are materialized before validation, including generators. An empty iterable returns `False`. Invalid element types raise `TypeError`; invalid regex raises `re.PatternError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("item42").isMatch(["^other", "\\d+$"])
assert not Stringable("item42").isMatch([])
```

<a id="stringable-method-test"></a>

**`test(pattern: str) -> bool`**

Call `re.search` directly and return bool. Although annotated as a string, a compiled regex also works at runtime. Invalid inputs and regex syntax propagate Python `TypeError` or `re.PatternError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello").test("(?i)^hello$")
assert not Stringable("hello").test("^world$")
```

<a id="stringable-method-ispattern"></a>

**`isPattern(pattern: str | list[str], *, ignore_case: bool=False) -> bool`**

Matches the entire value against shell-style patterns (`*`, `?`, `[abc]`). Accepts a string or nonempty list of strings; any matching pattern succeeds. Matching is case-sensitive on every platform unless `ignore_case=True`. Invalid types raise `TypeError`; an empty list raises `ValueError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Report.PDF").isPattern("report.*", ignore_case=True)
assert Stringable("file3.txt").isPattern(["*.csv", "file[0-9].txt"])
```

<a id="stringable-method-explode"></a>

**`explode(delimiter: str, limit: int=-1) -> list[str]`**

Split on a literal nonempty delimiter into plain strings. `limit=-1` is unlimited; a positive limit is a maximum number of pieces. `limit=0` currently also splits without limit because it passes `-1` to `str.split`. Wrong delimiter types raise `TypeError`; invalid limits and empty delimiters raise `ValueError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("a,b,c").explode(",", 2) == ["a", "b,c"]
assert Stringable("a,b,c").explode(",", 0) == ["a", "b", "c"]
```

<a id="stringable-method-split"></a>

**`split(pattern: str | int | None=None, limit: int=-1, flags: int=0) -> list[str]`**

With no pattern or `None`, uses native whitespace splitting: `limit` is the maximum splits and `-1` is unlimited. A positive integer pattern creates all fixed-size chunks, regardless of `limit`; zero or negative chunk sizes raise `ValueError`. A string pattern uses `re.split`, with `-1` or `0` unlimited and positive values counting splits. Capturing groups appear in results. Pattern booleans and non-integer/boolean limits raise `TypeError`; limits below `-1` raise `ValueError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable
import re

assert Stringable("abcdefg").split(3) == ["abc", "def", "g"]
assert Stringable("  a  b ").split() == ["a", "b"]
assert Stringable("abcdef").split(2, 1) == ["ab", "cd", "ef"]
assert Stringable("aXbxc").split("x", 1, re.IGNORECASE) == ["a", "bxc"]
assert Stringable("a1b2").split("(\\d)") == ["a", "1", "b", "2", ""]
```

<a id="stringable-method-ucsplit"></a>

**`ucsplit() -> list[str]`**

Extract ASCII uppercase-led words, lowercase runs, or digit runs using `[A-Z][a-z]*|[a-z]+|\d+`. Acronyms split into individual uppercase characters; unmatched punctuation/non-Latin text disappears when there are matches. If no tokens match, return `[str(self)]`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("HTTPServer42").ucsplit() == ["H", "T", "T", "P", "Server", "42"]
assert Stringable("日本").ucsplit() == ["日本"]
```

<a id="stringable-method-numbers"></a>

**`numbers() -> Stringable`**

Remove regex `\D` characters, keeping Unicode decimal digits (`\d`), not just ASCII digits. Signs and decimal punctuation are removed.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("-12.3 and ٤").numbers() == "123٤"
```

<a id="stringable-method-scan"></a>

**`scan(format_str: str) -> list[str]`**

Extracts the first match using `%s` for non-whitespace text, `%d` for signed integers and `%f` for signed decimals with optional exponent. Literal format characters are escaped. Captures remain strings; one capture is one list item. No match returns `[]`. A non-string format raises `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("name=Ada age=37").scan("name=%s age=%d") == ["Ada", "37"]
assert Stringable("123").scan("%d") == ["123"]
```

<a id="stringable-method-parsecallback"></a>

**`parseCallback(default: str | None=None) -> list[str | None]`**

Split once on `@` and return `[class_or_name, method]` as strings. Without `@`, return `[value, default]`; no import, resolution or invocation occurs. A non-string, non-None default raises `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("UserController@show").parseCallback() == ["UserController", "show"]
assert Stringable("Handler").parseCallback("run") == ["Handler", "run"]
```

## Predicates and format checks

<a id="stringable-method-isempty"></a>

**`isEmpty() -> bool`**

Return true only for zero code points. Whitespace-only text is not empty; trim first if that is the application rule.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("").isEmpty()
assert not Stringable(" ").isEmpty()
```

<a id="stringable-method-isnotempty"></a>

**`isNotEmpty() -> bool`**

Return the inherited string truth value: true for any content, including whitespace and `"0"`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("0").isNotEmpty()
assert not Stringable("").isNotEmpty()
```

<a id="stringable-method-isalnum"></a>

**`isAlnum() -> bool`**

Use Unicode `str.isalnum`: require at least one character and every character alphabetic or numeric. Spaces/punctuation make it false.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("café42").isAlnum()
assert not Stringable("café 42").isAlnum()
```

<a id="stringable-method-isalpha"></a>

**`isAlpha() -> bool`**

Use Unicode `str.isalpha`: all characters must be alphabetic and the value nonempty. A decomposed combining mark is not itself alphabetic.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("café").isAlpha()
assert not Stringable("café").isAlpha()
```

<a id="stringable-method-isdecimal"></a>

**`isDecimal() -> bool`**

Use Unicode `str.isdecimal`: require one or more decimal digits (Unicode Nd). Signs, decimal points and superscript two do not qualify.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("٤٢").isDecimal()
assert not Stringable("²").isDecimal()
```

<a id="stringable-method-isdigit"></a>

**`isDigit() -> bool`**

Use Unicode `str.isdigit`, which includes decimal digits plus characters such as superscript two; require nonempty text.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("²").isDigit()
assert not Stringable("-2").isDigit()
```

<a id="stringable-method-isnumeric"></a>

**`isNumeric() -> bool`**

Use Unicode `str.isnumeric`, broader than decimal/digit checks: numeric fractions and Roman numeral characters qualify. It does not parse signed or decimal numeric literals.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Ⅷ½").isNumeric()
assert not Stringable("3.14").isNumeric()
```

<a id="stringable-method-isidentifier"></a>

**`isIdentifier() -> bool`**

Use Python lexical identifier rules. This does not reject language keywords; use `keyword.iskeyword` separately if defining Python names.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("user_name").isIdentifier()
assert Stringable("class").isIdentifier()
assert not Stringable("2users").isIdentifier()
```

<a id="stringable-method-islower"></a>

**`isLower() -> bool`**

Require at least one cased character, with every cased character lowercase. Digits, spaces and punctuation are ignored for case.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello 123!").isLower()
assert not Stringable("123").isLower()
```

<a id="stringable-method-isupper"></a>

**`isUpper() -> bool`**

Require at least one cased character, with every cased character uppercase; uncased characters do not affect the check.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("HELLO 123!").isUpper()
assert not Stringable("").isUpper()
```

<a id="stringable-method-istitle"></a>

**`isTitle() -> bool`**

Use Python Unicode title-case rules: each sequence of cased letters begins uppercase/titlecase and continues lowercase; at least one cased character is required.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("Hello World").isTitle()
assert not Stringable("HELLO World").isTitle()
```

<a id="stringable-method-isprintable"></a>

**`isPrintable() -> bool`**

Use Python `str.isprintable`. Control characters and most separator categories fail; ASCII space passes. Empty text also returns true.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello world").isPrintable()
assert Stringable("").isPrintable()
assert not Stringable("hello\n").isPrintable()
```

<a id="stringable-method-isspace"></a>

**`isSpace() -> bool`**

Require nonempty text made entirely of Unicode whitespace, as defined by Python `str.isspace`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable(" \t\n").isSpace()
assert not Stringable("").isSpace()
```

<a id="stringable-method-isascii"></a>

**`isAscii() -> bool`**

Return whether ASCII encoding succeeds, including empty text and ASCII control characters. This is independent of printability.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("\n").isAscii()
assert not Stringable("é").isAscii()
```

<a id="stringable-method-isjson"></a>

**`isJson() -> bool`**

Return whether Python `json.loads` succeeds; any JSON value shape can pass, including scalar strings, numbers and null. This follows Python parser extensions such as NaN rather than a strict external-schema check.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("null").isJson()
assert Stringable("42").isJson()
assert not Stringable("{bad}").isJson()
```

<a id="stringable-method-isurl"></a>

**`isUrl(protocols: list[str] | None=None) -> bool`**

Parse with `urllib.parse.urlparse` and require a nonempty scheme/netloc plus membership in `protocols` (default `["http", "https"]`). This does not verify reachability, host validity or every URL component. A non-list protocols value raises `TypeError`; parsing failures return false. An empty list permits no protocols.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("https://example.com/path").isUrl()
assert Stringable("ftp://example.com/file").isUrl(["ftp"])
assert not Stringable("/relative/path").isUrl()
```

<a id="stringable-method-isuuid"></a>

**`isUuid(version: int | str | None=None) -> bool`**

Parse with `uuid.UUID`; without version, accept any parseable representation, including forms without hyphens. An integer version compares the parsed version directly (no explicit 1–8 range validation); `"max"` checks version <= 8 and returns false when no comparable version is available. Invalid version types raise `TypeError`; parse failures return false. This validates existing text, without generating a UUID.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

s = Stringable("550e8400-e29b-41d4-a716-446655440000")
assert s.isUuid()
assert s.isUuid(4)
assert s.isUuid("max")
assert not s.isUuid(1)
assert not Stringable("bad").isUuid()
```

<a id="stringable-method-isulid"></a>

**`isUlid() -> bool`**

Checks an ASCII, 26-character Crockford Base32 value with a leading character from `0` to `7`, preventing 128-bit overflow. Lowercase input is accepted. It validates the representation, not uniqueness or the application meaning of its timestamp, and does not generate identifiers.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("01arz3ndektsv4rrffq69g5fav").isUlid()
assert not Stringable("Z" * 26).isUlid()
assert not Stringable("I" * 26).isUlid()
```

## Paths, inflection and counts

<a id="stringable-method-basename"></a>

**`basename(suffix: str='') -> Stringable`**

Use the host platform’s `pathlib.Path.name`, then remove a literal trailing `suffix` if present. This does not access the filesystem. Windows and POSIX path rules differ; incompatible suffix types propagate `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("folder/report.txt").basename() == "report.txt"
assert Stringable("folder/report.txt").basename(".txt") == "report"
```

<a id="stringable-method-dirname"></a>

**`dirname(levels: int=1) -> Stringable`**

Apply `Path.parent` `levels` times, default one, using host-platform syntax without filesystem I/O. Zero or negative levels leave the normalized Path text; non-integers fail in `range`. Root parents remain root.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable
from pathlib import Path

assert Stringable("folder/sub/report.txt").dirname(2) == str(Path("folder"))
```

<a id="stringable-method-plural"></a>

**`plural(count: int | list | Any=2, *, prepend_count: bool=False) -> Stringable`**

Uses English pluralization rules and a catalog of irregular and uncountable words. Count accepts int, float, or a sized object; only an effective count of one keeps the singular. `prepend_count=True` prefixes that count. This is not a general multilingual inflector. Invalid count types or a non-bool flag raise `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("city").plural() == "cities"
assert Stringable("cat").plural([1], prepend_count=True) == "1 cat"
assert Stringable("person").plural(2) == "persons"
```

<a id="stringable-method-pluralstudly"></a>

**`pluralStudly(count: int | list | Any=2) -> Stringable`**

Extract ASCII letter words with `[A-Z][a-z]*|[a-z]+`, pluralize and capitalize only the last token, then join. Digits and separators are discarded when tokens exist; acronyms split into letters. With no letter tokens, fall back to `plural(count).studly()`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("UserCategory").pluralStudly() == "UserCategories"
assert Stringable("User2Category").pluralStudly(1) == "UserCategory"
```

<a id="stringable-method-pluralpascal"></a>

**`pluralPascal(count: int | list | Any=2) -> Stringable`**

Extract the same ASCII letter tokens and pluralize the last when needed; empty or tokenless input is returned unchanged. Lists/tuples use their length to decide plurality; other count values are compared directly with 1 before delegation. Digits/separators are discarded when tokens exist, so this differs from `pluralStudly` on tokenless inputs.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("UserCategory").pluralPascal(2) == "UserCategories"
assert Stringable("123").pluralPascal() == "123"
```

<a id="stringable-method-singular"></a>

**`singular() -> Stringable`**

Apply simple suffix reversal: ies→y, ives→fe, ves→f, es→nothing, then terminal s→nothing except ss. It is not a general inverse of plural and may produce unexpected English words, such as `houses`→`hous` and `knives`→`knfe`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("cities").singular() == "city"
assert Stringable("knives").singular() == "knfe"
assert Stringable("houses").singular() == "hous"
```

## Encoding, HTML, hashing and encryption

<a id="stringable-method-tobase64"></a>

**`toBase64() -> Stringable`**

Encode UTF-8 bytes as standard Base64 and return `Stringable`. This is encoding, not encryption; invalid Unicode surrogate encoding can raise `UnicodeEncodeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").toBase64() == "aGVsbG8="
assert Stringable("café").toBase64().fromBase64() == "café"
```

<a id="stringable-method-frombase64"></a>

**`fromBase64(*, strict: bool=False) -> Stringable`**

Decode standard Base64 bytes as UTF-8. On any decoding exception return empty by default, or raise `RuntimeError` with the cause when `strict=True`; a non-bool strict flag raises `TypeError`. Strict controls error propagation, not alphabet validation: the implementation does not pass `validate=True` to the decoder and can ignore non-alphabet characters.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("aGVsbG8=").fromBase64() == "hello"
assert Stringable("aGVsbG8=!!").fromBase64(strict=True) == "hello"
assert Stringable("!").fromBase64() == ""
```

<a id="stringable-method-md5"></a>

**`md5() -> str`**

Hash the UTF-8 bytes and return a plain 32-character hexadecimal `str`. These methods do not return `Stringable`; choose `hash` for a chainable digest.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").md5() == "5d41402abc4b2a76b9719d911017c592"
assert type(Stringable("hello").md5()) is str
```

<a id="stringable-method-sha1"></a>

**`sha1() -> str`**

Hash the UTF-8 bytes and return a plain 40-character hexadecimal `str`. These methods do not return `Stringable`; choose `hash` for a chainable digest.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").sha1() == "aaf4c61ddcc5e8a2dabede0f3b482cd9aea9434d"
assert type(Stringable("hello").sha1()) is str
```

<a id="stringable-method-sha256"></a>

**`sha256() -> str`**

Hash the UTF-8 bytes and return a plain 64-character hexadecimal `str`. These methods do not return `Stringable`; choose `hash` for a chainable digest.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("hello").sha256()
    == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
)
assert type(Stringable("hello").sha256()) is str
```

<a id="stringable-method-hash"></a>

**`hash(algorithm: str) -> Stringable`**

Require a name present in `hashlib.algorithms_available`, hash UTF-8 bytes and return the hexadecimal digest as `Stringable`. Unknown algorithms raise `ValueError`; availability depends on the Python/OpenSSL build. Variable-length SHAKE algorithms require a digest length, which this method does not accept, so they currently raise `TypeError` at `hexdigest()`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

s = Stringable("hello")
assert s.hash("sha256") == s.sha256()
assert isinstance(s.hash("sha256"), Stringable)
```

<a id="stringable-method-striptags"></a>

**`stripTags(allowed_tags: str | None=None) -> Stringable`**

Parses HTML, removes tags outside the allowlist and keeps their text. For example, `allowed_tags="<b><i>"` preserves those tags and their attributes. Without an allowlist, entity spellings remain unchanged; a nonempty allowlist decodes entities. Only a string or `None` is accepted. This does not sanitize HTML: retained attributes can be unsafe.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("<b>x</b>&amp;").stripTags() == "x&amp;"
assert Stringable("<i>x</i>&amp;").stripTags("<b>") == "x&"
```

<a id="stringable-method-tohtmlstring"></a>

**`toHtmlString() -> Stringable`**

Return `html.escape` output as `Stringable`, escaping ampersands, angle brackets, both quote forms, and already encoded ampersands again. It does not mark text as trusted or bypass template escaping.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable('<b>"&"</b>').toHtmlString() == "&lt;b&gt;&quot;&amp;&quot;&lt;/b&gt;"
```

<a id="stringable-method-encrypt"></a>

**`encrypt() -> str`**

Delegate the value to the configured `Crypt.encrypt` service and return its plain string payload. The native `EncrypterProvider.boot` pins `Crypt`; after application startup, `Stringable.encrypt()` and `Stringable.decrypt()` are **synchronous**, including inside an async command. Do not add `await` to these native calls. A valid `app.key` and `app.cipher` are required; empty plaintext raises `ValueError` and encryption failures can raise `RuntimeError`.

Inside an existing service, call `Stringable(label).encrypt()` only after the normal application startup has prepared its configured encrypter. Retain the existing key and cipher. The optional encryption diagnostic at the end verifies a round trip without printing either value.

```python
from orionis.support.types import Stringable

protected = Stringable("draft-24").encrypt()
print(protected != "draft-24")
```

<a id="stringable-method-decrypt"></a>

**`decrypt() -> str`**

Delegate ciphertext to the same configured `Crypt.decrypt` service and return the plaintext as a plain string. With the native provider prepared, call it synchronously, as in `Stringable(ciphertext).decrypt()`. Invalid or empty payloads raise service `ValueError`; authentication or decryption failures can propagate `RuntimeError`. Construct `Stringable(plaintext)` explicitly to continue fluent transformations.

If custom application code explicitly unpins `Crypt`, facade dispatch can instead return an awaitable. That is not the native provider's prepared state. For an integration that must be independent of facade pinning, resolve `service = await Crypt.resolve()` and call the resolved service's synchronous methods. See [encryption](/en/cryptography/encryption/encrypting-values) for payload formats, keys and cipher choices.

```python
from orionis.support.types import Stringable

protected = Stringable("draft-24").encrypt()
print(Stringable(protected).decrypt() == "draft-24")
```

```python
from orionis.support.facades import Crypt


async def verify_round_trip(label):
    service = await Crypt.resolve()
    ciphertext = service.encrypt(label)
    return service.decrypt(ciphertext) == label
```

## Callbacks and conditional chains

All conditional convenience methods use `when(condition, callback, default=None)`. Their callbacks receive the current `Stringable`, and their selected results are converted according to `when`. Return the desired value from a transformation callback; use `tap` for observation without replacing the value.

<a id="stringable-method-pipe"></a>

**`pipe(callback: Callable[[Stringable], object]) -> Stringable`**

Call `callback(self)` once and use its result. Preserve a returned Stringable; otherwise construct `Stringable(result)`, so numbers stringify and `None` becomes `"None"`. It always returns a Stringable rather than an arbitrary callback result. A non-callable raises `TypeError`; callback exceptions propagate. Async callbacks are not awaited.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").pipe(len) == "5"
assert Stringable("hello").pipe(lambda s: s.upper()) == "HELLO"
```

<a id="stringable-method-tap"></a>

**`tap(callback: Callable[[Stringable], object]) -> Stringable`**

Call `callback(self)` for a side effect, ignore its return and return the same instance (`is`). Stringable itself remains immutable. A non-callable fails with `TypeError` when called; callback exceptions propagate and async callbacks are not awaited.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

seen = []
s = Stringable("hello")
assert s.tap(lambda value: seen.append(str(value))) is s
assert seen == ["hello"]
assert s.tap(lambda value: value.upper()) == "hello"
```

<a id="stringable-method-when"></a>

**`when(condition: bool | Callable[[Stringable], object], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Accept a bool or synchronous predicate `condition(self)`; evaluate a callable predicate once and test its result by truthiness. Execute `callback(self)` if true, otherwise the fallback `default` with the same value when provided. Wrap a non-Stringable branch result with `Stringable`, including `None`→`"None"`. With no selected branch, return the same instance. Invalid condition/callback/default types raise `TypeError`; callback exceptions propagate. Predicates and callbacks are not awaited.

```python
# ruff: noqa: FBT003, PLR2004, S101
# Exercise the documented positional boolean arguments explicitly.
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

s = Stringable("hello")
assert s.when(lambda value: len(value) > 3, lambda value: value.upper()) == "HELLO"
assert s.when(False, lambda _value: "yes", lambda _value: "no") == "no"
assert s.when(False, lambda value: value.upper()) is s
assert s.when(True, lambda _value: None) == "None"
```

<a id="stringable-method-whencontains"></a>

**`whenContains(needles: str | list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Use the case-sensitive `contains(needles)` any-match condition; inherit its iterable support and errors. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("hello world").whenContains("world", lambda s: s.upper())
    == "HELLO WORLD"
)
```

<a id="stringable-method-whencontainsall"></a>

**`whenContainsAll(needles: list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Test `all(needle in str(self) for needle in needles)` directly. Unlike `containsAll`, an empty iterable selects the callback and a string is iterated character by character; it does not perform the stricter list validation. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("hello world").whenContainsAll(["hello", "world"], lambda s: s.upper())
    == "HELLO WORLD"
)
assert Stringable("hello").whenContainsAll([], lambda _s: "selected") == "selected"
```

<a id="stringable-method-whenempty"></a>

**`whenEmpty(callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Select the callback only for the empty string, using `isEmpty`; whitespace selects the default or leaves the original. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("").whenEmpty(lambda _s: "fallback") == "fallback"
```

<a id="stringable-method-whennotempty"></a>

**`whenNotEmpty(callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Select the callback whenever `isNotEmpty()` is true, including whitespace-only text. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").whenNotEmpty(lambda s: s.upper()) == "HELLO"
```

<a id="stringable-method-whenendswith"></a>

**`whenEndsWith(needles: str | list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Use the case-sensitive any-suffix `endsWith` condition, including its iterable support and errors. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("file.py").whenEndsWith(".py", lambda s: s.upper()) == "FILE.PY"
```

<a id="stringable-method-whendoesntendwith"></a>

**`whenDoesntEndWith(needles: str | list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Negate `endsWith`; this delegates to its broader iterable API, rather than to the stricter `doesntEndWith` validator. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("file.txt").whenDoesntEndWith(".py", lambda s: s.upper()) == "FILE.TXT"
)
```

<a id="stringable-method-whenexactly"></a>

**`whenExactly(value: str, callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Use `exactly(value)`, requiring a case-sensitive whole-string match and a string value. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").whenExactly("hello", lambda s: s.upper()) == "HELLO"
```

<a id="stringable-method-whennotexactly"></a>

**`whenNotExactly(value: str, callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Negate `exactly(value)`; a non-string comparison value raises `TypeError` before branch selection. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").whenNotExactly("world", lambda s: s.upper()) == "HELLO"
```

<a id="stringable-method-whenstartswith"></a>

**`whenStartsWith(needles: str | list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Test any case-sensitive prefix. A non-list argument becomes a one-item list, then every item must be a string (`TypeError` otherwise); tuples are not treated as multiple prefixes. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("hello world").whenStartsWith(["hi", "hello"], lambda s: s.upper())
    == "HELLO WORLD"
)
```

<a id="stringable-method-whendoesntstartwith"></a>

**`whenDoesntStartWith(needles: str | list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Negate the same inline prefix-any check as `whenStartsWith`, with the same string/list element validation. An empty list selects the callback. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").whenDoesntStartWith("world", lambda s: s.upper()) == "HELLO"
```

<a id="stringable-method-whentest"></a>

**`whenTest(pattern: str, callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Use `test(pattern)` as a Python regex search condition; regex/type errors propagate before branch selection. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello42").whenTest("\\d+$", lambda s: s.upper()) == "HELLO42"
```

<a id="stringable-method-whenis"></a>

**`whenIs(pattern: str | list[str], callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Use `isPattern(pattern)` shell-style whole-value matching with its default ignore_case setting and platform behavior. It exposes no ignore_case parameter; pattern validation errors propagate. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello.txt").whenIs("*.txt", lambda s: s.upper()) == "HELLO.TXT"
```

<a id="stringable-method-whenisascii"></a>

**`whenIsAscii(callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Select using `isAscii`, which includes empty text and ASCII control characters. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("hello").whenIsAscii(lambda s: s.upper()) == "HELLO"
```

<a id="stringable-method-whenisuuid"></a>

**`whenIsUuid(callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Select using `isUuid()` with no version filter. This only validates an existing value. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert (
    Stringable("550e8400-e29b-41d4-a716-446655440000").whenIsUuid(lambda _s: "uuid")
    == "uuid"
)
```

<a id="stringable-method-whenisulid"></a>

**`whenIsUlid(callback: Callable[[Stringable], object], default: Callable[[Stringable], object] | None=None) -> Stringable`**

Select using the current alphabet/length `isUlid` check, including its documented range limitations. Branch callbacks receive one Stringable argument; `default=None` and result coercion/identity follow `when`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import Stringable

assert Stringable("01ARZ3NDEKTSV4RRFFQ69G5FAV").whenIsUlid(lambda _s: "ulid") == "ulid"
```


## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

```python title="app/console/commands/helper_stringable_command.py"
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
"""Normalize text inside the existing application."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.types import Stringable


class SlugService:
    """Normalize the title supplied by the caller."""

    def normalize(self, title: str) -> str:
        """Return a plain slug without mutating the original title.

        Parameters
        ----------
        title : str
            Title explicitly supplied to this operation.

        Returns
        -------
        str
            Normalized title; uniqueness is a separate application rule.
        """
        return Stringable(title).trim().slug().value()


class StringableReportCommand(BaseCommand):
    """Resolve the text service through the application's container."""

    signature: str = "docs:helper-stringable"
    description: str = "Check immutable text normalization."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Normalize the sample title using the current application.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Return zero after checking the slug.
        """
        slugs = await app.make(SlugService)
        original = Stringable("  Café Orionis  ")
        assert slugs.normalize(original) == "cafe-orionis"
        assert original == "  Café Orionis  "
        self.writeLine(slugs.normalize(original))
        return 0
```

```shell
uv run orionis docs:helper-stringable
```


The command checks its own demonstration data and exits with code `0`. Reference snippets are independent operations on local values: they do not replace configuration or load request/database data. The complete test at the end checks the contract through the native runner.

### Optional: check the configured encryption service

Use this diagnostic only if the application already has a valid encryption configuration and you want to check this helper's integration with it. It does not change keys or persist data.

```python title="app/console/commands/helper_stringable_crypt_command.py"
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
"""Check text encryption after the native encryption provider boots."""

from orionis.console.base import BaseCommand
from orionis.support.types import Stringable


class StringableCryptCommand(BaseCommand):
    """Round-trip sample text through the configured encryption service."""

    signature: str = "docs:helper-stringable-crypt"
    description: str = "Check Stringable encryption and decryption."
    timestamps: bool = False

    async def handle(self) -> int:
        """Verify the synchronous helpers after native provider startup.

        Returns
        -------
        int
            Return zero after checking the plaintext round trip.
        """
        ciphertext = Stringable("sample-label").encrypt()
        plaintext = Stringable(ciphertext).decrypt()
        assert type(ciphertext) is str
        assert plaintext == "sample-label"
        self.writeLine("encryption round trip verified")
        return 0
```

```shell
uv run orionis docs:helper-stringable-crypt
```

The command uses only its own sample label, writes no plaintext or ciphertext to the console, and verifies the restored value. The configured key and cipher must remain valid; ciphertext is not deterministic.

## Check the contract in the application

If you want an automated regression check, add this optional module to the application's existing tests. It needs neither another container nor external connections.

```python title="tests/utility_value_docs/test_stringable.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Verify the documented stringable rules through the existing application."""

from orionis.support.types import Stringable
from orionis.test import TestCase


class TestStringableHelper(TestCase):
    """Check ownership and boundary behavior of the helper."""

    def testDocumentedBehavior(self) -> None:
        """Check the helper's documented results and error cases.

        Returns
        -------
        None
            Complete the native assertions without external side effects.
        """
        original = Stringable("  Café Orionis  ")
        self.assertEqual(original.trim().slug().value(), "cafe-orionis")
        self.assertEqual(original, "  Café Orionis  ")
        self.assertEqual(Stringable("aB").upper(), "AB")
        self.assertIsInstance(Stringable("hello").split(2), list)
        instant = Stringable("2026-01-15T08:30:00+02:00").toDate(None)
        self.assertEqual(instant.utcoffset().total_seconds(), 7200)
        with self.assertRaises(ValueError):
            Stringable("invalid").toDate()
```

```shell
uv run orionis tests --start-dir tests/utility_value_docs/test_stringable.py --no-panel --verbosity 1
```
