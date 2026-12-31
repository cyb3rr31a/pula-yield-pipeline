"""Command line entry point: `uv run pula run`."""

from __future__ import annotations

import logging
from typing import Callable

import typer

from pula import clean, config, db, dq, fetch, ingest, mart, report, state

app = typer.Typer(add_completion=False, help="Pula district yield pipeline.")
log = logging.getLogger("pula")


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def _step_fetch(opts: dict) -> None:
    fetch.fetch_crop_csv(force=opts["force_fetch"])
    fetch.fetch_boundaries(simplified=opts["simplified"], force=opts["force_fetch"])


def _step_ingest(opts: dict) -> None:
    with db.connect() as con:
        result = ingest.load_raw_crop(con, config.CROP_CSV, allow_row_drop=opts["allow_row_drop"])
        state.mark_done(con, "ingest", changed=result.status == "loaded")


def _step_clean(opts: dict) -> None:
    with db.connect() as con:
        state.require(con, "clean")
        clean.build_clean(con)
        state.mark_done(con, "clean")


def _step_dq(opts: dict) -> None:
    with db.connect() as con:
        state.require(con, "dq")
        try:
            dq.run_checks(con)
        except dq.DQBlockingError:
            state.mark_done(con, "dq")  # results are current (and blocking); mart and geo are now stale
            report.write_dq_report(con)  # explain the stop before exiting
            raise
        state.mark_done(con, "dq")


def _step_mart(opts: dict) -> None:
    with db.connect() as con:
        state.require(con, "mart")
        mart.build_mart(con)
        state.mark_done(con, "mart")


def _step_geo(opts: dict) -> None:
    from pula import area, geo, geo_report, rice  # noqa: PLC0415  (geopandas import is slow; only load it when needed)

    with db.connect() as con:
        state.require(con, "geo")  # check before the slow boundary load
    adm1, adm2 = geo.load_boundaries()
    with db.connect() as con:
        geo.match_step(con, adm2)
        area.area_step(con, adm2)
        layer = rice.rice_step(con, adm1, adm2)
        geo_report.write_geo_report(
            con, extra_sections=area.report_sections(con, adm2) + rice.report_section(layer)
        )
        state.mark_done(con, "geo")


def _step_report(opts: dict) -> None:
    with db.connect() as con:
        if not state.is_current(con, "dq"):
            raise state.PreconditionError("Cannot write the DQ report: run the pipeline through 'dq' first.")
        report.write_dq_report(con)


# Steps run in this order.
STEPS: dict[str, Callable[[dict], None]] = {
    "fetch": _step_fetch,
    "ingest": _step_ingest,
    "clean": _step_clean,
    "dq": _step_dq,
    "mart": _step_mart,
    "geo": _step_geo,
    "report": _step_report,
}

# Exit codes, so a scheduler can tell failure types apart.
EXIT_FETCH_FAILED = 2
EXIT_DQ_BLOCKED = 3
EXIT_PRECONDITION = 4
EXIT_BAD_DELIVERY = 5


@app.command()
def run(
    steps: str = typer.Option(",".join(STEPS), help="Comma-separated steps to run, in pipeline order."),
    simplified: bool = typer.Option(False, help="Use simplified geoBoundaries geometry (smaller, faster)."),
    force_fetch: bool = typer.Option(False, help="Re-download source files even if present."),
    allow_row_drop: bool = typer.Option(
        False, help="Accept a delivery with far fewer rows than the previous load (normally refused as truncated)."
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run the pipeline end to end, or a subset of steps."""
    _setup_logging(verbose)
    requested = [s.strip() for s in steps.split(",") if s.strip()]
    unknown = [s for s in requested if s not in STEPS]
    if unknown:
        raise typer.BadParameter(f"Unknown steps {unknown}. Choose from {list(STEPS)}")

    opts = {"simplified": simplified, "force_fetch": force_fetch, "allow_row_drop": allow_row_drop}
    for name in STEPS:  # pipeline order, regardless of the order given on the command line
        if name not in requested:
            continue
        log.info("== step: %s", name)
        try:
            STEPS[name](opts)
        except fetch.FetchError as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(code=EXIT_FETCH_FAILED) from exc
        except ingest.DeliveryError as exc:
            log.error("%s", exc)
            raise typer.Exit(code=EXIT_BAD_DELIVERY) from exc
        except dq.DQBlockingError as exc:
            log.error("%s Downstream steps were not run.", exc)
            raise typer.Exit(code=EXIT_DQ_BLOCKED) from exc
        except state.PreconditionError as exc:  # includes mart.MartPreconditionError
            log.error("%s", exc)
            raise typer.Exit(code=EXIT_PRECONDITION) from exc
    log.info("Pipeline finished: %s", ", ".join(n for n in STEPS if n in requested))


@app.command("profile")
def profile_cmd(verbose: bool = typer.Option(False, "--verbose", "-v")) -> None:
    """Profile the raw layer and write reports/profile.md."""
    from pula import profile  # noqa: PLC0415

    _setup_logging(verbose)
    with db.connect() as con:
        profile.write_profile(con)


@app.callback()
def main() -> None:
    """Pula district yield pipeline."""


if __name__ == "__main__":
    app()
