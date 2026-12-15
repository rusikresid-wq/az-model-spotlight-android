# Az Model Spotlight Android

Android WebView tətbiqi və Firebase Cloud Messaging push inteqrasiyası.

- Package: `az.com.azmodelspotlight`
- Site: https://az-model-spotlight.lovable.app
- Firebase config: `app/google-services.json`
- Build: GitHub Actions workflow `.github/workflows/build-webview-apk.yml`

GitHub Actions uğurla bitdikdən sonra Actions run → Artifacts bölməsindən `AZ-MODEL-SPOTLIGHT-debug` faylını endirin. Bu debug APK test üçün quraşdırıla bilər; Play Store üçün release signing ayrıca tələb olunur.

Service Account JSON heç vaxt repoya əlavə edilməməlidir. Yalnız Firebase Android client config faylı istifadə olunur.
