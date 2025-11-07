from typing import Mapping, Literal
import phonenumbers as phn
import re


def _sanitize(phone_number: str | None) -> str:
    """Removes common phone number formating characters, such as: [-_ ().].
    Also replaces international prefix 00 with +.

    Args:
        phone_number (str | None): phone number

    Returns:
        str: sanitized phone number
    """
    phone_number = phone_number.strip() if phone_number else ""
    for char in ("-", "_", " ", "(", ")", "."):
        if char in phone_number:
            phone_number = phone_number.replace(char, "")

    if phone_number.startswith("00"):
        phone_number = "+" + phone_number[2:]

    return phone_number


def _validate(phone_number: str) -> phn.PhoneNumber | str:
    """Checks whether the phone number is a valid international or local UAE number.

    Args:
        phone_number (str): phone number

    Returns:
        phn.PhoneNumber | str: error message (str) if phone number is invalid, otherwise
        a valid phone number instance.
    """

    if not re.fullmatch(r"^\+?\d+$", phone_number):
        return "Phone number contains non-digit characters"

    is_international = re.fullmatch(r"^\+?[1-9]\d{6,14}$", phone_number) is not None
    is_local = re.fullmatch(r"^0[1-9]\d{7,11}$", phone_number)
    if not (is_international or is_local):
        return "Phone number doesn't match international or local (UAE) format"

    phone_number_type = "international" if is_international else "local"
    phone_number_validated = phn.parse(phone_number, region="AE")
    if not phn.is_valid_number(phone_number_validated):
        if not phone_number.startswith("+") and is_international:
            return _validate("+" + phone_number)
        return f"Phone number is not a valid {phone_number_type} phone number"

    return phone_number_validated


def normalize(x: str) -> Mapping[Literal["normalized_value", "error"], str | None]:
    """Normalizes phone numbers to E.164 format.
    For local phone numbers default region is UAE (+971)

    Returns:
        Mapping[Literal["normalized_value", "error"], str | None]:
        Mapping with keys "normalized_value" and "error".

    """
    try:
        phone_number_sanitized = _sanitize(x)
        validated = _validate(phone_number_sanitized)
        if isinstance(validated, str):
            return {"normalized_value": None, "error": validated}
    except phn.NumberParseException as e:
        return {"normalized_value": None, "error": str(e)}
    return {
        "normalized_value": phn.format_number(validated, phn.PhoneNumberFormat.E164),
        "error": None,
    }
