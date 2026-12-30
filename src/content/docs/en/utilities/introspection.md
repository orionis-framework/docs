---
title: "Introspection"
description: "Inspect objects, signatures and modules with Orionis reflection and discovery tools."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


Introspection reads the structure of Python code at runtime: which class an object represents, which methods it declares, which arguments a function needs and where it is defined. Orionis groups these operations into specialized wrappers, dependency analysis and module discovery tools.

Use this component for diagnostic tools, plugin discovery or analysis of application handlers. Ordinary controllers, jobs and commands do not need to resolve dependencies manually: the [container](/en/application/container) already uses these tools during construction and invocation.

## Choose a tool

| Need | Reference |
| --- | --- |
| Classify an object and select a wrapper | [Reflection](/en/utilities/introspection/reflection). |
| Read a function's identity, documentation, source or signature | [Callables](/en/utilities/introspection/callables). |
| Inspect an abstract class | [Abstract classes](/en/utilities/introspection/abstract-classes). |
| Inspect or modify a concrete class | [Concrete classes](/en/utilities/introspection/concrete-classes). |
| Read an existing object's data and methods | [Instances](/en/utilities/introspection/instances). |
| Analyze arguments and their dependencies | [Dependencies and signatures](/en/utilities/introspection/dependencies-and-discovery). |
| Inspect an imported module's classes, functions and constants | [Modules](/en/utilities/introspection/modules). |
| Find Python files and load components | [Module discovery](/en/utilities/introspection/module-discovery). |

## Public imports

```text
from orionis.introspection import (
    ModuleInspector,
    ReflectDependencies,
    Reflection,
    ReflectionAbstract,
    ReflectionCallable,
    ReflectionConcrete,
    ReflectionInstance,
    ReflectionModule,
)
```

These are the package's eight exports. Do not import them from `orionis.support.facades`: `Reflection` is a class of static utilities, not a container facade. Argument analysis entities have explicit module paths:

```text
from orionis.introspection.dependencies.entities.argument import Argument
from orionis.introspection.dependencies.entities.signature import Signature
```

The component works without booting an application and has no configuration file of its own. Its dependencies are included with Orionis; these examples require no additional package installation.

## Analyze a handler


`getSignature()` returns Python's `inspect.Signature`. `getDependencies()` produces the Orionis `Signature` entity with `Argument` descriptors. The latter classifies arguments for later resolution; it **does not invoke the handler or construct its services**. Required builtin values, such as the shared function's `label`, need caller-supplied data.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

handler = Reflection.callable(describe_report)
print(handler.getSignature(), handler.getDependencies().getUnresolved())
print(handler.getSourceCode().splitlines()[0])
handler.clearCache()
```

## Reading and resolution flow

```mermaid
flowchart TD
    accTitle: Introspection and consumption of its results
    A["Code or object to inspect"] --> B["Reflection or specialized wrapper"]
    B --> C["Identity, members, source and Python signature"]
    B --> D["ReflectDependencies"]
    D --> E["Signature and Argument: order, types and defaults"]
    E --> F["Consumer: container or application tool"]
    F --> G["Resolve values and invoke when appropriate"]
    H["Module directory"] --> I["ModuleInspector: discover files or analyze imports"]
    I --> J["Load classes or dataclasses: imports the module"]
    J --> B
```

File discovery and AST import analysis do not execute a module. Reflecting a module, loading a class or discovering frozen dataclasses can import it and execute its top-level code. Use file analysis when you only need to decide which components to inspect next.

## Direct access and injection

Wrappers receive **the inspection target**: a class, function, instance or module name. That target is not supplied automatically by annotating a dependency as `ReflectionCallable` or `ReflectionInstance`.

Construct a wrapper where its target is available, deliberately bind a prepared instance, or inject an application service that performs inspection. Each reference shows the applicable pattern. `Reflection` and `ModuleInspector` are normally called through the class, without creating an instance or using the container.

To execute a component with dependencies, use the application's [binding and invocation](/en/application/container/bindings-and-invocation) mechanisms. Introspection supplies metadata; it does not replace container lifetimes, [validation](/en/validation) or request input data.

## Caches, mutations and source availability

Wrappers cache results locally. Their mutation methods invalidate affected metadata; clear after changes made outside the wrapper. Callable/class/instance `clearCache()` also invalidates shared dependency signatures and invocation plans. Other wrappers keep their local snapshots until cleared. Module loading uses Python's import cache and reads the current class attribute.

Class and instance annotation readers, and callable or method signature readers, support Python 3.14 native deferred annotations. If evaluation raises `NameError`, they retry with `FORWARDREF` format to preserve unknown names as `ForwardRef` values; this does not guarantee those dependencies can be injected. Other evaluation failures can propagate. Annotation expressions and descriptor access may execute Python code: inspect trusted application objects.

Source retrieval depends on Python being able to access the object's defining file. Save code analysis examples in `.py` files when using `getSourceCode()`; interactive sessions or functions created with `exec()` may have no retrievable source.

Public, protected, private and dunder categories describe naming conventions and each scan's rules. They are not authorization controls. Class, instance and module wrappers traverse different members; check their rules before treating results as an application's inventory.


## Shared application module

Save this complete module at the indicated path. The following eight references explicitly reuse it; keep these objects in an importable module so Python can retrieve source and evaluate annotations.

```python title="app/services/introspection_examples.py"
"""Provide importable application objects for introspection exercises."""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

