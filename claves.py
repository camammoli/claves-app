#!/usr/bin/env python3
"""Claves — ventana simple para el almacén de `pass` (reemplazo de QtPass).

Idea central: NUNCA guarda una copia del árbol. Lee el disco cada vez que hace falta (al abrir, al volver a la
ventana, después de cada acción), así no puede mostrar ni editar algo que ya se movió o se borró.
No tiene criptografía propia: todo lo hace el comando `pass` (GPG, recifrado, mv, rm) y git.
Uso:  claves.py [--store RUTA]      (por defecto PASSWORD_STORE_DIR o ~/.password-store)
"""
import hashlib, os, secrets, shutil, string, subprocess, sys, tarfile, tempfile, threading, time
from pathlib import Path

VERSION = '0.4.10'
FECHA_VERSION = '21/12/2026'
CLIP_SEGUNDOS = 45          # valor de fábrica; se puede cambiar desde la ventana (opciones.json)
CLIP_MIN, CLIP_MAX = 5, 600
OCULTAR_MAX = 3600
AQUI = Path(__file__).resolve().parent
PLANTILLA_ORIGINAL = 'clave / password\nusuario\n# fecha\n# comentarios\n'


# ───────────────────────── configuración (plantilla editable) ─────────────────────────
def dir_config():
    return Path(os.environ.get('CLAVES_CONFIG_DIR') or (Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'claves'))

def leer_plantilla():
    f = dir_config() / 'plantilla.txt'
    try:
        t = f.read_text(encoding='utf8')
        return t if t.strip() else PLANTILLA_ORIGINAL
    except OSError:
        return PLANTILLA_ORIGINAL

def guardar_plantilla(texto):
    d = dir_config(); d.mkdir(parents=True, exist_ok=True)
    (d / 'plantilla.txt').write_text(texto if texto.endswith('\n') else texto + '\n', encoding='utf8')


SIN_VERIFICAR = '[sin-verificar] '   # prefijo del aviso cuando se guardó pero no se pudo releer

# ───────────────────────── lógica (sin ventana, se prueba sola) ─────────────────────────
class Store:
    def __init__(self, root):
        self.root = Path(root).expanduser()

    def _env(self):
        e = os.environ.copy()
        e['PASSWORD_STORE_DIR'] = str(self.root)
        return e

    def pass_(self, args, entrada=None, timeout=180):
        """Corre `pass ...`. Devuelve (código, salida, error). Nunca lanza excepción."""
        try:
            r = subprocess.run(['pass'] + args, input=entrada, capture_output=True, text=True, env=self._env(), timeout=timeout)
            return r.returncode, r.stdout, r.stderr.strip()
        except subprocess.TimeoutExpired:
            return 124, '', 'Se acabó el tiempo esperando a GPG (¿la ventana de la frase quedó abierta?).'
        except FileNotFoundError:
            return 127, '', 'No encuentro el comando `pass`. Instalalo con: sudo apt install pass'

    def git(self, args, timeout=180):
        try:
            r = subprocess.run(['git', '-C', str(self.root)] + args, capture_output=True, text=True, timeout=timeout)
            return r.returncode, (r.stdout + r.stderr).strip()
        except Exception as e:
            return 1, str(e)

    # --- lectura del disco (siempre fresca) ---
    def archivo(self, ruta):
        return self.root / (ruta + '.gpg')

    def existe(self, ruta):
        return self.archivo(ruta).is_file()

    def es_carpeta(self, ruta):
        return (self.root / ruta).is_dir()

    def arbol(self):
        """Lista de (ruta_relativa, es_carpeta) ordenada: carpetas primero dentro de cada nivel."""
        res = []
        def rec(base, prefijo):
            try:
                nombres = sorted(os.listdir(base), key=lambda n: (not (base / n).is_dir(), n.lower()))
            except OSError:
                return
            for n in nombres:
                if n.startswith('.'):
                    continue
                p = base / n
                if p.is_dir():
                    res.append((prefijo + n, True)); rec(p, prefijo + n + '/')
                elif n.endswith('.gpg'):
                    res.append((prefijo + n[:-4], False))
        rec(self.root, '')
        return res

    def mtime(self, ruta):
        try:
            return self.archivo(ruta).stat().st_mtime_ns
        except OSError:
            return None

    def hay_git(self):
        """¿La carpeta del almacén es ELLA MISMA un repositorio git? (no vale uno que la contenga desde más arriba)"""
        if not (self.root / '.git').exists():
            return False
        rc, out = self.git(['rev-parse', '--show-toplevel'])
        try:
            return rc == 0 and Path(out.strip()).resolve() == self.root.resolve()
        except OSError:
            return False

    def hay_remoto(self):
        if not self.hay_git():
            return False
        rc, out = self.git(['remote'])
        return rc == 0 and bool(out.strip())

    # --- operaciones (todas verifican el resultado en el disco) ---
    def mostrar(self, ruta):
        if not self.existe(ruta):
            return 2, '', 'Esa entrada ya no existe (se movió o se borró). Recargá la lista.'
        return self.pass_(['show', ruta])

    def guardar(self, ruta, texto, mtime_esperado=None, crear=False):
        """Guarda y VERIFICA releyendo. Si `mtime_esperado` no coincide, no pisa: devuelve error."""
        existe = self.existe(ruta)
        if not crear:
            if not existe:
                return False, 'La entrada ya no existe en el disco (se movió o se borró). No se guardó; tu texto sigue en pantalla.'
            if mtime_esperado is not None and self.mtime(ruta) != mtime_esperado:
                return False, 'Esta entrada cambió en el disco desde que la abriste (otra ventana, otra compu o la sincronización). No se guardó para no pisar el cambio; tu texto sigue en pantalla.'
        elif existe:
            return False, 'Ya existe una entrada con ese nombre.'
        if not texto.endswith('\n'):
            texto += '\n'
        rc, _, err = self.pass_(['insert', '-m', '-f', ruta], entrada=texto)
        if rc != 0:
            return False, 'No se pudo guardar: ' + (err or 'error desconocido de pass.')
        rc, out, err = self.pass_(['show', ruta])
        if rc != 0:   # se escribió bien (cifrar no pide frase) pero no se pudo descifrar para comprobar: p. ej. venció la sesión y se canceló la ventana de la frase
            return False, SIN_VERIFICAR + 'Se guardó, pero no pude comprobarlo porque no se pudo descifrar' + (f' ({err})' if err else '') + '. Abrila de nuevo y confirmá que quedó bien.'
        if out.rstrip('\n') != texto.rstrip('\n'):
            return False, 'Se guardó pero la verificación falló (lo releído no coincide). Revisá la entrada antes de cerrar.' + (' ' + err if err else '')
        return True, ''

    def mover(self, origen, destino):
        if not (self.existe(origen) or self.es_carpeta(origen)):
            return False, 'Lo que querés mover ya no existe. Recargá la lista.'
        if self.existe(destino) or self.es_carpeta(destino):
            return False, 'Ya hay algo con el nombre de destino.'
        rc, _, err = self.pass_(['mv', origen, destino])
        if rc != 0:
            return False, 'No se pudo mover: ' + (err or 'error de pass.')
        if self.existe(origen) or self.es_carpeta(origen):
            return False, 'pass dijo que sí, pero el origen sigue ahí. Recargá y revisá.'
        if not (self.existe(destino) or self.es_carpeta(destino)):
            return False, 'pass dijo que sí, pero no veo el destino. Recargá y revisá.'
        return True, ''

    def crear_carpeta(self, ruta):
        ruta = ruta.strip().strip('/')
        if not ruta or '..' in ruta.split('/') or any(p.startswith('.') or not p.strip() for p in ruta.split('/')):
            return False, 'Nombre de carpeta no válido.'
        if self.existe(ruta) or self.es_carpeta(ruta):
            return False, 'Ya existe algo con ese nombre.'
        try:
            (self.root / ruta).mkdir(parents=True)
        except OSError as e:
            return False, f'No se pudo crear la carpeta: {e}'
        return (True, '') if self.es_carpeta(ruta) else (False, 'No se pudo comprobar que la carpeta quedó creada.')

    def borrar(self, ruta):
        carpeta = self.es_carpeta(ruta)
        if not (carpeta or self.existe(ruta)):
            return False, 'Ya no existe. Recargá la lista.'
        rc, _, err = self.pass_(['rm', '-r', '-f', ruta] if carpeta else ['rm', '-f', ruta])
        if rc != 0:
            return False, 'No se pudo borrar: ' + (err or 'error de pass.')
        if self.existe(ruta) or self.es_carpeta(ruta):
            return False, 'pass dijo que sí, pero sigue ahí. Recargá y revisá.'
        return True, ''

    def contar(self, ruta=''):
        return sum(1 for p, c in self.arbol() if not c and (not ruta or p == ruta or p.startswith(ruta + '/')))

    def sincronizar(self):
        if not self.hay_git():
            return False, 'Este almacén no usa git: no hay nada para sincronizar.'
        if not self.hay_remoto():
            return False, 'Este almacén no tiene un repositorio remoto configurado.'
        rc, out = self.git(['pull', '--rebase'])
        if rc != 0:
            self.git(['rebase', '--abort'])
            return False, 'No se pudo traer lo nuevo (queda todo como estaba):\n' + out[-600:]
        rc2, out2 = self.git(['push'])
        if rc2 != 0:
            return False, 'Se trajo lo nuevo, pero no se pudo subir:\n' + out2[-600:]
        return True, 'Sincronizado.'

    # --- copia de seguridad y restauración ---
    def copia_seguridad(self, destino):
        """Comprime TODO el almacén (entradas cifradas, .gpg-id y el historial git) en un .tar.gz y verifica."""
        destino = Path(destino)
        if not self.root.is_dir():
            return False, 'No existe el almacén.'
        try:
            with tarfile.open(destino, 'w:gz') as t:
                t.add(self.root, arcname='password-store')
            os.chmod(destino, 0o600)
            with tarfile.open(destino, 'r:gz') as t:
                n = sum(1 for m in t.getmembers() if m.isfile() and m.name.endswith('.gpg'))
        except Exception as e:
            return False, f'No se pudo crear la copia: {e}'
        if n != self.contar():
            return False, f'La copia se creó pero no coincide (tiene {n} entradas y el almacén {self.contar()}). Probá de nuevo.'
        return True, f'Copia lista: {n} entradas en {destino}'

    @staticmethod
    def revisar_copia(origen):
        """Valida el archivo SIN extraerlo. Devuelve (ok, mensaje, carpeta_superior, cantidad_de_entradas)."""
        try:
            with tarfile.open(origen, 'r:*') as t:
                miembros = t.getmembers()
        except Exception as e:
            return False, f'No puedo leer ese archivo como copia: {e}', None, 0
        if not miembros:
            return False, 'El archivo está vacío.', None, 0
        tops = set()
        n = 0; gpgid = False
        for m in miembros:
            partes = Path(m.name).parts
            if m.name.startswith('/') or '..' in partes or not partes:
                return False, 'El archivo tiene rutas peligrosas; no lo restauro.', None, 0
            if not (m.isfile() or m.isdir()):
                return False, 'El archivo tiene elementos raros (enlaces o dispositivos); no lo restauro.', None, 0
            tops.add(partes[0])
            if m.isfile() and m.name.endswith('.gpg'): n += 1
            if m.isfile() and partes[-1] == '.gpg-id': gpgid = True
        if len(tops) != 1:
            return False, 'No parece una copia de Claves (debe tener una sola carpeta principal).', None, 0
        if n == 0 or not gpgid:
            return False, 'No parece un almacén de pass (no tiene entradas .gpg o falta .gpg-id).', None, 0
        return True, '', tops.pop(), n

    def restaurar(self, origen):
        """Reemplaza el almacén por el de la copia. El actual NO se borra: queda al lado con la fecha."""
        ok, msg, top, n = self.revisar_copia(origen)
        if not ok:
            return False, msg
        padre = self.root.parent
        tmp = Path(tempfile.mkdtemp(prefix='.claves_restaurando_', dir=padre))
        try:
            with tarfile.open(origen, 'r:*') as t:
                t.extractall(tmp)
            nuevo = tmp / top
            if not nuevo.is_dir():
                return False, 'La copia no se pudo extraer bien.'
            previo = None
            if self.root.exists():
                previo = padre / f'{self.root.name}.antes_de_restaurar_{time.strftime("%Y%m%d_%H%M%S")}'
                self.root.rename(previo)
            try:
                nuevo.rename(self.root)
            except Exception as e:
                if previo: previo.rename(self.root)
                return False, f'No se pudo poner la copia en su lugar (se dejó todo como estaba): {e}'
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        extra = f'\nLo que había antes quedó guardado en:\n{previo}' if previo else ''
        return True, f'Restaurado: {self.contar()} entradas.{extra}'

    def versiones(self):
        def v(cmd):
            try: return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip().splitlines()[0]
            except Exception: return 'no encontrado'
        rc, out, _ = self.pass_(['version'])
        pv = next((l.replace('=', '').strip() for l in out.splitlines() if 'v1' in l or 'v2' in l), 'pass') if rc == 0 else 'no encontrado'
        return {'pass': pv, 'gpg': v(['gpg', '--version']), 'git': v(['git', '--version'])}


GEN_ORIGINAL = {'longitud': 20, 'may': True, 'min': True, 'num': True, 'esp': True,
                'min_may': 1, 'min_min': 1, 'min_num': 1, 'min_esp': 2,
                'especiales': '-_.,:;!?+=@#%$&*', 'sin_ambiguos': False}
AMBIGUOS = set('O0oIl1|`\'"')

def leer_generador():
    import json
    try:
        d = json.loads((dir_config() / 'generador.json').read_text(encoding='utf8'))
        return {**GEN_ORIGINAL, **{k: d[k] for k in d if k in GEN_ORIGINAL}}
    except (OSError, ValueError):
        return dict(GEN_ORIGINAL)

