"""Verify each documented frequency independently of the previous task registration."""

import ast
import contextlib
from datetime import UTC, datetime, timedelta
import io
import re
from unittest.mock import patch

from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.interval import IntervalTrigger
from orionis.console.contracts import ISchedule

from lote import bloques

WORDS = {
    k: v
    for k, v in zip(
        "Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Fifteen Twenty TwentyFive Thirty ThirtyFive Forty FortyFive Fifty FiftyFive".split(),
        (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 25, 30, 35, 40, 45, 50, 55),
        strict=True,
    )
}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def expected(method, arguments, keywords):
    if method == "onceAt":
        return "date", datetime(*arguments, tzinfo=UTC)
    if method == "every":
        return "interval", timedelta(**keywords)
    if method == "cron":
        return "calendar", keywords
    standard = {
        "everyMinuteAt": {"minute": "*", "second": arguments[0] if arguments else 0},
        "hourlyAt": dict(zip(("minute", "second"), arguments)),
        "daily": {"hour": 0, "minute": 0, "second": 0},
        "dailyAt": dict(zip(("hour", "minute", "second"), (*arguments, 0, 0))),
        "weekly": {"day_of_week": "sun", "hour": 0, "minute": 0, "second": 0},
        "everyOddHours": {"hour": "1-23/2"},
        "everyEvenHours": {"hour": "0-22/2"},
    }
    if method == "hourly":
        return "interval", timedelta(hours=1)
    if method in standard:
        return "calendar", standard[method]
    weekday = next((day for day in DAYS if method == "every" + day + "At"), None)
    if weekday:
        return "calendar", dict(
            zip(("hour", "minute", "second"), arguments),
            day_of_week=weekday[:3].lower(),
        )
    match = re.fullmatch(
        r"every([A-Za-z]*?)(Seconds|Minutes|Hours|Days|Weeks)(At)?", method
    )
    assert match, method
    number_name, unit, fixed = match.groups()
    if number_name:
        step = WORDS[number_name]
    else:
        step, *arguments = arguments
    if not fixed:
        return "interval", timedelta(**{unit.lower(): step})
    fields = {
        "Days": ("day", "hour", "minute", "second"),
        "Minutes": ("minute", "second"),
        "Hours": ("hour", "minute", "second"),
    }[unit]
    return "calendar", dict(zip(fields, (f"*/{step}", *arguments)))


def next_two(trigger, anchor):
    first = trigger.get_next_fire_time(None, anchor)
    assert first is not None
    return first, trigger.get_next_fire_time(first, first)


def check_trigger(entity, kind, spec):
    trigger = entity.trigger
    if kind == "date":
        assert isinstance(trigger, DateTrigger)
        assert next_two(trigger, spec - timedelta(days=1)) == (spec, None)
        return "DateTrigger, única ejecución " + spec.isoformat()
    if kind == "interval":
        assert isinstance(trigger, IntervalTrigger) and trigger.interval == spec
        first, second = next_two(trigger, trigger.start_date)
        assert second - first == spec
        return f"IntervalTrigger, dos vencimientos separados por {spec}"
    assert isinstance(trigger, CronTrigger)
    reference = CronTrigger(
        timezone=UTC, start_date=entity.start_date, end_date=entity.end_date, **spec
    )
    times = []
    for anchor in (
        datetime(2030, 1, 1, tzinfo=UTC),
        datetime(2030, 1, 31, 23, 59, 58, tzinfo=UTC),
    ):
        actual = next_two(trigger, anchor)
        planned = next_two(reference, anchor)
        assert all(
            a and p and 0 <= (a - p).total_seconds() <= (entity.random_delay or 0)
            for a, p in zip(actual, planned, strict=True)
        ), (actual, planned)
        times.extend(planned)
    return (
        "Calendario "
        + str(spec)
        + ". Vencimientos desde el cierre de enero: "
        + ", ".join(t.isoformat() for t in times[-2:])
    )


