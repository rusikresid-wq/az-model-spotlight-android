package az.com.azmodelspotlight

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.webkit.JavascriptInterface
import org.json.JSONObject
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat

class AndroidBridge(private val activity: MainActivity) {
    private val ok get() = PushBridge.trusted
    @JavascriptInterface fun getPlatform(): String = "android"
    @JavascriptInterface fun getFcmToken(): String = if (ok) PushBridge.token else ""
    @JavascriptInterface fun getInstallId(): String = if (ok) PushBridge.installId(activity) else ""
    @JavascriptInterface fun getAppVersion(): String = BuildConfig.VERSION_NAME
    @JavascriptInterface fun getNotificationPermission(): String = permissionState(activity)
    @JavascriptInterface fun requestNotificationPermission() { if (ok) activity.runOnUiThread { activity.askNotificationPermission() } }
    @JavascriptInterface fun getPendingRoute(): String {
        if (!ok) return ""
        val route = PushBridge.pendingRoute; PushBridge.pendingRoute = ""; return route
    }
    @JavascriptInterface fun getStoredAuthSession(): String = PushBridge.getStoredAuthSession(activity)
    @JavascriptInterface fun syncAuthStorage(value: String) { PushBridge.syncAuthStorage(activity, value) }
    @JavascriptInterface fun clearStoredAuthSession() { PushBridge.clearStoredAuthSession(activity) }
    @JavascriptInterface fun startGoogleSignIn() { if (ok) activity.runOnUiThread { activity.startGoogleSignIn() } }
}

fun permissionState(context: Context): String {
    if (Build.VERSION.SDK_INT < 33) return if (NotificationManagerCompat.from(context).areNotificationsEnabled()) "granted" else "denied"
    if (ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) return "granted"
    return if (PushBridge.prefs(context).getBoolean("permission_asked", false)) "denied" else "default"
}
