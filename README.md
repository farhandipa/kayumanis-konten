# Sistem Konten — Kayumanis Modern Indonesia (Perth)

**Anda cukup merekam & mengirim video. Saya yang mengedit, menulis judul, caption, dan hashtag.**

## Alur kerja (Anda hanya melakukan langkah 1, 2, dan 4)
1. **Rekam** video sesuai `rencana_desember.md` (atau apa saja yang menarik hari itu).
2. **Kirim ke Claude.** Lampirkan video (boleh beberapa klip), atau kirim link Google Drive.
   Catatan opsional: *"rendang"*, *"ulang tahun tadi malam"*, *"menu baru"*.
3. **Claude mengerjakan:** pilih bagian terbaik → gabung klip → edit gaya Kayumanis →
   musik → teks → cover → caption, hashtag, dan jadwal posting.
4. **Anda upload** video + tempel caption sesuai jadwal.

Instruksi kerja Claude ada di `CLAUDE.md` (otomatis dibaca setiap sesi baru).

## Isi folder
| File | Fungsi |
|---|---|
| `profil_restoran.md` | Data restoran, gaya bahasa, warna merek, CTA, hashtag |
| `menu.md` | Menu lengkap + daerah asal + hidangan hero untuk konten |
| `rencana_desember.md` | **16 video Desember**: teks, musik, shot yang direkam, caption siap pakai |
| `panduan_caption.md` | Formula hook, judul, caption, hashtag yang saya pakai |
| `kalender_konten.md` | Jadwal 4 pilar konten per minggu + tips merekam |
| `log_konten.csv` | Catatan semua video yang sudah dibuat (agar tidak berulang) |
| `CLAUDE.md` | Instruksi kerja Claude ("otak" sistem) |
| `paket_acara.md` | Template Private Function · Birthday · Christmas · New Year |
| `gabung_klip.py` | Menggabungkan beberapa klip mentah jadi satu |
| `setup.sh` | Menyiapkan alat di sesi baru |
| `edit_video.py` | Mesin edit otomatis (ffmpeg) dengan gaya merek Kayumanis |
| `buat_musik.py` | Pembuat 3 musik original gamelan-modern (`aset/musik/`) |
| `masuk/` · `hasil/` · `aset/` | Video mentah · video jadi · logo & musik |

## Perintah editor (untuk referensi)
```bash
python3 edit_video.py masuk/v1.mp4 --preview          # tinjau isi video (lembar kontak)
python3 edit_video.py masuk/v1.mp4 \
    --eyebrow "Signature Series" --title "Twelve spices. Eight hours." \
    --dish "Beef Rendang" --origin "Padang, West Sumatra" \
    --music noir --start 2 --end 20 --out hasil/v1_final.mp4
```
Musik: `noir` `calm` `groove` `warm` `lounge`. Opsi lain: `--speed 0.8` (slow-mo),
`--music-vol 0.22`, `--mute`, `--logo aset/logo.png`, `--grade luxe|bright|none`,
`--cta "..."`, `--no-endcard`, `--fit crop|blur`.

Musik dibuat ulang dengan `python3 buat_musik.py [noir calm groove warm lounge]`.
Font: Cormorant Garamond & Jost (SIL Open Font License) di `aset/font/`.
