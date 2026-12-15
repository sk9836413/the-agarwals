# Setup guide (ek baar karna hai)

Sab kuch **usi Google account** se karna jisse @TheAgarwalsShow channel bana hai.
Koi bhi key, token ya password chat me mat bhejna: seedha GitHub secret me daalna.

## 1. YouTube upload (sabse pehle yahi)

1. https://console.cloud.google.com kholo → upar project menu → **New Project** → naam `the-agarwals` → Create.
2. Search bar me **YouTube Data API v3** → Enable.
3. Left menu: **APIs & Services → OAuth consent screen** (ya "Google Auth Platform"):
   - User type: **External** → app name `The Agarwals Uploader`, apna email → Save.
   - **Audience / Test users** me apna channel wala email add karo.
   - Phir **Publish app** dabao (warna token 7 din me expire ho jaata hai). "Unverified app" ki warning aaye to theek hai.
4. **Credentials → Create credentials → OAuth client ID** → type **Desktop app** → Create.
   Jo **Client ID** aur **Client secret** dikhe, wo copy karke rakho (kisi ko bhejna nahi).
5. Apne PC pe PowerShell me (repo folder me):
   ```powershell
   python C:\E-Drive\SK\the-agarwals\scripts\get_refresh_token.py
   ```
   Script Client ID aur Client secret maangegi (secret type karte waqt dikhega nahi).
   Browser khulega → channel **The Agarwals** chuno → "Unverified" pe **Advanced → Go to app** → **Allow**.
   Script teeno secrets (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`) khud GitHub me daal degi.

Bas. Iske baad roz 08:00 aur 18:00 IST pe Shorts apne aap upload honge.

## 2. Kaggle (free GPU: hilte characters aur lip-sync)

1. https://www.kaggle.com → isi Google account se Sign up.
2. Settings → **Phone verification** karo (bina iske GPU nahi milta).
3. Settings → **API → Create New Token**. Jo token mile:
   ```powershell
   gh secret set KAGGLE_API_TOKEN -R sk9836413/the-agarwals
   ```
   (command value maangegi, wahan paste karke Enter.)

## 3. Gemini API key (behtar awaaz aur scenes)

1. https://aistudio.google.com → **Get API key → Create API key**.
2. ```powershell
   gh secret set GEMINI_API_KEY -R sk9836413/the-agarwals
   ```

## 4. Baad me: Instagram Reels

Instagram ko **Professional (Creator)** account banao aur ek **Facebook Page** se jodo. Iska alag guide tab dunga.

## Check kaise karein

https://github.com/sk9836413/the-agarwals/actions → "Daily Shorts" → har run me video **artifact** me download ke liye milta hai,
aur upload hua to `uploads.log` me link aata hai.
