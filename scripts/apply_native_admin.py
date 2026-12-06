from pathlib import Path
b=Path("extracted/az_model_spotlight_android/app/src/main/java/az/azmodelspotlight/app")
p=b/"Api.kt"; s=p.read_text()
if "suspend fun adminData(" not in s:
 m='    suspend fun currentUser(context: Context): AuthUser = withContext(Dispatchers.IO) {'
 c='''    private fun adminHttp(context: Context, path: String, method: String = "GET", body: String? = null): String {
        val access = token(context) ?: error("Sessiya bitib. Yenidən daxil olun.")
        val req = Request.Builder().url("https://az-model-spotlight.lovable.app" + path).header("Authorization", "Bearer $access").header("Accept", "application/json")
        if (method == "POST") req.post((body ?: "{}").toRequestBody(jsonType)) else req.get()
        http.newCall(req.build()).execute().use { r ->
            val raw = r.body?.string().orEmpty()
            if (!r.isSuccessful) error(if (r.code == 401) "Admin girişi tələb olunur" else if (r.code == 403) "Admin icazəsi yoxdur" else "Admin server xətası (${r.code})")
            return raw
        }
    }
    suspend fun adminData(context: Context, resource: String): JsonElement = withContext(Dispatchers.IO) {
        com.google.gson.JsonParser.parseString(adminHttp(context, "/api/public/android/admin/data?resource=${enc(resource)}"))
    }
    suspend fun adminAction(context: Context, action: String, params: Map<String, Any?>): JsonElement = withContext(Dispatchers.IO) {
        com.google.gson.JsonParser.parseString(adminHttp(context, "/api/public/android/admin/action", "POST", gson.toJson(mapOf("action" to action, "params" to params))))
    }
'''
 s=s.replace(m,c+m); p.write_text(s)
p=b/"Models.kt"; s=p.read_text().replace("    val is_vip: Boolean? = false,","    val is_vip: Boolean? = false,\n    val is_featured: Boolean? = false,\n    val vip_rank: Int? = null,"); p.write_text(s)
p=b/"Api.kt"; s=p.read_text().replace("like_count,is_vip,is_verified,specialties","like_count,is_vip,is_featured,vip_rank,is_verified,specialties"); p.write_text(s)
p=b/"MainActivity.kt"; s=p.read_text()
s=s.replace('    var showLogin by remember { mutableStateOf(false) }','''    var showLogin by remember { mutableStateOf(false) }
    var showAdmin by remember { mutableStateOf(false) }
    var isAdmin by remember { mutableStateOf(false) }
    var adminResource by remember { mutableStateOf("dashboard") }
    var adminPayload by remember { mutableStateOf<JsonElement?>(null) }
    var adminLoading by remember { mutableStateOf(false) }
    var adminError by remember { mutableStateOf<String?>(null) }''')
s=s.replace('''            runCatching { Api.currentUser(context) }.onSuccess { userEmail = it.email }
        }''','''            runCatching { Api.currentUser(context) }.onSuccess { userEmail = it.email }
            isAdmin = runCatching { Api.adminData(context, "dashboard"); true }.getOrDefault(false)
        }''',1)
s=s.replace('BackHandler(enabled = selected != null || showLogin || activeConversation != null)', 'BackHandler(enabled = selected != null || showLogin || showAdmin || activeConversation != null)')
s=s.replace('            activeConversation != null -> activeConversation = null','            activeConversation != null -> activeConversation = null\n            showAdmin -> showAdmin = false',1)
s=s.replace('selected == null && !showLogin && activeConversation == null','selected == null && !showLogin && !showAdmin && activeConversation == null')
s=s.replace('''                    else -> when (tab) {''','''                    showAdmin -> AdminScreen(adminResource, adminPayload, adminLoading, adminError, { showAdmin = false }, { key ->
                        adminResource=key; adminLoading=true; adminError=null
                        scope.launch { runCatching { Api.adminData(context,key) }.onSuccess { adminPayload=it }.onFailure { adminError=it.message }; adminLoading=false }
                    }, { id, featured -> scope.launch {
                        runCatching { Api.adminAction(context,"admin_set_model_flags",mapOf("_model" to id,"_verified" to true,"_featured" to featured,"_guardian_verified" to true,"_published" to true,"_notes" to "Android admin")) }
                            .onSuccess { notice="Model yeniləndi"; runCatching { adminPayload=Api.adminData(context,"models") } }
                            .onFailure { notice=it.message }
                    } }, { action, params -> scope.launch {
                        runCatching { Api.adminAction(context, action, params) }
                            .onSuccess { notice = "Admin əməliyyatı tamamlandı"; runCatching { adminPayload = Api.adminData(context, adminResource) } }
                            .onFailure { notice = it.message }
                    } })
                    else -> when (tab) {''',1)
