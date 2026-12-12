"""Upload recipe images into a public Supabase Storage bucket, with correct
content-types. Stdlib only (no extra deps).

    export SUPABASE_URL="https://<ref>.supabase.co"
    export SUPABASE_SERVICE_ROLE_KEY="..."      # Settings -> API
    python scripts/upload_images.py

It (re)creates a public bucket named $BUCKET (default: recipe-images) and uploads every
file under static/vault-images/ preserving its filename, setting the content-type from
the extension and overwriting any existing object (x-upsert). Safe to re-run. Afterwards
point the app's IMAGE_BASE env var at the URL printed at the end.
"""

import glob
import json
import os
import urllib.error
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_DIR = os.path.join(REPO_ROOT, os.environ.get("IMAGE_DIR", "static/vault-images"))
BUCKET = os.environ.get("BUCKET", "recipe-images")
# Content types inferred from extension so <img> tags render (Supabase defaults to
# text/plain if you don't supply one, which browsers may refuse to display).
CONTENT_TYPES = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp",
}


def _base():
    url = os.environ["SUPABASE_URL"]
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_ANON_KEY")
    if not url or not key:
        raise SystemExit("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_ANON_KEY).")
    host = url.replace("https://", "").split(".")[0]
    return f"https://{host}.supabase.co/storage/v1", key


def ensure_bucket(host, key):
    """Create the bucket as public; ignore 'already exists'."""
    req = urllib.request.Request(
        f"{host}/bucket/{BUCKET}",
        data=json.dumps({"name": BUCKET, "public": True}).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=30)
        print(f"created public bucket '{BUCKET}'")
    except urllib.error.HTTPError as exc:  # already exists -> fine
        print(f"bucket '{BUCKET}': {exc.code} (assuming it already exists)")


def upload(path, name, host, key):
    ext = os.path.splitext(name)[1].lower()
    content_type = CONTENT_TYPES.get(ext, "application/octet-stream")
    req = urllib.request.Request(
        f"{host}/object/{BUCKET}/{name}",
        data=open(path, "rb").read(),
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": content_type,
            "x-upsert": "true",
        },
        method="POST",
    )
    urllib.request.urlopen(req, timeout=60)


def main():
    host, key = _base()
    if not os.path.isdir(IMAGE_DIR):
        raise SystemExit(f"Image dir not found: {IMAGE_DIR}")
    ensure_bucket(host, key)
    files = sorted(f for f in glob.glob(os.path.join(IMAGE_DIR, "*")) if os.path.isfile(f))
    print(f"uploading {len(files)} file(s) to '{BUCKET}' ...")
    ok = fail = 0
    for i, path in enumerate(files, 1):
        name = os.path.basename(path)
        try:
            upload(path, name, host, key)
            ok += 1
        except Exception as exc:  # noqa: BLE001 - report and keep going
            fail += 1
            print(f"  FAILED {name}: {exc}")
        if i % 50 == 0:
            print(f"  ... {i}/{len(files)}")
    print(f"done: {ok} uploaded, {fail} failed, of {len(files)}.")
    if not fail:
        print(f"Set IMAGE_BASE to: {os.environ['SUPABASE_URL']}/storage/v1/object/public/{BUCKET}")


if __name__ == "__main__":
    main()
