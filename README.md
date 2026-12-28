<div align="center">

# ⬇️ Baixador de Vídeos

### Cole o link. Baixe. Clique e assista.

Um programa simples para baixar vídeos e playlists pelo link,
sem instalar nada além dele mesmo.

![Linux](https://img.shields.io/badge/Linux-pronto_para_usar-8b5cf6?style=for-the-badge&logo=linux&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-em_breve-22d3ee?style=for-the-badge&logo=windows&logoColor=white)
![Licença](https://img.shields.io/badge/licença-MIT-34d399?style=for-the-badge)

</div>

---

## ✨ Por que ele existe

Baixar um vídeo para assistir depois não deveria exigir terminal,
comando decorado nem instalar meia dúzia de programas.

O **Baixador de Vídeos** foi feito para ser o caminho mais curto
entre o link e o play:

> **Abriu → colou o link → baixou → dois cliques → assistiu.**

Tudo que ele precisa vai **embutido dentro do executável**:
o motor de download, o conversor de vídeo e áudio e até o
runtime que destrava os formatos do YouTube.

## 🚀 Como usar

1. Baixe o programa pronto na página de
   [**Releases**](../../releases) deste repositório.
2. No Linux, marque o arquivo como executável na primeira vez:
   botão direito → **Propriedades → Permissões → Permitir executar**,
   ou no terminal:
   ```bash
   chmod +x Baixador-de-Videos-v2-linux
   ```
3. Abra o programa e cole um ou vários links, um por linha.
4. Escolha o formato e clique em **Adicionar à fila**.
5. Quando o cartão ficar verde, dê **dois cliques nele**
   para assistir. 🎬

## 🎛️ O que ele faz

| Recurso | Como funciona |
|---|---|
| 🎥 **Vídeo MP4** | Melhor qualidade disponível, com vídeo e áudio já juntados |
| 🎵 **Áudio MP3** | Só o som, convertido em 192 kbps |
| 📱 **Leve 480p** | Arquivo pequeno, ideal para celular sem memória |
| 📃 **Playlist inteira** | Cada vídeo entra na fila, numerado na ordem (`001`, `002`…) |
| ⚡ **3 ao mesmo tempo** | Baixa três de uma vez sem travar a janela |
| 🔐 **Login do navegador** | Usa seu login do Firefox/Chrome e evita o bloqueio anti-robô do YouTube |
| 📂 **Abrir com dois cliques** | Terminou, clicou, assistiu — sem caçar arquivo em pasta |
| 🩹 **Não desiste fácil** | Formato indisponível ou rede instável? Ele tenta outro caminho sozinho |

## 🎨 A interface

Tema escuro espacial, com neon violeta e ciano.
Cada download é um cartão com barra de progresso própria,
e a cor conta a história:

- 🔵 **Ciano** — baixando, com porcentagem e velocidade
- 🟣 **Violeta** — juntando vídeo e áudio ou convertendo
- 🟢 **Verde** — pronto para assistir
- 🔴 **Vermelho** — deu erro; dois cliques mostram o motivo completo

## ❓ Perguntas frequentes

<details>
<summary><b>O YouTube pediu login / disse que sou um robô. E agora?</b></summary>

<br>

Isso acontece quando o YouTube desconfia de muitos downloads
seguidos do mesmo endereço de internet. A solução já está no
programa: deixe **“Usar meu login”** marcado, escolha o navegador
onde você está logado no YouTube, feche esse navegador e baixe.
Você se apresenta como pessoa, e o bloqueio some.

</details>

<details>
<summary><b>Preciso instalar Python, ffmpeg ou outra coisa?</b></summary>

<br>

Não. Está tudo dentro do executável. É por isso que ele é
grandinho: a troca é tamanho por zero dor de cabeça.

</details>

<details>
<summary><b>De quais sites ele baixa?</b></summary>

<br>

Do YouTube e de centenas de outros sites de vídeo e áudio.
Se o site tem um link público do vídeo, provavelmente funciona.

</details>

<details>
<summary><b>Onde os arquivos ficam salvos?</b></summary>

<br>

Por padrão, em `~/Downloads/videos`. Dá para trocar a pasta
na própria janela, e o botão **📂 Abrir pasta** leva direto lá.

</details>

## 🛠️ Para quem quer rodar pelo código

Requer Python 3.10+ com Tkinter:

```bash
pip install yt-dlp customtkinter
python baixador.py
```

Rodando pelo código, ele usa o `ffmpeg` do sistema ou um
arquivo `ffmpeg` ao lado do script, se houver.

## 🗺️ Roteiro

- [x] Versão Linux pronta para usar, tudo embutido
- [x] Interface moderna com cartões e progresso por fase
- [x] Playlist, 480p leve, MP3 e login do navegador
- [ ] Versão Windows
- [ ] Ícone próprio e instalador

## ⚖️ Aviso

Baixe apenas conteúdo que você tem direito de baixar.
Respeite os direitos autorais e os termos de uso de cada site.
Este projeto é uma ferramenta; o uso é responsabilidade de quem baixa.

## 📄 Licença

[MIT](LICENSE) — use, copie, modifique e compartilhe à vontade.

O ffmpeg embutido nos executáveis é distribuído sob a licença GPL;
o código-fonte dele está em <https://ffmpeg.org/download.html>.

---

<div align="center">

Feito com ☕ e vontade de assistir offline.

**Se este programa te ajudou, deixa uma ⭐ no repositório!**

</div>
