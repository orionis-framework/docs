---
title: "Forms, sessions and validation"
description: "Validate a form without saving business data, check its responses and protect both display and submission."
editUrl: true
lastUpdated: false
---

Use an application with [Inertia pages](/en/inertia), sessions and CSRF protection. The example uses the Vue starter.

## Submit a sample title

Add a GET and POST to `routes/pages.py`. The schema accepts titles between 3 and 80 characters. This example acknowledges receipt without writing to a database. In a real action, check permissions before modifying the resource.

```python
from orionis.http import Response
from orionis.inertia import Inertia
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.support.facades import Route


class Report(Schema):
    title: Field[str, MinLength(3), MaxLength(80)]


async def reports(inertia: Inertia) -> Response:
    return await inertia.render("Reports")


async def submit(payload: Report, inertia: Inertia) -> Response:
    return inertia.flash("notice", f"Received: {payload.title}").redirect("/reports")


Route.get("/reports", reports)
Route.post("/reports", submit).pageForm(back="/reports", precognition=True)
```

Create `resources/js/Pages/Reports.vue`. The check button validates the field without executing the action. Final submission validates the input again.

```vue
<script setup lang="ts">
import { Form, usePage } from '@inertiajs/vue3'

const page = usePage()
</script>

<template>
  <main>
    <Form action="/reports" method="post" v-slot="{ errors, processing, validate }">
      <label for="title">Report title</label>
      <input id="title" name="title" :aria-invalid="!!errors.title" />
      <p role="alert" v-if="errors.title">{{ errors.title }}</p>
      <button type="button" @click="validate('title')">Check title</button>
      <button type="submit" :disabled="processing">Send</button>
    </Form>
    <p role="status" v-if="page.flash?.notice">{{ page.flash.notice }}</p>
  </main>
</template>
```

| Action on `/reports` | Expected result |
| --- | --- |
| Enter `A` and check the field | A `Precognition: true` probe returns `422` JSON with field errors. The action does not run. |
| Check `Atlas` | `204` without a body and `Precognition-Success: true`. |
| Submit `A` | `303` to the registered GET. The client receives `props.errors.title` and keeps the form. |
| Submit `Atlas` | `303` and a GET with empty `props.errors`. Read the temporary message from `page.flash.notice`. |

`pageForm` declares an internal GET page for errors. Choose `precognition=True` only for actions with a single input schema and side-effect-free rules. Check permission to validate in route middleware even when the action checks permissions itself. For standard forms omit that option and the check button.

When two forms contain `title`, assign a different error bag to each, for example `error-bag="draft"` and `error-bag="published"` in Vue. The client sends `X-Inertia-Error-Bag` and the server groups the error under `props.errors.draft.title`. Use short ASCII names with letters, digits, hyphens and underscores.

For business rule failures, call `inertia.withErrors({"title": "Title already exists"}, bag="draft")` before returning `inertia.redirect("/reports")`. Do this in the request that handles the form. Use the same bag on the client to keep errors scoped to their form. Omit `bag` for an unnamed form. Its default is `"default"`. A bag separates messages within the visit and grants no access to resources.

```python
from orionis.inertia import Inertia


def duplicate_title(inertia: Inertia):
    inertia.withErrors({"title": "Title already exists"}, bag="draft")
    return inertia.back(fallback="/reports")
```

## Authentication and CSRF

To require session identity at both endpoints, replace the two route declarations above with the following. Configure sign-in and check access to the resource and organization before returning data.

```python
from orionis.auth.middleware import AuthenticateSessionMiddleware

Route.get("/reports", reports).middleware(AuthenticateSessionMiddleware)
Route.post("/reports", submit).middleware(AuthenticateSessionMiddleware).pageForm(
    back="/reports",
    precognition=True,
)
```

When a user loses their session, the built-in [authentication middleware](/en/authentication/middleware) follows the browser redirect to the configured login destination on a compiled Inertia page. A regular unauthenticated JSON request receives `401`. Test both paths.

Keep CSRF protection enabled. On a page GET Orionis prepares the `XSRF-TOKEN` cookie that the official client can send to the same origin in `X-XSRF-TOKEN`. Keep the session ID cookie `HttpOnly`. Use HTTPS, secure cookies and a narrow scope in production. If a token expires, reopen the page and verify the operation's state before resubmitting.

Startup rejects a session cookie without `HttpOnly` or two cookies with the same name. If a user can switch organizations while keeping the same account identifier, regenerate the session on each switch and reauthorize the resource. Transfers are bound to the session, identity and destination. The application defines the active organization.

## Files and transient messages

Uploads use `multipart/form-data`. Let the browser set the boundary and read repeated fields with `await request.form()` and `form.getAll(...)`. Check permissions, type, size and content. Persist an authorized file before the request ends. Do not assume `_method` changes the routing verb.

Returned errors and notices are tied to the session and destination using the temporary `_orionis_visit` parameter. It may appear in `Location`. Exclude it from proxy logs, analytics and traces. Never add it to links manually. The final page should show a clean URL. An expired or consumed batch can return `410`. Only one request may claim a batch. A later disconnect can lose the notice. Store durable outcomes in your application.

Transfers are limited to 16 KiB with a default lifetime of 120 seconds. Send short notices without sensitive data. See [testing and deployment](/en/inertia/testing) for simultaneous tabs, version changes and revoked sessions.

Validate the files and permissions before saving any upload.

```python
from orionis.http import Request
from orionis.http.payload.uploaded_file import UploadedFile


async def uploaded_files(request: Request):
    form = await request.form()
    return [item for item in form.getAll("files") if isinstance(item, UploadedFile)]
```
