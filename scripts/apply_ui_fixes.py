from pathlib import Path
p=Path("extracted/az_model_spotlight_android/app/src/main/java/az/azmodelspotlight/app/MainActivity.kt")
s=p.read_text()
s=s.replace("import androidx.compose.foundation.lazy.items\n","import androidx.compose.foundation.lazy.items\nimport androidx.compose.foundation.lazy.grid.GridCells\nimport androidx.compose.foundation.lazy.grid.LazyVerticalGrid\nimport androidx.compose.foundation.lazy.grid.items as gridItems\nimport androidx.compose.ui.window.Dialog\nimport androidx.compose.ui.window.DialogProperties\n")
start=s.index("@Composable\nprivate fun DiscoverScreen(")
end=s.index("@Composable\nprivate fun Tag(",start)
replacement=r'''@Composable
private fun DiscoverScreen(
    models: List<Model>, category: String?, onCategory: (String?) -> Unit,
    query: String, onQuery: (String) -> Unit, loading: Boolean, error: String?,
    heroTitle: String, heroSubtitle: String, onSelect: (Model) -> Unit
) {
    val filtered=models.filter { val q=query.trim().lowercase(); q.isBlank() || listOfNotNull(it.stage_name,it.city,it.bio,it.specialties?.joinToString()).any { v -> v.lowercase().contains(q) } }
    LazyVerticalGrid(columns=GridCells.Fixed(2),modifier=Modifier.fillMaxSize(),contentPadding=PaddingValues(horizontal=10.dp,vertical=8.dp),horizontalArrangement=Arrangement.spacedBy(10.dp),verticalArrangement=Arrangement.spacedBy(12.dp)) {
        item(span={ androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
            Column(Modifier.padding(horizontal=5.dp),verticalArrangement=Arrangement.spacedBy(10.dp)) {
                Text(heroTitle,fontSize=25.sp,lineHeight=30.sp,fontWeight=FontWeight.Bold)
                Text(heroSubtitle,color=Muted,fontSize=13.sp)
                OutlinedTextField(value=query,onValueChange=onQuery,modifier=Modifier.fillMaxWidth(),placeholder={Text("Model, şəhər və ya ixtisas axtar...")},leadingIcon={Icon(Icons.Default.Search,null)},singleLine=true,shape=RoundedCornerShape(14.dp),colors=OutlinedTextFieldDefaults.colors(unfocusedBorderColor=Color(0xFFE4E0D7)))
                Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) { listOf("Hamısı" to null,"Qadın" to "female","Kişi" to "male","Uşaq" to "child").forEach { (label,value)->FilterChip(selected=category==value,onClick={onCategory(value)},label={Text(label,fontSize=11.sp)}) } }
                if(loading) LinearProgressIndicator(Modifier.fillMaxWidth(),color=Gold)
                error?.let { Text(it,color=MaterialTheme.colorScheme.error) }
            }
        }
        if(filtered.isEmpty()&&!loading&&error==null) item(span={androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan)}) { EmptyState("Hələ model tapılmadı","Axtarış filtrini dəyişin və yenidən yoxlayın") }
        gridItems(filtered,key={it.id?:it.slug.orEmpty()}) { model->ModelCard(model){onSelect(model)} }
    }
}
@Composable
private fun ModelCard(model: Model,onClick:()->Unit) {
    var coverUrl by remember(model.cover_path){mutableStateOf<String?>(null)}
    LaunchedEffect(model.cover_path){coverUrl=model.cover_path?.let{runCatching{Api.signedPhoto(it)}.getOrNull()}}
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Color.White).clickable(onClick=onClick)) {
        Box {
            AsyncImage(coverUrl,model.stage_name,Modifier.fillMaxWidth().height(220.dp),contentScale=ContentScale.Crop)
            Row(Modifier.fillMaxWidth().padding(7.dp),horizontalArrangement=Arrangement.SpaceBetween){if(model.is_vip==true)Tag("VIP",Gold,Ink);if(model.is_verified==true)Tag("✓",Color.White,Ink)}
        }
        Column(Modifier.fillMaxWidth().padding(10.dp),verticalArrangement=Arrangement.spacedBy(4.dp)){
            Text(model.stage_name?:"Model",fontWeight=FontWeight.SemiBold,fontSize=15.sp,maxLines=1)
            Text(listOfNotNull(model.city,model.age_label).joinToString(" · "),color=Muted,fontSize=11.sp,maxLines=1)
            Row(verticalAlignment=Alignment.CenterVertically){Icon(Icons.Default.Favorite,null,tint=Gold,modifier=Modifier.size(13.dp));Text(" ${model.like_count?:0}",fontSize=11.sp,color=Muted)}
        }
    }
}
'''
s=s[:start]+replacement+s[end:]
# Keep the reusable vertical list for the Saved tab; only Discover uses the 2-column grid.
list_helper = """@Composable
private fun ModelList(models: List<Model>, onSelect: (Model) -> Unit) {
    LazyColumn(contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        items(models, key = { it.id ?: it.slug.orEmpty() }) { model -> ModelCard(model) { onSelect(model) } }
    }
}
"""
tag_marker = "@Composable" + chr(10) + "private fun Tag("
if "private fun ModelList(" not in s:
    s = s.replace(tag_marker, list_helper + chr(10) + tag_marker, 1)

