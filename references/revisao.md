# Revisão obrigatória (antes de mostrar qualquer versão)

Toda entrega passa por revisão. Olhe as folhas, não só os números. Os comandos rodam de dentro de `edit/`.

## Antes de renderizar: os cortes da fala
- **`python src/espectro_cortes.py fim verify/fim.jpg`** (e `ini`): espectrograma em volta de cada corte. Mostra sílaba cortada e palavra vizinha.
- **`python src/gagueira.py`**: palavra a mais que a legenda é repetição ou gagueira. Confira no `src/espectro.py`.
- **`python src/silaba_dupla.py`**: sílaba repetida em seguida ("de de").
- **Gagueira se resolve dos dois lados:** corta no som E tira a boca dele da tela, com imagem de banco por cima.

## Com o vídeo pronto
1. **`python src/revisa.py cache/final/<video>.mp4`**
   - Quadros esperados × obtidos.
   - Quadro repetido por plano. Só o fim do logo, o congelado e o fundo da tipografia (modo B) podem repetir.
   - Folhas `verify/emendas_*.jpg` e `verify/varredura_*.jpg`.
   - Tempo das ênfases e o áudio final: −14 LUFS e pico ≤ −1 dBFS.
2. **`python src/retranscreve.py cache/final/<video>.mp4`**
   - (1) Igualdade da fala com a legenda: ~0,95 é o normal. O Whisper troca "receio/receita", "com/para", "provavelmente/normalmente".
   - (2) Cada trecho transcrito isolado, pra pegar palavra comida na emenda.
   - (3) Sincronia da legenda: mediana 0,00 s.
   - **`python src/confere_fala.py audio/mix_<VERSAO>.wav`** confere cada trecho contra o texto revisado, na velocidade normal e a 0,75x.
3. **Pergunta em voz de IA:** transcreva CADA pergunta isolada antes de montar (TTS às vezes solta sílaba a mais).
4. **Tela tremendo:** `python src/tremor.py cache/final/<video>.mp4` mede o fundo quadro a quadro. Degrau de 1 a 3 px repetido é tremedeira; zoom suave dá passo fracionário e constante.
5. **Cor do rosto:** `python src/pele.py cache/final/<video>.mp4 t1 t2 …`. A pele fica perto do número daquela pessoa (tabela em `identidade-visual.md`, Cor) em todos os planos dela.
6. **Área segura:**
   - `python src/area_segura.py cache/final/<video>.mp4 1.0` e olhe `verify/area_segura.jpg`;
   - varra também as PNG da camada (nada com alfa em y>1536 nem em x>930 com y 950–1536).
   - O aviso de celular entrando pelo topo e o flash do fim são esperados.
7. **Leia o vídeo como história:**
   - a pergunta abre;
   - cada cenário fecha a ideia;
   - o advogado não aparece calado sem motivo;
   - nenhuma imagem de banco contradiz a fala (ex.: painel "CANCELLED" quando ele fala de voo perdido);
   - nada de fora do Brasil: notas de real, telas e placas em português;
   - toda reação de quem escuta é natural: boca fechada, sem beber, sem rir, sem pose de fim de gravação.
8. **Folha dos planos:** `python src/folha_planos.py cache/final/<video>.mp4 verify/planos` mostra o começo, o meio e o fim de cada plano. É aí que aparece o café na boca, a câmera mexendo e o branco estourado.

## Pegadinhas que já aconteceram
- **Palavra comida no meio** ("con-ta"): o "t" faz um silêncio curto DENTRO da palavra. Cortar ali comeu o "ta". Fim de palavra é silêncio de 0,1 s ou mais; confira no espectrograma.
- **Fim de trecho seco** (a última palavra emendando na frase seguinte): deixe o trecho acabar no silêncio, uns 3 quadros depois da última sílaba.
- **Rosto branco demais:** a cor pelos percentis do quadro clareia o rosto quando a sala é escura. Use a cor ancorada na pele.
- **Tela tremendo com a câmera no tripé:** eram duas coisas, o zoom em pixel inteiro e o recorte seguindo o rosto. As duas saíram.
- **Mudou a cor do take depois da abertura pronta:** a abertura já sai colorida. Rode `python src/cor_planos.py takes` e refaça os dois planos dela.
- **Som novo, vídeo velho:** depois de mudar o `mix.py`, confira se o vídeo final usa o som novo (`confere_fala.py` no próprio .mp4).
- **Corte de fala dentro de som:**
  - o Whisper adianta ou atrasa a palavra em até 0,5 s;
  - corte sempre no meio de um silêncio real: o `src/espinha.py` acha e já transcreve o trecho sozinho.
- **Palavra "sumida":**
  - palavra embolada no bruto, que o Whisper do pedaço ouve como outra: tempo pela energia, em `PALAVRAS_FORCA`;
  - "Isso." baixinho logo depois do entrevistador: `PALAVRAS_ANTES`.
- **Palavra de vizinho vazando pra legenda** (ex.: "Então" da 2ª pergunta no fim da 1ª): `palavras.py` corta pelas pontas. Confira.
- **Interpolação (24/25 → 29,97):** às vezes o 1º quadro sai preto. `planos.py` pula e avisa "pulou 1 quadro preto".
- **Dois enquadramentos quase iguais seguidos** (1,30 → 1,25) dão pulo. Mude um deles.
- **Legenda caindo no queixo:** zoom acima de 1,8.
- **OneDrive "Operation timed out"** ao gravar vídeo grande: grave no `cache/` e copie pronto pra POSTAR.
- **Pasta temporária do Claude** é limpa de tempos em tempos: nada do projeto fica nela.
- **Reação do fim da gravação:** o advogado "ouvindo" depois que terminou de falar parecia pose esperando o "corta". Reação só de trecho calado no meio da conversa.
- **Reação bebendo café:** a tira grossa (de 2 em 2 s) não mostrou; a de 0,5 s mostrou. Escolha a reação numa tira de 0,5 s.
- **Legenda piscando uma palavra** ("Doutor," por 0,3 s): o `camada.py` junta a palavra curta com vírgula à frase seguinte. Confira na folha.
- **Ênfase e legenda juntas** na mesma tela, ou ênfase comendo a 1ª frase do trecho seguinte: a ênfase acaba no corte, a legenda sai antes de ela começar e volta depois.
- **Whisper da revisão ouvindo palavra diferente** ("já ouviu" no lugar de "já vi"): o trecho do final acelerado engana. Transcreva o bruto em 1x e em 0,8x com os dois modelos; vale a maioria.
- **OneDrive travado no Mac ("edit: o nome contém caracteres que não são permitidos"):** as pastas `trechos` e `stock` tinham sido trocadas por atalhos (symlink) com o mesmo nome. A pasta-mãe ficou com erro de envio pra sempre. Renomear não resolve.
  - Nunca troque pasta por atalho do mesmo nome dentro do OneDrive. O `projeto_novo.py` já cria os atalhos direto.
  - Se acontecer: crie `edit_novo`, mova tudo pra ela, apague a `edit` velha (vazia), renomeie `edit_novo` pra `edit` e refaça os atalhos.
  - Pra conferir: `fileproviderctl evaluate <pasta> | grep uploadingError` (0 = ok).
- **Troca de tela de celular** (`tela_celular.py`): o "fechar" da máscara emendava a tela no aro do celular e a tela nova cobria a moldura. Compare original × troca nos 4 cantos em 4 quadros (`verify/tela/compara_cantos.jpg`).
