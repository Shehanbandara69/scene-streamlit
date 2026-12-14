# Ceylon Scene • After hours

A private Streamlit trial for public TikTok links. Run the preview first. No Oracle server, DNS change or website upgrade is needed. The existing website is contacted only when you use the Studio integration or open Studio.

## Manual deployment

1. Create a separate **private** GitHub repository, for example scene-streamlit. Extract the ZIP. Upload app.py, catalog.py, scanner.py, packages.txt, requirements.txt and README.md at repository root. Optional theme file .streamlit/config.toml can be added via GitHub Create new file. Never upload your real secrets. Keep the previous GitHub Actions schedule disabled.
2. Open https://share.streamlit.io and connect the repository. Create an app, select the branch (usually main) and choose app.py. Use Python 3.12 in Advanced settings. Leave viewer access private.
3. In Advanced settings → Secrets paste the following TOML after replacing the example with a unique random password, at least 16 characters. Keep the quotes. Do not reuse your website password.

```toml
[desk]
PASSWORD = "CHANGE_THIS_TO_A_LONG_RANDOM_PASSWORD"
```

4. Deploy. Sign in with that password. Test one approved profile, e.g. @creator or https://www.tiktok.com/@creator. Use Scan public profile. If links are visible, select clips, enable Show TikTok player, and copy or download the selected URLs. Paste them in Studio → Video Sources → Add to review. This path does not need SCENE_TOKEN.
5. If restricted, empty or login required, do not keep repeating requests. Use Have links already? Paste a batch with the matching handle and full public video URLs. No video downloads, login cookies, CAPTCHA solving or hidden APIs are used.

## Optional Studio connection

Use the owner dashboard at https://ceylonscene.com/admin → Publishing → Video Sources → Cloud catalog. Revoke any exposed key, generate a fresh one and store only in trusted secrets settings. Rotating invalidates other clients. Keep just the desired cloud profile enabled for the initial test. Use Streamlit app settings to add SCENE_TOKEN below PASSWORD within the SAME [desk] section. Do not type the example literally.

```toml
[desk]
PASSWORD = "CHANGE_THIS_TO_A_LONG_RANDOM_PASSWORD"
SCENE_TOKEN = "REPLACE_WITH_NEW_64_CHARACTER_STUDIO_KEY"
```

Save selected as drafts uses the existing test endpoint. The server selects its least recently checked enabled profile. A mismatch prevents upload. Do not run GitHub Actions in parallel because a new plan replaces the previous ticket. Existing and previously deleted IDs are skipped. Imported IDs advance the website's high-water mark even in test mode. Review and publish in Studio. The worker key is shared with the catalog API, so keep app access restricted to the owner.

## Session sync

Optional. Start session sync checks one enabled Studio profile immediately and one every 30 minutes while the tab is connected. With five profiles it takes about 150 minutes to revisit one. Successful results go to drafts, not straight to the public site. A failed or restricted scan pauses automatic checks. Toggle off to stop. Background tab suspension, sleep, restarts and disconnection interrupt the timer. This is not a 24/7 server. History shown here lasts for the session. Studio stores submitted results.

Only feature authorized adult creators and non-nude posts. No automatic age or nudity check is included. A public link does not guarantee that playback or cloud access is available. Browser scanning is limited to 50 matching visible links. If the browser fails to launch, confirm packages.txt is in the repository root and check Community Cloud build logs. Share only the status and counts when troubleshooting.
