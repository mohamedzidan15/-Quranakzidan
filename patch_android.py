from pathlib import Path
import re

root = Path("Quranak_Android_Only")
gradle = root / "app/build.gradle.kts"
s = gradle.read_text()
s = s.replace('"https://quran1.kesug.com/"', '"https://zidan.alwaysdata.net/backend"')
gradle.write_text(s)

api = root / "app/src/main/java/com/mohamedzidan15/quranak/data/ApiRepository.kt"
s = api.read_text()
s = s.replace(
    "private val base get() = BuildConfig.API_BASE_URL.trimEnd('/') + \"/api.php\"",
    """private val base get() = BuildConfig.API_BASE_URL.trimEnd('/') + "/api.php"

    private fun canonicalAction(action: String): String = when (action) {
        "get_home" -> "bootstrap"
        "get_audios" -> "audios"
        "get_videos" -> "videos"
        "get_books" -> "books"
        "get_hadith" -> "hadiths"
        "get_notifications" -> "notifications"
        else -> action
    }

    private fun responseArray(json: JSONObject, action: String): JSONArray {
        val keys = when (action) {
            "audios" -> listOf("audios", "data", "items", "results")
            "videos", "reels" -> listOf("videos", "data", "items", "results")
            "books" -> listOf("books", "data", "items", "results")
            "hadiths" -> listOf("hadiths", "data", "items", "results")
            "notifications" -> listOf("notifications", "data", "items", "results")
            "reciters" -> listOf("reciters", "data", "items", "results")
            "surahs" -> listOf("surahs", "data", "items", "results")
            "azkar" -> listOf("azkar", "data", "items", "results")
            "azkar_categories" -> listOf("categories", "data", "items", "results")
            else -> listOf("data", "items", "results")
        }
        for (key in keys) json.optJSONArray(key)?.let { return it }
        return JSONArray()
    }"""
)
s = s.replace(
    """        val url = buildString {
            append(base); append("?action="); append(action)
            params.forEach { (k, v) -> append('&'); append(k); append('='); append(java.net.URLEncoder.encode(v, "UTF-8")) }
        }
        return try {""",
    """        val endpointAction = canonicalAction(action)
        val cacheKey = "api:$endpointAction"
        val url = buildString {
            append(base); append("?action="); append(java.net.URLEncoder.encode(endpointAction, "UTF-8"))
            params.forEach { (k, v) -> append('&'); append(k); append('='); append(java.net.URLEncoder.encode(v, "UTF-8")) }
        }
        return try {"""
)
s = s.replace(
    """                val json = JSONObject(body)
                val arr = when {
                    json.optJSONArray("data") != null -> json.getJSONArray("data")
                    json.optJSONArray("items") != null -> json.getJSONArray("items")
                    json.optJSONArray("videos") != null -> json.getJSONArray("videos")
                    json.optJSONArray("results") != null -> json.getJSONArray("results")
                    else -> JSONArray()
                }
                store.save("api:$action", arr.toString())
                arr
            }
        } catch (_: Exception) {
            runCatching { JSONArray(store.read("api:$action", "[]")) }.getOrDefault(JSONArray())
        }
    }

    fun sendDeviceRegistration(token: String) {
        // The matching PHP endpoint should store this token for admin broadcast notifications.
        runCatching {
            val body = okhttp3.FormBody.Builder().add("action", "register_device").add("fcm_token", token).build()
            client.newCall(Request.Builder().url(base).post(body).build()).execute().close()
        }
    }""",
    """                val json = JSONObject(body)
                if (json.has("success") && !json.optBoolean("success")) error(json.optString("message", "API request failed"))
                val arr = responseArray(json, endpointAction)
                store.save(cacheKey, arr.toString())
                arr
            }
        } catch (_: Exception) {
            runCatching { JSONArray(store.read(cacheKey, "[]")) }.getOrDefault(JSONArray())
        }
    }"""
)
api.write_text(s)

main = root / "app/src/main/java/com/mohamedzidan15/quranak/MainActivity.kt"
s = main.read_text()
s = s.replace('        runCatching { com.google.firebase.messaging.FirebaseMessaging.getInstance().token.addOnSuccessListener { api.sendDeviceRegistration(it) } }\n', "")
s = s.replace('CatalogScreen("الصوتيات والقراء", "get_audios", api, store, listOf("title", "reciter_name", "audio_url"))', 'CatalogScreen("الصوتيات والقراء", "audios", api, store, listOf("surah_name", "title", "audio_url"))')
s = s.replace('CatalogScreen("ريلز القرآن", "get_videos", api, store, listOf("title", "reciter_name", "video_url"))', 'CatalogScreen("ريلز القرآن", "videos", api, store, listOf("title", "video_url"))')
s = s.replace('CatalogScreen("المكتبة الإسلامية", "get_books", api, store, listOf("title", "author", "file_url"))', 'CatalogScreen("المكتبة الإسلامية", "books", api, store, listOf("title", "author", "pdf_url", "pdf_file"))')
s = s.replace('CatalogScreen("الأحاديث النبوية", "get_hadith", api, store, listOf("text", "arabic", "title", "hadith"))', 'CatalogScreen("الأحاديث النبوية", "hadiths", api, store, listOf("text", "title"))')
s = s.replace('api.fetch("get_home")', 'api.fetch("bootstrap")')
s = s.replace('listOf("audio_url", "video_url", "file_url", "url")', 'listOf("audio_url", "video_url", "pdf_url", "pdf_file", "file_path", "url")')
s = s.replace('if (action == "get_books")', 'if (action == "books")')
s = s.replace('item.optString("reciter_name", item.optString("author", ""))', 'item.optString("reciter_name", item.optString("author", item.optString("reciter_id", "")))')
s = s.replace(
    'val url = listOf("audio_url", "video_url", "pdf_url", "pdf_file", "file_path", "url").firstNotNullOfOrNull { item.optString(it).takeIf { v -> v.startsWith("http") } }',
    '''val rawUrl = listOf("audio_url", "video_url", "pdf_url", "pdf_file", "file_path", "url").firstNotNullOfOrNull { item.optString(it).takeIf { v -> v.isNotBlank() && v != "null" } }
                val url = rawUrl?.let { value -> if (value.startsWith("http")) value else "https://zidan.alwaysdata.net/" + value.trimStart('/') }'''
)
main.write_text(s)

worker = root / "app/src/main/java/com/mohamedzidan15/quranak/data/NotificationWorker.kt"
worker.write_text(worker.read_text().replace('fetch("get_notifications")', 'fetch("notifications")'))

raw = root / "app/src/main/res/raw"
raw.mkdir(parents=True, exist_ok=True)
(raw / "adhan.ogg").unlink(missing_ok=True)
print("Android source patched for Alwaysdata API and repository-bundled adhan.")


# The current Alwaysdata API has no register_device endpoint. Keep the
# Firebase service class for manifest compatibility, but do not call a
# removed repository method or pretend device registration is supported.
messaging = root / "app/src/main/java/com/mohamedzidan15/quranak/service/QuranakMessagingService.kt"
messaging.parent.mkdir(parents=True, exist_ok=True)
messaging.write_text("""package com.mohamedzidan15.quranak.service

import com.google.firebase.messaging.FirebaseMessagingService

class QuranakMessagingService : FirebaseMessagingService()
""")