s=s.replace('    var comment by remember { mutableStateOf("") }\n    LazyColumn(Modifier.fillMaxSize()) {','''    var comment by remember { mutableStateOf("") }
    var fullPhoto by remember { mutableStateOf<String?>(null) }
    if(fullPhoto!=null) Dialog(onDismissRequest={fullPhoto=null},properties=DialogProperties(usePlatformDefaultWidth=false)) {
        Box(Modifier.fillMaxSize().background(Color.Black).clickable{fullPhoto=null},contentAlignment=Alignment.Center) {
            AsyncImage(fullPhoto,null,Modifier.fillMaxWidth().fillMaxHeight(),contentScale=ContentScale.Fit)
            IconButton(onClick={fullPhoto=null},modifier=Modifier.align(Alignment.TopEnd).padding(12.dp)){Icon(Icons.Default.Close,"Bağla",tint=Color.White)}
        }
    }
    LazyColumn(Modifier.fillMaxSize()) {''')
s=s.replace('''        if (photos.isNotEmpty()) items(photos) { url ->
            AsyncImage(url, null, Modifier.fillMaxWidth().height(410.dp), contentScale = ContentScale.Crop)
        } else item {''','''        if(photos.isNotEmpty()) item {
            Column(Modifier.fillMaxWidth().padding(horizontal=10.dp)) {
                photos.chunked(2).forEach { pair ->
                    Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                        pair.forEach { url->AsyncImage(url,null,Modifier.weight(1f).height(230.dp).clip(RoundedCornerShape(10.dp)).clickable{fullPhoto=url},contentScale=ContentScale.Crop) }
                        if(pair.size==1) Spacer(Modifier.weight(1f))
                    }
                    Spacer(Modifier.height(8.dp))
                }
            }
        } else item {''')
s=s.replace('AsyncImage(url, null, Modifier.fillMaxWidth().height(410.dp), contentScale = ContentScale.Crop)','AsyncImage(url,null,Modifier.fillMaxWidth().height(410.dp).clickable{url?.let{fullPhoto=it}},contentScale=ContentScale.Crop)')

# Fix registration affordance: always tappable, validate after tap with visible feedback.
s=s.replace('OutlinedButton(onClick = onSignup, modifier = Modifier.fillMaxWidth(), enabled = email.contains("@") && password.length >= 6) { Text("Qeydiyyatdan keç") }',
'''OutlinedButton(onClick = onSignup, modifier = Modifier.fillMaxWidth()) { Text("Qeydiyyatdan keç") }''')
# Full-screen image viewer with horizontal swipe between all photos.
s=s.replace('import androidx.compose.foundation.lazy.grid.items as gridItems',
'''import androidx.compose.foundation.lazy.grid.items as gridItems
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState''')
s=s.replace('var fullPhoto by remember { mutableStateOf<String?>(null) }',
'''var fullPhoto by remember { mutableStateOf<String?>(null) }
    var fullPhotoIndex by remember { mutableIntStateOf(0) }''')
