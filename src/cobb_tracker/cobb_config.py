import configparser
import logging
import sys
import os
from pathlib import Path
import argparse

class CobbConfig:
    def __init__(
        self,
        flags: argparse.Namespace,
        config_dir=Path.home().joinpath(".config", "cobb_tracker"),
        data_dir=Path.home().joinpath(".local", "share", "cobb_tracker"),
    ):
        self.DEFAULT_CONFIG_DIR = Path(config_dir)
        self.DEFAULT_DATA_DIR = Path(data_dir)
        self.DEFAULT_CONFIG_FILE = Path(f"{self.DEFAULT_CONFIG_DIR}").joinpath(
            "config.ini"
        )
        self.DEFAULT_MINUTES_DIR = Path(self.DEFAULT_DATA_DIR).joinpath("minutes")

        self.args = flags
        self.config = configparser.ConfigParser()

        self.DEFAULT_CONFIG_DIR.mkdir(parents=True, exist_ok=True)

        if not self.DEFAULT_CONFIG_FILE.exists():
            self.config["directories"] = {
                "minutes_dir": f"{self.DEFAULT_MINUTES_DIR}",
            }
            self.config["paperless-config"] = {
                "url": f"",
                "api_token": f"",
            }
            self.DEFAULT_MINUTES_DIR.mkdir(parents=True, exist_ok=True)
            with open(
                Path(self.DEFAULT_CONFIG_DIR).joinpath("config.ini"), "w"
            ) as config_file:
                self.config.write(config_file)

        elif self.DEFAULT_CONFIG_FILE.exists():
            self.config.read(self.DEFAULT_CONFIG_FILE)
            if len(self.config.sections()) == 0:
                logging.error("Configuration file incorrect")
                sys.exit()
            elif len(self.config.sections()) > 0:
                try:
                    Path(self.config.get("directories", "minutes_dir")).mkdir(
                        parents=True, exist_ok=True
                    )
                except Exception as e:
                    logging.error(f"{e}, is your configuration correctly formatted?")
                    sys.exit()

    def get_config(self, section: str, key: str) -> str:
        return self.config[section][key]

    def get_paperless_credentials(self) -> dict:
        """
        Retrieves Paperless-ngx credentials with the following priority:
        1. Command-line arguments
        2. Environment variables
        3. Configuration file
        4. Interactive prompt

        Returns a dictionary with 'url' and 'token'.
        """
        url = None
        token = None

        # 1. CLI Flags
        if hasattr(self.args, 'paperless_url') and self.args.paperless_url:
            url = self.args.paperless_url
        if hasattr(self.args, 'paperless_token') and self.args.paperless_token:
            token = self.args.paperless_token

        # 2. Environment Variables
        if not url:
            url = os.environ.get("COBB_TRACKER_PAPERLESS_URL")
        if not token:
            token = os.environ.get("COBB_TRACKER_PAPERLESS_TOKEN")

        # 3. Config File
        if not url:
            url = self.config.get("paperless-config", "url", fallback="")
        if not token:
            token = self.config.get("paperless-config", "api_token", fallback="")

        # 4. Interactive Prompt
        if not url or not token:
            if not url:
                print("Paperless-ngx URL not set. Please enter it:")
                url = input("Enter Paperless-ngx URL: ").strip()
                if url:
                    self.config["paperless-config"]["url"] = url
                    self.config.write(self.DEFAULT_CONFIG_FILE)

            if not token:
                print("Paperless-ngx API Token not set. Please enter it:")
                token = input("Enter Paperless-ngx API Token: ").strip()
                if token:
                    self.config["paperless-config"]["api_token"] = token
                    self.config.write(self.DEFAULT_CONFIG_FILE)

        return {
            "url": url or "",
            "token": token or ""
        }
