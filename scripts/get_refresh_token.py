"""One-time, on your own PC: get the YouTube refresh token for the channel.

1. In Google Cloud (same Google account as the channel): create a project, enable
   "YouTube Data API v3", configure the OAuth consent screen (External, add yourself
   as a test user, then Publish so the token does not expire after 7 days),
   create an OAuth client of type "Desktop app".
2. Run:  python scripts/get_refresh_token.py   (it asks for the Client ID and, hidden, the Client secret)
3. A browser opens. Pick the account/channel @TheAgarwalsShow and click Allow.
4. The script stores the three secrets in the GitHub repo for you with `gh secret set`
   (nothing is printed to the screen).
"""
import getpass, http.server, json, subprocess, sys, threading, urllib.parse, urllib.request, webbrowser

CID = sys.argv[1] if len(sys.argv) > 1 else input("Client ID paste karo: ").strip()
SECRET = sys.argv[2] if len(sys.argv) > 2 else getpass.getpass("Client secret paste karo (dikhega nahi): ").strip()
PORT = 8799
REDIRECT = f"http://127.0.0.1:{PORT}/"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl"
code = {}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        code["c"] = q.get("code", [""])[0]
        self.send_response(200); self.end_headers()
        self.wfile.write(b"Done. You can close this tab and go back to the terminal.")

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", PORT), H)
th = threading.Thread(target=srv.handle_request, daemon=True); th.start()
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
    "client_id": CID, "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPES,
    "access_type": "offline", "prompt": "consent"})
webbrowser.open(url)
print("Browser khul gaya hai. Channel chuno aur Allow dabao...")
th.join()
if not code.get("c"):
    sys.exit("Allow nahi hua (code nahi mila). Dobara chalao.")
data = urllib.parse.urlencode({"code": code["c"], "client_id": CID, "client_secret": SECRET,
                               "redirect_uri": REDIRECT, "grant_type": "authorization_code"}).encode()
tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))
repo = "sk9836413/the-agarwals"
for name, val in (("YT_CLIENT_ID", CID), ("YT_CLIENT_SECRET", SECRET), ("YT_REFRESH_TOKEN", tok["refresh_token"])):
    subprocess.run(["gh", "secret", "set", name, "-R", repo], input=val.encode(), check=True)
print("Teeno YouTube secrets GitHub me save ho gaye.")