s=s.replace('''if(fullPhoto!=null) Dialog(onDismissRequest={fullPhoto=null},properties=DialogProperties(usePlatformDefaultWidth=false)) {
        Box(Modifier.fillMaxSize().background(Color.Black).clickable{fullPhoto=null},contentAlignment=Alignment.Center) {
            AsyncImage(fullPhoto,null,Modifier.fillMaxWidth().fillMaxHeight(),contentScale=ContentScale.Fit)
            IconButton(onClick={fullPhoto=null},modifier=Modifier.align(Alignment.TopEnd).padding(12.dp)){Icon(Icons.Default.Close,"Bağla",tint=Color.White)}
        }
    }''','''if(fullPhoto!=null) Dialog(onDismissRequest={fullPhoto=null},properties=DialogProperties(usePlatformDefaultWidth=false)) {
        val pagerState = rememberPagerState(initialPage=fullPhotoIndex,pageCount={photos.size.coerceAtLeast(1)})
        LaunchedEffect(pagerState.currentPage) { fullPhotoIndex=pagerState.currentPage; fullPhoto=photos.getOrNull(pagerState.currentPage) }
        Box(Modifier.fillMaxSize().background(Color.Black),contentAlignment=Alignment.Center) {
            HorizontalPager(state=pagerState,modifier=Modifier.fillMaxSize()) { page ->
                AsyncImage(photos.getOrNull(page),null,Modifier.fillMaxSize(),contentScale=ContentScale.Fit)
            }
            Text("${pagerState.currentPage+1} / ${photos.size}",Modifier.align(Alignment.BottomCenter).padding(22.dp),color=Color.White)
            IconButton(onClick={fullPhoto=null},modifier=Modifier.align(Alignment.TopEnd).padding(12.dp)){Icon(Icons.Default.Close,"Bağla",tint=Color.White)}
        }
    }''')
s=s.replace('clickable{fullPhoto=url}', 'clickable{fullPhotoIndex=photos.indexOf(url).coerceAtLeast(0);fullPhoto=url}')
s=s.replace('clickable{url?.let{fullPhoto=it}}','clickable{url?.let{fullPhotoIndex=0;fullPhoto=it}}')


# Android 13+ notification runtime permission and notification channel.
s=s.replace('import androidx.activity.compose.BackHandler','''import androidx.activity.compose.BackHandler
import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat''')
s=s.replace('''        window.statusBarColor = android.graphics.Color.rgb(247,245,240)''','''        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = android.app.NotificationChannel("azms_updates", "AZ Model Spotlight", android.app.NotificationManager.IMPORTANCE_DEFAULT)
            getSystemService(android.app.NotificationManager::class.java).createNotificationChannel(channel)
        }
        window.statusBarColor = android.graphics.Color.rgb(247,245,240)''')
old='''IconButton(onClick = { scope.launch { runCatching { Api.notifications(context) }.onSuccess { notifications = it }; tab = Tab.ACCOUNT } }) {'''
new='''IconButton(onClick = {
                            if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                                (context as? Activity)?.let { ActivityCompat.requestPermissions(it, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 701) }
                            } else {
                                scope.launch { if (signedIn) runCatching { Api.notifications(context) }.onSuccess { notifications = it }; tab = Tab.ACCOUNT }
                            }
                        }) {'''
s=s.replace(old,new)

manifest = p.parents[2] / "AndroidManifest.xml"
if manifest.exists():
    ms = manifest.read_text()
    if 'android.permission.POST_NOTIFICATIONS' not in ms:
        ms = ms.replace('<uses-permission android:name="android.permission.INTERNET" />',
                        '<uses-permission android:name="android.permission.INTERNET" />\\n    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />')
        manifest.write_text(ms)

p.write_text(s)

