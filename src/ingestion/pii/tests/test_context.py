# from model.context import ContextBundle


def test_create_context_bundle():
    bundle = ContextBundle(
        candidate_start=35,
        candidate_end=45,
        surrounding_text="Số điện thoại: 0901234567",
        structural_context={
            "field_name": "customer_phone"
        },
        document_context={
            "document_type": "customer_registration_form",
            "page": 1
        }
    )

    assert bundle.candidate_start == 35
    assert bundle.candidate_end == 45

    assert bundle.structural_context["field_name"] == (
        "customer_phone"
    )

    assert bundle.document_context["page"] == 1


def test_context_bundle_default_values():
    bundle = ContextBundle(
        candidate_start=0,
        candidate_end=10
    )

    assert bundle.surrounding_text is None
    assert bundle.structural_context == {}
    assert bundle.document_context == {}

import pytest
from pydantic import ValidationError


def test_invalid_candidate_offsets():
    with pytest.raises(ValidationError):
        ContextBundle(
            candidate_start=45,
            candidate_end=35
        )