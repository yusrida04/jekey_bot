import os
import re
import asyncio
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import icalendar
import recurring_ical_events
import yt_dlp
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (ApplicationBuilder, CommandHandler,
                          MessageHandler, ContextTypes, filters)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / "config.env")

TOKEN = os.environ["BOT_TOKEN"]
OWNER_ID = int(os.environ["OWNER_ID"])
ICAL_URL = os.environ.get("ICAL_URL", "").strip()
OBSIDIAN_PATH = os.environ.get("OBSIDIAN_PATH", "").strip()
COOKIES_BROWSER = os.environ.get("COOKIES_BROWSER", "").strip()
REMINDER_HOUR = int(os.environ.get("REMINDER_HOUR", "7"))
REMINDER_MINUTE = int(os.environ.get("REMINDER_MINUTE", "0"))

TZ = ZoneInfo("Asia/Jakarta")
DL_DIR = BASE_DIR / "downloads"
DL_DIR.mkdir(exist_ok=True)
MAX_MB = 50  # batas kirim file untuk bot Telegram
URL_RE = re.compile(r"https?://\S+")


def owner_only(func):
    """Hanya pemilik (OWNER_ID) yang boleh memakai bot."""
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        if user and user.id == OWNER_ID:
            return await func(update, ctx)
    return wrapper


# ---------------- Download video ----------------
def download(url: str, max_height: int) -> str:
    opts = {
        "outtmpl": str(DL_DIR / "%(id)s_%(height)sp.%(ext)s"),
        "format": (f"bv*[height<={max_height}]+ba/"
                   f"b[height<={max_height}]/b"),
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    if COOKIES_BROWSER:
        opts["cookiesfrombrowser"] = (COOKIES_BROWSER,)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return info["requested_downloads"][0]["filepath"]


@owner_only
async def handle_link(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    m = URL_RE.search(update.message.text or "")
    if not m:
        await update.message.reply_text(
            "Kirim link video ya, nanti aku unduhkan 😊")
        return
    url = m.group(0)
    status = await update.message.reply_text(
        "Siap! Lagi aku unduh, tunggu sebentar ya... ⏳")
    try:
        path, size_mb = None, 0.0
        # Coba 720p dulu, kalau kebesaran turunkan kualitas.
        for height in (720, 480, 360):
            path = await asyncio.to_thread(download, url, height)
            size_mb = os.path.getsize(path) / 1024 / 1024
            if size_mb <= MAX_MB:
                break
        if size_mb > MAX_MB:
            await status.edit_text(
                f"Videonya {size_mb:.0f} MB, masih kebesaran untuk dikirim "
                f"lewat Telegram (maks {MAX_MB} MB). Tapi sudah tersimpan di:\n"
                f"{path}")
            return
        await status.edit_text("Mengirim videonya... 📤")
        with open(path, "rb") as f:
            await update.message.reply_video(f, supports_streaming=True)
        await status.delete()
    except Exception as e:
        await status.edit_text(f"Maaf, gagal mengunduh 😢\n{str(e)[:300]}")


# ---------------- Jadwal (Google Calendar via iCal) ----------------
def get_events(days: int = 1) -> str:
    if not ICAL_URL:
        return "ICAL_URL belum diisi di config.env."
    try:
        resp = requests.get(ICAL_URL, timeout=20)
        resp.raise_for_status()
        cal = icalendar.Calendar.from_ical(resp.content)
    except Exception as e:
        return f"Gagal mengambil kalender: {e}"

    start = dt.datetime.now(TZ).replace(hour=0, minute=0, second=0,
                                        microsecond=0)
    end = start + dt.timedelta(days=days)
    rows = []
    for ev in recurring_ical_events.of(cal).between(start, end):
        s = ev.get("DTSTART").dt
        if isinstance(s, dt.datetime):
            s = s.astimezone(TZ)
            label = s.strftime("%a %H:%M")
            key = s
        else:  # acara seharian (tanpa jam)
            label = f"{s.strftime('%a')} seharian"
            key = dt.datetime.combine(s, dt.time(0, 0), tzinfo=TZ)
        rows.append((key, f"• {label}  {ev.get('SUMMARY')}"))
    if not rows:
        return "Tidak ada acara 🎉"
    rows.sort(key=lambda x: x[0])
    return "\n".join(text for _, text in rows)


# ---------------- Target belajar (Obsidian) ----------------
def get_study() -> str:
    if not OBSIDIAN_PATH:
        return "OBSIDIAN_PATH belum diisi di config.env."
    p = Path(OBSIDIAN_PATH)
    if not p.exists():
        return f"Path tidak ditemukan: {p}"
    files = [p] if p.is_file() else sorted(p.rglob("*.md"))
    items = []
    for f in files:
        try:
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("- [ ]"):
                    task = line.strip()[5:].strip()
                    prefix = "" if p.is_file() else f"[{f.stem}] "
                    items.append(f"☐ {prefix}{task}")
        except Exception:
            continue
    if not items:
        return "Semua target belajar sudah selesai! 🙌"
    shown = items[:20]
    extra = f"\n...dan {len(items) - 20} lainnya" if len(items) > 20 else ""
    return "\n".join(shown) + extra


# ---------------- Perintah ----------------
@owner_only
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Halo Yusrida! Aku Jekey 🐰\n\n"
        "• Kirim link video (IG/TikTok/YouTube/dll) dan aku unduhkan\n"
        "• /jadwal - agenda hari ini & besok\n"
        "• /belajar - target belajar dari Obsidian\n"
        f"• Tiap pagi jam {REMINDER_HOUR:02d}:{REMINDER_MINUTE:02d} "
        "aku kirim pengingat otomatis\n\n"
        "Ayo semangat!")


@owner_only
async def cmd_jadwal(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = await asyncio.to_thread(get_events, 2)
    await update.message.reply_text(f"📅 Jadwal hari ini & besok:\n{text}")


@owner_only
async def cmd_belajar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = await asyncio.to_thread(get_study)
    await update.message.reply_text(f"📚 Target belajar:\n{text}")


# ---------------- Pengingat harian ----------------
async def daily(ctx: ContextTypes.DEFAULT_TYPE):
    ev = await asyncio.to_thread(get_events, 1)
    st = await asyncio.to_thread(get_study)
    await ctx.bot.send_message(
        OWNER_ID,
        f"Pagi, Yusrida! ☀️ Semangat ya hari ini 💪\n\n"
        f"📅 Hari ini:\n{ev}\n\n📚 Belajar:\n{st}")


def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("jadwal", cmd_jadwal))
    app.add_handler(CommandHandler("belajar", cmd_belajar))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,
                                   handle_link))
    app.job_queue.run_daily(
        daily, time=dt.time(REMINDER_HOUR, REMINDER_MINUTE, tzinfo=TZ))
    print("Jekey jalan... tekan Ctrl+C untuk berhenti.")
    app.run_polling()


if __name__ == "__main__":
    main()