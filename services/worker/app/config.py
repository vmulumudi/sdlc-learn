from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All config comes from environment variables (12-factor), same as the API.

    There is deliberately NO connection string / key setting: the worker signs in with
    Microsoft Entra ID (DefaultAzureCredential), so there is no secret to leak.
    Locally that credential is your `az login`; in Azure it is the Container App's
    managed identity.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Either the short name (sb-sdlc-learn-xyz) or the full host name.
    servicebus_namespace: str = ""
    queue_name: str = "notes-events"
    # How long one receive call waits for messages before returning empty.
    poll_seconds: int = 5

    @property
    def fully_qualified_namespace(self) -> str:
        ns = self.servicebus_namespace.strip()
        if not ns:
            raise RuntimeError("SERVICEBUS_NAMESPACE is not set")
        return ns if "." in ns else f"{ns}.servicebus.windows.net"


settings = Settings()
