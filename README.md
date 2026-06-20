# SISTEM REKOMENDASI FILM INDONESIA
Sistem rekomendasi film Indonesia berbasis LLM lokalyang menggunakan LangChain, LangGraph, dan LangSmith. Sistem ini mendeteksi genre dari input pengguna, mencari film terbaik dari dataset, dan menghasilkan penjelasan rekomendasi secara otomatis menggunakan model Phi-3yang dijalankan melalui Ollama.

# Deskripsi Proyek
Aplikasi ini membantu pengguna menemukan rekomendasi film Indonesia dengan memanfaatkan teknologi Natural Language Processing (NLP) dan Large Language Model (LLM).
Fitur utama sistem:
- Input Bahasa Alami -> Pengguna dapat menuliskan permintaan dengan bahasa Indonesia sehari-hari.
- Deteksi Genre Otomatis –> Sistem mengenali genre menggunakan fuzzy matching.
- Pencarian Film -> Film dicari dari dataset film Indonesia.
- Ranking Film -> Hasil diurutkan berdasarkan rating dan popularitas.
- Penjelasan Otomatis -> Model Phi-3 memberikan alasan mengapa film direkomendasikan.
- Monitoring dan Tracing -> Seluruh proses dapat dipantau menggunakan LangSmith.

# Tujuan Proyek
- Membangun sistem rekomendasi film Indonesia berbasis NLP dan LLM.
- Mengimplementasikan LangChain sebagai framework integrasi model bahasa.
- Mengimplementasikan LangGraph sebagai pengelola workflow aplikasi.
- Mengimplementasikan LangSmith sebagai alat monitoring dan tracing.
- Memberikan rekomendasi film yang sesuai dengan preferensi pengguna.

# Teknologi yang Digunakan
- Python
- Ollama
- Phi-3
- LangChain
- LangGraph
- LangSmith
- Pandas
- RapidFuzz
- Rich

# Dataset
Dataset yang digunakan merupakan dataset film Indonesia yang diperoleh dari Kaggle.
Informasi yang tersedia pada dataset meliputi:
- title
- year
- description
- genre
- rating
- users_rating
- votes
- languages
- directors
- actors
- runtime
Total data yang digunakan adalah 1.272 film Indonesia.

# Implementasi Library
## LangChain
LangChain digunakan sebagai framework utama untuk berinteraksi dengan model bahasa.
Fitur yang digunakan:
- ChatOllama
- PromptTemplate
- StrOutputParser
Implementasi terdapat pada file: chains.py
Fungsi utama:
- Membuat prompt untuk analisis permintaan pengguna.
- Menghubungkan aplikasi dengan model Phi-3 melalui Ollama.
- Menghasilkan penjelasan rekomendasi film.

## LangGraph
LangGraph digunakan untuk mengatur workflow sistem rekomendasi.
Fitur yang digunakan:
- StateGraph
- Node
- Edge
- State Management
- Graph Execution
Implementasi terdapat pada file: graph.py
Workflow yang dibangun:
START -> analyze_request -> search_movies -> rank_movies -> generate_explanation -> END

## LangSmith
LangSmith digunakan untuk monitoring dan tracing aplikasi.
Fitur yang digunakan:
- @traceable
- Client
- create_feedback()
Implementasi terdapat pada file: langsmith_tracker.py
Fungsi utama:
- Merekam proses eksekusi aplikasi.
- Menyimpan input dan output.
- Melakukan monitoring performa sistem.
- Membantu proses debugging.

# Arsitektur Sistem
User Input -> Analyze Request -> Search Movies -> Rank Movies -> Generate Explanation -> Recommendation Output -> LangSmith Monitoring

# Struktur Proyek
Screenshoot : ![Tampilan struktur projek](gambar/struktur-projek.png)

# Screenshot Sistem
## Tampilan Program
Tambahkan screenshot terminal saat program dijalankan.
Screenshoot : ![Tampilan Program](gambar/program.png)

## Dashboard LangSmith
Dashboard monitoring LangSmith digunakan untuk melihat jumlah trace, latency, error rate, serta aktivitas aplikasi selama proses rekomendasi film.
Screenshoot : ![Dashboard LangSmith](gambar/langsmith.png)

## Trace Workflow LangGraph
LangSmith merekam seluruh workflow LangGraph yang terdiri dari empat node utama, yaitu analyze_request, search_movies, rank_movies, generate_explanation
screenshot : ![Trace Workflow LangGraph](gambar/langgraph.png)

## Hasil Rekomendasi
Hasil rekomendasi film yang dihasilkan sistem berdasarkan permintaan pengguna.
Screenshoot : ![Hasil Rekomendasi](gambar/rekomendasi.png)

# Konfigurasi
## File .env
OLLAMA_BASE_URL=http://localhost:11434

OLLAMA_MODEL=phi3:latest

LANGCHAIN_API_KEY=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 (API KEY masing-masing)

LANGCHAIN_TRACING_V2=true

LANGCHAIN_PROJECT="rekomendasi-film"

# Cara Menjalankan Program
## 1. Install Dependency
pip install -r requirements.txt

## 2. Jalankan Ollama
ollama pull phi3:latest
ollama serve

## 3. Validasi Sistem (Opsional)
python test_system.py

## 4. Jalankan Program
python main.py

Contoh input:
Saya ingin menonton film horor Indonesia yang seram

# Kesimpulan
Proyek ini berhasil mengimplementasikan tiga library utama yang menjadi syarat tugas UAS, yaitu LangChain, LangGraph, dan LangSmith. LangChain digunakan untuk mengelola interaksi dengan model bahasa, LangGraph digunakan untuk mengatur workflow rekomendasi film, sedangkan LangSmith digunakan untuk monitoring dan tracing seluruh proses yang terjadi di dalam aplikasi. Dengan kombinasi ketiga library tersebut, sistem mampu memberikan rekomendasi film Indonesia secara otomatis berdasarkan permintaan pengguna dalam bahasa alami.
