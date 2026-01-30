import re
import json
import typer
from rich import print

from .engine import run_batch, load_users, save_users
from .query import why_item, user_history
from .redemption import redeem
from .ledger import append_event
from .projects import project_paths

from .llm_explain import (
    answer_item_question,
    answer_general_question,
    format_result_card,
)

app = typer.Typer()

ITEM_ID_RE = re.compile(r"\b(img_\d+)\b", re.IGNORECASE)


# -------- Robust intent detection (NO exact phrases needed) --------
def wants_all_results(text: str) -> bool:
    t = text.lower().strip()

    # "everything"
    if "everything" in t or "all items" in t or "for all" in t:
        return True

    # show + results anywhere in the message ("show me results", "please show results", etc.)
    if ("show" in t or "print" in t or "display" in t) and ("result" in t or "results" in t):
        return True

    return False


def wants_single_item_card(text: str) -> bool:
    t = text.lower().strip()
    # show/print/display + result/summary/output for current/last item
    return (("show" in t or "print" in t or "display" in t) and
            ("result" in t or "summary" in t or "output" in t or "report" in t))


def load_all_item_ids(project_id: str):
    items_path = project_paths(project_id)["items"]
    with open(items_path, "r", encoding="utf-8") as f:
        items = json.load(f)
    return [it["item_id"] for it in items]


@app.command()
def run(project_id: str = typer.Option("poq_project", "--project-id")):
    run_batch(project_id)
    print("[green]Batch completed.[/green]")
    print(f"[cyan]Ledger:[/cyan] {project_paths(project_id)['ledger']}")


@app.command()
def why(item_id: str, project_id: str = typer.Option("poq_project", "--project-id")):
    print(why_item(project_id, item_id))


@app.command()
def history(user_id: str, project_id: str = typer.Option("poq_project", "--project-id")):
    print(user_history(project_id, user_id))


@app.command()
def redeem_tokens(
    user_id: str,
    amount: float = 1000.0,
    project_id: str = typer.Option("poq_project", "--project-id"),
):
    users = load_users()
    info = redeem(user_id, amount, users)
    save_users(users)

    ledger = project_paths(project_id)["ledger"]
    append_event(ledger, "REDEMPTION_REQUESTED", {"project_id": project_id, "user_id": user_id, "amount": amount})
    append_event(ledger, "REDEMPTION_CONFIRMED", {"project_id": project_id, **info})

    print(f"[green]Redeemed {amount} tokens for {user_id}.[/green]")
    print(info)


@app.command()
def chat(
    project_id: str = typer.Option("poq_project", "--project-id"),
    model: str = typer.Option("llama-3.1-8b-instant", "--model"),
):
    print("[bold green]PoQ Continuous Chat[/bold green]")
    print("[dim]Try:[/dim]")
    print("[dim]- show me results[/dim]")
    print("[dim]- show result for img_001[/dim]")
    print("[dim]- why img_001 labeled DOG?[/dim]")
    print("[dim]- payouts for img_001[/dim]")
    print("[dim]- history u1[/dim]")
    print("[dim]Type 'exit' to quit.[/dim]\n")

    last_item_id = None

    while True:
        msg = input("you> ").strip()
        if not msg:
            continue

        if msg.lower() in {"exit", "quit"}:
            break

        # --- Deterministic command: history u1 ---
        m = re.match(r"^\s*history\s+(\S+)\s*$", msg, flags=re.IGNORECASE)
        if m:
            user_id = m.group(1)
            print(user_history(project_id, user_id))
            continue

        # update last_item_id if present
        item_match = ITEM_ID_RE.search(msg)
        if item_match:
            last_item_id = item_match.group(1).lower()

        # --- SYSTEM MODE: show ALL results (deterministic, NO LLM) ---
        if wants_all_results(msg):
            item_ids = load_all_item_ids(project_id)
            print("\n[bold cyan]=== PROJECT RESULTS (ALL ITEMS) ===[/bold cyan]\n")

            for item_id in item_ids:
                info = why_item(project_id, item_id)
                print(format_result_card(info))
                print("-" * 60)

            print("\n[dim]End of results.[/dim]\n")
            continue

        # --- SYSTEM MODE: show result card for last item (deterministic) ---
        if wants_single_item_card(msg) and last_item_id is not None:
            info = why_item(project_id, last_item_id)
            print("\n[bold cyan]=== ITEM RESULT ===[/bold cyan]\n")
            print(format_result_card(info))
            print()
            continue

        # --- Item-specific explanation using LLM (grounded in item facts) ---
        if last_item_id is not None and (ITEM_ID_RE.search(msg) is not None or "why" in msg.lower() or "explain" in msg.lower()):
            info = why_item(project_id, last_item_id)
            answer = answer_item_question(info, question=msg, model=model)
            print(f"\nassistant> {answer}\n")
            continue

        # --- Otherwise: general project question (LLM with rules) ---
        answer = answer_general_question(msg, model=model)
        print(f"\nassistant> {answer}\n")


if __name__ == "__main__":
    app()
