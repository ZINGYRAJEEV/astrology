"""Start Streamlit behind nginx, which also serves the files Android needs.

Settings come from environment variables, so none of them sit in the repo:

  PORT                 port to listen on (the host sets this)
  CONTACT_EMAIL        shown in the privacy policy
  ANDROID_CERT_SHA256  extra signing fingerprint(s), comma separated, such as
                       the one Play App Signing uses
"""

import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PACKAGE = "io.github.zingyrajeev.jyotishdarshan"
# Our upload key. Fingerprints are public: the site serves them to anyone.
UPLOAD_CERT = ("DE:83:63:D5:77:5A:73:2A:97:7E:6D:B3:CF:2B:31:86:"
               "05:24:1A:31:1D:84:A7:93:92:D5:E5:F5:D0:18:E4:3F")
DEPLOY = Path(__file__).resolve().parent


def build(out: Path, env) -> Path:
    """Write the web root and nginx config under ``out``; return the config path."""
    www = out / "www"
    shutil.copytree(DEPLOY / "www", www, dirs_exist_ok=True)

    extra = [p.strip().upper() for p in env.get("ANDROID_CERT_SHA256", "").split(",") if p.strip()]
    prints = list(dict.fromkeys([UPLOAD_CERT, *extra]))  # no repeats
    links = [{
        "relation": ["delegate_permission/common.handle_all_urls"],
        "target": {
            "namespace": "android_app",
            "package_name": PACKAGE,
            "sha256_cert_fingerprints": prints,
        },
    }]
    (www / ".well-known").mkdir(exist_ok=True)
    (www / ".well-known" / "assetlinks.json").write_text(json.dumps(links, indent=2), encoding="utf-8")

    policy = www / "privacy.html"
    contact = html.escape(env.get("CONTACT_EMAIL", "").strip() or "the developer contact on the Play listing")
    policy.write_text(policy.read_text(encoding="utf-8").replace("__CONTACT__", contact), encoding="utf-8")

    conf = (DEPLOY / "nginx.conf.template").read_text(encoding="utf-8")
    conf = conf.replace("__PORT__", str(int(env.get("PORT", "10000")))).replace("__WWW__", www.as_posix())
    path = out / "nginx.conf"
    path.write_text(conf, encoding="utf-8")
    return path


def main() -> None:
    conf = build(Path("/tmp/site"), os.environ)
    subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", str(DEPLOY.parent / "app.py"),
        "--server.address=127.0.0.1", "--server.port=8501", "--server.headless=true",
        "--browser.gatherUsageStats=false",
    ])
    os.execvp("nginx", ["nginx", "-c", str(conf)])


if __name__ == "__main__":
    main()
