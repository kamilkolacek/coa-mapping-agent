"""Keep spreadsheet formulas out of the CSV files the agent writes.

Excel, Google Sheets and other spreadsheets treat a cell that starts with
= + - or @ as a formula. An account name such as =HYPERLINK("http://...") in a
source trial balance would then run when someone opens mapping.csv. Text
cells that start with one of those characters (or a tab or carriage return)
get a leading apostrophe, which spreadsheets show as plain text.

Numbers are left alone, so a negative balance like -12480.33 stays a number.
"""

FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def safe_cell(value):
    """Return the value, with a leading apostrophe if it could run as a formula."""
    if isinstance(value, str) and value.startswith(FORMULA_STARTS) and not is_number(value):
        return "'" + value
    return value


def safe_row(row):
    """safe_cell for every value in a dict (DictWriter) or a list (writer)."""
    if isinstance(row, dict):
        return {k: safe_cell(v) for k, v in row.items()}
    return [safe_cell(v) for v in row]
