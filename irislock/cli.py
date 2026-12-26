"""Initial IrisLock command-line entry point."""

import typer
from rich.console import Console

from . import __version__

app = typer.Typer(
    add_completion=False,
    help="Open-source biometric authentication for Linux.",
    invoke_without_command=True,
)
console = Console()


@app.callback()
def main_command(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        help="Show the installed IrisLock version.",
    ),
) -> None:
    if version:
        console.print(f"IrisLock {__version__}")
        raise typer.Exit()

    if ctx.invoked_subcommand is None:
        console.print("[bold cyan]IrisLock[/bold cyan] — Linux biometric application")
        console.print(
            "This installation currently provides the Phase 1 package foundation. "
            "Camera, enrollment, and authentication commands are not available yet."
        )


def main() -> None:
    """Run the installed command-line application."""
    app()
