EMULATE TOOL - COMO GERAR E PUBLICAR O EXE (Windows)
=====================================================

GERAR O EXE
1. (Opcional) Coloque Manufaktur.ttf nesta pasta: ela vai pra dentro do exe (sem ela o exe usa Segoe UI).
2. Rode:  build_exe.bat admin
   (a primeira vez demora vários minutos: o Nuitka baixa um compilador C)
3. O exe sai em:  dist\Emulate Tool.exe
   As configurações ficam do LADO do exe (cooldown_indicator_config.json, mana_overlay_custom.png, decorations\).

PUBLICAR UMA VERSÃO NOVA (seus amigos recebem pelo "Update now")
1. Em CooldownIndicator.py suba a versão:  APP_VERSION = "1.3.7.2"
   (regra: versão do RLAT original + um número nosso. Ex.: o original lançou 1.3.8 -> a nossa vira 1.3.8.1)
2. Rode os testes:   .venv\Scripts\python -m pytest tests
3. Gere o exe:       build_exe.bat admin
4. Gere o version.txt:   .venv\Scripts\python tools\make_version_txt.py "o que mudou"
5. Commit + push:    git commit -am "Versão 1.3.7.2" && git push
6. Release (com o GitHub CLI logado):
       copy "dist\Emulate Tool.exe" Emulate.Tool.exe
       gh release create v1.3.7.2 Emulate.Tool.exe --title "Emulate Tool 1.3.7.2" --notes "o que mudou"
   O nome do arquivo TEM que ser Emulate.Tool.exe (é o que o atualizador procura).
   O programa confere o checksum do exe antes de instalar: um download quebrado é recusado.

PUXAR ATUALIZAÇÕES DO RLAT ORIGINAL
   Rode  atualizar_do_original.bat  (busca o original, mostra o que mudou e só junta depois da revisão).
   Revise o upstream_diff.txt (ou peça pro Claude revisar) ANTES de continuar: é código de outra pessoa.
   Se der conflito: mantenha as linhas marcadas com  # EMULATE  e a versão nova do original no resto.

SEGURANÇA
- O repositório é público; nunca coloque senha ou token em nenhum arquivo.
- Quem controla o repositório controla o que o exe dos seus amigos instala: deixe a verificação em duas etapas ligada no GitHub.
