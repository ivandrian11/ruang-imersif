# Lantai dan dinding tanpa tubuh melar

Baca sebelum merender layar kiri, lantai, atau kanan yang memuat tokoh atau benda tegak di dekat kamera. Semua cara di sini sudah dipakai di trailer empat layar yang disetujui user (Desember 2026).

Isi: aturan, sebab melar, memilih cara, perintah, kesalahan yang pernah terjadi, urutan kerja, daftar periksa.

## Aturan

1. Tubuh di lantai dan dinding **lengkap dengan ukuran wajar**. Bukan melar, dan bukan dipudarkan ke gelap; keduanya pernah ditolak user.
2. Telapak kaki berpijak di tanah yang terlihat, tidak di dalam batu dan tidak melayang.
3. Pinggir lantai dan dinding tidak bergeser, supaya sudut ruangan tetap menyambung.
4. Nilai lantai **setelah disambung dengan layar depan**. Lantai yang dilihat sendirian hampir selalu tampak baik.
5. Angka sudut yang kecil hanya berarti tepinya cocok. Tubuh melar, tekstur salah tempat, dan air yang tampak seperti pasir tidak terbaca di angka itu, jadi gambarnya tetap harus dilihat.

## Sebab melar

Layar samping dihitung dari satu titik mata. Untuk tanah, air, dan pemandangan itu benar. Benda tegak yang dekat kamera ikut tertarik panjang begitu turun ke lantai atau keluar ke dinding. Contoh: `assets/contoh-melar-dan-wajar.jpg` (1 = biasa, 2 = `satukan`, 3 = `tegak`).

Pembetulannya: di sekitar tokoh, lantai meneruskan proporsi layar depan. Menjauh dari tokoh dan di pinggir, gambar berangsur kembali ke hitungan biasa.

## Memilih cara

| Keadaan | Cara | Biaya |
|---|---|---|
| Pemandangan saja, atau tokoh utuh di layar depan | Layar samping biasa | tidak ada |
| Kaki, batu, atau semburan sedikit turun ke lantai | `lantai_wajar.tegak()` | tanpa render tambahan |
| Tokoh dekat, tubuh lanjut jauh ke lantai | render `SISI=datar`, lalu `lantai_wajar.satukan()` | 1 gambar per bingkai |
| Tubuh atau kain keluar ke dinding | render `SISI=dkiri,dkanan`, lalu `lantai_wajar.dinding()` | 1 gambar per dinding |

Akibat sampingannya: garis lurus di tanah melengkung di daerah peralihan. Di rumput, pasir, batu, dan air tidak terlihat. Di ubin, papan, atau petak sawah terlihat, jadi pakai daerah sesempit mungkin atau atur kamera supaya tokoh utuh di layar depan.

`dinding()` hanya untuk tubuh yang **lanjut dari layar depan** ke dinding. Tokoh yang seluruhnya berdiri di dinding samping sudah wajar dengan hitungan biasa; kalau ikut digeser, ia malah membesar.

Kamera miring tetap menyambung, tetapi tanah ikut miring terhadap lantai ruangan. Lebih baik kamera mendatar dan komposisinya diatur dengan `shift_y`.

Lebih murah lagi: pilih gambar yang tokohnya sudah utuh di layar depan sejak merancang kamera.

## Perintah

`S` = folder `scripts` skill ini. Skrip klip tidak perlu diubah; ia cukup memanggil `bpy.ops.render.render()` dengan kamera perspektif dan `shift_x` 0.

```bash
SISI=left,floor,right,datar blender -b x.blend -P S/sisi_ruangan.py -P klip.py -- ...
```

Hasilnya `nama_left.jpg`, `nama_floor.jpg`, dan seterusnya di sebelah nama keluaran klip. Gambar yang sudah ada dilewati.

| Variabel | Guna |
|---|---|
| `SISI_BINGKAI=0,50` | hanya bingkai itu |
| `SISI_KAIT=berkas.py` | pembetulan yang hanya terlihat dari samping, dijalankan sekali |
| `SISI_ALFA=1` | tokoh saja, tembus pandang; benda bernama `LATAR` disembunyikan |
| `SISI_SKALA=2` | ukuran gambar dikali dua |
| `RUANG_LEBAR`, `RUANG_TINGGI`, `RUANG_DALAM` | ukuran ruangan dalam meter, bawaan 8, 4.5, 8. Pasang juga saat memakai `lantai_wajar`; untuk `periksa.py` pakai `--ruang 8,4.5,8` |

Variabel yang tertinggal dari render sebelumnya membuat render berikutnya salah tanpa pesan, jadi kosongkan dulu.

