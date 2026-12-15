import java.util.Properties
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Release signing (upload key). Credentials never live in the repo. Sources,
// first match wins:
//   1. Env vars ANDROID_KEYSTORE_PATH / ANDROID_KEYSTORE_PASSWORD /
//      ANDROID_KEY_ALIAS / ANDROID_KEY_PASSWORD (used by GitHub Actions)
//   2. keystore.properties in the project root
//   3. ~/.android-keys/abilityfinder/keystore.properties (default on dev PCs)
// A relative storeFile is resolved against the folder of its properties file.
// Without any of these, release builds are left unsigned.
data class ReleaseSigning(
    val storeFile: File,
    val storePassword: String,
    val keyAlias: String,
    val keyPassword: String,
)

fun loadReleaseSigning(): ReleaseSigning? {
    val envPath = System.getenv("ANDROID_KEYSTORE_PATH")
    if (!envPath.isNullOrBlank()) {
        val storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD").orEmpty()
        return ReleaseSigning(
            storeFile = rootProject.file(envPath),
            storePassword = storePassword,
            keyAlias = System.getenv("ANDROID_KEY_ALIAS")?.ifBlank { null } ?: "upload",
            keyPassword = System.getenv("ANDROID_KEY_PASSWORD")?.ifBlank { null } ?: storePassword,
        )
    }
    val propsFile = listOf(
        rootProject.file("keystore.properties"),
        File(System.getProperty("user.home"), ".android-keys/abilityfinder/keystore.properties"),
    ).firstOrNull { it.isFile } ?: return null
    val props = Properties().apply { propsFile.inputStream().use { load(it) } }
    val store = File(props.getProperty("storeFile"))
    return ReleaseSigning(
        storeFile = if (store.isAbsolute) store else File(propsFile.parentFile, store.path),
        storePassword = props.getProperty("storePassword"),
        keyAlias = props.getProperty("keyAlias"),
        keyPassword = props.getProperty("keyPassword"),
    )
}

val releaseSigning = loadReleaseSigning()
if (releaseSigning == null &&
    gradle.startParameter.taskNames.any { it.contains("Release", ignoreCase = true) }
) {
    logger.warn("WARNING: no upload key found - release build will be UNSIGNED (see README).")
}

android {
    namespace = "com.abilityfinder.app"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.abilityfinder.app"
        minSdk = 24
        targetSdk = 36
        versionCode = 3
        versionName = "1.1"
    }

    signingConfigs {
        if (releaseSigning != null) {
            create("release") {
                storeFile = releaseSigning.storeFile
                storePassword = releaseSigning.storePassword
                keyAlias = releaseSigning.keyAlias
                keyPassword = releaseSigning.keyPassword
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            if (releaseSigning != null) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        viewBinding = true
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.recyclerview:recyclerview:1.3.2")
    implementation("com.google.android.material:material:1.12.0")
}
