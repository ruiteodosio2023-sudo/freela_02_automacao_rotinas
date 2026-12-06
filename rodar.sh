#!/data/data/com.termux/files/usr/bin/bash
set -e

cd ~/projetos/freela_02_automacao_rotinas
mkdir -p entrada saida logs
python rotinas.py
