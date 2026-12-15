package az.com.azmodelspotlight

import java.security.MessageDigest
import java.security.SecureRandom
import java.util.Base64

object Routes {
    fun safeRoute(route: String?): String =
        if (route != null && route.startsWith("/") && !route.startsWith("//") && !route.contains('\\') &&
            route.length <= 300 && route.none { it.code < 0x20 }) route else "/"
    private val encoder = Base64.getUrlEncoder().withoutPadding()
    fun randomUrlSafe(bytes: Int = 48): String = encoder.encodeToString(ByteArray(bytes).also { SecureRandom().nextBytes(it) })
    fun challenge(verifier: String): String = encoder.encodeToString(MessageDigest.getInstance("SHA-256").digest(verifier.toByteArray(Charsets.US_ASCII)))
}
