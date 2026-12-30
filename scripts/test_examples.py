"""Regression tests for guide coverage independent of the installed package."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from check_examples import coverage, example_calls, public_api


class ExampleTests(TestCase):
    def test_signature_comment_string_and_stub_do_not_count(self):
        text = """### `latest()`

```text
latest(column: str | None = None) -> Self
```

```python
# db.latest()
hint = "latest()"
def latest(): ...
```
"""
        required, errors = coverage(text, {"latest"}, set())
        self.assertEqual(required, {"latest"})
        self.assertEqual(errors, [(1, "`latest()`", ["latest"])])

    def test_sibling_section_cannot_supply_a_missing_example(self):
        text = """## Operations
### `latest()`
### `oldest()`
```python
orders.latest().oldest()
```
"""
        _, errors = coverage(text, {"oldest", "latest"}, set())
        self.assertEqual(errors, [(2, "`latest()`", ["latest"])])

    def test_nested_example_can_cover_multiple_signatures(self):
        text = """### Sort
```text
Query.orderBy(name: str)
await query.get()
```
#### Controller
```python title="app/controllers/orders.py"
orders = await query.orderBy("id").get()
```
"""
        names = {"orderBy", "get"}
        self.assertEqual(coverage(text, names, set()), (names, []))

    def test_inline_table_and_external_names(self):
        text = "| `DB.table(name)` | `asyncio.run(main())` | `time.time()` |"
        methods = {"table", "run", "time"}
        required, errors = coverage(text, methods, set())
        self.assertEqual(required, {"table"})
        self.assertEqual(errors, [(1, "page", ["table"])])

    def test_implementation_decorator_and_template(self):
        code = "@remote\nasync def onConnect(self):\n    await self.groups.join('news')"
        self.assertEqual(example_calls("python", code), {"remote", "onConnect", "join"})
        self.assertEqual(example_calls("jinja", "{{ old('name') }}"), {"old"})
        self.assertEqual(
            example_calls("js", 'const s = "f()"; client.stop(); // connect()'),
            {"stop"},
        )

    def test_dynamic_provider_and_constructor(self):
        doc = "## `newProvider`\n\n```text\nFactory(seed=1)\n```"
        _, errors = coverage(doc, set(), {"Factory"}, "faker/reference/a-d")
        self.assertEqual(errors[0][2], ["Factory", "newProvider"])

    def test_public_methods_and_facade_stubs(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "client.py").write_text(
                "class Client:\n    @property\n    def value(self): ...\n    def _internal(self): ...\n    async def get(self): ...\n",
                encoding="utf-8",
            )
            (root / "facade.pyi").write_text(
                "class Facade:\n    def put(self): ...\n", encoding="utf-8"
            )
            self.assertEqual(public_api(root), ({"get", "put"}, {"Facade", "Client"}))
