---
name: gmb-video
description: Edição dos Reels da GMB Advogados (Gomes e Monteiro de Barros, @gmb.advogados, cliente da d-Rocket) no padrão aprovado pelo cliente. Roda no Windows e no Mac. Três formatos aprovados: entrevista com entrevistador fora de quadro, conversa com as duas pessoas em quadro e monólogo com abertura de suspense (a câmera fecha e as luzes apagam a cada palavra forte). Cobre cortes de fala no silêncio de verdade, enquadramento que não treme, cor ancorada na pele, imagens do banco grátis do Magnific, tela de WhatsApp fiel ao app, legenda branca sóbria, ênfase em caixa alta, pergunta em voz real, texto ou voz de IA, trilha, capa, revisão medida e entrega na pasta POSTAR. Use SEMPRE que o pedido envolver vídeo, Reels, corte, legenda, trilha ou capa da GMB ou da GMB Advogados, mesmo sem citar a skill, inclusive pra refazer uma versão anterior ou transformar o card "GMB ADVOGADOS - <semana> - P<n>" em vídeo.
---

# Reels da GMB Advogados

A GMB é escritório de advocacia (direito do consumidor, do viajante e golpes bancários). O público é adulto e o tom é sóbrio. Tudo aqui saiu de três Reels aprovados em dezembro de 2026:

| Modelo | Quando usar | Arquivo |
|---|---|---|
| **entrevista** | alguém fora de quadro pergunta e o advogado responde. O cliente escolheu a pergunta em voz de IA | `scripts/edl_modelo.py` |
| **conversa** | as duas pessoas aparecem: uma conta o caso, o advogado responde. Dois takes, câmera na mão | `scripts/edl_modelo_conversa.py` |
| **monologo** | o advogado sozinho, falando pra câmera no tripé, com abertura de suspense | `scripts/edl_modelo_monologo.py` |

**A referência é o Reels da própria GMB:** https://www.instagram.com/reels/DfzhXM3hILy/. Tem cortes de enquadramento, legenda branca pequena no peito, citação em itálico digitado e ênfase em caixa alta digitada. O pedido é ter ainda mais dinamismo que ele: por isso entram imagens de banco e cortes a cada frase.

**O que já foi reprovado:**
- **Caixa translúcida grande** com letra pequena cobrindo o advogado, plano parado e escuro, legenda só às vezes, cartela final de 6 s.
- **Estilo CapCut**, que deixa o vídeo infantil: letra amarela com contorno preto, palavra falada em cor, texto que salta com "pop" ou "ding", congelado com tremor e flash.
- **Número grande em tela preta** separando partes do vídeo.
- **Ícone, selo ou caixinha inventada.**
- **Reação tirada do fim da gravação** (a pessoa posando, esperando o "corta").
- **Coisa de fora do Brasil:** dinheiro que não é real, tela de app em inglês.
- **Rosto branco demais.** A cor se mede pela pele, não pelo quadro.
- **Palavra comida** no corte e **gagueira** que ficou.
- **Tela tremendo:** zoom rápido demais ou recorte seguindo o rosto com a câmera no tripé.

Vale o vocabulário comum de quem edita (corte de zoom, whoosh suave, aviso de celular realista), sempre sóbrio.

## Antes de tudo

- **Computador novo ou skill atualizada:** `python <skill>/scripts/prepara_pc.py` até dar `TUDO PRONTO` (`references/instalacao.md`).
- **`python`** aqui é o Python da instalação. No Mac da agência é `/usr/bin/python3`. O mesmo comando serve pra tudo, até pra transcrever.
- Rode tudo de dentro da pasta `edit/` do projeto.
- Comando demorado (transcrição, planos, render) vai em segundo plano pela ferramenta, ou em primeiro plano com o tempo limite no máximo. Um `&` no Bash morre quando a chamada termina.

## Fluxo de trabalho

**0. Card do Trello.** O título é "GMB ADVOGADOS - <semana> - P<n>". Leia pelo navegador da pessoa, ou peça o texto colado no chat. Tem:
- TEMA;
- caminho do bruto, que fica em `Identidade Visual Clientes/GMB ADVOGADOS/AUDIOVISUAL/<ano>/<mês>/<pasta>`;
- LEGENDA do post;
- às vezes a capa, feita pelo designer.

