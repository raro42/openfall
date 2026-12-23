package org.openfall.wear

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.provider.Settings
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.nio.charset.StandardCharsets
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

class GatewayClient(private val context: Context) {
    data class Result(val ok: Boolean, val detail: String)

    fun send(event: String, peakG: Float?): Result {
        val prefs = Prefs(context)
        val wifi = requestWifi(8000)
        return try {
            post(prefs, event, peakG, if (wifi != null) "wifi" else currentTransport())
        } finally {
            releaseWifi()
        }
    }

    private fun post(prefs: Prefs, event: String, peakG: Float?, transport: String): Result {
        val base = prefs.gatewayUrl.trimEnd('/')
        val url = URL("$base/v1/alert")
        val body = JSONObject()
            .put("event", event)
            .put("device_id", deviceId())
            .put("transport", transport)
            .put("ts", utcNow())
        if (peakG != null) {
            body.put("peak_g", peakG.toDouble())
        }
        val conn = (url.openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 8000
            readTimeout = 8000
            doOutput = true
            setRequestProperty("Content-Type", "application/json")
            setRequestProperty("Authorization", "Bearer ${prefs.token}")
        }
        return try {
            conn.outputStream.use { it.write(body.toString().toByteArray(StandardCharsets.UTF_8)) }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = stream?.let { BufferedReader(InputStreamReader(it)).readText() } ?: ""
            Result(code in 200..299, "HTTP $code $text")
        } catch (ex: Exception) {
            Result(false, ex.message ?: "send failed")
        } finally {
            conn.disconnect()
        }
    }

    private fun deviceId(): String {
        return Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID) ?: "watch"
    }

    private fun utcNow(): String {
        val fmt = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        fmt.timeZone = TimeZone.getTimeZone("UTC")
        return fmt.format(Date())
    }

    private fun currentTransport(): String {
        val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val net = cm.activeNetwork ?: return "none"
        val caps = cm.getNetworkCapabilities(net) ?: return "unknown"
        return when {
            caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> "wifi"
            caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> "cellular"
            else -> "other"
        }
    }

    private var wifiCallback: ConnectivityManager.NetworkCallback? = null

    private fun requestWifi(timeoutMs: Long): Network? {
        val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val latch = CountDownLatch(1)
        var found: Network? = null
        val cb = object : ConnectivityManager.NetworkCallback() {
            override fun onAvailable(network: Network) {
                found = network
                cm.bindProcessToNetwork(network)
                latch.countDown()
            }
        }
        wifiCallback = cb
        val req = NetworkRequest.Builder()
            .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
            .build()
        return try {
            cm.requestNetwork(req, cb)
            latch.await(timeoutMs, TimeUnit.MILLISECONDS)
            found
        } catch (_: Exception) {
            null
        }
    }

    private fun releaseWifi() {
        val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        try {
            cm.bindProcessToNetwork(null)
        } catch (_: Exception) {
        }
        wifiCallback?.let {
            try {
                cm.unregisterNetworkCallback(it)
            } catch (_: Exception) {
            }
        }
        wifiCallback = null
    }
}
