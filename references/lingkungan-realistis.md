# Lingkungan realistis

Baca sebelum membuat atau memperbaiki tempat: desa, hutan, pantai, laut, gua, kota, dan sebagainya. **Lingkungan harus realistis**, kecuali user meminta gaya lain. Patokan tampilan yang disetujui: `assets/contoh-lingkungan-realistis.jpg`.

Isi: riset, susunan tempat, bahan, air, tanaman, cahaya, tokoh di dalamnya, hemat render, jebakan, daftar periksa.

## 1. Riset dulu

- Tempat sungguhan: kumpulkan foto, ukuran, arah, bentuk batu, jenis tumbuhan, warna air, dan jam cahayanya. Tulis di berkas riset beserta sumbernya; pisahkan fakta dari dugaan.
- Foto atau video milik user mengalahkan sumber lain.
- Semua tempat dalam satu proyek harus setara. Bandingkan tempat baru berdampingan dengan tempat yang sudah disetujui.
- Bahan jadi dan hasil pindai hanya yang lisensinya jelas (CC0 atau CC BY); catat sumbernya.

## 2. Susunan tempat

- Setiap benda punya alasan ada di situ. Jangan menebar batu, rumput, atau bendera secara acak, dan jangan mengulang benda yang sama terlalu sering.
- Baca semua adegan yang memakai tempat itu dulu, lalu cek letak bendanya dari titik kamera setiap adegan.
- Semua benda bertumpu. Batu sedikit tertanam, pohon berakar di tanah, tidak ada yang melayang di lereng atau tumbuh di dinding tebing curam.
- Jalan mengarah ke suatu tempat dan tampak dilalui: tanah lebih padat, jejak, rumput menipis di tepinya.
- Jalur jalan tokoh bebas dari benda.
- Orang di latar punya kegiatan yang masuk akal dan berdiri di tempat yang wajar.
- Ruang yang terlihat dari layar samping dan lantai ikut diisi, bukan hanya yang di depan kamera.

## 3. Bahan

Yang membuat permukaan tampak nyata adalah variasi yang punya sebab, bukan tekstur beresolusi tinggi saja.

| Benda | Yang harus ada | Yang membuatnya tampak palsu |
|---|---|---|
| Kayu dan bambu | serat mengikuti arah batang, warna tiap batang berbeda, noda, bagian aus di tempat dipegang atau diinjak, lumut dekat air | serat satu arah untuk semua batang, penampang bersudut |
| Batu | warna khas daerahnya, bintik mineral, noda, lumut di sebagian sisi atas, gelap di bagian basah | retakan yang sama di semua batu, relief terlalu kuat (tampak seperti sisik) |
| Tanah dan pasir | campuran butir, kerikil lepas, peralihan lembut antarjenis | satu tekstur berulang, batas lurus |
| Tanah kering | retakan hanya di dasar sungai atau kolam yang mengering, menghilang berangsur di tepi | retakan di lereng, jalan, atau dekat bangunan |
| Gerabah | tanah liat bakar yang tidak mengilap | oranye mengilap dengan bercak putih |
| Anyaman, atap, tali | dibuat sebagai bentuk sungguhan untuk gambar dekat | gambar datar pada kotak ("kayak minecraft") |

- Beri warna acak **per benda**, dan geser corak tiap benda supaya tidak kembar.
- Tepi tajam sempurna tidak ada di alam; bulatkan sedikit.
- Relief halus lebih meyakinkan daripada relief kuat.

## 4. Air

- Air dalam pekat, tepi dangkal bening. Beri bekas basah di pinggir.
- Kecepatan arus, ombak, dan surut harus wajar, juga saat dilihat di lantai seluas ruangan.
- Air terjun: badan putih, serat turun yang berubah-ubah, buih di kaki, kabut halus.
- Cipratan besar: satu badan air putih, tetes sangat halus, kabut. Bukan bola-bola sebesar gelembung.
- Aliran mengikuti bentuk medan, tidak menembus batu, dan berujung di suatu tempat.
- Jumlah air konsisten dengan ceritanya di setiap adegan dan setiap layar.

## 5. Tanaman

- Bentuk daun sesuai jenisnya, berukuran wajar, banyak, dan bersusun. Daun besar bersudut dan batang pucat polos langsung tampak palsu.
- Beberapa jenis, beberapa umur, warna tiap helai berbeda, ada yang kering atau robek.
- Kulit kayu punya alur, bercak, dan lumut di satu sisi.
- Dekat kamera memakai model rinci, yang jauh model ringan. Cek peralihannya saat kamera bergerak.

## 6. Cahaya dan udara

- Satu sumber utama yang jelas arahnya, ditambah cahaya langit sebagai pengisi. Semua layar memakai cahaya yang sama.
- Kabut jarak yang tipis membuat tempat terasa luas; hitung dengan jarak sebenarnya supaya sudut tetap menyambung.
- Jaga tokoh tidak terlalu terang dibanding tempatnya.
- Pergantian waktu dibuat bertahap: warna, arah bayangan, dan terang berubah bersama.
- Tawarkan 2-4 pilihan cahaya dalam satu gambar perbandingan sebelum render panjang.

## 7. Tokoh di dalamnya

- Telapak kaki menekan tanah yang rata, bukan celah batu.
- Tangan benar-benar menyentuh yang dipegang. Ukur ke kulit, bukan ke tulang.
- Kulit wajah halus dan hidup: kilap lembut, bibir dan alis alami, pantulan di mata. Pori kasar dan bercak merah pernah ditolak user.
- Kain mengikuti gerak badan, tanpa kaki yang menembus.

## 8. Tetap ringan

- Latar dengan kamera diam dan banyak tanaman: render sekali, lalu tokoh dan air per gambar, disusun berlapis.
- Bayangan dan daun biasanya beban terbesar. Ukur dulu sebelum mengurangi.
- Sebar tanaman dan kerikil sebagai salinan (instance), bukan jaring baru.
- Setelah meringankan, bandingkan gambar lama dan baru. Kalau bedanya terlihat, jangan dipakai tanpa izin user.

## 9. Jebakan Blender (EEVEE)

- `Random Per Island` selalu 0 di EEVEE, jadi semua daun satu warna. Simpan angka acak sebagai atribut.
- Air yang hampir pekat dengan transparansi acak menimbulkan bintik berkedip. Buat bagian dalamnya pekat penuh.
- Raytracing layar mematahkan pantulan air di sudut antar layar; matikan.
- Memori dan resolusi bayangan yang kurang membuat sebagian bayangan hilang.
- Permukaan yang saling menembus sering hanya terlihat dari lantai.

## 10. Daftar periksa

- [ ] Sudah dibandingkan dengan foto tempat asli dan dengan tempat lain yang disetujui
- [ ] Tidak ada benda melayang, tertanam aneh, atau saling menembus
- [ ] Tidak ada corak berulang atau benda kembar yang mudah dikenali
- [ ] Skala benar terhadap tokoh: pintu, tangga, pagar, daun, kerikil
- [ ] Bahan tetap meyakinkan di gambar paling dekat
- [ ] Air wajar bentuk, warna, dan kecepatannya
- [ ] Keadaan tempat sesuai urutan cerita
- [ ] Bagus saat bergerak, tidak berkedip; lihat gambar berurutan, bukan hanya satu
- [ ] Dilihat di keempat layar

Untuk tubuh tokoh di lantai dan dinding, lanjut ke `lantai-dinding.md`.
