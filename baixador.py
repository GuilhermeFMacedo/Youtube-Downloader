#!/usr/bin/env python3
"""
Baixador de Videos v2 - interface moderna, tudo embutido.
Cole o link, baixe, clique e assista. Sem instalar nada.
"""

import os
import queue
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import customtkinter as ctk

try:
    import yt_dlp
except ImportError:
    raise SystemExit("Falta a biblioteca yt-dlp: pip install yt-dlp")

MAX_SIMULTANEOS = 3
VERSAO = "2.0"

# Paleta futurista: fundo espacial, neon violeta -> ciano
FUNDO = "#0b0e1a"
PAINEL = "#141a2e"
PAINEL2 = "#1b2340"
BORDA = "#2a3560"
TEXTO = "#eef1ff"
FRACO = "#9aa5c7"
NEON = "#8b5cf6"
NEON2 = "#22d3ee"
VERDE = "#34d399"
VERMELHO = "#f87171"


def recurso(nome):
    """Acha um arquivo embutido no executavel ou ao lado dele."""
    candidatos = []
    if getattr(sys, "_MEIPASS", None):
        candidatos.append(Path(sys._MEIPASS) / nome)
    candidatos.append(Path(sys.argv[0]).resolve().parent / nome)
    for c in candidatos:
        if c.is_file():
            return str(c)
    return None


def opcoes_base(cookies):
    opcoes = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "ffmpeg_location": recurso("ffmpeg.exe" if os.name == "nt" else "ffmpeg"),
        # Runtime JavaScript embutido: destrava todos os formatos do YouTube
        "js_runtimes": {
            "deno": {"path": recurso("deno.exe" if os.name == "nt" else "deno")},
            "node": {"path": None},
            "quickjs": {"path": None},
            "bun": {"path": None},
        },
        # Tentativas com pausa: rede instavel nao mata o download
        "retries": 5,
        "fragment_retries": 5,
        "extractor_retries": 3,
    }
    if cookies:
        opcoes["cookiesfrombrowser"] = (cookies,)
    return opcoes


class Item:
    def __init__(self, url, tipo, pasta, numero=None, titulo=None, leve=False, cookies=None):
        self.url = url
        self.tipo = tipo
        self.pasta = pasta
        self.numero = numero
        self.titulo = titulo or url
        self.leve = leve
        self.cookies = cookies
        self.estado = "Na fila"
        self.pct = 0.0
        self.velocidade = 0.0
        self.inicio_processo = None
        self.arquivo = None
        self.erro = None
        self.cartao = None