**1. Projeto novo.** `python <skill>/scripts/projeto_novo.py "<pasta>/GMB P<n> <TEMA>" entrevista|conversa|monologo`.
- Cria `edit/`, `POSTAR/` e `ENVIAR CLIENTE/`, e copia scripts, fontes, sons e modelos.
- **No Windows, crie fora do OneDrive** (na pasta Vídeos). No fim, só a `POSTAR` vai pro OneDrive.
- Procura o logo animado da GMB no OneDrive da agência e avisa se não achar.

**2. Bruto.** Sony 4K deitado com marca de rotação: o ffmpeg já põe em pé, 2160x3840.
- `python src/trechos.py "<BRUTO>" 0 <FIM>` traz o take pra `trechos/`.
- `python src/ouvido.py trechos/<take>.mov` transcreve: frases com o tempo na tela, palavras em `transcripts/`.
- Leia o take inteiro antes de escolher. Costuma ter tomada repetida e conversa de bastidor no fim.
- Na entrevista, a pergunta do entrevistador abre o take e é o melhor gancho: não corte.

**3. Conceito, antes de qualquer render.** Proponha em poucas linhas e espere o OK: gancho, partes, quais falas saem, imagens, 1 ou 2 ênfases, fecho e o modo da pergunta. Numa série, nenhuma fala ou imagem se repete. Se mandarem um vídeo de referência, `python src/analisa_ref.py <video> <nome>` mede os cortes e a cor dele.

**4. A fala (`src/edl.py`).** A fala é a espinha do vídeo.
- Escreva `ESPINHA` (id, take, começo e fim aproximados, texto) e rode `python src/espinha.py`. Ele acha o silêncio de verdade, transcreve cada trecho sozinho e devolve as linhas de `TRECHOS` prontas pra colar.
- Todo corte cai no silêncio. O Whisper erra a hora da palavra em até 0,5 s: quem manda é o som (`src/espectro.py`).
- **Silêncio curto dentro da palavra não é fim de palavra** ("con-ta"). Confira o fim de cada trecho.
- Pausa acima de 0,25 s encurta; a pausa que dá força à frase fica.
- Gagueira e repetição: corta no som E cobre com imagem.
- Tudo a 1,12x, sem mudar o tom.

**5. Rosto e palavras.**
- `python src/rosto.py trechos/<take>.mov`, um por take (conversa e monólogo).
- Com `TEXTO` no edl (o texto revisado de cada trecho): `python src/tempos.py` acerta o tempo de cada palavra pelo som. `~palavra` é dita mas não vai pra legenda.
- Sem `TEXTO` (entrevista): `python src/palavras.py`. Palavra embolada vai em `PALAVRAS_FORCA` e `PALAVRAS_ANTES`.

**6. O que aparece (`TOMADAS`).**
- O corte de imagem cai no começo real das frases.
- Bruto com zoom de 1,2 a 1,8. A cada corte o enquadramento muda, com diferença de 0,15 ou mais.
- Imagem de banco de 1,5 a 2,5 s, corte seco, só quando ilustra o que ele diz. Busque com `src/magnific.py` (`references/magnific.md` tem as que já funcionaram). Banco em que a câmera anda passa antes pelo `src/segue.py`.
- Conversa de WhatsApp (`CHATS`), de 2 a 4 momentos: `python src/whatsapp/grava.py`.
- `python src/edl.py` mostra a linha do tempo inteira.

**7. Render.**
```
python src/planos_par.py                 # todos os planos (depois: planos_par.py faltando, ou os nomes)
python src/cor_planos.py                 # cor -> olhe verify/cor_*.jpg
python src/monta.py cor
python src/camada.py cache/camada_<VERSAO>
python src/mix.py
python src/monta.py final cache/final/render_v1.mp4
```
`<VERSAO>` é a do edl (P5A, por exemplo). Mudou só alguns planos? `python src/quais_planos.py` diz quais faltam. Na entrevista, a linha `VAR` do edl escolhe o modo da pergunta.

**8. Revisão obrigatória** (`references/revisao.md`). Só mostre depois de passar.

**9. Capa.** Se o card não trouxer a do designer: `TEMA` e `CAPA` no edl, `python src/capa.py quadros <ini> <fim>` pra escolher o quadro e `python src/capa.py`.

