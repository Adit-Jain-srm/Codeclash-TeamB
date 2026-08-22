"""
Configuration management for PulseGuard backend.
Loads environment variables and creates service clients.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    supabase_url: Optional[str] = None
    supabase_service_key: Optional[str] = None
    hf_api_token: Optional[str] = None
    openrouter_api_key: Optional[str] = None

    # Derived flags
    @property
    def use_supabase(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_key)

    @property
    def has_hf(self) -> bool:
        return bool(self.hf_api_token)

    @property
    def use_hf_api(self) -> bool:
        return bool(self.hf_api_token)

    @property
    def has_openrouter(self) -> bool:
        return bool(self.openrouter_api_key)

    @property
    def use_openrouter(self) -> bool:
        return bool(self.openrouter_api_key)

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


def get_supabase_client():
    """Create Supabase client. Returns None if not configured."""
    settings = get_settings()
    if not settings.use_supabase:
        return None
    from supabase import create_client
    return create_client(settings.supabase_url, settings.supabase_service_key)


# Alias for backward compat
get_supabase = get_supabase_client
