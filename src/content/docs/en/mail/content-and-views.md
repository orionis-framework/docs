---
title: "Mail content and views"
description: "Declare HTML and text bodies, pass data to Jinja templates, and generate a preview without sending mail."
editUrl: true
lastUpdated: false
---

`Content` declares the bodies of an email. It can hold literal text, literal HTML, an HTML view, a text view, or an HTML/text combination. The composer turns this declaration into MIME parts before using the transport. Constructing it neither returns an HTTP response nor processes templates.

For a reusable notification, return `Content` from [`Mailable.content()`](/en/mail/composing-mail#mailable-content). You can also pass `Content` directly to `send()`; its variants and callbacks are covered in [sending and results](/en/mail/sending-and-results).

<a id="content"></a>
From your existing application root, see the [application context guide](/en/mail#mail-demo), using the existing configured runtime. The following components run inside that application; `Content`, `Envelope` and `Attachment` declarations can also be constructed without booting it.

## Complete Content declaration

All arguments are optional and keyword-only, but at least one body must be declared:

```text
Content(
    *,
    view: str | None = None,
    html: str | None = None,
    text: str | None = None,
    text_view: str | None = None,
    data: Mapping[str, object] | None = None,
)
```

`Content` is an immutable dataclass. It has no factory methods: construct it directly with these five properties. `None` means that source is undeclared. Bodies and identifiers must be strings; they do not accept `bytes`, `Response`, response schemas, or pending view objects.

```python
from orionis.mail import Content

body = Content(text="Export ready.", html="<p>Export ready.</p>")
assert body.text == "Export ready."
```

<a id="content-text"></a>
### `text`: literal text

Use it for plain-text messages and straightforward alternatives that need no template. It is preserved literally, without interpreting Jinja or escaping HTML:

```python
from orionis.mail import Content

content = Content(text="Your report is ready. Reference: REPORT-1042.")
assert content.text == "Your report is ready. Reference: REPORT-1042."
literal = Content(text="The marker {{ name }} is literal text.")
assert "{{ name }}" in literal.text
```

An empty string `""` is a valid, empty body. A message with only `text` is composed as `text/plain`.

<a id="content-html"></a>
### `html`: literal HTML

Use it when you already have the final HTML. It is not rendered with Jinja and receives no `data` values. When interpolating external data manually, escape values intended as HTML text:

```python
from html import escape
from orionis.mail import Content

name = "Ana & Luis"
content = Content(
    html=f"<p>Welcome, {escape(name)}.</p>",
    text=f"Welcome, {name}.",
)
assert "Ana &amp; Luis" in content.html
assert "Ana & Luis" in content.text
```

Only `html` produces `text/html`; `html` together with `text` produces `multipart/alternative`. The framework does not automatically derive a text version from HTML.

<a id="content-view"></a>
### `view`: view for the HTML alternative

The composer asks the view engine to render the identifier with `data`. The result becomes the HTML body:

```python
from orionis.mail import Content

content = Content(
    view="emails.template_welcome",
    text="Welcome, Ana.",
    data={"name": "Ana"},
)
assert content.view == "emails.template_welcome"
```

With the default Jinja engine, `emails.template_welcome` resolves to `emails/template_welcome.html` within the configured view paths. Do not combine `view` with `html`: both define the same alternative and the constructor raises `MailCompositionException`, even when literal HTML is `""`.

<a id="content-text_view"></a>
### `text_view`: view for the text alternative

Use it for plain text with conditions, loops, or more content than is convenient in a Python string:

```python
from orionis.mail import Content

content = Content(
    view="emails.template_welcome",
    text_view="emails/template_welcome.txt",
    data={"name": "Ana", "features": ["Projects", "Reports"]},
)
assert content.text_view == "emails/template_welcome.txt"
```

`text_view` can be used alone or with `view` or `html`. It cannot be combined with `text`. Both views receive the same `data`; the composer renders `text_view` first and then `view`.

To preserve an extension other than `.html`, use a path containing `/`: `emails/template_welcome.txt`. When an identifier contains no `/`, the normalizer replaces its dots with separators; `emails.template_welcome.txt` would look for `emails/template_welcome/txt.html`. Empty strings are invalid for both `view` and `text_view`.

<a id="content-data"></a>
### `data`: explicit view context

Accepts a `Mapping[str, object]`. `None` becomes an empty mapping. Every top-level key must be a string. Context does not apply to literal `text` or `html`.

```python
from orionis.mail import Content

features = ["Projects"]
data = {"name": "Ana", "features": features}
content = Content(view="emails.template_welcome", data=data)
features.append("Reports")
data["name"] = "Luis"
assert content.data["name"] == "Ana"
assert content.data["features"] == ("Projects",)
```

The constructor recursively copies and freezes owned mappings, lists, tuples, and sets: read-only mappings, tuples for sequences, and `frozenset` for sets. It rejects cycles between these containers. Opaque objects retain their identity; the internal state of models, services, and other instances is not frozen. For stable context, extract the required values beforehand instead of passing entities that continue to change.

A `Mailable`'s attributes are not implicitly added. Explicit context keys take precedence over Jinja globals with the same name. Do not depend on an available HTTP `Request`: mail can also be composed from services or commands.

## Create the templates

With default configuration, views belong in `resources/views`. You can use inheritance, blocks, includes, filters, and globals from the [view engine](/en/views). For example, create these three files.

`resources/views/emails/layout.html`:

```html
<!doctype html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title>{% block title %}Example App{% endblock %}</title>
    </head>
    <body>
        <main>{% block content %}{% endblock %}</main>
        <footer>Example App</footer>
    </body>
</html>
```

`resources/views/emails/template_welcome.html`:

```html
{% extends "emails/layout.html" %}

{% block title %}Welcome{% endblock %}

{% block content %}
    <h1>Welcome, {{ name }}.</h1>
    <p>These features are available:</p>
    <ul>
        {% for feature in features %}
            <li>{{ feature }}</li>
        {% endfor %}
    </ul>
{% endblock %}
```

`resources/views/emails/template_welcome.txt`:

```jinja
{% autoescape false %}
Welcome, {{ name }}.

These features are available:
{% for feature in features %}
- {{ feature }}
{% endfor %}
{% endautoescape %}
```

The engine uses `view.autoescape`, enabled by default for `.txt` files too; the extension does not disable escaping. The `{% autoescape false %}` block in this example belongs only to the `text/plain` alternative, preserving characters such as `&`. Keep escaping enabled in the HTML template. Do not mark external data `safe` to bypass escaping.

Internal Jinja identifiers, such as the `extends` target, are loader paths (`emails/layout.html`), not Orionis's normalized dotted entry notation. When multiple paths are configured, they are searched in order. Directories, caching, globals, and extensions are managed in [view configuration](/en/views/configuration-and-cache).

## Return both views from a Mailable

Save this class in `app/notifications/welcome_templates_mail.py` and use the templates above:

```python
from orionis.mail import Content, Envelope, Mailable


class WelcomeTemplatesMail(Mailable):
    """Declare matching HTML and text views with an explicit context."""

    __slots__ = ("recipient", "name", "features")

    def __init__(self, recipient: str, name: str) -> None:
        """Store the data and dependencies needed by the notification.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.
        name : str
            Display name included in the message content.

        Returns
        -------
        None
            Retain inputs without sending a message.
        """
        self.recipient = recipient
        self.name = name
        self.features = ("Projects", "Reports")

    def envelope(self) -> Envelope:
        """Declare the message subject and recipient options.

        Returns
        -------
        Envelope
            Headers augmented by explicit sending options.
        """
        return Envelope(subject="Welcome", to=self.recipient)

    def content(self) -> Content:
        """Declare the notification's literal bodies or template context.

        Returns
        -------
        Content
            Content rendered only when the message is prepared.
        """
        return Content(
            view="emails.template_welcome",
            text_view="emails/template_welcome.txt",
            data={"name": self.name, "features": self.features},
        )
```

The envelope above supplies a recipient and subject. To store the message locally, select the `file` mailer and supply a sender from an asynchronous action in the booted application.

```python
from app.notifications.welcome_templates_mail import WelcomeTemplatesMail
from orionis.mail import MailResult
from orionis.support.facades import Mail


async def archive_welcome() -> MailResult:
    """Store the template-based welcome message through the file mailer.

    Returns
    -------
    MailResult
        Local publication outcome and the stored MIME file path.
    """
    return await (
        Mail.mailer("file")
        .fromAddress("welcome@example.test")
        .send(WelcomeTemplatesMail("ana@example.test", "Ana & Luis"))
    )
```

The result’s `file_path` points to a MIME message with HTML and plain-text alternatives. If `MAIL_FROM_ADDRESS` supplies the sender, you can omit `fromAddress()`. Without either, this envelope raises `MailCompositionException` before the file is written.

When passing `Content` directly to `send()`, do not add a `data` argument: it already belongs to the declaration. The `send("emails.template_welcome", data)` form builds an HTML view declaration; it does not interpret the string as literal HTML or add a text alternative automatically.

## Composition flow

```mermaid
flowchart TD
    accTitle: Resolving mail bodies and views
    A[Validated Content] --> B{Has text_view?}
    B -->|Yes| C[await engine.render text_view + data]
    B -->|No| D[Keep literal text or None]
    C --> E{Has view?}
    D --> E
    E -->|Yes| F[await engine.render view + data]
    E -->|No| G[Keep literal html or None]
    F --> H[Prepare attachments and compose MIME]
    G --> H
    H --> I[Selected transport]
```

The composer uses `await IViewEngine.render(template, context)` and requires a `str` result. Views do not generate HTTP responses. A missing template, rendering error, or result of another type prevents reaching the transport and becomes `MailCompositionException`; engine failures retain their original exception as the cause.

The configured Jinja uses `Undefined`, not `StrictUndefined`: a missing simple variable may render empty. Do not use rendering as a substitute for validating notification data.

<a id="view-rendering"></a>
## Generate a preview without sending

To obtain only HTML, inject `IViewEngine` into a controller. This example uses the mailable's own `Content`:

```python
from app.notifications.welcome_templates_mail import WelcomeTemplatesMail
from orionis.http import HTMLResponse
from orionis.view.contracts.engine import IViewEngine


class MailPreviewController:
    """Render a notification's HTML without preparing or sending MIME."""

    async def __call__(self, view: IViewEngine) -> HTMLResponse:
        """Render the mail template as an HTTP HTML preview.

        Parameters
        ----------
        view : IViewEngine
            Configured asynchronous template engine.

        Returns
        -------
        HTMLResponse
            Rendered HTML without validating mail delivery or attachments.
        """
        content = WelcomeTemplatesMail("ana@example.com", "Ana & Luis").content()
        assert content.view is not None
        html = await view.render(content.view, dict(content.data or {}))
        return HTMLResponse(html)
```

The HTTP flow injects the engine into the action. You can also receive it in an asynchronous service's constructor. This preview sends no mail and does not validate the envelope, attachment reads, or transport. Direct engine errors retain their view exception types; conversion to `MailCompositionException` happens during mail composition. To prepare the complete MIME message without sending, see [`MailComposer.prepare()`](/en/mail/api-reference#composer-prepare).

```python
from orionis.mail.composer import MailComposer
from orionis.mail import Content, Envelope


async def prepare_preview(composer: MailComposer):
    envelope = Envelope(from_address="team@example.com", to="reader@example.com", subject="Report")
    return await composer.prepare(envelope, Content(text="Report ready."), ())
```

## Combinations and limits

| Declaration | Resulting bodies |
| --- | --- |
| `text` or `text_view` | One `text/plain` part. |
| `html` or `view` | One `text/html` part. |
| One text source and one HTML source | `multipart/alternative`, text first and HTML second. |
| Any of the above with attachments | Body parts are preserved and attachments are added to `multipart/mixed`. |

`Content()` without a body, duplicate sources for an alternative, incorrect value types, and invalid context raise `MailCompositionException` during declaration. There is no automatic Markdown processing, CSS inlining, or HTML-to-text conversion. Prepare such results beforehand and declare them as compatible strings or views.

<a id="run-both-alternatives-and-verify-escaping"></a>

## Optional check: Run both alternatives and verify escaping

From your existing application root, add this complete module as `app/console/commands/mail_views_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis mail:views-demo`. The command receives services from the active container; it neither starts nor closes another application. It selects the configured `file` mailer and retains its output for inspection. Add these two new templates under your configured view path (the standard path is `resources/views/`); if either name exists, choose another and update the command keys. `emails/docs_mail_views.html`:

```html
{% autoescape true %}<p>Hello, {{ name }}.</p>{% endautoescape %}
```

`emails/docs_mail_views.txt`:

```jinja
{% autoescape false %}Hello, {{ name }}.{% endautoescape %}
```

```python
"""Run the documented checks within the existing application lifecycle."""

from email import policy
from email.parser import BytesParser

from orionis.console.base import BaseCommand
from orionis.mail import Content, MailStatus
from orionis.mail.contracts import IMailManager
from orionis.mail.exceptions import MailCompositionException


class MailViewsDemoCommand(BaseCommand):
    """Inspect configured mail views and escaping."""

    signature: str = "mail:views-demo"
    description: str = "Inspect configured mail views and escaping."
    timestamps: bool = False

    async def handle(self, manager: IMailManager) -> int:
        """Inspect configured mail views and escaping.

        Parameters
        ----------
        manager : IMailManager
            Native mail manager supplied by the existing application.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        branch = (
            manager.mailer("file")
            .fromAddress("notices@example.test")
            .to("ana@example.test")
        )
        context = {"name": "Ana & Luis"}
        content = Content(
            view="emails.docs_mail_views",
            text_view="emails/docs_mail_views.txt",
            data=context,
        )
        context["name"] = "A different value"
        result = await branch.subject("Welcome").send(content)
        assert result.status is MailStatus.STORED
        assert result.file_path is not None
        mime = BytesParser(policy=policy.default).parsebytes(
            result.file_path.read_bytes()
        )
        assert mime.get_content_type() == "multipart/alternative"
        assert mime.get_body(("plain",)).get_content().strip() == "Hello, Ana & Luis."
        assert (
            mime.get_body(("html",)).get_content().strip()
            == "<p>Hello, Ana &amp; Luis.</p>"
        )
        literal = await branch.html("<p>{{ name }}</p>")
        assert literal.file_path is not None
        parsed = BytesParser(policy=policy.default).parsebytes(
            literal.file_path.read_bytes()
        )
        assert parsed.get_content().strip() == "<p>{{ name }}</p>"
        try:
            await branch.send(Content(view="emails.does_not_exist"))
        except MailCompositionException as error:
            assert error.__cause__ is not None
        else:
            raise AssertionError("A missing view must fail before transport")
        for invalid in (
            {},
            {"view": "emails.docs_mail_views", "html": ""},
            {"text": "", "text_view": "x"},
        ):
            try:
                Content(**invalid)
            except MailCompositionException:
                pass
            else:
                raise AssertionError("Conflicting or absent bodies must be rejected")
        print("views: text + HTML, escaping and copied context verified")
        print("literal HTML: unchanged; missing view: no message published")
        return 0
```

Run `uv run orionis mail:views-demo`. It should exit with code zero and print the checks described in its code. Published `.eml` files remain under your application retention policy; the command changes neither the default mailer nor SMTP settings. Composition errors occur before invoking the transport.
