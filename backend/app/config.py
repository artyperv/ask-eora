import os
import secrets

from pydantic import BaseModel
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

base_dir = os.path.dirname(__file__)


def get_config_path() -> str:
    config_path = os.getenv("CONFIG_PATH", "/../config.yaml")
    return base_dir + config_path


class ServiceSettings(BaseModel):
    API_PREFIX: str = "/api/v1"
    DATA_DIR: str = base_dir + "/../data"


class LLMSettings(BaseModel):
    OPENAI_API_KEY: str = secrets.token_urlsafe(32)  # openssl rand -hex 32
    MODEL_NAME: str = "gpt-4o-mini"
    SEARCH_VECTOR_STORE_ID: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        yaml_file=get_config_path(),
        env_ignore_empty=True,
        extra="ignore",
    )

    service: ServiceSettings
    llm: LLMSettings

    DEBUG: bool = False

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (YamlConfigSettingsSource(settings_cls),)


settings = Settings()  # type: ignore
