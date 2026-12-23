"""Helpers for building Widget Blueprints and Blueprint graphs from Python inside UE 5.6.
Runs inside the editor (needs the WordGameTools plugin)."""
import re
import unreal

L = unreal.WordGameToolsLibrary
V2 = unreal.Vector2D
EAL = unreal.EditorAssetLibrary


def C(path):
    c = unreal.load_class(None, path)
    if c is None:
        raise RuntimeError("class not found: " + path)
    return c


KSL = C("/Script/Engine.KismetSystemLibrary")
KML = C("/Script/Engine.KismetMathLibrary")
KTL = C("/Script/Engine.KismetTextLibrary")
KSTR = C("/Script/Engine.KismetStringLibrary")
KAL = C("/Script/Engine.KismetArrayLibrary")
BML = C("/Script/Engine.BlueprintMapLibrary")
KIL = C("/Script/Engine.KismetInputLibrary")
GPS = C("/Script/Engine.GameplayStatics")
WBL = C("/Script/UMG.WidgetBlueprintLibrary")
WLL = C("/Script/UMG.WidgetLayoutLibrary")
UW = C("/Script/UMG.UserWidget")
WIDGET = C("/Script/UMG.Widget")
PANEL = C("/Script/UMG.PanelWidget")
TB = C("/Script/UMG.TextBlock")
BTN = C("/Script/UMG.Button")
IMG = C("/Script/UMG.Image")
CPS = C("/Script/UMG.CanvasPanelSlot")

FONT_PATH = "/Game/words/GameFont"  # one shared font asset: swap its FontFace to restyle the whole game
BLANK = "\u25a1"  # □


