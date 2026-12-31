# Pelajaran dari proyek sebelumnya

## Keluhan user dan perbaikannya

| Keluhan | Penyebab | Perbaikan |
|---|---|---|
| "Edukasinya mana?" | Hanya terbang melewati benda | Tokoh pemandu, narasi, dan benda yang dijelaskan benar-benar ada |
| Tidak mau caption | Teks di layar | Hanya suara |
| Mulut tidak bergerak | Wajah statis | `bibir.npy`: buka/tutup dari kekerasan suara, lebar dari spektrum; tambah kedipan |
| "Katupnya terbuka" buru-buru | Kalimat dan gerak terlalu rapat | Tempo 0,72, laju melambat sebelumnya, gerak membuka sekitar 3 detik |
| Jantung muncul mendadak | Benda diperbesar di tempat | Datang dari jauh sekitar 4 detik, lalu lewat di dinding samping |
| Suara jantung tidak terdengar | Hanya nada rendah, tertutup musik | Tambah nada di atas 150 Hz, kecilkan musik, beri 2 detik hanya detak |
| Lantai salah arah | Ditebak dari denah | Bandingkan dengan konten yang sudah jalan di ruangan; tepi atas = depan |

## Masalah teknis

- WAV dari AI Studio bisa punya header salah. `narasi.py` membacanya lewat ffmpeg.
- Tepi lantai di File 2 tidak menyambung dengan panel di atas dan bawahnya. Itu benar; sambungan baru terlihat di ruangan.
- `update(t)` tidak boleh bergantung pada frame sebelumnya. Kalau posisi satu benda dipakai benda lain, hitung dulu dalam `update` yang sama. Tanpa ini, gambar uji yang berjarak dan render yang dilanjutkan bisa berbeda.
- Render yang terputus dilanjutkan dengan perintah yang sama; gambar yang sudah ada dilewati. Setelah adegan berubah, pakai folder keluaran baru atau render ulang rentang yang berubah.
- Konvolusi panjang dengan `np.convolve` sangat lambat; pakai `uniform_filter1d` atau `fftconvolve`.
- Benda lewat terlalu dekat atau menutupi wajah: kecilkan yang berada di kerucut antara mata dan wajah.

## Patokan waktu (Intel Arc bawaan, adegan sel darah, 4 kamera)

| Pekerjaan | Lama |
|---|---|
| Gambar uji, skala 0,35 | sekitar 1,8 dtk per momen |
| Pratinjau 68 detik, 15 fps, skala 0,35 (1.020 momen) | sekitar 30 menit |
| Resolusi penuh | sekitar 5,7 dtk per momen; 68 detik 30 fps sekitar 3,2 jam + penyusunan (perkiraan, belum pernah dijalankan utuh) |
| Ruang disk resolusi penuh | sekitar 32 GB PNG untuk 68 detik (perkiraan) |

## Belum terbukti

- Belum dicoba di proyektor dan Resolume yang sebenarnya.
- Ukuran ruangan dan tinggi mata belum dikonfirmasi. Jumlah tinggi pada denah user 6210, sedangkan jumlah bagiannya 6240.

## Ilusi benda keluar dari layar (uji paus)

- Gambar lantai, dinding samping, dan bingkai harus tepat di permukaan aslinya (z=0, x=±lebar/2, y=lebar/2). Hanya makhluk yang ditaruh di antara permukaan itu dan penonton.
- Yang meyakinkan mata: makhluk menutupi bingkai, bayangan lembut di lantai asli, dan gerak mendekat perlahan. Bayangan dihitung sendiri di grid lantai karena bayangan EEVEE dimatikan.
- Tengah badan makhluk besar sekitar 1,7 m supaya tidak terpotong tepi atas; tidak ada proyeksi di plafon.
- Ilusi hanya tepat dari titik mata. Cek dari pinggir dengan `susun.py ... --mata=2.6,-2,1.2 --lihat 0,3,1.4`.
- `susun.py cek` akan melapor SALAH karena lantai dan bingkai memang beda warna di sudut. Render ulang beberapa momen dengan `CEK_SUDUT=1` (menyembunyikan ruangan), lalu cek yang itu.
- Contoh lengkap: `assets/contoh-ilusi-paus/adegan.py`.

## Adegan realistis (hiu)

- User menolak gaya kartun untuk konsep ini ("buat hyper realistik"). Pakai model jadi bertekstur dengan lisensi jelas (CC0/CC BY) dan pindaian Poly Haven; unduhan Sketchfab harus dari akun user, pilih "Original format".
- Dua proses Blender yang mulai bersamaan berebut menyusun shader (3 menit). Mulai satu dulu, beri jeda sekitar 75 detik.
- Batu pindaian sampai 1,3 juta segitiga: ringankan ke 90 ribu dulu dan simpan sebagai .blend.
- Siklus renang dan pose rahang dipanggang ke posisi titik (.npz), lalu badan dibengkokkan mengikuti jalur.
- Retakan meyakinkan bila jangkauannya tidak rata, garis menipis ke ujung, dan sebagian cincin hilang. Pola melingkar penuh terlihat seperti sarang laba-laba.
- `from laut import *` tidak membawa nama berawalan garis bawah.

## Trailer film legenda empat layar (Desember 2026)

- User kecewa kalau menemukan kekurangan sendiri. Versi 5 dikirim dengan angka sudut bagus, tetapi user masih menemukan lima kekurangan karena tiap potongan tidak dilihat dari dekat. Sejak itu: lihat setiap potongan di empat layar sebelum mengirim.
- Tubuh melar, pijakan, dan celah antar layar: `lantai-dinding.md`.
- Perkiraan waktu yang berubah-ubah mengganggu user. Uji beberapa gambar tiap adegan sebelum menyebut jam selesai, dan ingat laptop melambat sampai tiga kali saat baterai hampir habis serta berhenti kalau tertidur.
- Simpan gambar lama sampai versi baru disetujui, lalu tawarkan penghapusannya. Penghapusan permanen selalu minta izin.
- Kalau hanya satu potongan yang dikoreksi, render potongan itu saja; tanyakan dulu apakah potongan sejenis perlu ikut diubah.
- Adegan banyak tanaman dengan kamera diam: render latar sekali, lalu tokoh dan air per gambar, disusun berlapis (100 detik per gambar menjadi sekitar 5).
- Simulasi ruangan membantu user menilai. Cahaya tiap petak layar dirender sekali, lalu video apa pun tinggal ditempel. Tawarkan juga versi tanpa penonton.
