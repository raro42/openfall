package org.openfall.wear

import android.content.Context

class Prefs(context: Context) {
    private val sp = context.getSharedPreferences("openfall", Context.MODE_PRIVATE)

    var gatewayUrl: String
        get() = sp.getString("gateway_url", "http://192.168.1.10:8787") ?: "http://192.168.1.10:8787"
        set(value) { sp.edit().putString("gateway_url", value.trim()).apply() }

    var token: String
        get() = sp.getString("token", "change-me") ?: "change-me"
        set(value) { sp.edit().putString("token", value.trim()).apply() }

    var watching: Boolean
        get() = sp.getBoolean("watching", false)
        set(value) { sp.edit().putBoolean("watching", value).apply() }
}
