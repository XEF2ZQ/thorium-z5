from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, r"C:\src\depot_tools")
import gsutil

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

urllib.request.install_opener(urllib.request.build_opener(NoRedirect))
gsutil.API_URL = "https://storage.googleapis.com/storage/v1/b/pub/o/"
directory = Path(r"C:\src\build-runtime\gsutil")
program = gsutil.ensure_gsutil(gsutil.VERSION, str(directory), clean=False)
print(f"Verified and staged depot_tools gsutil {gsutil.VERSION} at {program}")
