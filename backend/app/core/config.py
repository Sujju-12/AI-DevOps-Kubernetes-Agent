from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
    )

    kubeconfig_path: str = ''
    ollama_base_url: str = 'http://localhost:11434'
    ollama_model: str = 'qwen2.5:3b'
    cors_origins: str = 'http://localhost:3000,http://localhost:3001'

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(',') if x.strip()]


settings = Settings()
