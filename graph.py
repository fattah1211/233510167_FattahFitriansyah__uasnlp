from typing import TypedDict, Optional, Any
from langgraph.graph import StateGraph, START, END
import pandas as pd

from config import TOP_N_RECOMMENDATIONS
from chains import (
    create_llm,
    create_analyze_chain,
    create_explain_chain,
    run_analyze_chain,
    run_explain_chain_traced,
    format_movies_for_prompt,
)
from data_loader import load_dataset, filter_by_genre
from genre_matcher import find_genre_from_text, extract_multiple_genres
from rich.console import Console

console = Console(legacy_windows=False)

# DEFINISI STATE
class RecommendationState(TypedDict):
    """
    State yang dibagi antar semua node dalam workflow.
    
    [LANGGRAPH] TypedDict mendefinisikan struktur data State.
    State ini berfungsi sebagai "papan tulis bersama" yang 
    diperbarui setiap kali sebuah node dieksekusi.
    """
    user_request: str          

    analyzed_intent: dict     
    detected_genre: str        
    all_genres: list[str]      
    genre_confidence: str      

    found_movies: list[dict]   
    search_status: str         

    ranked_movies: list[dict]  

    explanation: str           
 
    final_output: str         


# DEFINISI NODE
def analyze_request(state: RecommendationState) -> dict:
    """
    NODE 1: Menganalisis permintaan pengguna.
    
    Fungsi ini menggunakan Fuzzy Matching (RapidFuzz) untuk:
    - Memahami maksud pengguna berdasarkan kata kunci
    - Mengekstrak genre yang dimaksud (toleran terhadap typo)
    - Mengidentifikasi preferensi lain (rating tinggi, dll)
    
    [LANGGRAPH] Node pertama setelah START.
    Membaca: state["user_request"]
    Menulis: analyzed_intent, detected_genre, genre_confidence
    
    Args:
        state: State saat ini
    
    Returns:
        dict: Update ke State
    """
    console.print("\n[bold blue]🔍 NODE 1: Menganalisis permintaan...[/bold blue]")
    
    user_request = state["user_request"]

    detected_genres = extract_multiple_genres(user_request)
    
    if len(detected_genres) > 1:
        final_genre = detected_genres[0]  
        extra_genres = detected_genres[1:]  
        console.print(
            f"  [PIN] Multi-genre terdeteksi (Fuzzy): "
            f"[bold green]{', '.join(detected_genres)}[/bold green]"
        )
        console.print(
            f"  [NOTE] Akan difilter dengan genre utama: [bold]{final_genre}[/bold]"
        )
        genre_confidence = "high"
    elif len(detected_genres) == 1:
        final_genre = detected_genres[0]
        console.print(f"  [PIN] Genre terdeteksi (Fuzzy): [bold green]{final_genre}[/bold green]")
        genre_confidence = "high"
    else:
        final_genre = find_genre_from_text(user_request) or "Drama"
        console.print(f"  [PIN] Genre terdeteksi (Fuzzy fallback): [bold yellow]{final_genre}[/bold yellow]")
        genre_confidence = "medium"

    analyzed = {
        "detected_genre": final_genre,
        "all_genres": detected_genres,
        "genre_confidence": genre_confidence,
        "wants_high_rating": any(w in user_request.lower() for w in ["rating tinggi", "terbaik", "bagus", "top"]),
        "query_summary": user_request,
    }

    console.print(f"  [NOTE] Ringkasan: {user_request}")

    return {
        "analyzed_intent": analyzed,
        "detected_genre": final_genre,
        "all_genres": detected_genres,    
        "genre_confidence": genre_confidence,
    }