s=s.replace('''Tab.ACCOUNT -> AccountScreen(signedIn, userEmail, notifications, onLogin = { showLogin = true }, onLogout = { Api.clearSession(context); signedIn = false; userEmail = null }, onRefresh = { refreshPrivate() })''','''Tab.ACCOUNT -> AccountScreen(signedIn, userEmail, notifications, isAdmin, onAdmin = {
                            showAdmin=true; adminResource="dashboard"; adminLoading=true
                            scope.launch { runCatching { Api.adminData(context,"dashboard") }.onSuccess { adminPayload=it }.onFailure { adminError=it.message }; adminLoading=false }
                        }, onLogin = { showLogin = true }, onLogout = { Api.clearSession(context); signedIn = false; isAdmin=false; userEmail = null }, onRefresh = { refreshPrivate() })''')
s=s.replace('''    signedIn: Boolean, userEmail: String?, notifications: List<Map<String, Any?>>,
    onLogin: () -> Unit, onLogout: () -> Unit, onRefresh: () -> Unit''','''    signedIn: Boolean, userEmail: String?, notifications: List<Map<String, Any?>>, isAdmin: Boolean,
    onAdmin: () -> Unit, onLogin: () -> Unit, onLogout: () -> Unit, onRefresh: () -> Unit''')
s=s.replace('''            OutlinedButton(onClick = onRefresh, modifier = Modifier.fillMaxWidth()) { Text("Məlumatları yenilə") }
        }''','''            OutlinedButton(onClick = onRefresh, modifier = Modifier.fillMaxWidth()) { Text("Məlumatları yenilə") }
            if (isAdmin) Button(onClick=onAdmin,modifier=Modifier.fillMaxWidth(),colors=ButtonDefaults.buttonColors(containerColor=Gold,contentColor=Ink)) { Icon(Icons.Default.AdminPanelSettings,null); Spacer(Modifier.width(8.dp)); Text("ADMIN PANEL") }
        }''',1)
old='''                Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) { listOf("Hamısı" to null,"Qadın" to "female","Kişi" to "male","Uşaq" to "child").forEach { (label,value)->FilterChip(selected=category==value,onClick={onCategory(value)},label={Text(label,fontSize=11.sp)}) } }
                if(loading) LinearProgressIndicator'''
new='''                Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) { listOf("Hamısı" to null,"Qadın" to "female","Kişi" to "male","Uşaq" to "child").forEach { (label,value)->FilterChip(selected=category==value,onClick={onCategory(value)},label={Text(label,fontSize=11.sp)}) } }
                val vip=models.filter { it.is_vip==true }.take(8)
                val featured=models.filter { it.is_featured==true }.take(8)
                if(vip.isNotEmpty()) { Text("VIP MODELLƏR",color=Gold,fontSize=11.sp,fontWeight=FontWeight.Bold); Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),horizontalArrangement=Arrangement.spacedBy(8.dp)){vip.forEach{MiniModelCard(it,"VIP",onSelect)}} }
                if(featured.isNotEmpty()) { Text("SEÇİLMİŞ MODELLƏR",color=Gold,fontSize=11.sp,fontWeight=FontWeight.Bold); Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),horizontalArrangement=Arrangement.spacedBy(8.dp)){featured.forEach{MiniModelCard(it,"SEÇİLMİŞ",onSelect)}} }
                if(loading) LinearProgressIndicator'''
