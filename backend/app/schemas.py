from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .constants import LANGUAGES, LEVELS


def _check_lang(v: str) -> str:
    if v not in LANGUAGES:
        raise ValueError("Белгісіз тіл коды")
    return v


def _check_level(v: str) -> str:
    if v not in LEVELS:
        raise ValueError("Деңгей A1–C2 аралығында болуы керек")
    return v


class UserCreate(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,32}$")
    password: str = Field(min_length=6, max_length=72)
    display_name: str = Field(min_length=2, max_length=40)
    native_lang: str
    learning_lang: str
    level: str = "A1"

    @field_validator("username")
    @classmethod
    def lower_username(cls, v: str) -> str:
        return v.lower()

    @field_validator("native_lang", "learning_lang")
    @classmethod
    def lang_ok(cls, v: str) -> str:
        return _check_lang(v)

    @field_validator("level")
    @classmethod
    def level_ok(cls, v: str) -> str:
        return _check_level(v)

    @model_validator(mode="after")
    def different_langs(self):
        if self.native_lang == self.learning_lang:
            raise ValueError("Ана тілі мен үйренетін тіл бірдей болмауы керек")
        return self


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=40)
    native_lang: str | None = None
    learning_lang: str | None = None
    level: str | None = None
    bio: str | None = Field(default=None, max_length=300)

    @field_validator("native_lang", "learning_lang")
    @classmethod
    def lang_ok(cls, v):
        return v if v is None else _check_lang(v)

    @field_validator("level")
    @classmethod
    def level_ok(cls, v):
        return v if v is None else _check_level(v)


class LoginIn(BaseModel):
    username: str
    password: str


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    native_lang: str
    learning_lang: str
    level: str


class UserOut(UserBrief):
    bio: str
    is_admin: bool
    created_at: datetime


class PartnerOut(UserBrief):
    bio: str
    mutual: bool
    online: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RoomCreate(BaseModel):
    name: str = Field(min_length=3, max_length=60)
    language: str
    level: str
    description: str = Field(default="", max_length=200)

    @field_validator("language")
    @classmethod
    def lang_ok(cls, v: str) -> str:
        return _check_lang(v)

    @field_validator("level")
    @classmethod
    def level_ok(cls, v: str) -> str:
        return _check_level(v)


class RoomOut(BaseModel):
    id: int
    name: str
    language: str | None
    level: str | None
    description: str
    is_direct: bool
    created_by: int | None
    online: int = 0
    partner: UserBrief | None = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    content: str
    created_at: datetime
    author: UserBrief


class AdminUserOut(UserOut):
    messages: int


class StatsOut(BaseModel):
    users: int
    rooms: int
    messages: int
    online: int
