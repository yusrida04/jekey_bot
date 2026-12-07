# 🐰 JK — Personal AI Assistant via WhatsApp (OpenClaw + Ollama)

Asisten pribadi berbasis AI lokal yang berjalan di Windows menggunakan **OpenClaw** sebagai *gateway* WhatsApp dan **Ollama** sebagai mesin inferensi LLM lokal. Dirancang ringan agar berjalan cepat di GPU laptop tanpa biaya API langganan.

---

## ✨ Fitur & Status Proyek

- [x] **Integrasi WhatsApp Dual-Number** — Terhubung menggunakan nomor khusus asisten yang terpisah dari nomor utama pengguna.
- [x] **Inferensi Lokal Berakselerasi GPU** — Menggunakan model ringan `qwen2.5:3b` dengan pembatasan *context window* (`8192` token) agar berjalan 100% di VRAM tanpa membebani CPU.
- [x] **Kustomisasi Persona (`SOUL.md` & `USER.md`)** — Asisten merespons dengan identitas dan gaya bahasa santai yang dipersonalisasi.
- [ ] **Video Downloader (`yt-dlp`)** — Mengunduh video dari tautan media sosial langsung melalui perintah chat WhatsApp *(Planned)*.
- [ ] **Integrasi Obsidian** — Menyimpan catatan cepat dan daftar tugas harian langsung ke *vault* Markdown lokal *(Planned)*.
- [ ] **Pengingat Jadwal & Tugas** — Sinkronisasi agenda harian dan pengingat otomatis via Google Calendar / Tasks *(Planned)*.

---

## 💻 Spesifikasi & Lingkungan Sistem

Konfigurasi ini dioptimalkan untuk perangkat dengan spesifikasi berikut:
- **OS:** Windows 11
- **CPU:** Intel Core i5-12450HX
- **GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM)
- **RAM:** 12 GB
- **Runtime & Engine:**
  - [OpenClaw](https://github.com/openclaw/openclaw) (`v2026.12.3+`)
  - [Ollama](https://ollama.com/) (`qwen2.5:3b`)

---

## 📁 Struktur Workspace

```text
.openclaw/
├── openclaw.json          # Konfigurasi model, batas tool, dan channel WhatsApp
└── workspace/
    ├── SOUL.md            # Definisi identitas, aturan peran, dan gaya bicara asisten
    ├── USER.md            # Profil singkat dan preferensi pengguna
    └── README.md          # Dokumentasi repositori proyek
```

---

## ⚙️ Ringkasan Konfigurasi Utama (`openclaw.json`)

> ⚠️ **Catatan Keamanan:** Jangan mengunggah file `openclaw.json` asli, folder `credentials/`, atau `state/` ke repositori publik karena berisi sesi WhatsApp dan token autentikasi.

Berikut adalah struktur konfigurasi ringan yang digunakan agar model 3B berjalan stabil tanpa *tool-calling hallucination*:

```json
{
  "models": {
    "providers": {
      "ollama": {
        "baseUrl": "http://localhost:11434/v1",
        "apiKey": "ollama-local",
        "api": "openai-completions",
        "models": [
          {
            "id": "qwen2.5:3b",
            "name": "Qwen 2.5 3B",
            "contextWindow": 8192,
            "maxTokens": 2048
          }
        ]
      }
    }
  },
  "agents": {
    "defaults": {
      "model": {
        "primary": "ollama/qwen2.5:3b"
      }
    }
  },
  "tools": {
    "profile": "minimal",
    "deny": [
      "memory_search",
      "memory_get",
      "session_status",
      "read",
      "write",
      "edit",
      "exec",
      "browser",
      "canvas",
      "nodes",
      "web_search",
      "web_fetch"
    ]
  },
  "channels": {
    "whatsapp": {
      "dmPolicy": "allowlist",
      "allowFrom": ["628XXXXXXXXXX"],
      "selfChatMode": false,
      "groupPolicy": "disabled"
    }
  }
}
```

---

## 🚀 Cara Menjalankan

1. **Pastikan layanan Ollama aktif** dan model `qwen2.5:3b` sudah terunduh:
   ```powershell
   ollama pull qwen2.5:3b
   ```
2. **Tautkan akun WhatsApp asisten** (jika belum tertaut):
   ```powershell
   openclaw channels login --channel whatsapp
   ```
3. **Jalankan atau mulai ulang OpenClaw Gateway:**
   ```powershell
   openclaw gateway restart
   ```
4. **Pantau log aktivitas** (opsional):
   ```powershell
   openclaw logs --follow
   ```
5. Kirim pesan `/new` dari nomor WhatsApp utama ke nomor asisten untuk memulai sesi obrolan baru.

---

## 🔒 Rekomendasi `.gitignore`

Sebelum melakukan `git push`, pastikan kamu menambahkan file `.gitignore` agar data sensitif tidak ikut terunggah:

```gitignore
# Kredensial & Sesi WhatsApp
credentials/
state/
*.sqlite
*.sqlite-shm
*.sqlite-wal

# Konfigurasi lokal yang memuat nomor telepon & token gateway
openclaw.json
```