async def exercise_calendar(app, locale):
    from jitter import comprobar_jitter, comprobar_selector

    agenda = await comprobar_jitter(app)
    schedule = await app.make(ISchedule)
    rows = []
    for b in bloques({"console"}):
        if not b.page.startswith(locale + "/"):
            continue
        captured = []
        original = type(schedule).command

        def register(self, *args, **kwargs):
            task = original(self, *args, **kwargs)
            captured.append(task)
            return task

        ns = {"schedule": schedule}
        tree = ast.parse(b.code)
        with patch.object(type(schedule), "command", register):
            exec(compile(b.code, f"{b.page}:{b.line}", "exec", dont_inherit=True), ns)
            if b.ordinal == 1:
                ns["Scheduler"]().tasks(schedule)
        task = captured[-1] if captured else ns["task"]
        entity = task.entity()
        assert entity.signature == "reports:build"
        trace = []
        if b.ordinal <= 12:
            method, args, kw = "dailyAt", [2, 30, 0], {}
            if b.ordinal == 2:
                purpose = next(
                    k.value.value
                    for c in ast.walk(tree)
                    if isinstance(c, ast.Call)
                    for k in c.keywords
                    if k.arg == "purpose"
                )
                assert entity.purpose == purpose and entity.args == []
            if b.ordinal == 3:
                assert ns["metadata"].max_instances == 1 and ns["metadata"].coalesce
            if b.ordinal == 4:
                assert entity.coalesce is False
            if b.ordinal == 5:
                assert entity.misfire_grace_time == 60
            if b.ordinal == 6:
                literal = next(
                    n.args[0].value
                    for n in ast.walk(tree)
                    if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and n.func.attr == "purpose"
                )
                assert entity.purpose == literal
            if b.ordinal == 7:
                assert entity.start_date == datetime(2030, 1, 1, 8, tzinfo=UTC)
            if b.ordinal == 8:
                assert entity.end_date == datetime(2030, 12, 31, 23, 59, 59, tzinfo=UTC)
            if b.ordinal == 9:
                assert 0 <= entity.random_delay <= 10
            if b.ordinal == 10:
                assert entity.max_instances == 1
            if b.ordinal == 11:
                event, callback = entity.listeners[0]
                assert (
                    callback is ns["record_execution"]
                    and event is ns["TaskEvent"].EXECUTED
                )
                message = ns["TaskEventData"](
                    code=1, signature="reports:build", retval=7
                )
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    await callback(message)
                assert "reports:build" in output.getvalue() and "7" in output.getvalue()
                trace.append("listener EXECUTED invocado con retval=7")
            if b.ordinal == 12:
                assert entity.listeners and all(
                    fn.__self__ is ns["listener"] for _, fn in entity.listeners
                )
                trace.append(
                    f"{len(entity.listeners)} callbacks registrados del mismo listener"
                )
            if b.ordinal in {2, 4, 5, 6, 7, 8, 9, 10}:
                field = {
                    2: "purpose",
                    4: "coalesce",
                    5: "misfire_grace_time",
                    6: "purpose",
                    7: "start_date",
                    8: "end_date",
                    9: "random_delay",
                    10: "max_instances",
                }[b.ordinal]
                trace.append(
                    field
                    + "="
                    + (
                        "dentro de 0..10"
                        if b.ordinal == 9
                        else str(getattr(entity, field))
                    )
                )
            if b.ordinal == 3:
                trace.append(
                    "entity(max_instances=1, coalesce=True) y assert publicado"
                )
        else:
            call = tree.body[-1].value
            method = call.func.attr
            args = [ast.literal_eval(a) for a in call.args]
            kw = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
        kind, spec = expected(method, args, kw)
        trace.append(check_trigger(entity, kind, spec))
        if b.ordinal >= 13:
            trace.append(comprobar_selector(method, args, kw))
        if b.ordinal in {2, 3, 9}:
            trace.append(agenda)
        shortcut = re.fullmatch(r"every([A-Za-z]+?)(Minutes|Hours|Days)At", method)
        if shortcut:
            from orionis.console.fluent import Task

            alternate = {"Minutes": [37], "Hours": [43, 12], "Days": [17, 43, 12]}[
                shortcut[2]
            ]
            independent = Task("reports:build", args=[])
            assert getattr(independent, method)(*alternate) is True
            rule, fields = expected(method, alternate, {})
            check_trigger(independent.entity(), rule, fields)
            trace.append(
                f"El atajo también conservó los argumentos {tuple(alternate)}."
            )
        rows.append(b.result("ejecutado", " | ".join(trace)))
    return rows