p.write_text(s)


# Release fixes: patch the actual Android manifest (the earlier parents[2] path was incorrect).
root = Path("extracted/az_model_spotlight_android/app/src/main")
manifest = root / "AndroidManifest.xml"
ms = manifest.read_text()
if "android.permission.POST_NOTIFICATIONS" not in ms:
    ms = ms.replace(
        '<uses-permission android:name="android.permission.INTERNET" />',
        '<uses-permission android:name="android.permission.INTERNET" />\\n    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />'
    )
if 'android:scheme="azmodelspotlight"' not in ms:
    ms = ms.replace("</activity>", '''<intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="azmodelspotlight" android:host="auth" android:path="/callback" />
            </intent-filter>
        </activity>''')
ms = ms.replace('\\\\n', '\\n')
manifest.write_text(ms)

# Do not hide registration behind a stale/incorrect client-side setting.
s = p.read_text()
s = s.replace('''            if (registrationOpen) OutlinedButton(onClick = onSignup, modifier = Modifier.fillMaxWidth()) { Text("Qeydiyyatdan keç") }
            else Text("Yeni qeydiyyat müvəqqəti bağlıdır", color = Muted, fontSize = 12.sp)''',
'''            OutlinedButton(onClick = onSignup, modifier = Modifier.fillMaxWidth()) { Text("Qeydiyyatdan keç") }
            OutlinedButton(onClick = onGoogle, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Default.AccountCircle, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Google ilə daxil ol")
            }''')
s = s.replace('''                            if (!registrationOpen) { notice = "Yeni qeydiyyat müvəqqəti bağlıdır"; return@LoginScreen }
                            scope.launch { runCatching { Api.signUp(email.trim(), password) }''',
'''                            if (!email.contains("@") || password.length < 6) { notice = "Düzgün e-poçt və ən azı 6 simvolluq şifrə daxil edin"; return@LoginScreen }
                            scope.launch { runCatching { Api.signUp(email.trim(), password) }''')
p.write_text(s)

# Google OAuth app-side flow. Supabase Google provider and redirect allow-list must be enabled in project settings.
api = root / "java/az/azmodelspotlight/app/Api.kt"
a = api.read_text()
if "fun googleOAuthUrl()" not in a:
    a = a.replace('    suspend fun signIn(context: Context, email: String, password: String)', '''    fun googleOAuthUrl(): String = BuildConfig.SUPABASE_URL.trimEnd('/') + "/auth/v1/authorize?provider=google&redirect_to=" + URLEncoder.encode("azmodelspotlight://auth/callback", "UTF-8")

    fun saveOAuthTokens(context: Context, accessToken: String, refreshToken: String?) {
        prefs(context).edit().putString("access_token", accessToken).putString("refresh_token", refreshToken).apply()
    }

    suspend fun signIn(context: Context, email: String, password: String)''')
    api.write_text(a)

s = p.read_text()
s = s.replace('''        super.onCreate(savedInstanceState)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {''', '''        super.onCreate(savedInstanceState)
        intent?.data?.let { uri ->
            if (uri.scheme == "azmodelspotlight" && uri.host == "auth") {
                val params = uri.fragment.orEmpty().split('&').mapNotNull { part ->
                    val pair = part.split('=', limit = 2)
                    if (pair.size == 2) pair[0] to Uri.decode(pair[1]) else null
                }.toMap()
                params["access_token"]?.takeIf { it.isNotBlank() }?.let {
                    Api.saveOAuthTokens(this, it, params["refresh_token"])
                }
            }
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {''')
s = s.replace('''                        onBack = { showLogin = false },
                        onLogin = {''', '''                        onBack = { showLogin = false },
                        onGoogle = { runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(Api.googleOAuthUrl()))) }.onFailure { notice = "Google girişi açıla bilmədi: ${it.message}" } },
                        onLogin = {''')
