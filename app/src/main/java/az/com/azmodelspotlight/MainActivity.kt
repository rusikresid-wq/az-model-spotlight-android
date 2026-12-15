package az.com.azmodelspotlight

import android.Manifest
import android.annotation.SuppressLint
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Message
import android.util.Log
import android.webkit.CookieManager
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.browser.customtabs.CustomTabsIntent
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import com.google.firebase.messaging.FirebaseMessaging
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class MainActivity : ComponentActivity() {
    private lateinit var webView: WebView
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private val siteHost = Uri.parse(BuildConfig.SITE_URL).host.orEmpty()

    private val filePicker = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val data = result.data
        val clip = data?.clipData
        val uris: Array<Uri>? = when {
            result.resultCode != RESULT_OK -> null
            clip != null && clip.itemCount > 0 -> Array(clip.itemCount) { clip.getItemAt(it).uri }
            else -> data?.data?.let { arrayOf(it) }
        }
        fileCallback?.onReceiveValue(uris)
        fileCallback = null
    }

    private val notificationPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) {
        PushBridge.prefs(this).edit().putBoolean("permission_asked", true).apply()
        PushBridge.deliverPermission(permissionState(this))
        fetchToken()
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        webView = WebView(this)
        setContentView(webView)
        // Respect Android 15 edge-to-edge system bars and the keyboard.
        ViewCompat.setOnApplyWindowInsetsListener(webView) { v, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())
            v.updatePadding(left = bars.left, top = bars.top, right = bars.right, bottom = bars.bottom)
            insets
        }
        PushMessagingService.ensureChannel(this)
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            // Use the phone's CSS viewport and prevent WebView text auto-scaling.
            useWideViewPort = true
            loadWithOverviewMode = false
            textZoom = 100
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            setSupportMultipleWindows(true)
            userAgentString = "$userAgentString AzModelSpotlightAndroid/${BuildConfig.VERSION_NAME}"
        }
        CookieManager.getInstance().setAcceptCookie(true)
        PushBridge.attach(webView)
        webView.addJavascriptInterface(AndroidBridge(this), "AndroidApp")
        webView.webViewClient = SiteClient()
        webView.webChromeClient = SiteChrome()
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() { if (webView.canGoBack()) webView.goBack() else finish() }
        })
        fetchToken()
        val route = intent?.getStringExtra("route")?.let { Routes.safeRoute(it) } ?: "/"
        webView.loadUrl(BuildConfig.SITE_URL + route)
        handleAuthCallback(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (handleAuthCallback(intent)) return
        intent.getStringExtra("route")?.let { PushBridge.deliverRoute(it) }
    }

    override fun onResume() {
        super.onResume()
        PushBridge.deliverPermission(permissionState(this))
    }

    override fun onDestroy() {
        fileCallback?.onReceiveValue(null)
        webView.destroy()
        super.onDestroy()
    }

    fun askNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33) notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
        else PushBridge.deliverPermission(permissionState(this))
    }

    private fun fetchToken() {
        try {
            FirebaseMessaging.getInstance().token
                .addOnSuccessListener { PushBridge.deliverToken(it) }
                .addOnFailureListener { Log.w(TAG, "FCM token unavailable", it) }
        } catch (e: IllegalStateException) {
            Log.w(TAG, "Firebase is not configured", e)
        }
    }

    // Google OAuth is opened in a trusted browser Custom Tab, never inside the WebView.
    fun startGoogleSignIn() {
        val verifier = Routes.randomUrlSafe()
        val state = Routes.randomUrlSafe(24)
        PushBridge.prefs(this).edit().putString("pkce_verifier", verifier).putString("pkce_state", state).apply()
        val url = Uri.parse(BuildConfig.SITE_URL + "/android/google").buildUpon()
            .appendQueryParameter("code_challenge", Routes.challenge(verifier))
            .appendQueryParameter("code_challenge_method", "S256")
            .appendQueryParameter("state", state).build()
        try { CustomTabsIntent.Builder().build().launchUrl(this, url) }
        catch (e: ActivityNotFoundException) { signInFailed() }
    }

    private fun handleAuthCallback(intent: Intent?): Boolean {
        val data = intent?.data ?: return false
        if (data.scheme != "azmodelspotlight" || data.host != "auth" || data.path != "/callback") return false
        val prefs = PushBridge.prefs(this)
        val verifier = prefs.getString("pkce_verifier", null)
        val state = prefs.getString("pkce_state", null)
        prefs.edit().remove("pkce_verifier").remove("pkce_state").apply()
        val code = data.getQueryParameter("code")
        if (verifier == null || state == null || code.isNullOrEmpty() || data.getQueryParameter("state") != state) {
            signInFailed(); return true
        }
        thread {
            val session = try { exchange(code, verifier) } catch (e: Exception) { Log.w(TAG, "OAuth exchange failed", e); null }
            runOnUiThread {
                if (session == null) signInFailed()
                else PushBridge.callSite("setSession", session.first, session.second) { ok -> if (!ok) signInFailed() }
            }
        }
        return true
    }

    private fun exchange(code: String, verifier: String): Pair<String, String>? {
        val conn = URL(BuildConfig.SITE_URL + "/api/public/android/exchange").openConnection() as HttpURLConnection
        try {
            conn.requestMethod = "POST"; conn.connectTimeout = 15000; conn.readTimeout = 15000; conn.doOutput = true
            conn.setRequestProperty("Content-Type", "application/json")
            val body = JSONObject().put("code", code).put("code_verifier", verifier).toString()
            conn.outputStream.use { it.write(body.toByteArray()) }
            if (conn.responseCode != 200) return null
            val json = JSONObject(conn.inputStream.bufferedReader().use { it.readText() })
            val access = json.optString("access_token"); val refresh = json.optString("refresh_token")
            return if (access.isEmpty() || refresh.isEmpty()) null else access to refresh
        } finally { conn.disconnect() }
    }

    private fun signInFailed() = Toast.makeText(this, R.string.sign_in_failed, Toast.LENGTH_LONG).show()

    private fun openExternal(uri: Uri) {
        try { startActivity(Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
        catch (_: ActivityNotFoundException) { }
    }

    private inner class SiteClient : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val uri = request.url
            if (uri.scheme != "https" && uri.scheme != "http") { openExternal(uri); return true }
            if (!request.isForMainFrame || uri.host == siteHost) return false
            if (uri.host == "accounts.google.com") { startGoogleSignIn(); return true }
            return false
        }
        override fun onPageStarted(view: WebView, url: String?, favicon: Bitmap?) {
            PushBridge.trusted = url != null && Uri.parse(url).let { it.scheme == "https" && it.host == siteHost }
        }
    }

    private inner class SiteChrome : WebChromeClient() {
        override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
            fileCallback?.onReceiveValue(null); fileCallback = callback
            return try { filePicker.launch(params.createIntent()); true }
            catch (_: ActivityNotFoundException) { fileCallback = null; callback.onReceiveValue(null); false }
        }
        override fun onCreateWindow(view: WebView, isDialog: Boolean, isUserGesture: Boolean, resultMsg: Message): Boolean {
            val probe = WebView(view.context)
            probe.webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(v: WebView, request: WebResourceRequest): Boolean {
                    openExternal(request.url); v.destroy(); return true
                }
            }
            (resultMsg.obj as WebView.WebViewTransport).webView = probe
            resultMsg.sendToTarget(); return true
        }
    }

    private companion object { const val TAG = "ModeraAz" }
}
