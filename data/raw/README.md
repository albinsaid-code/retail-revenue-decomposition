# Data Sources

## transactions.csv
**Sumber:** UCI Machine Learning Repository - Online Retail II Dataset  
**ID Dataset:** 502  
**Lisensi:** CC BY 4.0  
**URL:** https://archive.ics.uci.edu/dataset/502/online+retail+ii  
**Deskripsi:** Transaksi dari toko retail online UK (01/12/2009 - 09/12/2011). Toko menjual gift-ware dengan mayoritas pelanggan adalah wholesaler.

**Kolom:**
- Invoice: Nomor invoice (awalan 'C' = pembatalan)
- StockCode: Kode produk
- Description: Deskripsi produk
- Quantity: Jumlah item
- InvoiceDate: Tanggal dan waktu transaksi
- UnitPrice: Harga per unit (GBP)
- CustomerID: ID pelanggan unik
- Country: Negara pelanggan

## product_catalog.csv
**Sumber:** Diturunkan dari transactions.csv  
**Deskripsi:** Katalog produk (satu baris per StockCode, ambil deskripsi paling sering muncul).

## store_traffic.csv
**⚠️ DATA SINTETIS - BUKAN DATA NYATA**

**Deskripsi:** Data traffic sintetis per Country per hari. Dibuat dengan generator deterministik (seed tetap) untuk mensimulasikan jumlah kunjungan toko.

**Metode pembuatan:**
- Musiman mingguan (pola 7 hari)
- Tren linier ringan
- Noise acak (normal distribution)
- Dikalibrasi agar conversion rate (unique customers / traffic) berada di kisaran 2-8%

**Kolom:**
- Date: Tanggal
- Country: Negara
- Traffic: Jumlah kunjungan (SINTETIS)

**Catatan:** File ini dibuat untuk keperluan ilustrasi analisis saja. Jangan gunakan untuk kesimpulan bisnis nyata.
