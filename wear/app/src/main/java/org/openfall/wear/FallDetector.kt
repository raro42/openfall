package org.openfall.wear

import kotlin.math.abs
import kotlin.math.sqrt

/**
 * Same states and thresholds as gateway/detector.py.
 * Proof of concept only. Not a medical device.
 */
class FallDetector(
    private val impactG: Float = 2.8f,
    private val settleMs: Long = 1500L,
    private val stillMs: Long = 8000L,
    private val stillBandG: Float = 0.35f,
    private val moveG: Float = 1.6f,
    private val cooldownMs: Long = 60_000L,
) {
    data class Event(val peakG: Float, val tMs: Long)

    private var state: String = "idle"
    private var peakG: Float = 0f
    private var impactT: Long = 0L
    private var stillStart: Long = 0L
    private var cooldownUntil: Long = 0L

    fun reset() {
        state = "idle"
        peakG = 0f
        impactT = 0L
        stillStart = 0L
        cooldownUntil = 0L
    }

    fun onSample(tMs: Long, x: Float, y: Float, z: Float): Event? {
        val magG = sqrt(x * x + y * y + z * z) / GRAVITY

        if (state == "cooldown") {
            if (tMs >= cooldownUntil) {
                state = "idle"
            } else {
                return null
            }
        }

        if (state == "idle") {
            if (magG >= impactG) {
                state = "settle"
                peakG = magG
                impactT = tMs
            }
            return null
        }

        if (magG > peakG) {
            peakG = magG
        }

        if (state == "settle") {
            if (tMs - impactT >= settleMs) {
                state = "still"
                stillStart = tMs
            }
            return null
        }

        if (state == "still") {
            val moving = magG >= moveG || abs(magG - 1.0f) > stillBandG
            if (moving) {
                state = "idle"
                peakG = 0f
                return null
            }
            if (tMs - stillStart >= stillMs) {
                val event = Event(peakG = peakG, tMs = tMs)
                state = "cooldown"
                cooldownUntil = tMs + cooldownMs
                return event
            }
        }
        return null
    }

    companion object {
        const val GRAVITY = 9.80665f
    }
}
