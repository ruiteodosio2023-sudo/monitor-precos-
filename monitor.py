import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def carregar_historico(caminho: Path) -> list[dict]:
    if not caminho.exists() or caminho.stat().st_size == 0:
        return []
    dados = json.loads(caminho.read_text(encoding="utf-8-sig"))
    return dados if isinstance(dados, list) else []


def parse_preco(texto: str) -> float:
    limpo = re.sub(r"[^\d,.]", "", texto or "")
    if not limpo:
        raise ValueError(f"Nao encontrei numero em: {texto!r}")
    if "," in limpo and "." in limpo:
        if limpo.rfind(",") > limpo.rfind("."):
            limpo = limpo.replace(".", "").replace(",", ".")
        else:
            limpo = limpo.replace(",", "")
    elif "," in limpo:
        partes = limpo.split(",")
        if len(partes[-1]) == 2:
            limpo = limpo.replace(".", "").replace(",", ".")
        else:
            limpo = limpo.replace(",", "")
    return float(limpo)


def ler_preco_de_fonte(caminho_str: str, indice: int, contem: str) -> float:
    caminho = Path(caminho_str)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo fonte nao encontrado: {caminho}")

    linhas: list[dict[str, str]] = []
    if caminho.suffix.lower() == ".json":
        bruto = json.loads(caminho.read_text(encoding="utf-8-sig"))
        if isinstance(bruto, list):
            linhas = [item for item in bruto if isinstance(item, dict)]
    else:
        with open(caminho, "r", newline="", encoding="utf-8-sig") as f:
            linhas = list(csv.DictReader(f))

    candidatos = [
        (r.get("valor") or "").strip()
        for r in linhas
        if not contem.strip() or contem.lower() in (r.get("valor") or "").lower() or contem.lower() in (r.get("chave") or "").lower()
    ]
    if not candidatos:
        raise ValueError("Nenhum registro correspondente encontrado na fonte.")
    if indice < 1 or indice > len(candidatos):
        raise IndexError(f"Indice {indice} fora do intervalo (1 a {len(candidatos)}).")

    return parse_preco(candidatos[indice - 1])


def listar_historico(historico: list[dict], item_filtro: str) -> None:
    registros = [
        r for r in historico
        if not item_filtro.strip() or item_filtro.lower() in str(r.get("item", "")).lower()
    ]
    if not registros:
        print("Nenhum registro encontrado no historico.")
        return

    resumo: dict[str, list[dict]] = {}
    for r in registros:
        nome = str(r.get("item", "Sem item"))
        resumo.setdefault(nome, []).append(r)

    for nome, itens in resumo.items():
        precos = [float(x["preco"]) for x in itens if "preco" in x]
        ultimo = precos[-1]
        menor = min(precos)
        maior = max(precos)
        print(f"- {nome}: {len(precos)} reg | Atual: {ultimo:.2f} | Min: {menor:.2f} | Max: {maior:.2f}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Monitor simples de precos em JSON")
    parser.add_argument("--item", default="", help="Nome do produto ou item")
    parser.add_argument("--preco", type=float, default=None, help="Preco atual manual")
    parser.add_argument("--fonte", default="", help="Arquivo CSV ou JSON gerado pelo scraper.py")
    parser.add_argument("--indice", type=int, default=1, help="Posicao (comeca em 1) dentro da fonte")
    parser.add_argument("--contem", default="", help="Filtro de texto na chave ou valor da fonte")
    parser.add_argument("--alvo", type=float, default=None, help="Preco alvo opcional")
    parser.add_argument("--arquivo", default="historico.json", help="Arquivo JSON de historico")
    parser.add_argument("--listar", action="store_true", help="Exibe resumo do historico salvo")
    args = parser.parse_args()

    caminho = Path(args.arquivo)
    historico = carregar_historico(caminho)

    if args.listar:
        listar_historico(historico, args.item)
        return 0

    if not args.item.strip():
        print("Erro: informe --item.")
        return 2

    try:
        if args.fonte.strip():
            preco_atual = ler_preco_de_fonte(args.fonte.strip(), args.indice, args.contem)
        elif args.preco is not None:
            preco_atual = args.preco
        else:
            print("Erro: informe --preco ou --fonte.")
            return 2
    except (OSError, ValueError, IndexError, json.JSONDecodeError) as exc:
        print(f"Erro ao obter preco: {exc}")
        return 1

    anteriores = [r["preco"] for r in historico if r.get("item") == args.item]

    registro = {
        "data": datetime.now(timezone.utc).isoformat(),
        "item": args.item,
        "preco": preco_atual,
    }
    historico.append(registro)
    caminho.write_text(json.dumps(historico, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Item: {args.item} | Preco atual: {preco_atual:.2f}")
    if anteriores:
        ultimo = anteriores[-1]
        diff = preco_atual - ultimo
        print(f"Ultimo preco: {ultimo:.2f} | Variacao: {diff:+.2f}")
    else:
        print("Primeiro registro deste item.")

    if args.alvo is not None:
        status = "ABAIXO/NO ALVO" if preco_atual <= args.alvo else "ACIMA DO ALVO"
        print(f"Alvo: {args.alvo:.2f} -> {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
