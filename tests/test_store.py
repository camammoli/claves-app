import shutil
"""Prueba la lógica contra un almacén DESCARTABLE con una clave GPG de prueba sin frase. No toca ~/.password-store."""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import claves

tmp = tempfile.mkdtemp(prefix='claves_test_'); gh = os.path.join(tmp, 'gnupg'); os.makedirs(gh, mode=0o700)
os.environ['GNUPGHOME'] = gh
subprocess.run(['gpg', '--batch', '--passphrase', '', '--quick-gen-key', 'prueba@claves.test', 'default', 'default', 'never'], check=True, capture_output=True)
raiz = os.path.join(tmp, 'store')
s = claves.Store(raiz)
assert s.pass_(['init', 'prueba@claves.test'])[0] == 0
subprocess.run(['git', '-C', raiz, 'init', '-q']); subprocess.run(['git', '-C', raiz, 'config', 'user.email', 't@t']); subprocess.run(['git', '-C', raiz, 'config', 'user.name', 't'])
ok = lambda cond, msg: (print(('OK   ' if cond else 'FALLA ') + msg), cond)[1]
res = []
res.append(ok(s.guardar('Familia/Banco/Galicia', 'claveSecreta1\nusuario: eli', crear=True)[0], 'crear con carpetas y verificar'))
res.append(ok(s.guardar('Familia/Banco/Galicia', 'otra', crear=True)[0] is False, 'crear sobre existente se rechaza'))
res.append(ok(('Familia/Banco', True) in s.arbol() and ('Familia/Banco/Galicia', False) in s.arbol(), 'el árbol lee el disco'))
mt = s.mtime('Familia/Banco/Galicia')
res.append(ok(s.guardar('Familia/Banco/Galicia', 'claveSecreta2\nusuario: eli', mt)[0], 'editar y verificar'))
res.append(ok(s.mostrar('Familia/Banco/Galicia')[1].startswith('claveSecreta2'), 'se leyó lo nuevo'))
# cambio externo entre medio (lo que le pasa a QtPass): otra "ventana" guarda primero
mt_viejo = s.mtime('Familia/Banco/Galicia')
s.pass_(['insert', '-m', '-f', 'Familia/Banco/Galicia'], entrada='cambio de otra ventana\n')
ok_, err = s.guardar('Familia/Banco/Galicia', 'mi edicion vieja', mt_viejo)
res.append(ok(ok_ is False and 'cambió' in err, 'no pisa un cambio hecho por otro: ' + err[:40]))
res.append(ok(s.mostrar('Familia/Banco/Galicia')[1].startswith('cambio de otra'), 'lo de la otra ventana sigue intacto'))
# mover carpeta y luego intentar guardar sobre la ruta vieja (entrada "fantasma")
mt2 = s.mtime('Familia/Banco/Galicia')
res.append(ok(s.mover('Familia/Banco', 'Bancos')[0], 'mover carpeta entera'))
res.append(ok(not s.es_carpeta('Familia/Banco') and s.existe('Bancos/Galicia'), 'origen ya no está, destino sí'))
ok_, err = s.guardar('Familia/Banco/Galicia', 'fantasma', mt2)
res.append(ok(ok_ is False and 'ya no existe' in err and not s.es_carpeta('Familia/Banco'), 'editar una entrada movida NO la recrea: ' + err[:40]))
res.append(ok(s.mostrar('Familia/Banco/Galicia')[0] != 0, 'mostrar una entrada movida avisa en vez de fallar raro'))
res.append(ok(s.mover('Bancos/Galicia', 'Bancos/Galicia2')[0], 'renombrar entrada'))
res.append(ok(s.contar('Bancos') == 1, 'contar entradas de carpeta'))
res.append(ok(s.borrar('Bancos')[0] and not s.es_carpeta('Bancos'), 'borrar carpeta'))
res.append(ok(s.borrar('Bancos')[0] is False, 'borrar algo que ya no está avisa'))
res.append(ok(len(claves.generar_clave()) == 20, 'generador'))
import string as _s
for _ in range(200):
    k = claves.generar_clave({'longitud': 12, 'min_may': 2, 'min_min': 2, 'min_num': 3, 'min_esp': 4, 'especiales': '!?'})
    if not (len(k) == 12 and sum(c in _s.ascii_uppercase for c in k) >= 2 and sum(c in _s.ascii_lowercase for c in k) >= 2 and sum(c.isdigit() for c in k) >= 3 and sum(c in '!?' for c in k) >= 4 and all(c in _s.ascii_letters + _s.digits + '!?' for c in k)): bad = k; break
