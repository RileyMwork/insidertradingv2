import logging
import sqlite3
from collections.abc import Generator
from datetime import datetime
from typing import Any

import pandas as pd
import pytest

from insider_trading.repository.delete_base import DeleteBase
from insider_trading.service.edgar_service import EdgarService
from tests.test_data.edgar_repo_test_data import (
    clear_edgar_test_data,
    seed_edgar_test_data,
)


class TestEdgarService:
    # Declare class attributes for mypy
    service: EdgarService
    connection: sqlite3.Connection
    cursor: sqlite3.Cursor
    delete_base: DeleteBase

    @pytest.fixture(autouse=True, scope="class")
    @classmethod
    def setup_and_teardown(cls) -> Generator[None, Any]:
        # Setup
        cls.service = EdgarService()
        cls.connection = cls.service.connection
        cls.cursor = cls.connection.cursor()
        cls.delete_base = DeleteBase(cls.connection)

        seed_edgar_test_data(cls.connection)

        yield

        # Teardown
        try:
            clear_edgar_test_data(cls.connection)
        finally:
            cls.cursor.close()
            cls.connection.close()

    def update_seeded_filing_date(
        self,
        filing_date: str,
    ) -> tuple[int, str]:
        row = self.cursor.execute(
            f"""
            SELECT id, date_entered_into_db
            FROM {self.service.edgar_repo.filing_table}
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()

        if row is None:
            raise AssertionError("No seeded filing found.")

        filing_id = int(row[0])
        original_date = str(row[1])

        self.cursor.execute(
            f"""
            UPDATE {self.service.edgar_repo.filing_table}
            SET date_entered_into_db = ?
            WHERE id = ?
            """,
            (filing_date, filing_id),
        )
        self.connection.commit()

        return filing_id, original_date

    def restore_seeded_filing_date(
        self,
        filing_id: int,
        original_date: str,
    ) -> None:
        self.cursor.execute(
            f"""
            UPDATE {self.service.edgar_repo.filing_table}
            SET date_entered_into_db = ?
            WHERE id = ?
            """,
            (original_date, filing_id),
        )
        self.connection.commit()

    def test_already_entered_returns_false_when_latest_date_is_older(self) -> None:
        yesterday = (datetime.now().date() - pd.Timedelta(days=1)).isoformat()

        filing_id, original_date = self.update_seeded_filing_date(yesterday)

        try:
            result = self.service.already_entered()
            assert result is False
        finally:
            self.restore_seeded_filing_date(filing_id, original_date)

    def test_already_entered_returns_true_when_latest_date_is_today(
        self,
    ) -> None:
        today = datetime.now().date().isoformat()

        filing_id, original_date = self.update_seeded_filing_date(today)

        try:
            result = self.service.already_entered()

            assert result is True

        finally:
            self.restore_seeded_filing_date(filing_id, original_date)

    def test_get_exclude_list_returns_existing_links(self) -> None:
        rows, _ = self.service.edgar_repo.select_raw(
            f"SELECT link FROM {self.service.edgar_repo.filing_table}"
        )

        expected_links = [row[0] for row in rows if isinstance(row[0], str)]

        actual_links = self.service.get_exclude_list()

        assert actual_links == expected_links
        assert len(actual_links) > 0

    def test_fetch_and_store_latest_forms_returns_none_when_already_entered(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        today = datetime.now().date().isoformat()

        filing_id, original_date = self.update_seeded_filing_date(today)

        try:
            with caplog.at_level(logging.INFO):
                result = self.service.fetch_and_store_latest_forms()

            assert result is None
            assert "Latest filings already entered into the database." in caplog.text

        finally:
            self.restore_seeded_filing_date(filing_id, original_date)

    def test_retrieve_latest_transactions_returns_dataframe(self) -> None:
        latest_filing_date = self.service.edgar_repo.get_latest_filing_date()

        assert latest_filing_date is not None

        expected_rows, columns = (
            self.service.edgar_repo.get_insider_transactions_by_filing_date(
                latest_filing_date
            )
        )

        actual_df = self.service.retrieve_latest_transactions()
        expected_df = pd.DataFrame(expected_rows, columns=columns)

        pd.testing.assert_frame_equal(actual_df, expected_df)
        
    def test_retrieve_latest_transactions_logs_success(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        with caplog.at_level(logging.INFO):
            result = self.service.retrieve_latest_transactions()

        assert not result.empty
        assert "Retrieved" in caplog.text
        assert "insider transactions for filing date" in caplog.text

    def test_live_sec_endpoint_fetches_and_parses_form_four(self) -> None:
        # Fetch a real SEC daily index file.
        index_file = self.service.fetch_index_files.get_latest_index_file(max_days_back=7)

        # Extract Form 4 links from the index.
        form_links = self.service.parse_index_files.extract_form_links(
            index_file,
            form_type="4",
        )

        assert form_links, "No Form 4 links found in the SEC index."

        # Fetch the first Form 4 from the live SEC endpoint.
        forms = self.service.fetch_target_forms.fetch_forms([form_links[0]])

        assert len(forms) == 1

        form = forms[0]

        assert "<SEC-DOCUMENT>" in form
        assert "<SEC-HEADER>" in form
        assert "<TYPE>4" in form

        # Parse the fetched Form 4.
        parsed_form = self.service.parse_target_forms.parse_form_four(
            form,
            form_links[0],
        )

        assert "filing" in parsed_form
        assert "transactions" in parsed_form
        assert parsed_form["filing"]["link"] == form_links[0]
        assert parsed_form["filing"]["issuer_trading_symbol"] is not None
        assert isinstance(parsed_form["transactions"], list)
