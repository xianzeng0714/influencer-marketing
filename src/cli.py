import random
import time
from typing import Dict, List, Optional

import click
from rich.console import Console
from rich.table import Table

from src.config import DEFAULT_KEYWORDS, ENRICH_DELAY_MIN, ENRICH_DELAY_MAX
from src.discovery.searcher import discover
from src.enrichment.base import BaseEnricher
from src.enrichment.youtube import YouTubeEnricher
from src.enrichment.tiktok import TikTokEnricher
from src.enrichment.instagram import InstagramEnricher
from src.enrichment.twitter import TwitterEnricher
from src.enrichment.linkedin import LinkedInEnricher
from src.export.excel_writer import export_to_excel, load_influencers_from_excel
from src.models import Influencer, Platform
from src.utils.http_client import create_session
from src.utils.logging_config import setup_logging, get_logger

console = Console()
log = get_logger(__name__)

ENRICHERS: Dict[Platform, type[BaseEnricher]] = {
    Platform.YOUTUBE: YouTubeEnricher,
    Platform.TIKTOK: TikTokEnricher,
    Platform.INSTAGRAM: InstagramEnricher,
    Platform.TWITTER: TwitterEnricher,
    Platform.LINKEDIN: LinkedInEnricher,
}


def _enrich_all(
    results: Dict[Platform, List[Influencer]],
) -> Dict[Platform, List[Influencer]]:
    session = create_session()

    total = sum(len(v) for v in results.values())
    enriched_count = 0

    with console.status("[bold green]Enriching profiles...") as status:
        for platform, influencers in results.items():
            enricher = ENRICHERS[platform](session)
            for i, inf in enumerate(influencers):
                enriched_count += 1
                status.update(
                    f"[bold green]Enriching {platform.value} "
                    f"({enriched_count}/{total}): {inf.account_name}"
                )
                try:
                    influencers[i] = enricher.enrich(inf)
                except Exception as e:
                    log.warning(f"Enrichment failed for {inf.account_link}: {e}")
                    inf.enrichment_status = "error"

                delay = random.uniform(ENRICH_DELAY_MIN, ENRICH_DELAY_MAX)
                time.sleep(delay)

    return results


def _print_summary(results: Dict[Platform, List[Influencer]]) -> None:
    table = Table(title="Discovery Summary")
    table.add_column("Platform", style="cyan")
    table.add_column("Found", justify="right")
    table.add_column("Enriched", justify="right", style="green")
    table.add_column("With Email", justify="right", style="yellow")

    total_found = 0
    total_enriched = 0
    total_email = 0

    for platform in Platform:
        influencers = results.get(platform, [])
        found = len(influencers)
        enriched = sum(1 for i in influencers if i.enrichment_status == "enriched")
        with_email = sum(1 for i in influencers if i.email)

        total_found += found
        total_enriched += enriched
        total_email += with_email

        if found > 0:
            table.add_row(
                platform.value.capitalize(),
                str(found),
                str(enriched),
                str(with_email),
            )

    table.add_row(
        "[bold]Total[/bold]",
        f"[bold]{total_found}[/bold]",
        f"[bold]{total_enriched}[/bold]",
        f"[bold]{total_email}[/bold]",
    )
    console.print(table)


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
def cli(verbose: bool) -> None:
    """Influencer Marketing Discovery Tool"""
    setup_logging(verbose)


@cli.command("discover")
@click.option(
    "--keyword", "-k",
    multiple=True,
    help="Search keywords (can specify multiple). Defaults to AI marketing terms.",
)
@click.option(
    "--platform", "-p",
    type=click.Choice([p.value for p in Platform], case_sensitive=False),
    multiple=True,
    help="Platforms to search (can specify multiple). Defaults to all.",
)
@click.option(
    "--max-results", "-n",
    default=50,
    show_default=True,
    help="Max results per platform.",
)
@click.option(
    "--output", "-o",
    default="influencers.xlsx",
    show_default=True,
    help="Output Excel file path.",
)
@click.option(
    "--no-enrich",
    is_flag=True,
    help="Skip profile enrichment for faster results.",
)
def discover_cmd(
    keyword: tuple,
    platform: tuple,
    max_results: int,
    output: str,
    no_enrich: bool,
) -> None:
    """Discover influencers across social platforms."""
    keywords = list(keyword) if keyword else DEFAULT_KEYWORDS
    platforms = [Platform(p) for p in platform] if platform else None

    console.print(f"[bold]Searching for influencers...[/bold]")
    console.print(f"  Keywords: {', '.join(keywords)}")
    if platforms:
        console.print(f"  Platforms: {', '.join(p.value for p in platforms)}")
    else:
        console.print(f"  Platforms: all")
    console.print(f"  Max results per platform: {max_results}")
    console.print()

    results = discover(platforms=platforms, keywords=keywords, max_results=max_results)

    if not no_enrich:
        results = _enrich_all(results)

    _print_summary(results)

    export_to_excel(results, output)
    console.print(f"\n[bold green]Results exported to {output}[/bold green]")


@cli.command("enrich-file")
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    default=None,
    help="Output Excel file path. Defaults to overwriting input.",
)
def enrich_file_cmd(input_file: str, output: str) -> None:
    """Re-enrich an existing Excel file with profile data."""
    output = output or input_file

    console.print(f"[bold]Loading influencers from {input_file}...[/bold]")
    results = load_influencers_from_excel(input_file)

    total = sum(len(v) for v in results.values())
    console.print(f"  Loaded {total} influencers")
    console.print()

    results = _enrich_all(results)
    _print_summary(results)

    export_to_excel(results, output)
    console.print(f"\n[bold green]Enriched results exported to {output}[/bold green]")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
