"""Google Drive API interactions: export, import, metadata."""

from googleapiclient.discovery import Resource
from googleapiclient.http import MediaInMemoryUpload


def export_as_markdown(service: Resource, doc_id: str) -> str:
    """Export a Google Doc as Markdown via the Drive API."""
    content = service.files().export(fileId=doc_id, mimeType="text/markdown").execute()
    if isinstance(content, bytes):
        return content.decode("utf-8")
    return content


def get_doc_metadata(service: Resource, doc_id: str) -> dict:
    """Fetch document metadata: id, name, modifiedTime, version."""
    return (
        service.files()
        .get(fileId=doc_id, fields="id,name,modifiedTime,version")
        .execute()
    )


def check_markdown_import_support(service: Resource) -> bool:
    """Check if the Drive API supports importing text/markdown as a Google Doc."""
    about = service.about().get(fields="importFormats").execute()
    import_formats = about.get("importFormats", {})
    doc_mime = "application/vnd.google-apps.document"
    targets = import_formats.get("text/markdown", [])
    return doc_mime in targets


def update_doc_content(service: Resource, doc_id: str, content: str, mime_type: str) -> dict:
    """Update a Google Doc's content by uploading new content via Drive API.

    Args:
        service: Drive API service.
        doc_id: Google Doc file ID.
        content: The content to upload (Markdown or HTML string).
        mime_type: MIME type of the content (e.g. 'text/markdown' or 'text/html').

    Returns:
        Updated file metadata dict.
    """
    media = MediaInMemoryUpload(content.encode("utf-8"), mimetype=mime_type, resumable=False)
    return (
        service.files()
        .update(fileId=doc_id, media_body=media, fields="id,modifiedTime,version")
        .execute()
    )
