package org.openfall.wear

import android.Manifest
import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.TextView

class MainActivity : Activity() {
    private lateinit var status: TextView
    private val receiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            val text = intent?.getStringExtra(FallWatchService.EXTRA_STATUS) ?: return
            status.text = text
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        status = findViewById(R.id.status)
        findViewById<Button>(R.id.btn_start).setOnClickListener { startWatch() }
        findViewById<Button>(R.id.btn_stop).setOnClickListener { stopWatch() }
        findViewById<Button>(R.id.btn_sos).setOnClickListener { sos() }
        findViewById<Button>(R.id.btn_settings).setOnClickListener {
            startActivity(Intent(this, SettingsActivity::class.java))
        }
        askNotifyPermission()
        if (Prefs(this).watching) {
            startWatch()
        } else {
            status.setText(R.string.status_idle)
        }
    }

    override fun onStart() {
        super.onStart()
        val filter = IntentFilter(FallWatchService.ACTION_STATUS)
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(receiver, filter, RECEIVER_NOT_EXPORTED)
        } else {
            registerReceiver(receiver, filter)
        }
        if (Prefs(this).watching) {
            status.setText(R.string.status_watching)
        }
    }

    override fun onStop() {
        unregisterReceiver(receiver)
        super.onStop()
    }

    private fun startWatch() {
        FallWatchService.start(this)
        status.setText(R.string.status_watching)
    }

    private fun stopWatch() {
        startService(Intent(this, FallWatchService::class.java).setAction(FallWatchService.ACTION_STOP))
        status.setText(R.string.status_idle)
    }

    private fun sos() {
        val i = Intent(this, FallWatchService::class.java).setAction(FallWatchService.ACTION_SOS)
        startForegroundService(i)
        status.setText(R.string.status_sos)
    }

    private fun askNotifyPermission() {
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
    }
}
