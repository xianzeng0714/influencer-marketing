from typing import Dict, List

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from src.extraction.follower_parser import parse_follower_count
from src.models import Influencer, Platform
from src.utils.logging_config import get_logger

log = get_logger(__name__)

COLUMNS = [
    ("Name", 30),
    ("Platform", 12),
    ("Account Name", 25),
    ("Profile Link", 45),
    ("Follower Count", 16),
    ("Avg Views (Last 10)", 18),
    ("Email", 35),
    ("Bio Snippet", 60),
    ("Enrichment Status", 16),
]

HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
LINK_FONT = Font(color="0563C1", underline="single")
THIN_BORDER = Border(
    bottom=Side(style="thin", color="D9D9D9"),
)


def export_to_excel(
    results: Dict[Platform, List[Influencer]],
    output_path: str,
) -> str:
    wb = Workbook()

    # "All" sheet with every influencer
    all_influencers = []
    for platform_influencers in results.values():
        all_influencers.extend(platform_influencers)

    ws_all = wb.active
    ws_all.title = "All"
    _write_sheet(ws_all, all_influencers)

    # Per-platform sheets
    for platform in Platform:
        influencers = results.get(platform, [])
        if not influencers:
            continue
        ws = wb.create_sheet(title=platform.value.capitalize())
        _write_sheet(ws, influencers)

    wb.save(output_path)
    log.info(f"Exported {len(all_influencers)} influencers to {output_path}")
    return output_path


def _write_sheet(ws, influencers: List[Influencer]) -> None:
    # Write header
    for col_idx, (col_name, col_width) in enumerate(COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = col_width

    # Freeze header row
    ws.freeze_panes = "A2"

    # Auto-filter
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}1"

    # Write data
    for row_idx, inf in enumerate(influencers, 2):
        ws.cell(row=row_idx, column=1, value=inf.name)
        ws.cell(row=row_idx, column=2, value=inf.platform.value.capitalize())
        ws.cell(row=row_idx, column=3, value=inf.account_name)

        # Profile link as hyperlink
        link_cell = ws.cell(row=row_idx, column=4, value=inf.account_link)
        if inf.account_link:
            link_cell.hyperlink = inf.account_link
            link_cell.font = LINK_FONT

        ws.cell(row=row_idx, column=5, value=inf.display_followers or inf.follower_count)
        ws.cell(row=row_idx, column=6, value=inf.avg_views_display or inf.avg_views_last_10)
        ws.cell(row=row_idx, column=7, value=inf.email)
        ws.cell(row=row_idx, column=8, value=inf.bio_snippet)
        ws.cell(row=row_idx, column=9, value=inf.enrichment_status)

        # Light border for readability
        for col_idx in range(1, len(COLUMNS) + 1):
            ws.cell(row=row_idx, column=col_idx).border = THIN_BORDER
            ws.cell(row=row_idx, column=col_idx).alignment = Alignment(
                vertical="top", wrap_text=(col_idx == 8)
            )

    # Set row height for header
    ws.row_dimensions[1].height = 25


def load_influencers_from_excel(path: str) -> Dict[Platform, List[Influencer]]:
    wb = load_workbook(path)
    ws = wb["All"]
    results: Dict[Platform, List[Influencer]] = {p: [] for p in Platform}

    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        try:
            platform = Platform(row[1].lower())
        except (ValueError, AttributeError):
            continue

        # Parse avg views from column 6 (index 5)
        avg_views_raw = row[5] if len(row) > 5 else None
        avg_views = None
        if avg_views_raw:
            avg_views = parse_follower_count(str(avg_views_raw))

        inf = Influencer(
            name=row[0] or "",
            platform=platform,
            account_name=row[2] or "",
            account_link=row[3] or "",
            follower_count_display=str(row[4]) if row[4] else "",
            avg_views_last_10=avg_views,
            email=(row[6] or "") if len(row) > 6 else "",
            bio_snippet=(row[7] or "") if len(row) > 7 else "",
            enrichment_status=(row[8] or "pending") if len(row) > 8 else "pending",
        )
        results[platform].append(inf)

    return results
