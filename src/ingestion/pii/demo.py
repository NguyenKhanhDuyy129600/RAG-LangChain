"""Sample PII candidates for manual validator checks."""

import phonenumbers
from email_validator import EmailNotValidError, validate_email
from phonenumbers import NumberParseException

PHONE_CANDIDATES = [
    "0834726131",
    "0833736809",
    "350.000",
    "1800.0000",
]

EMAIL_CANDIDATES = [
    "duy@gmail.com",
    "duy@@gmail.com",
    "duy@gmail",
    "not-an-email",
    "duy@example.invalid",
]
