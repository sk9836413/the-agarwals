# Setup guide (ek baar karna hai)

Sab kuch **usi Google account** se karna jisse @TheAgarwalsShow channel bana hai.
Koi bhi key, token ya password chat me mat bhejna: seedha GitHub secret me daalna.

## 1. YouTube upload (sabse pehle yahi)

Purana Google Cloud project (jisme YouTube Data API pehle se on hai) chal jaata hai.

1. https://console.cloud.google.com/apis/credentials kholo, upar wahi project chuno.
2. **Create credentials → OAuth client ID** → type **Desktop app** → naam `The Agarwals` → Create.
3. Popup me **Download JSON** dabao (file Downloads me `client_secret_....json` naam se aayegi).
4. PowerShell me:
   ```powershell
   python C:\E-Drive\SK\the-agarwals\scripts\get_refresh_token.py
   ```
   Script Downloads wali file khud utha legi. Browser me link khulega → **The Agarwals** channel chuno →
   "Unverified" aaye to **Advanced → Go to app** → **Allow**.
   Script check karegi ki channel sahi hai, phir teeno secrets GitHub me daal degi, aur JSON file
   Downloads se hata ke `%USERPROFILE%\.theagarwals\` me rakh degi.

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