def search_movies(state: RecommendationState) -> dict:
    """
    NODE 2: Mencari film yang relevan dari dataset CSV.
    
    Fungsi ini:
    - Memuat dataset dari CSV
    - Memfilter berdasarkan genre yang terdeteksi
    - Memberikan fallback jika tidak ada film ditemukan
    
    [LANGGRAPH] Node kedua dalam workflow.
    Membaca: state["detected_genre"]
    Menulis: found_movies, search_status
    
    Args:
        state: State saat ini
    
    Returns:
        dict: Update ke State berisi film yang ditemukan
    """
    console.print("\n[bold blue][FILM] NODE 2: Mencari film di dataset...[/bold blue]")
    
    detected_genre = state["detected_genre"]
    all_genres     = state.get("all_genres", [detected_genre])  

    if not all_genres:
        all_genres = [detected_genre]

    df = load_dataset()

    if len(all_genres) > 1:
        console.print(
            f"  🔎 Mencari multi-genre: [bold]{' + '.join(all_genres)}[/bold] (OR)"
        )
        frames = [filter_by_genre(df, g) for g in all_genres]
        filtered_df = pd.concat(frames).drop_duplicates(subset=["title"])
    else:
        console.print(f"  🔎 Mencari genre: [bold]{detected_genre}[/bold]")
        filtered_df = filter_by_genre(df, detected_genre)

    console.print(f"  [CHART] Film ditemukan: [bold]{len(filtered_df)}[/bold] film")

    if len(filtered_df) == 0:
        console.print(f"  [yellow][WARN]️  Tidak ada film untuk genre tersebut, mencari semua...[/yellow]")
        filtered_df = df
        search_status = "fallback"
    else:
        search_status = "found"

    movies_list = filtered_df.to_dict("records")
    
    return {
        "found_movies": movies_list,
        "search_status": search_status,
    }


def rank_movies(state: RecommendationState) -> dict:
    """
    NODE 3: Mengurutkan film berdasarkan relevansi dan rating.
    
    Algoritma pengurutan:
    1. Urutkan berdasarkan combined_score (rating + popularitas)
    2. Ambil top N film (default: 5)
    3. Format data untuk ditampilkan
    
    [LANGGRAPH] Node ketiga dalam workflow.
    Membaca: state["found_movies"], state["analyzed_intent"]
    Menulis: ranked_movies
    
    Args:
        state: State saat ini
    
    Returns:
        dict: Update ke State berisi film terurut
    """
    console.print("\n[bold blue][TOP] NODE 3: Mengurutkan film...[/bold blue]")
    
    found_movies = state["found_movies"]
    analyzed_intent = state.get("analyzed_intent", {})
    wants_high_rating = analyzed_intent.get("wants_high_rating", False)
    
    if not found_movies:
        return {"ranked_movies": []}

    df = pd.DataFrame(found_movies)

    if wants_high_rating:
        sort_columns = ["users_rating", "combined_score", "votes"]
    else:
        sort_columns = ["combined_score", "users_rating", "votes"]

    available_sort = [col for col in sort_columns if col in df.columns]
    
    df_sorted = df.sort_values(
        by=available_sort,
        ascending=[False] * len(available_sort)
    ).head(TOP_N_RECOMMENDATIONS)

    ranked_list = []
    for _, row in df_sorted.iterrows():
        movie = {
            "title": str(row.get("title", "Unknown")),
            "year": str(row.get("year", "N/A")),
            "genre": str(row.get("genre", "N/A")),
            "rating": float(row.get("rating", 0)),
            "users_rating": float(row.get("users_rating", 0)),
            "votes": int(row.get("votes", 0)),
            "directors": str(row.get("directors", "Unknown")),
            "actors": str(row.get("actors", "Unknown"))[:150],
            "runtime": str(row.get("runtime", "N/A")),
            "description": str(row.get("description", ""))[:300],
            "combined_score": float(row.get("combined_score", 0)),
        }
        ranked_list.append(movie)
    
    console.print(f"  [OK] Top {len(ranked_list)} film telah dipilih:")
    for i, m in enumerate(ranked_list, 1):
        console.print(
            f"     {i}. [bold]{m['title']}[/bold] "
            f"({m['year']}) - Rating: {m['users_rating']}/10"
        )
    
    return {"ranked_movies": ranked_list}


