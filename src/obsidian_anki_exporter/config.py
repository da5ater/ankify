"""Configuration management for obsidian-anki-exporter."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # type: ignore


CONFIG_DIR = Path("~/.config/obsidian-anki-exporter").expanduser()
CONFIG_FILE = CONFIG_DIR / "config.toml"

DEFAULT_CDP_URL = "http://127.0.0.1:9222"
DEFAULT_OUTPUT = "export_me_to_anki.tsv"
DEFAULT_OUTPUT_DIR = "/mnt/storage/obsidian/ankiVault"


@dataclass
class Config:
    """Application configuration loaded from file + env + CLI."""

    gem_url: str = ""
    vault_name: str = ""
    vault_path: str = ""
    cdp_url: str = DEFAULT_CDP_URL
    output: str = DEFAULT_OUTPUT
    output_dir: str = DEFAULT_OUTPUT_DIR
    chrome_path: str = ""
    max_notes: int | None = None

    @classmethod
    def load(cls) -> "Config":
        """Load config from file, with env var overrides."""
        cfg = cls()

        # Load from TOML if exists
        if CONFIG_FILE.exists():
            try:
                data = tomllib.loads(CONFIG_FILE.read_text())
                cfg.gem_url = data.get("gem_url", cfg.gem_url)
                cfg.vault_name = data.get("vault_name", cfg.vault_name)
                cfg.vault_path = data.get("vault_path", cfg.vault_path)
                cfg.cdp_url = data.get("cdp_url", cfg.cdp_url)
                cfg.output = data.get("output", cfg.output)
                cfg.output_dir = data.get("output_dir", cfg.output_dir)
                cfg.chrome_path = data.get("chrome_path", cfg.chrome_path)
            except Exception as e:
                print(f"Warning: Could not parse config file: {e}")

        # Environment variable overrides
        cfg.gem_url = os.environ.get("OBSIDIAN_ANKI_GEM_URL", cfg.gem_url)
        cfg.vault_name = os.environ.get("OBSIDIAN_VAULT_NAME", cfg.vault_name)
        cfg.vault_path = os.environ.get("OBSIDIAN_VAULT_PATH", cfg.vault_path)
        cfg.cdp_url = os.environ.get("OBSIDIAN_ANKI_CDP_URL", cfg.cdp_url)
        cfg.output_dir = os.environ.get("OBSIDIAN_ANKI_OUTPUT_DIR", cfg.output_dir)

        return cfg

    def save(self) -> None:
        """Save current config to file."""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        
        lines = [
            "# Obsidian Anki Exporter Configuration",
            "",
            "# Your Gemini Gem URL",
            f'gem_url = "{self.gem_url}"',
            "",
            "# Obsidian vault settings",
            f'vault_name = "{self.vault_name}"',
            f'vault_path = "{self.vault_path}"',
            "",
            "# Chrome DevTools Protocol URL (default: http://127.0.0.1:9222)",
            f'cdp_url = "{self.cdp_url}"',
            "",
            "# Default output file (deprecated favor of output_dir + dynamic name)",
            f'output = "{self.output}"',
            "",
            "# Directory to save exported Anki files",
            f'output_dir = "{self.output_dir}"',
            "",
            "# Path to Chrome/Chromium executable (optional, auto-detected if empty)",
            f'chrome_path = "{self.chrome_path}"',
        ]
        CONFIG_FILE.write_text("\n".join(lines) + "\n")

    def validate(self) -> list[str]:
        """Return list of missing required fields."""
        missing = []
        if not self.gem_url:
            missing.append("gem_url")
        if not self.vault_name:
            missing.append("vault_name")
        if not self.vault_path:
            missing.append("vault_path")
        return missing


def find_chrome() -> str | None:
    """Try to find Chrome/Chromium executable."""
    import shutil

    candidates = [
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/snap/bin/chromium",
    ]

    for cmd in candidates:
        if shutil.which(cmd):
            return cmd

    return None
