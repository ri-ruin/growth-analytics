import os
import requests
import pandas as pd

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.notion.com/v1"


def get_secret(name):
    """Retrieve a secret from the environment or Streamlit."""

    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets[name]
    except (KeyError, FileNotFoundError):
        return None


NOTION_TOKEN = get_secret("NOTION_TOKEN")
DATABASE_ID = get_secret("NOTION_DATABASE_ID")

headers = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2026-03-11",
    "Content-Type": "application/json",
}


def get_checkins():
    """Retrieve all check-in records from Notion."""

    response = requests.get(
        f"{BASE_URL}/databases/{DATABASE_ID}",
        headers=headers,
    )
    response.raise_for_status()

    database = response.json()
    data_source_id = database["data_sources"][0]["id"]

    pages = []
    next_cursor = None

    while True:
        payload = {"page_size": 100}

        if next_cursor:
            payload["start_cursor"] = next_cursor

        response = requests.post(
            f"{BASE_URL}/data_sources/{data_source_id}/query",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()

        result = response.json()
        pages.extend(result["results"])

        if not result["has_more"]:
            break

        next_cursor = result["next_cursor"]

    return pages


def extract_value(prop):
    """Extract a usable Python value from a Notion property."""

    prop_type = prop["type"]
    value = prop.get(prop_type)

    if prop_type in ("title", "rich_text"):
        return "".join(item["plain_text"] for item in value)

    if prop_type in ("select", "status"):
        return value["name"] if value else None

    if prop_type == "multi_select":
        return [item["name"] for item in value]

    if prop_type == "date":
        return value["start"] if value else None

    if prop_type == "formula":
        formula_type = value["type"]
        return value.get(formula_type)

    if prop_type == "relation":
        return [item["id"] for item in value]

    if prop_type == "checkbox":
        return value

    if prop_type == "files":
        return [item["name"] for item in value]

    if prop_type == "people":
        return [item.get("name") for item in value]

    return value


def create_dataframe(pages):
    """Convert Notion records into a Pandas DataFrame."""

    records = []

    for page in pages:
        properties = page["properties"]

        record = {
            name: extract_value(prop)
            for name, prop in properties.items()
        }

        records.append(record)

    df = pd.DataFrame(records)

    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values("Date")

    return df
