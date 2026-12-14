import logging


class ParseIndexFiles:
    def __init__(self) -> None:
        self.base_url = "https://www.sec.gov/Archives/"
        self.logger = logging.getLogger(__name__)

    # def extract_form_links(
    #     self,
    #     index_file_text: str,
    #     form_type: str = "4",
    # ) -> list[str]:
    #     self.logger.info(
    #         "Extracting SEC filing links for form type '%s'.",
    #         form_type,
    #     )

    #     lines = index_file_text.splitlines()
    #     results: list[str] = []

    #     for parts in (line.split("|") for line in lines if "|" in line):
    #         if len(parts) != 5:
    #             continue

    #         cik, name, f_type, date_filed, file_path = parts

    #         if form_type and f_type != form_type:
    #             continue

    #         results.append(self.base_url + file_path)

    #     self.logger.info(
    #         "Extracted %s links for form type '%s'.",
    #         len(results),
    #         form_type,
    #     )

    #     self.logger.debug(
    #         "Completed parsing %s lines from SEC index file.",
    #         len(lines),
    #     )

    #     return results
    
    
    def extract_form_links(
        self,
        index_file_text: str,
        form_type: str = "4",
    ) -> list[str]:
        self.logger.info(
            "Extracting SEC filing links for form type '%s'.",
            form_type,
        )
    
        results: list[str] = []
        lines = index_file_text.splitlines()
    
        for line in lines:
            # Skip blank lines and separator lines.
            if not line.strip() or line.startswith("-"):
                continue
            
            # Company.idx: fixed-width format.
            if "|" not in line:
                if len(line) < 103:
                    continue
                
                filing_type = line[62:79].strip()
                file_path = line[103:].strip()
    
            # Master.idx: pipe-delimited format.
            else:
                parts = line.split("|")
    
                if len(parts) != 5:
                    continue
                
                _, _, filing_type, _, file_path = (
                    part.strip() for part in parts
                )
    
            # Empty form_type returns all filing types.
            if form_type and filing_type != form_type:
                continue
            
            # Only accept valid SEC filing paths.
            if not file_path.startswith("edgar/data/"):
                continue
            
            results.append(self.base_url + file_path)
    
        self.logger.info(
            "Extracted %s filing links for form type '%s'.",
            len(results),
            form_type,
        )
    
        self.logger.debug(
            "Processed %s lines from SEC index file.",
            len(lines),
        )
    
        return results

