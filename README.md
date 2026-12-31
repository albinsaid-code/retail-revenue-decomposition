# Retail Revenue Decomposition

[![Tests](https://img.shields.io/badge/tests-26%20passed-success)](tests/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-CC%20BY%204.0-green)](LICENSE)

Repositori Python untuk **analisis dekomposisi pendapatan retail** menggunakan metode LMDI (Log-Mean Divisia Index). Proyek ini menguji hipotesis bahwa perbedaan pendapatan antar kelompok pelanggan sebagian besar dapat dijelaskan oleh **jumlah pelanggan**, bukan frekuensi pembelian atau nilai keranjang.

## Ringkasan Hasil

### Dataset
- **Sumber:** UCI Machine Learning Repository - Online Retail Dataset (ID: 352)
- **Lisensi:** CC BY 4.0
- **Periode:** Desember 2010 - Desember 2011
- **Transaksi:** 397,884 (setelah cleaning dari 541,909 raw)
- **Pelanggan:** 4,338 unique customers
- **Total Revenue:** £8.91 juta

### Temuan Utama: HIPOTESIS TERDUKUNG KUAT

Dekomposisi pendapatan menggunakan formula:

```
Revenue = Customers × Frequency × Basket
```

**Kontribusi rata-rata terhadap gap revenue** (Top 10 countries vs United Kingdom):

| Faktor | Kontribusi Absolut |
|--------|-------------------|
| **Customers (Jumlah Pelanggan)** | **133.0%** |
| Frequency (Frekuensi pesanan) | 17.3% |
| Basket (Nilai keranjang) | 20.4% |

**Catatan:** Kontribusi absolut dapat melebihi 100% karena faktor-faktor dapat bekerja dalam arah berlawanan (misal: satu faktor menambah gap, faktor lain mengurangi gap).

### Kesimpulan

**Perbedaan pendapatan antar kelompok pelanggan sebagian besar disebabkan oleh perbedaan JUMLAH PELANGGAN**, bukan oleh perbedaan frekuensi pembelian per pelanggan atau nilai keranjang per pesanan.

**Implikasi bisnis:**
- Fokus utama untuk growth: **customer acquisition**
- Penetrasi pasar lebih penting dari meningkatkan ARPU (Average Revenue Per User)
- "Ilusi pendapatan" terkonfirmasi: grup dengan revenue lebih tinggi = grup dengan lebih banyak pelanggan

### Analisis Sensitivitas

Hasil **robust** terhadap outlier. Setelah menghapus 215 outlier customers (4.96% dari total):
- Customers tetap faktor dominan
- Kesimpulan tidak berubah

## Struktur Repositori

```
retail-revenue-decomposition/
├── .gitignore                  # Git ignore rules
├── README.md                   # Dokumentasi ini
├── requirements.txt            # Python dependencies
├── Makefile                    # Automation commands
├── references.bib              # Referensi akademis (BibTeX)
│
├── data/
│   ├── raw/                    # Data mentah (tidak di-commit)
│   │   ├── README.md           # Sumber dan lisensi data
│   │   ├── transactions.csv    # Data transaksi UCI
│   │   ├── product_catalog.csv # Katalog produk
│   │   └── store_traffic.csv   # Traffic sintetis (WARNING: BUKAN DATA NYATA)
│   ├── interim/                # Data proses intermediate
│   └── processed/              # Data bersih siap analisis
│       └── transactions_clean.csv
│
├── src/                        # Source code Python
│   ├── __init__.py
│   ├── download_data.py        # Download dan generate data
│   ├── data_loader.py          # Cleaning dan RFM segmentation
│   ├── decomposition.py        # LMDI decomposition (inti analisis)
│   └── utils.py                # Utility functions
│
├── tests/                      # Unit tests (pytest)
│   ├── test_decomposition.py   # Test LMDI exactness, symmetry, dll
│   └── test_data_loader.py     # Test data cleaning
│
├── notebooks/                  # Jupyter notebooks
│   ├── 1.0_eda_sales_trends.ipynb           # Exploratory data analysis
│   ├── 2.0_revenue_decomposition.ipynb      # Dekomposisi & uji hipotesis
│   └── 3.0_anomaly_detection.ipynb          # Outlier analysis
│
├── outputs/                    # Hasil analisis
│   ├── figures/                # Grafik PNG
│   └── reports/                # Summary reports
│
└── dashboard/                  # Streamlit dashboard
    └── app.py                  # Interactive web dashboard
```

## Quick Start

### 1. Instalasi

```bash
# Clone repository
git clone <repo-url>
cd retail-revenue-decomposition

# Install dependencies
pip install -r requirements.txt
```

### 2. Download dan Proses Data

```bash
# Otomatis: download data + cleaning
make data

# Manual:
python src/download_data.py      # Download UCI dataset
python src/data_loader.py        # Clean data dan RFM segmentation
```

### 3. Run Tests

```bash
make test
# atau: pytest tests/ -v
```

**Expected:** 26 tests passed

### 4. Run Analysis

```bash
# Execute semua notebooks
make notebooks

# Atau jalankan individual notebook di Jupyter
jupyter notebook notebooks/
```

### 5. Launch Dashboard

```bash
make dashboard
# atau: streamlit run dashboard/app.py
```

Dashboard akan terbuka di browser (default: `http://localhost:8501`)

## Metodologi

### Dekomposisi LMDI (Log-Mean Divisia Index)

Metode LMDI digunakan karena memiliki sifat-sifat ideal:

1. **Exactness:** Σ(effects) = total gap (tidak ada residual)
2. **Path independence:** Hasil tidak bergantung urutan faktor
3. **No residual term:** Semua gap dijelaskan oleh faktor-faktor

**Formula:**

```
Revenue = N × F × B

Dimana:
  N = Number of customers (unique CustomerID)
  F = Frequency = Total orders / N
  B = Basket = Total revenue / Total orders

Decomposition:
  ΔRevenue = R_b - R_a
  
  Δ_k = L(R_a, R_b) × ln(factor_b[k] / factor_a[k])
  
  L(a, b) = (a - b) / ln(a / b)  [logarithmic mean]
```

### Validasi

- **Shapley decomposition** (2-factor: N × ARPU) digunakan sebagai robustness check
- **Property-based testing** dengan Hypothesis library (50 random cases)
- **Sensitivity analysis** terhadap outliers

## Referensi Akademis

Metode dekomposisi:
- **Kitagawa (1955)** - Components of a Difference Between Two Rates. *JASA 50(272)*
- **Shorrocks (2013)** - Decomposition procedures for distributional analysis: a unified framework based on the Shapley value. *Journal of Economic Inequality 11(1)*. DOI: 10.1007/s10888-011-9214-z

Supporting evidence:
- **Ehrenberg, Goodhardt & Barwise (1990)** - Double Jeopardy Revisited. *Journal of Marketing 54(3)*. DOI: 10.1177/002224299005400307
- **Sharp (2010)** - How Brands Grow. Oxford University Press

Analisis basis pelanggan:
- **Fader, Hardie & Lee (2005)** - RFM and CLV: Using Iso-Value Curves for Customer Base Analysis. *Journal of Marketing Research 42(4)*

Lihat [`references.bib`](references.bib) untuk daftar lengkap dengan DOI.

## Keterbatasan

1. **Konteks geografis:** Dataset dari UK-based online retailer dengan mayoritas pelanggan grosir (wholesaler). Perilaku mungkin berbeda dari ritel Indonesia B2C.

2. **Data traffic sintetis:** File `store_traffic.csv` adalah data SINTETIS yang dibuat untuk ilustrasi. Jangan gunakan untuk analisis traffic nyata.

3. **Periode terbatas:** Data hanya mencakup 1 tahun (Des 2010 - Des 2011). Pola musiman jangka panjang tidak tertangkap.

4. **Selection bias:** Setelah cleaning, 73.4% data tersisa. Transaksi yang dihapus (pembatalan, missing CustomerID) mungkin memiliki pola yang berbeda.

5. **Causality:** Analisis ini bersifat deskriptif, bukan kausal. Korelasi tinggi antara customer count dan revenue bukan bukti bahwa menambah customer secara kausal akan meningkatkan revenue.

## Development

### Menjalankan Tests

```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_decomposition.py -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

### Code Style

- PEP8 compliant
- Type hints untuk fungsi publik
- Docstrings dalam bahasa Inggris (format Google style)

### Adding New Decomposition Methods

Extend `src/decomposition.py`:

```python
def your_decomposition_method(factors_a, factors_b) -> pd.Series:
    """
    Your method description.
    
    Args:
        factors_a: Factors dict for group A
        factors_b: Factors dict for group B
        
    Returns:
        Series with decomposition results
    """
    # Implementation
    pass
```

## Visualisasi Tersedia

Dashboard dan notebooks menyediakan visualisasi:

1. **Monthly revenue trend** - Tren pendapatan bulanan
2. **Customer revenue distribution** - Distribusi revenue per customer (log scale)
3. **Top countries comparison** - Perbandingan negara top
4. **Log-log scatter** - Customers vs Revenue (supporting evidence)
5. **Waterfall chart** - Visualisasi dekomposisi faktor
6. **Factor contributions** - Bar chart kontribusi masing-masing faktor
7. **Outlier detection** - Visualisasi normal vs outlier customers
8. **Sensitivity analysis** - Perbandingan dengan/tanpa outlier

Semua grafik disimpan di `outputs/figures/` (PNG, 150 dpi).

## Contributing

Contributions welcome! Untuk perubahan besar:

1. Fork repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Run tests (`make test`)
4. Commit changes (`git commit -m 'Add AmazingFeature'`)
5. Push to branch (`git push origin feature/AmazingFeature`)
6. Open Pull Request

## License

Dataset: **CC BY 4.0** (UCI Machine Learning Repository)

Code: Lihat LICENSE file

## Author

Data Science Project - Retail Revenue Decomposition Analysis

## Acknowledgments

- UCI Machine Learning Repository untuk dataset Online Retail
- Literatur akademis tentang decomposition analysis
- Python scientific computing ecosystem (pandas, numpy, scipy, scikit-learn)
- 
## Data Source
Dataset: **Online Retail II** (UCI Machine Learning Repository).
- Author: Daqing Chen (2012).
- Link: [https://archive.ics.uci.edu/dataset/502/online+retail+ii](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- License: CC BY 4.0
---

**Untuk pertanyaan atau diskusi, silakan buka issue di repository ini.**
