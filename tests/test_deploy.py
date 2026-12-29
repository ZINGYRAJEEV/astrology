"""The generated server files Android and Play depend on."""

import json

from deploy.start import PACKAGE, UPLOAD_CERT, build


def test_build_writes_asset_links_and_config(tmp_path):
    conf = build(tmp_path, {"PORT": "8080", "ANDROID_CERT_SHA256": "aa:bb, cc:dd",
                            "CONTACT_EMAIL": "help@example.com"})
    www = tmp_path / "www"
    target = json.loads((www / ".well-known" / "assetlinks.json").read_text())[0]["target"]
    assert target["package_name"] == PACKAGE
    assert target["sha256_cert_fingerprints"] == [UPLOAD_CERT, "AA:BB", "CC:DD"]
    assert "listen 8080;" in conf.read_text()
    assert "__" not in conf.read_text()
    assert "help@example.com" in (www / "privacy.html").read_text(encoding="utf-8")
    manifest = json.loads((www / "manifest.webmanifest").read_text())
    for icon in manifest["icons"]:
        assert (www / icon["src"].lstrip("/")).is_file()


def test_upload_key_is_linked_once_without_extra_settings(tmp_path):
    build(tmp_path, {"ANDROID_CERT_SHA256": UPLOAD_CERT.lower()})
    target = json.loads((tmp_path / "www" / ".well-known" / "assetlinks.json").read_text())[0]["target"]
    assert target["sha256_cert_fingerprints"] == [UPLOAD_CERT]
