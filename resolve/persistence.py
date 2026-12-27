"""Persist a small demo SQLite database between serverless invocations."""
import os
from pathlib import Path
from threading import Lock

import requests
from django.db import connection
from django.http import HttpResponse

lock = Lock()


class Snapshot:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        token = os.environ["BLOB_READ_WRITE_TOKEN"]
        api = "https://vercel.com/api/blob"
        headers = {"Authorization": "Bearer " + token, "x-api-version":"12"}
        path = Path(connection.settings_dict["NAME"])
        with lock:
            connection.close()
            # The lexicographically first key is the newest immutable snapshot.
            listing = requests.get(api,params={"prefix":"snap/","limit":1},headers=headers,timeout=10)
            listing.raise_for_status()
            items = listing.json()["blobs"]
            version = int(items[0]["pathname"].split("/")[1]) if items else 999999999999
            if items:
                url = items[0]["url"]
            else:
                store = token.split("_")[3].lower()
                url = f"https://{store}.private.blob.vercel-storage.com/campus.db"
            source = requests.get(url,headers=headers,timeout=12)
            if source.status_code == 404 and not items:
                original = Path(__file__).with_name("initial.db").read_bytes()
            else:
                source.raise_for_status()
                original = source.content
            path.write_bytes(original)
            try:
                response = self.get_response(request)
            finally:
                connection.close()
            updated = path.read_bytes()
            if updated != original and response.status_code < 400:
                headers.update({"x-vercel-blob-access":"private","x-add-random-suffix":"0",
                                "x-content-type":"application/octet-stream","x-cache-control-max-age":"60"})
                # Two simultaneous writers compete for the same new key.
                headers["x-allow-overwrite"] = "0"
                saved = requests.put(api,params={"pathname":f"snap/{version-1:012d}"},
                                     headers=headers,data=updated,timeout=15)
                if saved.status_code in (409,412):
                    return HttpResponse("Concurrent update. Please retry.",status=409)
                saved.raise_for_status()
            response["Cache-Control"] = "private, no-store"
            return response

