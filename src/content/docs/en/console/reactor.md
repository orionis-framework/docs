---
title: "Reactor command explorer"
description: "Find, review and run Orionis commands in an interactive terminal. Switch languages, use compact or text mode and reload project commands."
editUrl: true
lastUpdated: false
---

Open **Reactor** from the application directory that contains `pyproject.toml` and `bootstrap/app.py`. Orionis 1.21.0 lets you explore the commands this application has registered and prepare the next run without leaving the terminal.

```shell
uv run orionis reactor
```

## Try a read-only command

1. Type `about` to filter the command list. Use the arrow keys to select the command that displays the framework version.
2. Press **Enter** to prepare it. Check the signature and preview. Press **Esc** to go back without running it.
3. Open `about` again and press **Enter** from the review screen to run it. Read the output and return to the explorer.
4. Use **F6** to find the signature in this session's history. Press **Esc** to go back or **Ctrl+D** to exit.

You can also enter a command with its arguments, such as `make:http-controller Order --api`. Review its fields with **Tab** and **Shift+Tab**. Use **Space** to toggle a flag. This example creates a file if executed. Press **Esc** to discard it.

## Choose a display and language

```shell
uv run orionis reactor --help
uv run orionis reactor --compact --lang en
uv run orionis reactor --plain
uv run orionis reactor --lang es
```

| Option | Behavior |
| --- | --- |
| `--help` | Print session options and exit. |
| `--compact` | Show one panel. The full layout needs at least 120 columns and 30 rows. |
| `--plain` | Present numbered commands and a text prompt in a terminal. |
| `--lang en` or `--lang es` | Select the interface language. English is the default regardless of `app.locale`. Descriptions retain the language used by each command author. |

When input **or** output is redirected, Reactor prints the list once and exits. For automation, invoke the desired signature directly, for example `uv run orionis about`.

## Navigate and review

| Key | Action |
| --- | --- |
| **F1** or `:help` | Show options and shortcuts. |
| **F2** or `:view` | Switch the compact view on or off. |
| **F4** | Pin or unpin the selection. Type `:favorites` to show pinned commands. |
| **F5** or `:reload` | Restart application discovery after editing a command or console route. |
| **F6** or `:history` | Prepare a recent command again. |
| **F7** while editing or `:isolated <signature>` | Request execution in a separate CLI process. |
| `:run <signature>` | Prepare an exact name. Use `:run reactor` for a project command named `reactor`. |
| **Esc** | Return to the previous view or exit from the main view. |
| **Ctrl+D** or `:exit` | Leave the session. |

The first run of a project command and operations with significant effects, such as `db:wipe`, require an additional review. **Enter initially cancels** at that prompt. After checking the target and arguments, use **Tab** then **Enter**, or **F8**, to continue. The command's own checks still apply.

Session history retains up to 100 signatures with exit codes and durations. Argument values and command output are omitted. Supply the arguments again when preparing another run.

## Related interfaces

- The [built-in catalog](/en/console/built-in-commands) covers the 76 native signatures. The launcher selects this explorer separately. The live list also reflects [project commands](/en/console/creating-commands) and [console routes](/en/console/command-routing).
- Use the [Reactor service and facade](/en/console/reactor-and-injection) to dispatch commands from Python.
- A project may include a compatibility file called `reactor`. Running `uv run python reactor list` through that file requests a command list. The interactive entry point is `uv run orionis reactor`.
