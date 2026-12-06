import csv
import datetime
import hashlib
import json
import logging
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
PASTA_ENTRADA = BASE / "entrada"
PASTA_SAIDA = BASE / "saida"
PASTA_LOGS = BASE / "logs"

for p in (PASTA_ENTRADA, PASTA_SAIDA, PASTA_LOGS):
    p.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=PASTA_LOGS / "rotina.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    encoding="utf-8",
)

CATEGORIAS = {
    "briefs_e_textos": {".txt", ".md", ".rtf", ".doc", ".docx"},
    "planilhas_e_dados": {".csv", ".xlsx", ".xls", ".json", ".xml"},
    "documentos_e_pdfs": {".pdf"},
    "imagens_e_midia": {".png", ".jpg", ".jpeg", ".webp"},
    "pacotes_e_codigo": {".zip", ".rar", ".7z", ".py", ".sql"},
}

def classificar_extensao(ext: str) -> str:
    ext = ext.lower()
    for nome_cat, exts in CATEGORIAS.items():
        if ext in exts:
            return nome_cat
    return "outros"

def hash_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()[:12]

def carregar_historico(caminho_json: Path) -> dict:
    if not caminho_json.exists():
        return {}
    try:
        dados = json.loads(caminho_json.read_text(encoding="utf-8"))
        return {item.get("hash_curto"): item for item in dados if item.get("hash_curto")}
    except Exception:
        return {}

def executar_rotina_diaria():
    logging.info("=== Inicio da rotina diaria de freelancer ===")
    agora_dt = datetime.datetime.now()
    data_hora = agora_dt.strftime("%Y-%m-%d %H:%M:%S")
    dia_str = agora_dt.strftime("%Y-%m-%d")

    historico_path = PASTA_SAIDA / "resumo_diario_freela.json"
    historico_existente = carregar_historico(historico_path)
    registros = list(historico_existente.values())

    novos_count = 0
    duplicados_count = 0
    total_bytes_hoje = 0

    arquivos = [f for f in sorted(PASTA_ENTRADA.iterdir()) if f.is_file()]

    for arq in arquivos:
        h_curto = hash_arquivo(arq)
        categoria = classificar_extensao(arq.suffix)
        pasta_cat = PASTA_SAIDA / categoria
        pasta_cat.mkdir(parents=True, exist_ok=True)
        destino = pasta_cat / arq.name

        if h_curto in historico_existente:
            duplicados_count += 1
            shutil.move(str(arq), str(destino))
            logging.warning("Arquivo duplicado movido para '%s': %s (hash=%s)", destino, arq.name, h_curto)
            continue

        shutil.move(str(arq), str(destino))
        tamanho = destino.stat().st_size
        total_bytes_hoje += tamanho
        novos_count += 1

        item = {
            "data_hora": data_hora,
            "dia": dia_str,
            "arquivo": arq.name,
            "categoria": categoria,
            "extensao": arq.suffix.lower() or "sem_ext",
            "tamanho_bytes": tamanho,
            "tamanho_kb": round(tamanho / 1024, 2),
            "hash_curto": h_curto,
            "destino": str(destino),
        }
        registros.append(item)
        historico_existente[h_curto] = item
        logging.info("Processado '%s' [%s] (%d B) -> %s", arq.name, categoria, tamanho, destino)

    csv_path = PASTA_SAIDA / "resumo_diario_freela.csv"
    campos = [
        "data_hora", "dia", "arquivo", "categoria", "extensao",
        "tamanho_bytes", "tamanho_kb", "hash_curto", "destino"
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(registros)

    historico_path.write_text(
        json.dumps(registros, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    resumo_msg = (
        f"Rotina diaria [{dia_str}] -> Novos: {novos_count} | "
        f"Duplicados: {duplicados_count} | Volume hoje: {round(total_bytes_hoje / 1024, 2)} KB"
    )
    logging.info(resumo_msg)
    print(resumo_msg)
    print(f"Relatorio CSV: {csv_path}")

if __name__ == "__main__":
    executar_rotina_diaria()
