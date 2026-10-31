import hashlib
import json
from ingestion.pii import analyze_pii, configure_analyzer
from presidio_analyzer import AnalyzerEngine
import re
from pathlib import Path

TOKEN_PREFIX = {
    "PERSON": "PATIENT",
    "VN_CCCD": "ID",
    "PHONE_NUMBER": "PHONE",
    "EMAIL_ADDRESS": "EMAIL",
    "LOCATION": "ADDR",
}

FIELD_TO_ENTITY = {
    "ho_ten": "PERSON",
    "cccd": "VN_CCCD",
    "sdt": "PHONE_NUMBER",
    "email": "EMAIL_ADDRESS",
    "dia_chi": "LOCATION",
}