"""BaseAgent — Gemeinsame Logik für alle Agents."""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

from config import OUTPUT_DIR, REQUEST_HEADERS, REQUEST_TIMEOUT, MAX_RETRIES

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstrakte Basisklasse für alle Research-Agents."""

    name: str = "BaseAgent"

    def __init__(self, dry_run: bool = False) -> None:
        self.dry_run = dry_run
        self.results: dict[str, Any] = {}
        self.errors: list[str] = []
        self._start_time: float | None = None

    # ------------------------------------------------------------------
    # Öffentliche API
    # ------------------------------------------------------------------

    def run(self) -> dict[str, Any]:
        """Startet den Agent und gibt die Ergebnisse zurück."""
        logger.info("[%s] Gestartet …", self.name)
        self._start_time = time.time()

        try:
            self.results = self.collect()
        except Exception as exc:
            msg = f"[{self.name}] Fehler: {exc}"
            logger.error(msg)
            self.errors.append(msg)
            self.results = {}

        elapsed = time.time() - self._start_time
        logger.info("[%s] Fertig in %.1f s", self.name, elapsed)
        return self.results

    @abstractmethod
    def collect(self) -> dict[str, Any]:
        """Sammelt Daten — muss von Sub-Agents implementiert werden."""
        ...

    def report(self, output_dir: Path | None = None) -> Path:
        """Erzeugt einen Markdown-Report und schreibt ihn ins output-Verzeichnis."""
        out = output_dir or OUTPUT_DIR
        out.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filepath = out / f"{self.name.lower()}_{timestamp}.md"

        content = self.format_report()
        filepath.write_text(content, encoding="utf-8")
        logger.info("[%s] Report geschrieben: %s", self.name, filepath)
        return filepath

    @abstractmethod
    def format_report(self) -> str:
        """Formatiert die Ergebnisse als Markdown — muss implementiert werden."""
        ...

    # ------------------------------------------------------------------
    # Hilfs-Methoden für HTTP & Parsing
    # ------------------------------------------------------------------

    def fetch_page(self, url: str) -> BeautifulSoup | None:
        """Lädt eine Webseite und gibt ein BeautifulSoup-Objekt zurück."""
        if self.dry_run:
            logger.info("[%s] DRY-RUN: würde %s laden", self.name, url)
            return None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = requests.get(
                    url,
                    headers=REQUEST_HEADERS,
                    timeout=REQUEST_TIMEOUT,
                )
                resp.raise_for_status()
                return BeautifulSoup(resp.text, "lxml")
            except requests.RequestException as exc:
                logger.warning(
                    "[%s] Versuch %d/%d fehlgeschlagen für %s: %s",
                    self.name, attempt, MAX_RETRIES, url, exc,
                )
                if attempt < MAX_RETRIES:
                    time.sleep(2 ** attempt)

        self.errors.append(f"Konnte {url} nicht laden nach {MAX_RETRIES} Versuchen")
        return None

    def fetch_json(self, url: str) -> dict | list | None:
        """Lädt JSON-Daten von einer URL."""
        if self.dry_run:
            logger.info("[%s] DRY-RUN: würde JSON von %s laden", self.name, url)
            return None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = requests.get(
                    url,
                    headers=REQUEST_HEADERS,
                    timeout=REQUEST_TIMEOUT,
                )
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as exc:
                logger.warning(
                    "[%s] JSON Versuch %d/%d fehlgeschlagen für %s: %s",
                    self.name, attempt, MAX_RETRIES, url, exc,
                )
                if attempt < MAX_RETRIES:
                    time.sleep(2 ** attempt)

        self.errors.append(f"Konnte JSON von {url} nicht laden")
        return None

    # ------------------------------------------------------------------
    # Repr
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        mode = "DRY-RUN" if self.dry_run else "LIVE"
        return f"<{self.name} mode={mode}>"
