"""PainPointsAgent — Durchsucht Foren nach Pain Points in der Property-Management-Branche."""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import quote_plus

from agents.base import BaseAgent
from config import FORUM_SEARCH_QUERIES, FORUM_SOURCES

logger = logging.getLogger(__name__)

# Kategorien für Pain Points
PAIN_CATEGORIES = {
    "mieter": [
        "tenant", "mieter", "renter", "bewohner", "resident",
        "mietvertrag", "lease", "einzug", "auszug", "move-in",
    ],
    "verwalter": [
        "manager", "verwalter", "verwaltung", "admin", "property manager",
        "hausverwaltung", "landlord", "vermieter",
    ],
    "dienstleister": [
        "vendor", "contractor", "handwerker", "dienstleister",
        "maintenance", "wartung", "repair", "reparatur", "service",
    ],
    "software": [
        "software", "app", "tool", "platform", "portal",
        "system", "interface", "dashboard", "integration",
    ],
    "kommunikation": [
        "communication", "kommunikation", "response", "antwort",
        "email", "notification", "benachrichtigung", "contact",
    ],
    "finanzen": [
        "payment", "zahlung", "rent", "miete", "invoice",
        "rechnung", "accounting", "buchhaltung", "deposit", "kaution",
    ],
}


class PainPointsAgent(BaseAgent):
    """Recherchiert Pain Points aus Foren und Online-Communities."""

    name = "PainPointsAgent"

    def collect(self) -> dict[str, Any]:
        """Sammelt Pain Points aus verschiedenen Forum-Quellen."""
        all_pain_points: list[dict[str, Any]] = []

        # 1. Reddit-Quellen durchsuchen
        for source in FORUM_SOURCES:
            if source["type"] == "reddit":
                points = self._search_reddit(source)
                all_pain_points.extend(points)
            elif source["type"] == "forum":
                points = self._search_forum(source)
                all_pain_points.extend(points)

        # 2. Kategorisieren
        categorized = self._categorize_pain_points(all_pain_points)

        # 3. Nach Häufigkeit priorisieren
        prioritized = self._prioritize(categorized)

        return {
            "pain_points": all_pain_points,
            "categorized": categorized,
            "prioritized": prioritized,
            "total_found": len(all_pain_points),
            "sources_searched": len(FORUM_SOURCES),
            "search_queries": FORUM_SEARCH_QUERIES,
        }

    def _search_reddit(self, source: dict[str, str]) -> list[dict[str, Any]]:
        """Durchsucht ein Reddit-Subreddit nach relevanten Posts."""
        pain_points: list[dict[str, Any]] = []
        subreddit_url = source["url"]

        # Reddit JSON API (kein Login nötig)
        for query in FORUM_SEARCH_QUERIES[:3]:
            search_url = f"{subreddit_url}/search.json?q={quote_plus(query)}&restrict_sr=1&sort=relevance&limit=10"
            logger.info("[%s] Suche Reddit: %s", self.name, query)

            data = self.fetch_json(search_url)
            if data is None:
                if self.dry_run:
                    pain_points.extend(self._get_sample_pain_points(source["name"]))
                continue

            posts = data.get("data", {}).get("children", [])
            for post in posts:
                post_data = post.get("data", {})
                title = post_data.get("title", "")
                selftext = post_data.get("selftext", "")
                score = post_data.get("score", 0)
                num_comments = post_data.get("num_comments", 0)

                # Nur Posts mit Engagement
                if score < 2 and num_comments < 2:
                    continue

                extracted = self._extract_pain_points_from_text(
                    f"{title} {selftext}"
                )
                for point in extracted:
                    pain_points.append({
                        "text": point,
                        "source": source["name"],
                        "source_title": title,
                        "score": score,
                        "comments": num_comments,
                        "relevance": self._calculate_relevance(point, score, num_comments),
                    })

        return pain_points

    def _search_forum(self, source: dict[str, str]) -> list[dict[str, Any]]:
        """Durchsucht ein allgemeines Forum nach Pain Points."""
        pain_points: list[dict[str, Any]] = []

        soup = self.fetch_page(source["url"])
        if soup is None:
            if self.dry_run:
                pain_points.extend(self._get_sample_pain_points(source["name"]))
            return pain_points

        # Extrahiere Thread-Titel und Inhalte
        for thread in soup.find_all(["h2", "h3", "a"], class_=re.compile(r"title|topic|thread")):
            text = thread.get_text(strip=True)
            extracted = self._extract_pain_points_from_text(text)
            for point in extracted:
                pain_points.append({
                    "text": point,
                    "source": source["name"],
                    "source_title": text,
                    "score": 0,
                    "comments": 0,
                    "relevance": 0.5,
                })

        return pain_points

    def _extract_pain_points_from_text(self, text: str) -> list[str]:
        """Extrahiert konkrete Pain Points aus einem Text."""
        pain_points: list[str] = []
        text_lower = text.lower()

        # Negativ-Indikatoren die auf Probleme hinweisen
        negative_patterns = [
            r"(?:frustrated|frustrating|frustriert|frustrierend)[\s:]+(.{10,150})",
            r"(?:problem|issue|bug|fehler)[\s:]+(.{10,150})",
            r"(?:wish|wünsche|hätte gerne)[\s:]+(.{10,150})",
            r"(?:hate|hasse|terrible|schrecklich)[\s:]+(.{10,150})",
            r"(?:missing|fehlt|brauche|need)[\s:]+(.{10,150})",
            r"(?:difficult|schwierig|complicated|kompliziert)[\s:]+(.{10,150})",
            r"(?:slow|langsam|unresponsive|broken|kaputt)[\s:]+(.{10,150})",
            r"(?:expensive|teuer|overpriced|überteuert)[\s:]+(.{10,150})",
            r"(?:no support|kein support|poor support|schlechter support)",
            r"(?:can't|cannot|kann nicht|geht nicht)[\s]+(.{10,100})",
        ]

        for pattern in negative_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                if isinstance(match, str) and len(match.strip()) > 10:
                    pain_points.append(match.strip()[:200])

        # Falls keine Patterns matchen, aber der Text relevante Keywords enthält
        if not pain_points:
            pm_keywords = [
                "property management", "hausverwaltung", "tenant", "mieter",
                "landlord", "vermieter", "maintenance", "wartung",
            ]
            if any(kw in text_lower for kw in pm_keywords):
                # Kurze Zusammenfassung des Textes als Pain Point
                summary = text[:200].strip()
                if len(summary) > 20:
                    pain_points.append(summary)

        return pain_points

    def _calculate_relevance(self, text: str, score: int, comments: int) -> float:
        """Berechnet einen Relevanz-Score (0-1) für einen Pain Point."""
        relevance = 0.3  # Basis

        # Engagement-Bonus
        if score > 10:
            relevance += 0.2
        elif score > 5:
            relevance += 0.1

        if comments > 10:
            relevance += 0.2
        elif comments > 5:
            relevance += 0.1

        # Keyword-Bonus
        high_value_keywords = [
            "automation", "automatisierung", "portal", "integration",
            "api", "workflow", "self-service", "dashboard",
        ]
        text_lower = text.lower()
        keyword_hits = sum(1 for kw in high_value_keywords if kw in text_lower)
        relevance += min(keyword_hits * 0.05, 0.2)

        return min(relevance, 1.0)

    def _categorize_pain_points(
        self, pain_points: list[dict[str, Any]]
    ) -> dict[str, list[dict[str, Any]]]:
        """Kategorisiert Pain Points nach Themenbereich."""
        categorized: dict[str, list[dict[str, Any]]] = {
            cat: [] for cat in PAIN_CATEGORIES
        }
        categorized["sonstige"] = []

        for point in pain_points:
            text_lower = point["text"].lower()
            matched = False

            for category, keywords in PAIN_CATEGORIES.items():
                if any(kw in text_lower for kw in keywords):
                    categorized[category].append(point)
                    matched = True
                    break

            if not matched:
                categorized["sonstige"].append(point)

        # Leere Kategorien entfernen
        return {k: v for k, v in categorized.items() if v}

    def _prioritize(
        self, categorized: dict[str, list[dict[str, Any]]]
    ) -> list[dict[str, Any]]:
        """Erstellt eine priorisierte Liste der wichtigsten Pain Points."""
        all_points: list[dict[str, Any]] = []
        for points in categorized.values():
            all_points.extend(points)

        # Nach Relevanz sortieren
        all_points.sort(key=lambda p: p.get("relevance", 0), reverse=True)
        return all_points[:20]  # Top 20

    def _get_sample_pain_points(self, source: str) -> list[dict[str, Any]]:
        """Gibt Beispiel-Pain-Points für den Dry-Run-Modus zurück."""
        samples = [
            {
                "text": "Keine zentrale Plattform für Mieter, Verwalter und Dienstleister",
                "source": source,
                "source_title": "Sample",
                "score": 15,
                "comments": 8,
                "relevance": 0.9,
            },
            {
                "text": "Wartungsanfragen gehen per E-Mail verloren, kein Tracking",
                "source": source,
                "source_title": "Sample",
                "score": 22,
                "comments": 12,
                "relevance": 0.85,
            },
            {
                "text": "Mieter können Zahlungsstatus nicht selbst einsehen",
                "source": source,
                "source_title": "Sample",
                "score": 18,
                "comments": 6,
                "relevance": 0.8,
            },
            {
                "text": "Handwerker bekommen keine automatischen Updates zu Aufträgen",
                "source": source,
                "source_title": "Sample",
                "score": 10,
                "comments": 5,
                "relevance": 0.75,
            },
            {
                "text": "Software zu komplex, Einarbeitung dauert Wochen",
                "source": source,
                "source_title": "Sample",
                "score": 30,
                "comments": 15,
                "relevance": 0.85,
            },
            {
                "text": "Keine mobile App, alles nur über Desktop erreichbar",
                "source": source,
                "source_title": "Sample",
                "score": 25,
                "comments": 10,
                "relevance": 0.8,
            },
            {
                "text": "Abrechnungen manuell erstellen kostet Stunden",
                "source": source,
                "source_title": "Sample",
                "score": 12,
                "comments": 7,
                "relevance": 0.7,
            },
        ]
        return samples

    def format_report(self) -> str:
        """Formatiert den Pain-Points-Report als Markdown."""
        lines = [
            "# Pain Points Analyse — Property Management Branche\n",
            f"**Gefundene Pain Points:** {self.results.get('total_found', 0)}",
            f"**Durchsuchte Quellen:** {self.results.get('sources_searched', 0)}\n",
        ]

        # Priorisierte Top-Liste
        prioritized = self.results.get("prioritized", [])
        if prioritized:
            lines.append("## Top Pain Points (nach Relevanz)\n")
            for i, point in enumerate(prioritized, 1):
                lines.append(
                    f"{i}. **{point['text']}**\n"
                    f"   - Quelle: {point['source']} | "
                    f"Score: {point['score']} | "
                    f"Relevanz: {point['relevance']:.0%}"
                )
            lines.append("")

        # Nach Kategorie
        categorized = self.results.get("categorized", {})
        if categorized:
            lines.append("## Pain Points nach Kategorie\n")
            for category, points in categorized.items():
                lines.append(f"### {category.title()} ({len(points)} Punkte)\n")
                for point in points[:10]:
                    lines.append(f"- {point['text']}")
                lines.append("")

        if self.errors:
            lines.append("## Fehler\n")
            for err in self.errors:
                lines.append(f"- {err}")

        return "\n".join(lines)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    agent = PainPointsAgent(dry_run=True)
    agent.run()
    path = agent.report()
    print(f"Report: {path}")
