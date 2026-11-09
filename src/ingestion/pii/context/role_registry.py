
ROLE_ENTITY_COMPATIBILITY: dict[str, tuple[str, ...]] = {
    "CONTACT_PHONE": (
        "PHONE_NUMBER",
    ),
    "CONTACT_EMAIL": (
        "EMAIL_ADDRESS",
    ),
    "CUSTOMER_NAME": (
        "PERSON",
    ),
    "BOOKING_REFERENCE": (),
}