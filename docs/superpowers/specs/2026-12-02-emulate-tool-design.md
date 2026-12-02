# Emulate Tool — design

Data: 2026-12-02 · Status: aguardando aprovação

## Intenção

Ter um tool kit **próprio** para Rogue Lineage, para usar e mandar pros amigos, sem precisar confiar em exe de terceiros. A base
é o **Rogue Lineage Assist Tool (RLAT)** de `rtcsim244144-hash` (licença MIT), que já está quase completo. A gente faz um fork,
coloca a nossa cara nele e controla as atualizações. O nome **Emulate Tool** vem da habilidade Emulate dos Navaran, e a raça
Navaran também é o tema visual.

O fork é feito a partir do commit `2ade9d6` (versão 1.3.7), que eu revisei inteiro em 2026-12-02: nada malicioso no código.

## Objetivos

1. **Tudo que o RLAT tem continua funcionando**: overlay de mana, cooldowns, hotbar automática, buffs, perfis, KDA, Instant Menu,
   House, webhooks e automações (Auto Bard, Alchemy/Smith, Snap Training, Day Farm).
2. **Tema Navaran "Pântano"** na janela principal (detalhes abaixo).
3. **Nome "Emulate Tool"** em todo lugar que o usuário vê.
4. **Funciona em 1920x1080 e 2560x1440.** O usuário troca de resolução e os amigos usam as duas.
5. **As atualizações vêm do repo do usuário no GitHub**, não do autor original.

## Fora do escopo

- Funções novas (ficam para depois do fork funcionando).
- Reescrever em C# ou juntar com o ManaOverlay/FacelessMacro (essas abordagens foram descartadas, ver Abordagens).
- Modo janela pequena ou outras resoluções além das duas (se funcionarem, ótimo, mas não é meta).
- Versões para Linux/Mac.

## Seria um fracasso se…

- O exe do usuário se atualizar para uma versão do autor original e apagar o tema e o nome.
- Alguma função que funciona no RLAT parar de funcionar no Emulate Tool.
- A troca de tema mexer na lógica, como a detecção da tela, os timings ou os hooks.
- O crédito do autor original sumir (a licença MIT exige que ele fique).

## Restrições

- **Licença MIT:** manter o aviso de copyright original no `LICENSE` e adicionar o do usuário. Citar o projeto de origem no README.
- **Windows**, Python 3.11 a 3.13 e Nuitka para o build (o `build_exe.bat` já faz isso). O exe pede administrador por causa dos hooks.
- O aviso **"Auto Bard is Active."** continua sempre visível. Foi a condição da moderação para liberar o Auto Bard.
- O usuário não confia em código que não foi revisado. **Toda atualização puxada do RLAT original passa por revisão do diff
  antes de entrar.**

## Abordagens consideradas