OPC_ORIGINAL = {'clip_segundos': CLIP_SEGUNDOS, 'ocultar_segundos': 0, 'compacto': 0}   # ocultar: 0 = nunca · compacto: 0 = automático (según la pantalla), 1 = siempre, 2 = nunca
OPC_LIMITES = {'clip_segundos': (CLIP_MIN, CLIP_MAX), 'ocultar_segundos': (0, OCULTAR_MAX), 'compacto': (0, 2)}

def leer_opciones():
    import json
    try:
        d = json.loads((dir_config() / 'opciones.json').read_text(encoding='utf8'))
        if not isinstance(d, dict): d = {}
    except (OSError, ValueError):
        d = {}
    r = {}
    for k, v0 in OPC_ORIGINAL.items():
        try: n = int(d.get(k, v0))
        except (ValueError, TypeError): n = v0
        lo, hi = OPC_LIMITES[k]; r[k] = max(lo, min(hi, n))
    return r

def guardar_opciones(op):
    import json
    d = dir_config(); d.mkdir(parents=True, exist_ok=True)
    (d / 'opciones.json').write_text(json.dumps({k: int(op.get(k, OPC_ORIGINAL[k])) for k in OPC_ORIGINAL}, indent=1), encoding='utf8')

# ───────────────────────── cuaderno impreso (PDF) ─────────────────────────
PAPELES = {'A5': (419.5, 595.3), 'A4': (595.3, 841.9)}   # puntos (1 pt = 1/72 pulgada)

