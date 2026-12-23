package org.openfall.wear

import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test
import kotlin.math.sin

class FallDetectorTest {
    private fun rest(n: Int, t0: Long = 0L): Pair<List<Sample>, Long> {
        val out = ArrayList<Sample>()
        var t = t0
        repeat(n) {
            out.add(Sample(t, 0f, 0f, FallDetector.GRAVITY))
            t += 20
        }
        return out to t
    }

    private fun run(samples: List<Sample>): FallDetector.Event? {
        val det = FallDetector()
        var hit: FallDetector.Event? = null
        for (s in samples) {
            val ev = det.onSample(s.t, s.x, s.y, s.z)
            if (ev != null) hit = ev
        }
        return hit
    }

    @Test
    fun walkIsNotAFall() {
        val samples = ArrayList<Sample>()
        var t = 0L
        repeat(400) { i ->
            val z = FallDetector.GRAVITY + 2.0f * sin(i / 3.0).toFloat()
            samples.add(Sample(t, 0.4f, 0.2f, z))
            t += 20
        }
        assertNull(run(samples))
    }

    @Test
    fun impactThenStillIsAFall() {
        val (first, t1) = rest(20)
        val samples = first.toMutableList()
        var t = t1
        samples.add(Sample(t, 0f, 0f, 3.4f * FallDetector.GRAVITY))
        t += 20
        val (more, _) = rest(600, t)
        samples.addAll(more)
        val hit = run(samples)
        assertNotNull(hit)
    }

    data class Sample(val t: Long, val x: Float, val y: Float, val z: Float)
}
