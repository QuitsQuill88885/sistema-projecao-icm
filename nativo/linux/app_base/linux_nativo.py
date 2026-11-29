# -*- coding: utf-8 -*-
"""O que o Sistema precisa do LINUX — o espelho do que o sistema.py pede ao Windows.

Arquivo NOVO: nao mexe em nada do sistema.py alem das guardas `os.name != "nt"`.
Escrito por Claude (Jogos ISO) em 26/09/2026 para o Vaio da ICM Ipero.
"""
import os
import shutil
import subprocess


SEM_JANELA = {}          # no Linux nao existe console piscando


def monitores():
    """[{x, y, w, h, principal}] — o espelho de EnumDisplayMonitors.

    O TELAO depende disto. Primeiro o Gdk (o python3-gi ja' vive na maquina);
    se ele faltar, o xrandr, que e' texto e sempre esta' la'.
    """
    # MEDIDO em 26/09/2026 no Vaio: o Gdk NAO enxerga monitor virtual criado
    # por `xrandr --setmonitor` (so' os fisicos), enquanto o xrandr enxerga os
    # dois. Por isso o xrandr vem primeiro: ele e' a fonte que o proprio X usa
    # e a unica que da' para PROVAR sem um segundo monitor na mesa.
    telas = _monitores_xrandr()
    if not telas:
        telas = _monitores_gdk()
    return telas


def _monitores_gdk():
    try:
        import gi
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk
        tela = Gdk.Display.get_default()
        if tela is None:                      # sem DISPLAY (rodando por SSH)
            return []
        principal = tela.get_primary_monitor()
        saida = []
        for i in range(tela.get_n_monitors()):
            m = tela.get_monitor(i)
            g = m.get_geometry()
            saida.append({"x": g.x, "y": g.y, "w": g.width, "h": g.height,
                          "principal": bool(principal) and m.get_model() == principal.get_model()
                                       and g.x == principal.get_geometry().x
                                       and g.y == principal.get_geometry().y})
        if saida and not any(m["principal"] for m in saida):
            saida[0]["principal"] = True      # sem primario declarado: o primeiro
        return saida
    except Exception:
        return []


def _monitores_xrandr():
    """Reserva. Le 'xrandr --listmonitors', que e' estavel ha' anos."""
    try:
        r = subprocess.run(["xrandr", "--listmonitors"],
                           capture_output=True, text=True, timeout=5)
        saida = []
        for linha in r.stdout.splitlines():
            linha = linha.strip()
            if not linha or linha.startswith("Monitors:"):
                continue
            # " 0: +*eDP 1366/309x768/174+0+0  eDP"
            primario = "*" in linha.split(":", 1)[-1].split()[0] if ":" in linha else False
            for pedaco in linha.split():
                if "x" in pedaco and "+" in pedaco and "/" in pedaco:
                    try:
                        tam, x, y = pedaco.rsplit("+", 2)
                        larg = int(tam.split("x")[0].split("/")[0])
                        alt = int(tam.split("x")[1].split("/")[0])
                        saida.append({"x": int(x), "y": int(y), "w": larg, "h": alt,
                                      "principal": primario})
                    except (ValueError, IndexError):
                        pass
                    break
        if saida and not any(m["principal"] for m in saida):
            saida[0]["principal"] = True
        return saida
    except Exception:
        return []


def _saidas_xrandr():
    """[(nome, conectada, primaria, '1366x768+0+0' ou None)] de 'xrandr --query'."""
    import re
    r = subprocess.run(["xrandr", "--query"], capture_output=True, text=True, timeout=5)
    saidas = []
    for linha in r.stdout.splitlines():
        if not linha or linha[0].isspace() or linha.startswith("Screen"):
            continue
        p = linha.split()
        if len(p) < 2:
            continue
        geo = next((x for x in p[2:] if re.match(r"^\d+x\d+\+-?\d+\+-?\d+$", x)), None)
        saidas.append((p[0], p[1] == "connected", "primary" in p, geo))
    return saidas


def ligar_hdmi():
    """HDMI plugado mas DESLIGADO ou ESPELHADO -> estende a direita da principal.

    15/10/2026: "no Vaio a projecao pelo HDMI simplesmente nao funciona". Com o
    HDMI desligado o xrandr --listmonitors so' mostra o notebook; espelhado, os
    dois ficam em +0+0 e o "telao" cobre a tela de controle. Devolve o nome da
    saida que foi ligada, ou None se nao havia nada a fazer.
    """
    try:
        ligadas = [s for s in _saidas_xrandr() if s[1]]
    except Exception:
        return None
    if len(ligadas) < 2:
        return None
    prim = next((s for s in ligadas if s[2] and s[3]), None) or next((s for s in ligadas if s[3]), None)
    if prim is None:
        return None
    origem = prim[3].split("+", 1)[1]
    for s in ligadas:
        if s is prim:
            continue
        if s[3] is None or s[3].split("+", 1)[1] == origem:
            try:
                subprocess.run(["xrandr", "--output", s[0], "--auto", "--right-of", prim[0]],
                               capture_output=True, timeout=10)
                return s[0]
            except Exception:
                return None
    return None


