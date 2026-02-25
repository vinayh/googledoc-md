"""Google Docs API interactions (v2: tab management)."""

from googleapiclient.discovery import Resource


def get_document(service: Resource, doc_id: str) -> dict:
    """Fetch the full document object including tabs."""
    return service.documents().get(documentId=doc_id, includeTabsContent=True).execute()
