EMULATE TOOL - COMO GERAR E PUBLICAR O EXE (Windows)
=====================================================

GERAR O EXE
1. (Opcional) Coloque Manufaktur.ttf nesta pasta: ela vai pra dentro do exe (sem ela o exe usa Segoe UI).
2. Rode:  build_exe.bat admin
   (a primeira vez demora varios minutos: o Nuitka baixa um compilador C)
3. O exe sai em:  dist\Emulate Tool.exe
   As configuracoes ficam do LADO do exe (cooldown_indicator_config.json, mana_overlay_custom.png, decorations\).

PUBLICAR UMA VERSAO NOVA (seus amigos recebem pelo "Update now")
1. Em CooldownIndicator.py suba a versao:  APP_VERSION = "1.3.7.2"
   (regra: versao do RLAT original + um numero nosso. Ex.: o original lancou 1.3.8 -> a nossa vira 1.3.8.1)
2. Rode os testes:   .venv\Scripts\python -m pytest tests
3. Gere o exe:       build_exe.bat admin
4. Gere o version.txt:   .venv\Scripts\python tools\make_version_txt.py "o que mudou"
5. Commit + push:    git commit -am "Versao 1.3.7.2" && git push
6. Release (com o GitHub CLI logado):
       copy "dist\Emulate Tool.exe" Emulate.Tool.exe
       gh release create v1.3.7.2 Emulate.Tool.exe --title "Emulate Tool 1.3.7.2" --notes "o que mudou"
   O nome do arquivo TEM que ser Emulate.Tool.exe (e o que o atualizador procura).
   O programa confere o checksum do exe antes de instalar: um download quebrado e recusado.

PUXAR ATUALIZACOES DO RLAT ORIGINAL
   Rode  atualizar_do_original.bat  (busca o original, mostra o que mudou e so junta depois da revisao).
   Revise o upstream_diff.txt (ou peca pro Claude revisar) ANTES de continuar: e codigo de outra pessoa.
   Se der conflito: mantenha as linhas marcadas com  # EMULATE  e a versao nova do original no resto.

SEGURANCA
- O repositorio e publico; nunca coloque senha ou token em nenhum arquivo.
- Quem controla o repositorio controla o que o exe dos seus amigos instala: deixe a verificacao em duas etapas ligada no GitHub.
