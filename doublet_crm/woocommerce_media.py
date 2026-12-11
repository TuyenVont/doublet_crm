"""Representative images only: store-origin, pinned DNS, bounded raster downloads."""

import hashlib
import io
import ipaddress
import socket
import time
import warnings
from urllib.parse import unquote, urlsplit, urlunsplit

import frappe
import urllib3
from PIL import Image

from doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.doublet_woocommerce_connection import (
    is_local_http_allowed,
)

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_IMAGE_DIMENSION = 4096
MAX_IMAGE_PIXELS = 16_000_000
MAX_IMAGE_SECONDS = 12
FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"), "WEBP": ("image/webp", "webp")}


class UnsafeMedia(ValueError):
    pass


def _origin(url):
    return url.scheme, url.hostname, url.port or (443 if url.scheme == "https" else 80)


def media_target(connection, source):
    """The only QA exception is this connection's explicit REST transport origin."""
    source = urlsplit(source)
    store = urlsplit(connection.store_url)
    if _origin(source) != _origin(store) or source.username or source.password or source.query or source.fragment:
        raise UnsafeMedia("origin")
    path = unquote(source.path)
    prefix = store.path.rstrip("/") + "/wp-content/uploads/"
    if not path.startswith(prefix) or any(part in {".", ".."} for part in path.split("/")) or "\\" in path or "%" in path or any(ord(c) < 32 for c in path):
        raise UnsafeMedia("path")
    qa = bool(is_local_http_allowed() and connection.rest_base_url)
    base = urlsplit(connection.rest_base_url) if qa else store
    if base.scheme != "https" and not qa:
        raise UnsafeMedia("tls")
    if base.scheme not in {"https", "http"} or not base.hostname:
        raise UnsafeMedia("scheme")
    # Original encoded path is kept; the store subdirectory is part of identity.
    return urlunsplit((base.scheme, base.netloc, source.path, "", "")), qa


def _resolve_target(host, port, qa):
    addresses = list(dict.fromkeys(row[4][0] for row in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
    if not addresses:
        raise UnsafeMedia("dns")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified or (not qa and not ip.is_global):
            raise UnsafeMedia("address")
    return addresses[0]


def fetch_image(connection, source):
    target, qa = media_target(connection, source)
    parsed = urlsplit(target)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    address = _resolve_target(parsed.hostname, port, qa)
    pool_args = {"host": address, "port": port, "timeout": urllib3.Timeout(connect=3, read=5), "maxsize": 1}
    if parsed.scheme == "https":
        pool = urllib3.HTTPSConnectionPool(**pool_args, cert_reqs="CERT_REQUIRED", assert_hostname=parsed.hostname, server_hostname=parsed.hostname)
    else:
        pool = urllib3.HTTPConnectionPool(**pool_args)
    response = None
    started = time.monotonic()
    try:
        # Connect to the validated IP, retaining TLS SNI/hostname validation. No proxy,
        # cookies, REST authentication, redirects or user-controlled headers.
        response = pool.urlopen("GET", parsed.path, headers={"Host": parsed.netloc, "Accept": "image/jpeg,image/png,image/webp", "Accept-Encoding": "identity"}, retries=False, redirect=False, preload_content=False)
        if response.status != 200 or response.headers.get("Content-Encoding", "identity") != "identity":
            raise UnsafeMedia("http")
        mime = response.headers.get("Content-Type", "").split(";", 1)[0].lower().strip()
        if mime not in {item[0] for item in FORMATS.values()}:
            raise UnsafeMedia("mime")
        length = response.headers.get("Content-Length", "")
        if length and (not length.isdecimal() or int(length) > MAX_IMAGE_BYTES):
            raise UnsafeMedia("size")
        data = bytearray()
        for chunk in response.stream(64 * 1024, decode_content=False):
            data.extend(chunk)
            if len(data) > MAX_IMAGE_BYTES or time.monotonic() - started > MAX_IMAGE_SECONDS:
                raise UnsafeMedia("size_or_time")
        return validate_image(bytes(data), mime)
    finally:
        if response is not None:
            response.close()
        pool.close()


def validate_image(data, mime):
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise UnsafeMedia("size")
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            with Image.open(io.BytesIO(data)) as image:
                kind = image.format
                if kind not in FORMATS or FORMATS[kind][0] != mime:
                    raise UnsafeMedia("magic")
                width, height = image.size
                if min(width, height) <= 0 or max(width, height) > MAX_IMAGE_DIMENSION or width * height > MAX_IMAGE_PIXELS or getattr(image, "n_frames", 1) != 1:
                    raise UnsafeMedia("dimensions")
                image.verify()
            # Decode pixels too: verify alone does not fully decode JPEG/WebP.
            with Image.open(io.BytesIO(data)) as image:
                image.load()
            return data, FORMATS[kind][1]
        except (OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            raise UnsafeMedia("raster") from exc


def sync_image(connection, row, product, cache=None):
    """Run only after all product/mapping validations succeed; media is best effort."""
    if product.image or not row.get("_image_source"):
        return None
    file_doc = None
    savepoint = "woo_image"
    frappe.db.savepoint(savepoint)
    try:
        product.check_permission("write")
        cache = cache if cache is not None else {}
        cached = cache.get(row["_image_source"])
        if cached:
            cached.check_permission("read")
            if not cached.exists_on_disk():
                raise UnsafeMedia("missing_file")
            file_doc = cached.create_attachment_copy(product.doctype, product.name, "image")
            product.image = file_doc.file_url
            product.save()
            return None
        data, extension = fetch_image(connection, row["_image_source"])
        filename = f"woo-{hashlib.sha256(data).hexdigest()}.{extension}"
        # Same attachment can be reused after a field was cleared, without another File.
        existing = frappe.get_list("File", filters={"file_name": filename, "attached_to_doctype": product.doctype, "attached_to_name": product.name}, pluck="name", limit_page_length=1)
        if existing:
            file_doc = frappe.get_doc("File", existing[0])
            file_doc.check_permission("read")
            if not file_doc.exists_on_disk():
                raise UnsafeMedia("missing_file")
        else:
            # Frappe File performs content-hash blob dedupe and transaction rollback cleanup.
            file_doc = frappe.get_doc({"doctype": "File", "file_name": filename, "content": data, "is_private": 0,
                                      "attached_to_doctype": product.doctype, "attached_to_name": product.name, "attached_to_field": "image"})
            file_doc.insert()
        product.image = file_doc.file_url
        product.save()
        cache[row["_image_source"]] = file_doc
        return None
    except Exception:
        # Savepoint rollback does not invoke Frappe's full transaction callbacks.
        # File.on_rollback deletes only an unreferenced new blob (dedupe-safe).
        frappe.db.rollback(save_point=savepoint)
        if file_doc and file_doc.flags.new_file:
            file_doc.on_rollback()
        product.reload()
        return frappe._("Representative image skipped: unsafe, unavailable or not permitted; Product sync succeeded.")
    finally:
        frappe.db.release_savepoint(savepoint)
