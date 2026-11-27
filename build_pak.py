"""Build AshenCertFix_P.pak for Ashen (PC / Steam, UE 4.19).

Downloads the official Mozilla CA bundle and GoDaddy's TLS Root CA - R1
certificate, verifies both against Ashen's matchmaking servers, and packages
them as an uncompressed Unreal Engine 4.19 patch pak overriding
`Ashen/Content/Certificates/cacert.pem`.

Zero third-party dependencies (Python 3 standard library only).
"""

import hashlib
import os
import socket
import ssl
import struct
import urllib.request

MOZILLA_CACERT_URL = "https://curl.se/ca/cacert.pem"
GODADDY_R1_URL = "https://certs.godaddy.com/repository/gd_tls_root-r1.crt"
GODADDY_R1_SHA256 = "25cf3da8e9b97addbf92543c2b82527c8a4e2cff2062a6483040d4b64ace719f"

MATCHMAKING_HOSTS = [
    "filtered-users.ashenmatchmaking.co.nz",
    "normal-users.ashenmatchmaking.co.nz",
]
MATCHMAKING_PORT = 23456

PAK_MAGIC = 0x5A6F12E1
PAK_VERSION = 4
MOUNT_POINT = "../../../"
ENTRY_PATH = "Ashen/Content/Certificates/cacert.pem"
OUTPUT_PAK = "AshenCertFix_P.pak"


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ashen-coop-fix/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def write_fstring(text: str) -> bytes:
    raw = text.encode("utf-8") + b"\x00"
    return struct.pack("<i", len(raw)) + raw


def build_cacert_bundle() -> bytes:
    print(f"Downloading Mozilla CA bundle from {MOZILLA_CACERT_URL}...")
    mozilla_pem = download(MOZILLA_CACERT_URL).decode("ascii", "ignore")

    print(f"Downloading GoDaddy TLS Root CA - R1 from {GODADDY_R1_URL}...")
    gd_raw = download(GODADDY_R1_URL)
    if b"BEGIN CERTIFICATE" in gd_raw:
        gd_pem = gd_raw.decode("ascii")
        gd_der = ssl.PEM_cert_to_DER_cert(gd_pem)
    else:
        gd_der = gd_raw
        gd_pem = ssl.DER_cert_to_PEM_cert(gd_der)

    actual_sha256 = hashlib.sha256(gd_der).hexdigest()
    if actual_sha256 != GODADDY_R1_SHA256:
        raise RuntimeError(
            f"GoDaddy R1 SHA-256 mismatch: expected {GODADDY_R1_SHA256}, got {actual_sha256}"
        )
    print(f"Verified GoDaddy TLS Root CA - R1 SHA-256: {actual_sha256}")

    bundle = (
        mozilla_pem.rstrip()
        + "\n\n# GoDaddy TLS Root CA - R1 (SHA-256: "
        + actual_sha256
        + ")\n"
        + gd_pem.strip()
        + "\n"
    )
    return bundle.encode("ascii")


def verify_servers(pem_bytes: bytes) -> None:
    ctx = ssl.create_default_context(cadata=pem_bytes.decode("ascii"))
    for host in MATCHMAKING_HOSTS:
        with socket.create_connection((host, MATCHMAKING_PORT), timeout=10) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                print(f"Verified TLS handshake with {host}:{MATCHMAKING_PORT} ({ssock.version()})")


def build_pak(body: bytes, output_path: str) -> None:
    body_sha1 = hashlib.sha1(body).digest()
    entry_meta = (
        struct.pack("<QQQI", 0, len(body), len(body), 0)
        + body_sha1
        + struct.pack("<BI", 0, 0)
    )
    file_record = entry_meta + body
    index_offset = len(file_record)

    index_data = (
        write_fstring(MOUNT_POINT)
        + struct.pack("<I", 1)
        + write_fstring(ENTRY_PATH)
        + entry_meta
    )
    index_sha1 = hashlib.sha1(index_data).digest()
    footer = (
        struct.pack("<IIQQ", PAK_MAGIC, PAK_VERSION, index_offset, len(index_data))
        + index_sha1
    )

    with open(output_path, "wb") as f:
        f.write(file_record)
        f.write(index_data)
        f.write(footer)

    pak_sha256 = hashlib.sha256(file_record + index_data + footer).hexdigest()
    print(f"Wrote {output_path} ({os.path.getsize(output_path)} bytes)")
    print(f"PAK SHA-256: {pak_sha256}")


def main() -> None:
    pem_bytes = build_cacert_bundle()
    verify_servers(pem_bytes)
    build_pak(pem_bytes, OUTPUT_PAK)


if __name__ == "__main__":
    main()
