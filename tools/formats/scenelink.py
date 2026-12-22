"""The pointers of the load scripts as expressions of the linker.

A load script names data by the distance in half banks from the bank it is read in and the place in the half
bank (scene.decode_pointer). The generic tools know addresses of two and three bytes only, so this module
teaches them this form: the source generator writes such a field as an expression of the label, the check of
a shifted build computes the same value on its own, and a build with edited scripts finds the fields anew.

    install()       called once by plugin.py
"""
import scene
from rom import rom

SIZE = 3


def fields_of(data):
    """{file offset of a field: file offset it names} in all script areas."""
    return {c.field: c.target for records, _end in scene.areas(data).values() for r in records
            for c in r.commands if c.field is not None}


def view(expr):
    """The bank byte through which the loader reads a label: ca65 text."""
    return "(((%s >> 16) & $3F) | $80 | ((((%s >> 15) & 1) ^ 1) * $40))" % (expr, expr)


def field_text(expr):
    return "    .faraddr (((%s - %s) & $FF) << 15) | (%s & $7FFF)" % (view(expr), view("*"), expr)


def value(target, site):
    """What the field must hold when both have these run addresses: the check's own way to the number."""
    def bank(a):
        return a >> 16 & 0x3F | (0x80 if a & 0x8000 else 0xC0)
    return (bank(target) - bank(site) & 0xFF) << 15 | target & 0x7FFF


def install():
    from snesdis.build import modbuild, shiftcheck
    from snesdis.model import analysis
    from snesdis.source import gen
    if getattr(gen.Generator, "_scene_link", False):
        return
    gen.Generator._scene_link = True
    fields = fields_of(rom())
    scripts = {start for start, _records, _end in scene.ranges(rom())}

    def reference(prog, t, site):
        """Make sure the data at t has a label that the file of `site` can use."""
        o, _d = prog.anchor(t)
        lab = prog.labels.get(o)
        if lab is None:                         # a song, as long as no manifest names it
            lab = prog.labels[o] = analysis.Lab()
            lab.off, lab.kind, lab.cheap, lab.auto = o, "data", False, True
            lab.name, lab.exported = "data_%06X" % (0xC00000 | o), False
            prog.label_by_name[lab.name] = lab
        if prog.region_of(site) is not prog.region_of(o):
            lab.exported = True

    def add_fields(prog):
        if getattr(prog, "scene_fields", None) is not None:
            return
        prog.scene_fields = {}
        for o, t in fields.items():
            if prog.region_of(o) is None or prog.region_of(t) is None:
                continue
            prog.scene_fields[o] = t
            prog.ptr_fields[o] = (SIZE, t, prog.value(t))
            prog._add_ref(t, o, "data")
            reference(prog, t, o)
        prog.ptr_field_offs = sorted(prog.ptr_fields)

    make = gen.Generator.__init__

    def init(self, prog, *args, **kw):
        add_fields(prog)
        make(self, prog, *args, **kw)
        self.scene_new = {}                     # field of an edited script -> the file offset it names now
    gen.Generator.__init__ = init

    write = gen.Generator._ptr_field

    def ptr_field(self, o, out):
        if o not in self.p.scene_fields:
            return write(self, o, out)
        t = self.scene_new.get(o, self.p.scene_fields[o])
        ref = self.p.ref_text(t, o)
        self.sym_data.add(o)
        self.sym_data_size[o] = SIZE
        self._inner_labels(o, SIZE, out)
        text = ref[0] if ref[0].replace("_", "").isalnum() else "(%s)" % ref[0]
        out.append((o, field_text(text)))
        return True
    gen.Generator._ptr_field = ptr_field

    # the check of a shifted build
    symbolic, expect = shiftcheck.symbolic_fields, shiftcheck.expected

    def symbolic_fields(prog, g):
        found, problems, pinned, starts = symbolic(prog, g)
        for f in found:
            if f.off in prog.scene_fields:
                f.target = prog.scene_fields[f.off]
                f.addr, f.part = prog.value(f.target), "scene"
        problems = [p for p in problems if p[0] not in prog.scene_fields]
        return found, problems, pinned, starts

    def expected(f, lay, res=None):
        if f.part != "scene":
            return expect(f, lay, res)
        t, site = lay.new(f.target), lay.new(f.off)
        if t is None or site is None:
            return "the script or its target is not in the new layout"
        return value(t, site)
    shiftcheck.symbolic_fields, shiftcheck.expected = symbolic_fields, expected

    # edited scripts: every field is looked up in the new bytes; numbers of fields that are new are borrowed
    plan = modbuild.ModAsset.plan_fields

    def plan_fields(self, whole, errors, warns):
        if self.o not in scripts:
            return plan(self, whole, errors, warns)
        self.align()
        start = self.o
        new, _labels = scene.fields_and_labels(self.new, start)
        old = [o for o in self._field_offs() if o in self.p.scene_fields]
        keep = {self.pos(o - start): o for o in old if self.pos(o - start) is not None}
        free = [o for o in old if o not in keep.values()]
        # a number for a field that did not exist: any byte of the range that has none yet
        spare = (o for o in range(start, self.e) if o not in self.p.ptr_fields)
        self.scene_targets = {}
        for pos, target in new:
            key = keep.get(pos)
            if key is None:
                key = free.pop() if free else next(spare)
            self.scene_targets[key] = target
            reference(self.p, target, start)
            self.fields.append((pos, key, "ext", None))
        self.fields.sort()
    modbuild.ModAsset.plan_fields = plan_fields

    emit = modbuild.ModPlan.emit_asset

    def emit_asset(self, g, s, e, inc, out, state):
        a = self.changed[(s, e)]
        for key, target in getattr(a, "scene_targets", {}).items():
            g.scene_new[key] = target
            g.p.scene_fields.setdefault(key, target)
            g.p.ptr_fields.setdefault(key, (SIZE, target, g.p.value(target)))
        emit(self, g, s, e, inc, out, state)
    modbuild.ModPlan.emit_asset = emit_asset