s=s.replace(old,new)
marker='@Composable\nprivate fun ModelCard('
mini='''@Composable
private fun MiniModelCard(model: Model,label: String,onClick:(Model)->Unit) {
    var photo by remember(model.cover_path){mutableStateOf<String?>(null)}
    LaunchedEffect(model.cover_path){photo=model.cover_path?.let{runCatching{Api.signedPhoto(it)}.getOrNull()}}
    Column(Modifier.width(118.dp).clip(RoundedCornerShape(12.dp)).background(Color.White).clickable{onClick(model)}) {
        Box { AsyncImage(photo,model.stage_name,Modifier.fillMaxWidth().height(132.dp),contentScale=ContentScale.Crop); Tag(label,Gold,Ink) }
        Text(model.stage_name?:"Model",Modifier.padding(8.dp),fontSize=12.sp,fontWeight=FontWeight.SemiBold,maxLines=1)
    }
}
'''
s=s.replace(marker,mini+marker)
marker='@Composable\nprivate fun EmptyState('
admin='''@Composable
private fun AdminScreen(resource:String,payload:JsonElement?,loading:Boolean,error:String?,onBack:()->Unit,onLoad:(String)->Unit,onFeature:(String,Boolean)->Unit,onAction:(String,Map<String,Any?>)->Unit) {
    val sections=listOf("dashboard" to "İdarə paneli","models" to "Modellər","vips" to "VIP","users" to "İstifadəçilər","roles" to "Rollar","content_reports" to "Şikayətlər","message_reports" to "Mesaj şikayətləri","comments" to "Şərhlər","categories" to "Kateqoriyalar","settings" to "Parametrlər","audit_logs" to "Jurnal","messaging" to "Mesajlaşma")
    val root=payload?.asJsonObject
    val rows=root?.getAsJsonArray("items")?.mapNotNull{it.takeIf{x->x.isJsonObject}?.asJsonObject}
    LazyColumn(Modifier.fillMaxSize(),contentPadding=PaddingValues(14.dp),verticalArrangement=Arrangement.spacedBy(10.dp)) {
        item { Row(verticalAlignment=Alignment.CenterVertically){IconButton(onClick=onBack){Icon(Icons.Default.ArrowBack,null)}; Column{Text("ADMIN PANEL",fontWeight=FontWeight.Black,fontSize=20.sp);Text("Qorunan idarəetmə",color=Muted,fontSize=11.sp)}} }
        item { androidx.compose.foundation.lazy.LazyRow(horizontalArrangement=Arrangement.spacedBy(7.dp)){items(sections){(key,label)->FilterChip(selected=resource==key,onClick={onLoad(key)},label={Text(label,fontSize=11.sp)})}} }
        if(loading)item{LinearProgressIndicator(Modifier.fillMaxWidth(),color=Gold)}
        error?.let{item{Text(it,color=MaterialTheme.colorScheme.error)}}
        if(resource=="dashboard"||resource=="messaging") item{Surface(color=Color.White,shape=RoundedCornerShape(12.dp)){Column(Modifier.fillMaxWidth().padding(14.dp)){Text("Göstəricilər",fontWeight=FontWeight.Bold);Text(root?.get("data")?.toString()?: "Məlumat yüklənir",color=Muted,fontSize=12.sp)}}}
        if(!rows.isNullOrEmpty()) items(rows){row->
            val id=row.get("id")?.asString?:row.get("model_id")?.asString?:row.get("user_id")?.asString?:""
            val name=row.get("stage_name")?.asString?:row.get("display_name")?.asString?:row.get("key")?.asString?:id
            val detail=listOf("status","category","city","role").mapNotNull{k->row.get(k)?.takeIf{!it.isJsonNull}?.let{"$k: ${it.asString}"}}.joinToString(" · ")
            Surface(color=Color.White,shape=RoundedCornerShape(12.dp)){Column(Modifier.fillMaxWidth().padding(12.dp),verticalArrangement=Arrangement.spacedBy(5.dp)){
                Text(name.ifBlank{"Qeyd"},fontWeight=FontWeight.SemiBold);if(detail.isNotBlank())Text(detail,color=Muted,fontSize=11.sp)
                if(id.isNotBlank()) when(resource) {
                    "models" -> {
                        val f=row.get("is_featured")?.asBoolean?:false
                        Row(horizontalArrangement=Arrangement.spacedBy(5.dp)) {
                            OutlinedButton(onClick={onAction("admin_set_model_status",mapOf("_model" to id,"_status" to "approved","_publish" to true))}) { Text("Təsdiqlə",fontSize=10.sp) }
                            OutlinedButton(onClick={onAction("admin_set_model_status",mapOf("_model" to id,"_status" to "rejected","_feedback" to "Admin tərəfindən rədd edildi"))}) { Text("Rədd et",fontSize=10.sp) }
                            OutlinedButton(onClick={onFeature(id,!f)}) { Text(if(f)"Seçilmişdən çıxar" else "Seçilmiş et",fontSize=10.sp) }
                        }
                    }
                    "vips" -> OutlinedButton(onClick={onAction("admin_update_vip",mapOf("_vip" to id,"_remove" to true))}) { Text("VIP-i ləğv et") }
                    "users" -> {
                        val suspended=row.get("status")?.asString=="suspended"
                        OutlinedButton(onClick={onAction("admin_set_user_status",mapOf("_user" to id,"_status" to if(suspended) "active" else "suspended","_reason" to "Android admin panel"))}) { Text(if(suspended)"Aktiv et" else "Dayandır") }
                    }
                    "roles" -> {
                        val role=row.get("role")?.asString?: "user"
                        if(role!="admin") OutlinedButton(onClick={onAction("admin_set_role",mapOf("_user" to id,"_role" to "moderator","_grant" to (role!="moderator")))}) { Text(if(role=="moderator")"Moderatorluğu ləğv et" else "Moderator et") }
                    }
                    "comments" -> Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                        OutlinedButton(onClick={onAction("admin_moderate_comment",mapOf("_comment" to id,"_status" to "approved"))}) { Text("Təsdiqlə") }
                        OutlinedButton(onClick={onAction("admin_moderate_comment",mapOf("_comment" to id,"_status" to "rejected"))}) { Text("Rədd et") }
                    }
                    "content_reports" -> Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                        OutlinedButton(onClick={onAction("admin_resolve_report",mapOf("_report" to id,"_status" to "resolved"))}) { Text("Həll et") }
                        OutlinedButton(onClick={onAction("admin_resolve_report",mapOf("_report" to id,"_status" to "dismissed"))}) { Text("Bağla") }
                    }
                    "message_reports" -> Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                        OutlinedButton(onClick={onAction("admin_resolve_message_report",mapOf("_report" to id,"_status" to "resolved","_action" to "warn","_note" to "Admin xəbərdarlığı"))}) { Text("Xəbərdarlıq et") }
                        OutlinedButton(onClick={onAction("admin_resolve_message_report",mapOf("_report" to id,"_status" to "dismissed","_action" to "none","_note" to "Şikayət təsdiqlənmədi"))}) { Text("Bağla") }
                    }
                }
            }}
        }
        if(!loading&&error==null&&(rows==null||rows.isEmpty())&&resource!="dashboard"&&resource!="messaging")item{Text("Bu bölmədə məlumat yoxdur",color=Muted)}
        item{OutlinedButton(onClick={onLoad(resource)},modifier=Modifier.fillMaxWidth()){Text("Yenilə")}}
    }
}
'''
s=s.replace(marker,admin+marker)
p.write_text(s)


