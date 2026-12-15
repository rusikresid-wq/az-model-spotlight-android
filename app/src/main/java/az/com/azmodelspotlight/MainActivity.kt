package az.com.azmodelspotlight

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.google.firebase.messaging.FirebaseMessaging
import org.json.JSONObject
import java.util.UUID

class MainActivity : Activity() {
    private lateinit var web: WebView
    private val site = "https://az-model-spotlight.lovable.app"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        PushMessagingService.ensureChannel(this)
        // Keep Android system bars outside the WebView viewport. This prevents
        // fixed website headers/footers from being drawn underneath system UI.
        androidx.core.view.WindowCompat.setDecorFitsSystemWindows(window, true)
        window.statusBarColor = android.graphics.Color.WHITE
        window.navigationBarColor = android.graphics.Color.WHITE
        if (Build.VERSION.SDK_INT >= 26) {
            window.decorView.systemUiVisibility =
                android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or
                android.view.View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        }
        web = WebView(this)
        setContentView(web)
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true
        web.settings.loadsImagesAutomatically = true
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, true)
        web.webChromeClient = WebChromeClient()
        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val host = request.url.host ?: return true
                return host != "az-model-spotlight.lovable.app" &&
                    host != "id-preview--90182027-85d3-4b72-8c0d-d88204464bd6.lovable.app"
            }
        }
        web.addJavascriptInterface(AndroidAppBridge(this), "AndroidApp")
        PushBridge.webView = web
        intent.getStringExtra("route")?.let { PushBridge.pendingRoute = PushBridge.safeRoute(it) }
        FirebaseMessaging.getInstance().token.addOnSuccessListener { token ->
            PushBridge.token = token
            web.post {
                web.evaluateJavascript("window.AzModelNative?.onFcmToken(${JSONObject.quote(token)})", null)
            }
        }
        web.loadUrl(site)
        askNotificationPermission()
    }

    override fun onNewIntent(intent: android.content.Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        intent.getStringExtra("route")?.let { PushBridge.openRoute(it) }
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 4101) {
            val state = if (grantResults.isNotEmpty() &&
                grantResults[0] == PackageManager.PERMISSION_GRANTED) "granted" else "denied"
            if (::web.isInitialized) {
                web.post {
                    web.evaluateJavascript(
                        "window.AzModelNative?.onPermission(${JSONObject.quote(state)})",
                        null
                    )
                }
            }
        }
    }

    override fun onBackPressed() {
        if (::web.isInitialized && web.canGoBack()) web.goBack() else super.onBackPressed()
    }

    private fun askNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 4101)
        }
    }

    class AndroidAppBridge(private val activity: MainActivity) {
        @JavascriptInterface fun getPlatform() = "android"
        @JavascriptInterface fun getFcmToken() = PushBridge.token
        @JavascriptInterface fun getInstallId(): String {
            val p = activity.getSharedPreferences("az_model_app", MODE_PRIVATE)
            return p.getString("install_id", null) ?: UUID.randomUUID().toString().also {
                p.edit().putString("install_id", it).apply()
            }
        }
        @JavascriptInterface fun getNotificationPermission(): String {
            if (Build.VERSION.SDK_INT < 33) return "granted"
            return if (ContextCompat.checkSelfPermission(activity, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) "granted" else "denied"
        }
        @JavascriptInterface fun requestNotificationPermission() {
            activity.runOnUiThread { activity.askNotificationPermission() }
        }
        @JavascriptInterface fun getPendingRoute(): String {
            val route = PushBridge.pendingRoute
            PushBridge.pendingRoute = ""
            return route
        }
    }
}

object PushBridge {
    @Volatile var token: String = ""
    @Volatile var pendingRoute: String = ""
    @Volatile var webView: WebView? = null

    fun safeRoute(route: String?): String =
        if (route != null && route.startsWith("/") && !route.startsWith("//") && route.length <= 300) route else "/"

    fun openRoute(route: String?) {
        val safe = safeRoute(route)
        val target = webView
        if (target == null) pendingRoute = safe
        else target.post {
            target.evaluateJavascript("window.AzModelNative?.openRoute(${JSONObject.quote(safe)})", null)
        }
    }
}
