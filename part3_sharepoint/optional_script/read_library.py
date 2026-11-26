"""read_library.py - OPTIONAL example: list the files and metadata of one SharePoint library
through Microsoft Graph, using the delta endpoint (the same call the Part 1 tool would use
for its initial crawl and later updates).

*****************************************************************************************
  UNTESTED: NO TENANT AVAILABLE.
  This script has never been run against a real Microsoft 365 tenant. The Graph URLs and
  field names follow Microsoft's public documentation as I understand it and MUST be
  checked against a test tenant before anyone relies on it. Only the paging and retry
  helpers are unit tested (tests/test_read_library.py), using fake responses.
*****************************************************************************************

What it does (read-only: it only sends GET requests and never changes SharePoint):
  1. Signs in as an app (client credentials) with msal. The app registration should hold the
     Sites.Selected permission, granted by an admin to this one site only.
  2. Finds the site and the library (drive) by name.
  3. Calls  GET /drives/{id}/root/delta  and follows the pages until Graph returns a deltaLink.
  4. For each file, reads the library columns (ProjectNumber, DocumentType, ...).
  5. Writes a CSV, and saves the deltaLink so the next run only returns changes.

Environment variables (names only; values are never stored in files; see .env.example):
  GRAPH_TENANT_ID, GRAPH_CLIENT_ID, GRAPH_CLIENT_SECRET   the app registration
  SHAREPOINT_HOSTNAME      e.g. yourtenant.sharepoint.com
  SHAREPOINT_SITE_PATH     e.g. /sites/ProjectDocuments
  SHAREPOINT_LIBRARY_NAME  e.g. Project Documents   (default: Documents)

Run (only if you have a tenant):  python part3_sharepoint/optional_script/read_library.py
"""

import argparse
import csv
import json
import os
import time
from pathlib import Path

GRAPH = "https://graph.microsoft.com/v1.0"
SCOPES = ["https://graph.microsoft.com/.default"]   # app permissions already granted to the app
WARNING = "UNTESTED: no tenant available. Check this script against a test tenant before use."

# The metadata columns from the proposal (section 2). The internal names in a real library may differ.
COLUMNS = ["ProjectNumber", "DocumentType", "Discipline", "Revision",
           "Status", "EffectiveDate", "DocumentOwner"]


def get_token():
    """Ask Entra ID for an app-only access token. The secret comes from an environment variable."""
    import msal   # imported here so the unit tests do not need msal or any credentials

    tenant = os.environ["GRAPH_TENANT_ID"]
    app = msal.ConfidentialClientApplication(
        os.environ["GRAPH_CLIENT_ID"],
        authority=f"https://login.microsoftonline.com/{tenant}",
        client_credential=os.environ["GRAPH_CLIENT_SECRET"],
    )
    result = app.acquire_token_for_client(scopes=SCOPES)
    if "access_token" not in result:
        # Show Microsoft's error text, never the secret.
        raise RuntimeError(f"Could not get a token: {result.get('error')}: {result.get('error_description')}")
    return result["access_token"]


def make_get_json(token, max_retries=5, sleep=time.sleep):
    """Return a function get_json(url) that sends a GET and retries when Graph says 429 (too many requests)."""
    import requests

    headers = {"Authorization": f"Bearer {token}"}

    def get_json(url):
        for attempt in range(max_retries):
            response = requests.get(url, headers=headers, timeout=60)
            if response.status_code == 429:                      # throttled: wait as long as Graph asks
                sleep(int(response.headers.get("Retry-After", "5")))
                continue
            response.raise_for_status()
            return response.json()
        raise RuntimeError(f"Still throttled after {max_retries} tries: {url}")

    return get_json


def iter_delta_items(get_json, first_url):
    """Follow a delta query page by page.

    Yields ("item", driveItem) for every item, then finally ("delta_link", url).
    Graph gives @odata.nextLink while more pages exist, and @odata.deltaLink on the last page.
    """
    url = first_url
    while url:
        page = get_json(url)
        for item in page.get("value", []):
            yield "item", item
        if "@odata.nextLink" in page:
            url = page["@odata.nextLink"]
        else:
            yield "delta_link", page.get("@odata.deltaLink")
            url = None


def file_row(item, fields):
    """One CSV row for a file: where it is plus the metadata columns. Missing columns stay empty."""
    row = {
        "item_id": item.get("id", ""),
        "name": item.get("name", ""),
        "web_url": item.get("webUrl", ""),
        "last_modified": item.get("lastModifiedDateTime", ""),
        "deleted": "yes" if "deleted" in item else "no",
    }
    for column in COLUMNS:
        row[column] = fields.get(column, "")
    return row


def find_library_id(get_json, site_id, library_name):
    """Look through the site's libraries (drives) for one with this display name."""
    drives = get_json(f"{GRAPH}/sites/{site_id}/drives")
    for drive in drives.get("value", []):
        if drive.get("name") == library_name:
            return drive["id"]
    names = [d.get("name") for d in drives.get("value", [])]
    raise RuntimeError(f"No library named {library_name!r}. Libraries seen: {names}")


def main():
    print(WARNING)
    parser = argparse.ArgumentParser(description="List a SharePoint library through Microsoft Graph (read-only).")
    parser.add_argument("--out", default="library_items.csv", help="CSV file to write")
    parser.add_argument("--state", default="delta_state.json", help="where to keep the deltaLink between runs")
    args = parser.parse_args()

    get_json = make_get_json(get_token())

    site = get_json(f"{GRAPH}/sites/{os.environ['SHAREPOINT_HOSTNAME']}:{os.environ['SHAREPOINT_SITE_PATH']}")
    drive_id = find_library_id(get_json, site["id"], os.environ.get("SHAREPOINT_LIBRARY_NAME", "Documents"))

    state_path = Path(args.state)
    if state_path.exists():
        first_url = json.loads(state_path.read_text(encoding="utf-8"))["delta_link"]   # only changes since last run
    else:
        first_url = f"{GRAPH}/drives/{drive_id}/root/delta"                             # everything (initial crawl)

    rows = []
    delta_link = None
    for kind, value in iter_delta_items(get_json, first_url):
        if kind == "delta_link":
            delta_link = value
            continue
        if "folder" in value:
            continue                                    # only files are indexed
        fields = {}
        if "deleted" not in value:                      # deleted items have no fields to read
            # One extra call per file. Simple to read, slow for big libraries.
            listing = get_json(f"{GRAPH}/drives/{drive_id}/items/{value['id']}/listItem/fields")
            fields = listing
        rows.append(file_row(value, fields))

    header = ["item_id", "name", "web_url", "last_modified", "deleted"] + COLUMNS
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)
    if delta_link:
        state_path.write_text(json.dumps({"delta_link": delta_link}), encoding="utf-8")
    print(f"Wrote {len(rows)} rows to {args.out}. {WARNING}")


if __name__ == "__main__":
    main()
