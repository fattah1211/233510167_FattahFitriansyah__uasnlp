import pandas as pd
import numpy as np
from config import DATASET_PATH, MIN_VOTES
from rich.console import Console

console = Console()
def load_dataset() -> pd.DataFrame:
    """
    Memuat dataset film Indonesia dari file CSV.
    
    Returns:
        pd.DataFrame: DataFrame berisi data film yang sudah dibersihkan
    """
    try:
        console.print(f"[cyan][DIR] Memuat dataset dari:[/cyan] {DATASET_PATH}")

        df = pd.read_csv(DATASET_PATH)
        
        console.print(f"[green][OK] Dataset berhasil dimuat:[/green] {len(df)} film ditemukan")

        df = clean_dataset(df)
        
        return df
    
    except FileNotFoundError:
        console.print(f"[red][ERR] File CSV tidak ditemukan: {DATASET_PATH}[/red]")
        console.print("[yellow]Pastikan file indonesian_movies.csv ada di folder proyek[/yellow]")
        raise


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Membersihkan dan memproses dataset.
    
    Args:
        df: DataFrame mentah dari CSV
    
    Returns:
        pd.DataFrame: DataFrame yang sudah dibersihkan
    """
    df["users_rating"] = pd.to_numeric(df["users_rating"], errors="coerce").fillna(0.0)
    df = df.sort_values("users_rating", ascending=False)
    df = df.drop_duplicates(subset=["title"], keep="first")

    df["genre"]        = df["genre"].fillna("Unknown")
    df["description"]  = df["description"].fillna("Tidak ada deskripsi")
    df["rating"]       = df["rating"].fillna(0.0)
    df["users_rating"] = df["users_rating"].fillna(0.0)
    df["votes"]        = df["votes"].fillna(0)
    df["directors"]    = df["directors"].fillna("Unknown")
    df["actors"]       = df["actors"].fillna("Unknown")
    df["year"]         = df["year"].fillna("Unknown")
    df["runtime"]      = df["runtime"].fillna("Unknown")
    df["languages"]    = df["languages"].fillna("Indonesian")

    df["votes"] = (
        df["votes"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace(".", "", regex=False)
        .str.strip()
        .replace("nan", "0")
        .replace("None", "0")
    )
    df["votes"] = pd.to_numeric(df["votes"], errors="coerce").fillna(0).astype(int)

    df["rating"]       = pd.to_numeric(df["rating"],       errors="coerce").fillna(0.0).astype(float)
    df["users_rating"] = pd.to_numeric(df["users_rating"], errors="coerce").fillna(0.0).astype(float)

    max_votes = df["votes"].max() if df["votes"].max() > 0 else 1
    df["vote_weight"] = df["votes"] / max_votes

    df["combined_score"] = (
        df["users_rating"] * 0.7 + 
        df["vote_weight"] * 3.0  
    ).round(2)

    df["genre_lower"] = df["genre"].str.lower()
    
    console.print(f"[green][OK] Dataset setelah pembersihan:[/green] {len(df)} film valid")
    
    return df


def filter_by_genre(df: pd.DataFrame, genre: str) -> pd.DataFrame:
    """
    Filter film berdasarkan genre.
    
    Args:
        df: DataFrame film lengkap
        genre: Nama genre yang dicari
    
    Returns:
        pd.DataFrame: Film yang cocok dengan genre
    """
    genre_lower = genre.lower()

    mask = df["genre_lower"].str.contains(genre_lower, na=False)
    filtered = df[mask].copy()
    
    return filtered


def get_dataset_info(df: pd.DataFrame) -> dict:
    """
    Mendapatkan informasi ringkas tentang dataset.
    
    Args:
        df: DataFrame film
    
    Returns:
        dict: Informasi dataset
    """
    all_genres = set()
    for genres_str in df["genre"].dropna():
        for g in str(genres_str).split(","):
            all_genres.add(g.strip())
    
    return {
        "total_films": len(df),
        "unique_genres": sorted(all_genres),
        "year_range": f"{df['year'].min()} - {df['year'].max()}",
        "avg_rating": round(df["users_rating"].mean(), 2),
    }


if __name__ == "__main__":
    df = load_dataset()
    info = get_dataset_info(df)
    print("\n[CHART] Informasi Dataset:")
    print(f"  Total Film    : {info['total_films']}")
    print(f"  Rentang Tahun : {info['year_range']}")
    print(f"  Rating Rata² : {info['avg_rating']}")
    print(f"  Genre Tersedia: {', '.join(info['unique_genres'][:10])}...")
