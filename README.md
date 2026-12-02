# 🎫 Discord Ticket Bot — 24 ภาษา / 24 Languages

บอทระบบตั๋ว (Ticket) สำหรับ Discord เขียนด้วย Python + `discord.py`
เวอร์ชันนี้รวมทุกภาษาไว้ในบอทตัวเดียว ไม่ต้องแยกไฟล์ `main[TH].py` / `main[ENG].py` / `main[CN].py` อีกต่อไป

A single Discord ticket bot with a full translation layer — **24 languages** in one codebase.

---

## 🌐 ภาษาที่รองรับ / Supported languages

| | | | |
|---|---|---|---|
| 🇬🇧 English (`en`) | 🇹🇭 ไทย (`th`) | 🇨🇳 简体中文 (`zh-CN`) | 🇹🇼 繁體中文 (`zh-TW`) |
| 🇯🇵 日本語 (`ja`) | 🇰🇷 한국어 (`ko`) | 🇻🇳 Tiếng Việt (`vi`) | 🇮🇩 Indonesia (`id`) |
| 🇲🇾 Melayu (`ms`) | 🇵🇭 Filipino (`fil`) | 🇮🇳 हिन्दी (`hi`) | 🇪🇸 Español (`es`) |
| 🇧🇷 Português (`pt`) | 🇫🇷 Français (`fr`) | 🇩🇪 Deutsch (`de`) | 🇮🇹 Italiano (`it`) |
| 🇳🇱 Nederlands (`nl`) | 🇵🇱 Polski (`pl`) | 🇷🇺 Русский (`ru`) | 🇺🇦 Українська (`uk`) |
| 🇹🇷 Türkçe (`tr`) | 🇸🇦 العربية (`ar`) | 🇸🇪 Svenska (`sv`) | 🇰🇭 ខ្មែរ (`km`) |

---

## ✨ ความสามารถ / Features

- 🎫 **แผงเปิดตั๋วแบบปุ่มกด** 3 หัวข้อ (ซื้อสินค้า ×2, ติดต่อแอดมิน) — แก้หัวข้อได้ใน `locales.json`
- 🌐 **ภาษาไทย/อังกฤษ/จีน/ญี่ปุ่น/… 24 ภาษา** ทั้งแผง ปุ่ม ข้อความในห้องตั๋ว และบันทึกปิดตั๋ว
- 👤 **จำภาษารายคน** ผู้ใช้เลือกภาษาเองได้ด้วยปุ่ม 🌐 หรือคำสั่ง `/language` แล้วระบบจำไว้ใช้กับตั๋วของเขา
- 🏠 **ตั้งภาษาหลักของเซิร์ฟเวอร์** ด้วย `/setup <ภาษา>` (แผงที่โพสต์จะใช้ภาษานั้น)
- 🔒 **จัดการสิทธิ์อัตโนมัติ** เห็นห้องได้เฉพาะเจ้าของตั๋วกับยศแอดมิน
- 🚫 **กันเปิดตั๋วซ้ำ** ผู้ใช้คนเดียวมีตั๋วเปิดได้ทีละใบ
- 📝 **Transcript + ปิดตั๋ว** เก็บประวัติแชทเป็นไฟล์ `.txt` ส่งเข้าช่องแอดมิน แล้วลบห้องอย่างปลอดภัย
- ⚙️ ตั้งค่าผ่าน environment variable ได้ ไม่ต้องแก้โค้ด

---

## 📦 การติดตั้ง / Installation

```bash
git clone https://github.com/Xuffigxgi/Bot-TICKET-DISCORD.git
cd Bot-TICKET-DISCORD
pip install -r requirements.txt
```

ตั้งค่าในไฟล์ `.env` (คัดลอกจาก `.env.example`) หรือแก้ตัวแปรต้นไฟล์ `main.py`:

```env
DISCORD_TOKEN=your_bot_token
GUILD_ID=1419282589105000541
ADMIN_ROLE_ID=1421730357991968818
ADMIN_CHANNEL_ID=1422224061819256883
CATEGORY_ID=1421731612881846355
```

รันบอท:

```bash
python main.py
```

> ต้องเปิด **Message Content Intent** และ **Server Members Intent** ใน Discord Developer Portal
> และให้สิทธิ์บอท: Manage Channels, Send Messages, Embed Links, Attach Files, Read Message History

---

## 🕹️ คำสั่ง / Commands

| คำสั่ง | คำอธิบาย | สิทธิ์ |
|---|---|---|
| `/setup [language]` หรือ `!setup [th]` | โพสต์แผงเปิดตั๋ว และตั้งภาษาหลักของเซิร์ฟเวอร์ | Administrator |
| `/language` หรือ `!lang` | เลือกภาษาของตัวเอง (บันทึกไว้ใช้กับตั๋ว) | ทุกคน |
| ปุ่ม 🌐 บนแผง | เลือกภาษา และแสดงแผงใหม่ในภาษานั้นทันที | ทุกคน |
| ปุ่ม 🔒 ในห้องตั๋ว | ปิดตั๋ว + ส่ง transcript เข้าช่องแอดมิน | เจ้าของ/แอดมิน |

ลำดับการเลือกภาษา: ภาษาที่ผู้ใช้เลือก → ภาษาหลักของเซิร์ฟเวอร์ → ภาษาของแผงที่กด → ภาษาที่ตั้งใน Discord ของผู้ใช้

---

## ➕ เพิ่มภาษาใหม่ / Adding a language

1. เปิด `locales.json` แล้วเพิ่มบล็อกใหม่ใน `languages` (คัดลอกจาก `"en"` แล้วแปลค่า)
2. เพิ่มชื่อภาษาใน `meta.labels` เช่น `"lo": "🇱🇦 ລາວ"`
3. รันบอทใหม่ — ปุ่ม 🌐 และตัวเลือกใน `/setup` จะมีภาษานั้นอัตโนมัติ (สูงสุด 25 ภาษาในเมนูเดียว)

คีย์ทั้งหมด 36 ตัว ระบบจะ fallback ไปที่ภาษาอังกฤษถ้าคีย์ไหนขาด

---

## 📁 โครงสร้างโปรเจกต์ / Project structure

```
main.py           บอททั้งหมด (panel, ปุ่ม, ปิดตั๋ว, คำสั่ง)
i18n.py           ตัวโหลดภาษา + จับคู่รหัสภาษา (th-TH, zh-Hant …)
locales.json      ข้อความทุกภาษา (แก้ไฟล์นี้ไฟล์เดียว)
store.py          จำภาษารายผู้ใช้/รายเซิร์ฟเวอร์ (data/preferences.json)
requirements.txt  discord.py
legacy/           ไฟล์เดิม main[TH].py, main[ENG].py, main[CN].py (เก็บไว้ดู ไม่ต้องใช้แล้ว)
```

> หมายเหตุ: ไฟล์ `main[TH].py` เดิมมี syntax error (`super().__init__(timeout=None)----------------`)
> และไม่ได้ใช้งานแล้ว — ใช้ `main.py` แทน

---

## 📄 License

MIT
