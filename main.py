#!/usr/bin/env python3
"""Orchestrator — Startet alle Agents und koordiniert die Ausführung."""

from __future__ import annotations

import argparse
import logging
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from agents.competitor_agent import CompetitorAgent
from agents.painpoints_agent import PainPointsAgent
from agents.planner_agent import PlannerAgent
from config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def run_research(dry_run: bool = False, output_dir: Path | None = None) -> None:
    """Führt den kompletten Research-Prozess durch."""
    out = output_dir or OUTPUT_DIR
    out.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("  Property Management SaaS — Multi-Agent Research System")
    print("=" * 60)
    mode = "DRY-RUN" if dry_run else "LIVE"
    print(f"  Modus: {mode}")
    print(f"  Output: {out}")
    print("=" * 60)
    print()

    # --- Phase 1: Competitor & PainPoints parallel ---
    print("[1/3] Starte CompetitorAgent und PainPointsAgent parallel …")

    competitor_agent = CompetitorAgent(dry_run=dry_run)
    painpoints_agent = PainPointsAgent(dry_run=dry_run)

    competitor_data = {}
    painpoints_data = {}

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {
            executor.submit(competitor_agent.run): "competitor",
            executor.submit(painpoints_agent.run): "painpoints",
        }

        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                result = future.result()
                if agent_name == "competitor":
                    competitor_data = result
                    print(f"  -> CompetitorAgent fertig: {len(result.get('competitors', []))} Konkurrenten analysiert")
                else:
                    painpoints_data = result
                    print(f"  -> PainPointsAgent fertig: {result.get('total_found', 0)} Pain Points gefunden")
            except Exception as exc:
                logger.error("Agent %s fehlgeschlagen: %s", agent_name, exc)
                print(f"  -> {agent_name} FEHLER: {exc}")

    print()

    # --- Phase 2: Reports der ersten beiden Agents ---
    print("[2/3] Erstelle Reports …")
    comp_report = competitor_agent.report(out)
    print(f"  -> Competitor Report: {comp_report}")

    pain_report = painpoints_agent.report(out)
    print(f"  -> Pain Points Report: {pain_report}")

    print()

    # --- Phase 3: Planner Agent ---
    print("[3/3] Starte PlannerAgent (aggregiert Ergebnisse) …")

    planner_agent = PlannerAgent(
        dry_run=dry_run,
        competitor_data=competitor_data,
        painpoints_data=painpoints_data,
    )
    planner_agent.run()

    plan_report = planner_agent.report(out)
    print(f"  -> Software-Plan Report: {plan_report}")

    print()
    print("=" * 60)
    print("  Fertig! Alle Reports wurden erstellt.")
    print(f"  Output-Verzeichnis: {out}")
    print("=" * 60)

    # Fehler-Zusammenfassung
    all_errors = (
        competitor_agent.errors
        + painpoints_agent.errors
        + planner_agent.errors
    )
    if all_errors:
        print(f"\n  Warnungen/Fehler: {len(all_errors)}")
        for err in all_errors:
            print(f"    - {err}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Property Management SaaS — Multi-Agent Research System",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Führt Agents ohne echte Web-Requests aus (Sample-Daten)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output-Verzeichnis für Reports (Standard: ./output)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Ausführliche Logging-Ausgabe",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )

    run_research(dry_run=args.dry_run, output_dir=args.output)


if __name__ == "__main__":
    main()
