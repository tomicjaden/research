"""CompetitorAgent — Durchsucht das Web nach Property-Management-Konkurrenten."""

from __future__ import annotations

import logging
import re
from typing import Any

from agents.base import BaseAgent
from config import KNOWN_COMPETITORS, COMPETITOR_SEARCH_QUERIES

logger = logging.getLogger(__name__)


class CompetitorAgent(BaseAgent):
    """Recherchiert Konkurrenz-Software im Property-Management-Bereich."""

    name = "CompetitorAgent"

    def collect(self) -> dict[str, Any]:
        """Sammelt Infos über bekannte Konkurrenten und sucht nach neuen."""
        competitors: list[dict[str, Any]] = []

        # 1. Bekannte Konkurrenten analysieren
        for comp in KNOWN_COMPETITORS:
            logger.info("[%s] Analysiere %s …", self.name, comp["name"])
            info = self._analyze_competitor(comp)
            competitors.append(info)

        # 2. Zusammenfassung erstellen
        return {
            "competitors": competitors,
            "search_queries_used": COMPETITOR_SEARCH_QUERIES,
            "total_analyzed": len(competitors),
            "categories": self._categorize(competitors),
        }

    def _analyze_competitor(self, comp: dict[str, str]) -> dict[str, Any]:
        """Analysiert eine einzelne Konkurrenz-Website."""
        result: dict[str, Any] = {
            "name": comp["name"],
            "url": comp["url"],
            "category": comp["category"],
            "features": [],
            "pricing_info": None,
            "strengths": [],
            "weaknesses": [],
        }

        soup = self.fetch_page(comp["url"])
        if soup is None:
            if self.dry_run:
                result["features"] = self._get_known_features(comp["name"])
                result["pricing_info"] = "Dry-Run — keine echten Daten"
            return result

        # Features aus der Webseite extrahieren
        result["features"] = self._extract_features(soup)

        # Pricing-Hinweise suchen
        result["pricing_info"] = self._extract_pricing(soup)

        return result

    def _extract_features(self, soup) -> list[str]:
        """Extrahiert Feature-Listen aus einer Webseite."""
        features: list[str] = []

        # Suche nach typischen Feature-Sektionen
        feature_keywords = [
            "feature", "function", "capability", "benefit",
            "funktion", "vorteil", "leistung",
        ]

        for heading in soup.find_all(["h2", "h3", "h4"]):
            text = heading.get_text(strip=True).lower()
            if any(kw in text for kw in feature_keywords):
                # Sammle nachfolgende Listeneinträge
                sibling = heading.find_next_sibling()
                while sibling and sibling.name in ["ul", "ol", "p", "div"]:
                    if sibling.name in ["ul", "ol"]:
                        for li in sibling.find_all("li"):
                            feat = li.get_text(strip=True)
                            if feat and len(feat) < 200:
                                features.append(feat)
                    sibling = sibling.find_next_sibling()

        # Fallback: alle Listen-Elemente mit relevanten Begriffen
        if not features:
            pm_keywords = [
                "tenant", "rent", "maintenance", "payment", "lease",
                "mieter", "miete", "wartung", "zahlung", "vertrag",
                "portal", "dashboard", "report", "accounting",
            ]
            for li in soup.find_all("li"):
                text = li.get_text(strip=True).lower()
                if any(kw in text for kw in pm_keywords) and len(text) < 200:
                    features.append(li.get_text(strip=True))

        return features[:30]  # Max 30 Features

    def _extract_pricing(self, soup) -> str | None:
        """Versucht Pricing-Informationen aus der Seite zu extrahieren."""
        pricing_patterns = [
            r"\$\d+[\.,]?\d*\s*/?\s*(mo|month|year|jahr|monat)",
            r"€\s*\d+[\.,]?\d*\s*/?\s*(mo|month|year|jahr|monat)",
            r"(free|kostenlos|gratis)\s*(trial|test|plan|version)?",
            r"(starter|basic|pro|premium|enterprise)\s*[-:]\s*[\$€]\d+",
        ]

        text = soup.get_text()
        for pattern in pricing_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                # Kontext um den Match herum
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 50)
                return text[start:end].strip()

        return None

    def _get_known_features(self, name: str) -> list[str]:
        """Gibt bekannte Features für Dry-Run-Modus zurück."""
        known: dict[str, list[str]] = {
            "Buildium": [
                "Online-Mietzahlung", "Wartungsanfragen", "Mieter-Screening",
                "Buchhaltung", "Mietverträge", "Kommunikationsportal",
            ],
            "AppFolio": [
                "AI-Leasing-Assistent", "Online-Zahlungen", "Wartungskoordination",
                "Buchhaltung & Reporting", "Mieterportal", "Vendor-Management",
            ],
            "Rentec Direct": [
                "Mieterportal", "Online-Zahlungen", "Buchhaltung",
                "Mieter-Screening", "Wartungsanfragen",
            ],
            "TenantCloud": [
                "Mieterportal", "Online-Mietzahlung", "Wartungstickets",
                "Mietverträge digital", "Kommunikation",
            ],
            "Casavi": [
                "Mieter-App", "Schwarzes Brett", "Dokumentenmanagement",
                "Vorgangsmanagement", "Dienstleisterportal",
            ],
            "Immoware24": [
                "WEG-Verwaltung", "Mietverwaltung", "Buchhaltung",
                "Dokumentenmanagement", "Eigentümerportal",
            ],
            "Hausify": [
                "Mieter-App", "Abrechnungen", "Dokumentenversand",
                "Vorgangsmanagement",
            ],
            "facilioo": [
                "Vorgangsmanagement", "Dienstleisterportal", "Mieterportal",
                "Automatisierte Workflows", "Dokumentenmanagement",
            ],
        }
        return known.get(name, ["Keine Daten im Dry-Run-Modus"])

    def _categorize(self, competitors: list[dict[str, Any]]) -> dict[str, list[str]]:
        """Gruppiert Konkurrenten nach Kategorie."""
        categories: dict[str, list[str]] = {}
        for comp in competitors:
            cat = comp.get("category", "sonstige")
            categories.setdefault(cat, []).append(comp["name"])
        return categories

    def format_report(self) -> str:
        """Formatiert den Competitor-Report als Markdown."""
        lines = [
            "# Konkurrenzanalyse — Property Management Software\n",
            f"**Analysierte Anbieter:** {self.results.get('total_analyzed', 0)}\n",
        ]

        # Kategorien-Übersicht
        categories = self.results.get("categories", {})
        if categories:
            lines.append("## Kategorien\n")
            for cat, names in categories.items():
                lines.append(f"- **{cat}**: {', '.join(names)}")
            lines.append("")

        # Detail pro Konkurrent
        lines.append("## Detailanalyse\n")
        for comp in self.results.get("competitors", []):
            lines.append(f"### {comp['name']}")
            lines.append(f"- **URL:** {comp['url']}")
            lines.append(f"- **Kategorie:** {comp['category']}")

            if comp.get("features"):
                lines.append("- **Features:**")
                for feat in comp["features"]:
                    lines.append(f"  - {feat}")

            if comp.get("pricing_info"):
                lines.append(f"- **Pricing:** {comp['pricing_info']}")

            lines.append("")

        if self.errors:
            lines.append("## Fehler\n")
            for err in self.errors:
                lines.append(f"- {err}")

        return "\n".join(lines)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    agent = CompetitorAgent(dry_run=True)
    agent.run()
    path = agent.report()
    print(f"Report: {path}")
