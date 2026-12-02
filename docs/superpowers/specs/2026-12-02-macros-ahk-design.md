# Macros (importadas do AutoHotkey) + Instant Menu no botão do mouse — design

Data: 2026-12-02 · Status: aguardando aprovação · Base: Emulate Tool 1.3.7.3

## Intenção

A maioria dos macros do usuário e dos amigos são scripts de **AutoHotkey** (combos do Faceless e do Dragon Sage). Eles querem
usar esses macros **dentro do Emulate Tool**, sem instalar o AutoHotkey: a pessoa carrega o `.ahk`/`.txt`, o Emulate Tool
**traduz** pra uma macro dele e roda. Também querem disparar o **Instant Menu com um botão do mouse**.

## Objetivos

1. **Importar .ahk:** lê um script, cria uma macro para cada hotkey dele, mostra a sequência traduzida e lista as linhas que
   não entendeu. Nunca ignora uma linha em silêncio.
2. **Rodar as macros** com o timing do script (espera precisa, como o `HyperSleep`), só com o Roblox na frente e pausando
   enquanto o chat ou o menu estão abertos (o mesmo `chat_open` que o programa já usa).
3. **Macros por perfil**, salvas só no PC da pessoa. **Não vão nos códigos de compartilhar perfil.** Decisão do usuário:
   "o macro a pessoa que vai ter que importar".
4. **Gatilho por tecla ou botão do mouse** (Mouse4 / Mouse5 / meio), tanto para as macros quanto para o **Instant Menu**.
5. Ligar/desligar cada macro e trocar a tecla dela sem reimportar.

## Fora do escopo

- Scripts com lógica (if, loop, variáveis além do toggle do autoclick, `PixelSearch`, `ImageSearch`, janelas, GUI). Eles são
  recusados com um aviso dizendo qual linha.
- Rodar o AutoHotkey de verdade (abordagem 2, descartada).
- Editor de macro passo a passo (dá pra reimportar o arquivo editado).
- O "TDS macro", que é de outro jogo e é um programa AHK inteiro.

## Seria um fracasso se…

- Uma macro disparar com o chat aberto e escrever no chat, ou disparar fora do Roblox.
- O timing ficar visivelmente diferente do AHK (o combo do Faceless depende de ~10–20 ms).
- As teclas enviadas pela macro dispararem o cooldown, outras macros ou a própria macro em loop.
- Uma linha não entendida ser pulada sem aviso (a macro "funcionaria", mas errada).
- As macros vazarem no código de compartilhar perfil.

## Abordagens consideradas

| | Abordagem | Prós | Contras |
|---|---|---|---|
| **1** | **Tradutor + motor de macro próprio** ✅ | sem instalar nada; respeita perfil, chat e Roblox na frente; usa os ganchos que já existem | só entende o subconjunto de comandos abaixo |
| 2 | Embutir o AutoHotkey e rodar o script como está | roda qualquer script | AHK é GPL (problema de licença), antivírus marca, roda fora do perfil/chat |
| 3 | Converter cada .ahk num exe | — | vários programas soltos: o contrário de "dentro" |

**Escolhida: 1** (escolha do usuário).

## O que o tradutor entende (tirado dos 3 scripts reais: FACELESS_Caps, faceless macro, macro dsage)