def fmt(v):
    """Python value -> pin default string."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(float(v)) if isinstance(v, float) else str(v)
    if isinstance(v, tuple) and len(v) == 4:
        return "(R=%f,G=%f,B=%f,A=%f)" % v
    if isinstance(v, tuple) and len(v) == 2:
        return "(X=%f,Y=%f)" % v
    return str(v)


def slate_color(rgba):
    return "(SpecifiedColor=(R=%f,G=%f,B=%f,A=%f),ColorUseRule=UseColor_Specified)" % rgba


# ---------------------------------------------------------------- graphs
class G:
    """One graph of one blueprint. Methods return node names."""

    def __init__(self, bp, graph):
        self.bp = bp
        self.g = graph

    def _ok(self, n, what):
        if not n:
            raise RuntimeError("node creation failed: %s in %s.%s" % (what, self.bp.get_name(), self.g))
        return n

    def defaults(self, n, d):
        for k, v in d.items():
            if not L.set_pin_default(self.bp, self.g, n, k, fmt(v)):
                raise RuntimeError("set default failed: %s.%s=%r" % (n, k, v))
        return n

    def call(self, klass, fn, pos=(0, 0), **d):
        n = self._ok(L.add_call_function_node(self.bp, self.g, klass, fn, V2(*pos)), fn)
        return self.defaults(n, d)

    def me(self, fn, pos=(0, 0), **d):
        """Call a function of this blueprint (or its parent)."""
        return self.call(None, fn, pos, **d)

    def get(self, var, pos=(0, 0)):
        return self._ok(L.add_variable_node(self.bp, self.g, var, False, V2(*pos)), "get " + var)

    def set(self, var, pos=(0, 0), **d):
        return self.defaults(self._ok(L.add_variable_node(self.bp, self.g, var, True, V2(*pos)), "set " + var), d)

    def node(self, cls_path, pos=(0, 0)):
        return self._ok(L.add_node_of_class(self.bp, self.g, C(cls_path), V2(*pos)), cls_path)

    def branch(self, pos=(0, 0)):
        return self.node("/Script/BlueprintGraph.K2Node_IfThenElse", pos)

    def seq(self, outputs=2, pos=(0, 0)):
        n = self.node("/Script/BlueprintGraph.K2Node_ExecutionSequence", pos)
        for _ in range(outputs - 2):
            L.add_node_input_pin(self.bp, self.g, n)
        return n

    def self_ref(self, pos=(0, 0)):
        return self.node("/Script/BlueprintGraph.K2Node_Self", pos)

    def macro(self, name, pos=(0, 0)):
        return self._ok(L.add_macro_node(self.bp, self.g, name, V2(*pos)), name)

    def event(self, name, pos=(0, 0)):
        return self._ok(L.add_event_node(self.bp, self.g, name, V2(*pos)), name)

    def widget_event(self, widget, delegate="OnClicked", pos=(0, 0)):
        return self._ok(L.add_widget_event_node(self.bp, self.g, widget, delegate, V2(*pos)), widget + "." + delegate)

    def obj(self, n):
        path = "%s:%s.%s" % (self.bp.get_path_name(), self.g, n)
        o = unreal.find_object(None, path)
        if o is None:
            raise RuntimeError("node object not found: " + path)
        return o

    def cast(self, cls_path, pos=(0, 0)):
        """Pure cast node. Returns (node, result_pin_name)."""
        n = self.node("/Script/BlueprintGraph.K2Node_DynamicCast", pos)
        if not L.setup_cast_node(self.bp, self.g, n, C(cls_path), True):
            raise RuntimeError("cast setup failed")
        outs = [p for d, p in self.pins(n) if d == ">" and p.startswith("As")]
        return n, outs[0]

    def create_widget(self, widget_bp_path, pos=(0, 0)):
        n = self.node("/Script/UMGEditor.K2Node_CreateWidget", pos)
        if widget_bp_path:
            if not L.set_pin_default(self.bp, self.g, n, "Class", widget_bp_path):
                raise RuntimeError("create widget class failed " + widget_bp_path)
            L.reconstruct_node(self.bp, self.g, n)
        return n

    def pins(self, n):
        txt = L.describe_graph(self.bp, self.g)
        out, inside = [], False
        for line in txt.splitlines():
            if line.startswith("["):
                inside = line.startswith("[%s]" % n)
                continue
            if inside:
                m = re.match(r"\s+([<>]) (.+?) : ", line)
                if m:
                    out.append((m.group(1), m.group(2)))
        return out

    def link(self, a, pa, b, pb):
        if not L.connect_pins(self.bp, self.g, a, pa, b, pb):
            raise RuntimeError("link failed: %s.%s -> %s.%s in %s.%s" % (a, pa, b, pb, self.bp.get_name(), self.g))

    def chain(self, *nodes):
        """Exec-chain nodes: each item is a node name, or (node, out_pin) to leave from a non-'then' pin."""
        prev = None
        for item in nodes:
            n, out = (item if isinstance(item, tuple) else (item, "then"))
            if prev is not None:
                self.link(prev[0], prev[1], n, "execute")
            prev = (n, out)
        return prev

    def entry(self):
        return L.get_function_entry_node(self.bp, self.g)

    def result(self):
        return L.get_function_result_node(self.bp, self.g, True)

    def describe(self):
        return L.describe_graph(self.bp, self.g)


# ---------------------------------------------------------------- assets
def new_widget_bp(path, parent_class=None, replace=False):
    if EAL.does_asset_exist(path):
        if not replace:
            raise RuntimeError("exists: " + path)
        EAL.delete_asset(path)
    folder, name = path.rsplit("/", 1)
    f = unreal.WidgetBlueprintFactory()
    if parent_class is not None:
        f.set_editor_property("parent_class", parent_class)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.WidgetBlueprint, f)
    if bp is None:
        raise RuntimeError("create failed " + path)
    return bp


def compile_save(bp):
    r = L.compile_blueprint(bp)
    EAL.save_loaded_asset(bp, False)
    if r != "OK":
        raise RuntimeError("compile %s: %s" % (bp.get_name(), r))
    return r


def add_func(bp, name, inputs=(), outputs=()):
    if not L.add_function_graph(bp, name):
        raise RuntimeError("function exists/failed: " + name)
    for pname, ptype in inputs:
        if not L.add_function_param(bp, name, pname, ptype, False):
            raise RuntimeError("param failed %s.%s" % (name, pname))
    for pname, ptype in outputs:
        if not L.add_function_param(bp, name, pname, ptype, True):
            raise RuntimeError("out param failed %s.%s" % (name, pname))
    return G(bp, name)


def add_var(bp, name, typ, default="", editable=False):
    if not L.add_member_variable(bp, name, typ, default):
        raise RuntimeError("var failed " + name)
    if editable:
        L.set_variable_instance_editable(bp, name, True)


# ---------------------------------------------------------------- widgets
def font_obj():
    return unreal.load_asset(FONT_PATH)


def style_text(w, text=None, size=None, color=None, justify=None):
    if text is not None:
        w.set_text(text)
    f = w.get_editor_property("font")
    f.set_editor_property("font_object", font_obj())
    if size is not None:
        f.set_editor_property("size", size)
    w.set_editor_property("font", f)
    if color is not None:
        w.set_color_and_opacity(unreal.SlateColor(specified_color=unreal.LinearColor(*color)))
    if justify is not None:
        w.set_editor_property("justification", getattr(unreal.TextJustify, justify))
    return w


def place(w, pos=None, size=None, align=None, auto=None, z=None, fill=False):
    s = w.slot
    if isinstance(s, unreal.CanvasPanelSlot):
        if fill:
            s.set_anchors(unreal.Anchors(minimum=V2(0, 0), maximum=V2(1, 1)))
            s.set_offsets(unreal.Margin(0, 0, 0, 0))
        if pos is not None:
            s.set_position(V2(*pos))
        if size is not None:
            s.set_size(V2(*size))
        if align is not None:
            s.set_alignment(V2(*align))
        if auto is not None:
            s.set_auto_size(auto)
        if z is not None:
            s.set_z_order(z)
    return w


def add(bp, cls, name, parent):
    w = L.add_widget(bp, cls, name, parent)
    if w is None:
        raise RuntimeError("add widget failed %s under %s" % (name, parent))
    return w


def add_text(bp, name, parent, text, size=48, color=(1, 1, 1, 1), pos=None, align=(0, 0), justify=None):
    w = style_text(add(bp, unreal.TextBlock, name, parent), text, size, color, justify)
    if pos is not None:
        place(w, pos=pos, align=align, auto=True)
    return w


def add_cell(bp, name, parent, text, x, y, size=52, color=(1, 1, 1, 1)):
    """A one-character grid cell, positioned like Txt_Player (top-left at x,y)."""
    return add_text(bp, name, parent, text, size, color, pos=(x, y))


def add_image(bp, name, parent, rgba, pos=None, size=None, fill=False, align=(0, 0)):
    w = add(bp, unreal.Image, name, parent)
    w.set_color_and_opacity(unreal.LinearColor(*rgba))
    place(w, pos=pos, size=size, fill=fill, align=align if not fill else None)
    return w


def add_button(bp, name, parent, label, text_name, pos=None, size=(320, 90), font=40,
               bg=(1, 1, 1, 1), fg=(0.05, 0.05, 0.05, 1), align=(0.5, 0.5)):
    b = add(bp, unreal.Button, name, parent)
    b.set_background_color(unreal.LinearColor(*bg))
    place(b, pos=pos, size=size, align=align)
    t = add_text(bp, text_name, name, label, font, fg, justify="CENTER")
    s = t.slot
    if isinstance(s, unreal.ButtonSlot):
        s.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_CENTER)
        s.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_CENTER)
    return b


def set_cdo(bp, prop, value_text):
    cdo = unreal.get_default_object(bp.generated_class())
    if not L.set_object_property_from_string(cdo, prop, value_text):
        raise RuntimeError("cdo prop failed %s.%s" % (bp.get_name(), prop))

def make_stage(bp, bg):
    """Root > Img_BG (fills any window) + ScaleBox > 1920x1080 canvas 'Stage'. Keeps the layout intact in every aspect ratio."""
    add(bp, unreal.CanvasPanel, "Root", "None")
    add_image(bp, "Img_BG", "Root", bg, fill=True)
    place(add(bp, unreal.ScaleBox, "Fit", "Root"), fill=True)
    sb = add(bp, unreal.SizeBox, "FitSize", "Fit")
    sb.set_width_override(1920)
    sb.set_height_override(1080)
    add(bp, unreal.CanvasPanel, "Stage", "FitSize")
    return "Stage"


def add_token(bp, name, parent, char, x, y, color, back, size=52, pad=0):
    """A character on its own opaque tile, so it stays readable on top of other characters."""
    b = add(bp, unreal.Border, name, parent)
    b.set_brush_color(unreal.LinearColor(*back))
    b.set_padding(unreal.Margin(pad, pad, pad, pad))
    place(b, pos=(x, y), auto=True)
    add_text(bp, "T_" + name, name, char, size, color, justify="CENTER")
    return b
