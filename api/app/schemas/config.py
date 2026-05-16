import os
import tomllib

from kasa import Credentials
from pydantic import BaseModel
from pydantic_settings import BaseSettings


def load_config(file: str) -> Config:
    with open(file, "rb") as f:
        data = tomllib.load(f)

    return Config.model_validate(data)

class EnvironmentSettings(BaseSettings):
    kasa_username: str
    kasa_password: str
    cache_dir: str = os.getcwd()

    class Config:
        env_prefix = "home_auto_"
        secrets_dir = "/run/secrets"

    def get_kasa_credentials(self) -> Credentials:
        return Credentials(self.kasa_username, self.kasa_password)

class Config(BaseModel):
    house_name: str
    devices: list[ConfiguredDevice]
    environment: EnvironmentSettings

class ConfiguredDevice(BaseModel):
    name: str
    ip_address: str
    group: str|None = None
    enabled: bool = True
