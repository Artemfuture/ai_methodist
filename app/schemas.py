from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    StringConstraints,
    field_validator,
    model_validator,
)

from app import examples

TextValue = Annotated[str, StringConstraints(pattern=r"^[^\x00]*$")]
NonEmpty = Annotated[TextValue, StringConstraints(strip_whitespace=True, min_length=1)]
Role = Literal["librarian", "teacher", "social_worker"]
MaterialType = Literal["text", "presentation", "video", "quiz", "instruction", "photo", "supplies"]


class RegisterRequest(BaseModel):
    # is_admin is deliberately ignored; public registration can only create specialists.
    model_config = ConfigDict(extra="ignore", json_schema_extra={"examples": [examples.REGISTER]})
    full_name: Annotated[NonEmpty, Field(max_length=200)]
    email: EmailStr
    password: TextValue = Field(
        min_length=8,
        max_length=1024,
        description="Пример учебный; при регистрации задайте свой пароль.",
        json_schema_extra={"format": "password"},
    )
    role: Role
    org_name: Annotated[NonEmpty, Field(max_length=300)]

    @field_validator("email", mode="after")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("role", mode="before")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("role must be a string")
        return {
            "библиотекарь": "librarian",
            "педагог": "teacher",
            "сотрудник соцучреждения": "social_worker",
        }.get(value, value)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"examples": [examples.USER]})
    id: str
    full_name: str
    email: EmailStr
    role: Role
    org_name: str
    is_admin: bool


class LoginRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [examples.LOGIN]})
    email: EmailStr
    password: TextValue = Field(
        min_length=1,
        max_length=1024,
        description=(
            "Пароль зарегистрированного пользователя. Для seed-администратора "
            "используйте BOOTSTRAP_ADMIN_PASSWORD из локального .env."
        ),
        json_schema_extra={"format": "password"},
    )


class TokenResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [examples.TOKEN]})
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int


class ProgramCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [examples.PROGRAM]})
    title: Annotated[NonEmpty, Field(max_length=200)]
    description: TextValue = Field(max_length=100000)
    age_min: int = Field(ge=0, le=2_147_483_647)
    age_max: int = Field(ge=0, le=2_147_483_647)
    duration_minutes: int = Field(gt=0, le=2_147_483_647)
    scenario: TextValue = Field(max_length=100000)
    tree_type: Annotated[NonEmpty, Field(max_length=100)]
    craft_type: Annotated[NonEmpty, Field(max_length=100)]
    required_tools: list[Annotated[NonEmpty, Field(max_length=200)]] = Field(max_length=200)
    safety_instructions: Annotated[NonEmpty, Field(max_length=100000)]

    @model_validator(mode="after")
    def ordered_ages(self):
        if self.age_max < self.age_min:
            raise ValueError("age_max must be greater than or equal to age_min")
        return self


class ProgramResponse(ProgramCreate):
    model_config = ConfigDict(
        from_attributes=True, json_schema_extra={"examples": [examples.DRAFT_PROGRAM]}
    )
    id: str
    status: Literal["draft", "published"]


class MaterialCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [examples.MATERIAL]})
    program_id: Annotated[NonEmpty, Field(max_length=64)]
    name: Annotated[NonEmpty, Field(max_length=200)]
    material_type: MaterialType
    url: HttpUrl = Field(max_length=4096)

    @field_validator("material_type", mode="before")
    @classmethod
    def normalize_material_type(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("material_type must be a string")
        return {
            "текст": "text",
            "презентация": "presentation",
            "видео": "video",
            "квиз": "quiz",
            "инструкция": "instruction",
            "фотография": "photo",
            "перечень материалов": "supplies",
        }.get(value, value)

    @field_validator("url")
    @classmethod
    def require_https(cls, value: HttpUrl) -> HttpUrl:
        if value.scheme != "https":
            raise ValueError("url must start with https://")
        return value


class MaterialResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True, json_schema_extra={"examples": [examples.MATERIAL_RESPONSE]}
    )
    id: str
    program_id: str
    name: str
    material_type: MaterialType
    url: str


class ProgramUsageResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [examples.PROGRAM_USAGE]})
    program_id: str
    sessions: int
    participants: int


class OverviewResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [examples.OVERVIEW]})
    programs_total: int
    programs_published: int
    specialists_total: int
    sessions_total: int
    participants_total: int
    top_programs: list[ProgramUsageResponse]


class HealthResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "ok"}]})
    status: Literal["ok"]
