---
name: ruang-imersif
description: Membuat video 3D Blender untuk ruang imersif 5 proyektor milik user (layar depan 4K + kiri/lantai/kanan digabung 1920x4080, diputar dari Resolume), termasuk cerita edukasi anak, narasi, gerak mulut, pratinjau ruangan, pola uji, layar samping untuk film berkamera biasa, dan ekspor MP4/DXV + WAV. Pakai skill ini setiap kali user membahas video immersive, proyektor, Resolume, dinding/lantai/floor/main screen, dunia cerita laut/galaksi/sel darah/dinosaurus untuk ruangan, revisi adegan atau suaranya, tubuh tokoh yang melar atau tidak proporsional di lantai atau dinding, sambungan antar layar, lingkungan 3D yang harus realistis (tekstur, air, tanaman, cahaya, letak benda), animasi tokoh yang cacat atau aneh, pola uji, atau render final, walaupun kata "imersif" tidak disebut. Use for any multi-wall projection or immersive-room Blender video work.
---

# Ruang imersif

Menghasilkan video untuk empat permukaan yang harus menyambung di sudut ruangan. Berlaku untuk proyek 3D apa pun: film, cerita edukasi, dunia alam, trailer, visual acara, atau adegan dari aplikasi lain.

## Pilih jalur

| Keadaan | Jalur |
|---|---|
| Dunia baru, penonton berada di dalamnya | "Alur kerja" di bawah, memakai `scripts/rig.py` |
| Adegan atau film Blender yang sudah punya kamera | `scripts/sisi_ruangan.py`, tanpa mengubah adegannya. Baca `references/lantai-dinding.md` |
| Model dari aplikasi lain (GLB, FBX, USD, OBJ) | Impor ke Blender, cek skala dalam meter dan arah atas, lalu salah satu jalur di atas |
| Hanya ada video satu layar, tanpa berkas 3D | Dinding dan lantai yang benar tidak bisa dibuat dari situ. Katakan ke user, jangan mengganti dengan perpanjangan buram tanpa izin |

Apa pun jalurnya, tiga hal ini selalu sama: ukuran berkas, sambungan sudut, dan pemeriksaan sebelum dikirim.

## Spesifikasi ruangan

| | Isi | Ukuran |
|---|---|---|
| File 1 | Layar depan | 3840x2160 |
| File 2 | Ditumpuk dari atas: kiri 1920x1080, lantai 1920x1920, kanan 1920x1080 diputar 180° | 1920x4080 |
| Audio | WAV terpisah, 48 kHz stereo; kedua video tanpa suara | sama panjang |

**Ukuran ini tidak boleh berubah.** Ukuran satu layar: kiri 1920x1080 (baris 0-1079), lantai 1920x1920 (baris 1080-2999), kanan 1920x1080 (baris 3000-4079). Setiap kali ada berkas yang akan dikirim, jalankan dulu:

```bash
python S/cek_ukuran.py File1.mp4 File2.mp4 suara.wav
```

Ia memeriksa ukuran, jumlah gambar, durasi, suara, dan arah tiap layar. Kalau ada yang `SALAH`, betulkan dulu. Arah dinilai dari kecocokan sudut, jadi konten yang memang tidak bersambung (misalnya pola uji atau ilusi keluar layar) bisa dilaporkan salah.

Arah di File 2: tepi **atas** lantai menempel ke layar depan, tepi kirinya ke dinding kiri, tepi kanannya ke dinding kanan. Untuk panel kiri dan kanan, tepi kanan panelnya yang menempel ke layar depan. Arah lantai ini dibaca dari konten yang memang diputar di ruangan itu; tebakan dari denah pernah salah.

Ruangan 8 x 8 x 4,5 m dan tinggi mata 1,2 m masih **asumsi**. Perbandingan sisi yang berbeda membuat sudut meleset dan perlu render ulang, jadi tanyakan ukuran asli sebelum render final. Isi di `proyek.json` → `ruang`.

## Keinginan user

