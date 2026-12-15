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
    fun saveAuthSession(context: Context, access: String, refresh: String) {
        if (access.isBlank() || refresh.isBlank()) return
        prefs(context).edit().putString("auth_access", access).putString("auth_refresh", refresh).apply()
    }
    fun getStoredAuthSession(context: Context): String {
        val p = prefs(context)
        val access = p.getString("auth_access", null) ?: return ""
        val refresh = p.getString("auth_refresh", null) ?: return ""
        return JSONObject().put("access_token", access).put("refresh_token", refresh).toString()
    }
    fun clearStoredAuthSession(context: Context) {
        prefs(context).edit().remove("auth_access").remove("auth_refresh").apply()
    }
    fun syncAuthStorage(context: Context, raw: String) {
        try {
            val j = JSONObject(raw)
            val access = j.optString("access_token")
            val refresh = j.optString("refresh_token")
            if (access.isNotBlank() && refresh.isNotBlank()) saveAuthSession(context, access, refresh)
            else clearStoredAuthSession(context)
        } catch (_: Exception) { clearStoredAuthSession(context) }
    }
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
