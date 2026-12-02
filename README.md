# Emulate Tool 🟢

Overlay e ajudante gratuito e open source pro **Rogue Lineage** (Roblox) no Windows, com o visual da raça **Navaran** (tema "Pure White Navaran").

É um fork do **[Rogue Lineage Assist Tool](https://github.com/rtcsim244144-hash/Rogue-Lineage-Assist-Tool)**, feito pelo rtcsim244144-hash (licença MIT). Todas as funções do original continuam aqui, e as atualizações vêm deste repositório. Valeu ao autor original pela ferramenta!

O programa lê o que aparece na tela e o que você aperta no teclado e no mouse, e mostra cooldowns e contadores por cima do jogo. **Ele não mexe nos arquivos nem na memória do jogo.**

> Não tem ligação com o Roblox, com os desenvolvedores do Rogue Lineage nem com o autor do Assist Tool original. Use por sua conta e risco: **as automações (Auto Bard, Alchemy / Smith, Snap Training, Day Farm) podem dar ban na conta.**

## O que ele faz

- **Caixas de cooldown na hotbar:** moves, M2 / snap spells, itens do inventário, buffs (Soul Berserk, Awakened, Bloodline, Flood, Galvanize e outros), shards (Lapidarist), músicas (Cadence) e poções.
- **Cooldown base preenchido sozinho:** digite o nome de um move conhecido (Action Surge, Pommel Strike, uma arma...) e as caixas de cooldown se preenchem. Os números que você digita nunca são sobrescritos. Snap Gelidus (3 s) e Snap Gate (6,5 s) mostram o cooldown fixo deles.
- **Mana overlay:** marcas de cast, % de mana e moedas de dash / PB. As magias que ele conhece (Viribus, Ignis, Gate, Snarvindur...) ganham as **marcas de mana automaticamente**, presas na tecla da magia (se você trocar a tecla, a marca acompanha). Magias guardadas no inventário ganham a marca no card do inventário.
- **House (Windows):** monte uma house com os amigos (Líder / Oficiais / Membros, códigos de convite de uso único) e veja **vida, buffs e tempo de poção** dos seus housemates na sua tela. Veja "House" abaixo.
- **Páginas de classe e raça:** opções por perfil pros dodges do Fischeran, pulo duplo do Whisperer, dashes do Dragon Sage / Faceless e outros.
- **Perfis:** salve, compartilhe e importe perfis com um código. Já vem com perfis padrão pra maioria das classes.
- **Teclas:** as teclas da hotbar, do gate e das poções podem ser uma tecla ou **Ctrl + uma tecla**.
- **Auto Bard** (Extras > Dash/PB CD > Cadence, **desligado por padrão**): toca o minigame da música enquanto uma música está tocando. ⚠️ **A moderação do Rogue Lineage não permite mais o Auto Bard** (por isso o original removeu na 1.3.2) — usar pode dar ban. Enquanto ele roda, **"Auto Bard is Active."** aparece sempre na tela, sem dar pra esconder nem mover, pra qualquer um ver que está sendo usado.
- **Contadores de KDA:** Grip / Death / Assist / Knocked. Clique esquerdo soma, clique direito diminui. Dá pra mover e redimensionar.
- **Instant Menu:** aperte uma tecla (padrão `[`) e o mouse vai até o botão Menu do jogo e clica.
- Automação de **Alchemy / Smith** e **Snap Training**.
- **Checklists** do lado da barra de mana e um **Gank Ping** que manda um print pra um webhook do Discord.
- Janela **What's New?** (lida das notas de release deste repositório) e um aviso de **Update Available** com o que mudou. Nada é instalado sem você clicar.

## Macros

Extras > Automação > **Macros** > **Importar .ahk**: cada hotkey do seu script de AutoHotkey vira uma macro do perfil ativo (Send, `{tecla down}` / `{tecla up}`, Click, Sleep / HyperSleep e o autoclick com `SetTimer`). Não precisa ter o AutoHotkey instalado.

- Só rodam com o Roblox na frente e param com o chat aberto.
- As teclas e cliques da macro contam pros cooldowns (igual a um script AHK).
- Cada um importa as suas: macros **não vão** no código de compartilhar perfil.
- Linha que o importador não entende aparece num aviso antes de você adicionar.
- Botão **Edit** em cada macro: edite os passos (tecla, espera, clique, autoclick), mude a ordem ou apague, sem precisar do .ahk.

## House (vida dos housemates)

Extras > House. Crie uma house, aperte "Criar código de convite" e mande o código. Seu amigo digita em "Entrar numa house".

- A vida, os buffs e o tempo de poção dos housemates aparecem em cima da sua barra de mana enquanto a sua barra de vida estiver na tela. Se a barra de alguém não for encontrada, essa pessoa fica escondida.
- **Não precisa de servidor.** A house conversa por **servidores MQTT públicos e gratuitos** (`broker.emqx.io`, `broker.hivemq.com`, `mqtt.eclipseprojects.io`). Tudo é criptografado com a chave da própria house, mas o servidor público ainda consegue ver o seu **IP** e que você está conectado. **É recomendado usar VPN.** O programa mostra esse aviso na primeira vez que você abre o House Setup.
- Quem criou o código de convite precisa estar online, com o programa aberto, quando o amigo digitar o código.
- Se preferir, rode o seu próprio servidor (pasta `housemate_server`, veja `HOUSEMATE_SERVER.txt`) e cole o endereço em House Setup > "Server Address (Optional)".
- A house fica salva no arquivo de configuração de cada membro, do lado do exe. Os cargos são respeitados pelo programa de cada membro: house é coisa de amigos, um programa modificado poderia trapacear.
- Os nomes dos housemates usam a fonte Cinzel (SIL Open Font License, `Cinzel-OFL.txt`).
- É compatível com o RLAT original: quem usa o Emulate Tool pode ficar na mesma house de quem usa o Assist Tool.

## Instalar

1. Baixe o `Emulate.Tool.exe` na página de **[Releases](https://github.com/V1tor123/EmulateTool/releases)**.
2. Abra. Ele pede permissão de administrador, porque precisa ver as teclas e os cliques.
   - Se o Windows mostrar "O Windows protegeu o computador", clique em "Mais informações" e depois em "Executar assim mesmo" (aparece porque o programa não é assinado).
3. Abra o Rogue Lineage em tela cheia ou janela sem borda. O foco é **1920x1080** e **2560x1440**.
4. Aperte **F2** pra ele achar a sua hotbar e use a aba Mana pra achar a sua barra de mana.

As configurações ficam salvas do lado do exe, em `cooldown_indicator_config.json`. Deixe o exe numa pasta só dele.

**Já usava o RLAT original?** Copie o seu `cooldown_indicator_config.json` pra pasta do Emulate Tool. Ele puxa as suas configurações e passa a se atualizar por aqui.

## Idioma

A ferramenta abre em português. Em Configurações, o botão **Idioma** troca pra inglês (os textos originais do RLAT) na hora, sem reiniciar. A escolha fica salva.

## Atualizar

Configurações > "Procurar atualizações" > "Atualizar agora". Ele baixa a versão nova deste repositório, confere o checksum do arquivo e reinicia sozinho. As suas configurações não são mexidas.

O Emulate Tool é um port do RLAT 1.3.7 e tem numeração própria, que começou de novo em `1.0.0` (a primeira versão em português). As versões antigas `1.3.7.x` eram as de teste, antes da tradução.

## Rodar pelo código

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python CooldownIndicator.py
```

Precisa de Python 3.11 a 3.13 no Windows. O `opencv-python` só é usado pelo Auto Bard e pelo Instant Menu.

Testes: `.venv\Scripts\python -m pip install pytest` e depois `.venv\Scripts\python -m pytest tests`.

## Gerar o exe

Rode `build_exe.bat admin` (veja o `README_BUILD.txt`). O exe sai em `dist\Emulate Tool.exe`. Coloque `Manufaktur.ttf` e `Cinzel-Bold.ttf` do lado do `.bat` pra elas irem pra dentro do exe.

O passo a passo pra publicar uma versão nova e pra puxar as atualizações do RLAT original (`atualizar_do_original.bat`) também está no `README_BUILD.txt`.

## O que mudou em relação ao original

- Tema "Pure White Navaran" (`emulate_theme.py`): tudo em branco e cinza claro, contornos em cinza suave e o rosto do Navaran branco e neutro no topo. As cores de ligado/desligado continuam iguais.
- Interface pixel art: janela de cantos cortados, o Navaran "vivo" no topo (pisca, dorme quando o jogo não está na frente e fala num balão) e a janela abre do tamanho da sua tela (~70% da altura).
- Macros: importe seus scripts de AutoHotkey em Extras > Automação > Macros (veja "Macros" abaixo).
- Instant Menu aceita Mouse 3/4/5.
- Nome Emulate Tool e atualizações deste repositório. Uma configuração copiada do RLAT é trocada sozinha pra cá.
- Kit de build completo (`find_tcl.py`, ícone, gerador do `version.txt`) e testes automáticos em `tests/`.
- Todas as mudanças dentro do `CooldownIndicator.py` estão marcadas com `# EMULATE`, o que facilita juntar com as atualizações do original.

## Limitações conhecidas

- O original foi feito e testado em **1920x1080**. O suporte a **2560x1440** está em teste; outras resoluções e o modo janela funcionam só em parte.
- A detecção dos círculos do Auto Bard é ajustada pra 1080p em tela cheia.
- Os cooldowns base vêm fixos dos perfis padrão. Se o jogo mudar, edite os números no programa.
- O House usa servidores MQTT públicos (veja acima): são serviços gratuitos, sem garantia de que vão continuar no ar.

## Segurança e uso justo

- O programa só **lê a tela** e **manda cliques e teclas normais**. Ele não lê nem altera a memória do jogo.
- O Auto Bard foi liberado por um moderador no começo, mas **depois foi proibido** (o original removeu na 1.3.2). No Emulate Tool ele voltou **desligado por padrão** e sempre mostra "Auto Bard is Active." na tela enquanto roda.
- As regras do Roblox e do jogo podem mudar. Você é responsável pelo jeito que usa.

## Achou um problema?

Abra uma **Issue** neste repositório. Inclua a sua resolução, se o jogo estava em janela ou tela cheia, o que você fez e, se der, um print ou um vídeo curto.

## Créditos e softwares de terceiros

- Programa original: [Rogue Lineage Assist Tool](https://github.com/rtcsim244144-hash/Rogue-Lineage-Assist-Tool), por rtcsim244144-hash.
- Fontes: Cinzel (SIL OFL, veja `Cinzel-OFL.txt`).
- Feito com Python, tkinter, [mss](https://github.com/BoboTiG/python-mss), [NumPy](https://numpy.org), [Pillow](https://python-pillow.org), [OpenCV](https://opencv.org), [keyboard](https://github.com/boppreh/keyboard) e [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch). Cada um tem a sua própria licença.
- Os nomes e a arte do jogo pertencem aos seus donos.

## Licença

Distribuído sob a **Licença MIT** (veja o `LICENSE`). O copyright original do Rogue Lineage Assist Tool continua lá, junto com o deste fork.
