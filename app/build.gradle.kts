plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.google.gms.google-services")
}
android {
    namespace = "az.com.azmodelspotlight"
    compileSdk = 35
    defaultConfig {
        applicationId = "az.com.azmodelspotlight"
        minSdk = 26
        targetSdk = 34
        versionCode = 4
        versionName = "1.2.0"
        buildConfigField("String", "SITE_URL", "\"https://az-model-spotlight.lovable.app\"")
    }
    signingConfigs {
        create("release") {
            val storePath = System.getenv("MODERA_KEYSTORE_PATH")
            if (!storePath.isNullOrBlank()) {
                storeFile = file(storePath)
                storePassword = System.getenv("MODERA_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("MODERA_KEY_ALIAS")
                keyPassword = System.getenv("MODERA_KEY_PASSWORD")
            }
        }
    }
    buildFeatures { buildConfig = true }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation(platform("com.google.firebase:firebase-bom:33.7.0"))
    implementation("com.google.firebase:firebase-messaging")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.browser:browser:1.8.0")
    implementation("androidx.appcompat:appcompat:1.7.0")
}