| | Abordagem | Prós | Contras |
|---|---|---|---|
| A | Aumentar o ManaOverlay.cs atual (C#, arquivo único) | exe pequeno, código 100% do usuário | refazer quase tudo que o RLAT já tem, C# 5 preso ao csc antigo |
| B | Migrar o ManaOverlay para um projeto .NET e crescer com testes | base sólida e testável, exe sem dependências | o mesmo: semanas até ter o que o RLAT já tem |
| **C** | **Fork do RLAT** ✅ | quase tudo pronto; o trabalho fica só no que muda | 21 mil linhas de Python de terceiros; exe grande (~20 MB+); antivírus pode desconfiar do exe de Python |

**Escolhida: C.** Escolha do usuário: "esse projeto open source já tá quase que completo, aí eu só mudaria algumas coisas".

## Decisões

### 1. Tema "Pântano" (escolhido no mockup: opção A da v2)

O tema do RLAT é uma arte pixel art embutida em `scroom_assets.py` (`BG_PNG` 387x1034, `RED_PNG`, `GREY_PNG`) mais as cores
em `CooldownIndicator.py`, perto da linha 12379 (`TAN`, `TAN_HI`, `TAN_DN`, `ORANGE`, `CREAM`, `OKGREEN`, `DIM` e outras).

- **Pergaminho recolorido:** a madeira da moldura fica marrom-escura com tom de musgo, e o papel vira verde-claro acinzentado
  (referência do mockup: fundo `#c9d4b0`, linhas `#a9b98a`, moldura `#6b4f2a`/`#2a1d10`, botões `#6b8a45`). Mesmo formato,
  mesmos pixels e mesmas áreas transparentes (`KEY_COLOR #fe00fe`) da arte original, para nada da interface sair do lugar.
- **Rosto do Navaran no topo**, no lugar da aba creme que fica em cima da arte atual: cabeça quadrada do Roblox em pixel art, pele
  bronzeada (`#b8915c` com luz `#c9a36c` e sombra `#9c7a47`), dois olhos pretos, boca reta, contorno `#1c190e`. A referência é
  a imagem `Lnav_new.png` da wiki (Lesser Navaran).
- **Gema de baixo** em verde esmeralda (`#2fa84a`) no lugar da vermelha.
- **Cores da interface** (constantes de cor) ajustadas para a mesma paleta verde, mantendo verde = ligado e vermelho = desligado
  com contraste legível.
- `RED_PNG` e `GREY_PNG` recebem a mesma recoloração, para os estados combinarem.
- As fontes continuam as mesmas (Manufaktur/Cinzel/Segoe UI).

### 2. Nome

"Emulate Tool" no título da janela, nas mensagens (as 9 ocorrências de "Assist Tool"), no README, no `build_exe.bat`
(`Emulate Tool.exe`) e no nome do arquivo do release (`Emulate.Tool.exe`, porque o GitHub troca espaço por ponto). O rodapé dos
webhooks do Discord passa a dizer "Emulate Tool".

### 3. Atualizações

Um repositório **público**: `github.com/V1tor123/EmulateTool` (decisão do usuário: "pode ser público mesmo"). Público é
obrigatório porque o atualizador baixa sem login, e um repo privado responde 404 para os amigos. Também não vai token dentro
do exe.
`UPDATE_BASE_URL` passa a apontar para `https://raw.githubusercontent.com/V1tor123/EmulateTool/main/`.
`UPDATE_EXE_NAME` e o `exe_url` do `version.txt` usam `Emulate.Tool.exe`. O README_BUILD explica como publicar uma versão nova
(é o mesmo fluxo do original).

**Versão = versão do RLAT + um número nosso** (o `parse_version` aceita até 4 partes): começa em `1.3.7.1`. Quando o original
lançar a 1.3.8, a nossa vira `1.3.8.1`, e mudanças só nossas sobem o último número (`1.3.8.2`). Assim os amigos recebem as duas
coisas.

### 3b. Puxar as atualizações do RLAT original sem perder o tema

- O repositório do RLAT fica ligado ao nosso como remoto `upstream`. A atualização vem por `git fetch upstream` + `git merge`.
- **As nossas mudanças ficam isoladas, para não dar conflito:**
  - O tema inteiro vai num arquivo nosso, `emulate_theme.py` (as artes recoloridas e as cores). Ele é aplicado por cima do
    `scroom_assets` e das constantes de cor quando o programa abre. O `scroom_assets.py` original não é editado.
  - No `CooldownIndicator.py` só mudam umas poucas linhas: o import/aplicação do tema, o nome, `UPDATE_BASE_URL`,
    `UPDATE_EXE_NAME` e `APP_VERSION`. Cada uma é marcada com o comentário `# EMULATE`, para ser fácil achar se der conflito.
  - Mudanças no `build_exe.bat` e no README seguem a mesma ideia (poucas linhas, marcadas).
- Um script `atualizar_do_original.bat`: busca o upstream, mostra o que mudou, e só junta depois da revisão. Depois sobe a versão
  para `<versão do upstream>.1` e builda.
- **Regra:** o diff do upstream é revisado (por mim) antes de cada merge, procurando rede nova, execução de código, arquivos
  sensíveis e mudanças no atualizador.
- As correções de 1440p (item 4) ficam como commits pequenos e separados. Se o autor original corrigir a mesma coisa, a nossa
  correção é descartada e fica a dele.

### 4. Resolução 1920x1080 e 2560x1440

O código já trabalha "em pixels de 1080p" e escala pela altura da tela em cerca de 36 lugares (`sh / 1080.0`, `default_dashpos`,
`ref_anchor`, `INV_REF_W` e outros), e também considera o caso de 2560x1440 com segundo monitor. Por isso a estratégia é
**testar e corrigir**, não reescrever:
1. Rodar pelo código-fonte nas duas resoluções (tela cheia/sem borda), com o usuário no jogo.
2. Passar por cada função (lista de checagem no plano) e anotar o que falha em 1440p.
3. Corrigir cada falha trocando o valor fixo em pixels por um valor proporcional ao tamanho da janela do jogo. Guardar os prints
   como casos de teste da detecção quando der.

### 5. Escolhas minhas (podem ser trocadas)

- **O protocolo do House continua igual** (tópicos `rlat1/…`), para quem usa Emulate Tool entrar em House com quem usa RLAT.
- **O arquivo de configuração mantém o nome** `cooldown_indicator_config.json`, para quem vem do RLAT levar as configurações
  colando o arquivo do lado do exe.
- Pastas: código em `Documents\EmulateTool-dev\` (com git), exe pronto em `Desktop\EmulateTool\` só com o exe e um
  `COMO USAR.txt`, igual o usuário já faz com o ManaOverlay.

## Deixado para quem for implementar

- A recoloração em si (script que troca a paleta da arte, ou edição pixel a pixel), desde que o resultado fique como descrito.
- A ordem das correções de resolução.
- Os detalhes do texto do README e do COMO USAR.

## Pendente com o usuário

- Nada. (Criar o repo `V1tor123/EmulateTool` público no GitHub entra no plano: o usuário cria pelo site ou eu crio com o `gh`,
  se ele estiver logado.)