Berlaku di semua proyek:
- **Benda ditaruh dengan alasan**, tidak sembarangan, tidak melayang, tidak ditebar untuk mengisi tempat.
- **Animasi tidak boleh sembarangan atau cacat.** Baca `references/animasi-tokoh.md` sebelum menggerakkan tokoh.
- Sebelum merancang potongan dan sebelum mengirim apa pun, baca `references/kamera-cerita-kerja.md`; daftar periksa di bagian 8 wajib.
- **Lingkungan harus realistis**, kecuali user meminta gaya lain. Baca `references/lingkungan-realistis.md` sebelum membuat atau memperbaiki tempat.
- Lihat sendiri setiap potongan di keempat layar sebelum mengirim, dan sebutkan kekurangan yang tersisa.
- Tubuh tokoh lengkap dan wajar di lantai dan dinding.
- Kirim MP4 + WAV. DXV hanya kalau diminta.
- Jangan menyembunyikan benda latar yang sudah ada tanpa bertanya.

Untuk cerita anak dan edukasi (untuk proyek lain, tanyakan sasaran penonton dan gayanya):
- Mendidik. Tidak ada teks di layar; penjelasan hanya lewat suara.
- Yang diucapkan harus sedang terlihat di 3D saat itu juga. Benda datang dari jauh dan lewat di samping penonton, tidak muncul mendadak.
- Tokoh yang bicara menggerakkan mulut. Bunyi yang disebut narator harus terdengar jelas.
- Momen penting (misalnya "Katupnya terbuka") diberi waktu, tidak buru-buru.
- User merekam suara sendiri di Google AI Studio. Beri naskah, saran suara, gaya bicara, dan jeda sekitar 2 detik antarparagraf.

## Alur kerja

Buat folder proyek sendiri dan jalankan semua perintah dari dalamnya. `S` = folder `scripts` skill ini.

1. **Cerita.** Tulis `proyek.json`:
   ```json
   {"durasi": 68, "fps": 30, "ruang": {"lebar": 8, "tinggi": 4.5, "mata": 1.2},
    "narasi": [[1.8, "Halo! Aku Eri.", 0, 4.84, 1]]}
   ```
   Isi narasi: mulai (detik), kalimat, potong dari, potong sampai (detik di rekaman), tempo. Sebelum rekaman ada, isi `narasi` dengan `[]`.
2. **Naskah** untuk user. Contoh format: `assets/contoh-sel-darah/naskah_voice_over.md`.
3. **Suara.** `python S/narasi.py rekaman.wav` memotong, menaruh di waktunya, memperingatkan kalimat yang bertabrakan, dan membuat `audio/bibir.npy` untuk gerak mulut. Musik dan efek: taruh campurannya di `audio/latar.wav` sebelum perintah ini. Cara membuat musik, detak, dan efek dengan numpy ada di `assets/contoh-sel-darah/suara.py`.
   Rekam dan ukur suara **sebelum** mengunci waktu 3D, karena panjang kalimat menentukan panjang adegan.
4. **Adegan.** Salin `assets/adegan_dasar.py` jadi `adegan.py`. Kamera, kabut, dan render ada di `scripts/rig.py`. Seluruh adegan ditentukan oleh `update(t)`.
5. **Cek murah dulu**, dari yang tercepat:
   ```bash
   blender -b --factory-startup -P adegan.py -- --frames 1-2040x170 --scale 0.35 --out uji
   python S/susun.py lembar uji uji.png      # lihat gambarnya
   python S/susun.py cek uji                 # kelima sudut harus "cocok"
   ```
6. **Pratinjau** untuk user: `--frames 1-2040x2 --scale 0.35 --out pratinjau`, lalu `python S/susun.py pratinjau pratinjau pratinjau.mp4`. Jalankan render di latar belakang.
7. **Kirim.** Setelah berkas jadi, jalankan `cek_ukuran.py`. `python S/susun.py mp4 pratinjau hasil` (cepat, kualitas uji coba) atau render `--frames 1-2040 --scale 1 --out final` lalu `mp4`/`dxv`. Mintalah persetujuan sebelum render penuh karena lamanya berjam-jam.

