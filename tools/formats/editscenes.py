"""Edited load scripts in a build with --mod.

The generic tools find the pointers of an edited codec range by comparing it with the old one: between the first
and the last edit they are lost. A load script says itself where its pointers are, so for these ranges every
field is taken from the new bytes, also those of commands that did not exist before.

    install()       called once by plugin.py
"""
import scene
from rom import rom

SIZE = 3


def plan_fields(self, _whole, _errors, _warns):
    """In place of snesdis.build.modbuild.ModAsset.plan_fields. A field needs a key, the ROM offset of an old
    one: a kept field has its own, a new one takes that of a deleted field, else a byte that is in no field."""
    p = self.p
    self.align()
    fields, _labels = scene.fields_and_labels(self.new, self.o)
    old = [x for x in self._field_offs() if x in p.packed]
    kept = {self.pos(x - self.o): x for x in old if self.pos(x - self.o) is not None}
    used = {kept[pos] for pos, _t in fields if pos in kept}
    free = [x for x in old if x not in used]
    borrowed = getattr(self, "borrowed", {})
    base = scene.view_bank(self.o)
    for pos, target in fields:
        x = kept.get(pos) or borrowed.get(pos)
        if x is None:
            x = free.pop() if free else next(o for o in range(self.o, self.e) if o not in p.ptr_fields)
            borrowed[pos] = x
        address = scene.view_bank(target) << 16 | target & 0xFFFF
        p.ptr_fields.setdefault(x, (SIZE, target, address))
        p.packed.setdefault(x, base)
        self.export(p.anchor(target)[0])
        self.fields.append((pos, x, "sym", (target, address)))
    self.borrowed = borrowed
    self.fields.sort()


def install():
    from snesdis.build import modbuild
    old = modbuild.ModAsset.plan_fields
    if getattr(old, "scenes", None):
        return
    starts = {start for start, _records, _end in scene.ranges(rom())}

    def plan(self, whole, errors, warns):
        return (plan_fields if self.o in starts else old)(self, whole, errors, warns)
    plan.scenes = starts
    modbuild.ModAsset.plan_fields = plan
