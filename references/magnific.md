# Magnific: banco grátis primeiro, gerar só com OK

- **Chave:** no cofre do sistema (serviço `magnific-api-key`), lida por `comum.chave_magnific()`. Nunca imprimir nem gravar em arquivo.
- **Grátis:** buscar e baixar vídeo, música e efeito do banco.
  - `python src/magnific.py video "termo em inglês"` grava uma folha de miniaturas em `stock/`.
  - Depois `baixa-video ID`. O mesmo para `musica`, `efeito`, `baixa-musica` e `baixa-efeito`.
- **Gasta crédito:** voz de IA, música e efeito gerados. Diga o custo antes e espere o OK.

## Voz de IA da pergunta (modo C, aprovado pelo cliente)
- **Voz:** Larissa Melo, id 461. Soa como pessoa comum perguntando.
- **Modelo:** eleven_v4, estabilidade 0,5.
- **Geração:** as perguntas do vídeo numa geração só, separadas por linha em branco. Depois corte no meio do silêncio entre elas. Duas perguntas deram 10,8 s e custaram 36 créditos.
- **Conferência:** transcreva cada pergunta isolada antes de usar. O TTS às vezes solta sílaba a mais.

## Imagens que funcionaram: aeroporto
| ID | O que é | Recorte (cx) / início |
|---|---|---|
| 3808490 | agentes de segurança revistando bagagem | cx 0,80, t0 2,0 |
| 2421183 | executivo atrasado correndo no saguão, olhando o relógio | cx 0,456, t0 0,6 |
| 3808894 | equipe de segurança no raio-x | cx 0,427, t0 0,3, mistura 0,8 |
| 2748662 | passageiro de terno passando pela fiscalização (4096x2160, 24 qps) | cx 0,614, t0 3,2 |
| 1833533 | check-in: atendente entrega o passaporte | cx 0,456, t0 1,5, mistura 0,5 |
| 7780356 | corredor com gente passando (tem corte interno: use t0 8,6) | cx 0,5, mistura 0,6 |
| 3037772 | silhueta na janela, avião decolando (60 qps) | cx 0,675, t0 4,8, mistura 0,35 |
| 922719 | mochila na esteira do raio-x | cx 0,5, t0 4,0, mistura 0,45 |

Evite o painel "CANCELLED" quando o assunto é voo perdido, e o policial só de costas (não se entende).

## Imagens que funcionaram: golpe bancário
| ID | O que é | Recorte (cx) / início |
|---|---|---|
| 9793441 | mulher ao telefone à noite, preocupada (30 qps) | cx 0,33, t0 0,4, sem lento |
| 2412139 | mãos de mulher digitando no celular (10 bits: converta antes, abaixo) | cx 0,50, t0 0,5 |
| 10422982 | mãos de homem digitando no celular: o golpista | cx 0,45, t0 0,5 |
| 6664432 | dois celulares, um envia e outro recebe. Telas em inglês: troque com `tela_celular.py` | cx 0,473, zoom 1,0–1,03 |
| 4362188 | mãos contando notas de R$ 100 | cx 0,30, t0 2,0 |
| 6939298 | o golpista no computador | cx 0,50, t0 9,0 |
| 10941251 | homem olhando o celular (o aviso de mensagem entra por cima) | cx 0,38, t0 12,0 |
| 2417909 / 8118020 | pessoa idosa / pessoa jovem no celular | cx 0,62, t0 0,5 / cx 0,38, t0 1,0 |
| 5756354 | homem no escuro; a câmera anda: passe pelo `segue.py` antes | `python src/segue.py 5756354 <t0> <duração>` |
| 6678184 | vazamento de dados | cx 0,60, t0 4,0 |
| 10843498 | perfil de consumo no celular | cx 0,50, t0 1,35, sem lento |
| 5655445 / 6958282 | analista / bloqueio no banco | cx 0,50, t0 2,0 / cx 0,42, t0 2,0, sem lento |
| 4236894 | dinheiro | cx 0,40, t0 6,0 |
| 1466871 | pessoa desligando a ligação | cx 0,62, t0 13,3 |

- **Não usar:** 5853363 (nota estrangeira), 2546830 (janela estourada de branco), 6518278 (texto em francês).
- **Real brasileiro tem no banco:** busque "dinheiro real brasileiro", "notas de real". Tela de Pix em português quase não tem: use a conversa de WhatsApp (`src/whatsapp`), troque a tela (`tela_celular.py`) ou mostre as notas.
- **Arquivo 10 bits 4:2:2 que o ffmpeg recusa** ("Unsupported input"): converta uma vez com `-vf "setparams=color_trc=bt709:colorspace=bt709:color_primaries=bt709,format=yuv420p" -c:v libx264 -crf 12` e use a cópia.
- **Clipe em que a câmera anda:** a pessoa sai do recorte 9:16. O `segue.py` recorta seguindo o rosto.

## Trilha e efeitos
- **Trilha:** 5942 Luxury Trap (72,5 bpm).
  - Entrevista e conversa: a partir de 12 s.
  - Abertura de suspense: silêncio de trilha até a luz voltar; ela entra em 13,34 s, 10 ms antes da virada.
- **Efeitos do dia a dia, discretos:** 843 e 503 (whoosh), 3421 (notificação), 3211 (swoosh pro logo), 4960 (celular vibrando), 5384 (raio-x), 1349 (aeroporto ao fundo).
- **Efeitos da abertura de suspense:** 7 (grave parado), 3377 (tom que cresce), 5348 (ar subindo), 2715 (grave de cada batida), 147 (clique do interruptor), `cc_tr_18` (golpe seco) e `cc_woosh_5` (a câmera abre), que já vêm na skill.
- **Não usar:** pop (3454), ding (305), impacto (1300) e subida (164). Reprovados como infantis.