class CartaoItem(ctk.CTkFrame):
    """Um cartao por download, com barra de progresso propria."""

    def __init__(self, pai, item, ao_clicar):
        super().__init__(pai, fg_color=PAINEL, corner_radius=14,
                         border_width=1, border_color=BORDA)
        self.item = item
        self.ao_clicar = ao_clicar

        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=14, pady=(10, 2))

        selo = "MP3" if item.tipo == "audio" else ("480p" if item.leve else "MP4")
        ctk.CTkLabel(topo, text=f" {selo} ", fg_color=NEON, text_color="#ffffff",
                     corner_radius=6, font=ctk.CTkFont(size=11, weight="bold")).pack(side="left")

        self.rotulo_titulo = ctk.CTkLabel(
            topo, text=item.titulo, text_color=TEXTO, anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"))
        self.rotulo_titulo.pack(side="left", fill="x", expand=True, padx=10)

        self.rotulo_estado = ctk.CTkLabel(
            topo, text=item.estado, text_color=FRACO, font=ctk.CTkFont(size=12))
        self.rotulo_estado.pack(side="right")

        self.barra = ctk.CTkProgressBar(self, height=8, corner_radius=4,
                                        fg_color=PAINEL2, progress_color=NEON2)
        self.barra.set(0)
        self.barra.pack(fill="x", padx=14, pady=(6, 4))

        self.rotulo_detalhe = ctk.CTkLabel(
            self, text="Aguardando na fila…", text_color=FRACO,
            anchor="w", font=ctk.CTkFont(size=11))
        self.rotulo_detalhe.pack(fill="x", padx=14, pady=(0, 10))

        for widget in (self, topo, self.rotulo_titulo, self.rotulo_detalhe):
            widget.bind("<Double-Button-1>", lambda _e: self.ao_clicar(item))

    def atualizar(self):
        item = self.item
        self.rotulo_titulo.configure(text=item.titulo)
        self.rotulo_estado.configure(text=item.estado)
        if item.estado == "Baixando":
            self.barra.configure(progress_color=NEON2)
            self.barra.set(item.pct / 100)
            self.rotulo_detalhe.configure(
                text=f"{item.pct:.0f}%  ·  {item.velocidade:.1f} MB/s")
        elif item.estado == "Processando":
            decorrido = int(time.time() - (item.inicio_processo or time.time()))
            self.barra.configure(progress_color=NEON)
            self.barra.set((decorrido % 10) / 10)
            acao = "Convertendo para MP3" if item.tipo == "audio" else "Juntando vídeo e áudio"
            self.rotulo_detalhe.configure(text=f"{acao}… {decorrido}s")
        elif item.estado.startswith("✅"):
            self.barra.configure(progress_color=VERDE)
            self.barra.set(1)
            self.rotulo_estado.configure(text_color=VERDE)
            self.rotulo_detalhe.configure(text="Pronto — dois cliques para assistir ▶")
        elif item.estado.startswith("❌"):
            self.barra.configure(progress_color=VERMELHO)
            self.barra.set(0)
            self.rotulo_estado.configure(text_color=VERMELHO)
            self.rotulo_detalhe.configure(text="Deu erro — dois cliques para ver o motivo")
        else:
            self.rotulo_detalhe.configure(text="Aguardando na fila…")


class Baixador(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title(f"Baixador de Vídeos {VERSAO}")
        self.geometry("720x640")
        self.minsize(600, 520)
        self.configure(fg_color=FUNDO)

        self.itens = []
        self.executor = ThreadPoolExecutor(max_workers=MAX_SIMULTANEOS)
        self.eventos = queue.Queue()

        principal = ctk.CTkFrame(self, fg_color="transparent")
        principal.pack(fill="both", expand=True, padx=22, pady=18)

        # Cabecalho
        cabecalho = ctk.CTkFrame(principal, fg_color="transparent")
        cabecalho.pack(fill="x")
        ctk.CTkLabel(cabecalho, text="⬇  BAIXADOR DE VÍDEOS", text_color=TEXTO,
                     font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkLabel(cabecalho, text=f"v{VERSAO}", text_color=NEON2,
                     font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=10, pady=(8, 0))
        ctk.CTkLabel(principal,
                     text="Cole o link, baixe, clique e assista. Até 3 ao mesmo tempo.",
                     text_color=FRACO, font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(2, 14))

        # Painel de entrada
        painel = ctk.CTkFrame(principal, fg_color=PAINEL, corner_radius=16,
                              border_width=1, border_color=BORDA)
        painel.pack(fill="x")

        self.campo_links = ctk.CTkTextbox(
            painel, height=74, fg_color=PAINEL2, text_color=TEXTO,
            border_width=1, border_color=BORDA, corner_radius=12,
            font=ctk.CTkFont(size=13))
        self.campo_links.pack(fill="x", padx=14, pady=(14, 4))
        self.campo_links.insert("1.0", "Cole um ou vários links aqui, um por linha…")
        self.campo_links.bind("<FocusIn>", self._limpar_placeholder)
        self._placeholder = True

        linha1 = ctk.CTkFrame(painel, fg_color="transparent")
        linha1.pack(fill="x", padx=14, pady=6)

        self.tipo = ctk.CTkSegmentedButton(
            linha1, values=["Vídeo MP4", "Áudio MP3"],
            fg_color=PAINEL2, selected_color=NEON, selected_hover_color=NEON,
            unselected_color=PAINEL2, text_color=TEXTO,
            font=ctk.CTkFont(size=12, weight="bold"))
        self.tipo.set("Vídeo MP4")
        self.tipo.pack(side="left")

        self.playlist = ctk.CTkCheckBox(linha1, text="Playlist inteira",
                                        text_color=TEXTO, fg_color=NEON,
                                        font=ctk.CTkFont(size=12))
        self.playlist.pack(side="left", padx=16)

        self.leve = ctk.CTkCheckBox(linha1, text="Leve 480p",
                                    text_color=TEXTO, fg_color=NEON,
                                    font=ctk.CTkFont(size=12))
        self.leve.pack(side="left")

        linha2 = ctk.CTkFrame(painel, fg_color="transparent")
        linha2.pack(fill="x", padx=14, pady=(2, 6))

        self.usar_login = ctk.CTkCheckBox(linha2, text="Usar meu login",
                                          text_color=TEXTO, fg_color=NEON,
                                          font=ctk.CTkFont(size=12))
        self.usar_login.select()
        self.usar_login.pack(side="left")

        self.navegador = ctk.CTkOptionMenu(
            linha2, values=["Firefox", "Chrome", "Chromium", "Brave", "Edge"],
            fg_color=PAINEL2, button_color=NEON, button_hover_color=NEON,
            text_color=TEXTO, font=ctk.CTkFont(size=12), width=120)
        self.navegador.set("Firefox")
        self.navegador.pack(side="left", padx=10)

        ctk.CTkLabel(linha2, text="(evita o bloqueio anti-robô do YouTube)",
                     text_color=FRACO, font=ctk.CTkFont(size=11)).pack(side="left")

        linha3 = ctk.CTkFrame(painel, fg_color="transparent")
        linha3.pack(fill="x", padx=14, pady=(2, 14))

        self.pasta = ctk.StringVar(value=str(Path.home() / "Downloads" / "videos"))
        ctk.CTkEntry(linha3, textvariable=self.pasta, fg_color=PAINEL2,
                     text_color=TEXTO, border_color=BORDA, corner_radius=10,
                     font=ctk.CTkFont(size=12)).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(linha3, text="Pasta…", width=80, fg_color=PAINEL2,
                      hover_color=BORDA, text_color=TEXTO, corner_radius=10,
                      command=self.escolher_pasta).pack(side="left", padx=(8, 0))
        ctk.CTkButton(linha3, text="⬇  ADICIONAR À FILA", width=190,
                      fg_color=NEON, hover_color="#7c4dff", text_color="#ffffff",
                      corner_radius=10, font=ctk.CTkFont(size=13, weight="bold"),
                      command=self.adicionar).pack(side="left", padx=(8, 0))

        # Lista de downloads
        self.lista = ctk.CTkScrollableFrame(principal, fg_color="transparent",
                                            scrollbar_button_color=BORDA)
        self.lista.pack(fill="both", expand=True, pady=(14, 8))

        self.vazio = ctk.CTkLabel(
            self.lista, text="Nenhum download ainda.\nCole um link acima para começar.",
            text_color=FRACO, font=ctk.CTkFont(size=13))
        self.vazio.pack(pady=40)

        rodape = ctk.CTkFrame(principal, fg_color="transparent")
        rodape.pack(fill="x")
        self.resumo = ctk.CTkLabel(rodape, text="", text_color=FRACO,
                                   font=ctk.CTkFont(size=12))
        self.resumo.pack(side="left")
        ctk.CTkButton(rodape, text="Limpar concluídos", width=150,
                      fg_color=PAINEL, hover_color=PAINEL2, text_color=TEXTO,
                      corner_radius=10, command=self.limpar_concluidos).pack(side="right")
        ctk.CTkButton(rodape, text="📂 Abrir pasta", width=130,
                      fg_color=PAINEL, hover_color=PAINEL2, text_color=TEXTO,
                      corner_radius=10, command=self.abrir_pasta).pack(side="right", padx=(0, 8))

        self.after(200, self.processar_eventos)

    # ---------- interface ----------
    def _limpar_placeholder(self, _evento):
        if self._placeholder:
            self.campo_links.delete("1.0", "end")
            self._placeholder = False

    def escolher_pasta(self):
        from tkinter import filedialog

        escolhida = filedialog.askdirectory(initialdir=self.pasta.get())
        if escolhida:
            self.pasta.set(escolhida)

    @staticmethod
    def abrir_no_sistema(caminho):
        if os.name == "nt":
            os.startfile(caminho)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", caminho])
        else:
            subprocess.Popen(["xdg-open", caminho])

    def abrir_pasta(self):
        pasta = Path(self.pasta.get()).expanduser()
        pasta.mkdir(parents=True, exist_ok=True)
        self.abrir_no_sistema(str(pasta))

    def clicar_item(self, item):
        if item.arquivo and Path(item.arquivo).is_file():
            self.abrir_no_sistema(item.arquivo)
        elif item.erro:
            janela = ctk.CTkToplevel(self)
            janela.title("Detalhes do erro")
            janela.geometry("560x320")
            janela.configure(fg_color=FUNDO)
            texto = ctk.CTkTextbox(janela, fg_color=PAINEL, text_color=TEXTO,
                                   font=ctk.CTkFont(size=12), wrap="word")
            texto.pack(fill="both", expand=True, padx=16, pady=16)
            texto.insert("1.0", f"{item.titulo}\n{item.url}\n\n{item.erro}")
            texto.configure(state="disabled")
            janela.lift()
            janela.focus_force()

    def adicionar(self):
        if self._placeholder:
            return
        texto = self.campo_links.get("1.0", "end").strip()
        links = [l.strip() for l in texto.splitlines() if l.strip()]
        if not links:
            return
        self.campo_links.delete("1.0", "end")

        pasta = Path(self.pasta.get()).expanduser()
        pasta.mkdir(parents=True, exist_ok=True)
        tipo = "audio" if self.tipo.get() == "Áudio MP3" else "video"
        leve = bool(self.leve.get()) and tipo == "video"
        cookies = self.navegador.get().lower() if self.usar_login.get() else None

        if self.playlist.get():
            self.resumo.configure(text="Lendo a playlist…")
            threading.Thread(target=self.expandir_playlists,
                             args=(links, tipo, pasta, leve, cookies),
                             daemon=True).start()
        else:
            for url in links:
                self.enfileirar(url, tipo, pasta, leve=leve, cookies=cookies)
            self.atualizar_resumo()

    def enfileirar(self, url, tipo, pasta, numero=None, titulo=None, leve=False, cookies=None):
        if self.vazio.winfo_exists():
            self.vazio.destroy()
        item = Item(url, tipo, pasta, numero=numero, titulo=titulo,
                    leve=leve, cookies=cookies)
        item.cartao = CartaoItem(self.lista, item, self.clicar_item)
        item.cartao.pack(fill="x", pady=(0, 10))
        self.itens.append(item)
        self.executor.submit(self.baixar, item)

    def expandir_playlists(self, links, tipo, pasta, leve, cookies):
        for url in links:
            try:
                opcoes = {**opcoes_base(cookies), "extract_flat": True, "noplaylist": False}
                with yt_dlp.YoutubeDL(opcoes) as ydl:
                    info = ydl.extract_info(url, download=False)
                entradas = info.get("entries") or [info]
                for i, entrada in enumerate(entradas, start=1):
                    if not entrada:
                        continue
                    link = entrada.get("url") or entrada.get("webpage_url")
                    if not link:
                        continue
                    if not link.startswith("http"):
                        link = f"https://www.youtube.com/watch?v={link}"
                    self.after(0, self.enfileirar, link, tipo, pasta,
                               i, entrada.get("title"), leve, cookies)
                self.after(0, self.atualizar_resumo)
            except Exception as erro:  # noqa: BLE001
                self.after(0, lambda e=erro: self.resumo.configure(
                    text=f"Não consegui ler a playlist: {e}"))

    def limpar_concluidos(self):
        restantes = []
        for item in self.itens:
            if item.estado.startswith(("✅", "❌")):
                item.cartao.destroy()
            else:
                restantes.append(item)
        self.itens = restantes
        self.atualizar_resumo()

    def atualizar_resumo(self):
        baixando = sum(1 for i in self.itens if i.estado in ("Baixando", "Processando"))
        fila = sum(1 for i in self.itens if i.estado == "Na fila")
        prontos = sum(1 for i in self.itens if i.estado.startswith("✅"))
        erros = sum(1 for i in self.itens if i.estado.startswith("❌"))
        if self.itens:
            self.resumo.configure(
                text=f"Baixando: {baixando}   ·   Na fila: {fila}   ·   "
                     f"Prontos: {prontos}   ·   Erros: {erros}")

    def processar_eventos(self):
        try:
            while True:
                item = self.eventos.get_nowait()
                item.cartao.atualizar()
                self.atualizar_resumo()
        except queue.Empty:
            pass
        for item in self.itens:
            if item.estado == "Processando":
                item.cartao.atualizar()
        self.after(250, self.processar_eventos)

    # ---------- download ----------
    def baixar(self, item):
        def progresso(d):
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                if total:
                    item.pct = d.get("downloaded_bytes", 0) / total * 100
                item.velocidade = (d.get("speed") or 0) / 1024 / 1024
                if item.titulo == item.url and d.get("info_dict", {}).get("title"):
                    item.titulo = d["info_dict"]["title"]
                item.estado = "Baixando"
                self.eventos.put(item)
            elif d["status"] == "finished":
                if item.inicio_processo is None:
                    item.inicio_processo = time.time()
                item.estado = "Processando"
                self.eventos.put(item)

        def pos_processo(d):
            if d["status"] == "started":
                item.inicio_processo = time.time()
                item.estado = "Processando"
                self.eventos.put(item)

        nome = "%(title)s.%(ext)s"
        if item.numero is not None:
            nome = f"{item.numero:03d} - {nome}"

        opcoes = {
            **opcoes_base(item.cookies),
            "outtmpl": str(item.pasta / nome),
            "progress_hooks": [progresso],
            "postprocessor_hooks": [pos_processo],
        }

        if item.tipo == "audio":
            opcoes["format"] = "bestaudio/best"
            opcoes["postprocessors"] = [
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                 "preferredquality": "192"}
            ]
        elif item.leve:
            # 480p em H.264 (toca em qualquer celular), com reservas
            # ate 720p e, no limite, o melhor que houver: nunca erro
            # so porque o formato ideal nao existe.
            opcoes["format"] = (
                "bv*[height<=480][vcodec^=avc1]+ba[ext=m4a]/"
                "bv*[height<=480]+ba/b[height<=480]/"
                "bv*[height<=720]+ba/b[height<=720]/best"
            )
            opcoes["merge_output_format"] = "mp4"
        else:
            opcoes["format"] = "bestvideo+bestaudio/best"
            opcoes["merge_output_format"] = "mp4"

        try:
            with yt_dlp.YoutubeDL(opcoes) as ydl:
                info = ydl.extract_info(item.url, download=True)
            if info:
                item.titulo = info.get("title") or item.titulo
                baixados = info.get("requested_downloads") or []
                if baixados:
                    item.arquivo = baixados[0].get("filepath")
            item.estado = "✅ Pronto"
        except Exception as erro:  # noqa: BLE001 - erro completo no cartao
            item.estado = "❌ Erro"
            item.erro = str(erro)
        self.eventos.put(item)


if __name__ == "__main__":
    Baixador().mainloop()
