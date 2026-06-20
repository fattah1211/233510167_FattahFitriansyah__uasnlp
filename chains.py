from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from langchain_core.messages import HumanMessage, SystemMessage
import json
import re

try:
    from langsmith import traceable
except ImportError:
    def traceable(name=None, run_type=None):
        def decorator(func):
            return func
        return decorator

from config import OLLAMA_MODEL, OLLAMA_BASE_URL
from rich.console import Console

console = Console()

# INISIALISASI MODEL OLLAMA
def create_llm() -> ChatOllama:
    """
    Membuat instance LLM (Language Model) menggunakan Ollama (lokal).
    
    [LANGCHAIN] Menggunakan ChatOllama dari package langchain-ollama
    untuk integrasi model lokal (phi3) tanpa API key.
    
    Returns:
        ChatOllama: Instance model Ollama lokal
    """
    llm = ChatOllama(
        model="phi3:latest",       
        base_url="http://localhost:11434", 
        temperature=0.7,          
        num_predict=2048,         
    )
    return llm


# @traceable pada fungsi analisis chain
@traceable(name="Analyze User Request", run_type="chain")
def run_analyze_chain_traced(chain, user_request: str) -> dict:
    """
    [LANGSMITH] Versi @traceable dari run_analyze_chain.
    Wrapper ini memastikan input & output ter-log di LangSmith.
    """
    return run_analyze_chain(chain, user_request)

# CHAIN ANALISIS PERMINTAAN
ANALYZE_PROMPT = PromptTemplate(
    input_variables=["user_request"],
    template="""Kamu adalah asisten rekomendasi film Indonesia yang pintar.

Analisis permintaan pengguna berikut dan ekstrak informasi penting:

Permintaan: {user_request}

Berikan respons dalam format JSON yang valid (hanya JSON, tanpa teks lain):
{{
    "detected_genre": "genre utama yang diminta (dalam bahasa Inggris seperti: Horror, Drama, Romance, Comedy, Action, Thriller, Adventure, Fantasy, Animation, Crime, Mystery, Biography, Family, War, Documentary, Sci-Fi)",
    "genre_confidence": "high/medium/low",
    "wants_high_rating": true/false,
    "wants_popular": true/false,
    "additional_preferences": "preferensi tambahan jika ada",
    "query_summary": "ringkasan singkat permintaan dalam 1 kalimat"
}}

Catatan: 
- Jika genre tidak terdeteksi, isi dengan "Unknown"
- Hanya kembalikan JSON, tidak ada teks tambahan"""
)


def create_analyze_chain(llm: ChatOllama):
    """
    Membuat chain untuk menganalisis permintaan pengguna.
    
    [LANGCHAIN] Chain dibuat dengan operator pipe (|):
    prompt | llm | parser
    
    Alur:
    1. ANALYZE_PROMPT: Format template dengan input pengguna
    2. llm (Ollama/phi3): Proses prompt dan hasilkan teks
    3. StrOutputParser: Ambil teks dari response LLM
    
    Args:
        llm: Instance model Ollama
    
    Returns:
        Chain yang siap digunakan
    """

    output_parser = StrOutputParser()
    analyze_chain = ANALYZE_PROMPT | llm | output_parser
    return analyze_chain

def run_analyze_chain(chain, user_request: str) -> dict:
    """
    Jalankan chain analisis dan parse hasilnya sebagai JSON.
    
    Args:
        chain: Analyze chain yang sudah dibuat
        user_request: Permintaan dari pengguna
    
    Returns:
        dict: Hasil analisis terstruktur
    """
    try:
        raw_output = chain.invoke({"user_request": user_request})
        
        clean_output = raw_output.strip()
        if "```json" in clean_output:
            clean_output = re.sub(r'```json\s*', '', clean_output)
            clean_output = re.sub(r'```\s*', '', clean_output)
        
        result = json.loads(clean_output)
        return result
    
    except json.JSONDecodeError:
        console.print("[yellow][WARN]️  Gagal parse JSON, menggunakan fallback[/yellow]")
        return {
            "detected_genre": "Unknown",
            "genre_confidence": "low",
            "wants_high_rating": False,
            "wants_popular": False,
            "additional_preferences": "",
            "query_summary": user_request[:100]
        }


