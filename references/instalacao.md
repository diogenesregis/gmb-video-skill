# Instalação (uma vez por computador, e de novo quando a skill atualizar)

Tudo é gratuito. A skill roda no **Windows** e no **Mac** e entrega o mesmo vídeo nos dois.

| O que faz | No Mac | No Windows |
|---|---|---|
| transcrição | mlx-whisper | faster-whisper (usa a placa NVIDIA se ela responder; senão, o processador) |
| rosto (enquadramento, cor da pele) | Vision, da Apple | YuNet, do OpenCV (MIT), já vem na skill |
| recorte da pessoa (abertura de suspense, capa) | Vision, da Apple | MODNet (Apache 2.0), já vem na skill |
| câmera lenta do banco de imagens | interpolador da Apple | RIFE, se estiver instalado; senão, o próprio ffmpeg |
| tela de WhatsApp | Chrome | Microsoft Edge, que já vem no Windows |
| chave do Magnific | Keychain | Gerenciador de Credenciais |

## Windows 10/11 (64 bits)

1. **Python 3.12:** `winget install Python.Python.3.12`. Feche e abra o terminal.
2. **ffmpeg completo:** `winget install Gyan.FFmpeg`. Feche e abra o terminal.
3. **O resto, de uma vez:**
   ```
   python "%USERPROFILE%\.claude\skills\gmb-video\scripts\prepara_pc.py"
   ```
   (no Git Bash: `python ~/.claude/skills/gmb-video/scripts/prepara_pc.py`)
   - Instala as bibliotecas do Python, confere o ffmpeg e testa cada ferramenta. Termina em `TUDO PRONTO`.
   - Se disser `FALTA`, a linha traz o comando que resolve. Pode rodar quantas vezes quiser.
   - O modelo do Whisper (~1,6 GB) baixa sozinho na primeira transcrição.
4. **Chave do Magnific** (só para buscar e baixar do banco grátis). Se a pessoa já guardou a chave para outra skill da agência, serve a mesma. Senão, ela mesma roda no terminal e cola a chave: `python -m keyring set magnific-api-key gmb`. Nunca no chat.
5. **Trello (opcional):** leia o card pelo navegador, ou peça para colarem no chat o texto dele.

**O projeto mora fora do OneDrive.** Vídeo grande trava a sincronização. Crie em `C:\Users\<nome>\Videos\GMB P<n> <TEMA>` e, no fim, copie só a pasta `POSTAR` para o OneDrive. O `projeto_novo.py` para e avisa se a pasta estiver dentro do OneDrive.

**RIFE (opcional, deixa a câmera lenta mais limpa):** baixe o `rife-ncnn-vulkan` para Windows em github.com/nihui/rife-ncnn-vulkan/releases, descompacte em `C:\ferramentas\` e pronto: o script acha sozinho. Sem ele, use `lento=False` nas imagens com movimento rápido.

## Mac (chip Apple)

1. `brew install ffmpeg` e `xcode-select --install`. As ferramentas da Apple se compilam sozinhas na primeira vez.
2. Um Python com numpy, Pillow, scipy e OpenCV para o motor.
3. Um Python com mlx-whisper para transcrever. O script procura em `~/Developer/whisper-venv/bin/python`; outro lugar vai na variável `WHISPER_PY`.
4. Confira com `python3 scripts/prepara_pc.py`.
5. Chave do Magnific: `security add-generic-password -s magnific-api-key -a "$USER" -w`, e cole a chave quando pedir.

No Mac o projeto pode ficar no OneDrive: o `projeto_novo.py` guarda o que é pesado em `~/Developer/_render/<projeto>` e deixa atalhos.

## O que não vai no repositório público

- **Logo animado da GMB** (`GMB.mp4`): o `projeto_novo.py` procura na pasta `UTILIZAVEIS` da agência, no OneDrive. Se avisar `NAO ACHEI`, peça o arquivo e ponha em `edit/stock/GMB_logo.mp4`.
- **Bodoni Book Italic** (a fala do entrevistador): fonte paga da Bitstream, que não pode ser distribuída. O script procura nas fontes do computador e no OneDrive. Sem ela, entra a Instrument Serif Italic, que é livre, parecida e tem a mesma largura.

## Atualizar

```
git -C ~/.claude/skills/gmb-video pull
```
Depois rode o `prepara_pc.py` de novo. Projeto já começado: rode o `projeto_novo.py` na mesma pasta. Ele troca os scripts e não mexe no `edl.py`.