def generar_cuaderno(entradas, destino, papel='A5', titulo='Cuaderno de claves', origen='', notas=True, fecha=None, compacto=False, portada=True, indice=True):
    """Arma un PDF para imprimir con las entradas [(ruta, texto)]. Letra monoespaciada y grande, la primera línea (la clave) en negrita,
    índice con página, fecha en cada hoja y un renglón libre por entrada. Solo usa cairo (ya viene con GTK). Devuelve la cantidad de páginas."""
    import cairo, textwrap, datetime
    fecha = fecha or datetime.date.today().strftime('%d/%m/%Y')
    W, H = PAPELES[papel]
    if compacto: M = 22.0 if papel == 'A5' else 32.0; TAM = 6.6 if papel == 'A5' else 7.6; LH = TAM * 1.2
    else: M = 34.0 if papel == 'A5' else 50.0; TAM = 9.6 if papel == 'A5' else 11.0; LH = TAM * 1.38
    sup = cairo.PDFSurface(str(destino), W, H); ctx = cairo.Context(sup)
    sup.set_metadata(cairo.PDFMetadata.TITLE, titulo)
    def fuente(neg=False, tam=TAM):
        ctx.select_font_face('DejaVu Sans Mono', cairo.FontSlant.NORMAL, cairo.FontWeight.BOLD if neg else cairo.FontWeight.NORMAL); ctx.set_font_size(tam)
    fuente(); cw = ctx.text_extents('M').x_advance
    ncol = 2 if compacto else 1; hueco = 14.0
    ancho_col = (W - 2 * M - hueco * (ncol - 1)) / ncol
    cols = max(20, int(ancho_col / cw))
    arriba = M + 16; abajo = H - M - 10
    por_pagina = int((abajo - arriba) / LH)
    def envolver(t, ancho):
        out = []
        for l in t.expandtabs(4).splitlines() or ['']:
            out += textwrap.wrap(l, ancho, replace_whitespace=False, drop_whitespace=False, break_long_words=True, subsequent_indent='  ') or ['']
        return out
    # 1) bloques: cada entrada = lista de (texto, estilo)
    bloques = []
    for ruta, texto in sorted(entradas, key=lambda e: e[0].lower()):
        lineas = [(l, 'neg' if i == 0 else 'n') for i, l in enumerate(envolver(texto.rstrip('\n'), cols))]
        cab = envolver(ruta, cols - 2)
        bl = [('▌ ' + cab[0], 'tit')] + [('  ' + c, 'tit') for c in cab[1:]] + lineas
        if notas: bl.append(('Notas: ' + '_' * (cols - 7), 'nota'))
        bloques.append((ruta, bl))
    # 2) paginar el cuerpo (una entrada no se corta si cabe en una página)
    paginas = []; actual = []; libre = por_pagina; pag_de = {}
    def nueva_pagina():
        nonlocal actual, libre
        paginas.append(actual); actual = []; libre = por_pagina
    for ruta, bl in bloques:
        alto = len(bl) + (0 if compacto else 1)
        if alto > libre and alto <= por_pagina and actual: nueva_pagina()
        pag_de[ruta] = len(paginas)   # 0-based dentro del cuerpo
        for i, l in enumerate(bl):
            if libre < 1 + (2 if i == 0 else 0): nueva_pagina()
            actual.append(l); libre -= 1
        if libre >= 1 and not compacto: actual.append(('', 'n')); libre -= 1
    if actual or not paginas: paginas.append(actual)
    # en compacto cada «página» lógica es una columna: dos columnas por hoja
    n_hojas = -(-len(paginas) // ncol)
    hoja_de = lambda u: u // ncol
    # 3) índice (ruta ...... página) a la altura de las páginas que ocupe
    ind = []
    for ruta, _ in bloques:
        for j, c in enumerate(envolver(ruta, cols - 5)): ind.append((c, ruta if j == 0 else None))
    n_ind = max(1, -(-(len(ind) + 3) // (por_pagina * ncol))) if indice else 0; n_por = 1 if portada else 0; total = n_por + n_ind + n_hojas
    nro = [0]
    def marco(izq, centro=''):
        nro[0] += 1
        fuente(False, 7.5); ctx.set_source_rgb(.35, .35, .35)
        ctx.move_to(M, M); ctx.show_text(izq)
        d = f'Pág. {nro[0]} de {total}'; ctx.move_to(W - M - ctx.text_extents(d).x_advance, M); ctx.show_text(d)
        ctx.set_line_width(.5); ctx.move_to(M, M + 5); ctx.line_to(W - M, M + 5); ctx.stroke()
        pie = f'Impreso el {fecha} · Claves {VERSION} · {len(entradas)} entradas · {origen}'.strip(' ·')
        ctx.move_to(M, H - M + 4); ctx.show_text(pie[:cols + 12])
        ctx.set_source_rgb(0, 0, 0)
    # portada
    if portada:
        fuente(True, 24 if papel == 'A5' else 30); ctx.move_to(M, H * .30); ctx.show_text(titulo)
        fuente(False, 12); y = H * .30 + 34
        for t in (f'Impreso el {fecha}', f'{len(entradas)} entradas · {origen}', '', 'CONTIENE CLAVES EN CLARO:', 'guardalo en un lugar seguro (bajo llave) y',
                  'destruilo (trituradora) cuando lo reemplaces.', '', 'Lo cambiado después de esta fecha no está acá.',
                  'Cada entrada tiene un renglón de «Notas».'):
            fuente(t.startswith('CONTIENE'), 12); ctx.move_to(M, y); ctx.show_text(t); y += 18
        fuente(False, 8); ctx.set_source_rgb(.35, .35, .35); ctx.move_to(M, H - M + 4); ctx.show_text(f'Claves {VERSION} — github.com/camammoli/claves-app'); ctx.set_source_rgb(0, 0, 0)
        nro[0] = 1; sup.show_page()
    # índice
    cap = por_pagina * ncol
    for k in range(n_ind):
        marco(f'{titulo} — índice')
        for j, (c, ruta) in enumerate(ind[k * cap:(k + 1) * cap]):
            x0 = M + (j // por_pagina) * (ancho_col + hueco); y = arriba + LH * (1 + j % por_pagina)
            fuente(); ctx.move_to(x0, y); ctx.show_text(c)
            if ruta is not None:
                pg = str(n_por + n_ind + hoja_de(pag_de[ruta]) + 1)
                ctx.move_to(x0 + ancho_col - ctx.text_extents(pg).x_advance, y); ctx.show_text(pg)
        sup.show_page()
    # cuerpo
    for h in range(n_hojas):
        marco(titulo)
        for ci, pg in enumerate(paginas[h * ncol:(h + 1) * ncol]):
            x0 = M + ci * (ancho_col + hueco); y = arriba + LH
            for t, est in pg:
                if est == 'tit':
                    ctx.set_source_rgb(.9, .9, .9); ctx.rectangle(x0 - 3, y - LH + 3, ancho_col + 6, LH - .5); ctx.fill(); ctx.set_source_rgb(0, 0, 0); fuente(True)
                elif est == 'neg': fuente(True)
                elif est == 'nota': fuente(False); ctx.set_source_rgb(.45, .45, .45)
                else: fuente()
                ctx.move_to(x0, y); ctx.show_text(t); ctx.set_source_rgb(0, 0, 0); y += LH
        sup.show_page()
    sup.finish()
    return total


def leer_ultimo_cuaderno():
    import json
    try: return json.loads((dir_config() / 'cuaderno.json').read_text(encoding='utf8')).get('fecha')
    except (OSError, ValueError, AttributeError): return None

def guardar_ultimo_cuaderno(fecha_iso):
    import json
    d = dir_config(); d.mkdir(parents=True, exist_ok=True)
    (d / 'cuaderno.json').write_text(json.dumps({'fecha': fecha_iso}), encoding='utf8')


def leer_clip_segundos(): return leer_opciones()['clip_segundos']
def guardar_clip_segundos(n): guardar_opciones({**leer_opciones(), 'clip_segundos': n})

def linea_de(texto, n):
    # línea n (0 = clave, 1 = usuario) sin espacios ni saltos sobrantes; '' si no existe
    l = texto.split('\n')
    return l[n].strip() if n < len(l) else ''

def guardar_generador(cfg):
    import json
    d = dir_config(); d.mkdir(parents=True, exist_ok=True)
    (d / 'generador.json').write_text(json.dumps({k: cfg[k] for k in GEN_ORIGINAL}, ensure_ascii=False, indent=1), encoding='utf8')

def _clases(cfg):
    clases = []
    if cfg['may']: clases.append((string.ascii_uppercase, int(cfg['min_may'])))
    if cfg['min']: clases.append((string.ascii_lowercase, int(cfg['min_min'])))
    if cfg['num']: clases.append((string.digits, int(cfg['min_num'])))
    if cfg['esp']: clases.append((''.join(dict.fromkeys(cfg['especiales'])), int(cfg['min_esp'])))
    return [(''.join(c for c in alf if not (cfg['sin_ambiguos'] and c in AMBIGUOS)), m) for alf, m in clases]

def fortaleza_bits(cfg):
    """Entropía aproximada (bits) de una clave generada con cfg: longitud × log2(caracteres posibles)."""
    import math
    cfg = {**GEN_ORIGINAL, **(cfg or {})}
    pool = len(set(''.join(alf for alf, _ in _clases(cfg))))
    return int(cfg['longitud']) * math.log2(pool) if pool > 1 else 0.0

def etiqueta_fortaleza(bits):
    for tope, txt in ((40, 'muy débil'), (60, 'débil'), (80, 'aceptable'), (100, 'fuerte')):
        if bits < tope: return txt
    return 'muy fuerte'

INTENTOS_POR_SEGUNDO = 1e10   # atacante con varias placas de video contra un hash rápido: caso exigente a propósito

def tiempo_estimado(bits, por_segundo=INTENTOS_POR_SEGUNDO):
    """Texto con el tiempo MEDIO (la mitad del espacio) para encontrar la clave probando todas las combinaciones."""
    if bits <= 0: return 'al instante'
    seg = 2.0 ** (bits - 1) / por_segundo
    if seg < 1: return 'menos de un segundo'
    for lim, un, pl in ((60, 'segundo', 'segundos'), (3600, 'minuto', 'minutos'), (86400, 'hora', 'horas'), (86400 * 30, 'día', 'días'), (86400 * 365, 'mes', 'meses')):
        if seg < lim:
            div = {'segundo': 1, 'minuto': 60, 'hora': 3600, 'día': 86400, 'mes': 86400 * 30}[un]
            n = max(1, round(seg / div)); return f'{n} {un if n == 1 else pl}'
    anios = seg / (86400 * 365)
    if anios < 1000: return f'{round(anios):,} años'.replace(',', '.')
    if anios < 1e6: return f'{round(anios / 1000):,} mil años'.replace(',', '.')
    if anios < 1e9: return f'{round(anios / 1e6):,} millones de años'.replace(',', '.')
    if anios < 1e12: return f'{round(anios / 1e9):,} mil millones de años'.replace(',', '.')
    return 'muchísimo más que la edad del universo (13.800 millones de años)'

def generar_clave(cfg=None):
    """Genera una clave según cfg (ver GEN_ORIGINAL). Cada clase activada aporta al menos su mínimo; el resto sale de todas las activadas.
    Lanza ValueError si la configuración es imposible."""
    cfg = {**GEN_ORIGINAL, **(cfg or {})}
    n = int(cfg['longitud'])
    clases = _clases(cfg)
    if not clases or any(not alf for alf, _ in clases):
        raise ValueError('Elegí al menos un tipo de caracteres (y que cada tipo tenga caracteres disponibles).')
    if not 4 <= n <= 256: raise ValueError('La longitud tiene que estar entre 4 y 256.')
    if sum(m for _, m in clases) > n: raise ValueError('La suma de mínimos es mayor que la longitud.')
    rnd = secrets.SystemRandom()
    todos = ''.join(alf for alf, _ in clases)
    res = [secrets.choice(alf) for alf, m in clases for _ in range(m)]
    res += [secrets.choice(todos) for _ in range(n - len(res))]
    rnd.shuffle(res)
    return ''.join(res)


AYUDA = """
# Claves — ayuda

Claves es una ventana para usar tu almacén de claves de `pass` sin escribir comandos. Todo lo que hace lo hace el programa `pass` (cifrado con GPG) y `git`; Claves no guarda claves en ningún otro lugar ni tiene cifrado propio. Tecla F1 = esta ayuda.

## Qué es y qué incluye
- **Qué es:** una ventana simple para el almacén de `pass`. Nació porque QtPass no refrescaba al mover carpetas (editaba entradas fantasma o no guardaba). Claves lee siempre el disco, verifica cada guardado y no pisa cambios ajenos.
- **Qué incluye hoy:** ver/copiar clave y usuario, crear/editar/mover/borrar, carpetas nuevas, generador con medidor de fortaleza, formato sugerido, copia de seguridad y restaurar, sincronizar con git, ocultar datos por inactividad, y el **cuaderno impreso**.
- **Qué NO es:** no tiene criptografía propia (todo lo hace `pass`, GPG y git) y no guarda claves en ningún otro lado.
- **Proyecto abierto (MIT):** https://github.com/camammoli/claves-app — ahí están el código, las versiones, el historial de cambios y donde se avisan errores o ideas. También hay un botón «Ver en GitHub» abajo, en esta ventana.

## Por qué existe el cuaderno impreso
- Un almacén cifrado es seguro, pero depende de tres cosas a la vez: la llave GPG, su frase y que el disco (o el repositorio) siga existiendo. Si falla una sola, **todas las claves se pierden juntas**.
- Una copia en papel no depende de nada de eso: no necesita energía, ni programa, ni llave. Se lee con los ojos.
- Pasó en la vida real: en esta familia, el cuaderno impreso permitió **recuperar un montón de claves que se daban por perdidas**; sin él casi no habría quedado ninguna, y muchas se recuperaron copiándolas a mano desde el papel.
- Cubre lo que no cubre la copia de seguridad digital: disco roto, llave o frase perdida, compu robada, ransomware, olvido o fallecimiento (alguien de confianza puede leerlo y usarlo).
- El precio: el papel tiene las claves en claro. Por eso: guardarlo bajo llave (caja fuerte, cajón con llave), no dejarlo a la vista, y destruirlo (trituradora) cuando lo reemplaces por uno nuevo.
- Mantenerlo al día: reimprimirlo cada tres meses (la ventana del cuaderno te avisa cuando pasaron más de 90 días) y siempre después de cambios importantes.

## Empezar
- A la izquierda está la lista de carpetas y entradas. Un clic en una entrada muestra su contenido a la derecha (si tu llave GPG necesita la frase, aparece la ventana para escribirla).
- La primera línea de cada entrada es la clave; el resto es libre (usuario, fecha, comentarios, direcciones, etc.).
- El cuadro «Buscar» filtra por nombre de entrada, no por el contenido (el contenido está cifrado y solo se lee entrada por entrada).
- Abajo a la izquierda se ve cuántas entradas tiene el almacén.
- La lista siempre se lee del disco: al abrir, al volver a la ventana, y después de cada acción. Si cambiaste algo desde otro programa o desde otra computadora, aparece solo (o tocá «Recargar»).

## Ver y copiar una clave
- **Copiar clave**: copia solo la primera línea al portapapeles.
- **Copiar usuario**: copia solo la segunda línea (el usuario).
- Lo copiado se borra solo del portapapeles pasados unos segundos (si no copiaste otra cosa mientras tanto). El tiempo se elige en **Configuración** (de 5 a 600 segundos, 45 de fábrica).

## Configuración
El botón **Configuración** (arriba) tiene dos opciones, que se recuerdan para la próxima vez:
- **Borrar lo copiado a los … segundos**: cuánto tiempo queda la clave o el usuario en el portapapeles.
- **Ocultar los datos tras … segundos sin actividad**: si abrís Claves y la dejás sola ese tiempo sin tocar el teclado ni el mouse, deja de mostrar el contenido de la entrada (la lista de nombres sigue a la vista). Para volver a verlo, tocá **Mostrar**. **0** = desactivado (de fábrica). No se oculta mientras estás editando o creando una entrada, para no perder lo que escribiste.
- **Mostrar**: vuelve a leer la entrada. Sirve cuando un clic no pudo descifrar (por ejemplo, si cancelaste la ventana de la frase).
- Si te equivocás con la frase de GPG, la ventana de la frase la pide de nuevo unas pocas veces y después Claves muestra el aviso «No se pudo leer». No insiste: tocá «Mostrar» cuando quieras reintentar.

## Editar una entrada
- **Editar** habilita el texto. Mientras editás (o creás una entrada nueva) solo están disponibles cuatro botones: **Generar clave**, **Insertar formato**, **Guardar** (**Crear** en una entrada nueva) y **Cancelar**. Los botones generales de arriba (Nueva, Recargar, Sincronizar, Copia de seguridad, Restaurar, Formato, Ayuda y Acerca de) quedan deshabilitados hasta que termines; F1 tampoco abre la ayuda.
- **Generar clave** abre el generador y pone la clave elegida como primera línea (reemplaza la que había).
- **Insertar formato** agrega la plantilla (ver «Formato») al final del texto, sin preguntar, y deja el cursor al principio de lo agregado; si el texto está vacío, la pone entera.
- **Guardar** cifra, escribe y vuelve a leer la entrada para comprobar que quedó igual. Si la entrada cambió en el disco mientras la editabas (otra ventana, otra computadora, sincronización) o ya no existe, **no guarda** para no pisar nada; tu texto sigue en pantalla para que lo copies.
- Si tardaste mucho y venció la sesión de GPG: guardar funciona igual (cifrar no pide frase); para comprobar, GPG puede pedirte la frase otra vez. Si la cancelás, el texto igual quedó guardado y Claves te avisa que no pudo comprobarlo; abrila de nuevo y confirmá.
- **Cancelar** descarta los cambios. Si elegís otra entrada en la lista mientras editás, te pregunta si querés descartar.

## Crear una entrada (botón Nueva)
- Es un formulario que bloquea el resto de la ventana hasta que lo cerrás.
- **Carpeta**: arranca en la carpeta de lo que tenías elegido (si era una entrada, su carpeta). Podés elegir otra de la lista, o la raíz.
- **Nombre**: el de la entrada. Podés escribir subcarpetas, por ejemplo «Banco/Galicia».
- Debajo siempre dice «Se va a crear en: …» con la ruta completa. Si no hay carpeta, te pregunta antes de crearla suelta en la raíz.
- El texto parte del **Formato** (ver más abajo). Si dejás la primera línea sin cambiar, te avisa antes de guardar.
- **Generar clave…** abre el generador y reemplaza la primera línea.
- Mientras creás una entrada, el resto de la ventana está bloqueado; lo mismo al editar: primero terminá (Guardar/Crear) o cancelá.
- El formulario tiene **Generar clave**, **Insertar formato** (agrega la plantilla al final), **Cancelar** y **Crear**.

## Cuaderno impreso (botón Cuaderno)
**Cómo usarlo, paso a paso**
1. Tocá **Cuaderno** (arriba a la derecha).
2. Marcá lo que querés en el **árbol** de carpetas y entradas: marcar una carpeta marca todo lo que tiene adentro, y podés destildar entradas sueltas o subcarpetas enteras, a cualquier profundidad (una carpeta con solo algunas marcadas aparece a medias). Hay **Marcar todas**, **Desmarcar todas**, **Expandir todo**, **Contraer todo**, un buscador y un contador de entradas marcadas. Si es un cuaderno personal, elegí solo las tuyas; si es para la familia, la carpeta compartida.
3. Elegí el **papel**: A5 (tipo cuaderno) o A4. Marcá **Formato compacto** si querés ahorrar hojas (letra chica, dos columnas). Decidí si querés **Portada**, **Índice** y el renglón de **Notas**.
4. Tocá **Armar PDF**. Si GPG pide la frase, escribila. Esperá a que termine de leer.
5. En «Cuaderno listo»: **Abrir para imprimir** (se abre en el visor de PDF; imprimí desde ahí, incluso varias páginas por hoja) o **Guardar PDF…** (para imprimirlo desde otra computadora).
6. Guardá el papel bajo llave. Si guardaste el PDF, borralo y vaciá la papelera cuando termines.

**Detalles**
- Arma un **PDF para imprimir** con tus claves, pensado como respaldo en papel que no depende de GPG, del disco ni de ningún programa.
- Elegís qué incluir en un árbol con casillas (todo por defecto, hasta el nivel de entradas sueltas), el papel (**A5** para cuaderno o **A4**) y si querés el renglón «Notas» en cada entrada.
- Tiene portada y **índice con número de página** (los dos se pueden quitar con sus casillas), fecha y versión al pie de cada hoja, letra monoespaciada grande que distingue 0/O y 1/l/I, la clave (primera línea) en negrita y un renglón para anotar cambios a mano.
- Lee las entradas con GPG (si pide la frase, escribila). El PDF se arma en **memoria** (`/dev/shm`, permisos solo tuyos) y se borra solo al cerrar Claves.
- **Formato compacto**: letra más chica, dos columnas por hoja y entradas pegadas (sin renglón de notas por defecto). Con 271 entradas, el cuaderno A5 pasa de unas 55 páginas a 13. Después podés imprimirlo varias páginas por hoja.
- **Marcar todas / Desmarcar todas**, **Expandir / Contraer todo** y un buscador para elegir rápido, con el conteo de entradas marcadas.
- **Guardar PDF…** lo copia donde elijas (con permisos solo para vos). **Abrir para imprimir** lo muestra en el visor de PDF.
- Cuidado: el papel (y el PDF) tienen las claves en claro. Guardalo bajo llave, destruilo cuando lo reemplaces y, si guardaste el PDF, borralo y vaciá la papelera. Si la impresora es de red, el texto viaja sin cifrar.
- La ventana te dice cuándo fue el último cuaderno y te avisa si pasaron más de 90 días: conviene reimprimirlo cada tres meses.
- Las entradas que no se puedan leer se listan al final; no entran al cuaderno.

## Crear una carpeta (botón Nueva carpeta)
- Está arriba, al lado de **Nueva**. Abre un formulario con **Dentro de** (la carpeta donde va a colgar) y **Nombre**.
- **Dentro de** arranca en la carpeta que tengas elegida; si tenías una entrada elegida, en la carpeta de esa entrada; si no había nada elegido, en la raíz. Podés elegir otra de la lista o la raíz.
- El nombre puede llevar subcarpetas, por ejemplo «Bancos/Galicia».
- Debajo siempre dice «Se va a crear en: …» con la ruta completa.
- Al crearla queda elegida en la lista. (Una carpeta vacía existe en tu disco, pero git la registra recién cuando tiene alguna entrada adentro.)

## Generador de claves
- **Longitud total**: de 4 a 256 caracteres.
- **Mayúsculas, minúsculas, números, especiales**: tildá los tipos que querés y, para cada uno, el **mínimo** de caracteres de ese tipo. El resto se completa al azar con los tipos activados.
- **Especiales permitidos**: la lista de símbolos que puede usar (editable). Algunos sitios no aceptan ciertos símbolos: sacalos de acá.
- **Evitar caracteres que se confunden**: quita O, 0, o, I, l, 1, |, comillas. Útil si vas a leer o tipear la clave a mano.
- **Otra**: genera otra clave con los mismos parámetros. También se genera una nueva sola cada vez que cambiás algo.
- **Generar** usa exactamente la clave que ves en la vista previa. **Valores originales** restablece la configuración. Tu última configuración se recuerda.
- Si la configuración es imposible (por ejemplo, mínimos que suman más que la longitud) lo avisa en rojo.
- Se usa un generador aleatorio seguro del sistema (módulo `secrets` de Python).

## Medidor de fortaleza
- **Entropía (bits)**: mide cuántas combinaciones posibles tiene una clave generada al azar: longitud × log2(cantidad de caracteres posibles). Cada bit de más duplica el trabajo de quien intente adivinarla. 40 bits ≈ 1,1 billones de combinaciones.
- La barra y la palabra: menos de 40 bits muy débil · 40–60 débil · 60–80 aceptable · 80–100 fuerte · más de 100 muy fuerte.
- **Tiempo medio de fuerza bruta**: lo que tardaría en promedio (la mitad de las combinaciones) alguien que prueba todas, suponiendo 10.000 millones de intentos por segundo. Es una cuenta de aritmética, no hay ninguna computadora probando nada.
- Ese supuesto es muy exigente (equivale a una placa de video potente contra un sitio con protección débil). Contra sitios con buena protección, o contra tu propio almacén (cuya frase GPG se procesa con muchas repeticiones), harían falta muchísimos más años.
- Solo vale para claves generadas al azar. Una clave inventada por una persona («Galicia2024!») es mucho más débil de lo que cuentan sus caracteres. Por eso conviene usar el generador.

## Mover / renombrar
- Elegí una entrada o carpeta y tocá **Mover / renombrar**.
- **Nombre**: cambialo para renombrar (sin «/»).
- **Carpeta de destino**: elegila en el árbol (arranca en la carpeta actual). Al mover una carpeta no se ofrecen ella misma ni sus subcarpetas.
- **Crear carpeta…**: crea una carpeta nueva dentro de la que tengas elegida y la deja seleccionada. (Una carpeta vacía existe en tu disco, pero git la registra recién cuando tiene alguna entrada adentro.)
- «Quedará en: …» muestra el resultado final. Si ya existe algo con ese nombre en el destino, no mueve.
- Mover una carpeta con `pass mv` vuelve a cifrar las entradas para la llave de la carpeta de destino (por ejemplo, si una carpeta compartida usa otra llave). Después comprueba que el origen desapareció y el destino existe.

## Borrar
- **Borrar** pide confirmación e indica cuántas entradas se pierden si es una carpeta. Solo se recupera desde una copia de seguridad o desde el historial de git del almacén.

## Formato (plantilla)
- El botón **Formato** edita el texto que se sugiere al crear una entrada (por defecto: clave / password, usuario, # fecha, # comentarios). Cada persona tiene el suyo.
- **Volver al original** restablece la plantilla de fábrica. No puede quedar vacía.
- Se guarda en ~/.config/claves/plantilla.txt.

## Copia de seguridad y Restaurar
- **Copia de seguridad** pregunta dónde guardar y crea un archivo .tar.gz con todo el almacén (entradas cifradas, .gpg-id e historial git). Después lo abre y verifica que tenga las mismas entradas.
- La copia sigue cifrada: sirve solo con tu llave GPG. Aun así, guardala en un lugar seguro (otro disco, pendrive) y no la subas a servicios públicos.
- **Restaurar** pregunta de dónde leer, revisa el archivo (rechaza rutas raras o enlaces peligrosos) y te muestra cuántas entradas tiene la copia contra las que tenés. Tu almacén actual **no se borra**: queda al lado con el nombre «…antes_de_restaurar_fecha», por si querés volver atrás.
- Conviene hacer una copia antes de cambios grandes (mover muchas entradas, restaurar, borrar carpetas).

## Sincronizar
- Solo está disponible si la carpeta del almacén es un repositorio git (`pass git init`) y tiene un remoto configurado; si no, el botón aparece gris (con la razón en el cuadro que sale al pasar el mouse). Hace `git pull --rebase` y `git push`. Si hay un conflicto lo informa y no toca nada más.
- Los cambios hechos con Claves se guardan en el historial de git del almacén (lo hace `pass`).

## Preguntas frecuentes
- **¿Por qué me pide la frase de GPG?** Porque el agente de GPG olvida la frase después de un rato (configurable en gpg-agent). Es de GPG, no de Claves.
- **Dice «esta entrada cambió en el disco…»**: alguien o algo la modificó después de que la abriste. Copiá tu texto, tocá «Recargar», abrila de nuevo y volvé a aplicar tu cambio.
- **No encuentro «Sincronizar» activo**: tu almacén no tiene remoto de git configurado.
- **¿Dónde se guardan mis ajustes?** En ~/.config/claves/ (plantilla.txt y generador.json). No contienen claves.
- **Probar sin riesgo**: `python3 claves.py --store RUTA` usa otro almacén (por ejemplo una copia) en lugar del real.

## Seguridad
- Las claves viven solo en tu almacén de `pass`, cifradas con GPG. Claves las descifra únicamente cuando mirás una entrada.
- El texto descifrado está en pantalla mientras la entrada esté abierta; cerrá la ventana o elegí otra entrada al terminar.
- Sin garantía: hacé una copia de seguridad antes de usarla por primera vez con tu almacén real.

## Hacia dónde va (roadmap)
Ideas anotadas, todavía sin hacer (el orden puede cambiar):
- **Bloqueo por pérdida de foco:** si la ventana pasa un rato sin foco, se bloquea y hay que escribir de nuevo la frase de GPG (con 0 = apagado).
- **Exportar a texto plano** para migrar a otro sistema: por defecto cifrado con otra frase; también CSV (Bitwarden, KeePass, navegador) y texto legible, estos con confirmación y aviso de borrar el archivo después.
- **Recordatorio automático** dentro de la app para reimprimir el cuaderno cada tres meses, e **imprimir directo** desde la app.
- **Respaldo en papel de la llave GPG** (paperkey o código QR): el cuaderno cubre las claves, pero no la llave; sin llave y sin frase, el almacén no se abre.
- **Interfaz en varios idiomas**, empezando por español e inglés.
- **Guías** para preparar GPG y para sincronizar con GitHub (repositorio privado).
- Menú del botón secundario en la lista, arrastrar entradas a una carpeta y mover varias a la vez.
La lista viva está en PENDIENTES.md del proyecto.

## Proyecto, código y contacto
- Código, versiones y errores: https://github.com/camammoli/claves-app
- Licencia MIT: se puede usar, copiar y modificar libremente.
- Idea, pedidos y pruebas: Carlos Mammoli. Programada con ayuda de Claude (Anthropic). Beta tester: Eliana Noelia Gómez.
"""

# ───────────────────────── ventana (GTK3) ─────────────────────────
def main():
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, GLib, Gdk, GdkPixbuf, Pango

    root = os.environ.get('PASSWORD_STORE_DIR') or '~/.password-store'
    if '--store' in sys.argv:
        root = sys.argv[sys.argv.index('--store') + 1]
    store = Store(root)
    if not store.root.is_dir():
        d = Gtk.MessageDialog(text=f'No existe el almacén: {store.root}', message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE)
        d.run(); return 1

    tema = Gtk.IconTheme.get_default()
    def icono(*nombres):
        for n in nombres:
            if tema.has_icon(n): return n
        return 'image-missing'

    def boton(ic, texto, fn, tip=None, solo_icono=False):
        b = Gtk.Button(always_show_image=True)
        caja = Gtk.Box(spacing=6)
        img = Gtk.Image.new_from_icon_name(ic, Gtk.IconSize.BUTTON); img.show()
        caja.pack_start(img, False, False, 0); caja.show()   # el botón lleva no_show_all: sus hijos se muestran acá, si no queda vacío
        b.etq = Gtk.Label(label=texto); b.etq.set_no_show_all(True); b.etq.set_visible(not solo_icono)
        caja.pack_start(b.etq, False, False, 0)
        b.add(caja); b.set_tooltip_text(tip or texto); b.connect('clicked', fn)
        return b

    def en_hilo(trabajo, listo):
        def corre():
            try:
                r = trabajo()
            except Exception as e:  # nunca dejar la ventana colgada
                r = e
            GLib.idle_add(lambda: (listo(r), False)[1])
        threading.Thread(target=corre, daemon=True).start()

    IC = {'carpeta': icono('folder', 'inode-directory'), 'clave': icono('dialog-password', 'emblem-readonly', 'text-x-generic')}

    class Ventana(Gtk.Window):
        def __init__(self):
            super().__init__(title='Claves')
            self.set_default_size(1040, 640)
            try: self.set_icon_from_file(str(AQUI / 'claves.png'))
            except Exception: pass
            self.sel = None            # ruta de la entrada abierta (o None)
            self.modo = 'nada'         # nada | cerrada | viendo | editando
            self.mtime = None
            self.clip_valor = None
            self.debounce = None
            self.cuaderno_pdf = None
            def _limpiar(*_):
                try:
                    if self.cuaderno_pdf: os.remove(self.cuaderno_pdf)
                except OSError: pass
            self.connect('destroy', _limpiar)
            self.connect('destroy', Gtk.main_quit)
            self.connect('notify::is-active', lambda *_: self.recargar() if self.is_active() else None)

            # barra superior con los botones generales
            self.hb = hb = Gtk.HeaderBar(show_close_button=True, title='Claves', subtitle=str(store.root)); self.set_titlebar(hb)
            self.cab = []; self.creando = False; self.sincronizando = False
            def cabeza(b, fin=False): self.cab.append(b); (hb.pack_end if fin else hb.pack_start)(b); return b
            # lo de todos los días: solo ícono (el nombre sale al apoyar el mouse); el resto, en el menú ☰
            cabeza(boton(icono('list-add', 'document-new'), 'Nueva', self.nueva, 'Crear una entrada nueva', True))
            cabeza(boton(icono('folder-new', 'list-add'), 'Nueva carpeta', self.nueva_carpeta, 'Crear una carpeta nueva dentro de la elegida (o en la raíz)', True))
            self.b_sync = boton(icono('emblem-synchronizing', 'network-transmit-receive', 'view-refresh'), 'Sincronizar', self.sincronizar, 'Traer y subir cambios (git)', True)
            cabeza(self.b_sync)
            cabeza(boton(icono('document-print', 'printer'), 'Cuaderno', self.cuaderno, 'Armar un cuaderno de claves en PDF para imprimir', True))
            self.connect('key-press-event', lambda w, ev: (self.ayuda() if not self.bloqueado() else None, True)[1] if ev.keyval == Gdk.KEY_F1 else False)
            mb = Gtk.MenuButton(); mb.add(Gtk.Image.new_from_icon_name('open-menu-symbolic' if tema.has_icon('open-menu-symbolic') else 'view-more-symbolic', Gtk.IconSize.BUTTON))
            mb.set_tooltip_text('Más opciones'); menu = Gtk.Menu()
            for texto, fn in (('Recargar', lambda *_: self.recargar(True)), ('Configuración…', self.configuracion), ('Formato de las entradas nuevas…', self.editar_formato),
                              ('Copia de seguridad…', self.copia), ('Restaurar desde una copia…', self.restaurar), (None, None),
                              ('Ayuda (F1)', self.ayuda), ('Acerca de', self.acerca_de)):
                if texto is None: menu.append(Gtk.SeparatorMenuItem()); continue
                it = Gtk.MenuItem(label=texto); it.connect('activate', fn); menu.append(it)
            menu.show_all(); mb.set_popup(menu); cabeza(mb, True)

            caja = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL); self.add(caja)
            izq = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); self.izq = izq; izq.set_size_request(330, -1)
            izq.set_margin_start(8); izq.set_margin_top(8); izq.set_margin_bottom(8); izq.set_margin_end(4)
            caja.pack_start(izq, False, False, 0)
            self.busca = Gtk.SearchEntry(placeholder_text='Buscar…'); self.busca.connect('search-changed', lambda *_: self.recargar())
            izq.pack_start(self.busca, False, False, 0)
            self.ts = Gtk.TreeStore(str, str, str, bool)   # icono, nombre mostrado, ruta, es_carpeta
            self.tv = Gtk.TreeView(model=self.ts, headers_visible=False)
            col = Gtk.TreeViewColumn('')
            ri = Gtk.CellRendererPixbuf(); rt = Gtk.CellRendererText()
            col.pack_start(ri, False); col.pack_start(rt, True); col.add_attribute(ri, 'icon-name', 0); col.add_attribute(rt, 'text', 1)
            self.tv.append_column(col)
            self.tv.get_selection().connect('changed', self.al_elegir)
            sc = Gtk.ScrolledWindow(); sc.add(self.tv); izq.pack_start(sc, True, True, 0)
            self.contador = Gtk.Label(xalign=0); izq.pack_start(self.contador, False, False, 0)

            der = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            der.set_margin_start(4); der.set_margin_top(8); der.set_margin_bottom(8); der.set_margin_end(8)
            caja.pack_start(der, True, True, 0)
            fila_t = Gtk.Box(spacing=8); der.pack_start(fila_t, False, False, 0)
            self.img_t = Gtk.Image(); fila_t.pack_start(self.img_t, False, False, 0)
            self.titulo = Gtk.Label(xalign=0); self.titulo.set_line_wrap(True); fila_t.pack_start(self.titulo, True, True, 0)
            self.aviso = Gtk.Label(xalign=0); self.aviso.set_line_wrap(True)
            der.pack_start(self.aviso, False, False, 0)
            self.txt = Gtk.TextView(monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR, editable=False)
            sc2 = Gtk.ScrolledWindow(); sc2.add(self.txt); der.pack_start(sc2, True, True, 0)
            bot = Gtk.Box(spacing=6); der.pack_start(bot, False, False, 0)
            self.botones = {}
            for k, ic, t, fn in (('copiar', icono('edit-copy'), 'Clave al portapapeles', self.copiar),
                                 ('copiar_u', icono('avatar-default', 'system-users', 'edit-copy'), 'Usuario al portapapeles', self.copiar_usuario),
                                 ('mostrar', icono('view-reveal-symbolic', 'dialog-password', 'document-properties'), 'Mostrar', self.mostrar),
                                 ('editar', icono('document-edit', 'accessories-text-editor'), 'Editar', self.editar),
                                 ('generar', icono('dialog-password'), 'Generar clave', self.generar_en_edicion),
                                 ('formato_ins', icono('insert-text', 'format-justify-left', 'document-new'), 'Insertar formato', self.insertar_formato),
                                 ('guardar', icono('document-save'), 'Guardar', self.guardar),
                                 ('cancelar', icono('edit-undo', 'window-close'), 'Cancelar', self.cancelar),
                                 ('mover', icono('go-jump', 'folder-move', 'edit-cut'), 'Mover / renombrar', self.mover),
                                 ('borrar', icono('edit-delete'), 'Borrar', self.borrar)):
                b = boton(ic, t, fn, t); b.solo_icono_posible = (k != 'borrar'); b.set_no_show_all(True); bot.pack_start(b, False, False, 0); self.botones[k] = b
            self.opc = leer_opciones(); self.clip_timer = None
            self.aplicar_compacto(inicial=True); self.tips_copiar()
            self.ultima_actividad = time.monotonic()
            Gdk.event_handler_set(self.evento, None)
            GLib.timeout_add_seconds(1, self.vigilar_inactividad)
            self.show_all(); self.estado(); self.recargar()

        # --- utilidades de pantalla ---
        def msg(self, texto, tipo=Gtk.MessageType.INFO):
            d = Gtk.MessageDialog(transient_for=self, text=texto, message_type=tipo, buttons=Gtk.ButtonsType.CLOSE); d.run(); d.destroy()

        def pregunta(self, texto):
            foco = self.get_focus()
            d = Gtk.MessageDialog(transient_for=self, modal=True, text=texto, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO)
            r = d.run(); d.destroy()
            if foco is not None: foco.grab_focus()   # que el foco vuelva a donde estaba, no a cualquier lado
            return r == Gtk.ResponseType.YES

        def pedir_texto(self, titulo, etiqueta, valor=''):
            d = Gtk.Dialog(title=titulo, transient_for=self); d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Aceptar', Gtk.ResponseType.OK)
            e = Gtk.Entry(text=valor, activates_default=True); e.set_size_request(460, -1)
            a = d.get_content_area(); a.set_spacing(6); a.set_border_width(10); a.add(Gtk.Label(label=etiqueta, xalign=0)); a.add(e)
            d.set_default_response(Gtk.ResponseType.OK); d.show_all(); r = d.run(); v = e.get_text().strip().strip('/'); d.destroy()
            return v if r == Gtk.ResponseType.OK and v else None

        def bloqueado(self):
            return self.modo == 'editando' or self.creando

        def refrescar_cabecera(self):
            # al editar o crear, solo valen los botones de edición: los generales quedan deshabilitados
            libre = not self.bloqueado()
            sync_ok = store.hay_remoto() and not self.sincronizando
            for b in self.cab:
                b.set_sensitive(libre and (b is not self.b_sync or sync_ok))
            self.b_sync.set_tooltip_text('Traer y subir cambios (git)' if store.hay_remoto() else
                                         ('Deshabilitado: el almacén no usa git' if not store.hay_git() else 'Deshabilitado: el almacén no tiene repositorio remoto'))

        def estado(self, aviso=''):
            self.aviso.set_markup(f'<span foreground="#a33">{GLib.markup_escape_text(aviso)}</span>' if aviso else '')
            m, hay = self.modo, self.sel is not None
            self.refrescar_cabecera()
            carpeta = hay and store.es_carpeta(self.sel)
            vis = {'copiar': m in ('cerrada', 'viendo') and not carpeta, 'copiar_u': m in ('cerrada', 'viendo') and not carpeta, 'mostrar': m == 'cerrada', 'editar': m == 'viendo',
                   'generar': m == 'editando', 'formato_ins': m == 'editando', 'guardar': m == 'editando', 'cancelar': m == 'editando', 'mover': hay and m != 'editando', 'borrar': hay and m != 'editando'}
            for k, b in self.botones.items():
                b.set_visible(vis[k])
            self.img_t.set_from_icon_name(IC['carpeta'] if carpeta else IC['clave'], Gtk.IconSize.LARGE_TOOLBAR); self.img_t.set_visible(hay)
            self.titulo.set_markup(f'<b>{GLib.markup_escape_text(self.sel)}</b>' + ('   (carpeta)' if carpeta else '') if hay else 'Elegí una entrada de la lista.')

        # --- árbol (siempre desde el disco) ---
        def recargar(self, forzar=False):
            filtro = self.busca.get_text().strip().lower()
            lista = store.arbol()
            firma = (filtro, tuple(lista))
            if not forzar and firma == getattr(self, '_firma', None):
                # nada cambió en el disco: no se reconstruye el árbol (evita rebotes al volver de la ventana de la frase)
                return
            self._firma = firma
            abiertas = set()
            self.tv.map_expanded_rows(lambda tv, path: abiertas.add(self.ts[path][2]))
            sel = self.tv.get_selection(); sel.handler_block_by_func(self.al_elegir)   # reconstruir no es «elegir»: no debe disparar lecturas
            try:
                self._reconstruir(filtro, lista, abiertas)
            finally:
                sel.handler_unblock_by_func(self.al_elegir)

        def _reconstruir(self, filtro, lista, abiertas):
            self.ts.clear()
            nodos = {}
            for ruta, carpeta in lista:
                if filtro and (carpeta or filtro not in ruta.lower()):
                    continue
                padre = nodos.get(ruta.rsplit('/', 1)[0]) if '/' in ruta and not filtro else None
                nombre = ruta if filtro else ruta.rsplit('/', 1)[-1]
                it = self.ts.append(padre, [IC['carpeta'] if carpeta else IC['clave'], nombre, ruta, carpeta])
                if carpeta: nodos[ruta] = it
            if not filtro:
                self.ts.foreach(lambda m, p, i: (self.tv.expand_row(p, False) if m[i][2] in abiertas else None, False)[1])
            else:
                self.tv.expand_all()
            self.contador.set_text(f'{store.contar()} entradas')
            # ¿la entrada abierta sigue existiendo?
            if self.sel and not (store.existe(self.sel) or store.es_carpeta(self.sel)):
                if self.modo == 'editando':
                    self.estado('Ojo: esta entrada ya no existe en el disco (se movió o se borró). Podés copiar tu texto; no se va a poder guardar acá.')
                else:
                    self.sel = None; self.modo = 'nada'; self.txt.get_buffer().set_text(''); self.txt.set_editable(False)
                    self.estado('La entrada que estabas mirando ya no está (se movió o se borró).')
            if self.sel:
                self.re_seleccionar(self.sel)

        def re_seleccionar(self, ruta):
            sel = self.tv.get_selection(); sel.handler_block_by_func(self.al_elegir)
            self.ts.foreach(lambda m, p, i: (self.tv.get_selection().select_path(p) or self.tv.scroll_to_cell(p), True)[1] if m[i][2] == ruta else False)
            sel.handler_unblock_by_func(self.al_elegir)

        def al_elegir(self, sel):
            m, it = sel.get_selected()
            if it is None: return
            if self.modo == 'editando' and not self.pregunta('Estás editando. ¿Descartar los cambios?'):
                self.re_seleccionar(self.sel); return
            ruta = m[it][2]; self.sel = ruta; self.modo = 'nada' if m[it][3] else 'cerrada'
            self.mtime = None; self.txt.set_editable(False)
            self.txt.get_buffer().set_text('' if m[it][3] else 'Leyendo…')
            self.estado()
            if self.debounce: GLib.source_remove(self.debounce); self.debounce = None
            if not m[it][3]:   # con un clic en la entrada ya se muestra (esperando un instante por si se recorre con las flechas)
                def auto():
                    self.debounce = None
                    if self.sel == ruta and self.modo == 'cerrada': self.mostrar()
                    return False
                self.debounce = GLib.timeout_add(250, auto)

        # --- acciones sobre una entrada ---
        def leer(self, alfinal):
            ruta = self.sel
            self.estado('Leyendo… (si hace falta, aparece la ventana de la frase de GPG)')
            def listo(r):
                if ruta != self.sel: return
                if isinstance(r, Exception): self.estado(str(r)); return
                mt, rc, out, err = r
                if rc != 0:
                    self.estado(err or 'No se pudo leer.')
                    self.txt.get_buffer().set_text('No se pudo leer. Tocá «Mostrar» para reintentar.'); return
                self.mtime = mt; self.estado(); alfinal(out)
            en_hilo(lambda: (store.mtime(ruta),) + store.mostrar(ruta), listo)

        def mostrar(self, *_):
            def f(out):
                self.txt.get_buffer().set_text(out); self.modo = 'viendo'; self.estado()
            self.leer(f)

        def editar(self, *_):
            self.modo = 'editando'; self.txt.set_editable(True); self.estado(); self.txt.grab_focus()

        def generar_en_edicion(self, *_):
            k = self.configurar_generador()
            if not k: return
            b = self.txt.get_buffer()
            b.delete(b.get_start_iter(), b.get_iter_at_line(1) if b.get_line_count() > 1 else b.get_end_iter()); b.insert(b.get_start_iter(), k + '\n')
            b.place_cursor(b.get_start_iter()); self.txt.grab_focus()

        def insertar_formato(self, *_):
            self.insertar_plantilla(self.txt)

        def insertar_plantilla(self, tv):
            # sin preguntar: se agrega al final (o reemplaza si el texto estaba vacío) y el cursor queda al principio de lo agregado
            b = tv.get_buffer(); plantilla = leer_plantilla()
            actual = b.get_text(b.get_start_iter(), b.get_end_iter(), True)
            if not actual.strip():
                b.set_text(plantilla); ini = b.get_start_iter()
            else:
                b.place_cursor(b.get_end_iter()); fin = b.get_end_iter()
                b.insert(fin, ('' if actual.endswith('\n') else '\n') + plantilla)
                ini = b.get_iter_at_offset(len(actual) + (0 if actual.endswith('\n') else 1))
            b.place_cursor(ini)
            tv.grab_focus()
            GLib.idle_add(lambda: (tv.scroll_to_iter(b.get_iter_at_mark(b.get_insert()), 0.1, True, 0, 0.1), False)[1])

        def cancelar(self, *_):
            self.modo = 'cerrada'; self.txt.set_editable(False)
            self.txt.get_buffer().set_text('El contenido está oculto. Tocá «Mostrar» (o «Clave al portapapeles»).'); self.estado()

        def guardar(self, *_):
            b = self.txt.get_buffer(); texto = b.get_text(b.get_start_iter(), b.get_end_iter(), True)
            ruta, mt = self.sel, self.mtime
            self.estado('Guardando y verificando…')
            def listo(r):
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, err = r
                if not ok and err.startswith(SIN_VERIFICAR):   # guardado, pero sin releer: se sale de edición y se avisa
                    err = err[len(SIN_VERIFICAR):]
                    self.mtime = store.mtime(ruta); self.modo = 'viendo'; self.txt.set_editable(False); self.estado(); self.recargar()
                    self.msg(err, Gtk.MessageType.WARNING); return
                if not ok: self.estado(err); self.msg(err, Gtk.MessageType.ERROR); return
                self.mtime = store.mtime(ruta); self.modo = 'viendo'; self.txt.set_editable(False); self.estado(); self.recargar()
                self.aviso.set_markup('<span foreground="#273">✔ Guardado y verificado.</span>')
            en_hilo(lambda: store.guardar(ruta, texto, mt), listo)

        def evento(self, ev, _datos):
            # cualquier tecla, clic, movimiento o rueda en cualquier ventana de la app cuenta como actividad
            if ev.type in (Gdk.EventType.KEY_PRESS, Gdk.EventType.BUTTON_PRESS, Gdk.EventType.MOTION_NOTIFY,
                           Gdk.EventType.SCROLL, Gdk.EventType.TOUCH_BEGIN):
                self.ultima_actividad = time.monotonic()
            Gtk.main_do_event(ev)

        def tips_copiar(self):
            seg = self.opc['clip_segundos']
            self.botones['copiar'].set_tooltip_text(f'Copia la clave (primera línea) al portapapeles para pegarla en otro lado. No duplica la entrada. Se borra sola en {seg} s.')
            self.botones['copiar_u'].set_tooltip_text(f'Copia el usuario (segunda línea) al portapapeles para pegarlo en otro lado. No duplica la entrada. Se borra solo en {seg} s.')

        def area_util(self):
            # (x, y, ancho, alto) del espacio de trabajo del monitor, sin paneles. CLAVES_AREA_PRUEBA="x,y,w,h" solo para pruebas.
            falso = os.environ.get('CLAVES_AREA_PRUEBA')
            if falso:
                return tuple(int(n) for n in falso.split(','))
            try:
                disp = Gdk.Display.get_default()
                mon = disp.get_primary_monitor() or disp.get_monitor(0)
                a = mon.get_workarea(); return a.x, a.y, a.width, a.height
            except Exception:
                return 0, 0, 1366, 768

        def asegurar_en_pantalla(self, *_):
            # red de seguridad: que la barra de título (cerrar / maximizar) quede siempre a la vista
            try:
                if self.is_maximized(): return False
                ax, ay, aw, ah = self.area_util(); w, h = self.get_size(); x, y = self.get_position()
                if w > aw or h > ah:
                    w, h = min(w, int(aw * .95)), min(h, int(ah * .92)); self.resize(w, h)
                nx = min(max(x, ax), max(ax, ax + aw - w)); ny = min(max(y, ay), max(ay, ay + ah - h - 40))
                if (nx, ny) != (x, y): self.move(nx, ny)
            except Exception:
                pass
            return False

        def es_compacto(self):
            m = self.opc.get('compacto', 0)
            if m == 1: return True
            if m == 2: return False
            x, y, w, h = self.area_util()   # automático: pantalla chica (sin contar paneles)
            return w < 1280 or h < 720

        def aplicar_compacto(self, inicial=False):
            c = self.es_compacto()
            for b in self.botones.values():
                b.etq.set_visible(not (c and b.solo_icono_posible))
            self.izq.set_size_request(220 if c else 330, -1)
            self.hb.set_subtitle('' if c else str(store.root))
            if inicial:
                ax, ay, aw, ah = self.area_util()
                self.set_default_size(min(820 if c else 1040, int(aw * .9)), min(520 if c else 640, int(ah * .85)))
                if aw < 900 or ah < 600: self.maximize()
                GLib.timeout_add(400, self.asegurar_en_pantalla)

        def vigilar_inactividad(self):
            seg = self.opc['ocultar_segundos']
            if seg and self.modo == 'viendo' and not self.creando and time.monotonic() - self.ultima_actividad >= seg:
                self.txt.get_buffer().set_text('Datos ocultos por inactividad. Tocá «Mostrar» para volver a verlos.')
                self.modo = 'cerrada'; self.mtime = None; self.estado()
            return True

        def configuracion(self, *_):
            d = Gtk.Dialog(title='Configuración', transient_for=self, modal=True)
            d.set_resizable(False); d.set_default_size(520, -1)
            d.add_button('Cancelar', Gtk.ResponseType.CANCEL); d.add_button('Guardar', Gtk.ResponseType.OK)
            g = Gtk.Grid(column_spacing=12, row_spacing=14, margin=18); d.get_content_area().add(g)
            def fila(r, titulo, ayuda, clave):
                t = Gtk.Label(xalign=0); t.set_markup(f'<b>{GLib.markup_escape_text(titulo)}</b>'); g.attach(t, 0, r * 2, 1, 1)
                lo, hi = OPC_LIMITES[clave]
                sp = Gtk.SpinButton.new_with_range(lo, hi, 5); sp.set_value(self.opc[clave]); sp.set_halign(Gtk.Align.END)
                g.attach(sp, 1, r * 2, 1, 1)
                a = Gtk.Label(xalign=0, label=ayuda, wrap=True, max_width_chars=60); a.get_style_context().add_class('dim-label')
                g.attach(a, 0, r * 2 + 1, 2, 1); return sp
            s1 = fila(0, 'Borrar lo copiado a los (segundos)', 'Tiempo que la clave o el usuario copiados quedan en el portapapeles antes de borrarse. De %d a %d.' % (CLIP_MIN, CLIP_MAX), 'clip_segundos')
            s2 = fila(1, 'Ocultar los datos tras (segundos)', 'Si dejás la ventana sin tocar teclado ni mouse este tiempo, deja de mostrar el contenido de la entrada (se vuelve a ver con «Mostrar»). 0 = desactivado. No actúa mientras editás.', 'ocultar_segundos')
            t3 = Gtk.Label(xalign=0); t3.set_markup('<b>Tamaño de la ventana</b>'); g.attach(t3, 0, 4, 1, 1)
            cb3 = Gtk.ComboBoxText(); cb3.set_halign(Gtk.Align.END)
            for x in ('Automático (según la pantalla)', 'Compacto (siempre)', 'Clásico (nunca compacto)'): cb3.append_text(x)
            cb3.set_active(self.opc.get('compacto', 0)); g.attach(cb3, 1, 4, 1, 1)
            a3 = Gtk.Label(xalign=0, label='El modo compacto achica la lista, saca el texto de los botones de abajo (queda el nombre al apoyar el mouse) y abre la ventana más chica. Útil en pantallas chicas.', wrap=True, max_width_chars=60)
            a3.get_style_context().add_class('dim-label'); g.attach(a3, 0, 5, 2, 1)
            d.show_all()
            if d.run() == Gtk.ResponseType.OK:
                self.opc = {'clip_segundos': s1.get_value_as_int(), 'ocultar_segundos': s2.get_value_as_int(), 'compacto': max(0, cb3.get_active())}
                self.aplicar_compacto(); self.tips_copiar()
                try: guardar_opciones(self.opc)
                except OSError as e: self.estado('No pude guardar la configuración: %s' % e)
                self.ultima_actividad = time.monotonic()
            d.destroy()

        def copiar(self, *_): self._copiar(0, 'clave')
        def copiar_usuario(self, *_): self._copiar(1, 'usuario')

        def _copiar(self, n, que):
            def f(out):
                if self.modo == 'cerrada': self.txt.get_buffer().set_text(out); self.modo = 'viendo'; self.estado()
                valor = linea_de(out, n)
                if not valor:
                    self.aviso.set_markup(f'<span foreground="#a33">Esta entrada no tiene {que} (línea {n + 1} vacía).</span>'); return
                cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); cb.set_text(valor, -1); self.clip_valor = valor
                if self.clip_timer: GLib.source_remove(self.clip_timer)   # el borrado anterior no debe vaciar lo nuevo
                seg = self.opc['clip_segundos']
                self.aviso.set_markup(f'<span foreground="#273">✔ Copié {("la clave", "el usuario")[n]} al portapapeles (la entrada no se duplicó). Se borra en {seg} s.</span>')
                def limpiar():
                    cb.request_text(lambda c, t: c.clear() if t == self.clip_valor else None); self.clip_valor = None; self.clip_timer = None; return False
                self.clip_timer = GLib.timeout_add_seconds(seg, limpiar)
            self.leer(f)

        def mover(self, *_):
            origen = self.sel
            es_carp = store.es_carpeta(origen)
            actual = origen.rsplit('/', 1)[0] if '/' in origen else ''
            d = Gtk.Dialog(title='Mover / renombrar', transient_for=self, modal=True)
            d.set_resizable(False); d.set_size_request(560, 560)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Mover', Gtk.ResponseType.OK)
            a = d.get_content_area(); a.set_spacing(6); a.set_border_width(12)
            tit = Gtk.Label(xalign=0); tit.set_line_wrap(True); tit.set_max_width_chars(60)
            tit.set_markup('Mover %s <b>%s</b>' % ('la carpeta' if es_carp else 'la entrada', GLib.markup_escape_text(origen))); a.add(tit)
            a.add(Gtk.Label(label='Nombre (podés cambiarlo para renombrar)', xalign=0))
            e = Gtk.Entry(text=origen.rsplit('/', 1)[-1], activates_default=True); a.add(e)
            a.add(Gtk.Label(label='Carpeta de destino (elegila de la lista)', xalign=0))
            ts = Gtk.TreeStore(str, str, str)   # icono, nombre, ruta
            tv = Gtk.TreeView(model=ts, headers_visible=False)
            col = Gtk.TreeViewColumn(); ci = Gtk.CellRendererPixbuf(); ct = Gtk.CellRendererText()
            col.pack_start(ci, False); col.pack_start(ct, True); col.add_attribute(ci, 'icon-name', 0); col.add_attribute(ct, 'text', 1); tv.append_column(col)
            sc = Gtk.ScrolledWindow(); sc.set_shadow_type(Gtk.ShadowType.IN); sc.set_min_content_height(250); sc.add(tv); a.pack_start(sc, True, True, 0)
            donde = Gtk.Label(xalign=0); donde.set_line_wrap(True); donde.set_max_width_chars(60); donde.set_size_request(-1, 40); donde.set_yalign(0); a.add(donde)
            def carpeta_elegida():
                m, it = tv.get_selection().get_selected()
                return m[it][2] if it else ''
            def actualizar(*_):
                n = e.get_text().strip().strip('/'); c = carpeta_elegida()
                donde.set_markup('Quedará en: <b>%s</b>' % GLib.markup_escape_text(((c + '/') if c else '') + (n or '…')))
            def llenar(elegir):
                ts.clear(); filas = {'': ts.append(None, [IC['carpeta'], '(raíz del almacén, sin carpeta)', ''])}
                for ruta, carpeta in store.arbol():
                    if not carpeta: continue
                    if es_carp and (ruta == origen or ruta.startswith(origen + '/')): continue   # no se puede mover una carpeta adentro de sí misma
                    padre = filas.get(ruta.rsplit('/', 1)[0] if '/' in ruta else '')
                    filas[ruta] = ts.append(padre, [IC['carpeta'], ruta.rsplit('/', 1)[-1], ruta])
                tv.expand_all()
                it = filas.get(elegir, filas[''])
                tv.get_selection().select_iter(it); tv.scroll_to_cell(ts.get_path(it))
            def crear(*_):
                base = carpeta_elegida()
                n = self.pedir_texto('Crear carpeta', 'Nombre de la carpeta nueva' + (f' (dentro de «{base}»)' if base else ' (en la raíz)') + ':')
                if not n: return
                ruta = (base + '/' if base else '') + n
                ok, err = store.crear_carpeta(ruta)
                if not ok: self.msg(err, Gtk.MessageType.WARNING); return
                llenar(ruta)
            tv.get_selection().connect('changed', actualizar); e.connect('changed', actualizar)
            a.add(boton(icono('folder-new', 'list-add'), 'Crear carpeta…', crear, 'Crea una carpeta nueva dentro de la carpeta elegida'))
            llenar(actual); actualizar()
            d.set_default_response(Gtk.ResponseType.OK); d.show_all(); e.grab_focus()
            while True:
                r = d.run()
                if r != Gtk.ResponseType.OK: d.destroy(); return
                n = e.get_text().strip().strip('/'); c = carpeta_elegida()
                if not n or '/' in n or n.startswith('.'):
                    self.msg('Poné un nombre válido (sin «/»: la carpeta se elige en la lista).', Gtk.MessageType.WARNING); continue
                nuevo = (c + '/' if c else '') + n
                if nuevo == origen: d.destroy(); return
                if store.existe(nuevo) or store.es_carpeta(nuevo):
                    self.msg('Ya hay algo con ese nombre en esa carpeta.', Gtk.MessageType.WARNING); continue
                break
            d.destroy(); self.estado('Moviendo…')
            def listo(r):
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, err = r
                if not ok: self.estado(err); self.msg(err, Gtk.MessageType.ERROR); return
                self.sel = nuevo; self.modo = 'nada' if store.es_carpeta(nuevo) else 'cerrada'
                self.txt.get_buffer().set_text(''); self.estado(); self.recargar()
            en_hilo(lambda: store.mover(origen, nuevo), listo)

        def borrar(self, *_):
            ruta = self.sel
            n = store.contar(ruta) if store.es_carpeta(ruta) else 1
            if not self.pregunta(f'¿Borrar «{ruta}»' + (f' con sus {n} entradas' if store.es_carpeta(ruta) else '') + '? Se puede recuperar solo desde el historial de git o desde una copia de seguridad.'): return
            self.estado('Borrando…')
            def listo(r):
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, err = r
                if not ok: self.estado(err); self.msg(err, Gtk.MessageType.ERROR); return
                self.sel = None; self.modo = 'nada'; self.txt.get_buffer().set_text(''); self.estado(); self.recargar()
            en_hilo(lambda: store.borrar(ruta), listo)

        # --- nueva entrada, formato y sincronizar ---
        def configurar_generador(self, padre=None):
            """Diálogo del generador. Devuelve una clave nueva o None si se cancela."""
            cfg = leer_generador()
            d = Gtk.Dialog(title='Generador de claves', transient_for=padre or self, modal=True)
            d.set_resizable(False); d.set_size_request(560, 500)   # tamaño fijo: no cambia con el texto de la fortaleza
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Valores originales', Gtk.ResponseType.REJECT, 'Generar', Gtk.ResponseType.OK)
            a = d.get_content_area(); a.set_spacing(8); a.set_border_width(12)
            g = Gtk.Grid(column_spacing=12, row_spacing=6); a.add(g)
            lon = Gtk.SpinButton.new_with_range(4, 256, 1); lon.set_value(cfg['longitud'])
            g.attach(Gtk.Label(label='Longitud total', xalign=0), 0, 0, 1, 1); g.attach(lon, 2, 0, 1, 1)
            filas = {}
            for i, (k, tit, mk) in enumerate([('may', 'Mayúsculas (A-Z)', 'min_may'), ('min', 'Minúsculas (a-z)', 'min_min'),
                                              ('num', 'Números (0-9)', 'min_num'), ('esp', 'Caracteres especiales', 'min_esp')], 1):
                c = Gtk.CheckButton(label=tit); c.set_active(cfg[k])
                sp = Gtk.SpinButton.new_with_range(0, 64, 1); sp.set_value(cfg[mk])
                g.attach(c, 0, i, 1, 1); g.attach(Gtk.Label(label='mínimo de', xalign=1), 1, i, 1, 1); g.attach(sp, 2, i, 1, 1)
                c.connect('toggled', lambda c, sp=sp: sp.set_sensitive(c.get_active())); sp.set_sensitive(c.get_active())
                filas[k] = (c, sp, mk)
            esp = Gtk.Entry(text=cfg['especiales']); esp.set_width_chars(24)
            g.attach(Gtk.Label(label='Especiales permitidos', xalign=0), 0, 5, 2, 1); g.attach(esp, 2, 5, 1, 1)
            amb = Gtk.CheckButton(label='Evitar caracteres que se confunden (O 0 o I l 1 | comillas)'); amb.set_active(cfg['sin_ambiguos'])
            g.attach(amb, 0, 6, 3, 1)
            prev = Gtk.Entry(editable=False, xalign=0); prev.set_property('placeholder-text', 'Vista previa'); prev.modify_font(Pango.FontDescription('monospace'))
            otra = boton(icono('view-refresh'), 'Otra', lambda *_: ver(), 'Generar otra clave con los mismos parámetros')
            g.attach(prev, 0, 7, 2, 1); g.attach(otra, 2, 7, 1, 1)
            barra = Gtk.LevelBar(min_value=0, max_value=128, mode=Gtk.LevelBarMode.CONTINUOUS)
            for nom, val in (('f-muy-debil', 40), ('f-debil', 60), ('f-media', 80), ('f-fuerte', 100), ('f-muy-fuerte', 128)): barra.add_offset_value(nom, val)
            css = Gtk.CssProvider(); css.load_from_data(b'levelbar block.filled.f-muy-debil{background:#c0392b} levelbar block.filled.f-debil{background:#e67e22} levelbar block.filled.f-media{background:#d4ac0d} levelbar block.filled.f-fuerte{background:#27ae60} levelbar block.filled.f-muy-fuerte{background:#1e8449} levelbar block{min-height:12px}')
            barra.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            nivel = Gtk.Label(xalign=0, yalign=0); nivel.set_line_wrap(True); nivel.set_max_width_chars(60); nivel.set_size_request(-1, 56)
            g.attach(Gtk.Label(label='Fortaleza', xalign=0), 0, 8, 1, 1); g.attach(barra, 1, 8, 2, 1); g.attach(nivel, 0, 9, 3, 1)
            msg = Gtk.Label(xalign=0, yalign=0); msg.set_line_wrap(True); msg.set_max_width_chars(60); msg.set_size_request(-1, 40); a.add(msg)
            def leer():
                c = {'longitud': int(lon.get_value()), 'especiales': esp.get_text(), 'sin_ambiguos': amb.get_active()}
                for k, (cb, sp, mk) in filas.items(): sp.update(); c[k] = cb.get_active(); c[mk] = int(sp.get_value())
                lon.update(); c['longitud'] = int(lon.get_value())
                return c
            def ver(*_):
                try:
                    c = leer(); prev.set_text(generar_clave(c)); msg.set_text('')
                    bits = fortaleza_bits(c); barra.set_value(min(bits, 128)); nivel.set_markup('<b>%s</b> · unos %d bits de entropía\nFuerza bruta, tiempo medio: <b>%s</b>  <small>(a 10.000 millones de intentos por segundo)</small>' % (etiqueta_fortaleza(bits), bits, GLib.markup_escape_text(tiempo_estimado(bits))))
                except ValueError as ex: prev.set_text(''); barra.set_value(0); nivel.set_text(''); msg.set_markup(f'<span foreground="#a33">{GLib.markup_escape_text(str(ex))}</span>')
            for w in [lon, esp, amb] + [x for c, sp, _ in filas.values() for x in (c, sp)]:
                w.connect('toggled' if isinstance(w, Gtk.CheckButton) else 'changed', ver)   # 'changed' también se dispara al ir tecleando en los números
            ver(); d.show_all()
            res = None
            while True:
                r = d.run()
                if r == Gtk.ResponseType.REJECT:
                    lon.set_value(GEN_ORIGINAL['longitud']); esp.set_text(GEN_ORIGINAL['especiales']); amb.set_active(GEN_ORIGINAL['sin_ambiguos'])
                    for k, (cb, sp, mk) in filas.items(): cb.set_active(GEN_ORIGINAL[k]); sp.set_value(GEN_ORIGINAL[mk])
                    ver(); continue
                if r == Gtk.ResponseType.OK:
                    try: res = prev.get_text() or generar_clave(leer()); guardar_generador(leer())
                    except ValueError as ex: self.msg(str(ex), Gtk.MessageType.WARNING); continue
                    except OSError: pass
                break
            d.destroy(); return res

        def cuaderno(self, *_):
            """Cuaderno impreso: elegís carpetas y papel, se leen las entradas (con GPG) y se arma un PDF en /dev/shm (memoria)."""
            import datetime
            d = Gtk.Dialog(title='Cuaderno de claves (para imprimir)', transient_for=self, modal=True); d.set_default_size(520, 480)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Armar PDF', Gtk.ResponseType.OK)
            a = d.get_content_area(); a.set_spacing(8); a.set_border_width(12)
            ult = leer_ultimo_cuaderno(); txt = 'Todavía no armaste ningún cuaderno con esta computadora.'
            if ult:
                try:
                    dias = (datetime.date.today() - datetime.date.fromisoformat(ult)).days
                    txt = f'Último cuaderno armado: {datetime.date.fromisoformat(ult).strftime("%d/%m/%Y")} (hace {dias} días).' + ('  ⚠ Conviene reimprimirlo (pasaron más de 90 días).' if dias > 90 else '')
                except ValueError: pass
            l = Gtk.Label(xalign=0); l.set_line_wrap(True); l.set_markup('<b>%s</b>\nMarcá lo que querés incluir: una carpeta marca todo lo que tiene adentro, y podés destildar entradas sueltas (también en subcarpetas). El PDF se arma en memoria (no queda en el disco salvo que lo guardes) y se borra solo al cerrar Claves.' % GLib.markup_escape_text(txt)); a.add(l)
            ts = Gtk.TreeStore(bool, bool, str, str, bool)   # marcado, parcial, texto, ruta, es_carpeta
            filas = {}
            for ruta, es_c in store.arbol():
                padre = filas.get(ruta.rsplit('/', 1)[0]) if '/' in ruta else None
                nombre = ruta.rsplit('/', 1)[-1]
                txt_fila = f'{nombre}   ({store.contar(ruta)})' if es_c else nombre
                filas[ruta] = ts.append(padre, [True, False, txt_fila, ruta, es_c])
            cuenta = Gtk.Label(xalign=0)
            def hojas(it=None):
                """Rutas de las entradas (no carpetas) marcadas."""
                res = []
                n = ts.iter_children(it) if it is not None else ts.get_iter_first()
                while n is not None:
                    if ts[n][4]: res += hojas(n)
                    elif ts[n][0]: res.append(ts[n][3])
                    n = ts.iter_next(n)
                return res
            def refrescar_cuenta():
                m = len(hojas()); cuenta.set_markup('<b>%d</b> de %d entradas marcadas' % (m, store.contar()))
            def poner_hijos(it, valor):
                n = ts.iter_children(it)
                while n is not None:
                    ts[n][0] = valor; ts[n][1] = False
                    if ts[n][4]: poner_hijos(n, valor)
                    n = ts.iter_next(n)
            def recalcular_padres(it):
                p = ts.iter_parent(it)
                while p is not None:
                    todos = alguno = False; n = ts.iter_children(p); marc = desm = 0
                    while n is not None:
                        if ts[n][0] and not ts[n][1]: marc += 1
                        elif not ts[n][0] and not ts[n][1]: desm += 1
                        n = ts.iter_next(n)
                    tot = ts.iter_n_children(p)
                    ts[p][0] = (marc == tot); ts[p][1] = (marc != tot and desm != tot)
                    p = ts.iter_parent(p)
            def alternar(_c, path):
                it = ts.get_iter(path); valor = not (ts[it][0] and not ts[it][1])
                ts[it][0] = valor; ts[it][1] = False
                if ts[it][4]: poner_hijos(it, valor)
                recalcular_padres(it); refrescar_cuenta()
            def poner_todo(valor):
                ts.foreach(lambda m, p, i: (ts.set_value(i, 0, valor), ts.set_value(i, 1, False), False)[2]); refrescar_cuenta()
            tvc = Gtk.TreeView(model=ts, headers_visible=False, enable_search=False)
            ct = Gtk.CellRendererToggle(); ct.connect('toggled', alternar)
            cx = Gtk.CellRendererText(); col = Gtk.TreeViewColumn('')
            col.pack_start(ct, False); col.add_attribute(ct, 'active', 0); col.add_attribute(ct, 'inconsistent', 1)
            col.pack_start(cx, True); col.add_attribute(cx, 'text', 2)
            tvc.append_column(col)
            sc = Gtk.ScrolledWindow(); sc.set_shadow_type(Gtk.ShadowType.IN); sc.set_min_content_height(230); sc.add(tvc)
            bt = Gtk.Box(spacing=8); a.add(bt)
            bt.add(boton(icono('edit-select-all', 'object-select'), 'Marcar todas', lambda *_: poner_todo(True)))
            bt.add(boton(icono('edit-clear', 'edit-delete'), 'Desmarcar todas', lambda *_: poner_todo(False)))
            bt.add(boton(icono('list-add', 'go-down'), 'Expandir todo', lambda *_: tvc.expand_all()))
            bt.add(boton(icono('list-remove', 'go-up'), 'Contraer todo', lambda *_: tvc.collapse_all()))
            busca = Gtk.SearchEntry(placeholder_text='Buscar una carpeta o entrada…', hexpand=True); bt.pack_start(busca, True, True, 0)
            def buscar(*_):
                q = busca.get_text().strip().lower()
                if not q: return
                for ruta, it in filas.items():
                    if q in ruta.lower():
                        p = ts.get_path(it); tvc.expand_to_path(p); tvc.set_cursor(p, None, False); tvc.scroll_to_cell(p, None, True, 0.4, 0); return
            busca.connect('activate', buscar); busca.connect('search-changed', buscar)
            a.pack_start(sc, True, True, 0); a.add(cuenta); refrescar_cuenta()
            f = Gtk.Box(spacing=10); a.add(f); f.add(Gtk.Label(label='Papel:'))
            cp = Gtk.ComboBoxText(); [cp.append_text(x) for x in ('A5 (cuaderno, recomendado)', 'A4 (hoja entera)')]; cp.set_active(0); f.add(cp)
            cn = Gtk.CheckButton(label='Renglón «Notas» en cada entrada'); cn.set_active(True); f.add(cn)
            fc2 = Gtk.Box(spacing=10); a.add(fc2)
            cpo = Gtk.CheckButton(label='Portada'); cpo.set_active(True); fc2.add(cpo)
            cin = Gtk.CheckButton(label='Índice'); cin.set_active(True); fc2.add(cin)
            cc = Gtk.CheckButton(label='Formato compacto (letra más chica, dos columnas, entradas pegadas: muchas menos hojas)'); fc2.add(cc)
            cc.connect('toggled', lambda w: (cn.set_active(not w.get_active()),))
            av = Gtk.Label(xalign=0); av.set_line_wrap(True)
            av.set_markup('<span foreground="#a33"><b>Ojo:</b> el papel tendrá las claves en claro. Si imprimís por una impresora de red, el texto viaja sin cifrar y el sistema de impresión puede guardar una copia. Lo más prudente es guardar el PDF e imprimirlo desde una compu de confianza.</span>'); a.add(av)
            d.show_all(); r = d.run()
            compacto = cc.get_active(); con_portada = cpo.get_active(); con_indice = cin.get_active(); rutas = hojas(); papel = 'A5' if cp.get_active() == 0 else 'A4'; notas = cn.get_active(); d.destroy()
            if r != Gtk.ResponseType.OK: return
            if not rutas: self.msg('No marcaste ninguna entrada.', Gtk.MessageType.WARNING); return
            self.creando = True; self.refrescar_cabecera(); self.estado('Leyendo %d entradas para el cuaderno… (si GPG pide la frase, escribila)' % len(rutas))
            def trabajo():
                ent = []; fallos = []
                for x in rutas:
                    rc, out, err = store.mostrar(x)
                    if rc == 0: ent.append((x, out))
                    else: fallos.append(x)
                dest = Path('/dev/shm') / ('claves_cuaderno_%d.pdf' % os.getpid())
                dest.touch(mode=0o600); os.chmod(dest, 0o600)
                n = generar_cuaderno(ent, dest, papel, origen=str(store.root).replace(str(Path.home()), '~'), notas=notas, compacto=compacto, portada=con_portada, indice=con_indice)
                return dest, n, len(ent), fallos
            def listo(res):
                self.creando = False; self.refrescar_cabecera(); self.estado()
                if isinstance(res, Exception): self.msg('No se pudo armar el cuaderno: %s' % res, Gtk.MessageType.ERROR); return
                dest, n, cant, fallos = res; self.cuaderno_pdf = dest; guardar_ultimo_cuaderno(datetime.date.today().isoformat())
                d2 = Gtk.Dialog(title='Cuaderno listo', transient_for=self, modal=True)
                d2.add_buttons('Cerrar', Gtk.ResponseType.CLOSE, 'Guardar PDF…', 1, 'Abrir para imprimir', 2)
                b = d2.get_content_area(); b.set_border_width(14); b.set_spacing(8)
                m = f'Cuaderno armado: {cant} entradas, {n} páginas ({papel}{", compacto" if compacto else ""}).'
                if fallos: m += f'\n⚠ No se pudieron leer {len(fallos)} entradas (no están en el cuaderno): ' + ', '.join(fallos[:6]) + ('…' if len(fallos) > 6 else '')
                lb = Gtk.Label(label=m, xalign=0); lb.set_line_wrap(True); lb.set_max_width_chars(60); b.add(lb)
                b.add(Gtk.Label(label='«Abrir para imprimir» lo muestra en el visor de PDF (de ahí imprimís). El archivo temporal se borra al cerrar Claves.', xalign=0, wrap=True, max_width_chars=60))
                d2.show_all()
                while True:
                    q = d2.run()
                    if q == 1:
                        fc = Gtk.FileChooserDialog(title='Guardar el cuaderno', transient_for=self, action=Gtk.FileChooserAction.SAVE)
                        fc.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Guardar', Gtk.ResponseType.OK); fc.set_do_overwrite_confirmation(True)
                        fc.set_current_name('cuaderno-de-claves-%s.pdf' % datetime.date.today().isoformat())
                        if fc.run() == Gtk.ResponseType.OK:
                            try:
                                shutil.copyfile(dest, fc.get_filename()); os.chmod(fc.get_filename(), 0o600)
                                self.msg('Guardado en:\n%s\n\nTiene tus claves en claro: imprimilo y borralo (y vaciá la papelera) cuando termines.' % fc.get_filename())
                            except OSError as ex: self.msg(f'No se pudo guardar: {ex}', Gtk.MessageType.ERROR)
                        fc.destroy()
                    elif q == 2:
                        try: subprocess.Popen(['xdg-open', str(dest)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        except OSError as ex: self.msg(f'No se pudo abrir el visor: {ex}', Gtk.MessageType.ERROR)
                    else: break
                d2.destroy()
            en_hilo(trabajo, listo)

        def nueva_carpeta(self, *_):
            """Botón «Nueva carpeta»: cuelga de la carpeta elegida (si hay una entrada elegida, de su carpeta) o de la raíz."""
            self.creando = True; self.refrescar_cabecera()
            try: self._nueva_carpeta()
            finally: self.creando = False; self.refrescar_cabecera()

        def _nueva_carpeta(self):
            elegida = self.sel
            base = ''
            if elegida: base = (elegida if store.es_carpeta(elegida) else elegida.rsplit('/', 1)[0] if '/' in elegida else '')
            d = Gtk.Dialog(title='Nueva carpeta', transient_for=self, modal=True); d.set_default_size(480, 200)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Crear', Gtk.ResponseType.OK)
            a = d.get_content_area(); a.set_spacing(6); a.set_border_width(10)
            carpetas = [''] + [r for r, c in store.arbol() if c]
            cb = Gtk.ComboBoxText()
            for c in carpetas: cb.append_text(c or '(raíz del almacén, sin carpeta)')
            cb.set_active(carpetas.index(base) if base in carpetas else 0)
            e = Gtk.Entry(placeholder_text='nombre de la carpeta nueva, por ejemplo Bancos (también acepta subcarpetas: Bancos/Galicia)', activates_default=True)
            donde = Gtk.Label(xalign=0); donde.set_line_wrap(True)
            def actualizar(*_):
                c = carpetas[cb.get_active()]; n = e.get_text().strip().strip('/')
                donde.set_markup('Se va a crear en: <b>%s</b>' % GLib.markup_escape_text(((c + '/') if c else '') + (n or '…')))
            cb.connect('changed', actualizar); e.connect('changed', actualizar); actualizar()
            a.add(Gtk.Label(label='Dentro de', xalign=0)); a.add(cb)
            a.add(Gtk.Label(label='Nombre', xalign=0)); a.add(e); a.add(donde)
            d.set_default_response(Gtk.ResponseType.OK); d.show_all(); e.grab_focus()
            ruta = None
            while True:
                r = d.run()
                if r != Gtk.ResponseType.OK: break
                c = carpetas[cb.get_active()]; n = e.get_text().strip().strip('/')
                if not n: self.msg('Poné un nombre para la carpeta.', Gtk.MessageType.WARNING); continue
                destino = (c + '/' if c else '') + n
                ok, err = store.crear_carpeta(destino)
                if not ok: self.msg(err, Gtk.MessageType.WARNING); continue
                ruta = destino; break
            d.destroy()
            if ruta is None:
                if elegida: self.re_seleccionar(elegida)
                return
            self.recargar(True); self.re_seleccionar(ruta)
            self.sel = ruta; self.modo = 'nada'; self.mtime = None; self.txt.get_buffer().set_text(''); self.txt.set_editable(False)
            self.estado('Carpeta «%s» creada.' % ruta)

        def nueva(self, *_):
            self.creando = True; self.refrescar_cabecera()
            try: self._nueva()
            finally: self.creando = False; self.refrescar_cabecera()

        def _nueva(self):
            elegida = self.sel   # lo que está seleccionado ahora: se vuelve a seleccionar pase lo que pase
            base = ''
            if elegida: base = (elegida if store.es_carpeta(elegida) else elegida.rsplit('/', 1)[0] if '/' in elegida else '')
            plantilla = leer_plantilla()
            d = Gtk.Dialog(title='Nueva entrada', transient_for=self, modal=True); d.set_default_size(600, 480)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Crear', Gtk.ResponseType.OK)
            a = d.get_content_area(); a.set_spacing(6); a.set_border_width(10)
            carpetas = [''] + [r for r, c in store.arbol() if c]
            cb = Gtk.ComboBoxText()
            for c in carpetas: cb.append_text(c or '(raíz del almacén, sin carpeta)')
            cb.set_active(carpetas.index(base) if base in carpetas else 0)
            e = Gtk.Entry(placeholder_text='nombre de la entrada, por ejemplo Galicia (también acepta subcarpetas: Banco/Galicia)', activates_default=True)
            donde = Gtk.Label(xalign=0); donde.set_line_wrap(True)
            def actualizar(*_):
                c = carpetas[cb.get_active()]; n = e.get_text().strip().strip('/')
                donde.set_markup('Se va a crear en: <b>%s</b>' % GLib.markup_escape_text(((c + '/') if c else '') + (n or '…')))
            cb.connect('changed', actualizar); e.connect('changed', actualizar); actualizar()
            a.add(Gtk.Label(label='Carpeta', xalign=0)); a.add(cb)
            a.add(Gtk.Label(label='Nombre', xalign=0)); a.add(e); a.add(donde)
            a.add(Gtk.Label(label='Texto (la primera línea es la clave)', xalign=0))
            tv = Gtk.TextView(monospace=True); tv.get_buffer().set_text(plantilla); sc = Gtk.ScrolledWindow(); sc.set_shadow_type(Gtk.ShadowType.IN); sc.set_min_content_height(200); sc.add(tv); a.pack_start(sc, True, True, 0)
            def generar(*_):
                k = self.configurar_generador(d)
                if k:
                    b = tv.get_buffer(); b.delete(b.get_start_iter(), b.get_iter_at_line(1) if b.get_line_count() > 1 else b.get_end_iter()); b.insert(b.get_start_iter(), k + '\n')
            fila = Gtk.Box(spacing=6); a.add(fila)
            fila.pack_start(boton(icono('dialog-password'), 'Generar clave', generar, 'Abre el generador y pone la clave como primera línea'), True, True, 0)
            fila.pack_start(boton(icono('insert-text', 'format-justify-left', 'document-new'), 'Insertar formato', lambda *_: self.insertar_plantilla(tv), 'Agrega el formato sugerido al final del texto'), True, True, 0)
            d.set_default_response(Gtk.ResponseType.OK); d.show_all(); e.grab_focus()
            primera = plantilla.split('\n', 1)[0]
            def salir():
                d.destroy()
                if elegida: self.re_seleccionar(elegida)
            while True:
                r = d.run()
                if r != Gtk.ResponseType.OK: salir(); return
                c = carpetas[cb.get_active()]; n = e.get_text().strip().strip('/')
                ruta = (c + '/' if c else '') + n; b = tv.get_buffer(); texto = b.get_text(b.get_start_iter(), b.get_end_iter(), True)
                if not n or '..' in n.split('/') or n.startswith('.') or '//' in n:
                    self.msg('Poné un nombre válido para la entrada.', Gtk.MessageType.WARNING); continue
                if not texto.strip():
                    self.msg('El texto está vacío.', Gtk.MessageType.WARNING); continue
                if not c and not self.pregunta('No hay ninguna carpeta elegida: la entrada se va a crear suelta en la raíz del almacén («%s»).\n¿Crearla ahí?' % ruta):
                    continue
                if texto.split('\n', 1)[0].strip() == primera.strip() and not self.pregunta('La primera línea (la clave) sigue igual que en el formato sugerido. ¿Guardar así de todos modos?'):
                    continue
                if store.existe(ruta) or store.es_carpeta(ruta):
                    self.msg('Ya existe algo con ese nombre en esa carpeta.', Gtk.MessageType.WARNING); continue
                break
            d.destroy(); self.estado('Guardando…')
            def listo(r):
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, err = r
                if not ok and err.startswith(SIN_VERIFICAR):   # creada, pero sin poder releerla
                    self.msg(err[len(SIN_VERIFICAR):], Gtk.MessageType.WARNING); ok = True
                if not ok:
                    self.estado(err); self.msg(err, Gtk.MessageType.ERROR)
                    if elegida: self.re_seleccionar(elegida)
                    return
                if self.modo == 'editando' and elegida:   # estabas editando otra entrada: no se te saca de ahí
                    self.recargar(); self.re_seleccionar(elegida); self.estado()
                    self.aviso.set_markup('<span foreground="#273">✔ Entrada «%s» creada y verificada. Seguís editando la anterior.</span>' % GLib.markup_escape_text(ruta))
                    return
                self.sel = ruta; self.modo = 'cerrada'; self.txt.get_buffer().set_text('Creada y verificada.'); self.estado(); self.recargar(); self.mostrar()
            en_hilo(lambda: store.guardar(ruta, texto, crear=True), listo)

        def editar_formato(self, *_):
            d = Gtk.Dialog(title='Formato sugerido para las entradas', transient_for=self); d.set_default_size(580, 380)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Volver al original', Gtk.ResponseType.REJECT, 'Guardar', Gtk.ResponseType.OK)
            a = d.get_content_area(); a.set_spacing(6); a.set_border_width(10)
            a.add(Gtk.Label(label='Este texto aparece como sugerencia al crear una entrada nueva (y con «Insertar formato» al editar).\nLa primera línea es la clave; el resto es libre. Cada persona tiene el suyo.', xalign=0))
            tv = Gtk.TextView(monospace=True); tv.get_buffer().set_text(leer_plantilla()); sc = Gtk.ScrolledWindow(); sc.set_shadow_type(Gtk.ShadowType.IN); sc.set_min_content_height(220); sc.add(tv); a.pack_start(sc, True, True, 0)
            d.show_all()
            while True:
                r = d.run(); b = tv.get_buffer()
                if r == Gtk.ResponseType.REJECT: b.set_text(PLANTILLA_ORIGINAL); continue
                if r == Gtk.ResponseType.OK:
                    t = b.get_text(b.get_start_iter(), b.get_end_iter(), True)
                    if not t.strip(): self.msg('El formato no puede quedar vacío.', Gtk.MessageType.WARNING); continue
                    try: guardar_plantilla(t); self.aviso.set_markup('<span foreground="#273">✔ Formato guardado.</span>')
                    except OSError as ex: self.msg(f'No se pudo guardar el formato: {ex}', Gtk.MessageType.ERROR)
                break
            d.destroy()

        def sincronizar(self, *_):
            self.sincronizando = True; self.estado('Sincronizando…')
            def listo(r):
                self.sincronizando = False; self.refrescar_cabecera()
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, texto = r; self.recargar(); self.estado()
                self.msg(texto, Gtk.MessageType.INFO if ok else Gtk.MessageType.ERROR)
            en_hilo(store.sincronizar, listo)

        # --- copia de seguridad / restaurar / acerca de ---
        def copia(self, *_):
            d = Gtk.FileChooserDialog(title='¿Dónde guardo la copia de seguridad?', transient_for=self, action=Gtk.FileChooserAction.SAVE)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Guardar copia', Gtk.ResponseType.OK)
            d.set_do_overwrite_confirmation(True)
            d.set_current_name(f'claves_copia_{time.strftime("%Y-%m-%d_%H%M")}.tar.gz')
            f = Gtk.FileFilter(); f.set_name('Copia comprimida (.tar.gz)'); f.add_pattern('*.tar.gz'); d.add_filter(f)
            if d.run() != Gtk.ResponseType.OK: d.destroy(); return
            destino = d.get_filename(); d.destroy()
            if not destino.endswith('.tar.gz'): destino += '.tar.gz'
            self.estado('Haciendo la copia…')
            def listo(r):
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, texto = r; self.estado()
                self.msg(texto + ('\n\nGuardala en un lugar seguro: las claves siguen cifradas, pero quien tenga el archivo y tu clave GPG las puede leer.' if ok else ''), Gtk.MessageType.INFO if ok else Gtk.MessageType.ERROR)
            en_hilo(lambda: store.copia_seguridad(destino), listo)

        def restaurar(self, *_):
            d = Gtk.FileChooserDialog(title='¿De dónde recupero la copia de seguridad?', transient_for=self, action=Gtk.FileChooserAction.OPEN)
            d.add_buttons('Cancelar', Gtk.ResponseType.CANCEL, 'Elegir', Gtk.ResponseType.OK)
            f = Gtk.FileFilter(); f.set_name('Copias (.tar.gz)'); f.add_pattern('*.tar.gz'); f.add_pattern('*.tgz'); d.add_filter(f)
            if d.run() != Gtk.ResponseType.OK: d.destroy(); return
            origen = d.get_filename(); d.destroy()
            ok, msg, top, n = Store.revisar_copia(origen)
            if not ok: self.msg(msg, Gtk.MessageType.ERROR); return
            if not self.pregunta(f'La copia tiene {n} entradas. Tu almacén actual tiene {store.contar()}.\n\nSe va a reemplazar el almacén por el de la copia. Lo que tenés ahora NO se borra: queda al lado, con la fecha, por si querés volver.\n\n¿Restaurar?'): return
            self.estado('Restaurando…')
            def listo(r):
                if isinstance(r, Exception): self.estado(str(r)); return
                ok, texto = r; self.sel = None; self.modo = 'nada'; self.txt.get_buffer().set_text(''); self.estado(); self.recargar()
                self.msg(texto, Gtk.MessageType.INFO if ok else Gtk.MessageType.ERROR)
            en_hilo(lambda: store.restaurar(origen), listo)

        def ayuda(self, *_):
            d = Gtk.Dialog(title='Ayuda — Claves', transient_for=self, modal=True)
            d.set_default_size(760, 640)
            d.add_button('Ver en GitHub', 7); d.add_button('Cerrar', Gtk.ResponseType.CLOSE)
            tv = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD, left_margin=14, right_margin=14, top_margin=10, bottom_margin=10, pixels_below_lines=4)
            b = tv.get_buffer()
            h1 = b.create_tag('h1', weight=Pango.Weight.BOLD, scale=1.5, pixels_below_lines=8)
            h2 = b.create_tag('h2', weight=Pango.Weight.BOLD, scale=1.2, pixels_above_lines=14, pixels_below_lines=4, foreground='#1f5f99')
            pu = b.create_tag('li', left_margin=34, indent=-16)
            for linea in AYUDA.strip().split('\n'):
                if not linea.strip(): continue
                if linea.startswith('# '): b.insert_with_tags(b.get_end_iter(), linea[2:] + '\n', h1)
                elif linea.startswith('## '): b.insert_with_tags(b.get_end_iter(), linea[3:] + '\n', h2)
                elif linea.startswith('- '): b.insert_with_tags(b.get_end_iter(), '•  ' + linea[2:].replace('**', '').replace('`', '') + '\n', pu)
                else: b.insert(b.get_end_iter(), linea.replace('**', '').replace('`', '') + '\n')
            sc = Gtk.ScrolledWindow(); sc.set_shadow_type(Gtk.ShadowType.IN); sc.add(tv)
            a = d.get_content_area(); a.set_border_width(8); a.pack_start(sc, True, True, 0)
            d.show_all()
            while d.run() == 7:
                try: subprocess.Popen(['xdg-open', 'https://github.com/camammoli/claves-app'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError as ex: self.msg(f'No se pudo abrir el navegador: {ex}', Gtk.MessageType.ERROR)
            d.destroy()

        def acerca_de(self, *_):
            v = store.versiones()
            d = Gtk.AboutDialog(transient_for=self, modal=True)
            d.set_program_name('Claves'); d.set_version(f'{VERSION} ({FECHA_VERSION})')
            d.set_comments('Ventana simple para el almacén de claves de «pass». Siempre lee el disco, verifica cada guardado y no pisa cambios ajenos. '
                           'No tiene criptografía propia: todo lo hace pass, GPG y git.\n\n'
                           f'Almacén: {store.root}  ({store.contar()} entradas)\n{v["pass"]}\n{v["gpg"]}\n{v["git"]}\n'
                           f'Python {sys.version.split()[0]} · GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}.{Gtk.get_micro_version()}\n'
                           f'Formato guardado en: {dir_config() / "plantilla.txt"}')
            d.set_authors(['Carlos Mammoli (idea, pedidos y pruebas)', 'Hecho con Claude (Anthropic)'])
            d.add_credit_section('Beta tester', ['Eliana Noelia Gómez'])
            d.set_copyright('© 2026 Carlos Mammoli — MG Digital'); d.set_license_type(Gtk.License.MIT_X11)
            d.set_website('https://github.com/camammoli/claves-app'); d.set_website_label('github.com/camammoli/claves-app')
            try: d.set_logo(GdkPixbuf.Pixbuf.new_from_file_at_size(str(AQUI / 'claves.png'), 96, 96))
            except Exception: pass
            d.run(); d.destroy()

    v = Ventana()
    guion = os.environ.get('CLAVES_PRUEBA')   # solo para pruebas automáticas: corre un guion con la ventana ya armada
    if guion:
        GLib.timeout_add(500, lambda: (exec(open(guion).read(), {'v': v, 'store': store, 'Gtk': Gtk, 'GLib': GLib}), False)[1])
    Gtk.main()
    return 0


if __name__ == '__main__':
    sys.exit(main())
