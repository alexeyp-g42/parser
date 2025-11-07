from typing import Mapping, Literal
import datetime
from dateutil.parser import parse, ParserError, parserinfo as ParserInfo
import re


class CustomParserInfo(ParserInfo):
    PIVOT_YEAR = 25

    JUMP = ParserInfo.JUMP + ["_"]

    # Overriding default century pivot for 2-digit years
    def convertyear(self, year: int, century_specified: bool = False) -> int:
        if year <= self.PIVOT_YEAR:
            return 2000 + year
        elif year < 100:
            return 1900 + year
        return year


PARSER_INFO = CustomParserInfo()
YYYY_YEARFIRST_PTRN = re.compile(
    r"^(\d{4})[-_. /,]*(\d{1,2}|[A-Za-z]{3,9})[-_. /,]*\d{1,2}$"
)
YYYY_YEARLAST_PTRN = re.compile(
    r"^\d{1,2}[-_. /,]*(\d{1,2}|[A-Za-z]{3,9})[-_. /,]*(\d{4})$"
)
YY_PTRN = re.compile(r"^(\d{1,2})[-_. /,]*(\d{1,2}|[A-Za-z]{3,9})[-_. /,]*(\d{1,2})$")

PARSER_OPTIONS = (
    (True, False),  # DD/MM/YYYY
    (False, False),
    (False, True),  # YYYY/MM/DD
    (True, True),
)


class DOB:
    __slots__ = ["date", "possible_dates", "num_possible_dates", "value", "error"]

    @staticmethod
    def parse_date(date: str, dayfirst: bool, yearfirst: bool) -> datetime.date | None:
        try:
            return parse(
                date,
                dayfirst=dayfirst,
                yearfirst=yearfirst,
                parserinfo=PARSER_INFO,
                ignoretz=True,
            ).date()
        except ParserError as e:
            return None

    @staticmethod
    def try_parse_int(x: str) -> int | None:
        try:
            return int(x)
        except ValueError:
            return None

    def __init__(self, date: str):
        self.date: str = date
        self.possible_dates: list[datetime.date | None] = [
            self.parse_date(date, dayfirst, yearfirst)
            for dayfirst, yearfirst in PARSER_OPTIONS
        ]
        self.num_possible_dates: int = len(
            set(date for date in self.possible_dates if date is not None)
        )
        self.value: datetime.date | None = None
        self.error: str | None = None

        if self.num_possible_dates == 0:
            raise ValueError("Unknown date format")
        elif self.num_possible_dates == 1:
            self.value = next(date for date in self.possible_dates if date is not None)
        elif (
            self.num_possible_dates == 2
            and (match := YYYY_YEARLAST_PTRN.fullmatch(self.date))
            and (year := self.try_parse_int(match[2]))
            and isinstance(self.possible_dates[0], datetime.date)
            and year == self.possible_dates[0].year
        ):
            self.value = self.possible_dates[0]
        elif (
            self.num_possible_dates == 2
            and (match := YYYY_YEARFIRST_PTRN.fullmatch(self.date))
            and (year := self.try_parse_int(match[1]))
            and isinstance(self.possible_dates[2], datetime.date)
            and year == self.possible_dates[2].year
        ):
            self.value = self.possible_dates[2]
        elif (
            self.num_possible_dates == 2
            and (match := YY_PTRN.fullmatch(self.date))
            and (dayfirst := self.try_parse_int(match[1]))
            and isinstance(self.possible_dates[0], datetime.date)
            and dayfirst == self.possible_dates[0].day
            and (daylast := self.try_parse_int(match[3]))
            and isinstance(self.possible_dates[2], datetime.date)
            and daylast == self.possible_dates[2].day
        ):
            self.error = "Ambiguous date"
        elif (
            self.num_possible_dates == 2
            and (match := YY_PTRN.fullmatch(self.date))
            and (dayfirst := self.try_parse_int(match[1]))
            and isinstance(self.possible_dates[0], datetime.date)
            and dayfirst == self.possible_dates[0].day
        ):
            self.value = self.possible_dates[0]
        elif (
            self.num_possible_dates == 2
            and (match := YY_PTRN.fullmatch(self.date))
            and (daylast := self.try_parse_int(match[3]))
            and isinstance(self.possible_dates[2], datetime.date)
            and daylast == self.possible_dates[2].day
        ):
            self.value = self.possible_dates[2]
        else:
            self.error = "Ambiguous date"

    def is_valid(self) -> bool:
        if self.value is None:
            return False
        return True

    def isoformat(self) -> str | None:
        if self.value is not None:
            return self.value.isoformat()
        return None


def _sanitize(date: str | None) -> str:
    """Sanitize date

    Args:
        date (str | None): date

    Returns:
        str: sanitized date
    """
    return date.strip() if date else ""


def _validate(date: str) -> DOB | str:
    """Creates a dob object and checks whether it is valid or not

    Args:
        date (str): date

    Returns:
        DOB | str: error message (str) if phone number is invalid, otherwise
        a valid DOB instance.
    """
    if not date:
        return "None or Empty date string"

    dob = DOB(date)
    if not dob.is_valid() and dob.error:
        return dob.error

    return dob


def normalize(
    x: str | None,
) -> Mapping[Literal["normalized_value", "error"], str | None]:
    """Normalizes date to ISO 8601 format (YYYY-MM-DD)
    For ambiguous dates with year at last position assumes dayfirst format (DD/MM/YYYY).
    For ambiguous dates with year at first position assumes monthfirst format (YYYY/MM/DD).
    For two digit years pivot of 25 is used ( 25 -> years 00-25 -> 2000-2025;
    otherwise map to 1900–1999.).

    Returns:
        Mapping[Literal["normalized_value", "error"], str | None]:
        Mapping with keys "normalized_value" and "error".
    """
    try:
        date_sanitized = _sanitize(x)
        validated = _validate(date_sanitized)
        if isinstance(validated, str):
            return {"normalized_value": None, "error": validated}
    except ValueError as e:
        return {"normalized_value": None, "error": str(e)}
    return {
        "normalized_value": validated.isoformat(),
        "error": None,
    }