Blender 5.3: di Windows biasanya `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`; di perangkat lain cari dulu letaknya. Python butuh `numpy scipy pillow`, dan `ffmpeg` harus bisa dipanggil dari terminal. Render selalu di latar belakang; jendela Blender milik user jangan disentuh.

## Aturan supaya sudut menyambung

Keempat kamera berbagi satu titik mata, jadi sudut cocok selama warna tiap titik hanya bergantung pada posisi dan jarak sebenarnya.

- Kabut memakai View Distance dan arah pandang (`rig.add_fog`, `rig.fog_world`), bukan kedalaman kamera.
- Hindari efek layar: bloom, raytracing layar, depth of field, motion blur, vignette, dan bahan yang menghadap kamera. Hasilnya beda di tiap kamera.
- Isi juga ruang di belakang penonton, sekitar 30–50 m, karena lantai melihat ke sana.
- Beri ruang kosong minimal 3 m di sekitar penonton, dan jauhkan benda dari garis pandang ke wajah tokoh.
- Jangan taruh wajah atau benda penting tepat di sudut.
- Tokoh atau benda tegak yang turun ke lantai atau keluar ke dinding akan **melar**. Sebelum merender layar samping yang memuatnya, baca `references/lantai-dinding.md`: cara membuat tubuh lengkap dan wajar, pijakan kaki, dan daftar periksa.
- Kalau skill Blender umum menyarankan bloom, pantulan layar, depth of field, atau framing kamera, aturan di sini yang dipakai: saran itu ditujukan untuk satu kamera biasa.

## Melapor ke user

Jujur soal kualitas: file berukuran 4K yang diperbesar dari render kecil bukan 4K asli. Suara tidak bisa kamu dengar, jadi minta user menilainya. Katakan bahwa hasil belum dicoba di proyektor sampai user mencobanya. Pakai angka waktu dari log render, bukan tebakan (patokan ada di `references/pelajaran.md`).

## Film dengan kamera biasa

Adegan yang sudah ada tidak perlu dibangun ulang dengan `rig.py`. `scripts/sisi_ruangan.py` merender kiri, lantai, dan kanan dari kamera depan yang sama, untuk lensa apa pun, tanpa mengubah skrip klipnya. Buram fokus boleh dipakai di sini karena bukaannya ikut disamakan. Cara lengkap di `references/lantai-dinding.md`.

## File lain

- `references/lingkungan-realistis.md`: standar tempat yang realistis: susunan, bahan, air, tanaman, cahaya, dan daftar periksa.
- `references/lantai-dinding.md`: wajib sebelum layar samping yang memuat tokoh. `scripts/sisi_ruangan.py` (render), `scripts/lantai_wajar.py` (proporsi tubuh), `scripts/periksa.py` (lembar pemeriksaan) dipakai dari sana.
- `references/animasi-tokoh.md`: badan, tangan, kaki, wajah, kain, dan benda yang dipegang. `scripts/cek_gerak.py` mencari lompatan, pergelangan patah, telapak dan benda melayang.
- `references/kamera-cerita-kerja.md`: kamera, kesinambungan, transisi, suara, trailer, cara kerja, dan daftar periksa akhir.
- `scripts/cek_ukuran.py`: pemeriksaan wajib berkas akhir.
- `references/pelajaran.md`: baca sebelum membuat adegan baru atau saat ada revisi. Berisi keluhan yang pernah muncul, penyebab, perbaikan, dan patokan waktu render.
- `scripts/pola_uji.py`: membuat pola uji A dan B beserta simulasinya di folder aktif. Pakai sebelum konten pertama kali diputar, atau saat arah layar diragukan.
- `assets/contoh-sel-darah/`: proyek lengkap "Petualangan Sel Darah". Ambil teknik dari `adegan.py`: kelas `Mouth` (gerak mulut), `swarm`/`feed` (ribuan benda lewat geometry nodes), `room_for` (benda menyingkir dari wajah), dan katup jantung. Kamera lantainya masih arah lama (tepi kanan = depan, diputar saat disusun), jadi untuk gambarnya pakai `susun.py --lantai-lama`. Proyek baru memakai `rig.py`.
