import os
import tempfile

from openpyxl import load_workbook

from src.export.excel_writer import export_to_excel, load_influencers_from_excel
from src.models import Influencer, Platform


def _sample_results():
    return {
        Platform.YOUTUBE: [
            Influencer(
                name="AI Creator",
                platform=Platform.YOUTUBE,
                account_name="@aicreator",
                account_link="https://youtube.com/@aicreator",
                follower_count=150000,
                follower_count_display="150.0K",
                avg_views_last_10=45000,
                email="ai@creator.com",
                bio_snippet="AI marketing tips",
                enrichment_status="enriched",
            ),
        ],
        Platform.TIKTOK: [
            Influencer(
                name="TikTok Star",
                platform=Platform.TIKTOK,
                account_name="@tiktokstar",
                account_link="https://tiktok.com/@tiktokstar",
                enrichment_status="pending",
            ),
        ],
    }


def test_export_creates_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test.xlsx")
        export_to_excel(_sample_results(), path)
        assert os.path.exists(path)


def test_export_has_sheets():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test.xlsx")
        export_to_excel(_sample_results(), path)
        wb = load_workbook(path)
        assert "All" in wb.sheetnames
        assert "Youtube" in wb.sheetnames
        assert "Tiktok" in wb.sheetnames


def test_export_all_sheet_row_count():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test.xlsx")
        export_to_excel(_sample_results(), path)
        wb = load_workbook(path)
        ws = wb["All"]
        # Header + 2 data rows
        assert ws.max_row == 3


def test_export_has_new_columns():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test.xlsx")
        export_to_excel(_sample_results(), path)
        wb = load_workbook(path)
        ws = wb["All"]
        headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
        assert "Profile Link" in headers
        assert "Avg Views (Last 10)" in headers
        # "Account Link" should no longer exist
        assert "Account Link" not in headers


def test_roundtrip():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test.xlsx")
        original = _sample_results()
        export_to_excel(original, path)
        loaded = load_influencers_from_excel(path)

        yt = loaded[Platform.YOUTUBE]
        assert len(yt) == 1
        assert yt[0].name == "AI Creator"
        assert yt[0].account_name == "@aicreator"
        assert yt[0].avg_views_last_10 == 45000

        tt = loaded[Platform.TIKTOK]
        assert len(tt) == 1
        assert tt[0].name == "TikTok Star"