PUBLIC_LIMIT = 10


class ReportContract(ABC):
    """Define the report contract without constructing its implementation."""

    category: str = "reports"

    @abstractmethod
    def render(self, label: str = "daily") -> str:
        """Render a label for this report.

        Parameters
        ----------
        label : str, optional
            Label identifying the requested report.

        Returns
        -------
        str
            Rendered report description.
        """
        raise NotImplementedError


class ReportService(ReportContract):
    """Provide the concrete service inspected by application tests."""

    category: str = "reports"
    _internal: str = "internal"
    __tag: str = "demo"

    def __init__(self, title: str = "Sales") -> None:
        """Store the title of this report instance.

        Parameters
        ----------
        title : str, optional
            Public title, defaulting to Sales.

        Returns
        -------
        None
            Retain the title for report rendering.
        """
        self.title = title

    def render(self, label: str = "daily") -> str:
        """Combine the stored title and selected label.

        Parameters
        ----------
        label : str, optional
            Label identifying the requested report.

        Returns
        -------
        str
            Title and label separated by a colon.
        """
        return f"{self.title}:{label}"

    async def refresh(self) -> str:
        """Return the current title through an asynchronous method.

        Returns
        -------
        str
            Stored report title.
        """
        return self.title

    @property
    def caption(self) -> str:
        """Return the instance title through a property getter.

        Returns
        -------
        str
            Stored title; accessing this property executes its getter.
        """
        return self.title

    @classmethod
    def displayName(cls) -> str:
        """Return the class name after classmethod binding.

        Returns
        -------
        str
            Name of the receiving class.
        """
        return cls.__name__

    @staticmethod
    def normalize(value: str) -> str:
        """Normalize a label without receiving an instance.

        Parameters
        ----------
        value : str
            Label supplied by the caller.

        Returns
        -------
        str
            Trimmed lowercase label.
        """
        return value.strip().lower()


@dataclass(frozen=True, kw_only=True)
class ReportOptions:
    """Declare immutable options discoverable as a frozen dataclass."""

    limit: int = PUBLIC_LIMIT


def describe_report(
    service: ReportService,
    label: str,
    *,
    limit: int = PUBLIC_LIMIT,
) -> str:
    """Describe a report using a service and explicit input.

    Parameters
    ----------
    service : ReportService
        Concrete service available for container resolution.
    label : str
        Required caller-supplied text.
    limit : int, optional
        Maximum requested items, defaulting to ten.

    Returns
    -------
    str
        Rendered report followed by the selected limit.
    """
    return f"{service.render(label)}:{limit}"


def rounded_total(value: float) -> int:
    """Round a total upward using an imported module.

    Parameters
    ----------
    value : float
        Total to round upward.

    Returns
    -------
    int
        Smallest integer greater than or equal to the total.
    """
    return math.ceil(value)


def named_inputs(self: str, cls: int) -> str:
    """Retain ordinary parameters whose names resemble method receivers.

    Parameters
    ----------
    self : str
        Ordinary string input rather than a bound receiver.
    cls : int
        Ordinary integer input rather than a bound class.

    Returns
    -------
    str
        Combined ordinary inputs.
    """
    return f"{self}:{cls}"
```


## Complete example inside the existing application


```python title="tests/introspection_docs/test_overview.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check overview within the existing application."""

from orionis.test import TestCase
from orionis.introspection import Reflection
from orionis.foundation.contracts.application import IApplication
from app.services.introspection_examples import describe_report


class TestIntrospectionOverview(TestCase):
    """Verify the documented overview workflow."""

    async def testBehavior(self, app: IApplication) -> None:
        """Check metadata and preserve the state owned by this example.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        reflected = Reflection.callable(describe_report)
        self.assertEqual(reflected.getName(), "describe_report")
        self.assertEqual(
            list(reflected.getSignature().parameters), ["service", "label", "limit"],
        )
        metadata = reflected.getDependencies()
        self.assertEqual(list(metadata.getUnresolved()), ["label"])
        value = await app.invoke(describe_report, label="daily")
        self.assertEqual(value, "Sales:daily:10")
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_overview.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
