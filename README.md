# The Agarwals

AI animated family comedy in Hinglish, about an Agarwal joint family from Rajasthan (a Marwari haveli plus the family shop).
YouTube: **@TheAgarwalsShow**

Shorts only for now (long episodes later). The videos are built in the cloud with free tools only, so they keep going when no PC is on.

## What is here

| Path | What |
|---|---|
| `cast/` | Character looks (23 people), logo and banners |
| `docs/CHARACTERS.md` | The family, tone rules, episode ideas |
| `docs/INTROS.md` | Intro scripts for every character |
| `video/make_intro.py` | One-character Short: photo, slow zoom, voice, captions, dhol, end card |
| `video/make_launch.py` | Multi-character comedy "show" Short (the launch video) |
| `video/specs/*.json` | One file per video: lines, voices, upload title and description |
| `queue.txt` / `posted.txt` | What to post next, and what is already posted |
| `.github/workflows/short.yml` | Two Shorts a day (08:00 and 18:00 IST), or run by hand |
| `scripts/yt_upload.py` | YouTube upload, always marked as AI (altered/synthetic) content |
| `scripts/get_refresh_token.py` | One-time YouTube sign-in that stores the secrets |

## Tone rules (short)

Laugh with the family, never at the community. No "kanjoos" or caste jokes.
Maharaja Agrasen ji is never a joke, and religion only with respect.

## Secrets (repo Settings, Secrets and variables, Actions)

| Secret | For | Status |
|---|---|---|
| `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | YouTube upload | needed |
| `KAGGLE_API_TOKEN` | Free GPU: moving clips (Wan 2.2) and lip-sync (MuseTalk) | next phase |
| `GEMINI_API_KEY` | Expressive voices, scene images | next phase |
| `HF_TOKEN` | Backup image tool | optional |
| `META_PAGE_TOKEN`, `META_PAGE_ID`, `IG_USER_ID` | Instagram Reels | later |

## Run locally

```
pip install -r requirements.txt
python scripts/next.py launch
```
