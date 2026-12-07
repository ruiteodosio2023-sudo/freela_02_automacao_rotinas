import argparse
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from relatorios import gerar_relatorios

BASE_DIR = Path(__file__).resolve().parent
PASTA_ENTRADA = BASE_DIR / "entrada"
PASTA_SAIDA = BASE_DIR / "saida"
PASTA_LOGS = BASE_DIR / "logs"
ARQUIVO_HASHES = PASTA_LOGS / "hashes_vistos.json"
ARQUIVO_LOG = PASTA_LOGS / "execucoes.log"

EXTENSOES_IGNORADAS = {".tmp", ".part", ".crdownload", ".download", ".bak"}

CATEGORIAS = {
    "documentos": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf"},
    "planilhas": {".csv", ".xls", ".xlsx", ".ods"},
    "imagens": {".png", ".jpg", ".jpeg", ".webp", ".gif"},
    "codigo": {".py", ".sh", ".json", ".html", ".css", ".js"},
}


def detectar_categoria(extensao: str) -> str:
    ext = extensao.lower()
    for categoria, extensoes in CATEGORIAS.items():
        if ext in extensoes:
            return categoria
    return "outros"


def calcular_sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def carregar_hashes() -> dict:
    if not ARQUIVO_HASHES.exists():
        return {}
    try:
        dados = json.loads(ARQUIVO_HASHES.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except Exception:
        return {}


def salvar_hashes(hashes: dict) -> None:
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    ARQUIVO_HASHES.write_text(json.dumps(hashes, indent=2, ensure_ascii=False), encoding="utf-8")


def registrar_log(linha: str) -> None:
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    with ARQUIVO_LOG.open("a", encoding="utf-8") as f:
        f.write(linha + "\n")


def resolver_destino(destino: Path) -> Path:
    if not destino.exists():
        return destino
    contador = 1
    while True:
        candidato = destino.with_name(f"{destino.stem}_{contador}{destino.suffix}")
        if not candidato.exists():
            return candidato
        contador += 1

def executar_rotina(dry_run: bool = False) -> None:
    PASTA_ENTRADA.mkdir(parents=True, exist_ok=True)
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)

    hashes_vistos = carregar_hashes()
    itens_relatorio = []

    arquivos = sorted(
        [p for p in PASTA_ENTRADA.iterdir() if p.is_file() and p.name != ".gitkeep"],
        key=lambda p: p.name.lower(),
    )

    for arquivo in arquivos:
        extensao = arquivo.suffix.lower()
        categoria = detectar_categoria(extensao)
        tamanho_bytes = arquivo.stat().st_size

        try:
            digest = calcular_sha256(arquivo)
            if digest in hashes_vistos:
                destino_dup = resolver_destino(PASTA_SAIDA / "_duplicados" / arquivo.name)
                if not dry_run:
                    destino_dup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(arquivo), str(destino_dup))
                itens_relatorio.append({
                    "arquivo": arquivo.name,
                    "categoria": categoria,
                    "extensao": extensao,
                    "status": "duplicado",
                    "tamanho_bytes": tamanho_bytes,
                    "sha256": digest,
                    "destino": str(destino_dup.relative_to(BASE_DIR)),
                    "observacao": (
                        f"[DRY-RUN] Duplicado de {hashes_vistos[digest].get('arquivo', 'arquivo anterior')}"
                        if dry_run
                        else f"Duplicado de {hashes_vistos[digest].get('arquivo', 'arquivo anterior')}"
                    ),
                })
            else:
                destino_final = resolver_destino(PASTA_SAIDA / categoria / arquivo.name)
                if not dry_run:
                    destino_final.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(arquivo), str(destino_final))
                    hashes_vistos[digest] = {
                        "arquivo": arquivo.name,
                        "destino": str(destino_final.relative_to(BASE_DIR)),
                        "registrado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                itens_relatorio.append({
                    "arquivo": arquivo.name,
                    "categoria": categoria,
                    "extensao": extensao,
                    "status": "novo",
                    "tamanho_bytes": tamanho_bytes,
                    "sha256": digest,
                    "destino": str(destino_final.relative_to(BASE_DIR)),
                    "observacao": "[DRY-RUN] Simulacao sem mover arquivo" if dry_run else "Movido e catalogado com sucesso",
                })
        except Exception as erro:
            itens_relatorio.append({
                "arquivo": arquivo.name,
                "categoria": categoria,
                "extensao": extensao,
                "status": "erro",
                "tamanho_bytes": tamanho_bytes,
                "sha256": "",
                "destino": "",
                "observacao": str(erro),
            })

    if not dry_run:
        salvar_hashes(hashes_vistos)

    caminhos = gerar_relatorios(PASTA_SAIDA, itens_relatorio, caminho_log=str(ARQUIVO_LOG.relative_to(BASE_DIR)))

    total = len(itens_relatorio)
    novos = sum(1 for i in itens_relatorio if i["status"] == "novo")
    duplicados = sum(1 for i in itens_relatorio if i["status"] == "duplicado")
    erros = sum(1 for i in itens_relatorio if i["status"] == "erro")
    modo = "DRY-RUN" if dry_run else "REAL"
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    linha_log = (
        f"[{agora}] modo={modo} total={total} novos={novos} "
        f"duplicados={duplicados} erros={erros} csv={caminhos['csv'].name}"
    )
    registrar_log(linha_log)

    print(f"Resumo [{modo}] -> Total: {total} | Novos: {novos} | Duplicados: {duplicados} | Erros: {erros}")
    print(f"Relatorios: {caminhos['csv'].name}, {caminhos['json'].name}, {caminhos['markdown'].name}")
    print(f"Log atualizado em: {ARQUIVO_LOG.relative_to(BASE_DIR)}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automacao de rotina diaria de arquivos para freela.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula a triagem e gera relatorios sem mover arquivos nem alterar hashes_vistos.json.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    executar_rotina(dry_run=args.dry_run)
