#!/usr/bin/env python3
"""Atualizador conservador: fast-forward do GitHub, sem tocar nos dados locais."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_REMOTE = "https://github.com/limazk/JARVIS"


def git(*args, timeout=20):
    return subprocess.run(["git", "-c", "core.fileMode=false", "-C", str(ROOT), *args],
                          capture_output=True, text=True, timeout=timeout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not (ROOT / ".git").exists():
        print("Instalação sem .git: atualização automática indisponível.")
        return 0
    try:
        remote = git("remote", "get-url", "origin")
        if remote.returncode or remote.stdout.strip().removesuffix(".git") not in (
            EXPECTED_REMOTE, "git@github.com:limazk/JARVIS"
        ):
            print("Origem Git não reconhecida; atualização ignorada.")
            return 0
        branch = git("branch", "--show-current")
        if branch.stdout.strip() != "main":
            print("Branch diferente de main; atualização ignorada.")
            return 0
        status = git("status", "--porcelain", "--untracked-files=no")
        if status.returncode or status.stdout.strip():
            print("Alterações locais detectadas; atualização ignorada.")
            return 0
        fetch = git("fetch", "--quiet", "origin", "main", timeout=25)
        if fetch.returncode:
            print("Sem conexão ou falha ao consultar atualização:", fetch.stderr.strip()[:180])
            return 0
        local = git("rev-parse", "HEAD").stdout.strip()
        remote_head = git("rev-parse", "FETCH_HEAD").stdout.strip()
        if local == remote_head:
            print("ROTINA atualizado.")
            return 0
        ancestor = git("merge-base", "--is-ancestor", "HEAD", "FETCH_HEAD")
        if ancestor.returncode:
            print("Histórico divergente; atualização ignorada.")
            return 0
        if not args.apply:
            print("Atualização disponível:", remote_head[:10])
            return 0
        # Somente fast-forward, sem reset, sem sobrescrever alterações locais.
        update = git("merge", "--ff-only", "FETCH_HEAD", timeout=20)
        if update.returncode:
            print("Não foi possível aplicar atualização:", update.stderr.strip()[:200])
            return 1
        print("Atualização aplicada:", remote_head[:10])
    except (OSError, subprocess.TimeoutExpired) as exc:
        print("Atualização indisponível:", exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
