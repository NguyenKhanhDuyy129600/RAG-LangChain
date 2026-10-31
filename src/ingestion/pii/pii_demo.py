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


if __name__ == "__main__":

    from email_validator import validate_email, EmailNotValidError

    email = "this-user-should-not-exist-123456@gmail.com"

    try:
        result = validate_email(
            email,
            check_deliverability=True
        )
        print("Valid:", result.normalized)

    except EmailNotValidError as exc:
        print("Invalid:", exc)