s = s.replace('''    registrationOpen: Boolean = true
) {''', '''    registrationOpen: Boolean = true, onGoogle: () -> Unit = {}
) {''')
s = s.replace('''            if (registrationOpen) OutlinedButton(onClick = onSignup, modifier = Modifier.fillMaxWidth()) { Text("Qeydiyyatdan keç") }
            else Text("Yeni qeydiyyat müvəqqəti bağlıdır", color = Muted, fontSize = 12.sp)''', '''            OutlinedButton(onClick = onSignup, modifier = Modifier.fillMaxWidth()) { Text("Qeydiyyatdan keç") }
            OutlinedButton(onClick = onGoogle, modifier = Modifier.fillMaxWidth()) { Icon(Icons.Default.AccountCircle, null); Spacer(Modifier.width(8.dp)); Text("Google ilə daxil ol") }''')
p.write_text(s)

# Normalize XML whitespace inserted by older patch iterations.
ms = manifest.read_text().replace(chr(92) + "n", chr(10))
manifest.write_text(ms)

# Use Supabase PKCE for native Google OAuth instead of assuming an implicit token fragment.
api = root / "java/az/azmodelspotlight/app/Api.kt"
a = api.read_text()
a = a.replace("import java.net.URLEncoder", "import java.net.URLEncoder\nimport android.net.Uri")
a = a.replace('''    fun googleOAuthUrl(): String = BuildConfig.SUPABASE_URL.trimEnd('/') + "/auth/v1/authorize?provider=google&redirect_to=" + URLEncoder.encode("azmodelspotlight://auth/callback", "UTF-8")''', '''    fun googleOAuthUrl(context: Context): String {
        val bytes = ByteArray(32).also { java.security.SecureRandom().nextBytes(it) }
        val verifier = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(bytes)
        prefs(context).edit().putString("pkce_verifier", verifier).apply()
        val digest = java.security.MessageDigest.getInstance("SHA-256").digest(verifier.toByteArray(Charsets.US_ASCII))
        val challenge = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(digest)
        return BuildConfig.SUPABASE_URL.trimEnd('/') + "/auth/v1/authorize?provider=google&redirect_to=" + URLEncoder.encode("azmodelspotlight://auth/callback", "UTF-8") + "&code_challenge=" + challenge + "&code_challenge_method=s256"
    }''')
a = a.replace('''    fun saveOAuthTokens(context: Context, accessToken: String, refreshToken: String?) {
        prefs(context).edit().putString("access_token", accessToken).putString("refresh_token", refreshToken).apply()
    }''', '''    fun completeOAuth(context: Context, uri: Uri) {
        val code = uri.getQueryParameter("code") ?: error(uri.getQueryParameter("error_description") ?: "Google girişindən təsdiq kodu alınmadı")
        val verifier = prefs(context).getString("pkce_verifier", null) ?: error("Təhlükəsiz giriş açarı tapılmadı. Yenidən cəhd edin.")
        val raw = request("/auth/v1/token?grant_type=pkce", method = "POST", body = gson.toJson(mapOf("auth_code" to code, "code_verifier" to verifier)))
        saveSession(context, gson.fromJson(raw, AuthSession::class.java))
        prefs(context).edit().remove("pkce_verifier").apply()
    }''')
api.write_text(a)

s = p.read_text()
s = s.replace('''        intent?.data?.let { uri ->
            if (uri.scheme == "azmodelspotlight" && uri.host == "auth") {
                val params = uri.fragment.orEmpty().split('&').mapNotNull { part ->
                    val pair = part.split('=', limit = 2)
                    if (pair.size == 2) pair[0] to Uri.decode(pair[1]) else null
                }.toMap()
                params["access_token"]?.takeIf { it.isNotBlank() }?.let {
                    Api.saveOAuthTokens(this, it, params["refresh_token"])
                }
            }
        }''', '''        intent?.data?.takeIf { it.scheme == "azmodelspotlight" && it.host == "auth" }?.let { callbackUri ->
            kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.Dispatchers.IO).launch {
                runCatching { Api.completeOAuth(this@MainActivity, callbackUri) }
                    .onSuccess { runOnUiThread { startActivity(Intent(this@MainActivity, MainActivity::class.java)); finish() } }
                    .onFailure { failure -> runOnUiThread { android.widget.Toast.makeText(this@MainActivity, failure.message ?: "Google girişi alınmadı", android.widget.Toast.LENGTH_LONG).show() } }
            }
        }''')
