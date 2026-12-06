import csv
import json
from datetime import datetime
from pathlib import Path


def gerar_relatorios(
    pasta_saida: Path,
    itens: list[dict],
    caminho_log: str = "logs/execucoes.log",
) -> dict[str, Path]:
    pasta_saida.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    caminho_csv = pasta_saida / f"relatorio_{stamp}.csv"
    caminho_json = pasta_saida / f"relatorio_{stamp}.json"
    caminho_md = pasta_saida / f"relatorio_{stamp}.md"

    colunas = [
        "arquivo",
        "categoria",
        "extensao",
        "status",
        "tamanho_bytes",
        "sha256",
        "destino",
        "observacao",
    ]

    with caminho_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=colunas, delimiter=";")
        writer.writeheader()
        for item in itens:
            writer.writerow({c: item.get(c, "") for c in colunas})

    total = len(itens)
    novos = sum(1 for i in itens if i.get("status") == "novo")
    duplicados = sum(1 for i in itens if i.get("status") == "duplicado")
    erros = sum(1 for i in itens if i.get("status") == "erro")
    conflitos = [
        i for i in itens if "nome ja existia" in str(i.get("observacao", "")).lower()
    ]

    resumo_json = {
        "gerado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "log_execucao": caminho_log,
        "resumo": {
            "total": total,
            "novos": novos,
            "duplicados": duplicados,
            "conflitos_nome_resolvidos": len(conflitos),
            "erros": erros,
        },
        "itens": itens,
    }
    caminho_json.write_text(
        json.dumps(resumo_json, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    linhas_md = [
        "# Relatório Executivo de Triagem",
        "",
        f"- **Gerado em:** {resumo_json['gerado_em']}",
        f"- **Total processado:** {total}",
        f"- **Novos catalogados:** {novos}",
        f"- **Duplicados isolados:** {duplicados}",
        f"- **Conflitos de nomes resolvidos:** {len(conflitos)}",
        f"- **Erros:** {erros}",
        "",
    ]

    if conflitos:
        linhas_md.extend([
            "## Conflitos de Nomes Resolvidos",
            "",
            "| Ficheiro Original | Novo Destino | Observação |",
            "|---|---|---|",
        ])
        for c in conflitos:
            linhas_md.append(
                f"| `{c.get('arquivo', '')}` | `{c.get('destino', '')}` | {c.get('observacao', '')} |"
            )
        linhas_md.append("")

    linhas_md.extend([
        "## Detalhamento dos Ficheiros",
        "",
        "| Ficheiro | Categoria | Status | Destino | Observação |",
        "|---|---|---|---|---|",
    ])

    if itens:
        for i in itens:
            linhas_md.append(
                f"| `{i.get('arquivo', '')}` | {i.get('categoria', '')} | {i.get('status', '')} | `{i.get('destino', '')}` | {i.get('observacao', '')} |"
            )
    else:
        linhas_md.append("| _Nenhum ficheiro na entrada_ | - | - | - | - |")

    linhas_md.extend([
        "",
        "---",
        f"_Log de auditoria:_ `{caminho_log}`",
    ])

    caminho_md.write_text("\n".join(linhas_md) + "\n", encoding="utf-8")

    return {
        "csv": caminho_csv,
        "json": caminho_json,
        "markdown": caminho_md,
    }
