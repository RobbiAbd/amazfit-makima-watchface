# Makima Watchface (Amazfit Active 3 Premium)

Watchface Zepp OS bertema Makima (Chainsaw Man) untuk **Amazfit Active 3 Premium** (466×466, API_LEVEL 4.2+).

Menampilkan jam, detik, tanggal, BPM, langkah, kalori, BioCharge, PAI harian, tidur, baterai, dan cuaca (semua data langsung dari jam), plus tampilan AOD.

## Menjalankan

```
npm i -g @zeppos/zeus-cli
zeus login
zeus dev        # simulator Zepp OS (jendela jam virtual harus sudah terbuka)
zeus preview    # QR untuk dipasang ke jam asli lewat Zepp App (Developer Mode)
zeus build      # hasil: dist/*.zab
```

## Struktur

| Path | Isi |
|---|---|
| `watchface/index.js` | Seluruh tampilan dan data |
| `app.json` | Konfigurasi, 1 target: `466x466-amazfit-active-3-premium` |
| `assets/<target>/` | Gambar hasil generate (jangan edit manual) |
| `tools/gen_assets.py` | Pembuat semua aset (Python + Pillow + numpy) |

## Membuat ulang aset

Butuh dua berkas yang **tidak ada di repo**:

1. `referensi-design/image-1.png`: gambar desain jam (1254×1254).
2. `tools/fonts/Zepp-OS-Number-Condensed-Bold.ttf`: unduh dari halaman Resource Downloads Zepp (https://docs.zepp.com/docs/designs/download/).

```
pip install pillow numpy
python tools/gen_assets.py
```

Skrip memakai font Bahnschrift bawaan Windows untuk huruf. Untuk jam lain, tambahkan nama folder di `TARGETS`, daftarkan di `app.json`, dan pastikan API_LEVEL jam itu minimal 4.2 (BioCharge).

## Sebelum dirilis

- Ganti `DEBUG` jadi `false` di `watchface/index.js`.
- Ganti `appId` dan `vender` di `app.json` dengan milik Anda dari Zepp Console.
- Naikkan `version.code` untuk setiap versi baru.

## Belum diverifikasi di jam asli

Urutan ikon cuaca (`WEATHER_MAP`), tujuan tombol PAI/workout (`WORKOUT_APP`), satuan data tidur, dan AOD.

## Hak cipta

Ilustrasi karakter adalah milik pemegang hak aslinya. Jangan dipublikasikan atau dijual tanpa izin. Gunakan repositori **private** kalau gambar di `assets/*/bg.png` ikut di-commit.