def _no_gtk(f):
    """Roda f na linha do GTK (janela GTK so' se mexe de la')."""
    from gi.repository import GLib
    def uma_vez():
        try:
            f()
        except Exception:
            pass
        return False
    GLib.idle_add(uma_vez)


def telao_em_tela_cheia(janela, ext):
    """Leva a janela GTK ao monitor do HDMI e poe tela cheia NELE.

    O fullscreen() sozinho vale para o monitor onde a janela esta'; pedido antes de
    a janela aparecer, o gerenciador de janelas usa o monitor do notebook.
    """
    def faz():
        from gi.repository import Gdk
        janela.unfullscreen()
        janela.show()
        janela.move(ext["x"], ext["y"])
        tela = Gdk.Display.get_default()
        idx = None
        for i in range(tela.get_n_monitors()):
            g = tela.get_monitor(i).get_geometry()
            if g.x <= ext["x"] + 1 < g.x + g.width and g.y <= ext["y"] + 1 < g.y + g.height:
                idx = i
                break
        if idx is not None:
            janela.fullscreen_on_monitor(janela.get_screen(), idx)
        else:
            janela.fullscreen()
    _no_gtk(faz)


def telao_esconder(janela):
    _no_gtk(janela.hide)


def abrir_navegador(url):
    """Janela limpa (sem barra de endereco), como o Edge --app faz no Windows."""
    perfil = os.path.join(os.path.expanduser("~"), ".cache", "SistemaProjecao", "navegador")
    os.makedirs(perfil, exist_ok=True)
    candidatos = ["google-chrome", "google-chrome-stable", "chromium",
                  "chromium-browser", "microsoft-edge"]
    for nome in candidatos:
        exe = shutil.which(nome)
        if exe:
            subprocess.Popen([exe, "--app=" + url, "--user-data-dir=" + perfil,
                              "--no-first-run", "--no-default-browser-check",
                              "--disable-features=Translate", "--start-maximized"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    import webbrowser
    webbrowser.open(url)
    return False


def pendrives_plugados():
    """[{letra, nome, livre}] — o espelho de GetLogicalDrives.

    No Linux nao ha' letra: o que o operador ve' e' o ponto de montagem em
    /media/<usuario>/<NOME DO PENDRIVE>. A 'letra' passa a ser o caminho.
    """
    achados = []
    usuario = os.environ.get("USER") or os.path.basename(os.path.expanduser("~"))
    for base in ("/media/" + usuario, "/run/media/" + usuario, "/media"):
        if not os.path.isdir(base):
            continue
        try:
            for nome in sorted(os.listdir(base)):
                caminho = os.path.join(base, nome)
                if not os.path.ismount(caminho):
                    continue
                if any(a["letra"] == caminho for a in achados):
                    continue
                achados.append({"letra": caminho, "nome": nome,
                                "livre": disco_livre(caminho)})
        except OSError:
            pass
    return achados


def disco_livre(caminho):
    """Bytes livres — o espelho de GetDiskFreeSpaceExW, e e' portavel."""
    try:
        return shutil.disk_usage(caminho).free
    except OSError:
        return 0


def escolher_arquivo(janela=None, tipos=None):
    """A janelinha de escolher arquivo.

    Primeiro a do proprio pywebview (ja' vive dentro da janela do Sistema);
    o zenity fica de reserva, e so' se estiver instalado.
    """
    if janela is not None:
        try:
            import webview
            r = janela.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False,
                                          file_types=tuple(tipos or ()))
            if r:
                return r[0] if isinstance(r, (list, tuple)) else r
            return ""
        except Exception:
            pass
    zen = shutil.which("zenity")
    if zen:
        try:
            r = subprocess.run([zen, "--file-selection",
                                "--title=Escolha o arquivo"],
                               capture_output=True, text=True, timeout=300)
            return r.stdout.strip()
        except Exception:
            pass
    return ""


def disco_livre_em(caixa, caminho):
    """Enche a caixinha do ctypes como o GetDiskFreeSpaceExW faria."""
    try:
        caixa.value = disco_livre(caminho)
    except Exception:
        caixa.value = 0
    return 1
