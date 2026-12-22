# gmb-video: skill do Claude para os Reels da GMB Advogados

Padrão de edição dos Reels da GMB Advogados, tirado de três vídeos aprovados em dezembro de 2026. Cada um virou um modelo:
- **entrevista**: entrevistador fora de quadro, com a pergunta em voz real, texto na tela ou voz de IA (o cliente escolheu a voz de IA);
- **conversa**: as duas pessoas em quadro, dois takes, câmera na mão;
- **monologo**: o advogado sozinho, com abertura de suspense (a câmera fecha e as luzes apagam a cada palavra forte), telas de WhatsApp e capa.

Os textos, nomes e telefones dos exemplos são inventados. Os números (zoom, cor, tempo, som) são os aprovados.

## Instalar (instruções para o Claude)

O repositório é público: não precisa de login no GitHub. Roda no **Windows** e no **Mac**, com ferramentas grátis.

**1. Baixe a skill direto na pasta de skills.** O `SKILL.md` tem que ficar direto dentro de `~/.claude/skills/gmb-video/`.
- Windows (PowerShell): `git clone https://github.com/diogenesregis/gmb-video-skill "$env:USERPROFILE\.claude\skills\gmb-video"`
- Mac ou Git Bash: `git clone https://github.com/diogenesregis/gmb-video-skill ~/.claude/skills/gmb-video`
- Se a pasta já existir e não veio do git, renomeie a antiga e clone.

**2. Prepare o computador** seguindo `references/instalacao.md`: Python, ffmpeg e o `python scripts/prepara_pc.py`, que instala e testa o resto. Só siga quando ele terminar em `TUDO PRONTO`.

**3. Chaves nunca no chat nem em arquivo da skill.** A do Magnific (banco grátis) fica no cofre do sistema. O Trello é opcional: o card pode ir colado no chat.

**4. Use no mesmo chat.** Leia o `SKILL.md` inteiro logo depois de instalar ou atualizar e siga por ele. Não precisa abrir outra conversa.

## Atualizar (instruções para o Claude)

1. Dentro de `~/.claude/skills/gmb-video`, rode `git pull`. Se acusar mudança local (algum conserto feito na versão antiga), guarde com `git stash` e puxe de novo. Se a pasta não veio do git, renomeie a antiga e clone de novo.
2. Rode `python scripts/prepara_pc.py` até dar `TUDO PRONTO`.
3. Leia o `SKILL.md` inteiro de novo: o que estava neste chat é da versão antiga.
4. Projeto começado na versão antiga: rode o `projeto_novo.py` na mesma pasta. Ele troca os scripts e não mexe no `edl.py`.

## O que tem aqui

- `SKILL.md`: o fluxo, do card à entrega, e as regras aprendidas.
- `scripts/`: o motor, os três modelos de linha do tempo, `projeto_novo.py` (cria o projeto) e `prepara_pc.py` (instala e testa tudo).
- `references/`: instalação, identidade visual, revisão e banco de imagens e sons.
- `assets/`: fontes livres (`LICENCA-FONTES.txt`), modelos de rosto e recorte (`LICENCAS.txt`) e dois sons do pacote CapCut da agência.
- `tests/`: um vídeo inteiro com material inventado, pra conferir a skill depois de mudar algo.

O logo da GMB e a fonte Bodoni não vêm no repositório: o `projeto_novo.py` procura os dois no OneDrive da agência.
