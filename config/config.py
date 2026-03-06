import os
from dataclasses import dataclass


@dataclass
class Config:
    base_url: str = "https://api.stripe.com/v1"
    # The key must be provided via environment variable. No default value is hard‑coded
    # to avoid accidentally committing secrets.
    api_key: str = os.getenv("STRIPE_TEST_SECRET_KEY") or ""
    timeout: int = 30

    @property
    def auth_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/x-www-form-urlencoded",
        }


config = Config()
