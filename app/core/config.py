from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    PROJECT_NAME: str = "Client First Capital"
    DATABASE_URL: str = "sqlite:///./cfc.db"
    SECRET_KEY: str = "DEMO_KEY"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_SSL_PORT: int = 465
    SMTP_USE_TLS: bool = True
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    HUBSPOT_BASE_URL: str = "https://api.hubapi.com"
    HUBSPOT_ACCESS_TOKEN: str = ""
    HUBSPOT_TIMEOUT_SECONDS: int = 15
    HUBSPOT_LIFECYCLE_PROPERTY: str = "lifecycle_stage"
    HUBSPOT_REFERRAL_CODE_PROPERTY: str = "referral_code"
    HUBSPOT_REFERRAL_CODE_USED_PROPERTY: str = "referral_code_used"
    HUBSPOT_LEAD_INFO_PROPERTY: str = "info"
    HUBSPOT_REFERRER_LABEL: str = "Referrer"
    HUBSPOT_REVERSE_REFERRER_LABEL: str = "Referred-lead"
    HUBSPOT_REFERRER_ASSOCIATION_TYPE_ID: int = 0
    OTP_EXPIRY_MINUTES: int = 5
    SESSION_TTL_HOURS: int = 24
    class Config: env_file = ".env"
settings = Settings()