**10. Aprovação e entrega.**
- Mande uma prévia leve (720p, menos de 30 MB) e espere o OK. Nada vai pro Trello ou pra POSTAR antes dele.
- Dúvida de formato: opções em `ENVIAR CLIENTE/`, com nomes "OPCAO 1 - …", e o cliente escolhe.
- Aprovado, monte `POSTAR/`:
  - `GMB - <TEMA> - REELS.mp4`, a versão grande;
  - `GMB - <TEMA> - CAPA (REELS).png`;
  - `GMB - <TEMA> - LEGENDA.txt`, com o texto do card sem mudar nada;
  - `OBS - POSTAGEM.txt`, se houver algo pra quem posta saber.

## A abertura de suspense (monólogo)

Só na primeira frase, e só quando ela promete algo. A cada palavra forte a câmera fecha no rosto e uma luz do escritório apaga; no fim, escuro e silêncio; a luz volta com a virada da trilha e a câmera abre de uma vez. No edl:
- `ABERTURA['batidas']`: o ataque de 4 palavras fortes, com 0,5 s ou mais entre elas.
- `LEG_ABRE`: a legenda, um pedaço por batida.
- O 1º trecho em velocidade 1,0 e `RESPIRO` de 10 quadros depois dele.
- O 2º trecho começa 0,2 s antes da voz: é onde a câmera abre.

Os números já estão no modelo. Mexa neles só se o vídeo pedir.

## A pergunta do entrevistador (entrevista)

| Modo | O que é | Quando |
|---|---|---|
| A, voz real | o áudio dele; na tela, itálico serifado digitado conforme ele fala, e o advogado ouvindo | quando a voz dele é boa |
| B, texto na tela | sem voz; o próprio plano desfocado e escuro, com tipografia palavra a palavra | quando a voz dele é ruim |
| **C, voz de IA** | a pergunta reescrita, curta e natural, na voz Larissa Melo (Magnific 461, eleven_v4) | **escolhido pelo cliente**: é o padrão |

No modo C, gerar a voz gasta crédito (duas perguntas, 36 créditos). Diga o custo e espere o OK. Depois transcreva CADA pergunta isolada.

## Identidade visual (resumo; medidas em `references/identidade-visual.md`)

| Elemento | Padrão da GMB |
|---|---|
| Legenda | Poppins **Bold 49 px**, branca, **sem contorno**, halo escuro difuso, até 5 palavras e ≤760 px, **no peito** (base y 1240). Sem palavra destacada |
| Fala do entrevistador | itálico serifado 56 px, branca, digitada no tempo da fala, até 3 linhas a partir de y 1300 |
| Ênfase | Poppins ExtraBold 76 px, CAIXA ALTA branca, digitada, 2 linhas (y 1200 e 1300), no lugar da legenda; 1 a 2 por vídeo, só frase dele |
| Nome | "Dr. <Nome>" + "<Área> \| GMB Advogados", embaixo à esquerda, na primeira fala |
| Aviso de celular | notificação estilo iOS, sem ícone, no topo, quando a história pede |
| Enquadramento | zoom 1,2 a 1,8; no tripé o recorte fica travado e o zoom anda no máximo 0,02 por segundo |
| Cor | uma por take, ancorada na pele **de cada pessoa** (tabela em `references/identidade-visual.md`); nunca rosto branco demais; banco com pele natural |
| Fim | logo animado da GMB por 3,1 s, "@gmb.advogados" e a chamada em grafite #2A313A |
| Área segura | nada abaixo de y 1536; nada em x>930 entre y 950–1536 |

## Áudio
- Cada voz nivelada em −16 LUFS, com passa-alta de 80 Hz e compressão leve. Emenda no meio da frase tem fusão de 8 ms.
- **Trilha:** Luxury Trap (Magnific 5942), 15 a 16 LU abaixo da voz na fala, cheia nas brechas. Outra trilha: `python src/batidas.py audio/musica/<id>.mp3` mostra o tempo e onde ela cresce.
- **Efeitos discretos, só do banco grátis:** whoosh suave, notificação, ambiente lá no fundo. Nada de pop, ding, impacto ou disco freando. A abertura de suspense tem os dela.
- **Mix final:** −14 LUFS, pico −1 dBTP.

## Arquivos de referência
- `references/instalacao.md`: preparar o Windows ou o Mac.
- `references/identidade-visual.md`: medidas, posições, animações e cor.
- `references/revisao.md`: a revisão passo a passo e as pegadinhas que já apareceram.
- `references/magnific.md`: banco grátis, números que funcionaram e voz de IA.
- `tests/teste_sintetico.py`: faz um vídeo inteiro com material inventado. Serve pra conferir a skill depois de mexer nela.
