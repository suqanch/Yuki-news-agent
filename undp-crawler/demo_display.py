"""用于演示录屏的 Rich 终端界面。"""

from collections import Counter
from contextlib import contextmanager
from importlib.metadata import version
import sys

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

from demo_locale import COPY, DEFAULT_LANGUAGE, STATUS_NAMES

STATUS_STYLES = {
    "pending": "dim",
    "running": "cyan",
    "success": "green",
    "failed": "red",
    "restricted": "yellow",
    "partial": "yellow",
    "review": "yellow",
}


class Dashboard:
    def __init__(
        self,
        window,
        source_ids,
        *,
        lang=DEFAULT_LANGUAGE,
        no_color=False,
        no_live=False,
        stream=None,
    ):
        self.copy = COPY[lang]
        self.statuses = STATUS_NAMES[lang]
        self.console = Console(
            file=stream if stream is not None else sys.stdout,
            no_color=no_color,
            markup=False,
            color_system=None if no_color else "auto",
            highlight=False,
        )
        self.animated = self.console.is_terminal and not no_live
        self.window = window
        self.rows = {
            sid: dict(
                status="pending", article_count=0, full_text=0, errors=0, reviews=0
            )
            for sid in source_ids
        }
        self.days = window.dates()
        self.phase = self.copy["ready"]
        self.progress = Progress(
            TextColumn("{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=self.console,
        )
        self.task = self.progress.add_task(
            self.copy["work"], total=len(source_ids) * len(self.days)
        )
        self.live = None

    @contextmanager
    def show(self):
        overview = Text.assemble(
            (self.copy["intro"] + "\n", "bold cyan"),
            f"{self.window.start.isoformat(timespec='seconds')} → "
            f"{self.window.end.isoformat(timespec='seconds')}\n",
            self.copy["scope"].format(sources=len(self.rows), days=len(self.days))
            + "\n",
            f"HTTPX {version('httpx')}  /  Scrapling {version('scrapling')}  /  Rich {version('rich')}",
        )
        self.console.print(
            Panel(overview, title="UNDP Kyrgyzstan Crawler", border_style="cyan")
        )
        if not self.animated:
            yield
            return
        with Live(
            self.render(),
            console=self.console,
            transient=True,
            refresh_per_second=4,
            redirect_stdout=False,
            redirect_stderr=False,
        ) as live:
            self.live = live
            try:
                yield
            finally:
                self.live = None

    def table(self, final=False):
        table = Table(
            title=self.copy["results" if final else "daily"],
            expand=True,
            border_style="dim",
        )
        table.add_column(self.copy["source"], no_wrap=True)
        table.add_column(self.copy["status"], no_wrap=True)
        for label in ("in_window" if final else "fetched", "full", "errors", "review"):
            table.add_column(self.copy[label], justify="right")
        for sid, row in self.rows.items():
            status = row["status"]
            table.add_row(
                sid,
                Text(self.statuses[status], style=STATUS_STYLES[status]),
                *(
                    str(row[key])
                    for key in ("article_count", "full_text", "errors", "reviews")
                ),
            )
        return table

    def render(self):
        keys = ("article_count", "full_text", "errors", "reviews")
        counts = {key: sum(row[key] for row in self.rows.values()) for key in keys}
        return Group(
            Panel(
                Text(f"{self.phase}  ·  " + self.copy["counts"].format(**counts)),
                border_style="cyan",
            ),
            self.progress,
            self.table(),
        )

    def stage(self, phase):
        self.phase = self.copy.get(phase, phase)
        if self.live:
            self.live.update(self.render(), refresh=True)
        elif not self.animated:
            self.console.print(Text(self.phase, style="cyan"))

    def source_started(self, sid, day):
        self.rows[sid]["status"] = "running"
        self.phase = self.copy["collecting"].format(day=day, sid=sid)
        if self.live:
            self.live.update(self.render(), refresh=True)

    def source_finished(self, sid, row):
        self.rows[sid].update(row)
        self.progress.advance(self.task)
        if self.live:
            self.live.update(self.render(), refresh=True)
        elif not self.animated:
            stat = self.progress.tasks[0]
            self.console.print(
                Text(
                    f"{stat.completed:.0f}/{stat.total:.0f}  {self.phase}  "
                    f"{self.statuses[row['status']]}  "
                    + self.copy["counts"].format(**row)
                )
            )

    def finish(self, rows, archive, validation, elapsed, log):
        self.rows = {row["source_id"]: row for row in rows}
        self.console.print(self.table(final=True))
        distribution = Counter()
        for row in rows:
            distribution.update(row["languages"])
        groups = {
            status: ", ".join(
                row["source_id"]
                for row in rows
                if status in row["daily_statuses"] or row["status"] == status
            )
            or "—"
            for status in ("success", "failed", "restricted", "partial", "review")
        }
        languages = (
            " · ".join(
                f"{lang} {count}" for lang, count in sorted(distribution.items())
            )
            or "—"
        )
        summary = self.copy["summary"].format(
            fetched=sum(row["archived_count"] for row in rows),
            records=validation["record_count"],
            full=sum(row["full_text"] for row in rows),
            reviews=validation["review_count"],
        )
        lines = [
            summary,
            f"{self.copy['languages']}   {languages}",
            *(f"{self.statuses[status]}   {value}" for status, value in groups.items()),
            f"ZIP   {archive}",
            f"{self.copy['validated']} · {validation['bytes']:,} B · SHA-256 {validation['sha256']}",
            f"{self.copy['log']}   {log}",
            self.copy["elapsed"].format(seconds=elapsed),
        ]
        self.console.print(
            Panel(
                Text("\n".join(lines)),
                title=self.copy["finished"],
                border_style="green",
            )
        )