# Resolve the website's configured hero image from the shared public settings.
p=b/"MainActivity.kt"; s=p.read_text()
s=s.replace('    var siteSettings by remember { mutableStateOf<Map<String, JsonElement>>(emptyMap()) }','    var siteSettings by remember { mutableStateOf<Map<String, JsonElement>>(emptyMap()) }\n    var heroImageUrl by remember { mutableStateOf<String?>(null) }')
s=s.replace('''            runCatching { Api.siteSettings() }.onSuccess { siteSettings = it }''','''            runCatching { Api.siteSettings() }.onSuccess { settings ->
                siteSettings = settings
                val hero = settings["hero"]?.takeIf { it.isJsonObject }?.asJsonObject
                val raw = listOf("image_url", "image", "background_image", "image_path").firstNotNullOfOrNull { k -> hero?.get(k)?.takeIf { it.isJsonPrimitive }?.asString?.takeIf { it.isNotBlank() } }
                heroImageUrl = raw?.let { v -> if (v.startsWith("http")) v else runCatching { Api.signedPhoto(v) }.getOrNull() }
            }''')
s=s.replace('heroTitle, heroSubtitle,','heroTitle, heroSubtitle, heroImageUrl,')
s=s.replace('heroTitle: String, heroSubtitle: String, onSelect: (Model) -> Unit','heroTitle: String, heroSubtitle: String, heroImageUrl: String?, onSelect: (Model) -> Unit')
s=s.replace('                Text(heroTitle,fontSize=25.sp,lineHeight=30.sp,fontWeight=FontWeight.Bold)','                if (heroImageUrl != null) AsyncImage(heroImageUrl,null,Modifier.fillMaxWidth().height(155.dp).clip(RoundedCornerShape(16.dp)),contentScale=ContentScale.Crop)\n                Text(heroTitle,fontSize=25.sp,lineHeight=30.sp,fontWeight=FontWeight.Bold)')
s=s.replace('                    maintenance -> EmptyState(', '                    maintenance && !isAdmin -> EmptyState(')
p.write_text(s)
