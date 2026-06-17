package de.hansnatur.abilityfinder

import android.content.Context
import org.json.JSONArray
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

object AbilityRepository {

    // Where to pull updated ability data from. New sets only require updating
    // the file at this URL (run tools/generate_abilities.py, then publish) —
    // no app rebuild or reinstall needed. See README for the publish workflow.
    const val REMOTE_URL =
        "https://raw.githubusercontent.com/melknoo/mtg_ability_finder/main/app/src/main/assets/abilities.json"

    private const val CACHE_FILE = "abilities.json"

    private var cache: List<Ability>? = null
    private var sourceText: String? = null

    /** Loads abilities, preferring the downloaded cache over the bundled asset. */
    fun load(context: Context): List<Ability> {
        cache?.let { return it }

        val cacheFile = File(context.filesDir, CACHE_FILE)
        val text = if (cacheFile.exists()) {
            runCatching { cacheFile.readText() }.getOrNull()
                ?: context.assets.open(CACHE_FILE).bufferedReader().use { it.readText() }
        } else {
            context.assets.open(CACHE_FILE).bufferedReader().use { it.readText() }
        }

        val list = parse(text)
        sourceText = text
        cache = list
        return list
    }

    private fun parse(json: String): List<Ability> {
        val arr = JSONArray(json)
        val list = ArrayList<Ability>(arr.length())
        for (i in 0 until arr.length()) {
            val o = arr.getJSONObject(i)
            val aliasesArr = o.optJSONArray("aliases")
            val aliases = if (aliasesArr != null) {
                (0 until aliasesArr.length()).map { aliasesArr.getString(it) }
            } else {
                emptyList()
            }
            list.add(
                Ability(
                    type = o.optString("type", "ability"),
                    nameEn = o.optString("name_en", ""),
                    nameDe = o.optString("name_de", ""),
                    reminderEn = o.optString("reminder_en", ""),
                    reminderDe = o.optString("reminder_de", ""),
                    aliases = aliases
                )
            )
        }
        list.sortBy { it.nameEn.lowercase() }
        return list
    }

    /**
     * Downloads the remote data on a background thread. If it is valid and
     * differs from the current data, it is cached and parsed; [onResult] is
     * then invoked on the main thread with the fresh list (or null if nothing
     * changed / the fetch failed). Fails silently when offline.
     */
    fun refreshFromRemote(context: Context, onResult: (List<Ability>?) -> Unit) {
        if (!REMOTE_URL.startsWith("http")) {
            onResult(null); return
        }
        Thread {
            val updated = runCatching {
                val conn = (URL(REMOTE_URL).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 8000
                    readTimeout = 8000
                    requestMethod = "GET"
                }
                try {
                    if (conn.responseCode != 200) return@runCatching null
                    val text = conn.inputStream.bufferedReader().use { it.readText() }
                    if (text == sourceText) return@runCatching null
                    val list = parse(text) // throws if malformed -> caught below
                    File(context.filesDir, CACHE_FILE).writeText(text)
                    sourceText = text
                    cache = list
                    list
                } finally {
                    conn.disconnect()
                }
            }.getOrNull()

            android.os.Handler(context.mainLooper).post { onResult(updated) }
        }.start()
    }

    /** Substring match against EN name, DE name and aliases. Empty query returns all. */
    fun search(all: List<Ability>, query: String): List<Ability> {
        val q = query.trim().lowercase()
        if (q.isEmpty()) return all
        return all.filter { it.searchKey.contains(q) }
    }
}