else: bad = None
res.append(ok(bad is None, 'generador: longitud, mínimos y caracteres permitidos'))
res.append(ok(set(claves.generar_clave({'longitud': 30, 'esp': False, 'num': False, 'may': False})) <= set(_s.ascii_lowercase), 'generador: solo minúsculas'))
res.append(ok(not (set(claves.generar_clave({'longitud': 200, 'sin_ambiguos': True})) & claves.AMBIGUOS), 'generador: sin ambiguos'))
res.append(ok(claves.fortaleza_bits({'longitud': 20}) > claves.fortaleza_bits({'longitud': 8}) and claves.fortaleza_bits({'may': False, 'min': False, 'esp': False}) < claves.fortaleza_bits({}) and claves.etiqueta_fortaleza(30) == 'muy débil' and claves.etiqueta_fortaleza(130) == 'muy fuerte', 'fortaleza: crece con longitud y variedad'))
res.append(ok(claves.tiempo_estimado(20) == 'menos de un segundo' and 'segundos' in claves.tiempo_estimado(40) and 'años' in claves.tiempo_estimado(70) and 'edad del universo' in claves.tiempo_estimado(128), 'tiempo estimado: escalas'))
_orig = s.pass_
def _sin_frase(args, entrada=None, timeout=180):
    return (2, '', 'gpg: no passphrase') if args[0] == 'show' else _orig(args, entrada, timeout)
s.pass_ = _sin_frase
_ok, _msg = s.guardar('prueba_sin_frase', 'abc\nusuario\n', crear=True)
s.pass_ = _orig
res.append(ok((not _ok) and _msg.startswith(claves.SIN_VERIFICAR) and s.existe('prueba_sin_frase') and s.mostrar('prueba_sin_frase')[1].startswith('abc'), 'guardado sin poder verificar (frase cancelada): lo escrito queda y se avisa'))
s.borrar('prueba_sin_frase')
res.append(ok(s.crear_carpeta('carp_nueva/sub')[0] and s.es_carpeta('carp_nueva/sub') and not s.crear_carpeta('carp_nueva/sub')[0] and not s.crear_carpeta('../x')[0] and not s.crear_carpeta('.oculta')[0], 'crear carpeta: crea, no duplica, rechaza rutas raras'))
shutil.rmtree(s.root / 'carp_nueva')
# git: solo vale si la carpeta del almacén es ella misma un repo (no uno que la contenga)
_td = tempfile.mkdtemp(); subprocess.run(['git', '-C', _td, 'init', '-q']); _sub = os.path.join(_td, 'almacen'); os.makedirs(_sub)
_a = claves.Store(_sub)
res.append(ok(not _a.hay_git() and not _a.hay_remoto() and not _a.sincronizar()[0], 'sin git propio (aunque haya un repo más arriba): no hay git ni remoto'))
subprocess.run(['git', '-C', _sub, 'init', '-q']); res_git = _a.hay_git(); sin_rem = not _a.hay_remoto()
subprocess.run(['git', '-C', _sub, 'remote', 'add', 'origin', 'https://example.invalid/x.git'])
res.append(ok(res_git and sin_rem and _a.hay_remoto(), 'git propio: sin remoto no sincroniza, con remoto sí'))
shutil.rmtree(_td)
def _falla(c):
    try: claves.generar_clave(c); return False
    except ValueError: return True
res.append(ok(_falla({'longitud': 5, 'min_may': 3, 'min_min': 3}) and _falla({'may': False, 'min': False, 'num': False, 'esp': False}) and _falla({'longitud': 2}), 'generador: configuraciones imposibles se rechazan'))
res.append(ok(s.sincronizar()[0] is False, 'sin remoto: avisa'))
# --- copia de seguridad y restauración ---
import tarfile, io
os.environ['CLAVES_CONFIG_DIR'] = os.path.join(tmp, 'cfg')
s.guardar('A/uno', 'c1\nx', crear=True); s.guardar('A/dos', 'c2', crear=True)
cop = os.path.join(tmp, 'copia.tar.gz')
okc, m = s.copia_seguridad(cop); res.append(ok(okc and os.stat(cop).st_mode & 0o777 == 0o600, 'copia de seguridad creada y verificada (permisos 600): ' + m[:30]))
s.borrar('A'); s.guardar('Nueva/solo-despues', 'zzz', crear=True)
res.append(ok(s.contar() == 1 and not s.existe('A/uno'), 'después de la copia se cambió el almacén'))
okr, m = s.restaurar(cop)
res.append(ok(okr and s.existe('A/uno') and s.existe('A/dos') and not s.existe('Nueva/solo-despues'), 'restaurar devuelve el estado de la copia'))
res.append(ok(s.mostrar('A/uno')[1].startswith('c1'), 'lo restaurado se puede descifrar'))
res.append(ok(any('antes_de_restaurar' in n for n in os.listdir(tmp)), 'lo anterior NO se borró: quedó al lado'))
# archivos malos
def malo(nombre, armar):
    p = os.path.join(tmp, nombre)
    with tarfile.open(p, 'w:gz') as t: armar(t)
    return p
def agregar(t, nom, datos=b'x', tipo=tarfile.REGTYPE, link=''):
    i = tarfile.TarInfo(nom); i.size = len(datos) if tipo == tarfile.REGTYPE else 0; i.type = tipo; i.linkname = link
    t.addfile(i, io.BytesIO(datos) if tipo == tarfile.REGTYPE else None)
