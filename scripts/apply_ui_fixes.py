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
p.write_text(s)
