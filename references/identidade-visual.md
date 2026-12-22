# Identidade visual dos Reels da GMB (medida nos três Reels aprovados em dez/2026)

Quadro: 1080x1920, 29,97 qps. Tudo branco e sóbrio: nada de contorno de meme, cor na palavra falada, pop, tremor, flash no meio do vídeo, número em tela preta, ícone ou caixa translúcida.

## Legenda do advogado (`camada.py`: `LEG`, `halo`)
- **Fonte e cor:** Poppins Bold 49 px, branca.
  - Medido no Reels de referência: "uma mensagem assim," ocupa 55% da largura do quadro.
- **Halo:** escuro difuso, sem contorno.
  - Máscara do texto com traço de 3 px, desfocada a 9 px, a 78%.
- **Posição:** centralizada, com base em y 1240 (centro ~0,637 da altura), no peito.
- **Bloco:**
  - até 5 palavras e ≤760 px; o script escolhe a quebra que deixa as linhas parecidas, sem palavra sozinha;
  - quebra em vírgula, ponto, interrogação e em pausa acima de 0,30 s;
  - a linha troca junto com o corte de imagem: não sobra uns quadros depois dele nem pisca antes;
  - não termina em palavra de ligação (a, o, de, da, do, e, em, que, com, para, pela, pelo, no, na, um, uma, se, por, ao, é).
- **Tempo:** entra 0,05 s antes da 1ª palavra e sai 0,20 s depois da última, ou quando o próximo bloco entra.
  - Nunca passa do fim da fala (nada de legenda sobre o logo).
- Caixa como foi falado (frase normal).

## Fala do entrevistador, voz real ou de IA (`camada.py`: `ITF`, `entrevistador`)
- **Fonte e cor:** Bodoni Book Italic 56 px (ou Instrument Serif Italic, que vem na skill), branca, sombra suave.
- **Layout:** até 3 linhas, largura ≤760, centrada, linhas em y 1300 / 1364 / 1428.
- **Digitação:** letra a letra, no tempo da palavra (cada palavra se revela ao longo da própria duração).
  - A linha não escorrega: a posição é calculada pela linha inteira.
- **Fim:** some 0,45 s depois da última palavra, ou antes de o advogado começar a falar.

## Ênfase (`ENFASE` no edl, `enfase` na camada)
- **Fonte e cor:** Poppins ExtraBold 76 px, CAIXA ALTA branca, sombra suave.
- **Layout:** 2 linhas com base em y 1200 e 1300; cada linha ≤780 px (ex.: "GUARDE" / "O COMPROVANTE.").
- **Digitação:** letra a letra em ~0,55 da duração (de 0,35 a 0,9 s).
- **Uso:** no lugar da legenda enquanto ele diz a frase; sai 0,12 s depois, com fade.
- **Quantidade:** 1 a 2 por vídeo, no ar por 3 s ou perto disso.
- **Resto da frase:** palavra dita no fim da ênfase entra na legenda assim que ela sai (`LEG_PUXA`).

## Tipografia em tela cheia (modo B da pergunta)
- **Fundo:** o próprio plano dele ouvindo.
  - Processado assim: reduzido a 135x240, desfocado (gblur 1,2), ampliado, `eq=brightness=-0.20:saturation=0.50:contrast=0.92`, puxado pro grafite e com vinheta.
  - O plano é marcado com `desfoca=True, sem_cor=True`.