def generate_explanation(state: RecommendationState) -> dict:
    """
    NODE 4: Menghasilkan penjelasan rekomendasi menggunakan Ollama (phi3).
    
    Fungsi ini menggunakan Ollama untuk membuat teks penjelasan yang:
    - Ramah dan natural
    - Menjelaskan mengapa setiap film cocok
    - Memberikan tips menonton
    
    [LANGGRAPH] Node keempat (terakhir sebelum END).
    [LANGSMITH] Menggunakan @traceable via run_explain_chain_traced()
                agar tercatat sebagai span di LangSmith dashboard.
    Membaca: state["ranked_movies"], state["user_request"], state["detected_genre"]
    Menulis: explanation, final_output
    
    Args:
        state: State saat ini
    
    Returns:
        dict: Update ke State berisi penjelasan dari Ollama (phi3)
    """
    console.print("\n[bold blue][WRITE]️  NODE 4: Membuat penjelasan dengan Ollama (phi3)...[/bold blue]")
    
    ranked_movies  = state["ranked_movies"]
    user_request   = state["user_request"]
    detected_genre = state["detected_genre"]
    
    if not ranked_movies:
        explanation = "Maaf, tidak ada film yang cocok dengan permintaan Anda."
        return {
            "explanation": explanation,
            "final_output": explanation
        }

    llm = create_llm()
    explain_chain = create_explain_chain(llm)

    movies_info = format_movies_for_prompt(ranked_movies)
 
    explanation = run_explain_chain_traced(
        chain=explain_chain,
        user_request=user_request,
        movies_info=movies_info,
        genre=detected_genre,
    )
    
    console.print("  [OK] Penjelasan berhasil dibuat!")
    
    return {
        "explanation": explanation,
        "final_output": explanation,  
    }


# MEMBANGUN GRAPH
def build_recommendation_graph():
    """
    Membangun dan mengompilasi workflow LangGraph.
    
    [LANGGRAPH] Langkah-langkah membangun StateGraph:
    1. Buat StateGraph dengan class State
    2. Tambahkan node-node (add_node)
    3. Tambahkan edge/koneksi (add_edge)
    4. Kompilasi graph (compile)
    
    Struktur workflow:
    START -> analyze_request -> search_movies -> rank_movies -> generate_explanation -> END
    
    Returns:
        CompiledGraph: Graph yang siap digunakan
    """
    # Inisialisasi StateGraph dengan definisi State
    builder = StateGraph(RecommendationState)
    
    # Tambahkan node-node ke graph
    builder.add_node("analyze_request",     analyze_request)
    builder.add_node("search_movies",       search_movies)
    builder.add_node("rank_movies",         rank_movies)
    builder.add_node("generate_explanation", generate_explanation)
    
    # Tambahkan edges (koneksi antar node)
    builder.add_edge(START,               "analyze_request")
    # Node satu ke berikutnya
    builder.add_edge("analyze_request",   "search_movies")
    builder.add_edge("search_movies",     "rank_movies")
    builder.add_edge("rank_movies",       "generate_explanation")
    # Node terakhir -> END
    builder.add_edge("generate_explanation", END)
    
    # kompilasi graph menjadi executable
    graph = builder.compile()
    
    console.print("[green][OK] LangGraph workflow berhasil dikompilasi![/green]")
    
    return graph


# FUNGSI UTAMA UNTUK MENJALANKAN GRAPH
def run_recommendation(user_request: str) -> dict:
    """
    Menjalankan workflow rekomendasi film end-to-end.
    
    [LANGGRAPH] Fungsi ini:
    1. Membangun graph
    2. Membuat initial state
    3. Memanggil graph.invoke() untuk menjalankan workflow
    
    Args:
        user_request: Permintaan pengguna dalam bahasa alami
    
    Returns:
        dict: State akhir berisi semua hasil dari setiap node
    """
    # Bangun graph
    graph = build_recommendation_graph()
    
    initial_state: RecommendationState = {
        "user_request":    user_request,
        "analyzed_intent": {},
        "detected_genre":  "",
        "all_genres":      [],          
        "genre_confidence": "",
        "found_movies":    [],
        "search_status":   "",
        "ranked_movies":   [],
        "explanation":     "",
        "final_output":    "",
    }
    
    final_state = graph.invoke(initial_state)
    return final_state

if __name__ == "__main__":
    result = run_recommendation("Saya ingin menonton film horor Indonesia yang seram")
    print("\n" + "="*60)
    print("HASIL REKOMENDASI:")
    print("="*60)
    print(result.get("final_output", "Tidak ada hasil"))
