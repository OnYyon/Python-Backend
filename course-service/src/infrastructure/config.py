from functools import lru_cache

from pydantic import AnyHttpUrl, BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseModel):
    title: str = "Course Service API"
    description: str = "Courses, assignments, submissions and grades"
    summary: str = "Course Service"


class Settings(BaseSettings):
    database_url: SecretStr | None = None
    check_queue_url: AnyHttpUrl | None = None
    check_timeout: float = Field(default=3, gt=0, allow_inf_nan=False)
    check_concurrency: int = Field(default=5, ge=1)
    demo_auth: bool = False
    jwt_secret: SecretStr | None = Field(default=None, min_length=32)
    jwt_issuer: str = Field(default="course-identity", min_length=1)
    jwt_audience: str = Field(default="course-service", min_length=1)

    @model_validator(mode="after")
    def check_auth(self) -> Settings:
        if self.demo_auth and self.jwt_secret is not None:
            raise ValueError("Disable DEMO_AUTH before configuring JWT_SECRET")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    app: AppSettings = Field(default_factory=AppSettings)


@lru_cache
def get_settings() -> Settings:
    return Settings()
