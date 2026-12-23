package org.openfall.wear

import android.app.Activity
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.Toast

class SettingsActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_settings)
        val prefs = Prefs(this)
        val url = findViewById<EditText>(R.id.edit_url)
        val token = findViewById<EditText>(R.id.edit_token)
        url.setText(prefs.gatewayUrl)
        token.setText(prefs.token)
        findViewById<Button>(R.id.btn_save).setOnClickListener {
            prefs.gatewayUrl = url.text.toString()
            prefs.token = token.text.toString()
            Toast.makeText(this, R.string.saved, Toast.LENGTH_SHORT).show()
            finish()
        }
    }
}
