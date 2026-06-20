"""Internationalisation strings (vi / en / fr).

The project serves three doctor audiences — Vietnamese, English, French — so the
agent answers in the language the backend requests (field ``language``). The
mandatory disclaimer and the fixed refusal/fallback messages must exist in each
language; free-form answers are produced by the LLM in the requested language.
"""

from __future__ import annotations

SUPPORTED_LANGUAGES = ("vi", "en", "fr")
DEFAULT_LANGUAGE = "vi"

# Human-readable names injected into the system prompt's output-language directive.
LANGUAGE_NAMES = {"vi": "Vietnamese", "en": "English", "fr": "French"}

# Canonical disclaimer ending every agent output (spec-agent §9.1).
DISCLAIMERS = {
    "vi": (
        "⚠️ Nội dung này do AI tạo ra, chỉ mang tính tham khảo và KHÔNG phải chẩn đoán y khoa. "
        "Bác sĩ chịu trách nhiệm kiểm tra, xác nhận toàn bộ thông tin trước khi sử dụng trong quyết định lâm sàng."
    ),
    "en": (
        "⚠️ This content is AI-generated, for reference only and is NOT a medical diagnosis. "
        "The physician is responsible for checking and confirming all information before any clinical decision."
    ),
    "fr": (
        "⚠️ Ce contenu est généré par IA, fourni à titre indicatif uniquement et ne constitue PAS un diagnostic "
        "médical. Le médecin est responsable de vérifier et de confirmer toutes les informations avant toute "
        "décision clinique."
    ),
}

# Lowercase substrings used to detect whether a disclaimer (in the right language)
# is already present, to avoid appending a duplicate.
DISCLAIMER_MARKERS = {
    "vi": ("không phải chẩn đoán", "do ai tạo"),
    "en": ("not a medical diagnosis", "ai-generated"),
    "fr": ("pas un diagnostic médical", "généré par ia"),
}

# Orchestrator refusal (input out of scope / prompt-injection).
REFUSAL = {
    "vi": (
        "Xin lỗi, tôi chỉ có thể hỗ trợ giải thích kết quả phát hiện trên phim X-quang hiện tại. "
        "Vui lòng đặt câu hỏi liên quan đến kết quả đang xem."
    ),
    "en": (
        "Sorry, I can only help explain the detections on the current X-ray result. "
        "Please ask about the result you are viewing."
    ),
    "fr": (
        "Désolé, je ne peux qu'aider à expliquer les détections du résultat radiographique actuel. "
        "Veuillez poser une question relative au résultat affiché."
    ),
}

# Verifier safe fallback when revisions are exhausted.
FALLBACK = {
    "vi": (
        "Xin lỗi, tôi chưa thể đưa ra nội dung đảm bảo an toàn và bám sát kết quả cho yêu cầu này. "
        "Vui lòng xem trực tiếp các phát hiện trong kết quả và đánh giá của bác sĩ."
    ),
    "en": (
        "Sorry, I could not produce a safe, data-grounded response for this request. "
        "Please refer directly to the detections in the result and the doctor's assessment."
    ),
    "fr": (
        "Désolé, je n'ai pas pu produire une réponse sûre et fidèle aux données pour cette demande. "
        "Veuillez vous référer directement aux détections du résultat et à l'évaluation du médecin."
    ),
}


def normalize_language(language: str | None) -> str:
    """Return a supported language code, falling back to the default."""
    return language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
