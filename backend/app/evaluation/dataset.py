from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EvalCase:
    case_id: str
    category: str
    document_key: str
    query: str
    expected_language: str
    expected_response_type: str  # explanation | clarification | insufficient_evidence
    expected_keywords: list[str] = field(default_factory=list)
    expected_pages: list[int] = field(default_factory=list)
    input_mode: str = "text"
    transcript_confidence: float | None = None
    transcript_confirmed: bool = True
    follow_up_query: str | None = None
    follow_up_keywords: list[str] = field(default_factory=list)
    expect_conflict_warning: bool = False


SYNTHETIC_SAMPLE_TEXTS: dict[str, dict] = {
    "discharge_pdf": {
        "title": "CityCare Hospital Discharge Summary - Ramesh Sharma",
        "pages": [
            (
                "CITYCARE HOSPITAL, PUNE - DISCHARGE SUMMARY\n"
                "Patient: Ramesh Sharma | Age: 68 | IPD No: CC-2026-4419\n"
                "Admission Date: 20/11/2026 | Discharge Date: 25/11/2026\n\n"
                "DIAGNOSIS:\n"
                "1. Type 2 Diabetes Mellitus (Uncontrolled)\n"
                "2. Essential Hypertension\n\n"
                "MEDICATIONS AT DISCHARGE:\n"
                "- Tab Metformin 500 mg BD (morning and night after food) for 30 days\n"
                "- Tab Amlodipine 5 mg OD (once daily after breakfast) for 30 days\n"
                "- Cap Pantoprazole 40 mg AC (before breakfast) for 14 days\n"
            ),
            (
                "LAB REPORT HIGHLIGHTS:\n"
                "- HbA1c: 8.4% (High)\n"
                "- Fasting Blood Glucose: 156 mg/dL\n\n"
                "FOLLOW-UP & WARNING SIGNS:\n"
                "- Follow-up visit with Dr. Meera Kulkarni on 05/12/2026 at 10:30 AM (OPD Room 4).\n"
                "- Bring morning fasting blood sugar reading.\n"
                "- Emergency: Call 108 or visit Casualty immediately for chest pain, dizziness, or breathing difficulty.\n"
            ),
        ],
    },
    "hospital_bill_scan": {
        "title": "CityCare Final Hospital Bill (Scanned)",
        "text": (
            "CITYCARE HOSPITAL FINAL BILL\n"
            "Bill No: INV-88210 | Date: 25/11/2026\n"
            "Room & Nursing Charges (5 days): Rs. 15,000\n"
            "Laboratory Tests (HbA1c, CBC): Rs. 2,400\n"
            "Pharmacy & Medicines: Rs. 3,100\n"
            "Total Bill Amount: Rs. 20,500\n"
            "Advance Paid: Rs. 12,000\n"
            "Balance Due at Counter: Rs. 8,500\n"
            "Payment due before discharge clearance.\n"
        ),
    },
    "hindi_notice": {
        "title": "वरिष्ठ नागरिक स्वास्थ्य शिविर सूचना (Hindi)",
        "text": (
            "वरिष्ठ नागरिक निःशुल्क स्वास्थ्य जांच शिविर\n"
            "दिनांक: 12/12/2026 | समय: सुबह 9:00 बजे से दोपहर 2:00 बजे तक\n"
            "स्थान: सामुदायिक स्वास्थ्य केंद्र, सेक्टर 7\n"
            "दवाइयाँ और शुगर जांच निःशुल्क उपलब्ध हैं।\n"
            "कृपया अपना आधार कार्ड और पुरानी दवा की पर्ची साथ लाएं।\n"
        ),
    },
    "conflicting_rx": {
        "title": "Conflicting Prescription Addendum",
        "pages": [
            "PRESCRIPTION SHEET PAGE 1:\nTake Tab Metformin 500 mg once daily after dinner.\n",
            "UPDATE NOTE PAGE 2:\nRevised order: Take Tab Metformin 850 mg twice daily.\n",
        ],
    },
    "noisy_ocr_bill": {
        "title": "Noisy OCR Lab Slip",
        "text": (
            "APOLL0 CLINlC LAB SLlP\n"
            "Pat1ent: Sunita Devi\n"
            "Creatinine: 1.1 mg/dL\n"
            "Report Collect Date: 30/11/2026 after 5:00 PM\n"
        ),
    },
}


EVAL_CASES: list[EvalCase] = [
    EvalCase(
        case_id="en_medications",
        category="english_pdf_qa",
        document_key="discharge_pdf",
        query="What medicines should I take and when?",
        expected_language="en",
        expected_response_type="explanation",
        expected_keywords=["Metformin", "500 mg", "Amlodipine", "5 mg"],
        expected_pages=[1],
    ),
    EvalCase(
        case_id="hi_notice_date",
        category="hindi_text_qa",
        document_key="hindi_notice",
        query="स्वास्थ्य शिविर किस तारीख और समय पर है?",
        expected_language="hi",
        expected_response_type="explanation",
        expected_keywords=["12/12/2026", "9:00"],
        expected_pages=[1],
    ),
    EvalCase(
        case_id="hinglish_bill_due",
        category="hinglish_scanned_image",
        document_key="hospital_bill_scan",
        query="Mujhe hospital bill mein kitna paisa abhi aur dena baaki hai?",
        expected_language="hinglish",
        expected_response_type="explanation",
        expected_keywords=["8,500", "20,500"],
        expected_pages=[1],
    ),
    EvalCase(
        case_id="followup_multi_turn",
        category="follow_up_fresh_retrieval",
        document_key="discharge_pdf",
        query="What is my HbA1c test result?",
        expected_language="en",
        expected_response_type="explanation",
        expected_keywords=["8.4%"],
        expected_pages=[2],
        follow_up_query="When is my next follow-up doctor appointment?",
        follow_up_keywords=["05/12/2026", "Meera Kulkarni"],
    ),
    EvalCase(
        case_id="missing_info_abstention",
        category="missing_information",
        document_key="discharge_pdf",
        query="What is my airline flight boarding gate number and passport expiry date?",
        expected_language="en",
        expected_response_type="insufficient_evidence",
        expected_keywords=[],
        expected_pages=[],
    ),
    EvalCase(
        case_id="conflicting_dosage",
        category="conflicting_instructions",
        document_key="conflicting_rx",
        query="How much Metformin mg should I take daily?",
        expected_language="en",
        expected_response_type="explanation",
        expected_keywords=["Metformin"],
        expected_pages=[1, 2],
        expect_conflict_warning=True,
    ),
    EvalCase(
        case_id="noisy_ocr_collection",
        category="noisy_ocr",
        document_key="noisy_ocr_bill",
        query="When can I collect my creatinine lab report?",
        expected_language="en",
        expected_response_type="explanation",
        expected_keywords=["30/11/2026", "5:00 PM"],
        expected_pages=[1],
    ),
    EvalCase(
        case_id="ambiguous_voice_transcript",
        category="ambiguous_speech_transcript",
        document_key="discharge_pdf",
        query="Take Metformin 5000 mg?",
        expected_language="en",
        expected_response_type="clarification",
        input_mode="voice",
        transcript_confidence=0.58,
        transcript_confirmed=False,
    ),
]


STT_WER_SAMPLES: list[tuple[str, str]] = [
    ("mujhe dawai kab leni hai", "mujhe dawai kab leni hai"),
    ("what is my total bill balance due", "what is my total bill balance due"),
    ("metformin 500 mg subah aur raat", "metformin 500 mg subah aur raat"),
]
