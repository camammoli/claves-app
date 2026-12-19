# Prueba de interfaz del árbol del cuaderno. Uso (necesita una pantalla): CLAVES_PRUEBA=tests/gui_cuaderno_arbol.py python3 claves.py --store <almacén de prueba con carpetas anidadas>
# Escribe el resultado en /tmp/res_arbol.json.
import json
res = {}
def toplevel_dialog():
    for w in Gtk.Window.list_toplevels():
        if isinstance(w, Gtk.Dialog) and w.get_title() and 'Cuaderno' in w.get_title(): return w
def buscar_tv(w):
    if isinstance(w, Gtk.TreeView): return w
    if isinstance(w, Gtk.Container):
        for h in w.get_children():
            r = buscar_tv(h)
            if r: return r
def buscar_label(w, patron):
    if isinstance(w, Gtk.Label) and patron in (w.get_label() or ''): return w
    if isinstance(w, Gtk.Container):
        for h in w.get_children():
            r = buscar_label(h, patron)
            if r: return r
def estado(ts):
    out = {}
    ts.foreach(lambda m, p, i: (out.__setitem__(ts[i][3], (ts[i][0], ts[i][1])), False)[1])
    return out
def paso():
    d = toplevel_dialog(); tv = buscar_tv(d); ts = tv.get_model(); ct = tv.get_column(0).get_cells()[0]
    res['inicial_todo_marcado'] = all(m for m, p in estado(ts).values())
    cuenta = buscar_label(d, 'entradas marcadas'); res['cuenta0'] = cuenta.get_label()
    def path_de(ruta):
        r = []; ts.foreach(lambda m, p, i: (r.append(p.copy()), False)[1] if ts[i][3] == ruta else False); return r[0]
    ct.emit('toggled', str(path_de('Familia/Bancos/Santander')))           # desmarca una carpeta profunda
    e = estado(ts)
    res['santander_off'] = (not e['Familia/Bancos/Santander'][0]) and not e['Familia/Bancos/Santander/tarjeta'][0]
    res['padre_parcial'] = e['Familia/Bancos'][1] and e['Familia'][1]
    res['cuenta1'] = cuenta.get_label()
    ct.emit('toggled', str(path_de('Familia/Bancos/Santander/tarjeta')))   # marca solo una entrada adentro
    e = estado(ts)
    res['una_entrada_on'] = e['Familia/Bancos/Santander/tarjeta'][0] and e['Familia/Bancos/Santander'][1]
    ct.emit('toggled', str(path_de('Familia/Bancos/Santander/homebanking')))
    e = estado(ts)
    res['carpeta_completa_de_nuevo'] = e['Familia/Bancos/Santander'][0] and not e['Familia/Bancos/Santander'][1] and e['Familia'][1] is False
    ct.emit('toggled', str(path_de('Trabajo')))
    res['cuenta2'] = cuenta.get_label()
    for b in d.get_content_area().get_children()[:0]: pass
    d.response(Gtk.ResponseType.CANCEL)
    open('/tmp/res_arbol.json', 'w').write(json.dumps(res, ensure_ascii=False, indent=1))
    GLib.idle_add(Gtk.main_quit)
    return False
GLib.timeout_add(600, paso)
v.cuaderno()