```python
import lantai_wajar as L                       # gambar = array float (n, n, 3)
d, m = L.jarak(lensa, shift_y)                 # lensa dan pergeseran kamera depan
hasil = L.tegak(lantai, d, v0=.30, v1=.85, tepi=.20, m=m)
hasil = L.satukan(lantai, datar, d, m)         # lantai + SISI=datar
hasil = L.dinding(kanan, dkanan, d, True, m)   # False untuk dinding kiri
```

Memilih angka `tegak`, semuanya bagian dari ukuran lantai:
- `v0` harus melewati telapak kaki. Kaki masih panjang berarti `v0` kurang besar.
- `v1` tempat kembali normal; terlalu dekat dengan `v0` membuat gambar terlipat (skrip akan menolak).
- `tepi` pinggir yang tidak digeser; kecilkan kalau tokoh dekat dinding.

Angka yang disetujui: orang mendorong batu .20/.80/.30 (lensa 18), semburan air .30/.85/.10 (lensa 30), tiga orang di pantai .18/.75/.10 (lensa 31), tiga orang di depan air terjun .17/.72/.24.

## Kesalahan yang pernah terjadi

| Yang terlihat | Sebab | Yang benar |
|---|---|---|
| Leher, tangan, kaki, kendi memanjang di lantai | hitungan sinar biasa | `tegak` atau `datar` + `satukan` |
| Tokoh tampak rebah di dinding | sama, di dinding | `dkiri,dkanan` + `dinding` |
| Tokoh berdiri di dalam batu | letak kaki tidak dicek | ukur titik kaki terhadap batu sebelum render |
| Celah di sudut bawah layar depan | satu lapisan gambar tidak ikut disusun di lantai | semua lapisan layar depan harus ada juga di samping |
| Sungai di dinding putus dari lantai | gambar jadi digeser seperti kertas datar | geser kamera atau hitung ulang sebagai kotak ruangan |
| Garis terang di sudut | kabut dua layar beda terang | ratakan beda halusnya di kedua sisi sudut |
| Retakan, bercak, permukaan saling menembus | hanya terlihat dari atas | periksa lantai dari dekat; betulkan lewat `SISI_KAIT` |
| Air tampak seperti pasir | kilau terlalu rapat di atas air | kurangi kilau sampai warna air tetap terbaca |
| Ombak menyapu lantai dalam 0,4 detik | gerak wajar di layar depan terlalu cepat di lantai seluas ruangan | pelankan; nilai di simulasi ruangan |
| Semburan air seperti gelembung | tetes terlalu besar dan seragam | satu badan air putih, tetes sangat halus, kabut |
| Kamera terasa terlalu cepat | dinilai dari pratinjau layar depan saja | nilai di empat layar atau simulasi ruangan |
| Pose atau tempat tokoh melompat | potongan gambar tanpa gerak penghubung | satu pengambilan, atau perlihatkan geraknya |

## Urutan kerja

1. Daftar tiap potongan: lensa, `shift_y`, siapa yang dekat kamera, siapa yang turun ke lantai atau keluar ke dinding. Pilih cara dari tabel.
2. Cek pijakan tiap tokoh.
3. Render uji 3-5 bingkai di keempat layar: awal, tengah, akhir, dan gerak terbesar. Hitung lamanya dari sini, jangan ditebak.
4. Lihat dengan `periksa.py`, betulkan, baru render penuh. Satu render pada satu waktu.
5. Susun, lalu periksa **setiap** potongan, bukan hanya yang dikoreksi user.
6. Jalankan `cek_ukuran.py` pada berkas akhir. Kirim pratinjau empat layar dan simulasi ruangan. Sebutkan sendiri kekurangan yang masih ada.

## Daftar periksa

```bash
python S/periksa.py lantai lihat.jpg 1,60,120 --depan "f/%04d_front.jpg" --sisi "f/%04d_{s}.jpg"
python S/periksa.py sudut lihat.jpg 1,60,120 --depan "jadi/%04d.jpg" --tumpuk "samping/%04d.jpg"
```

`--potong 0.3,0.5,0.7,0.9` memperbesar sebagian.

- [ ] Leher, tangan, kaki, kain, dan benda yang dipegang wajar di lantai dan dinding
- [ ] Telapak kaki menginjak tanah
- [ ] Sungai, jalan, pagar, garis pantai menyambung di semua sudut, termasuk kiri bawah dan kanan bawah
- [ ] Tidak ada celah hitam, garis terang, bercak, atau permukaan saling menembus
- [ ] Tekstur sesuai tempatnya
- [ ] Air tetap tampak seperti air; geraknya tidak terlalu cepat di lantai
- [ ] Gerak kamera nyaman di empat layar
- [ ] Tiap potongan dilihat di awal, tengah, dan akhir
- [ ] `cek_ukuran.py` menjawab `SEMUA COCOK`: depan 3840x2160; kiri 1920x1080, lantai 1920x1920, kanan 1920x1080 diputar 180 dalam satu berkas 1920x4080
