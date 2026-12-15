"""One-time, on your own PC: get the YouTube refresh token for the channel.

1. In Google Cloud (any project that has "YouTube Data API v3" enabled and a published consent screen),
   create an OAuth client of type "Desktop app" and click "Download JSON".
2. Run:  python scripts/get_refresh_token.py
   It uses the newest Downloads/client_secret_*.json (or a path you give, or one saved earlier),
   or asks for the Client ID and, hidden, the Client secret.
3. A browser opens. Pick the channel @TheAgarwalsShow and click Allow.
4. The script checks which channel was authorised, then stores YT_CLIENT_ID, YT_CLIENT_SECRET and
   YT_REFRESH_TOKEN in the GitHub repo with `gh secret set`. No secret is printed.
"""
import getpass, glob, http.server, json, os, shutil, subprocess, sys, urllib.parse, urllib.request, webbrowser

REPO = "sk9836413/the-agarwals"
SAVED = os.path.join(os.path.expanduser("~"), ".theagarwals", "youtube-client.json")
WANT = "agarwal"  # the authorised channel's title must contain this


def load_client():
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg and not arg.endswith(".json"):
        return arg, (sys.argv[2] if len(sys.argv) > 2 else getpass.getpass("Client secret paste karo (dikhega nahi): ").strip()), None
    dl = sorted(glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "client_secret_*.json")), key=os.path.getmtime)
    cands = [arg] if arg else (dl[-1:] or ([SAVED] if os.path.exists(SAVED) else []))
    if cands:
        raw = json.load(open(cands[0], encoding="utf-8")); c = raw.get("installed") or raw.get("web")
        if c:
            print("Client file mili:", os.path.basename(cands[0]))
            return c["client_id"], c["client_secret"], cands[0]
    return input("Client ID paste karo: ").strip(), getpass.getpass("Client secret paste karo (dikhega nahi): ").strip(), None


CID, SECRET, FILE = load_client()
code = {}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "code" not in q and "error" not in q:
            self.send_response(204); self.end_headers(); return
        code["c"] = q.get("code", [""])[0]
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write("<h2>Ho gaya. Ye tab band karke terminal dekho.</h2>".encode())

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 0), H)
REDIRECT = f"http://127.0.0.1:{srv.server_address[1]}/"
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
    "client_id": CID, "redirect_uri": REDIRECT, "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl",
    "access_type": "offline", "prompt": "select_account consent"})
webbrowser.open(url)
print("Browser me link khul gaya. 'The Agarwals' channel chuno aur Allow dabao...")
print("(Browser na khule to ye link khud kholo:)\n" + url)
while "c" not in code:
    srv.handle_request()
if not code["c"]:
    sys.exit("Allow nahi hua. Dobara chalao.")
data = urllib.parse.urlencode({"code": code["c"], "client_id": CID, "client_secret": SECRET,
                               "redirect_uri": REDIRECT, "grant_type": "authorization_code"}).encode()
tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))
if "refresh_token" not in tok:
    sys.exit("Google ne refresh token nahi diya. Dobara chalao.")
req = urllib.request.Request("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                             headers={"Authorization": "Bearer " + tok["access_token"]})
items = json.load(urllib.request.urlopen(req)).get("items", [])
title = items[0]["snippet"]["title"] if items else "(koi channel nahi)"
print("Channel:", title)
if WANT not in title.lower():
    sys.exit("Ye The Agarwals channel nahi hai. Kuch save nahi kiya. Dobara chalao aur sahi channel chuno.")
for name, val in (("YT_CLIENT_ID", CID), ("YT_CLIENT_SECRET", SECRET), ("YT_REFRESH_TOKEN", tok["refresh_token"])):
    subprocess.run(["gh", "secret", "set", name, "-R", REPO], input=val.encode(), check=True)
if FILE and os.path.abspath(FILE) != SAVED:
    os.makedirs(os.path.dirname(SAVED), exist_ok=True); shutil.move(FILE, SAVED)
    print("Client file Downloads se hata ke", SAVED, "me rakh di.")
print("Teeno YouTube secrets GitHub me save ho gaye.")
