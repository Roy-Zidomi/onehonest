# PRD OneHonest

> AI results anyone can dispute. One honest node is enough.

Versi 1.0, 28 Desember 2026. Jaringan: Base Sepolia (testnet). Isi sama dengan versi Word.

## 1. Ringkasan

**OneHonest membuat hasil AI bisa digugat, dan smart contract dapat memutuskan siapa yang benar tanpa menjalankan ulang modelnya.** Satu node menjalankan model dan memasang hasilnya beserta jaminan. Siapa pun dapat menggugat. Sengketa dipersempit selangkah demi selangkah sampai tersisa 32 perkalian, lalu kontrak menghitungnya sendiri.

Akibatnya, hasil palsu tertangkap selama ada **satu** pengawas jujur yang memeriksa dan menggugat tepat waktu. Tidak perlu mayoritas yang jujur.

Proyek ini dibangun satu orang sebagai portofolio software engineer. Repo, kontrak, dan rilisnya berdiri sendiri, terpisah dari PayOnPass. Seluruh transaksi memakai token uji di Base Sepolia.

> **Posisi yang jujur.** Fault proof untuk AI bukan penemuan baru; opML dan Verde sudah membahasnya lebih dulu [[S1]](https://arxiv.org/pdf/2401.17555) [[S3]](https://arxiv.org/pdf/2502.19405). Nilai proyek ini ada pada implementasi yang kecil, lengkap, dan bisa diperiksa: aritmetika bilangan bulat, langkah akhir yang benar-benar dihitung kontrak, tiga implementasi yang saling menguji, dan demo kecurangan yang bisa dicoba siapa pun.

Dokumen ini meminta persetujuan atas empat hal:

1. Ruang lingkup MVP dan V1 (bagian 5).
2. Aturan sengketa dan aritmetika (bagian 8).
3. Aturan jaminan dan tenggat (bagian 9).
4. Syarat lulus tiap fase (bagian 14).

## 2. Masalah dan peluang

### 2.1 Masalah

Pengguna AI menerima jawaban tanpa bukti bahwa model yang dijanjikan benar-benar dijalankan. Penyedia bisa memakai model lebih murah, mengubah keluaran, atau membuat kesalahan perangkat keras tanpa ketahuan.

Smart contract menghadapi masalah yang lebih berat. Ia tidak mampu menjalankan model, tetapi mungkin harus memindahkan dana berdasarkan hasilnya.

### 2.2 Pilihan yang sudah ada

| Pendekatan | Kekuatan | Batasan | Sikap OneHonest |
|---|---|---|---|
| Bukti kriptografis (zkML) | Benar tanpa perlu pengawas | Mahal. Dua sistem pertama di benchmark Inference Proofs dilaporkan menambah biaya serving 1.317 dan 62.160 kali [[S6]](https://cryptobriefing.com/inference-proofs-verifiable-ai-benchmark). | Tidak dipakai |
| opML | Fault proof di atas VM, dengan beberapa fase [[S1]](https://arxiv.org/pdf/2401.17555). Model MNIST dilaporkan selesai dalam 2 detik di VM [[S2]](https://ethresear.ch/t/opml-optimistic-machine-learning-on-blockchain/16234). | Versi satu fase menjalankan seluruh model di VM dengan memori terbatas [[S1]](https://arxiv.org/pdf/2401.17555). | Memakai idenya, tetapi menyengketakan operasi tensor langsung, tanpa VM CPU |
| Verde | Sengketa menyempit sampai satu operator, dengan operator floating point yang hasilnya sama di berbagai perangkat [[S3]](https://arxiv.org/pdf/2502.19405) | Urutan operasi floating point harus dikendalikan [[S3]](https://arxiv.org/pdf/2502.19405). | Memakai bilangan bulat, sehingga urutan penjumlahan tidak memengaruhi hasil |
| TAO | Menerima selisih floating point dalam batas toleransi [[S4]](https://arxiv.org/pdf/2510.16028) | Perlu menentukan toleransi yang aman. | Tanpa toleransi: hasil sama persis atau salah |
| Suara mayoritas | Sederhana | Gagal bila mayoritas berkolusi. | Cukup satu pengawas jujur |

### 2.3 Mengapa memakai blockchain

Protokol sengketa membutuhkan wasit yang tidak memihak, tidak bisa dimatikan salah satu pihak, dan mampu memegang jaminan. Smart contract cocok untuk peran itu. Bila kedua pihak sudah mempercayai wasit yang sama, server biasa lebih murah dan cukup memakai mesin eksekusi dari proyek ini.

## 3. Tujuan, batasan, dan ukuran sukses

### 3.1 Tujuan

- Klaim palsu selalu kalah bila ada satu pengawas jujur yang merespons tepat waktu.
- Pengklaim jujur yang merespons tepat waktu tidak pernah kalah.
- Setiap sengketa berakhir dalam batas waktu yang diketahui sejak awal.
- Orang awam dapat melihat angka mana yang dipalsukan dan bagaimana kontrak menemukannya.

### 3.2 Yang tidak dikerjakan

- **Model besar.** Target terbesar adalah transformer kecil dengan sekitar 827 ribu parameter.
- **GPU dan floating point.** Keduanya mempersulit hasil yang identik dan tidak diperlukan untuk membuktikan protokol.
- **Privasi.** Bobot, input, dan output bersifat publik karena pengawas harus bisa menghitung ulang.
- **Menilai mutu jawaban.** Yang dibuktikan adalah “model ini menghasilkan output ini”, bukan “output ini benar atau baik”.
- **Mainnet dan uang sungguhan.** Kontrak belum diaudit.
- **Training.** Hanya inference.

### 3.3 Ukuran sukses

Angka berikut adalah target yang akan diukur. Hasil simulasi yang sudah ada dijelaskan di bagian 8.7.

| Ukuran | Target V1 | Cara mengukur |
|---|---|---|
| Klaim palsu yang lolos saat ada pengawas jujur | 0 dari ≥ 10.000 serangan acak dan semua serangan terarah | Harness serangan di chain lokal |
| Pengklaim jujur yang kalah | 0 dari ≥ 10.000 gugatan jahat | Harness yang sama |
| Perbedaan antar-implementasi | 0 pada ≥ 1 juta kasus acak | Differential test Rust, Python, Solidity |
| Langkah akhir di kontrak | ≤ 500 ribu gas | Laporan gas Foundry |
| Total satu sengketa MVP | ≤ 2,5 juta gas, kedua pihak | Laporan gas Foundry |
| Penurunan akurasi akibat bilangan bulat | ≤ 1 poin persentase pada MNIST | Bandingkan dengan model float |
| Pemahaman pengunjung | ≥ 4 dari 5 orang bisa menjelaskan demo setelah 2 menit | Uji pengguna |

## 4. Pengguna

| Peran | User story utama | Berhasil jika |
|---|---|---|
| Peminta | Saya ingin hasil model yang bisa dipakai kontrak saya tanpa mempercayai penyedianya. | Kontrak hanya membaca hasil yang sudah final. |
| Pengklaim | Saya ingin dibayar untuk menjalankan model dan tidak kalah oleh gugatan asal-asalan. | Node merespons otomatis dan jaminan kembali. |
| Pengawas | Saya ingin memeriksa klaim dan mendapat imbalan bila menemukan kecurangan. | Node menghitung ulang, menggugat, dan menang tanpa campur tangan manusia. |
| Developer lain | Saya ingin memakai mesin dan kontrak ini di aplikasi saya. | Integrasi cukup lewat satu interface Solidity. |
| Peninjau portofolio | Saya ingin melihat kemampuan orang ini dalam dua menit. | Demo dan alasan desain mudah dipahami. |

## 5. Ruang lingkup rilis

**P0** wajib untuk MVP, **P1** untuk V1, **P2** setelah V1.

| Area | MVP (P0) | V1 (P1) | Nanti (P2) |
|---|---|---|---|
| Model | MLP pengenal angka 784–128–10 | Transformer karakter kecil, sampai 32 token | Konvolusi, model lebih besar |
| Operasi | Fully connected dengan clamp | Tiga primitif umum: Map, Reduce, Gather | Akselerasi GPU bilangan bulat |
| Sengketa | Tiga fase, banyak penggugat paralel | Semua primitif, pengaturan gas | Bukti zk untuk langkah akhir |
| Node | Pengklaim, pengawas, mode curang | Canary, ketahanan terhadap spam | Pasar pengklaim |
| Tampilan | Penjelajah sengketa | Demo teks dan verifikasi mandiri | Dashboard publik |
| Integrasi | Kontrak dapat membaca hasil final | Interface dan contoh aplikasi | Jenis tugas baru di PayOnPass |

> **Bila waktu terbatas, berhentilah di MVP.** MLP sudah menguji seluruh gagasan sulitnya: determinisme, tiga fase sengketa, dan langkah akhir di kontrak. Transformer menambah kelengkapan, bukan membuktikan ulang idenya.

## 6. Alur produk

### 6.1 Tanpa sengketa

1. Pemilik model mendaftarkan komitmen bobot dan program, serta lokasi filenya.
2. Peminta mengirim input dan biaya. Input disimpan on-chain agar semua orang dapat memeriksanya.
3. Pengklaim menjalankan model, lalu memasang output, komitmen jejak perhitungan, dan jaminan.
4. Pengawas menghitung ulang. Bila sama, tidak ada yang perlu dilakukan.
5. Setelah masa gugat lewat, hasil menjadi final dan pengklaim dibayar.

### 6.2 Dengan sengketa

Pengawas yang menemukan perbedaan memasang jaminan dan membuka sengketa. Kedua node lalu bergiliran sampai tersisa satu langkah kecil yang bisa dihitung kontrak.

```mermaid
flowchart LR
  M["Seluruh model<br>101.632 perkalian, 2 operasi"] --> A["Fase A<br>1 operasi"] --> B["Fase B<br>1 dari 128 keluaran"] --> C["Fase C<br>1 dari 25 potongan"] --> K["Kontrak menghitung<br>32 perkalian"]
```

Angka untuk model MVP bila lapisan pertama yang dipalsukan.

### 6.3 Status klaim

| Status | Arti | Berikutnya |
|---|---|---|
| Diminta | Input dan biaya sudah masuk | Diklaim, atau Batal bila tenggat lewat tanpa klaim |
| Diklaim | Hasil terpasang, masa gugat berjalan | Final, Disengketakan |
| Disengketakan | Minimal satu sengketa masih terbuka | Final bila semua sengketa dimenangkan pengklaim dan masa gugat lewat; Gugur bila satu saja kalah |
| Final | Hasil boleh dipakai kontrak lain | Tidak berubah lagi |
| Gugur | Klaim terbukti salah atau pengklaim tidak merespons | Biaya kembali ke peminta |
| Batal | Tidak ada klaim sampai tenggat | Biaya kembali ke peminta |

Masa gugat tetap berjalan selama ada sengketa. Kontrak lain hanya boleh memakai hasil berstatus Final, dan interface menolak membaca status lainnya.

## 7. Kebutuhan fungsional

Kebutuhan tanpa test yang lulus dianggap belum selesai.

### 7.1 Model

| ID | Pri | Kebutuhan | Kriteria terima |
|---|---|---|---|
| MDL-1 | P0 | Mendaftarkan model dengan komitmen bobot, program, dan lokasi file. | File yang diunduh menghasilkan komitmen yang sama. Model terdaftar tidak bisa diubah. |
| MDL-2 | P0 | Kompiler mengubah model PyTorch menjadi program bilangan bulat. | Operasi yang tidak didukung ditolak dengan pesan jelas. Risiko overflow ditolak saat kompilasi. |
| MDL-3 | P0 | Laporan akurasi float dan bilangan bulat. | Dihitung pada seluruh data uji, bukan sampel pilihan. |
| MDL-4 | P1 | Transformer karakter kecil. | Menghasilkan sampai 32 token secara greedy, sama di semua implementasi. |

### 7.2 Mesin eksekusi

| ID | Pri | Kebutuhan | Kriteria terima |
|---|---|---|---|
| ENG-1 | P0 | Mesin Rust menjalankan program secara deterministik. | Hasil identik di Linux x86, Linux ARM, dan macOS. |
| ENG-2 | P0 | Implementasi rujukan Python yang ditulis terpisah. | Tidak memakai kode Rust. Mengikuti SPEC.md saja. |
| ENG-3 | P0 | Komitmen jejak untuk setiap operasi. | Mengubah satu nilai mana pun mengubah komitmen akhir. |
| ENG-4 | P0 | Pembuat bukti untuk setiap giliran sengketa. | Bukti lolos di kontrak untuk setiap posisi, termasuk tepi dan padding. |
| ENG-5 | P1 | Eksekusi paralel dan SIMD. | Hasil sama dengan versi satu thread pada seluruh test. |
| ENG-6 | P1 | Jejak dihitung ulang per bagian bila tidak muat disimpan. | Memori puncak tercatat dan memiliki batas. |

### 7.3 Klaim

| ID | Pri | Kebutuhan | Kriteria terima |
|---|---|---|---|
| KLM-1 | P0 | Peminta mengirim input dan biaya. | Ukuran input dibatasi 1 KB dan harus cocok dengan bentuk input model. |
| KLM-2 | P0 | Pengklaim memasang output, jejak, dan jaminan. | Kontrak memeriksa bahwa output termasuk dalam jejak yang diklaim. |
| KLM-3 | P0 | Klaim menjadi final setelah masa gugat dan semua sengketa selesai. | Tidak bisa final saat ada sengketa terbuka. |
| KLM-4 | P0 | Kontrak lain membaca hasil final. | Membaca hasil yang belum final selalu gagal. |
| KLM-5 | P1 | Permintaan tanpa klaim dapat dibatalkan. | Biaya kembali penuh setelah tenggat. |

### 7.4 Sengketa

| ID | Pri | Kebutuhan | Kriteria terima |
|---|---|---|---|
| SGK-1 | P0 | Siapa pun dapat menggugat selama masa gugat. | Satu alamat satu sengketa per klaim, dengan jaminan. |
| SGK-2 | P0 | Sengketa berjalan dalam tiga fase. | Mengikuti 8.4. Setiap giliran memeriksa kecocokan dengan komitmen sebelumnya. |
| SGK-3 | P0 | Kontrak menghitung langkah akhir. | 32 perkalian, penjumlahan, dan Merkle proof diperiksa di Solidity. |
| SGK-4 | P0 | Nilai padding memiliki aturan sendiri. | Gugatan ke padding diputus dengan nilai kanonik, tanpa revert. |
| SGK-5 | P0 | Setiap pihak punya jatah waktu total. | Siapa pun dapat menutup sengketa yang jatah waktunya habis. |
| SGK-6 | P0 | Beberapa sengketa berjalan paralel dan independen. | Penggugat yang sengaja kalah tidak menghalangi penggugat lain. |
| SGK-7 | P0 | Satu kekalahan menggugurkan klaim. | Sengketa lain pada klaim itu ditutup dan jaminannya dibagi sesuai 9.2. |
| SGK-8 | P1 | Verifikasi langkah untuk Map, Reduce, dan Gather. | Setiap operasi transformer tersusun dari tiga primitif ini. |

### 7.5 Node

| ID | Pri | Kebutuhan | Kriteria terima |
|---|---|---|---|
| NOD-1 | P0 | Node pengklaim menjawab permintaan dan sengketa. | Berjalan tanpa campur tangan dari awal sampai final. |
| NOD-2 | P0 | Node pengawas menghitung ulang setiap klaim. | Menggugat otomatis bila berbeda, diam bila sama. |
| NOD-3 | P0 | Node dapat dihidupkan ulang di tengah sengketa. | Melanjutkan dari status kontrak tanpa giliran ganda. |
| NOD-4 | P0 | Mode curang untuk demo dan test. | Dapat memilih jenis kebohongan. Menolak berjalan di luar chain lokal dan testnet. |
| NOD-5 | P1 | Klaim canary menjaga pengawas tetap memeriksa. | Sekitar 5% klaim sengaja salah dan berhadiah tetap. |
| NOD-6 | P1 | Pengklaim bertahan saat banyak gugatan masuk. | 100 sengketa paralel terjawab sebelum jatah waktu habis. |

### 7.6 Tampilan dan integrasi

| ID | Pri | Kebutuhan | Kriteria terima |
|---|---|---|---|
| VIS-1 | P0 | Penjelajah sengketa menampilkan setiap penyempitan. | Pengunjung melihat operasi, keluaran, potongan, lalu angka yang dipalsukan. |
| VIS-2 | P0 | Pengunjung dapat memilih angka untuk dipalsukan. | Sengketa berjalan di lingkungan demo dan hasilnya sesuai pilihan. |
| VIS-3 | P1 | Demo teks dengan transformer. | Menunjukkan token mana yang berubah akibat satu angka palsu. |
| VIS-4 | P1 | Perintah untuk memeriksa klaim di komputer sendiri. | Satu perintah mengunduh, menghitung ulang, dan membandingkan. |
| INT-1 | P1 | Interface Solidity dan contoh aplikasi. | Aplikasi contoh memindahkan dana uji hanya berdasarkan hasil final. |

## 8. Desain teknis inti

Bagian ini menjadi dasar `SPEC.md` di repo. Bila kode dan spesifikasi berbeda, perbedaannya adalah bug.

### 8.1 Aritmetika

Semua perhitungan memakai bilangan bulat. Penjumlahan bilangan bulat tanpa overflow memberi hasil sama dalam urutan apa pun, sehingga SIMD dan banyak thread tetap aman.

```text
acc = bias + sum_k (x[k] - zx) * w[k]                 // int32
y   = clamp(((acc * m + 2^(s-1)) >> s) + zy, -128, 127) // int8
```

- `x`, `w`, dan `y` bertipe int8. Rentang `w` adalah −127 sampai 127.
- `acc * m` dihitung dalam int64. Pergeseran kanan mempertahankan tanda.
- ReLU dan clamp dilakukan lewat rentang keluaran, bukan operasi terpisah.
- Kompiler mewajibkan paling banyak 65.536 suku per penjumlahan dan nilai mutlak bias paling besar 2^24. Dengan batas itu, akumulator paling besar 2.139.160.576, masih di bawah batas int32.

### 8.2 Komitmen

Setiap tensor dipotong menjadi daun 32 byte, yaitu 32 nilai int8 atau 8 nilai int32, lalu disusun menjadi Merkle tree dengan keccak256. Hash daun dan hash simpul memakai awalan berbeda agar keduanya tidak bisa dipertukarkan.

Status `S_i` adalah akar dari tabel yang berisi akar semua tensor setelah operasi ke-i. Tabel awal `S_0` memuat bobot dan input. Setiap operasi mengisi tepat satu slot. Klaim memuat `S_N`, dan kontrak menghitung `S_0` sendiri dari model terdaftar dan input on-chain.

### 8.3 Program

Program adalah daftar operasi berurutan tanpa percabangan. Setiap entri berisi jenis operasi, slot input, slot output, bentuk tensor, dan parameter requantization. Pada transformer, langkah tiap token dibuka menjadi operasi biasa, sehingga tidak ada loop yang perlu disengketakan.

### 8.4 Tiga fase sengketa

Pada tiap ronde, pengklaim memasang nilai di titik-titik pembagi, sampai 16 bagian. Penggugat menunjuk bagian pertama yang ia anggap salah. Awal bagian itu dianggap disepakati dan akhirnya disengketakan.

| Fase | Yang dicari | Yang dipasang pengklaim | Ronde MVP | Ronde V1 |
|---|---|---|---|---|
| A. Operasi | Operasi pertama yang keliru | Status `S_i` di titik pembagi | 1 | 3 |
| B. Keluaran | Daun lalu nilai keluaran yang keliru | Hash anak di Merkle tree keluaran | 1 | 3 |
| C. Penjumlahan | Potongan 32 suku yang keliru | Akumulator di titik pembagi | 2 | 1 |
| Langkah akhir | Kebenaran satu potongan | Dua daun input beserta Merkle proof | – | – |

Hitungan V1 memakai program 4.096 operasi, tensor keluaran terbesar 1.024 daun, dan penjumlahan 512 suku. MVP lebih banyak di Fase C karena lapisan pertamanya menjumlahkan 784 suku, atau 25 potongan.

Pada langkah akhir, kontrak menghitung `acc[j+1] = acc[j] + jumlah 32 perkalian`. Bila hasilnya sama dengan yang dipasang, pengklaim menang. Bila tidak, penggugat menang.

### 8.5 Mengapa pihak jujur selalu menang

- **Penggugat jujur.** Klaim palsu berarti nilai akhir salah, sedangkan nilai awal benar. Di setiap pembagian selalu ada bagian pertama yang awalnya benar dan akhirnya salah. Penggugat memilih bagian itu sampai langkah akhir, dan tidak ada bukti sah untuk langkah yang salah.
- **Pengklaim jujur.** Semua nilai yang dipasang benar. Bagian mana pun yang ditunjuk penggugat berisi langkah yang benar, jadi buktinya selalu ada.

Argumen ini bergantung pada dua syarat: pihak jujur merespons sebelum jatah waktunya habis, dan aturan kontrak sama persis dengan aturan mesin.

### 8.6 Kasus tepi yang wajib ditangani

| Kasus | Aturan |
|---|---|
| Gugatan menunjuk padding di daun keluaran | Tidak ada perhitungan untuk padding. Kontrak membandingkannya dengan nilai kanonik: zero point tensor di dalam baris, dan nol di luar tensor. |
| Potongan pertama penjumlahan | Akumulator awal harus sama dengan bias. Penggugat boleh menunjuk titik ini, dan kontrak membuka daun bias. |
| Akumulator akhir tidak cocok dengan keluaran | Ditolak saat dipasang, karena requantization diperiksa saat itu juga. |
| Operasi mengubah lebih dari satu slot | Ditolak pada peralihan Fase A ke Fase B. |
| Hash anak tidak menghasilkan induknya | Giliran ditolak dan jatah waktu pengklaim terus berjalan. |

### 8.7 Bukti awal dari simulasi

Sebelum PRD ini ditulis, logika tiga fase diuji dengan simulasi Python kecil, yaitu `simulasi_sengketa.py`. Bobot dibuat acak, dan setiap percobaan memalsukan satu nilai keluaran atau padding.

| Jaringan | Klaim palsu tertangkap | Klaim benar bertahan | Giliran terbanyak | Data terbanyak |
|---|---|---|---|---|
| 784–128–10 (MVP) | 400 / 400 | 400 / 400 | 11 | 1.196 byte |
| 40 lapisan, lebar 96 | 400 / 400 | 400 / 400 | 11 | 1.712 byte |
| 64–1500–10 (tidak rata) | 400 / 400 | 400 / 400 | 11 | 1.516 byte |

Versi pertama simulasi gagal karena gugatan ke padding tidak punya aturan. Itulah asal SGK-4. Simulasi ini tidak membuktikan keamanan kontrak: ia memakai SHA3-256 alih-alih keccak256, tidak punya jatah waktu dan jaminan, serta hanya mencakup fully connected.

## 9. Waktu dan insentif

### 9.1 Tenggat

| Parameter | Demo | V1 testnet | Catatan |
|---|---|---|---|
| Masa gugat | 10 menit | 24 jam | Tidak berhenti saat ada sengketa |
| Jatah waktu per pihak | 10 menit | 3 jam | Hanya berkurang saat gilirannya |
| Waktu maksimum sampai final | 30 menit | 30 jam | Masa gugat + 2 × jatah waktu |
| Tenggat klaim setelah permintaan | 10 menit | 2 jam | Setelah itu peminta dapat membatalkan |

Batas 30 jam tetap berlaku walau ada banyak penggugat, karena setiap sengketa berjalan paralel dengan jatah waktunya sendiri. Serangan penundaan dan pengurasan sumber daya adalah kelemahan yang dikenal pada protokol sengketa [[S5]](https://arxiv.org/html/2404.10491v1) [[S7]](https://cartesi.io/contributor-hub/fraud-proofs-are-broken).

Kasus terburuk V1: masa gugat 24 jam, gugatan masuk pada menit terakhir, lalu jatah waktu 3 jam untuk tiap pihak. Total paling lama 30 jam.

### 9.2 Pembagian jaminan

Nilai uji: biaya 2 USDC, jaminan pengklaim 100, dan jaminan penggugat 20. Separuh jaminan pihak yang kalah masuk kas protokol. Semua pembayaran menunggu status akhir klaim. Tabel menunjukkan perubahan saldo bersih.

| Skenario | Peminta | Pengklaim | Penggugat | Kas |
|---|---|---|---|---|
| A. Klaim benar, tanpa gugatan | −2 | +2 | – | 0 |
| B. Klaim palsu, penggugat jujur menang | 0 | −100 | +50 | +50 |
| C. Klaim benar, gugatan asal-asalan | −2 | +12 | −20 | +10 |
| D. Klaim palsu, hanya digugat rekan yang sengaja kalah | −2 | +12 | −20 | +10 |
| E. Seperti D, tetapi ada satu penggugat jujur | 0 | −100 | −20 dan +50 | +70 |

Tiga hal penting dari tabel ini:

- **Skenario D adalah batas keamanan sistem.** Bila tidak ada pengawas jujur, klaim palsu menjadi final. Karena itu setiap demo publik wajib menjalankan minimal satu pengawas, dan UI menampilkan jumlah pengawas yang aktif.
- **Menggugat diri sendiri merugikan.** Separuh jaminan yang kalah tidak kembali ke pelaku.
- **Bila ada beberapa penggugat yang menang,** bagian penggugat dibagi rata.

### 9.3 Dilema pengawas

Bila kecurangan jarang terjadi, memeriksa klaim terasa sia-sia dan pengawas berhenti bekerja. V1 menambahkan klaim canary: sekitar 5% klaim sengaja salah dan berhadiah 10 USDC uji. Secara rata-rata, memeriksa satu klaim bernilai 0,50 USDC uji sebelum biaya. Angka ini perlu dibandingkan dengan biaya komputasi dan gas yang terukur.

## 10. Arsitektur

```mermaid
flowchart TB
  T[PyTorch] --> Q[Compiler] --> F[(Program dan bobot)]
  F --> P[Node pengklaim]
  F --> W[Node pengawas x N]
  P --> E[Mesin Rust]
  W --> E
  R[Rujukan Python] -. pembanding .- E
  P --> CM[ClaimManager]
  W --> DG[DisputeGame]
  DG --> SV[StepVerifier]
  DG --> CM
  MR[ModelRegistry] --> CM
  CM --> App[Aplikasi lain lewat IOneHonest]
  DG --> X[Penjelajah sengketa]
```

### 10.1 Komponen

| Komponen | Tanggung jawab | Teknologi |
|---|---|---|
| `compiler/` | Latih, kuantisasi, dan ekspor model | Python, PyTorch |
| `reference/` | Implementasi rujukan untuk pembanding | Python, NumPy |
| `engine/` | Eksekusi, komitmen jejak, pembuat bukti | Rust |
| `node/` | Pengklaim, pengawas, mode curang | Rust |
| `contracts/` | Model, klaim, sengketa, verifikasi langkah | Solidity, Foundry |
| `explorer/` | Penjelajah sengketa dan demo | TypeScript, Next.js |
| `SPEC.md`, `vectors/` | Aturan resmi dan kasus uji bersama | Markdown, JSON |

Rust dipilih karena mesin ini mengutamakan kendali atas memori, overflow, dan SIMD. Pilihan ini juga melengkapi PayOnPass yang memakai TypeScript dan Python.

### 10.2 Smart contract

| Kontrak | Tugas | Aturan penting |
|---|---|---|
| ModelRegistry | Menyimpan komitmen model dan program | Tidak dapat diubah setelah terdaftar |
| ClaimManager | Permintaan, klaim, jaminan, dan finalisasi | Satu-satunya pemegang dana |
| DisputeGame | Giliran, fase, dan jatah waktu | Hanya melapor siapa yang menang |
| StepVerifier | Fungsi murni untuk langkah akhir | Tanpa storage; diuji terpisah dengan differential fuzzing |

Interface untuk aplikasi lain dibuat sekecil mungkin:

```text
interface IOneHonest {
  function request(bytes32 modelId, bytes calldata input) external returns (uint256 id);
  function isFinal(uint256 id) external view returns (bool);
  // revert jika belum Final
  function resultOf(uint256 id) external view returns (bytes memory output);
}
```

### 10.3 Aturan node

- Status kontrak adalah satu-satunya acuan. Setelah restart, node membaca kontrak dan menghitung giliran berikutnya.
- Setiap giliran punya kunci `(disputeId, moveNumber)`. Mengirim ulang giliran yang sama tidak mengubah hasil.
- Pengawas menunggu blok berstatus `safe` sebelum menggugat, tetapi tetap menyisakan waktu bila blok tertunda.
- Node memberi alarm bila jatah waktu tersisa kurang dari 50%.

### 10.4 Hubungan dengan PayOnPass

Kedua proyek tidak berbagi repo, database, atau kontrak. PayOnPass menilai test yang berjalan di container, dan itu terlalu besar untuk disengketakan dengan cara ini. Integrasi yang masuk akal, setelah keduanya stabil, adalah jenis tugas baru di PayOnPass: inference model kecil yang hasilnya dibaca lewat `IOneHonest`.

## 11. Keamanan

### 11.1 Model ancaman

| Ancaman | Dampak | Mitigasi | Sisa risiko |
|---|---|---|---|
| Mesin dan kontrak menghitung berbeda | Pihak jujur kalah | Satu spesifikasi, tiga implementasi, differential fuzzing | Kasus yang tidak pernah teruji |
| Tidak ada pengawas jujur | Klaim palsu menjadi final | Pengawas bawaan, canary, indikator di UI | Asumsi dasar sistem |
| Penggugat bersekongkol lalu sengaja kalah | Menutupi klaim palsu | Sengketa paralel yang independen | Tetap butuh satu pengawas jujur |
| Banjir gugatan ke pengklaim jujur | Jatah waktu habis | Jaminan, jawaban otomatis, uji 100 sengketa | Lonjakan biaya gas |
| Bobot model tidak tersedia | Klaim tidak bisa diperiksa | File direplikasi, UI memberi peringatan | Tidak dapat dipaksa oleh kontrak |
| Program model berbahaya | Overflow atau kontrak macet | Validasi di kompiler, node, dan saat pendaftaran | Aturan validasi yang keliru |
| Merkle proof palsu | Nilai palsu diterima | Awalan hash berbeda, kedalaman tetap per tensor | Bug implementasi |
| Klaim disalin orang lain | Biaya direbut | Diterima untuk V1; hasil tetap benar | Pengklaim asli tidak dibayar |
| Transaksi disensor atau tertunda | Kehabisan waktu | Jatah waktu longgar di V1 | Gangguan L2 yang panjang |

### 11.2 Invarian

| ID | Yang harus selalu benar |
|---|---|
| INV-1 | Klaim palsu tidak pernah Final bila satu penggugat jujur merespons tepat waktu. |
| INV-2 | Pengklaim jujur yang merespons tepat waktu tidak pernah kalah. |
| INV-3 | Setiap sengketa berakhir paling lambat setelah dua jatah waktu habis. |
| INV-4 | Klaim tidak pernah Final saat ada sengketa terbuka. |
| INV-5 | Status Final, Gugur, dan Batal tidak pernah berubah. |
| INV-6 | Saldo kontrak tidak pernah kurang dari seluruh biaya dan jaminan yang belum dibayarkan. |
| INV-7 | StepVerifier memberi putusan untuk setiap operasi dan posisi yang sah, termasuk padding. |
| INV-8 | Rust, Python, dan Solidity memberi hasil sama untuk input yang sama. |

## 12. Kebutuhan non-fungsional

| Aspek | Target | Bukti |
|---|---|---|
| Kecepatan mesin | Transformer 32 token ≤ 2 detik di laptop, tanpa jejak | Benchmark Criterion |
| Biaya jejak | ≤ 10 kali waktu eksekusi biasa | Benchmark yang sama |
| Respons sengketa | p95 ≤ 5 detik untuk menyiapkan satu giliran | Metrik node |
| Data langkah akhir V1 | ≤ 2 KB; perhitungan awal 1.600 byte untuk daun dan proof | Ukuran calldata |
| Reproduksibilitas | Komitmen model sama saat dibangun ulang dari checkpoint yang sama | CI di mesin bersih |
| Kualitas kontrak | Cakupan baris ≥ 95%, cabang ≥ 90%, tanpa temuan tinggi Slither | CI |
| Aksesibilitas | Penjelajah sengketa memenuhi WCAG 2.1 AA | axe dan uji keyboard |

## 13. Strategi pengujian

| Lapisan | Yang diuji |
|---|---|
| Test vector | Kasus kecil yang dihitung tangan, wajib lulus di tiga implementasi |
| Differential fuzzing | Operasi, bentuk, dan nilai acak; fokus pada nilai ekstrem dan pembulatan negatif |
| Serangan acak | Memalsukan nilai di semua lapisan, padding, bobot, akumulator, dan status |
| Serangan terarah | Penggugat bersekongkol, giliran ganda, bukti dari sengketa lain, waktu habis tepat di batas |
| Invarian Foundry | INV-3 sampai INV-7 pada urutan aksi acak |
| Mutation testing | Mengubah satu baris StepVerifier harus membuat test gagal |
| Lintas platform | Hasil dan komitmen sama di x86, ARM, dan macOS |
| Chaos node | Mematikan node di setiap giliran, lalu memastikan sengketa berlanjut |

## 14. Rencana pengerjaan

Fase dibatasi syarat lulus, bukan tanggal. Ukuran relatif: S kecil, M sedang, L besar. Mulailah setelah MVP PayOnPass selesai; jangan mengerjakan keduanya bersamaan.

| Fase | Isi | Ukuran | Syarat lulus |
|---|---|---|---|
| 0. Spesifikasi | `SPEC.md`, test vector, rujukan Python, simulasi diperluas | S | Orang lain dapat menghitung satu contoh hanya dari SPEC.md |
| 1. Mesin | Kompiler MLP, mesin Rust, komitmen, pembuat bukti | M | 1 juta kasus sama dengan rujukan; akurasi memenuhi target |
| 2. Kontrak | Registry, klaim, tiga fase, StepVerifier | L | INV-1 sampai INV-8 lulus di chain lokal |
| 3. MVP | Node, mode curang, penjelajah, testnet | L | Pengunjung memalsukan angka dan melihatnya ditemukan |
| 4. Transformer | Tiga primitif, kompiler, demo teks | L | 32 token sama di tiga implementasi; semua operasi dapat disengketakan |
| 5. Pengerasan | Canary, uji spam, optimasi gas, contoh aplikasi, tulisan teknis | M | Seluruh ukuran 3.3 memiliki angka hasil ukur |

**MVP selesai di akhir Fase 3.** V1 selesai di akhir Fase 5.

## 15. Risiko

| Risiko | Peluang | Dampak | Tindakan |
|---|---|---|---|
| Aturan pembulatan berbeda antar-bahasa | Tinggi | Tinggi | Test vector lebih dulu; fokus pada angka negatif dan batas int64 |
| Terjebak di transformer | Tinggi | Sedang | MVP hanya MLP; Fase 4 tidak boleh dimulai sebelum demo aktif |
| Rust memperlambat awal pengerjaan | Sedang | Sedang | Rujukan Python selesai lebih dulu dan menjadi pembanding |
| Softmax bilangan bulat merusak mutu teks | Sedang | Sedang | Uji di Python sebelum menulis Rust; laporkan mutu apa adanya |
| Gas melewati target | Sedang | Rendah | Ubah jumlah pembagian; ukur sebelum mengoptimalkan |
| Dianggap meniru opML | Sedang | Sedang | Sebut karya terdahulu di awal dan jelaskan perbedaannya |
| Mengganggu penyelesaian PayOnPass | Tinggi | Tinggi | Kerjakan berurutan |

## 16. Keputusan desain

| Keputusan | Alasan | Konsekuensi |
|---|---|---|
| Bilangan bulat, bukan floating point | Hasil sama tanpa mengatur urutan operasi | Perlu kuantisasi dan ada penurunan akurasi |
| Menyengketakan tensor, bukan instruksi CPU | Lebih sedikit ronde dan lebih mudah divisualkan | Setiap jenis operasi butuh aturan di kontrak |
| Pembagian 16 bagian per ronde | Mengurangi jumlah giliran | Data per giliran lebih besar |
| Langkah akhir 32 perkalian | Pas dengan satu daun 32 byte | Tensor harus disusun rata per baris |
| Sengketa paralel satu lawan satu | Penggugat jujur tidak bergantung pada penggugat lain | Pengklaim bisa menghadapi banyak sengketa |
| Input disimpan on-chain | Semua orang dapat memeriksa | Input dibatasi 1 KB |
| Kontrak tidak dapat di-upgrade | Aturan tidak berubah di tengah sengketa | Perbaikan membutuhkan deployment baru |

## 17. Pertanyaan terbuka

| Pertanyaan | Usulan awal | Diputuskan sebelum |
|---|---|---|
| Seberapa nyaman Anda dengan Rust? | Bila baru belajar, mulai dari mesin MLP saja | Fase 1 |
| Data latih untuk transformer? | Teks berlisensi domain publik | Fase 4 |
| Ukuran pembagian terbaik? | Bandingkan 4, 8, dan 16 dengan gas terukur | Fase 2 |
| Apakah pendaftaran program divalidasi penuh on-chain? | Validasi batas per operasi saat disengketakan, validasi penuh di node | Fase 2 |
| Apakah nama OneHonest bebas dipakai? | Periksa domain, GitHub, crates.io, dan merek | Akhir Fase 3 |

## Lampiran A. Istilah

| Istilah | Arti |
|---|---|
| Fault proof | Bukti bahwa sebuah hasil salah, diperiksa hanya saat ada gugatan |
| Bisection | Mempersempit perbedaan dengan membaginya berulang kali; di sini sampai 16 bagian sekaligus |
| Jejak | Catatan status setelah setiap operasi |
| Komitmen | Hash yang mengikat data tanpa menampilkan seluruh isinya |
| Merkle proof | Bukti singkat bahwa satu daun termasuk dalam sebuah akar |
| Requantization | Mengubah hasil int32 kembali ke int8 dengan pembulatan tertentu |
| Zero point | Nilai int8 yang mewakili angka nol |
| Padding | Nilai pengisi agar daun berukuran 32 byte |
| Canary | Klaim yang sengaja salah untuk memastikan pengawas bekerja |

## Lampiran B. Sumber

Diperiksa 27–28 Desember 2026.

- **S1** opML: Optimistic Machine Learning on Blockchain (2024). <https://arxiv.org/pdf/2401.17555>
- **S2** opML di Ethereum Research, dengan contoh MNIST. <https://ethresear.ch/t/opml-optimistic-machine-learning-on-blockchain/16234>
- **S3** Verde: Verification via Refereed Delegation for Machine Learning Programs (2025). <https://arxiv.org/pdf/2502.19405>
- **S4** TAO: Tolerance-Aware Optimistic Verification for Floating-Point Neural Networks. <https://arxiv.org/pdf/2510.16028>
- **S5** BoLD: Fast and Cheap Dispute Resolution (2024). <https://arxiv.org/html/2404.10491v1>
- **S6** Crypto Briefing tentang benchmark Inference Proofs (November 2026). <https://cryptobriefing.com/inference-proofs-verifiable-ai-benchmark>
- **S7** Cartesi: Fraud Proofs Are Broken. <https://cartesi.io/contributor-hub/fraud-proofs-are-broken>