res.append(ok(not s.revisar_copia(malo('m1.tar.gz', lambda t: agregar(t, '../../escape.gpg')))[0], 'rechaza rutas con ..'))
res.append(ok(not s.revisar_copia(malo('m2.tar.gz', lambda t: (agregar(t, 'p/.gpg-id'), agregar(t, 'p/a.gpg'), agregar(t, 'p/l', tipo=tarfile.SYMTYPE, link='/etc/passwd'))))[0], 'rechaza enlaces simbólicos'))
res.append(ok(not s.revisar_copia(malo('m3.tar.gz', lambda t: (agregar(t, 'a/x.txt'), agregar(t, 'b/y.txt'))))[0], 'rechaza archivos que no son un almacén'))
res.append(ok(not s.revisar_copia(os.path.join(tmp, 'noexiste.tar.gz'))[0], 'archivo inexistente avisa'))
antes = s.contar(); res.append(ok(not s.restaurar(malo('m4.tar.gz', lambda t: agregar(t, '/abs/a.gpg')))[0] and s.contar() == antes, 'una copia mala no toca el almacén'))
# plantilla
res.append(ok(claves.leer_plantilla() == claves.PLANTILLA_ORIGINAL, 'plantilla por defecto'))
claves.guardar_plantilla('clave\nusuario\nnota'); res.append(ok(claves.leer_plantilla().startswith('clave\nusuario'), 'plantilla editable se guarda y se lee'))
# copiar usuario / segundos configurables
res.append(ok(claves.linea_de('clave\nusuario: eli \r\nnota', 0) == 'clave' and claves.linea_de('clave\n usuario: eli \nnota', 1) == 'usuario: eli', 'líneas 1 y 2 sin espacios sobrantes'))
res.append(ok(claves.linea_de('sola', 1) == '' and claves.linea_de('a\n\nc', 1) == '', 'sin segunda línea o vacía -> vacío'))
res.append(ok(claves.leer_clip_segundos() == claves.CLIP_SEGUNDOS, 'segundos de fábrica'))
claves.guardar_clip_segundos(90); res.append(ok(claves.leer_clip_segundos() == 90, 'segundos guardados y leídos'))
claves.guardar_clip_segundos(1); res.append(ok(claves.leer_clip_segundos() == claves.CLIP_MIN, 'mínimo respetado'))
claves.guardar_clip_segundos(99999); res.append(ok(claves.leer_clip_segundos() == claves.CLIP_MAX, 'máximo respetado'))
open(os.path.join(claves.dir_config(), 'opciones.json'), 'w').write('basura'); res.append(ok(claves.leer_clip_segundos() == claves.CLIP_SEGUNDOS, 'archivo roto -> valor de fábrica'))
# ocultar por inactividad (opción)
op = claves.leer_opciones(); res.append(ok(op['ocultar_segundos'] == 0, 'ocultar: desactivado de fábrica'))
claves.guardar_opciones({'clip_segundos': 30, 'ocultar_segundos': 120, 'compacto': 1}); op = claves.leer_opciones()
res.append(ok(op == {'clip_segundos': 30, 'ocultar_segundos': 120, 'compacto': 1}, 'las tres opciones se guardan juntas'))
claves.guardar_opciones({'clip_segundos': 30, 'ocultar_segundos': 99999, 'compacto': 7}); res.append(ok(claves.leer_opciones()['ocultar_segundos'] == claves.OCULTAR_MAX, 'ocultar: máximo respetado'))
claves.guardar_opciones({'clip_segundos': 30, 'ocultar_segundos': -5}); res.append(ok(claves.leer_opciones()['ocultar_segundos'] == 0, 'ocultar: negativo -> 0'))
res.append(ok(claves.leer_opciones()['compacto'] == 0, 'compacto: fuera de rango -> automático (0)'))
pdf = os.path.join(tmp, 'c.pdf'); npag = claves.generar_cuaderno([('A/uno', 'Xk9$0Ol1I\nusuario: u'), ('B/dos', 'otra\n' + 'larga ' * 80)], pdf, 'A5')
res.append(ok(npag >= 3 and open(pdf, 'rb').read(5) == b'%PDF-', 'cuaderno: genera un PDF con portada, índice y cuerpo'))
res.append(ok(claves.generar_cuaderno([], os.path.join(tmp, 'v.pdf'), 'A4') >= 3, 'cuaderno: también con almacén vacío (A4)'))
res.append(ok(claves.generar_cuaderno([('A/x%d' % i, 'clave%d\nusuario: u' % i) for i in range(200)], os.path.join(tmp, 'k.pdf'), 'A5', notas=False, compacto=True) < claves.generar_cuaderno([('A/x%d' % i, 'clave%d\nusuario: u' % i) for i in range(200)], os.path.join(tmp, 'n.pdf'), 'A5'), 'cuaderno compacto usa menos páginas'))
shutil.rmtree(tmp, ignore_errors=True)
print('\nTODO OK' if all(res) else '\nHAY FALLAS'); sys.exit(0 if all(res) else 1)
