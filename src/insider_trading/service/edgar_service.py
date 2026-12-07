import logging
from datetime import datetime
from typing import Any

import pandas as pd

from insider_trading.api.edgar.fetch_index_files import FetchIndexFiles
from insider_trading.api.edgar.fetch_target_forms import FetchTargetForms
from insider_trading.api.edgar.parse_index_files import ParseIndexFiles
from insider_trading.api.edgar.parse_target_forms import ParseTargetForms
from insider_trading.repository.db_connection import DbConnection
from insider_trading.repository.edgar.edgar_repo import EdgarRepo


class EdgarService:
    def __init__(self) -> None:
        self.fetch_index_files = FetchIndexFiles()
        self.fetch_target_forms = FetchTargetForms()
        self.parse_index_files = ParseIndexFiles()
        self.parse_target_forms = ParseTargetForms()

        self.connection = DbConnection().connect()
        self.edgar_repo = EdgarRepo(self.connection)

        self.logger = logging.getLogger(__name__)

    def already_entered(self) -> bool:
        latest_filed_date_str: str | None = (
            self.edgar_repo.get_latest_filing_date()
        )

        if latest_filed_date_str is None:
            return False

        latest_filed_date: datetime = datetime.strptime(
            latest_filed_date_str,
            "%Y-%m-%d",
        )

        return latest_filed_date.date() == datetime.now().date()

    def get_exclude_list(self) -> list[str]:
        sql: str = (
            f"SELECT link FROM {self.edgar_repo.filing_table}"
        )
    
        rows, _ = self.edgar_repo.select_raw(sql)
    
        exclude_list: list[str] = [
            row[0]
            for row in rows
            if isinstance(row[0], str)
        ]

        return exclude_list
        
    
    def fetch_and_store_latest_forms(
        self,
        form_type: str = "4",
        max_days_back: int = 7,
    ) -> dict[str, Any] | None:
        if self.already_entered():
            self.logger.info("Latest filings already entered into the database.")
            return None

        self.logger.info("Fetching list of links to exclude.")
        exclude_list: list[str] = self.get_exclude_list()
        exclude_set: set[str] = set(exclude_list)

        self.logger.info(
            "Found %s links to exclude from fetching.",
            len(exclude_list),
        )

        self.logger.info("Fetching latest index file.")
        index_file_content: str = self.fetch_index_files.get_latest_index_file(
            max_days_back=max_days_back
        )

        self.logger.info("Parsing index file for form links.")
        form_links: list[str] = self.parse_index_files.extract_form_links(
            index_file_content,
            form_type=form_type,
        )

        new_form_links: list[str] = [
            link for link in form_links if link not in exclude_set
        ]

        if not new_form_links:
            self.logger.info("No new SEC forms found.")
            return None

        self.logger.info(
            "Fetching %s new SEC forms.",
            len(new_form_links),
        )

        target_forms: list[str] = self.fetch_target_forms.fetch_forms(
            new_form_links,
        )

        self.logger.info("Parsing and storing target forms.")

        transactions: list[list[dict[str, Any]]] = []
        filings: list[dict[str, Any]] = []

        for form, link in zip(target_forms, new_form_links, strict=True):
            parsed_form: dict[str, Any] = self.parse_target_forms.parse_form_four(
                form,
                link,
            )

            transactions.append(parsed_form["transactions"])
            filings.append(parsed_form["filing"])

        transactions_df: pd.DataFrame = pd.DataFrame(
            [
                transaction
                for form_transactions in transactions
                for transaction in form_transactions
            ]
        )

        filings_df: pd.DataFrame = pd.DataFrame(filings)

        self.edgar_repo.insert_all_from_df(
            transactions_df,
            self.edgar_repo.insider_transaction_table,
        )

        self.edgar_repo.insert_all_from_df(
            filings_df,
            self.edgar_repo.filing_table,
        )

        return {
            "filings": filings_df,
            "transactions": transactions_df,
        }

    def retrieve_latest_transactions(self) -> pd.DataFrame:
        latest_filing_date: str | None = (
            self.edgar_repo.get_latest_filing_date()
        )

        if latest_filing_date is None:
            self.logger.warning("No filing dates found in database.")
            return pd.DataFrame()

        latest_transactions: list[tuple[Any, ...]] = (
            self.edgar_repo.get_insider_transactions_by_filing_date(
                latest_filing_date
            )
        )

        if not latest_transactions:
            self.logger.warning(
                "No insider transactions found for filing date %s.",
                latest_filing_date,
            )
            return pd.DataFrame()

        df = pd.DataFrame(latest_transactions)

        self.logger.info(
            "Retrieved %s insider transactions for filing date %s.",
            len(df),
            latest_filing_date,
        )

        return df

    def close(self) -> None:
            self.connection.close()
            self.logger.info("Closed Edgar database connection.")
    