- **Texto:**
  - apoio em Poppins Light 70 px branco;
  - palavra grande em Poppins Bold 150 px com degradê dourado vertical (#ECD084 → #B88F46), sombra suave.
- **Layout:** alinhado à esquerda em x 80, bloco centrado em y 880, altura de linha 1,14 × o tamanho.
  - Linha grande encolhe pra caber em 850 px (x ≤ 930).
- **Animação:** palavra a palavra.
  - Cada uma sobe 22 px com sobra ("back ease") em 5 quadros.
  - Intervalo de 0,17 s entre palavras de apoio e de 0,24 s entre as grandes.
  - +0,12 s antes da 1ª palavra grande.
- **Batidas:** 2 a 3 s cada; a pergunta longa vira 2 batidas.

## Nome (lower third)
- "Dr. <Nome>" em Poppins SemiBold 48 + "<Área> | GMB Advogados" em Poppins Regular 30 (85%). Confirme o nome e a área antes de pôr na tela.
- Posição: x 80, bases em y 1440 e 1490.
- Aparece 0,25 s depois do início da 1ª fala dele e fica até o fim dessa fala, com fade de 0,25 s.

## Aviso de celular (`NOTIF`)
- **Forma:** caixa 980x190 arredondada (raio 44), cinza-claro (#F2F2F5 a 92%), sombra macia, em x 50, y 200. Desce do topo em 0,30 s.
- **Texto:**
  - de onde vem ("COMPANHIA AÉREA", "WHATSAPP", "LIGAÇÃO") em Poppins SemiBold 24, cinza, + "agora" à direita;
  - título em Poppins SemiBold 38;
  - texto em Poppins Regular 32.
- **Sem ícone.**
- **Som:** notificação 3421, baixo.
- **Aviso que abre a conversa:** com `'seco'` no fim do `NOTIF`, ele fica até o corte, e o corte já é a tela do WhatsApp.

## Enquadramento (`TOMADAS`)
- **Bruto:** Sony 4K vertical, 2160x3840. Recorte direto do 4K, com precisão de fração de pixel (filtro `perspective`). O jeito antigo, em pixel inteiro, fazia a tela "tremer".
  - Zoom de 1,20 a 1,80, com o centro no rosto (`cc`, ou medido pelo `rosto.py`).
  - Planos: aberto 1,20–1,30, médio 1,40–1,60, fechado 1,70–1,80.
  - Aproximação dentro do plano: no máximo 0,02 por segundo.
  - **Câmera no tripé** (`CAMERA_FIXA = True`): o recorte fica travado no plano inteiro. Seguir o rosto com a câmera parada faz a tela tremer.
  - **Câmera na mão:** o recorte vai do rosto do começo ao rosto do fim do plano.
- **Cortes:**
  - Entre planos vizinhos do bruto, a diferença de zoom é ≥0,15. Igual ou quase igual dá "pulo".
  - Num corte de pausa (jump cut), o enquadramento SEMPRE muda.
- **Imagem de banco:**
  - recorte 9:16 do 16:9 com centro `cx`;
  - zoom 1,03→1,08, corte seco;
  - 24/25 qps vira 29,97 com quadros novos (`lento=True`).

## Cor
- **Bruto:** uma LUT só pro take inteiro (`grade.py`), sempre o mesmo tom em todos os enquadramentos.
  - **Padrão: ancorada na PELE** (`COR_PELE` no edl). O número é **de cada pessoa**, medido com `src/pele.py` nos vídeos aprovados:

    | Quem | luma | saturação | RGB |
    |---|---|---|---|
    | advogado dos vídeos de golpe | 0,493 | 0,303 | 0,633; 0,454; 0,444 |
    | advogado do direito do viajante | 0,580 | 0,320 | 0,739; 0,523; 0,521 |
    | quem contou o caso no modelo conversa | 0,440 | 0,257 | 0,591; 0,469; 0,453 |

  - **Pessoa nova:** comece sem `COR_PELE`. A cor sai dos percentis do quadro (luma [0,010; 0,050; 0,28; 0,64; 0,90], saturação 0,24) e o script mede o rosto depois: se passar de 0,60 ele ancora a pele em 0,50 e avisa. Olhe a folha e, se precisar, fixe com `COR_PELE = dict(luma=…, sat=…)`. Sem `rgb`, o tom da pele não muda.
  - **Nunca use o número de uma pessoa em outra.** O `rgb` de outra pele tinge a sala inteira, e a luma dela clareia pele escura.
  - Dois takes com pessoas diferentes: `COR_PELE = {'V': dict(...), 'E': dict(...)}`.
- **Banco:** LUT por plano rumo ao mesmo clima, com pele natural: `dict(alvo_meio=0.26, alvo_alto=0.60, sat=0.31, mistura=0.7)`. Banco claro e chapado usa `mistura` de 0,35 a 0,8, senão granula ou estoura.

## Fim
- Logo animado da agência, `UTILIZAVEIS/ARQUIVOS/LOGOS/GMB.mp4` (1080x1920, 24 qps), de 1,05 s, por 3,1 s.
- Flash branco suave na entrada (0,55 / 0,30 / 0,12).
- "@gmb.advogados" em Poppins SemiBold 46 (y 1265) e a chamada em Poppins Medium 38 (y 1335), em grafite #2A313A, subindo 12 px em 0,35 s.

## Marca
Grafite #2A313A, branco e dourado Pantone 871C. Logo "GMB" serifado, na pasta do cliente.

## Abertura de suspense (`ABERTURA` no edl, `src/abertura.py`)
Pedida pelo dono da agência e aprovada: "compressão" e depois "descompressão". Só na primeira frase, e só quando ela promete algo.
- **A cada palavra forte** (4 batidas, com 0,5 s ou mais entre elas), a câmera fecha no rosto (1,22 → 3,04) e uma luz do escritório apaga: teto, depois janela, depois mesa. No fim só o rosto dele tem luz.
- **O corte de zoom** tem borrão radial de verdade e um rastro que some em 5 quadros, atrás dele. A luz falha antes de apagar.
- **No fim da frase** a câmera mergulha e tudo apaga: 10 quadros de escuro, só com a cauda da voz na sala.
- **A luz volta** junto com a virada da trilha, a câmera abre de 2,30 para o plano normal em ~10 quadros e o nome entra.
- **Legenda:** troca junto com cada batida, em y 1400 (com o zoom, o queixo desce).
- **Fala:** velocidade dele (1,0x), sem acelerar.
- Vale pra câmera no tripé. Outra sala: ajuste `faixas` (onde acaba o teto e onde começa a mesa).

## Tela de WhatsApp (`CHATS` no edl, `src/whatsapp`)
- Igual ao app (tema escuro, em português), gravada do navegador em 2160x3840. Nada de balão estilizado.
- Cada mensagem chega no momento em que ele fala; antes dela aparece o "digitando".
- De 2 a 4 momentos por vídeo, curtos. Se o balão traz as mesmas palavras da fala, a legenda sai (`SEM_LEGENDA`).
- **Telefone:** sempre com 9 e 0 depois do DDD (`+55 11 90417-2268`). Essa faixa não existe no Brasil, então não é o número de ninguém.
- **Foto do contato:** só de banco de imagens. Recorte com `ffmpeg -ss 1 -i stock/<id>.mp4 -frames:v 1 -vf "crop=430:430:690:60,scale=400:400" src/whatsapp/foto.jpg` e ponha `foto='foto.jpg'`. Sem foto, fica a silhueta cinza do app.

## Capa (`CAPA` no edl, `src/capa.py`), quando o card não traz a do designer
- Quadro do próprio vídeo, ele olhando pra câmera, com a cor do vídeo.
- Palavra grande em Poppins ExtraBold, dourada em degradê e translúcida, ATRÁS dele, a partir de y 262.
- Frase em Poppins Medium 64, branca, com as palavras-chave em Bold dourado, em y 1345.
- Tudo dentro do recorte 3:4 do perfil (y 240 a 1680).
