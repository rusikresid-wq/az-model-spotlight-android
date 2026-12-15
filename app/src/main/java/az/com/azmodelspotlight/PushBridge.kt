package az.com.azmodelspotlight

import android.content.Context
import android.webkit.WebView
import org.json.JSONObject
import java.lang.ref.WeakReference
import java.util.UUID

object PushBridge {
    private const val PREFS = "push_bridge"
    private var webView: WeakReference<WebView>? = null
    @Volatile var token: String = ""
    @Volatile var pendingRoute: String = ""
    @Volatile var trusted: Boolean = false
    fun attach(view: WebView) { webView = WeakReference(view) }
    fun prefs(context: Context) = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    fun installId(context: Context): String {
        val p = prefs(context)
        return p.getString("install_id", null) ?: UUID.randomUUID().toString().also { p.edit().putString("install_id", it).apply() }
    }
    fun callSite(method: String, vararg args: String, handled: ((Boolean) -> Unit)? = null) {
        val view = webView?.get() ?: run { handled?.invoke(false); return }
        val list = args.joinToString(",") { JSONObject.quote(it) }
        val script = "(function(){var n=window.AzModelNative;if(n&&typeof n.$method==='function'){n.$method($list);return true}return false})()"
        view.post { if (!trusted) handled?.invoke(false) else view.evaluateJavascript(script) { handled?.invoke(it == "true") } }
    }
    fun deliverToken(value: String) { token = value; callSite("onFcmToken", value) }
    fun deliverPermission(state: String) = callSite("onPermission", state)
    fun deliverRoute(route: String?) {
        val safe = Routes.safeRoute(route)
        val view = webView?.get() ?: run { pendingRoute = safe; return }
        callSite("openRoute", safe) { ok -> if (!ok) view.loadUrl(BuildConfig.SITE_URL + safe) }
    }
}
