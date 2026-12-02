from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/panvel_trees"
    jwt_secret: str = "change-me"
    jwt_alg: str = "HS256"
    jwt_expire_minutes: int = 60 * 12

    upload_dir: str = "uploads"
    max_upload_mb: int = 10
    max_distance_m: float = 20.0          # ground photo vs location / tree (configurable)
    drone_max_distance_m: float = 30.0    # drone GPS is the aircraft position, allow more slack
    tree_code_prefix: str = "PNVL-TREE-"

    disease_provider: str = "plantnet"    # plantnet | mock
    plantnet_api_key: str = ""
    plantnet_url: str = "https://my-api.plantnet.org/v2/diseases/identify"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5-5"

    # Site climate fallbacks (ASSUMPTIONS - replace with IMD / ward data)
    default_rainfall_mm: float = 2400
    default_temp_c: float = 27

    inspection_first_due_days: int = 90
    inspection_repeat_days: int = 180

    # Health classification thresholds (starting values - calibrate on labelled Panvel photos)
    dead_green_fraction: float = 0.05
    disease_min_score: float = 0.50
    yellow_brown_fraction: float = 0.25


settings = Settings()
