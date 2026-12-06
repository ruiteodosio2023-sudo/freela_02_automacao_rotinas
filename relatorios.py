import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def _formatar_tamanho(tamanho_bytes: int) -> str:
    if tamanho_bytes < 1024:
        return f"{tamanho_bytes} B"
    if tamanho_bytes < 1024 * 1024:
        return f"{tamanho_bytes / 1024:.2f} KB"
    return f"{tamanho_bytes / (1024 * 1024):.2f} MB"


def gerar_relatorios(pasta_saida: Path, itens: list[dict], referencia: str | None = None) -> dict[str, Path]:
    pasta_saida.mkdir(parents=True, exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ref = referencia or datetime.now().strftime("%Y-%m-%d")

    total_arquivos = len(itens)
    novos = [i for i in itens if i.get("status") == "novo"]
    duplicados = [i for i in itens if i.get("status") == "duplicado"]
    erros = [i for i in itens if i.get("status") == "erro"]
    volume_total_bytes = sum(int(i.get("tamanho_bytes", 0)) for i in itens)
    volume_novos_bytes = sum(int(i.get("tamanho_bytes", 0)) for i in novos)

    por_categoria = defaultdict(lambda: {"quantidade": 0, "novos": 0, "duplicados": 0, "bytes": 0})
    for item in itens:
        cat = item.get("categoria", "sem_categoria")
        por_categoria[cat]["quantidade"] += 1
        por_categoria[cat]["bytes"] += int(item.get("tamanho_bytes", 0))
        if item.get("status") == "novo":
            por_categoria[cat]["novos"] += 1
        elif item.get("status") == "duplicado":
            por_categoria[cat]["duplicados"] += 1

    csv_path = pasta_saida / f"relatorio_detalhado_{ref}.csv"
    json_path = pasta_saida / f"relatorio_executivo_{ref}.json"
    resumo_path = pasta_saida / f"resumo_executivo_{ref}.md"

    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "data_execucao",
                "arquivo",
                "categoria",
                "extensao",
                "status",
                "tamanho_bytes",
                "tamanho_formatado",
                "sha256_curto",
                "destino",
                "observacao",
            ],
            delimiter=";",
        )
        writer.writeheader()
        for item in itens:
            writer.writerow({
                "data_execucao": agora,
                "arquivo": item.get("arquivo", ""),
                "categoria": item.get("categoria", ""),
                "extensao": item.get("extensao", ""),
                "status": item.get("status", ""),
                "tamanho_bytes": int(item.get("tamanho_bytes", 0)),
                "tamanho_formatado": _formatar_tamanho(int(item.get("tamanho_bytes", 0))),
                "sha256_curto": str(item.get("sha256", ""))[:12],
                "destino": item.get("destino", ""),
                "observacao": item.get("observacao", ""),
            })

    payload_json = {
        "gerado_em": agora,
        "referencia": ref,
        "resumo": {
            "total_arquivos": total_arquivos,
            "novos": len(novos),
            "duplicados": len(duplicados),
            "erros": len(erros),
            "volume_total_bytes": volume_total_bytes,
            "volume_total_formatado": _formatar_tamanho(volume_total_bytes),
            "volume_novos_bytes": volume_novos_bytes,
            "volume_novos_formatado": _formatar_tamanho(volume_novos_bytes),
        },
        "por_categoria": {
            cat: {
                **dados,
                "volume_formatado": _formatar_tamanho(dados["bytes"]),
            }
            for cat, dados in sorted(por_categoria.items())
        },
        "itens": itens,
    }
    json_path.write_text(json.dumps(payload_json, indent=2, ensure_ascii=False), encoding="utf-8")

    linhas_md = [
        f"# Relatorio Executivo de Rotina - {ref}",
        f"- **Gerado em:** {agora}",
        f"- **Total processado:** {total_arquivos} ({_formatar_tamanho(volume_total_bytes)})",
        f"- **Novos:** {len(novos)} ({_formatar_tamanho(volume_novos_bytes)})",
        f"- **Duplicados:** {len(duplicados)}",
        f"- **Erros:** {len(erros)}",
        "",
        "## Resumo por categoria",
        "| Categoria | Total | Novos | Duplicados | Volume |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for cat, dados in sorted(por_categoria.items()):
        linhas_md.append(
            f"| {cat} | {dados['quantidade']} | {dados['novos']} | {dados['duplicados']} | {_formatar_tamanho(dados['bytes'])} |"
        )

    linhas_md.extend([
        "",
        "## Arquivos analisados",
    ])
    if not itens:
        linhas_md.append("- Nenhum arquivo encontrado na entrada.")
    else:
        for item in itens:
            nome = item.get("arquivo", "desconhecido")
            status = item.get("status", "n/a")
            cat = item.get("categoria", "n/a")
            tam = _formatar_tamanho(int(item.get("tamanho_bytes", 0)))
            hash_curto = str(item.get("sha256", ""))[:12]
            linhas_md.append(f"- `{nome}` - **{status}** | cat: `{cat}` | tam: `{tam}` | sha256: `{hash_curto}`")

    resumo_path.write_text("\n".join(linhas_md) + "\n", encoding="utf-8")

    return {
        "csv": csv_path,
        "json": json_path,
        "markdown": resumo_path,
    }
