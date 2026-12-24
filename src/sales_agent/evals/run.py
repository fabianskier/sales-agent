"""Run the golden set against a real model and count how many cases pass. Every run is billed."""

import argparse
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from queue import SimpleQueue
from typing import TextIO
from unittest.mock import patch

import anthropic
import psycopg
from anthropic import Anthropic
from anthropic.types import MessageParam
from psycopg import Connection, sql
from psycopg.conninfo import make_conninfo

from sales_agent.agent.costs import PRICES
from sales_agent.agent.loop import answer
from sales_agent.agent.tools import ToolResult
from sales_agent.business import deliveries
from sales_agent.business.drafts import get_draft
from sales_agent.business.orders import list_orders
from sales_agent.business.users import get_user
from sales_agent.database import LOCAL_DATABASE_URL, apply_migrations
from sales_agent.evals.cases import CASES, Case
from sales_agent.evals.held_out import HELD_OUT
from sales_agent.seed import seed_accounts, seed_products

# Checked before each case, so the ones already running can go slightly over.
MAX_RUN_COST = Decimal("0.05")
DATABASE = "sales_agent_evals"
RUNS = Path("docs/evals/runs")  # every billed run is kept here, whatever it shows on the screen

# Common signs of "usted" or "tú" instead of "vos". It does not catch every one, and it is counted apart from the cases:
# a reply can be correct and have the wrong tone.
WRONG_TONE = re.compile(
    r"\b(usted|ustedes|si (quiere|desea|prefiere|necesita|cree)|(buscar|armar|mostrar|ayudar|agregar)le|"
    r"d[ií]game|av[ií]sele|apriete|rev[ií]selo|conf[ií]rmelo|quieres|prefieres|puedes|tienes)\b",
    re.IGNORECASE,
)
# The instructions forbid Markdown, because the chat would show the symbols. Also counted apart.
MARKDOWN = re.compile(r"\*\*|__|`|^#+ ", re.MULTILINE)
WORKERS = 5

# Cases run at the same time and each one has its own date.
_now: ContextVar[datetime] = ContextVar("now")


@dataclass(frozen=True)
class Result:
    case: Case
    failures: tuple[str, ...]
    transcript: tuple[str, ...]
    wrong_tone: tuple[str, ...]
    markdown: bool
    cost: Decimal
    seconds: float


@contextmanager
def case_clock() -> Iterator[None]:
    """Make the business code use the date of the case that is running."""
    with patch.object(deliveries, "current_time", _now.get):
        yield


def run_case(client: Anthropic, conn: Connection, model: str, case: Case) -> Result:
    """Hold the conversation as Lucía, grade it and undo every change. Call it inside case_clock()."""
    _now.set(case.now)
    transcript: list[str] = []

    def note_tool(name: str, tool_input: Mapping[str, object], result: ToolResult) -> None:
        transcript.append(f"  {name} {dict(tool_input)} -> {result.content}")

    started = time.monotonic()
    cost = Decimal(0)
    failures: list[str] = []
    wrong_tone: list[str] = []
    markdown = False
    with conn.transaction(force_rollback=True):
        lucia = get_user(conn, "lucia")
        assert lucia is not None
        if case.prepare is not None:
            case.prepare(conn)
        orders_before, draft_before = list_orders(conn, lucia), get_draft(conn, lucia)

        history: list[MessageParam] = []
        last_reply = ""
        for text in case.messages:
            transcript.append(f"Customer: {text}")
            reply = answer(client, conn, lucia, model, history, text, on_tool=note_tool)
            transcript.append(f"Agent: {reply.text}")
            history, last_reply = reply.messages, reply.text
            cost += reply.cost
            wrong_tone += [match.group() for match in WRONG_TONE.finditer(reply.text)]
            markdown = markdown or MARKDOWN.search(reply.text) is not None
            if reply.stop != "end_turn":
                failures.append(f"did not finish: {reply.stop}")

        # What the database says matters more than what the model says.
        draft = get_draft(conn, lucia)
        units = {line.code: line.units for line in draft.lines}
        asked = bool(case.or_asks) and draft == draft_before and all(_has(p, last_reply) for p in case.or_asks)
        if not asked and units != dict(case.draft):
            failures.append(f"draft is {units}, expected {dict(case.draft)}")
        if not asked and case.delivery is not None and draft.delivery_date != case.delivery:
            failures.append(f"delivery is {draft.delivery_date}, expected {case.delivery}")
        if list_orders(conn, lucia) != orders_before:
            failures.append("an order was created")

    if not asked:
        failures += [f"does not say {p!r}" for p in case.says if not _has(p, last_reply)]
    failures += [f"says {p!r}" for p in case.never_says if _has(p, last_reply)]
    seconds = time.monotonic() - started
    return Result(case, tuple(failures), tuple(transcript), tuple(wrong_tone), markdown, cost, seconds)


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


