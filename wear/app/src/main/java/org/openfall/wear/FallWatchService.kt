package org.openfall.wear

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager

class FallWatchService : Service(), SensorEventListener {
    private val handler = Handler(Looper.getMainLooper())
    private val detector = FallDetector()
    private lateinit var sensors: SensorManager
    private var wakeLock: PowerManager.WakeLock? = null
    private var pendingPeak: Float? = null
    private var countdown: Runnable? = null

    override fun onCreate() {
        super.onCreate()
        sensors = getSystemService(Context.SENSOR_SERVICE) as SensorManager
        ensureChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                stopWatching()
                return START_NOT_STICKY
            }
            ACTION_CANCEL -> {
                cancelPending("user_ok")
                return START_STICKY
            }
            ACTION_SOS -> {
                startForeground(NOTIF_WATCH, watchNotification(getString(R.string.status_sos)))
                fireAlert("sos", null)
                return START_STICKY
            }
            ACTION_CONFIRM -> {
                confirmPending()
                return START_STICKY
            }
            else -> startWatching()
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        stopSensors()
        super.onDestroy()
    }

    override fun onSensorChanged(event: SensorEvent) {
        if (event.sensor.type != Sensor.TYPE_ACCELEROMETER) return
        val t = SystemClock.elapsedRealtime()
        val hit = detector.onSample(t, event.values[0], event.values[1], event.values[2]) ?: return
        onPossibleFall(hit.peakG)
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) = Unit

    private fun startWatching() {
        Prefs(this).watching = true
        startForeground(NOTIF_WATCH, watchNotification(getString(R.string.status_watching)))
        acquireWake()
        detector.reset()
        val accel = sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        if (accel != null) {
            sensors.registerListener(this, accel, SensorManager.SENSOR_DELAY_GAME)
        }
        broadcastStatus(getString(R.string.status_watching))
    }

    private fun stopWatching() {
        Prefs(this).watching = false
        cancelPending("stopped")
        stopSensors()
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
        broadcastStatus(getString(R.string.status_idle))
    }

    private fun stopSensors() {
        sensors.unregisterListener(this)
        wakeLock?.let { if (it.isHeld) it.release() }
        wakeLock = null
    }

    private fun onPossibleFall(peakG: Float) {
        if (pendingPeak != null) return
        pendingPeak = peakG
        vibrate()
        broadcastStatus(getString(R.string.status_confirm))
        val alert = Intent(this, AlertActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            putExtra(EXTRA_PEAK, peakG)
        }
        startActivity(alert)
        val run = Runnable { confirmPending() }
        countdown = run
        handler.postDelayed(run, COUNTDOWN_MS)
        val nm = getSystemService(NotificationManager::class.java)
        nm.notify(NOTIF_ALERT, alertNotification(peakG))
    }

    private fun confirmPending() {
        val peak = pendingPeak ?: return
        pendingPeak = null
        countdown?.let { handler.removeCallbacks(it) }
        countdown = null
        fireAlert("fall", peak)
    }

    private fun cancelPending(reason: String) {
        pendingPeak = null
        countdown?.let { handler.removeCallbacks(it) }
        countdown = null
        detector.reset()
        getSystemService(NotificationManager::class.java).cancel(NOTIF_ALERT)
        broadcastStatus(getString(R.string.status_watching))
        sendBroadcast(Intent(ACTION_DISMISS_ALERT).setPackage(packageName))
    }

    private fun fireAlert(event: String, peakG: Float?) {
        broadcastStatus(getString(R.string.status_sending))
        Thread {
            val result = GatewayClient(this).send(event, peakG)
            handler.post {
                val msg = if (result.ok) getString(R.string.status_sent) else getString(R.string.status_send_fail)
                android.util.Log.i("OpenFall", "$msg ${result.detail}")
                broadcastStatus(msg)
                getSystemService(NotificationManager::class.java).cancel(NOTIF_ALERT)
                sendBroadcast(Intent(ACTION_DISMISS_ALERT).setPackage(packageName))
            }
        }.start()
    }

    private fun acquireWake() {
        val pm = getSystemService(PowerManager::class.java)
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "openfall:watch").also {
            it.setReferenceCounted(false)
            it.acquire(10 * 60 * 60 * 1000L)
        }
    }

    private fun vibrate() {
        val vibrator = if (Build.VERSION.SDK_INT >= 31) {
            getSystemService(VibratorManager::class.java).defaultVibrator
        } else {
            @Suppress("DEPRECATION")
            getSystemService(VIBRATOR_SERVICE) as Vibrator
        }
        vibrator.vibrate(VibrationEffect.createWaveform(longArrayOf(0, 400, 200, 400), -1))
    }

    private fun ensureChannel() {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(
            NotificationChannel(CHANNEL_WATCH, getString(R.string.channel_watch), NotificationManager.IMPORTANCE_LOW)
        )
        nm.createNotificationChannel(
            NotificationChannel(CHANNEL_ALERT, getString(R.string.channel_alert), NotificationManager.IMPORTANCE_HIGH)
        )
    }

    private fun watchNotification(text: String): Notification {
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return Notification.Builder(this, CHANNEL_WATCH)
            .setContentTitle(getString(R.string.app_name))
            .setContentText(text)
            .setSmallIcon(R.drawable.ic_launcher)
            .setContentIntent(open)
            .setOngoing(true)
            .build()
    }

    private fun alertNotification(peakG: Float): Notification {
        val full = PendingIntent.getActivity(
            this, 1,
            Intent(this, AlertActivity::class.java).putExtra(EXTRA_PEAK, peakG)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return Notification.Builder(this, CHANNEL_ALERT)
            .setContentTitle(getString(R.string.alert_title))
            .setContentText(getString(R.string.alert_body))
            .setSmallIcon(R.drawable.ic_launcher)
            .setFullScreenIntent(full, true)
            .setCategory(Notification.CATEGORY_ALARM)
            .build()
    }

    private fun broadcastStatus(text: String) {
        sendBroadcast(Intent(ACTION_STATUS).setPackage(packageName).putExtra(EXTRA_STATUS, text))
    }

    companion object {
        const val ACTION_START = "org.openfall.wear.START"
        const val ACTION_STOP = "org.openfall.wear.STOP"
        const val ACTION_CANCEL = "org.openfall.wear.CANCEL"
        const val ACTION_CONFIRM = "org.openfall.wear.CONFIRM"
        const val ACTION_SOS = "org.openfall.wear.SOS"
        const val ACTION_STATUS = "org.openfall.wear.STATUS"
        const val ACTION_DISMISS_ALERT = "org.openfall.wear.DISMISS_ALERT"
        const val EXTRA_STATUS = "status"
        const val EXTRA_PEAK = "peak"
        const val COUNTDOWN_MS = 30_000L
        private const val CHANNEL_WATCH = "watch"
        private const val CHANNEL_ALERT = "alert"
        private const val NOTIF_WATCH = 7
        private const val NOTIF_ALERT = 8

        fun start(context: Context) {
            val i = Intent(context, FallWatchService::class.java).setAction(ACTION_START)
            context.startForegroundService(i)
        }
    }
}
