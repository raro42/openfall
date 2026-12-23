package org.openfall.wear

import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Build
import android.os.Bundle
import android.os.CountDownTimer
import android.widget.Button
import android.widget.TextView

class AlertActivity : Activity() {
    private var timer: CountDownTimer? = null
    private val dismiss = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            finish()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_alert)
        val countdown = findViewById<TextView>(R.id.countdown)
        findViewById<Button>(R.id.btn_ok).setOnClickListener {
            startService(Intent(this, FallWatchService::class.java).setAction(FallWatchService.ACTION_CANCEL))
            finish()
        }
        findViewById<Button>(R.id.btn_help).setOnClickListener {
            startService(Intent(this, FallWatchService::class.java).setAction(FallWatchService.ACTION_CONFIRM))
            finish()
        }
        timer = object : CountDownTimer(FallWatchService.COUNTDOWN_MS, 250) {
            override fun onTick(ms: Long) {
                countdown.text = getString(R.string.countdown_fmt, (ms / 1000).toInt())
            }
            override fun onFinish() {
                countdown.setText(R.string.status_sending)
            }
        }.start()
    }

    override fun onStart() {
        super.onStart()
        val filter = IntentFilter(FallWatchService.ACTION_DISMISS_ALERT)
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(dismiss, filter, RECEIVER_NOT_EXPORTED)
        } else {
            registerReceiver(dismiss, filter)
        }
    }

    override fun onStop() {
        unregisterReceiver(dismiss)
        super.onStop()
    }

    override fun onDestroy() {
        timer?.cancel()
        super.onDestroy()
    }
}
