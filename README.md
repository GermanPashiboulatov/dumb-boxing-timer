# Dumb Boxing Timer

A fully customizable boxing timer for Android, and as a web app for iPhone, iPad and Android. As simple as it gets: no clutter, no ads, no accounts, no internet access. Made with the Galaxy Z Flip cover screen in mind.

<p>
<img src="store/screenshots/1-menu.png" width="200" alt="Menu">
<img src="store/screenshots/2-round.png" width="200" alt="Round">
<img src="store/screenshots/4-rest.png" width="200" alt="Rest">
<img src="store/screenshots/8-cover.png" width="200" alt="Cover screen">
</p>

## Features

- Any round, rest and get-ready time, from seconds to hours
- Five presets; a preset can keep its own full settings
- Interval beep, warning before the end of a round, countdown for the last seconds
- A separate sound for each event, or your own sounds from the phone
- Ring only or the whole screen in the phase color; any color can be changed; 7 fonts for the digits
- Runs on the cover screen of a closed Galaxy Z Flip; landscape layout on the main screen
- English, Russian, Spanish, Chinese

## How it is built

The app is a single HTML page. The Android app shows it in a WebView. The web version is the same page as an installable web app (PWA) that works offline.

| Path | What it is |
|---|---|
| `concepts/prototype-A.html` | The source of truth: screens, settings and the timer engine. Opens in a desktop browser as a design board with phone and cover-screen frames. |
| `app/build_web.py` | Builds the page from the prototype: takes the app styles, data, screens and engine, drops the design board. Writes `app/web/` for Android and `app/build/pwa/` for the web. |
| `app/pwa/` | Web app icons. |
| `app/sounds/` | A recorded boxing bell under CC0 (`bells.js`), its source WAV and the script that makes it, see `app/sounds/README.md`. |
| `app/web/` | The page shipped inside the app, with local fonts and Phosphor icons. |
| `app/android/` | The Android wrapper (Java, no AndroidX): a WebView that loads `index.html` from assets, plus vibration and keep-screen-on. |
| `store/` | Google Play listing texts, privacy policy, icon, feature graphic and screenshots. `make_screenshots.mjs` renders screenshots from `app/web/index.html` with headless Chrome. |

## Build

1. Build the page (Python 3):

   ```
   python app/build_web.py
   ```

2. Build the APK (Gradle 8.x, JDK 17, Android SDK with platform 36):

   ```
   cd app/android
   gradle assembleDebug
   ```

   The APK is in `app/android/app/build/outputs/apk/debug/`.

A release build is signed with the key from `app/android/keystore/keystore.properties`. The key is not in the repository; without it the release build is unsigned.

## Web version

`python app/build_web.py` also writes the web app to `app/build/pwa/`. Upload this folder to any static host with HTTPS (Cloudflare Pages, Netlify). To try it locally:

```
python -m http.server 8766 --directory app/build/pwa
```

On iPhone and iPad: Safari → Share → Add to Home Screen. On Android, Chrome offers to install it. After the first visit it works offline.

On iOS there is no vibration, and sounds stop when the screen locks: the timer catches up when you return, but the missed signals do not sound.

## Recorded sounds

Besides its synthesized sounds, the app has recorded ones.

- Web version: one boxing bell from Freesound under CC0, see `app/sounds/README.md`.
- Google Play version: Gong 1 and Gong 2 from [Zvukipro.com](https://zvukipro.com), https://zvukipro.com/sport/577-zvuki-boksa.html. The site does not allow redistributing its files, so they are not in this repository and not in the web version. `build_web.py` takes them for Android from `concepts/sounds/gongs.js` if it exists, otherwise the CC0 bell.

Without either file the app builds without recorded sounds.

## License

The code is under the [MIT License](LICENSE). Fonts and icons keep their own licenses, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