# [LANGCHAIN] 3. CHAIN GENERATE EXPLANATION
EXPLAIN_PROMPT = PromptTemplate(
    input_variables=["user_request", "movies_info", "genre"],
    template="""Kamu adalah kritikus film Indonesia yang berpengalaman dan ramah.

Pengguna meminta: "{user_request}"
Genre yang dicari: {genre}

Berikut adalah 5 film Indonesia yang direkomendasikan:
{movies_info}

Tugas kamu:
1. Buat sambutan hangat untuk pengguna (1 kalimat)
2. Jelaskan mengapa setiap film cocok untuk pengguna berdasarkan permintaannya
3. Berikan satu tips menonton di bagian akhir

Format respons:
- Sambutan (1 kalimat hangat)
- Untuk setiap film: [Nomor]. [Judul Film] - [Penjelasan singkat 1-2 kalimat mengapa cocok]
- Tips: [tips menonton]

Gunakan bahasa Indonesia yang natural dan friendly. Jangan terlalu formal."""
)


def create_explain_chain(llm: ChatOllama):
    """
    Membuat chain untuk menghasilkan penjelasan rekomendasi.
    
    [LANGCHAIN] Menggunakan PromptTemplate + Ollama + StrOutputParser
    yang digabungkan dengan pipe operator (|).
    
    Args:
        llm: Instance model Ollama
    
    Returns:
        Chain penjelasan yang siap digunakan
    """
    output_parser = StrOutputParser()
    explain_chain = EXPLAIN_PROMPT | llm | output_parser
    
    return explain_chain

@traceable(name="Generate Movie Explanation", run_type="chain")
def run_explain_chain_traced(
    chain,
    user_request: str,
    movies_info: str,
    genre: str,
) -> str:
    """
    [LANGSMITH] Versi @traceable dari explain_chain.invoke().
    
    Fungsi ini di-trace secara eksplisit agar terlihat di
    LangSmith sebagai span tersendiri dengan label
    'Generate Movie Explanation'.

    Args:
        chain: Explain chain (PromptTemplate | LLM | Parser)
        user_request: Permintaan pengguna
        movies_info: Informasi film dalam format teks
        genre: Genre yang terdeteksi

    Returns:
        str: Teks penjelasan dari Ollama
    """
    return chain.invoke({
        "user_request": user_request,
        "movies_info":  movies_info,
        "genre":        genre,
    })


def format_movies_for_prompt(movies: list[dict]) -> str:
    """
    Format data film menjadi teks yang mudah dibaca oleh LLM.
    
    Args:
        movies: Daftar film dalam format dict
    
    Returns:
        str: Representasi teks dari film-film tersebut
    """
    lines = []
    for i, movie in enumerate(movies, 1):
        line = (
            f"{i}. {movie.get('title', 'Unknown')} "
            f"({movie.get('year', 'N/A')}) - "
            f"Genre: {movie.get('genre', 'N/A')} - "
            f"Rating: {movie.get('users_rating', 'N/A')}/10 - "
            f"Deskripsi: {str(movie.get('description', ''))[:200]}..."
        )
        lines.append(line)
    return "\n".join(lines)


if __name__ == "__main__":
    print(f"Testing LangChain chains dengan Ollama ({OLLAMA_MODEL})...")
    
    llm = create_llm()
    analyze_chain = create_analyze_chain(llm)
    
    test_input = "Saya ingin menonton film horor Indonesia yang seru"
    result = run_analyze_chain(analyze_chain, test_input)
    
    print(f"Input  : {test_input}")
    print(f"Output : {result}")