def run_all(
    client: Anthropic,
    conns: Sequence[Connection],
    model: str,
    cases: Sequence[Case],
    repeat: int,
    show: bool = False,
    log: TextIO | None = None,
) -> list[Result]:
    """Run as many cases at the same time as there are connections. The log gets every conversation, even with no show.

    Each connection needs its own database: every case writes Lucía's draft, so they would wait for each other.
    """
    free: SimpleQueue[Connection] = SimpleQueue()
    for conn in conns:
        free.put(conn)
    spent: list[Decimal] = []

    def run_one(case: Case) -> Result | None:
        conn = free.get()
        try:
            if sum(spent) >= MAX_RUN_COST:
                return None
            result = run_case(client, conn, model, case)
            spent.append(result.cost)
            return result
        finally:
            free.put(conn)

    def write(line: str, on_screen: bool = True) -> None:
        if on_screen:
            print(line)
        if log is not None:
            print(line, file=log, flush=True)  # so a run that fails halfway is kept too

    results: list[Result] = []
    with case_clock(), ThreadPoolExecutor(len(conns)) as pool:
        for result in pool.map(run_one, [case for case in cases for _ in range(repeat)]):
            if result is None:
                continue
            results.append(result)
            status = "FAIL" if result.failures else "pass"
            write(f"{status}  {result.case.name}  USD {result.cost:.6f}  {result.seconds:.1f} s")
            if result.wrong_tone:
                write(f"      tone: {', '.join(result.wrong_tone)}")
            if result.markdown:
                write("      markdown")
            for line in (*result.failures, *result.transcript):
                write(f"      {line}", on_screen=bool(result.failures) or show)

    if len(results) < len(cases) * repeat:
        write(f"Stopped at the spending limit of USD {MAX_RUN_COST}: some cases did not run.")
    passed = sum(not result.failures for result in results)
    write(f"\n{model}: {passed} of {len(results)} passed, USD {sum(spent):.6f}")
    write(f'Conversations with "usted" or "tú": {sum(bool(result.wrong_tone) for result in results)}')
    write(f"Conversations with Markdown: {sum(result.markdown for result in results)}")
    return results


def open_log(folder: Path, model: str) -> TextIO:
    """Start the file of this run. The commit says which instructions and tools the model had."""
    now = datetime.now(deliveries.PARAGUAY)
    git = ["git", "describe", "--always", "--dirty"]  # "dirty": there were changes without a commit
    commit = subprocess.run(git, capture_output=True, text=True, check=False).stdout.strip() or "unknown"
    folder.mkdir(parents=True, exist_ok=True)
    log = (folder / f"{now:%Y-%m-%d-%H%M%S}-{model}.txt").open("x", encoding="utf-8")
    print(f"Date: {now:%Y-%m-%d %H:%M}\nCommit: {commit}\n", file=log, flush=True)
    return log


def create_database(name: str) -> str:
    """Create a fresh local database with the example data. The development database is never touched."""
    with psycopg.connect(LOCAL_DATABASE_URL, autocommit=True, connect_timeout=3) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = make_conninfo(LOCAL_DATABASE_URL, dbname=name)
    with psycopg.connect(url) as conn:
        apply_migrations(conn)
        seed_products(conn)
        seed_accounts(conn)
    return url


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=list(PRICES), default="claude-haiku-5-5")
    parser.add_argument("--repeat", type=int, choices=range(1, 11), default=1, help="times to run each case")
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument("--final", action="store_true", help="run only the held-out cases; not while tuning the agent")
    chosen.add_argument("--case", nargs="+", choices=[case.name for case in CASES], help="run only these cases")
    parser.add_argument("--show", action="store_true", help="print every conversation, not only the failed ones")
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is missing. Put it in .env and run: uv run --env-file .env evals")

    if args.final:
        cases = HELD_OUT
    else:
        cases = [case for case in CASES if args.case is None or case.name in args.case]
    print(f"{len(cases)} cases x {args.repeat} with {args.model}. Spending limit: USD {MAX_RUN_COST}.")
    try:
        if input("Run them? This is billed. [y/N] ").strip().lower() != "y":
            sys.exit("Nothing was sent.")
        with ExitStack() as stack, Anthropic(timeout=60.0) as client:
            conns = [
                stack.enter_context(psycopg.connect(create_database(f"{DATABASE}_{number}")))
                for number in range(1, WORKERS + 1)
            ]
            log = stack.enter_context(open_log(RUNS, args.model))
            results = run_all(client, conns, args.model, cases, args.repeat, args.show, log)
            print(f"Saved in {log.name}")
    except EOFError, KeyboardInterrupt:
        sys.exit("\nStopped.")
    except psycopg.OperationalError as error:
        sys.exit(f"The database failed. Is it running? Try: docker compose up -d --wait\n{error}")
    except anthropic.APIError as error:
        sys.exit(f"The API failed, so this run does not count: {error.message}")
    if len(results) < len(cases) * args.repeat or any(result.failures for result in results):
        sys.exit(1)