s = s.replace("Api.googleOAuthUrl()", "Api.googleOAuthUrl(context)")
p.write_text(s)

# Ensure the permission is a real XML line break, not literal backslash-n text.
manifest.write_text(manifest.read_text().replace(chr(92) + "n", chr(10)))


# Android Google OAuth: use the Lovable-managed broker and a one-time PKCE handoff.
root = Path("extracted/az_model_spotlight_android/app/src/main")
api = root / "java/az/azmodelspotlight/app/Api.kt"
a = api.read_text()
if "fun googleOAuthUrl(context: Context)" in a:
    start = a.index("    fun googleOAuthUrl(context: Context)")
    end = a.index("    suspend fun signIn(context: Context", start)
    a = a[:start] + r'''
    fun googleOAuthUrl(context: Context): String {
        val bytes = ByteArray(32).also { java.security.SecureRandom().nextBytes(it) }
        val verifier = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(bytes)
        val challenge = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(
            java.security.MessageDigest.getInstance("SHA-256").digest(verifier.toByteArray(Charsets.US_ASCII))
        )
        val state = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(ByteArray(18).also { java.security.SecureRandom().nextBytes(it) })
        prefs(context).edit().putString("android_oauth_verifier", verifier).putString("android_oauth_state", state).apply()
        return "https://az-model-spotlight.lovable.app/android/google?code_challenge=$challenge&code_challenge_method=S256&state=$state"
    }

    fun completeOAuth(context: Context, uri: Uri) {
        val code = uri.getQueryParameter("code") ?: error(uri.getQueryParameter("error_description") ?: "Google girişindən kod alınmadı")
        val state = uri.getQueryParameter("state") ?: error("Google girişinin təhlükəsizlik yoxlaması alınmadı")
        val stored = prefs(context)
        val expectedState = stored.getString("android_oauth_state", null)
        require(expectedState != null && state == expectedState) { "Google girişinin təhlükəsizlik yoxlaması uyğun gəlmədi" }
        val verifier = stored.getString("android_oauth_verifier", null) ?: error("Giriş açarı tapılmadı. Yenidən cəhd edin.")
        val payload = gson.toJson(mapOf("code" to code, "code_verifier" to verifier))
        val req = Request.Builder().url("https://az-model-spotlight.lovable.app/api/public/android/exchange")
            .post(payload.toRequestBody(jsonType)).header("Accept", "application/json").build()
        http.newCall(req).execute().use { response ->
            val raw = response.body?.string().orEmpty()
            if (!response.isSuccessful) error("Google girişi tamamlanmadı (" + response.code + "). Yenidən cəhd edin.")
            saveSession(context, gson.fromJson(raw, AuthSession::class.java))
        }
        stored.edit().remove("android_oauth_verifier").remove("android_oauth_state").apply()
    }

''' + a[end:]
    api.write_text(a)

p = root / "java/az/azmodelspotlight/app/MainActivity.kt"
s = p.read_text()
if "Api.completeOAuth(this@MainActivity, callbackUri)" not in s:
    s = s.replace("        super.onCreate(savedInstanceState)", """        super.onCreate(savedInstanceState)
        intent?.data?.takeIf { it.scheme == "azmodelspotlight" && it.host == "auth" }?.let { callbackUri ->
            kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.Dispatchers.IO).launch {
                runCatching { Api.completeOAuth(this@MainActivity, callbackUri) }
                    .onSuccess { runOnUiThread { startActivity(Intent(this@MainActivity, MainActivity::class.java)); finish() } }
                    .onFailure { e -> runOnUiThread { android.widget.Toast.makeText(this@MainActivity, e.message ?: "Google girişi alınmadı", android.widget.Toast.LENGTH_LONG).show() } }
            }
        }""")
p.write_text(s)
