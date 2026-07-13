import pytest
from pydantic import ValidationError

from app.schemas.receipt import ReceiptCard


def valid_card_data() -> dict:
    return {
        "layout_type": "ticket",
        "format_name": "Emotional Parking Citation",
        "title": "Citation for Overthinking",
        "sections": [
            {"label": "Violation", "value": "Replaying one conversation"},
            {"label": "Fine", "value": "One glass of water"},
            {"label": "Status", "value": "Recoverable"},
        ],
        "footer": "Case dismissed after one deep breath.",
    }


def test_receipt_card_accepts_the_flexible_card_contract():
    card = ReceiptCard.model_validate(valid_card_data())

    assert card.layout_type == "ticket"
    assert len(card.sections) == 3


def test_receipt_card_rejects_unknown_layout_type():
    data = valid_card_data()
    data["layout_type"] = "roast"

    with pytest.raises(ValidationError):
        ReceiptCard.model_validate(data)


@pytest.mark.parametrize("section_count", [2, 8])
def test_receipt_card_requires_three_to_seven_sections(section_count: int):
    data = valid_card_data()
    data["sections"] = [
        {"label": f"Label {index}", "value": f"Value {index}"}
        for index in range(section_count)
    ]

    with pytest.raises(ValidationError):
        ReceiptCard.model_validate(data)


def test_receipt_card_trims_whitespace_and_overlong_generated_strings():
    data = valid_card_data()
    data.update(
        {
            "format_name": f"  {'f' * 80}  ",
            "title": f"  {'t' * 100}  ",
            "footer": f"  {'x' * 160}  ",
        }
    )
    data["sections"][0] = {
        "label": f"  {'l' * 40}  ",
        "value": f"  {'v' * 140}  ",
    }

    card = ReceiptCard.model_validate(data)

    assert card.format_name == "f" * 60
    assert card.title == "t" * 90
    assert card.sections[0].label == "l" * 28
    assert card.sections[0].value == "v" * 120
    assert card.footer == "x" * 140


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("format_name", "   "),
        ("title", "   "),
        ("footer", "   "),
    ],
)
def test_receipt_card_rejects_blank_top_level_strings(field: str, value: str):
    data = valid_card_data()
    data[field] = value

    with pytest.raises(ValidationError):
        ReceiptCard.model_validate(data)


@pytest.mark.parametrize("field", ["label", "value"])
def test_receipt_card_rejects_blank_section_strings(field: str):
    data = valid_card_data()
    data["sections"][0][field] = "   "

    with pytest.raises(ValidationError):
        ReceiptCard.model_validate(data)
