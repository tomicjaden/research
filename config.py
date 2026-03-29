"""Konfiguration für das Multi-Agent Property Management Research System."""

import os
from pathlib import Path

# Basis-Verzeichnisse
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"

# Competitor Research Konfiguration
COMPETITOR_SEARCH_QUERIES = [
    "property management software",
    "hausverwaltung software",
    "Immobilienverwaltung SaaS",
    "tenant portal software",
    "vendor management property",
    "Mieterverwaltung Software",
    "property management automation tools",
    "Hausverwaltung digital",
]

KNOWN_COMPETITORS = [
    {
        "name": "Buildium",
        "url": "https://www.buildium.com",
        "category": "property management",
    },
    {
        "name": "AppFolio",
        "url": "https://www.appfolio.com",
        "category": "property management",
    },
    {
        "name": "Rentec Direct",
        "url": "https://www.rentecdirect.com",
        "category": "property management",
    },
    {
        "name": "TenantCloud",
        "url": "https://www.tenantcloud.com",
        "category": "tenant portal",
    },
    {
        "name": "Casavi",
        "url": "https://www.casavi.de",
        "category": "hausverwaltung",
    },
    {
        "name": "Immoware24",
        "url": "https://www.immoware24.de",
        "category": "hausverwaltung",
    },
    {
        "name": "Hausify",
        "url": "https://www.hausify.de",
        "category": "hausverwaltung",
    },
    {
        "name": "facilioo",
        "url": "https://www.facilioo.de",
        "category": "hausverwaltung",
    },
]

# Pain Points Forum-Recherche Konfiguration
FORUM_SEARCH_QUERIES = [
    "property management frustrations",
    "hausverwaltung probleme",
    "tenant portal complaints",
    "property manager pain points",
    "Mieterverwaltung schwierigkeiten",
    "vendor management issues property",
    "property management software missing features",
    "Hausverwaltung Software was fehlt",
]

FORUM_SOURCES = [
    {
        "name": "Reddit PropertyManagement",
        "url": "https://www.reddit.com/r/propertymanagement",
        "type": "reddit",
    },
    {
        "name": "Reddit Landlord",
        "url": "https://www.reddit.com/r/Landlord",
        "type": "reddit",
    },
    {
        "name": "Reddit RealEstate",
        "url": "https://www.reddit.com/r/realestateinvesting",
        "type": "reddit",
    },
    {
        "name": "Reddit Hausverwaltung",
        "url": "https://www.reddit.com/r/Finanzen",
        "type": "reddit",
    },
    {
        "name": "BiggerPockets Forums",
        "url": "https://www.biggerpockets.com/forums",
        "type": "forum",
    },
]

# Software-Portale die geplant werden sollen
PORTALS = {
    "tenant": {
        "name": "Mieterportal",
        "description": "Self-Service Portal für Mieter",
        "target_users": ["Mieter", "Wohnungseigentümer"],
    },
    "vendor": {
        "name": "Dienstleister-Portal",
        "description": "Portal für Handwerker und Dienstleister",
        "target_users": ["Handwerker", "Reinigungsfirmen", "Gärtner", "Hausmeister"],
    },
    "manager": {
        "name": "Verwalterportal",
        "description": "Zentrales Dashboard für Hausverwaltungen",
        "target_users": ["Hausverwalter", "Property Manager", "Eigentümer"],
    },
}

# HTTP Request Konfiguration
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
}
REQUEST_TIMEOUT = 15
MAX_RETRIES = 3