| AHK | Vira |
|---|---|
| `c::`, `z::`, `CAPSLOCK::`, `~*X::`, `XButton1::`, `XButton2::`, `MButton::` (ignora os prefixos `~ * $`; o corpo é um bloco `{ … }` ou vai até `return`) | gatilho da macro |
| `send 36`, `send r`, `Send, {3}`, `SendInput {=}` | um `tap` por tecla, na ordem |
| `{3 down}` / `{3 up}` | `down` / `up` |
| `click`, `Click`, `MouseClick`, `{LButton}`, `Send {Click}` | `click` (esquerdo); `{RButton}` / `click right` vira clique direito |
| `Sleep 242`, `Sleep(242)`, `HyperSleep(200)` | `wait` em ms |
| `toggle := true` / `false` + `SetTimer autoclick, N` com `MouseClick`/`click` dentro | `auto on` / `auto off` (clica a cada N ms, mínimo 2) |
| `#IfWinActive Roblox`, `#MaxHotkeysPerInterval`, `SetBatchLines`, `SetKeyDelay`, `SetMouseDelay`, `SendMode`, `global`, definições de função (`Sleep(s){…}`, `HyperSleep(…){…}`, `SystemTime(){…}`, `autoclick(){…}`) | entendidas e ignoradas (o motor já faz isso) |
| `~/::Suspend on`, `~Enter::Suspend off`, `~Esc::…`, `~LButton::…` | ignoradas: a pausa no chat já é do próprio Emulate Tool |
| qualquer outra linha | **aviso** "linha N não entendida: …" (a macro só é importada se o usuário aceitar) |

Teclas aceitas dentro de `send`: dígitos, letras, `- = [ ] ; ' , . /`, e `{Space}`, `{Enter}`, `{Tab}`, `{Shift}`, `{Ctrl}`,
`{F1..F12}`. Uma tecla especial desconhecida gera aviso.

## Decisões

### Dados (config, por perfil, em `cfg["macros"][perfil]`)
```
{"name": "Faceless C", "trigger": "c" | "m4" | "m5" | "m3" | "capslock" | ..., "pass": true, "on": true,
 "steps": [["tap","3"], ["tap","6"], ["auto","on",2], ["click"], ["wait",200], ["down","3"], ["up","3"], ...],
 "source": "faceless macro.txt"}
```
Isso fica fora de `make_share_code` / `read_share_code` (perfis compartilhados não levam macros), e um teste prova isso.

### Motor
- Cada disparo roda numa thread. Se a macro for disparada de novo enquanto ainda roda, o novo disparo é ignorado (como o AHK
  sem `#MaxThreads`).
- A espera usa `precise_sleep`, com `timer_resolution(True)` ligado durante a macro.
- As teclas saem por `send_raw_key` com a marca de tecla injetada, então os ganchos do próprio programa e os cooldowns ignoram
  (igual ao que o Brewer e o Snap Training já fazem). Os cliques saem por `send_click`.
- Autoclick `auto on N`: uma thread que clica a cada N ms até `auto off` ou o fim da macro. Sempre desliga no fim.
- Só dispara com `game_active()` (Roblox na frente) e `chat_open` falso. Se o chat abrir no meio, a macro para.
- O gatilho: com o prefixo `~` no AHK, a tecla original também passa pro jogo (`pass: true`); sem `~`, ela é segurada, igual
  ao AHK.

### Instant Menu no mouse
A tecla do Instant Menu (`key_imenu`) passa a aceitar `m3` / `m4` / `m5`, escolhidos apertando o botão no seletor de tecla
(do mesmo jeito do `autoclick_key`). Um botão usado pelo Instant Menu não pode ser usado ao mesmo tempo por uma macro ou
pelo autoclicker: o seletor avisa do conflito.

### Interface
Aba **Extras > Macros** (do perfil ativo): botão **Import .ahk**, lista das macros (nome, gatilho, liga/desliga, remover),
janela de revisão na importação com a sequência traduzida e os avisos, e botão **Change key**. Os textos ficam em inglês,
como o resto da interface do RLAT.

## Deixado para quem for implementar
- O layout exato da aba e da janela de revisão.
- Achar `send_click` e a marca de tecla injetada no código (as funções do Brewer servem de exemplo).

## Validação
- Testes do tradutor com os 3 scripts reais (cópias em `tests/ahk/`, sem nada pessoal), comparando com a sequência esperada
  exata.
- Testes do motor com funções de envio falsas: ordem dos passos, tempos, autoclick liga/desliga, para quando o chat abre.
- Teste de que as macros não aparecem no código de compartilhar perfil.
- No jogo (com o usuário): combos do Faceless (C e Z) e do Dragon Sage, e o Instant Menu no Mouse4/5.
