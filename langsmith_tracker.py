import os
from dotenv import load_dotenv
load_dotenv()
# IMPORTS
try:
    from langsmith import Client, traceable
except ImportError:
    Client = None
    def traceable(name=None, run_type=None):
        def decorator(func):
            return func
        return decorator

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

console = Console(legacy_windows=False)

# INISIALISASI CLIENT
def get_langsmith_client():
    """
    Membuat dan mengembalikan instance LangSmith Client.
    [LANGSMITH] langsmith.Client() digunakan untuk:
    - Membuat feedback (create_feedback)
    - Membaca run/trace (list_runs, read_run)
    - Membuat dataset evaluasi (create_dataset)
    Returns:
        Client | None: LangSmith client atau None jika tidak aktif
    """
    langsmith_enabled = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    api_key = os.getenv("LANGCHAIN_API_KEY", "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")

    if not langsmith_enabled or not api_key or api_key == "your_langsmith_api_key_here":
        return None

    try:
        #Inisialisasi Client
        client = Client(
            api_key=api_key,
            api_url=os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com"),
        )
        return client
    except Exception as e:
        console.print(f"[yellow][WARN] Gagal inisialisasi LangSmith Client: {e}[/yellow]")
        return None


# LOG FEEDBACK PENGGUNA
def log_user_feedback(run_id: str, score: float, comment: str = ""):
    """
    Menyimpan feedback pengguna ke LangSmith Dashboard.

    [LANGSMITH] Menggunakan client.create_feedback() untuk:
    - Mengirim skor (0.0 - 1.0) ke LangSmith
    - Menyimpan komentar opsional dari pengguna
    - Feedback akan terlihat di dashboard LangSmith

    Args:
        run_id: ID run LangSmith yang dinilai
        score: Skor 0.0 (jelek) sampai 1.0 (bagus)
        comment: Komentar tambahan (opsional)

    Returns:
        bool: True jika berhasil, False jika gagal
    """
    client = get_langsmith_client()
    if not client:
        return False

    try:
        client.create_feedback(
            run_id=run_id,
            key="user_rating",         
            score=score,                
            comment=comment,           
            feedback_source_type="api", 
        )
        console.print(
            f"[green][LANGSMITH] Feedback berhasil dikirim![/green] "
            f"[dim]Score: {score:.1f} | Run ID: {run_id[:8]}...[/dim]"
        )
        return True
    except Exception as e:
        console.print(f"[yellow][WARN] Gagal mengirim feedback ke LangSmith: {e}[/yellow]")
        return False

#AMBIL RUN TERBARU
def get_latest_run_id(project_name: str | None = None) -> str | None:
    """
    Mengambil run_id dari eksekusi LangSmith terbaru.

    [LANGSMITH] Menggunakan client.list_runs() untuk:
    - Mengambil daftar run dari project
    - Mendapatkan run_id untuk dipakai di create_feedback

    Args:
        project_name: Nama project LangSmith (opsional)

    Returns:
        str | None: run_id terbaru atau None jika gagal
    """
    client = get_langsmith_client()
    if not client:
        return None

    try:
        project = project_name or os.getenv("LANGCHAIN_PROJECT", "rekomendasi-film")
        runs = list(client.list_runs(
            project_name=project,
            execution_order=1,          
            limit=1,                  
        ))

        if runs:
            return str(runs[0].id)
        return None

    except Exception as e:
        console.print(f"[dim yellow][LANGSMITH] Tidak bisa ambil run ID: {e}[/dim yellow]")
        return None


#TAMPILKAN STATUS LANGSMITH
def print_langsmith_status():
    """
    Tampilkan status koneksi LangSmith di terminal.
    """
    enabled  = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    api_key  = os.getenv("LANGCHAIN_API_KEY", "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")
    project  = os.getenv("LANGCHAIN_PROJECT", "rekomendasi-film")
    has_key  = bool(api_key) and api_key != "your_langsmith_api_key_here"

    table = Table(
        title="[bold cyan]STATUS LANGSMITH[/bold cyan]",
        box=box.ROUNDED,
        border_style="cyan",
        show_header=False,
    )
    table.add_column("Key",   style="dim",        width=22)
    table.add_column("Value", style="bold white",  min_width=30)

    table.add_row(
        "Tracing Aktif",
        "[green]✓ Ya[/green]" if enabled else "[red]✗ Tidak[/red]"
    )
    table.add_row(
        "API Key",
        "[green]✓ Terdeteksi[/green]" if has_key else "[red]✗ Tidak ada / placeholder[/red]"
    )
    table.add_row("Project", f"[yellow]{project}[/yellow]")
    table.add_row(
        "Dashboard",
        "[link=https://smith.langchain.com]https://smith.langchain.com[/link]"
    )
    table.add_row(
        "Fitur Aktif",
        "[dim]Auto-tracing, @traceable, Feedback Logging[/dim]"
    )

    console.print()
    console.print(table)
    console.print()


#TAMPILKAN TRACE URL SETELAH RUN
def print_trace_url(run_id: str | None = None):
    """
    Tampilkan URL trace LangSmith setelah eksekusi selesai.

    Args:
        run_id: ID run (opsional). Jika None, ambil otomatis.
    """
    enabled = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    project = os.getenv("LANGCHAIN_PROJECT", "rekomendasi-film")

    if not enabled:
        return
    if run_id:
        url = f"https://smith.langchain.com/o/~/projects/p/{project}/r/{run_id}"
    else:
        url = f"https://smith.langchain.com/o/~/projects/p/{project}"

    console.print(
        Panel(
            f"[bold cyan][LANGSMITH] Trace tersimpan![/bold cyan]\n"
            f"[dim]Lihat detail eksekusi (setiap node, token, latency) di:[/dim]\n"
            f"[link={url}]{url}[/link]\n\n"
            f"[dim]Project: {project} | Run ID: {run_id[:12] + '...' if run_id else 'lihat dashboard'}[/dim]",
            border_style="cyan",
            padding=(1, 2),
        )
    )
