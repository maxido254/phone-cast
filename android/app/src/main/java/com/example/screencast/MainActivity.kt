package com.example.screencast

import android.app.Activity
import android.media.MediaCodec
import android.media.MediaFormat
import android.os.Build
import android.os.Bundle
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetSocketAddress
import java.net.SocketTimeoutException
import java.nio.ByteBuffer
import java.util.concurrent.Executors
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread

class MainActivity : Activity() {
    @Volatile private var running = false
    private var socket: DatagramSocket? = null
    private val queue = LinkedBlockingQueue<ByteArray>()
    private val sender = Executors.newSingleThreadExecutor()
    private var server: InetSocketAddress? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        showConnectScreen()
    }

    private fun showConnectScreen() {
        val prefs = getSharedPreferences("cfg", MODE_PRIVATE)
        val ip = EditText(this).apply {
            hint = "Laptop IP (shown by server.py)"
            setText(prefs.getString("ip", ""))
        }
        val btn = Button(this).apply { text = "Connect" }
        btn.setOnClickListener {
            val addr = ip.text.toString().trim()
            if (addr.isNotEmpty()) {
                prefs.edit().putString("ip", addr).apply()
                startStream(addr)
            }
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(64, 64, 64, 64)
            addView(TextView(this@MainActivity).apply { text = "Phone Cast"; textSize = 28f })
            addView(ip)
            addView(btn)
        })
    }

    private fun startStream(ip: String) {
        val sv = SurfaceView(this)
        sv.systemUiVisibility = View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        sv.setOnTouchListener { v, e ->
            val s = when (e.action) {
                MotionEvent.ACTION_DOWN -> "d"
                MotionEvent.ACTION_MOVE -> "m"
                MotionEvent.ACTION_UP -> "u"
                else -> null
            }
            if (s != null) send("T,${e.x / v.width},${e.y / v.height},$s")
            true
        }
        sv.holder.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(h: SurfaceHolder) = begin(h, ip)
            override fun surfaceChanged(h: SurfaceHolder, f: Int, w: Int, hh: Int) {}
            override fun surfaceDestroyed(h: SurfaceHolder) = stop()
        })
        setContentView(sv)
    }

    private fun send(text: String) {
        val s = socket ?: return
        val a = server ?: return
        sender.execute {
            try {
                val b = text.toByteArray()
                s.send(DatagramPacket(b, b.size, a))
            } catch (_: Exception) {}
        }
    }

    private fun begin(holder: SurfaceHolder, ip: String) {
        running = true
        queue.clear()
        val sock = DatagramSocket().apply { receiveBufferSize = 1 shl 20; soTimeout = 1000 }
        socket = sock
        server = InetSocketAddress(ip, 5000)

        thread(name = "hello") {              // keep-alive / registration
            while (running) { send("HELLO"); Thread.sleep(1000) }
        }

        thread(name = "recv") {               // reassemble NAL units from UDP fragments
            val buf = ByteArray(2048)
            val pkt = DatagramPacket(buf, buf.size)
            val parts = HashMap<Int, Array<ByteArray?>>()
            var last = -1
            while (running) {
                try { sock.receive(pkt) } catch (e: SocketTimeoutException) { continue } catch (e: Exception) { break }
                if (pkt.length < 8) continue
                val bb = ByteBuffer.wrap(buf, 0, pkt.length)
                val id = bb.int
                val idx = bb.short.toInt() and 0xffff
                val cnt = bb.short.toInt() and 0xffff
                if (id < last - 1000) { last = -1; parts.clear() }   // server restarted
                if (id <= last || cnt == 0 || idx >= cnt) continue
                val payload = ByteArray(pkt.length - 8).also { bb.get(it) }
                val arr = parts.getOrPut(id) { arrayOfNulls(cnt) }
                arr[idx] = payload
                if (arr.all { it != null }) {
                    val out = ByteBuffer.allocate(arr.sumOf { it!!.size })
                    arr.forEach { out.put(it!!) }
                    queue.put(out.array())
                    last = id
                    parts.keys.removeAll { it <= last }   // drop stale partial frames
                }
            }
        }

        thread(name = "decode") {
            val fmt = MediaFormat.createVideoFormat("video/avc", 1280, 720)
            if (Build.VERSION.SDK_INT >= 30) fmt.setInteger(MediaFormat.KEY_LOW_LATENCY, 1)
            fmt.setInteger(MediaFormat.KEY_PRIORITY, 0)
            val c = MediaCodec.createDecoderByType("video/avc")
            c.configure(fmt, holder.surface, null, 0)
            c.start()
            val info = MediaCodec.BufferInfo()
            try {
                while (running) {
                    val nal = queue.poll(5, TimeUnit.MILLISECONDS)
                    if (nal != null && nal.size > 4) {
                        val type = nal[4].toInt() and 0x1f
                        val i = c.dequeueInputBuffer(10000)
                        if (i >= 0) {
                            val b = c.getInputBuffer(i)!!
                            b.clear(); b.put(nal)
                            val flags = if (type == 7 || type == 8) MediaCodec.BUFFER_FLAG_CODEC_CONFIG else 0
                            c.queueInputBuffer(i, 0, nal.size, System.nanoTime() / 1000, flags)
                        }
                    }
                    var o = c.dequeueOutputBuffer(info, 0)
                    while (o >= 0) {
                        c.releaseOutputBuffer(o, true)   // render immediately, no jitter buffer
                        o = c.dequeueOutputBuffer(info, 0)
                    }
                }
            } catch (_: Exception) {
            } finally {
                try { c.stop(); c.release() } catch (_: Exception) {}
            }
        }
    }

    private fun stop() {
        running = false
        socket?.close()
        socket = null
    }

    override fun onStop() { super.onStop(); stop() }
}
