
import re


class ReceiptFieldExtractor:

    def extract_fields(self, ocr_text):

        lines = [
            line.strip()
            for line in ocr_text.split("\n")
            if line.strip()
        ]

        # 1. Extract company name
        company = lines[0] if lines else None

        # 2. Extract address
        address = None

        for line in lines[1:]:
            if re.search(
                r"\b(street|road|avenue|lane|city|"
                r"state|zip|postal|floor|building)\b",
                line,
                re.IGNORECASE
            ):
                address = line
                break

        # 3. Extract date
        date = None

        date_pattern = (
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"
            r"|\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b"
        )

        for line in lines:
            match = re.search(date_pattern, line)

            if match:
                date = match.group()
                break

        # 4. Extract total
        total = None

        for line in reversed(lines):

            if re.search(r"\b(grand total|total|amount due)\b",
                         line, re.IGNORECASE):

                amounts = re.findall(
                    r"\d[\d,]*\.\d{2}",
                    line
                )

                if amounts:
                    total = amounts[-1]
                    break

        return {
            "company": company,
            "address": address,
            "date": date,
            "total": total
        }


if __name__ == "__main__":

    sample_text = """
    ABC SUPERMARKET
    123 MAIN STREET
    DATE: 12/05/2019
    SUBTOTAL 100.00
    TAX 10.00
    TOTAL 110.00
    """

    extractor = ReceiptFieldExtractor()

    result = extractor.extract_fields(sample_text)

    print("\nEXTRACTED RECEIPT INFORMATION:\n")

    for key, value in result.items():
        print(f"{key}: {value}")
