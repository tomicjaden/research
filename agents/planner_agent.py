"""PlannerAgent — Sammelt Ergebnisse der anderen Agents und erstellt einen Software-Plan."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import BaseAgent
from config import PORTALS

logger = logging.getLogger(__name__)


class PlannerAgent(BaseAgent):
    """Aggregiert Research-Ergebnisse und erstellt einen strukturierten Software-Plan."""

    name = "PlannerAgent"

    def __init__(
        self,
        dry_run: bool = False,
        competitor_data: dict[str, Any] | None = None,
        painpoints_data: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(dry_run=dry_run)
        self.competitor_data = competitor_data or {}
        self.painpoints_data = painpoints_data or {}

    def collect(self) -> dict[str, Any]:
        """Erstellt den Software-Plan basierend auf den Research-Daten."""
        # 1. Gemeinsame Features der Konkurrenz identifizieren
        common_features = self._identify_common_features()

        # 2. Feature-Gaps identifizieren (was Konkurrenz NICHT bietet)
        feature_gaps = self._identify_feature_gaps()

        # 3. Pain Points zu Features mappen
        pain_to_features = self._map_pain_points_to_features()

        # 4. Feature-Plan pro Portal erstellen
        portal_plans = self._create_portal_plans(
            common_features, feature_gaps, pain_to_features
        )

        # 5. Priorisierung
        prioritized_roadmap = self._create_roadmap(portal_plans)

        # 6. Differenzierungsstrategie
        differentiation = self._create_differentiation_strategy(
            feature_gaps, pain_to_features
        )

        return {
            "common_features": common_features,
            "feature_gaps": feature_gaps,
            "pain_to_features": pain_to_features,
            "portal_plans": portal_plans,
            "roadmap": prioritized_roadmap,
            "differentiation": differentiation,
        }

    def _identify_common_features(self) -> list[str]:
        """Identifiziert Features die alle/die meisten Konkurrenten haben."""
        feature_count: dict[str, int] = {}

        for comp in self.competitor_data.get("competitors", []):
            for feature in comp.get("features", []):
                normalized = feature.lower().strip()
                feature_count[normalized] = feature_count.get(normalized, 0) + 1

        total = max(len(self.competitor_data.get("competitors", [])), 1)
        # Features die mindestens 30% der Konkurrenten haben
        threshold = max(total * 0.3, 1)

        common = [
            feat for feat, count in feature_count.items()
            if count >= threshold
        ]
        return sorted(common)

    def _identify_feature_gaps(self) -> list[dict[str, str]]:
        """Identifiziert Features die bei Konkurrenten fehlen oder schwach sind."""
        # Gewünschte Features basierend auf modernem SaaS
        desired_features = [
            {"feature": "Echtzeit-Chat zwischen Mieter und Verwalter", "category": "kommunikation"},
            {"feature": "Automatische Handwerker-Zuweisung bei Schadensmeldung", "category": "automatisierung"},
            {"feature": "KI-basierte Prioritisierung von Wartungsanfragen", "category": "automatisierung"},
            {"feature": "Mieter-Self-Service: Dokumente, Verträge, Abrechnungen", "category": "mieter"},
            {"feature": "Integrierter Zahlungsverkehr mit automatischer Verbuchung", "category": "finanzen"},
            {"feature": "Dienstleister-Bewertungssystem", "category": "vendor"},
            {"feature": "Mobile-First Design für alle Portale", "category": "ux"},
            {"feature": "Automatische Nebenkostenabrechnung", "category": "finanzen"},
            {"feature": "Drag-and-Drop Workflow-Builder für Verwalter", "category": "automatisierung"},
            {"feature": "API-First Architektur für Drittanbieter-Integration", "category": "technik"},
            {"feature": "Mehrsprachiges Interface (DE/EN/TR/RU)", "category": "ux"},
            {"feature": "Predictive Maintenance basierend auf historischen Daten", "category": "automatisierung"},
        ]

        # Prüfe welche Features bei Konkurrenten fehlen
        all_competitor_features = set()
        for comp in self.competitor_data.get("competitors", []):
            for feat in comp.get("features", []):
                all_competitor_features.add(feat.lower())

        gaps = []
        for desired in desired_features:
            feature_lower = desired["feature"].lower()
            # Wenn kein ähnliches Feature bei Konkurrenz gefunden
            found = any(
                feature_lower[:20] in existing or existing[:20] in feature_lower
                for existing in all_competitor_features
            )
            if not found:
                gaps.append(desired)

        return gaps

    def _map_pain_points_to_features(self) -> list[dict[str, Any]]:
        """Mappt Pain Points auf konkrete Feature-Vorschläge."""
        mappings: list[dict[str, Any]] = []

        pain_to_solution = {
            "keine zentrale plattform": {
                "feature": "Unified Portal mit rollenbasiertem Zugang",
                "portal": "all",
                "priority": "hoch",
            },
            "wartungsanfragen": {
                "feature": "Digitales Ticket-System mit Status-Tracking",
                "portal": "tenant",
                "priority": "hoch",
            },
            "zahlungsstatus": {
                "feature": "Echtzeit-Zahlungsübersicht im Mieterportal",
                "portal": "tenant",
                "priority": "hoch",
            },
            "handwerker": {
                "feature": "Automatische Auftragsbenachrichtigung und Status-Updates",
                "portal": "vendor",
                "priority": "mittel",
            },
            "komplex": {
                "feature": "Intuitive Onboarding-Tour und vereinfachtes UI",
                "portal": "manager",
                "priority": "hoch",
            },
            "mobile": {
                "feature": "Native Mobile Apps für iOS und Android",
                "portal": "all",
                "priority": "hoch",
            },
            "abrechnungen": {
                "feature": "Automatische Nebenkostenabrechnung mit einem Klick",
                "portal": "manager",
                "priority": "mittel",
            },
            "email": {
                "feature": "In-App Messaging statt E-Mail-Chaos",
                "portal": "all",
                "priority": "mittel",
            },
            "kommunikation": {
                "feature": "Zentraler Kommunikations-Hub mit Verlauf",
                "portal": "all",
                "priority": "mittel",
            },
        }

        for point in self.painpoints_data.get("prioritized", []):
            text_lower = point["text"].lower()
            for keyword, solution in pain_to_solution.items():
                if keyword in text_lower:
                    mappings.append({
                        "pain_point": point["text"],
                        "relevance": point.get("relevance", 0.5),
                        **solution,
                    })
                    break

        return mappings

    def _create_portal_plans(
        self,
        common_features: list[str],
        feature_gaps: list[dict[str, str]],
        pain_to_features: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """Erstellt einen Feature-Plan für jedes Portal."""
        plans: dict[str, dict[str, Any]] = {}

        for portal_key, portal_info in PORTALS.items():
            must_have: list[str] = []
            nice_to_have: list[str] = []
            differentiators: list[str] = []

            # Must-Haves: Basis-Features die Konkurrenz auch hat
            base_features = self._get_base_features_for_portal(portal_key)
            must_have.extend(base_features)

            # Features aus Pain-Point-Mapping
            for mapping in pain_to_features:
                if mapping["portal"] in (portal_key, "all"):
                    if mapping["priority"] == "hoch":
                        must_have.append(mapping["feature"])
                    else:
                        nice_to_have.append(mapping["feature"])

            # Differenzierer aus Feature-Gaps
            for gap in feature_gaps:
                differentiators.append(gap["feature"])

            plans[portal_key] = {
                "name": portal_info["name"],
                "description": portal_info["description"],
                "target_users": portal_info["target_users"],
                "must_have": list(dict.fromkeys(must_have)),  # Deduplizieren
                "nice_to_have": list(dict.fromkeys(nice_to_have)),
                "differentiators": differentiators,
            }

        return plans

    def _get_base_features_for_portal(self, portal_key: str) -> list[str]:
        """Gibt Basis-Features pro Portal zurück."""
        base: dict[str, list[str]] = {
            "tenant": [
                "Persönliches Dashboard mit Mietvertrag-Details",
                "Online-Mietzahlung",
                "Wartungsanfragen erstellen und verfolgen",
                "Dokumenten-Download (Verträge, Abrechnungen)",
                "Nachrichten an Verwaltung senden",
                "Push-Benachrichtigungen",
            ],
            "vendor": [
                "Auftrags-Dashboard mit offenen/abgeschlossenen Jobs",
                "Auftragsannahme und Statusupdates",
                "Foto-Upload für Dokumentation",
                "Rechnungsstellung direkt im Portal",
                "Kalender-Integration",
                "Kommunikation mit Verwalter",
            ],
            "manager": [
                "Zentrales Objekt-Dashboard",
                "Mieter- und Vertragsverwaltung",
                "Wartungsmanagement und Dienstleister-Koordination",
                "Finanz-Übersicht und Buchhaltung",
                "Dokumentenmanagement",
                "Automatisierte Workflows",
                "Reporting und Analytics",
                "Nutzerverwaltung und Rollen",
            ],
        }
        return base.get(portal_key, [])

    def _create_roadmap(
        self, portal_plans: dict[str, dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Erstellt eine priorisierte Roadmap."""
        roadmap = [
            {
                "phase": "Phase 1 — MVP (Monat 1-3)",
                "focus": "Verwalterportal Kern-Features",
                "features": [
                    "Objekt- und Mieterverwaltung",
                    "Basis-Wartungsmanagement",
                    "Dokumenten-Upload/Download",
                    "User-Authentication und Rollensystem",
                ],
            },
            {
                "phase": "Phase 2 — Mieterportal (Monat 3-5)",
                "focus": "Mieter-Self-Service",
                "features": [
                    "Mieter-Dashboard",
                    "Wartungsanfragen mit Ticket-System",
                    "Dokumenten-Einsicht",
                    "Nachrichten an Verwaltung",
                ],
            },
            {
                "phase": "Phase 3 — Zahlungen & Vendor (Monat 5-7)",
                "focus": "Zahlungsverkehr und Dienstleister",
                "features": [
                    "Online-Mietzahlung Integration",
                    "Vendor-Portal Basis",
                    "Auftragsmanagement",
                    "Automatische Rechnungsstellung",
                ],
            },
            {
                "phase": "Phase 4 — Automatisierung (Monat 7-10)",
                "focus": "Differenzierung durch Automatisierung",
                "features": [
                    "Automatische Handwerker-Zuweisung",
                    "Workflow-Builder",
                    "Automatische Nebenkostenabrechnung",
                    "KI-Priorisierung von Anfragen",
                ],
            },
            {
                "phase": "Phase 5 — Mobile & Scale (Monat 10-12)",
                "focus": "Mobile Apps und Skalierung",
                "features": [
                    "Native Mobile Apps (iOS/Android)",
                    "API für Drittanbieter",
                    "Mehrsprachigkeit",
                    "Predictive Maintenance",
                ],
            },
        ]
        return roadmap

    def _create_differentiation_strategy(
        self,
        feature_gaps: list[dict[str, str]],
        pain_to_features: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Erstellt eine Differenzierungsstrategie."""
        return {
            "positioning": "All-in-One Property Management Plattform mit Fokus auf Automatisierung und Benutzerfreundlichkeit",
            "key_differentiators": [
                "Dreifach-Portal (Mieter + Verwalter + Dienstleister) als einheitliche Plattform",
                "KI-gestützte Automatisierung (Handwerker-Zuweisung, Priorisierung)",
                "Mobile-First statt Desktop-First",
                "Modernes, intuitives UI — keine Einarbeitung nötig",
                "API-First für maximale Integrationsfähigkeit",
                "Speziell für den DACH-Markt (DE/AT/CH) optimiert",
            ],
            "target_market": "Kleine und mittlere Hausverwaltungen (10-500 Einheiten) im DACH-Raum",
            "competitive_advantages": [
                "Schnelleres Onboarding als Bestandslösungen",
                "Günstigerer Einstiegspreis durch SaaS-Modell",
                "Bessere Mobile Experience",
                "Stärkere Automatisierung reduziert manuelle Arbeit um bis zu 60%",
            ],
        }

    def format_report(self) -> str:
        """Formatiert den Software-Plan als Markdown."""
        lines = [
            "# Software-Plan: Property Management Automation SaaS\n",
            "---\n",
        ]

        # Differenzierung
        diff = self.results.get("differentiation", {})
        if diff:
            lines.append("## Positionierung\n")
            lines.append(f"**{diff.get('positioning', '')}**\n")
            lines.append(f"**Zielmarkt:** {diff.get('target_market', '')}\n")

            lines.append("### Alleinstellungsmerkmale\n")
            for d in diff.get("key_differentiators", []):
                lines.append(f"- {d}")
            lines.append("")

            lines.append("### Wettbewerbsvorteile\n")
            for a in diff.get("competitive_advantages", []):
                lines.append(f"- {a}")
            lines.append("")

        # Portal-Pläne
        portal_plans = self.results.get("portal_plans", {})
        if portal_plans:
            lines.append("---\n")
            lines.append("## Feature-Pläne pro Portal\n")

            for portal_key, plan in portal_plans.items():
                lines.append(f"### {plan['name']}")
                lines.append(f"*{plan['description']}*\n")
                lines.append(f"**Zielgruppe:** {', '.join(plan['target_users'])}\n")

                if plan.get("must_have"):
                    lines.append("#### Must-Have Features\n")
                    for feat in plan["must_have"]:
                        lines.append(f"- [x] {feat}")
                    lines.append("")

                if plan.get("nice_to_have"):
                    lines.append("#### Nice-to-Have Features\n")
                    for feat in plan["nice_to_have"]:
                        lines.append(f"- [ ] {feat}")
                    lines.append("")

                if plan.get("differentiators"):
                    lines.append("#### Differenzierungs-Features\n")
                    for feat in plan["differentiators"]:
                        lines.append(f"- {feat}")
                    lines.append("")

        # Roadmap
        roadmap = self.results.get("roadmap", [])
        if roadmap:
            lines.append("---\n")
            lines.append("## Roadmap\n")
            for phase in roadmap:
                lines.append(f"### {phase['phase']}")
                lines.append(f"**Fokus:** {phase['focus']}\n")
                for feat in phase["features"]:
                    lines.append(f"- {feat}")
                lines.append("")

        # Pain Points -> Features Mapping
        pain_to_features = self.results.get("pain_to_features", [])
        if pain_to_features:
            lines.append("---\n")
            lines.append("## Pain Points → Feature Mapping\n")
            lines.append("| Pain Point | Feature-Lösung | Portal | Priorität |")
            lines.append("|---|---|---|---|")
            for m in pain_to_features:
                lines.append(
                    f"| {m['pain_point'][:60]} | {m['feature']} | {m['portal']} | {m['priority']} |"
                )
            lines.append("")

        if self.errors:
            lines.append("## Fehler\n")
            for err in self.errors:
                lines.append(f"- {err}")

        return "\n".join(lines)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    agent = PlannerAgent(dry_run=True)
    agent.run()
    path = agent.report()
    print(f"Report: {path}")
