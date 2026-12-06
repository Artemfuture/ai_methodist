"""Public documentation samples; credentials here are fictional, never bootstrap secrets."""

REGISTER = {
    "full_name": "Иван Иванов",
    "email": "specialist@example.com",
    "password": "DemoPassword123!",
    "role": "librarian",
    "org_name": "Библиотека № 1",
}
LOGIN = {"email": REGISTER["email"], "password": REGISTER["password"]}
USER = {
    "id": "usr_example",
    **{key: value for key, value in REGISTER.items() if key != "password"},
    "is_admin": False,
}
TOKEN = {"access_token": "<JWT access token>", "token_type": "Bearer", "expires_in": 3600}
PROGRAM = {
    "title": "Сосновая мастерская",
    "description": "Мастер-класс по ручной обработке дерева для детей 9–11 лет.",
    "age_min": 9,
    "age_max": 11,
    "duration_minutes": 45,
    "scenario": "Вводная часть, демонстрация, практика, обсуждение результатов.",
    "tree_type": "сосна",
    "craft_type": "ручная обработка дерева",
    "required_tools": ["наждачная бумага", "защитные очки"],
    "safety_instructions": "Использовать защитные очки. Работать под присмотром ведущего.",
}
DRAFT_PROGRAM = {**PROGRAM, "id": "prg_example", "status": "draft"}
PUBLISHED_PROGRAM = {**PROGRAM, "id": "prg_draft_12_14", "status": "published"}
MATERIAL = {
    "program_id": "prg_pine_9_11",
    "name": "Инструкция по безопасности",
    "material_type": "instruction",
    "url": "https://example.com/materials/pine-safety.pdf",
}
MATERIAL_RESPONSE = {"id": "mat_example", **MATERIAL}
PROGRAM_USAGE = {"program_id": "prg_pine_9_11", "sessions": 2, "participants": 24}
OVERVIEW = {
    "programs_total": 3,
    "programs_published": 2,
    "specialists_total": 3,
    "sessions_total": 3,
    "participants_total": 31,
    "top_programs": [PROGRAM_USAGE],
}
