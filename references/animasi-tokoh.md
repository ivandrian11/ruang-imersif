# Animasi tokoh

Baca sebelum membuat atau memperbaiki gerak apa pun. **Tidak boleh ada gerak sembarangan atau cacat.** User sudah berkali-kali menemukan sendiri tangan patah, benda melayang, dan kaki masuk batu; tugasmu menemukannya lebih dulu.

## 1. Sebelum menggerakkan

1. Baca seluruh keterangan adegan. Catat setiap tindakan, benda, letak, dan perasaan, lalu centang satu per satu di gambar uji. Yang sengaja tidak dibuat, katakan ke user.
2. Buat hanya gerak yang dipakai adegan. Jangan menambah isyarat yang tidak ada di naskah.
3. Untuk setiap tokoh jawab: ia bereaksi terhadap apa, di mana letaknya, dan apakah badan, mata, serta benda yang dipegang mengarah ke sana? Jangan memutar tokoh menjauh dari sebabnya hanya supaya benda terlihat; pindahkan lengan atau kamera.

## 2. Badan

- Tenaga terlihat: ancang-ancang, tekanan, lalu lepas. Berat bertumpu di kaki yang benar. Orang yang mendorong tetap mendorong sambil bicara.
- Kemiringan badan masuk akal terhadap tumpuan dan arah tarikan. Leher tidak menekuk atau memanjang tak wajar.
- Diam pun hidup: napas, kedip, pergeseran kecil. Kiri dan kanan tidak seperti cermin.
- Gerak tidak melompat. Tokoh melangkah, berputar, dan mengangkat dengan terlihat.

## 3. Tangan dan lengan

- Benda benar-benar menyentuh **kulit** telapak dan jari. Ukur ke permukaan mesh, karena jarak ke tulang menyembunyikan celah 3-4 cm. Tutup tiap jari sampai menyentuh, lalu benda mengikuti tangan.
- Pergelangan menekuk sekitar 10-20 derajat saat memegang, tidak lebih dari 40. Biarkan telapak mengikuti lengan bawah.
- Siku menekuk ke arah yang benar, punya bentuk siku, dan lipatannya tidak saling menembus.
- Jari rileks dan berbeda-beda, bukan telapak rata. Lengan yang menunjuk lurus.
- Periksa bentuk tangan **gambar demi gambar saat berpindah**, bukan hanya awal dan akhir. Jari selesai membentuk sebelum lengan bergerak.
- Kalau user mengeluhkan satu bagian, periksa seluruh lengan dan bajunya.

## 4. Kaki

- Telapak rata di permukaan yang masuk akal, tidak melayang, tidak masuk batu, tidak meluncur saat menapak.
- Panjang langkah sesuai kecepatan pindahnya.

## 5. Wajah dan bicara

- Siapa pun yang bersuara tampak membuka mulut, termasuk orang di latar.
- Raut sesuai kalimat, **termasuk beberapa detik sebelum dan sesudahnya**. Model yang wajah dasarnya sedikit tersenyum harus diberi raut cemas atau sedih secara jelas.
- Mata melihat ke lawan bicara atau benda yang dibahas. Ada kedipan.

## 6. Kain dan aksesori

- Kaki, lutut, dan lengan tidak menembus kain. Ketiak tidak seperti sayap kelelawar. Lengan baju tidak menganga di pergelangan.
- Kain jatuh dan bergerak menurut berat dan arah gerak; saat jongkok menutup lutut, tidak mengembang seperti payung.
- Tas dan selendang menggantung menurut gravitasi.

## 7. Benda

- Penanganan ditunjukkan utuh: dilihat, diraih, diangkat, dipindah, diletakkan. Ukurannya cocok dengan tempatnya.
- Ganjal benar-benar mengganjal, kait melingkari, tali tegang saat ditarik. Tidak ada benda yang menembus benda lain atau menggantung sendiri.
- Cairan tidak menembus wadah, mengalir dari bibirnya, dan jumlahnya konsisten.
- Bentuk dan keadaan benda sama di semua potongan.

## 8. Alat pemeriksa

```bash
blender -b adegan.blend --python-exit-code 1 -P S/cek_gerak.py -- --dari 1 --sampai 240 --tanah NAMA_TANAH
```

Melaporkan tulang yang melompat, pergelangan terlalu menekuk, dan telapak melayang atau tertanam; dengan `--benda` juga benda yang tidak bertumpu. Alat ini **penyaring, bukan bukti**: lompatan yang memang melompat akan ikut dilaporkan, sedangkan jari cacat, kain tembus, dan pegangan longgar hanya ketahuan dengan mata.

Lalu lihat sendiri, diperbesar:
- [ ] tangan, pergelangan, siku, ketiak dari kamera penonton
- [ ] benda yang dipegang dari tiga arah
- [ ] telapak kaki terhadap tanah
- [ ] kain saat gerak paling besar
- [ ] mulut, mata, dan raut pada setiap kalimat
- [ ] gambar berurutan di setiap peralihan pose
- [ ] semua tindakan di naskah sudah ada, tidak ada tambahan yang tak beralasan

Lembar berisi gambar kecil bukan pemeriksaan.
